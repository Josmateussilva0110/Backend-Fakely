import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date

import pytest

from app.core.exceptions import ServiceUnavailableError
from app.models.news_analysis_model import Classification, Intent, VerificationStatus
from app.services.verification_service import VERIFICATION_DISABLED_NOTICE
from tests.conftest import NEUTRAL_TEXT, SENSATIONAL_TEXT
from tests.fakes import FakeSearchService, FakeTagger, make_outcome, make_result

TITLE = "Ivermectina tem 70% de eficácia contra a Covid, diz estudo"
TEXT = "Um estudo mostra que a ivermectina tem 70% de eficácia contra a Covid. Compartilhe com todos!"
LUPA_FALSE = make_result(
    "É falso que a ivermectina tenha 70% de eficácia contra a Covid", "https://www.agencialupa.org/checagem/x"
)
FOLHA_MATCH = make_result(
    "Ivermectina tem 70% de eficácia contra Covid, diz estudo", "https://www1.folha.uol.com.br/x.shtml"
)


def test_sensational_text_without_evidence_is_inconclusive(make_verification_service, verification_config):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"lupa": []})))
    report = service.verify(SENSATIONAL_TEXT)
    # Estilo de escrita não decide: vira alerta, e a ausência de evidências não é falsidade
    assert report.classification == Classification.INCONCLUSIVE
    assert report.style_indicators
    assert "não indica que a afirmação seja falsa" in report.justification


def test_trusted_site_alone_does_not_make_it_true(make_verification_service, verification_config):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"folha": []})))
    report = service.verify(NEUTRAL_TEXT, url="https://g1.globo.com/saude/x.html")
    assert report.classification == Classification.INCONCLUSIVE
    assert report.source_assessment.recognized is True
    assert any("não confirma a afirmação" in item for item in report.limitations)


def test_fact_check_contradiction_is_likely_false(make_verification_service, verification_config, settings):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]})))
    report = service.verify(TEXT, title=TITLE)
    assert report.classification == Classification.LIKELY_FALSE
    assert report.claim == TITLE
    assert report.verification_status == VerificationStatus.COMPLETE
    assert "Agência Lupa" in report.justification
    assert report.evidences[0].url == LUPA_FALSE.url
    assert report.method == "evidence_rules"
    assert report.model_version == settings.analysis_version


def test_news_outlet_report_is_likely_true(make_verification_service, verification_config):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"folha": [FOLHA_MATCH]})))
    report = service.verify(TEXT, title=TITLE)
    assert report.classification == Classification.LIKELY_TRUE
    assert "Folha de S.Paulo" in report.justification


def test_conflict_between_sources_is_inconclusive(make_verification_service, verification_config):
    outcome = make_outcome(verification_config, {"lupa": [LUPA_FALSE], "folha": [FOLHA_MATCH]})
    report = make_verification_service(FakeSearchService(outcome)).verify(TEXT, title=TITLE)
    assert report.classification == Classification.INCONCLUSIVE
    assert "divergem" in report.justification


def test_all_sources_failed_is_inconclusive_and_not_cached(make_verification_service, verification_config):
    outcome = make_outcome(verification_config, {}, failed=("Agência Lupa", "Folha de S.Paulo"))
    search = FakeSearchService(outcome)
    service = make_verification_service(search)
    report = service.verify(TEXT, title=TITLE)
    assert report.classification == Classification.INCONCLUSIVE
    assert report.verification_status == VerificationStatus.FAILED
    assert "não foi concluída" in report.justification
    service.verify(TEXT, title=TITLE)
    assert search.calls == 2


def test_partial_failure_is_reported(make_verification_service, verification_config):
    outcome = make_outcome(verification_config, {"lupa": [LUPA_FALSE]}, failed=("Folha de S.Paulo",))
    report = make_verification_service(FakeSearchService(outcome)).verify(TEXT, title=TITLE)
    assert report.verification_status == VerificationStatus.PARTIAL
    assert any("Não foi possível consultar: Folha de S.Paulo" in item for item in report.limitations)


def test_outdated_evidence_is_flagged(make_verification_service, verification_config):
    old = make_result(LUPA_FALSE.title, LUPA_FALSE.url, published_at=date(2015, 1, 1))
    report = make_verification_service(FakeSearchService(make_outcome(verification_config, {"lupa": [old]}))).verify(
        TEXT, title=TITLE
    )
    assert any("desatualizadas" in item for item in report.limitations)


def test_search_disabled_is_inconclusive(make_verification_service):
    report = make_verification_service().verify(TEXT, title=TITLE)
    assert report.classification == Classification.INCONCLUSIVE
    assert report.limitations[0] == VERIFICATION_DISABLED_NOTICE


def test_result_is_cached_and_refresh_bypasses_cache(make_verification_service, verification_config):
    search = FakeSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]}))
    service = make_verification_service(search)
    first = service.verify(TEXT, title=TITLE)
    cached = service.verify(TEXT, title=TITLE)
    assert search.calls == 1
    # O cache guarda o mesmo relatório sem o rastreio dos candidatos, que só a avaliação lê
    assert first.candidate_traces
    assert cached == replace(first, candidate_traces=(), results_below_overlap=0)
    service.verify(TEXT, title=TITLE, refresh=True)
    assert search.calls == 2


def test_prediction_without_evidence_explains_why(make_verification_service, verification_config):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"lupa": []})))
    report = service.verify("O dólar vai passar de 10 reais até o fim do ano, guardem o dinheiro em casa.")
    assert report.intent == Intent.PREDICTION
    assert report.classification == Classification.INCONCLUSIVE
    assert any("previsão" in limitation for limitation in report.limitations)
    # A explicação de sempre continua: ausência de evidência não é falsidade
    assert "não indica que a afirmação seja falsa" in report.justification


def test_future_rumor_debunked_by_fact_checker_is_a_claim(make_verification_service, verification_config):
    debunk = make_result(
        "É falso que a ivermectina vai ter 70% de eficácia contra a Covid", "https://www.agencialupa.org/c"
    )
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, {"lupa": [debunk]})))
    report = service.verify("Atenção: a ivermectina vai ter 70% de eficácia contra a Covid, diz estudo.")
    assert report.classification == Classification.LIKELY_FALSE
    assert report.intent == Intent.CLAIM
    assert not any("previsão" in limitation for limitation in report.limitations)


@pytest.mark.parametrize(("text", "intent", "explanation"), [
    # Texto curto não tem afirmação verificável (RN07)
    ("Isso é falso", Intent.CLAIM, None),
    ("Na minha opinião a taxa das blusinhas prejudica os mais pobres.", Intent.OPINION, "opinião"),
    ("Quem ganhou a eleição para presidente em 2022?", Intent.OPEN_QUESTION, "pergunta aberta"),
])
def test_text_without_claim_is_inconclusive_without_search(make_verification_service, verification_config, text,
                                                           intent, explanation):
    search = FakeSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]}))
    report = make_verification_service(search).verify(text)
    assert report.classification == Classification.INCONCLUSIVE
    assert report.claim is None
    assert report.intent == intent
    assert report.verification_status == VerificationStatus.SKIPPED
    if explanation:
        assert explanation in report.justification
    assert search.calls == 0


class SearchByClaim:
    """Busca falsa que devolve um resultado por frase buscada (as partes de um texto com várias afirmações)."""

    def __init__(self, tags: dict[str, str], outcomes: dict[str, object], default):
        self.tagger = FakeTagger(tags)
        self.outcomes = outcomes
        self.default = default
        self.claims: list[str] = []

    def search(self, claim, title=None, reference_date=None):
        self.claims.append(claim)
        return self.outcomes.get(claim, self.default)


PT_TEXT = "O PT vai fechar as igrejas, distribuir mamadeira nas creches e acabar com o Pix. Acorda Brasil"
PT_TAGS = {"O": "DET", "PT": "PROPN", "vai": "AUX", "fechar": "VERB", "as": "DET", "igrejas": "NOUN",
           "distribuir": "VERB", "mamadeira": "NOUN", "nas": "ADP", "creches": "NOUN", "e": "CCONJ",
           "acabar": "VERB", "com": "ADP", "o": "DET", "Pix": "PROPN", "Acorda": "VERB", "Brasil": "PROPN"}
MAMADEIRA_FALSE = make_result(
    "É falso que o PT vai distribuir mamadeira nas creches", "https://www.agencialupa.org/checagem/mamadeira"
)


def test_debunked_part_decides_a_text_with_several_claims(make_verification_service, verification_config):
    empty = make_outcome(verification_config, {"lupa": []})
    part = "O PT vai distribuir mamadeira nas creches"
    search = SearchByClaim(PT_TAGS, {part: make_outcome(verification_config, {"lupa": [MAMADEIRA_FALSE]})}, empty)
    report = make_verification_service(search).verify(PT_TEXT)
    assert report.intent == Intent.MULTIPLE_CLAIMS
    assert report.classification == Classification.LIKELY_FALSE
    # O resultado mostra a parte que decidiu
    assert report.claim == part
    # A frase inteira vem antes; as partes são buscadas ao mesmo tempo
    assert search.claims[0].startswith("O PT vai fechar as igrejas, distribuir mamadeira")
    assert sorted(search.claims[1:]) == sorted(["O PT vai fechar as igrejas", part, "O PT vai acabar com o Pix"])


def test_first_debunked_part_in_sentence_order_decides(make_verification_service, verification_config):
    # Com as partes em paralelo, a ordem da frase continua decidindo, não a que terminou primeiro
    empty = make_outcome(verification_config, {"lupa": []})
    second = "O PT vai distribuir mamadeira nas creches"
    third = "O PT vai acabar com o Pix"
    pix_false = make_result("É falso que o PT vai acabar com o Pix", "https://www.agencialupa.org/checagem/pix")
    outcomes = {
        second: make_outcome(verification_config, {"lupa": [MAMADEIRA_FALSE]}),
        third: make_outcome(verification_config, {"lupa": [pix_false]}),
    }
    report = make_verification_service(SearchByClaim(PT_TAGS, outcomes, empty)).verify(PT_TEXT)
    assert report.claim == second


def test_decided_whole_claim_is_not_replaced_by_a_part(make_verification_service, verification_config):
    # Frase normal que a detecção dividiu: com a frase inteira confirmada, as partes nem são buscadas
    folha = make_result("O PT vai fechar as igrejas, distribuir mamadeira nas creches e acabar com o Pix",
                        "https://www1.folha.uol.com.br/pt.shtml")
    search = SearchByClaim(PT_TAGS, {}, make_outcome(verification_config, {"folha": [folha]}))
    report = make_verification_service(search).verify(PT_TEXT)
    assert report.classification == Classification.LIKELY_TRUE
    assert len(search.claims) == 1


class BlockingSearchService(FakeSearchService):
    """Segura a busca até o teste liberar, para simular análises ao mesmo tempo."""

    def __init__(self, outcome):
        super().__init__(outcome)
        self.started = threading.Event()
        self.release = threading.Event()

    def search(self, claim, title=None, reference_date=None):
        self.started.set()
        assert self.release.wait(timeout=5)
        return super().search(claim, title, reference_date)


def test_same_text_at_the_same_time_is_analyzed_once(make_verification_service, verification_config):
    search = BlockingSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]}))
    service = make_verification_service(search)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(service.verify, TEXT, TITLE) for _ in range(3)]
        assert search.started.wait(timeout=5)
        time.sleep(0.1)
        search.release.set()
        reports = [future.result(timeout=5) for future in futures]
    assert search.calls == 1
    assert all(report.classification == reports[0].classification for report in reports)


def test_new_analysis_is_refused_when_all_slots_are_busy(make_verification_service, verification_config):
    search = BlockingSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]}))
    service = make_verification_service(search, analysis_max_concurrent=1, analysis_queue_timeout_seconds=0)
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(service.verify, TEXT, TITLE)
        assert search.started.wait(timeout=5)
        with pytest.raises(ServiceUnavailableError):
            service.verify("Outra mensagem: a vacina da gripe causa a doença, diz médico famoso.")
        search.release.set()
        running.result(timeout=5)
    # O que já está no cache continua saindo, mesmo com as vagas ocupadas
    search.release.clear()
    assert service.verify(TEXT, title=TITLE).classification == Classification.LIKELY_FALSE


@pytest.mark.parametrize(("partial_ttl", "expected_calls"), [(0, 2), (600, 1)])
def test_partial_result_is_cached_only_with_short_ttl(
    make_verification_service, verification_config, partial_ttl, expected_calls
):
    outcome = make_outcome(verification_config, {"lupa": [LUPA_FALSE]}, failed=("Folha de S.Paulo",))
    search = FakeSearchService(outcome)
    service = make_verification_service(search, analysis_cache_partial_ttl_seconds=partial_ttl)
    service.verify(TEXT, title=TITLE)
    assert service.verify(TEXT, title=TITLE).verification_status == VerificationStatus.PARTIAL
    assert search.calls == expected_calls


def test_waiting_for_same_analysis_gives_up_after_timeout(make_verification_service, verification_config):
    search = BlockingSearchService(make_outcome(verification_config, {"lupa": [LUPA_FALSE]}))
    service = make_verification_service(search, analysis_wait_timeout_seconds=0.1)
    with ThreadPoolExecutor(max_workers=1) as pool:
        leader = pool.submit(service.verify, TEXT, TITLE)
        assert search.started.wait(timeout=5)
        with pytest.raises(ServiceUnavailableError):
            service.verify(TEXT, title=TITLE)
        search.release.set()
        # A primeira continua e preenche o cache
        leader.result(timeout=5)
    assert search.calls == 1
