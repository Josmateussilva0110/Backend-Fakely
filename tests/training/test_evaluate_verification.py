from dataclasses import replace
from datetime import UTC, date, datetime

import pytest

from app.integrations.search_client import SearchError
from app.models.news_analysis_model import Classification, Confidence, Intent, VerificationStatus
from app.services.decision_service import DecisionService
from app.services.evidence_service import CandidateTrace, EvidenceItem
from app.services.text_processing_service import normalize_text, tokenize
from app.services.verification_service import VerificationReport
from tests.claim_dataset import ClaimCase
from tests.fakes import FakeSearchClient, make_result
from training.evaluate_verification import (
    STAGE_CLAIM_WRONG,
    STAGE_CONFLICT,
    STAGE_INVERTED,
    STAGE_NO_RESULTS,
    STAGE_OK,
    STAGE_OPINION_CHECKED,
    STAGE_OUT_OF_WINDOW,
    STAGE_RIGHT_RESULT_MISSING,
    STAGE_UNRELATED,
    STAGE_VERDICT_MISSING,
    STAGE_VERDICT_UNMATCHED,
    STAGE_WEAK,
    CaseOutcome,
    RecordingSearchClient,
    SearchStore,
    diagnose,
    format_checkable,
    format_errors,
    format_search,
    is_right_result,
    measure_search,
    parse_event_date,
)
from training.trace_report import case_trace, format_latency, format_providers, format_reasons

CLAIM = "O governo vai taxar o Pix"
CASE = ClaimCase(
    id="whatsapp-pix",
    category="whatsapp",
    event="Boato do Pix (janeiro de 2025)",
    veracity="false",
    split="train",
    intent="claim",
    title=None,
    text="URGENTE!!! O governo vai taxar o Pix. Compartilhem",
    expected_claim=CLAIM,
    expected_keywords=("pix", "taxar"),
)


def make_report(
    classification=Classification.INCONCLUSIVE,
    claim=CLAIM,
    evidences=(),
    checked=("Lupa",),
    status=VerificationStatus.COMPLETE,
) -> VerificationReport:
    return VerificationReport(
        claim=claim,
        intent=Intent.CLAIM,
        classification=classification,
        confidence=Confidence.LOW,
        justification="",
        limitations=(),
        style_indicators=(),
        keywords=("pix", "taxar"),
        evidences=tuple(evidences),
        sources_checked=checked,
        sources_failed=(),
        verification_status=status,
        source_assessment=None,
        method="x",
        model_version="x",
    )


def make_evidence(
    stance: str,
    out_of_window: bool = False,
    organization: str = "lupa",
    category: str = "fact_checker",
    verdict: str | None = None,
    entailment: float | None = None,
) -> EvidenceItem:
    return EvidenceItem(
        position=1,
        source_name=organization,
        organization=organization,
        category=category,
        retrieved_via="x",
        title="t",
        url=f"https://{organization}.org/1",
        excerpt="",
        published_at=None,
        accessed_at=datetime.now(UTC),
        relevance=0.9,
        stance=stance,
        verdict=verdict,
        independent=True,
        entailment=entailment,
        out_of_window=out_of_window,
    )


OLD_REPORT = make_evidence("neutral", out_of_window=True, organization="cnn", category="news_outlet", entailment=0.9)
UNMATCHED_CHECK = make_evidence("neutral", verdict="false")
CHECK_WITHOUT_VERDICT = make_evidence("neutral")


@pytest.fixture
def decisions(settings):
    return DecisionService(settings)


def test_parse_event_date_reads_full_date_and_month():
    assert parse_event_date("Morte do papa Francisco (21/04/2025)") == date(2025, 4, 21)
    assert parse_event_date("Mortes por metanol (setembro/outubro de 2025)") == date(2025, 9, 15)
    assert parse_event_date("Boato da vacina com chip (2020-2021)") is None


def test_recorded_search_is_reused_without_network(tmp_path):
    client = FakeSearchClient([make_result("Pix não será taxado", "https://lupa.org/1")])
    store = SearchStore(tmp_path / "cache.json", "reuse")
    RecordingSearchClient("lupa", client, store).search("pix taxar", 5)
    store.save()

    replay = SearchStore(tmp_path / "cache.json", "offline")
    results = RecordingSearchClient("lupa", FakeSearchClient(error=True), replay).search("pix taxar", 5)
    assert [r.title for r in results] == ["Pix não será taxado"]
    assert len(client.queries) == 1


def test_unchanged_recorded_searches_are_not_rewritten(tmp_path):
    path = tmp_path / "cache.json"
    store = SearchStore(path, "reuse")
    RecordingSearchClient("lupa", FakeSearchClient([]), store).search("pix taxar", 5)
    store.save()
    path.write_text("{}\n", encoding="utf-8")  # marca: regravar trocaria o conteúdo

    replay = SearchStore(path, "offline")
    replay.save()
    assert path.read_text(encoding="utf-8") == "{}\n"


def test_offline_mode_fails_on_unrecorded_search(tmp_path):
    store = SearchStore(tmp_path / "cache.json", "offline")
    with pytest.raises(SearchError):
        RecordingSearchClient("lupa", FakeSearchClient(), store).search("outra busca", 5)


def test_case_origin_source_is_muted_only_during_that_case(tmp_path):
    # O boato tirado do Boatos.org é verificado sem o Boatos.org; as outras fontes seguem normais
    store = SearchStore(tmp_path / "cache.json", "reuse")
    boatos = FakeSearchClient([make_result("É falso que o Pix será taxado", "https://boatos.org/1")])
    veja = FakeSearchClient([make_result("Pix continua gratuito", "https://veja.abril.com.br/1")])
    store.start_case(muted_source="boatos")
    assert RecordingSearchClient("boatos", boatos, store).search("pix taxar", 5) == []
    assert len(RecordingSearchClient("veja", veja, store).search("pix taxar", 5)) == 1
    assert boatos.queries == []
    store.start_case()
    assert len(RecordingSearchClient("boatos", boatos, store).search("pix taxar", 5)) == 1


def test_failed_search_is_not_recorded(tmp_path):
    store = SearchStore(tmp_path / "cache.json", "reuse")
    with pytest.raises(SearchError):
        RecordingSearchClient("lupa", FakeSearchClient(error=True), store).search("pix", 5)
    assert store.data == {}


def test_diagnose_correct_case(decisions):
    report = make_report(Classification.LIKELY_FALSE)
    assert diagnose(CASE, report, Classification.LIKELY_FALSE, True, 3, decisions) == STAGE_OK


@pytest.mark.parametrize(
    ("claim_hit", "raw_results", "evidences", "stage"),
    [
        (False, 3, (), STAGE_CLAIM_WRONG),
        (True, 0, (), STAGE_NO_RESULTS),
        (True, 3, (), STAGE_UNRELATED),
        (True, 3, (UNMATCHED_CHECK,), STAGE_VERDICT_UNMATCHED),
        (True, 3, (CHECK_WITHOUT_VERDICT,), STAGE_VERDICT_MISSING),
        (True, 3, (make_evidence("neutral", category="news_outlet"),), STAGE_WEAK),
        (True, 3, (make_evidence("supports"), make_evidence("contradicts", organization="aosfatos")), STAGE_CONFLICT),
    ],
)
def test_diagnose_finds_first_failing_stage(decisions, claim_hit, raw_results, evidences, stage):
    report = make_report(evidences=evidences)
    assert diagnose(CASE, report, Classification.LIKELY_FALSE, claim_hit, raw_results, decisions) == stage


def test_diagnose_inverted_decision_is_a_serious_error(decisions):
    report = make_report(Classification.LIKELY_TRUE, evidences=(make_evidence("supports"),))
    stage = diagnose(CASE, report, Classification.LIKELY_FALSE, True, 3, decisions)
    assert stage == STAGE_INVERTED
    assert CaseOutcome(CASE, report, Classification.LIKELY_FALSE, True, 3, stage).serious_error


def test_diagnose_opinion_with_classification(decisions):
    opinion = ClaimCase(**{**CASE.__dict__, "veracity": "opinion", "expected_claim": None, "expected_keywords": ()})
    report = make_report(Classification.LIKELY_FALSE)
    assert diagnose(opinion, report, Classification.INCONCLUSIVE, False, 3, decisions) == STAGE_OPINION_CHECKED


def test_old_report_explains_true_fact_before_unrelated_fact_check(decisions):
    # Para um fato verdadeiro, a reportagem antiga que o sustentaria é a causa, não a checagem de outro boato
    report = make_report(evidences=(UNMATCHED_CHECK, OLD_REPORT))
    assert diagnose(CASE, report, Classification.LIKELY_TRUE, True, 3, decisions) == STAGE_OUT_OF_WINDOW
    assert diagnose(CASE, report, Classification.LIKELY_FALSE, True, 3, decisions) == STAGE_VERDICT_UNMATCHED


def test_validation_errors_are_counted_but_never_listed():
    hidden = ClaimCase(**{**CASE.__dict__, "id": "validation-pix", "split": "validation"})
    wrong = make_report(Classification.INCONCLUSIVE)
    outcomes = [
        CaseOutcome(CASE, wrong, Classification.LIKELY_FALSE, True, 3, STAGE_UNRELATED),
        CaseOutcome(hidden, wrong, Classification.LIKELY_FALSE, True, 3, STAGE_UNRELATED),
    ]
    report = "\n".join(format_errors(outcomes))
    assert CASE.id in report
    assert "validation-pix" not in report
    assert "1 de validação ou teste não listados" in report


def test_checkable_metrics_ignore_opinions_and_count_coverage():
    opinion = ClaimCase(**{**CASE.__dict__, "id": "opinion", "veracity": "opinion"})
    right, unsure = make_report(Classification.LIKELY_FALSE), make_report(Classification.INCONCLUSIVE)
    outcomes = [
        CaseOutcome(CASE, right, Classification.LIKELY_FALSE, True, 3, STAGE_OK),
        CaseOutcome(CASE, unsure, Classification.LIKELY_FALSE, True, 3, STAGE_WEAK),
        # Opinião acerta só por ser inconclusiva: fica fora das métricas principais
        CaseOutcome(opinion, unsure, Classification.INCONCLUSIVE, True, 3, STAGE_OK),
    ]
    lines = format_checkable(outcomes)
    assert lines[0].endswith(": 2")
    assert lines[1].split()[-1] == "50%"  # acerto
    assert lines[2].split()[-1] == "50%"  # cobertura
    assert lines[3].split()[-1] == "100%"  # precisão quando decide


def stems(text: str) -> set[str]:
    # Como EvidenceService.stems: palavras com menos de 3 letras não geram radical
    return {token[:5] for token in tokenize(normalize_text(text)) if len(token) >= 3}


RIGHT = make_result("Governo vai taxar o Pix? É falso", "https://lupa.org/1")
UNRELATED = make_result("Pix bate recorde de transações", "https://cnn.org/2", excerpt="ninguém vai taxar")


def test_search_finds_the_right_result_only_in_the_headline():
    # O resumo cita "taxar" de passagem: não basta
    report = make_report(evidences=(make_evidence("neutral", organization="cnn"),))
    assert measure_search(CASE, report, True, [UNRELATED], stems) == (False, False)
    assert measure_search(CASE, report, True, [UNRELATED, RIGHT], stems) == (True, False)


def test_right_result_counts_as_evidence_by_url():
    report = make_report(evidences=(make_evidence("neutral", organization="lupa"),))
    assert measure_search(CASE, report, True, [make_result(RIGHT.title, "https://www.lupa.org/1/")], stems) == (
        True,
        True,
    )


def test_search_is_not_measured_without_the_right_claim():
    assert measure_search(CASE, make_report(), False, [RIGHT], stems) == (None, None)
    assert measure_search(CASE, make_report(checked=()), True, [RIGHT], stems) == (None, None)


def test_missing_right_result_is_a_search_error(decisions):
    report = make_report(evidences=(make_evidence("neutral", category="news_outlet"),))
    stage = diagnose(CASE, report, Classification.LIKELY_FALSE, True, 3, decisions, search_hit=False)
    assert stage == STAGE_RIGHT_RESULT_MISSING
    assert diagnose(CASE, report, Classification.LIKELY_FALSE, True, 3, decisions, search_hit=True) == STAGE_WEAK


def test_search_funnel_counts_lucky_hits():
    wrong, right = make_report(), make_report(Classification.LIKELY_FALSE)
    outcomes = [
        CaseOutcome(CASE, right, Classification.LIKELY_FALSE, True, 3, STAGE_OK, True, True),
        CaseOutcome(CASE, wrong, Classification.LIKELY_FALSE, True, 3, STAGE_WEAK, True, False),
        CaseOutcome(CASE, right, Classification.LIKELY_FALSE, True, 3, STAGE_OK, False, False),
        CaseOutcome(CASE, wrong, Classification.LIKELY_FALSE, False, 3, STAGE_CLAIM_WRONG),
    ]
    total = format_search(outcomes)[-1].split()
    # 3 casos medidos: busca 2/3, evidência 1/3, acerto 2/3, 1 por sorte
    assert total == ["total", "3", "67%", "33%", "67%", "1"]


@pytest.mark.parametrize(("title", "expected_keywords", "right"), [
    ("Lula foi operado por hemorragia intracraniana", ("lula", "cirurgia|operado", "hemorragia"), True),
    ("Lula foi operado por hemorragia intracraniana", ("lula", "cirurgia", "hemorragia"), False),
    # "5g" não tem radical (menos de 3 letras): sem a palavra inteira, casaria com qualquer manchete
    ("Tecnologia 5G está ligada ao surgimento do novo coronavírus", ("antenas|5g", "coronavirus"), True),
    ("Novo coronavírus chega ao Brasil", ("antenas|5g", "coronavirus"), False),
])
def test_right_result_accepts_keyword_alternatives(title, expected_keywords, right):
    assert is_right_result(make_result(title, "https://boatos.org/4"), expected_keywords, stems) == right


# --- Rastreio (etapa 1 do plano) ---


def trace(stance, reason, url="https://lupa.org/1", provider="Agência Lupa"):
    return CandidateTrace(provider, url, "t", 0.9, None, "false", stance, reason)


def test_reasons_split_true_and_false_cases_and_say_what_decided(decisions):
    decisive = make_evidence("contradicts", verdict="false")
    report = replace(
        make_report(Classification.LIKELY_FALSE, evidences=[decisive]),
        candidate_traces=(
            trace("contradicts", "verdict", decisive.url),
            trace("neutral", "names", "https://lupa.org/2"),
            trace(None, "low_relevance", "https://lupa.org/3"),
        ),
        results_below_overlap=4,
    )
    outcomes = [CaseOutcome(CASE, report, Classification.LIKELY_FALSE, True, 7, STAGE_OK)]
    lines = "\n".join(format_reasons(outcomes, decisions))
    assert "desmente e decide" in lines
    assert "trava: faltam nomes da frase" in lines
    assert "pouco relevante: não vira evidência" in lines
    # Caso falso: as contagens vão para a coluna "falsas"
    below = next(line for line in lines.splitlines() if line.startswith("poucas palavras"))
    assert below.split()[-3:] == ["0", "4", "4"]


def test_providers_count_right_and_wrong_decisions(decisions):
    wrong = make_evidence("supports", organization="folha", category="news_outlet")
    report = replace(
        make_report(Classification.LIKELY_TRUE, evidences=[wrong]),
        candidate_traces=(trace("supports", "entailment", wrong.url, "Folha de S.Paulo"),),
    )
    outcomes = [CaseOutcome(CASE, report, Classification.LIKELY_FALSE, True, 1, STAGE_INVERTED)]
    row = next(line for line in format_providers(outcomes, decisions) if line.startswith("Folha"))
    # candidatos, evidências, decide certo, decide errado (caso falso confirmado: errado)
    assert row.split()[-4:] == ["1", "1", "0", "1"]


def test_latency_is_only_reported_for_live_searches(tmp_path):
    assert "nenhuma busca nova" in format_latency({})[0]
    store = SearchStore(tmp_path / "cache.json", "reuse")
    RecordingSearchClient("lupa", FakeSearchClient([]), store).search("pix taxar", 5)
    RecordingSearchClient("lupa", FakeSearchClient(error=True), store).search("pix taxar", 5)
    assert len(store.latencies["lupa"]) == 1


def test_case_trace_lists_every_candidate():
    report = replace(make_report(), candidate_traces=(trace("neutral", "names"),), results_below_overlap=2)
    line = case_trace(CaseOutcome(CASE, report, Classification.LIKELY_FALSE, True, 3, STAGE_VERDICT_UNMATCHED))
    assert line["case"] == CASE.id
    assert line["below_overlap"] == 2
    assert line["candidates"][0]["reason"] == "names"


def test_backfill_fills_only_the_source_with_verdict_categories(production_verification_config):
    from training.backfill_wordpress_ratings import backfill, post_slug

    source = next(s for s in production_verification_config.sources if s.key == "e_farsas")
    url = "https://www.e-farsas.com/o-governo-vai-confiscar.html"
    data = {
        "e_farsas|10|poupanca": [{"url": url, "rating": None}],
        "veja|10|poupanca": [{"url": "https://veja.abril.com.br/o-governo-vai-confiscar", "rating": None}],
    }
    assert post_slug(url) == "o-governo-vai-confiscar"
    assert backfill(data, source, {"o-governo-vai-confiscar": [8, 49]}) == 1
    assert data["e_farsas|10|poupanca"][0]["rating"] == "Falso"
    assert data["veja|10|poupanca"][0]["rating"] is None
