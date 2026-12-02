from datetime import UTC, datetime

import pytest

from app.models.news_analysis_model import Classification, Confidence, VerificationStatus
from app.services.decision_service import DecisionService
from app.services.evidence_service import EvidenceItem

CHECKED = ("Agência Lupa",)


def make_evidence(stance: str, organization: str = "lupa", category: str = "fact_checker",
                  relevance: float = 0.9, independent: bool = True,
                  entailment: float | None = None) -> EvidenceItem:
    return EvidenceItem(
        position=1, source_name=organization, organization=organization, category=category,
        retrieved_via="x", title="t", url=f"https://{organization}.org/1", excerpt="", published_at=None,
        accessed_at=datetime.now(UTC), relevance=relevance, stance=stance,
        verdict=None, independent=independent, entailment=entailment,
    )


@pytest.fixture
def decision_service(settings):
    return DecisionService(settings)


@pytest.mark.parametrize(("evidences", "checked", "classification", "reason"), [
    # Nenhum site respondeu: não há como concluir
    ([make_evidence("contradicts")], (), Classification.INCONCLUSIVE, "verification_unavailable"),
    # Sem evidência, inconclusivo, nunca falso
    ([], CHECKED, Classification.INCONCLUSIVE, "no_evidence"),
    ([make_evidence("supports", "folha", "news_outlet")], CHECKED, Classification.LIKELY_TRUE, None),
    ([make_evidence("contradicts"), make_evidence("supports", "folha", "news_outlet")], CHECKED,
     Classification.INCONCLUSIVE, "conflicting_evidence"),
])
def test_decide(decision_service, evidences, checked, classification, reason):
    decision = decision_service.decide(evidences, checked)
    assert decision.classification == classification
    if reason:
        assert decision.reason == reason


def test_contradiction_is_likely_false(decision_service):
    decision = decision_service.decide([make_evidence("contradicts")], CHECKED)
    assert decision.classification == Classification.LIKELY_FALSE
    assert len(decision.contradicting) == 1


@pytest.mark.parametrize("evidence", [
    make_evidence("contradicts", relevance=0.6),
    make_evidence("contradicts", category="unknown"),
    make_evidence("contradicts", independent=False),
    make_evidence("neutral"),
])
def test_weak_evidence_does_not_decide(decision_service, evidence):
    decision = decision_service.decide([evidence], CHECKED)
    assert decision.classification == Classification.INCONCLUSIVE
    assert decision.reason == "insufficient_evidence"


def test_minimum_independent_sources_is_configurable(settings):
    strict = DecisionService(settings.model_copy(update={"decision_min_supporting_sources": 2}))
    one = [make_evidence("supports", "folha", "news_outlet")]
    two = one + [make_evidence("supports", "g1", "news_outlet")]
    assert strict.decide(one, CHECKED).classification == Classification.INCONCLUSIVE
    assert strict.decide(two, CHECKED).classification == Classification.LIKELY_TRUE


def supporting(*organizations):
    return [make_evidence("supports", organization=o, category="news_outlet") for o in organizations]


@pytest.mark.parametrize(("organizations", "status", "confidence"), [
    # Alta: fontes independentes concordam e todos os sites responderam
    (("folha", "veja"), VerificationStatus.COMPLETE, Confidence.HIGH),
    # Média: uma fonte só, ou algum site fora do ar
    (("folha",), VerificationStatus.COMPLETE, Confidence.MEDIUM),
    (("folha", "veja"), VerificationStatus.PARTIAL, Confidence.MEDIUM),
    # Baixa: inconclusivo
    ((), VerificationStatus.COMPLETE, Confidence.LOW),
])
def test_confidence(decision_service, organizations, status, confidence):
    decision = decision_service.decide(supporting(*organizations), CHECKED)
    assert decision_service.confidence(decision, status) == confidence


@pytest.mark.parametrize(("relevance", "entailment"), [
    # O modelo reconhece a reportagem mesmo com poucas palavras em comum
    (0.5, "nli_min_entailment"),
    # Manchete idêntica decide mesmo com nota baixa: "Rebeca Andrade supera Simone Biles e é ouro no solo" teve 0,30
    ("evidence_identical_relevance", 0.3),
])
def test_report_decides_by_model_or_identical_headline(decision_service, settings, relevance, entailment):
    relevance = getattr(settings, relevance) if isinstance(relevance, str) else relevance
    entailment = getattr(settings, entailment) if isinstance(entailment, str) else entailment
    evidence = make_evidence("supports", organization="folha", category="news_outlet",
                             relevance=relevance, entailment=entailment)
    assert decision_service.decide([evidence], CHECKED).classification == Classification.LIKELY_TRUE


@pytest.mark.parametrize(("evidence", "reason"), [
    (make_evidence("contradicts"), None),
    (make_evidence("neutral"), None),
    (make_evidence("supports", "folha", "news_outlet", independent=False), "not_independent"),
    (make_evidence("supports", "blog", "unknown"), "unknown_source"),
    (make_evidence("supports", "folha", "news_outlet", relevance=0.3), "weak"),
])
def test_why_not_decisive_matches_is_decisive(decision_service, evidence, reason):
    assert decision_service.why_not_decisive(evidence) == reason
    if evidence.stance != "neutral":
        assert decision_service.is_decisive(evidence) == (reason is None)
