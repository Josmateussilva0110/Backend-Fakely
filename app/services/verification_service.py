"""Pipeline: afirmação → busca → evidências → decisão → relatório (com cache)."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from threading import BoundedSemaphore

from app.core.cache import SingleFlight, ThreadSafeTTLCache, build_cache_key
from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.models.news_analysis_model import Classification, Confidence, Intent, VerificationStatus
from app.services.analysis_rules_service import AnalysisRules
from app.services.claim_extraction_service import ClaimExtractionService
from app.services.decision_service import Decision, DecisionReason, DecisionService
from app.services.evidence_search_service import EvidenceSearchService, SearchOutcome, SourceTiming
from app.services.evidence_service import CandidateTrace, EvidenceItem, EvidenceService
from app.services.intent_service import IntentService
from app.services.report_service import ReportService
from app.services.source_registry_service import SourceAssessment, SourceRegistry
from app.services.text_processing_service import clean_for_analysis, describe_style_signals, extract_features

METHOD_EVIDENCE_RULES = "evidence_rules"
VERIFICATION_DISABLED_NOTICE = "A busca de evidências está desativada neste ambiente."
BUSY_MESSAGE = "Muita gente analisando agora. Tente de novo em alguns segundos."
MULTIPLE_CLAIMS_NOTICE = (
    "O texto parece trazer mais de uma afirmação; cada uma foi verificada e o resultado é o da afirmação "
    "mostrada (uma desmentida já basta). Para ver o detalhe das outras, envie cada uma separadamente."
)
PREDICTION_NOTICE = "O texto fala de algo que ainda aconteceria. Se for uma previsão, só poderá ser verificada depois."


@dataclass(frozen=True)
class CheckedClaim:
    claim: str
    outcome: SearchOutcome
    evidences: list[EvidenceItem]
    decision: Decision
    traces: tuple[CandidateTrace, ...] = ()
    below_overlap: int = 0


@dataclass(frozen=True)
class VerificationReport:
    claim: str | None
    intent: Intent
    classification: Classification
    confidence: Confidence
    justification: str
    limitations: tuple[str, ...]
    style_indicators: tuple[str, ...]
    keywords: tuple[str, ...]
    evidences: tuple[EvidenceItem, ...]
    sources_checked: tuple[str, ...]
    sources_failed: tuple[str, ...]
    verification_status: VerificationStatus
    source_assessment: SourceAssessment | None
    method: str
    model_version: str
    # Rastreio para diagnóstico (avaliação e logs); a API não expõe
    candidate_traces: tuple[CandidateTrace, ...] = ()
    results_below_overlap: int = 0
    source_timings: tuple[SourceTiming, ...] = ()


class VerificationService:
    def __init__(
        self,
        settings: Settings,
        rules: AnalysisRules,
        registry: SourceRegistry,
        search_service: EvidenceSearchService | None = None,
        evidence_service: EvidenceService | None = None,
    ):
        self.settings = settings
        self.rules = rules
        self.registry = registry
        self.search_service = search_service
        self.evidence_service = evidence_service
        self.claim_service = ClaimExtractionService(
            rules, settings.min_words, settings.claim_max_length, settings.short_text_min_content_words
        )
        # A classe gramatical da busca ajuda a separar várias afirmações na mesma frase
        tagger = search_service.tagger if search_service is not None else None
        self.intent_service = IntentService(rules, self.claim_service, tagger)
        self.decision_service = DecisionService(settings)
        self.report_service = ReportService(settings)
        # As partes de um texto com várias afirmações são checadas ao mesmo tempo
        self.parts_executor = ThreadPoolExecutor(
            max_workers=max(settings.multiple_claims_max_checked, 1), thread_name_prefix="claim-parts"
        )
        # Mesmo conteúdo gera a mesma análise; evita repetir buscas externas
        self.cache = ThreadSafeTTLCache(settings.analysis_cache_max_entries, settings.analysis_cache_ttl_seconds)
        # Resultado com alguma fonte fora do ar fica pouco tempo (0 desliga): sob carga, evita refazer a análise
        # a cada pedido, e logo depois volta a tentar a busca completa
        self.partial_cache = ThreadSafeTTLCache(
            settings.analysis_cache_max_entries, settings.analysis_cache_partial_ttl_seconds
        )
        # Pedidos iguais ao mesmo tempo esperam a primeira análise em vez de repetir buscas e inferências
        self.in_flight: SingleFlight[VerificationReport] = SingleFlight()
        # Vagas para análises novas: com a máquina cheia, recusa cedo em vez de deixar a fila crescer
        self.analysis_slots = BoundedSemaphore(settings.analysis_max_concurrent)

    @property
    def search_enabled(self) -> bool:
        return self.search_service is not None and self.evidence_service is not None

    @property
    def entailment_enabled(self) -> bool:
        return self.evidence_service is not None and self.evidence_service.entailment_model is not None

    def verify(
        self,
        text: str,
        title: str | None = None,
        url: str | None = None,
        source: str | None = None,
        published_at: date | None = None,
        refresh: bool = False,
    ) -> VerificationReport:
        # HTML, formatação do WhatsApp, emojis e invisíveis saem antes de escolher a frase e buscar
        text, title = clean_for_analysis(text), clean_for_analysis(title) if title else title
        cache_key = build_cache_key(text, title, url, source, published_at.isoformat() if published_at else None)
        # refresh: reanálise pedida para buscar publicações novas, ignorando o cache
        if refresh:
            return self._run_and_cache(cache_key, text, title, url, source, published_at)
        cached = self._cached(cache_key)
        if cached is not None:
            return cached

        def compute() -> VerificationReport:
            # Outra chamada igual pode ter terminado entre a consulta acima e esta
            return self._cached(cache_key) or self._run_and_cache(cache_key, text, title, url, source, published_at)

        try:
            return self.in_flight.run(cache_key, compute, self.settings.analysis_wait_timeout_seconds)
        except TimeoutError:
            # Só quem esperava a análise igual cai aqui: sem prazo, seguraria uma thread da API por muito tempo
            raise ServiceUnavailableError(BUSY_MESSAGE) from None

    def _run_and_cache(
        self,
        cache_key: str,
        text: str,
        title: str | None,
        url: str | None,
        source: str | None,
        published_at: date | None,
    ) -> VerificationReport:
        if not self.analysis_slots.acquire(timeout=self.settings.analysis_queue_timeout_seconds):
            raise ServiceUnavailableError(BUSY_MESSAGE)
        try:
            report = self._run(text, title, url, source, published_at)
        finally:
            self.analysis_slots.release()
        # O rastreio dos candidatos só serve à avaliação: no cache ocuparia até ~30 KB por análise à toa
        slim = replace(report, candidate_traces=(), results_below_overlap=0)
        # Resultado incompleto (fonte fora do ar) só no cache curto, para tentar de novo logo depois;
        # com todas as fontes fora do ar, não guarda
        if report.verification_status == VerificationStatus.PARTIAL:
            if self.settings.analysis_cache_partial_ttl_seconds:
                self.partial_cache.set(cache_key, slim)
        elif report.verification_status != VerificationStatus.FAILED:
            self.cache.set(cache_key, slim)
        return report

    def _cached(self, cache_key: str) -> VerificationReport | None:
        return self.cache.get(cache_key) or self.partial_cache.get(cache_key)

    def _run(
        self, text: str, title: str | None, url: str | None, source: str | None, published_at: date | None
    ) -> VerificationReport:
        style_indicators = self.detect_style(text, title)
        assessment = self.registry.assess(url, source)

        detected = self.intent_service.detect(text, self.claim_service.extract(text, title))
        intent, claim = detected.intent, detected.claim

        def skipped(claim: str | None, reason: DecisionReason) -> VerificationReport:
            decision = Decision(Classification.INCONCLUSIVE, reason)
            return self._build(
                claim, intent, decision, [], None, style_indicators, assessment, VerificationStatus.SKIPPED
            )

        if intent == Intent.OPINION:
            return skipped(None, "opinion")
        if intent == Intent.OPEN_QUESTION:
            return skipped(None, "open_question")
        if claim is None:
            return skipped(None, "insufficient_text")
        if not self.search_enabled:
            return skipped(claim, "verification_unavailable")
        checked = self.check_claim(claim, title, published_at)
        # Sem palavras-chave suficientes não há busca possível
        if checked is None:
            return skipped(claim, "insufficient_text")
        if intent == Intent.MULTIPLE_CLAIMS:
            checked = self.check_parts(claim, title, published_at, checked)

        intent = settle_prediction(intent, checked.decision)
        status = search_status(checked.outcome)
        return self._build(
            checked.claim,
            intent,
            checked.decision,
            checked.evidences,
            checked.outcome,
            style_indicators,
            assessment,
            status,
            checked,
        )

    def check_claim(self, claim: str, title: str | None, published_at: date | None) -> CheckedClaim | None:
        assert self.search_service is not None and self.evidence_service is not None
        outcome = self.search_service.search(claim, title, reference_date=published_at)
        if outcome is None:
            return None
        assessment = self.evidence_service.assess(outcome, claim, title, reference_date=published_at)
        evidences = assessment.evidences
        decision = self.decision_service.decide(evidences, outcome.sources_checked)
        return CheckedClaim(claim, outcome, evidences, decision, assessment.traces, assessment.below_overlap)

    def check_parts(
        self, claim: str, title: str | None, published_at: date | None, whole: CheckedClaim
    ) -> CheckedClaim:
        """Texto com várias afirmações e frase inteira inconclusiva: a primeira parte desmentida decide.

        "O PT vai fechar as igrejas, distribuir mamadeira erótica e acabar com o Pix": um boato desmentido
        basta para a mensagem espalhar desinformação. Parte confirmada nunca decide pelo texto todo, e a
        frase inteira vem antes: a detecção também divide frases normais ("A ponte que liga Tocantins e
        Maranhão desabou"), que continuam com o resultado de sempre.
        """
        # Frase inteira já decidida (desmentida ou confirmada) não é trocada por uma parte
        if whole.decision.classification != Classification.INCONCLUSIVE:
            return whole
        parts = self.intent_service.claims_to_verify(claim)[: self.settings.multiple_claims_max_checked]
        # Em paralelo, mas decide a primeira desmentida na ordem da frase, como antes (eram ~6 s por parte)
        futures = [self.parts_executor.submit(self.check_claim, part, title, published_at) for part in parts]
        try:
            for future in futures:
                checked = future.result()
                if checked is not None and checked.decision.classification == Classification.LIKELY_FALSE:
                    return checked
        finally:
            for future in futures:
                future.cancel()
        return whole

    def close(self) -> None:
        self.parts_executor.shutdown(wait=False, cancel_futures=True)
        if self.search_service is not None:
            self.search_service.close()

    def detect_style(self, text: str, title: str | None) -> list[str]:
        """Sinais de estilo: alertas exibidos ao usuário, sem peso na decisão."""
        features = extract_features(text, self.rules, title=title)
        return describe_style_signals(features, self.rules)

    def _build(
        self,
        claim: str | None,
        intent: Intent,
        decision: Decision,
        evidences: list[EvidenceItem],
        outcome: SearchOutcome | None,
        style_indicators: list[str],
        assessment: SourceAssessment | None,
        status: VerificationStatus,
        checked_claim: CheckedClaim | None = None,
    ) -> VerificationReport:
        checked = outcome.sources_checked if outcome else ()
        failed = outcome.sources_failed if outcome else ()
        report = self.report_service.build(decision, evidences, checked, failed, assessment, datetime.now(UTC).date())
        limitations = list(report.limitations)
        if not self.search_enabled:
            limitations.insert(0, VERIFICATION_DISABLED_NOTICE)
        if intent == Intent.MULTIPLE_CLAIMS:
            limitations.insert(0, MULTIPLE_CLAIMS_NOTICE)
        if intent == Intent.PREDICTION:
            limitations.insert(0, PREDICTION_NOTICE)
        return VerificationReport(
            claim=claim,
            intent=intent,
            classification=decision.classification,
            confidence=self.decision_service.confidence(decision, status),
            justification=report.justification,
            limitations=tuple(limitations),
            style_indicators=tuple(style_indicators),
            keywords=outcome.keywords if outcome else (),
            evidences=tuple(evidences),
            sources_checked=checked,
            sources_failed=failed,
            verification_status=status,
            source_assessment=assessment,
            method=METHOD_EVIDENCE_RULES,
            model_version=self.settings.analysis_version,
            candidate_traces=checked_claim.traces if checked_claim else (),
            results_below_overlap=checked_claim.below_overlap if checked_claim else 0,
            source_timings=outcome.timings if outcome else (),
        )


def settle_prediction(intent: Intent, decision: Decision) -> Intent:
    """Texto no futuro só é tratado como previsão se nada decidir.

    "O governo vai taxar o Pix" parece previsão, mas é boato que as agências desmentiram: com
    veredito, vale o resultado e o texto conta como afirmação.
    """
    if intent == Intent.PREDICTION and decision.classification != Classification.INCONCLUSIVE:
        return Intent.CLAIM
    return intent


def search_status(outcome: SearchOutcome) -> VerificationStatus:
    if not outcome.sources_checked:
        return VerificationStatus.FAILED
    if outcome.sources_failed:
        return VerificationStatus.PARTIAL
    return VerificationStatus.COMPLETE
