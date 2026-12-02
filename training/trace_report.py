"""Rastreio da avaliação: o que aconteceu com cada candidato da busca, por motivo e por fonte, e a latência.

Etapa 1 do plano de melhoria (instrumentação): mostra onde as checagens e reportagens certas se perdem
sem mudar nenhuma decisão. Os motivos vêm do próprio serviço (EvidenceService.assess e
DecisionService.why_not_decisive), não são recalculados aqui.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from statistics import mean
from typing import TYPE_CHECKING, Any

from app.services.decision_service import DecisionService, NotDecisiveReason
from app.services.evidence_service import CandidateTrace, EvidenceItem, canonical_url
from app.services.verification_service import VerificationReport
from tests.claim_dataset import CHECKABLE_VERACITIES

if TYPE_CHECKING:
    from training.evaluate_verification import CaseOutcome

REASON_LABELS = {
    "low_relevance": "pouco relevante: não vira evidência",
    "duplicate_url": "página repetida de outra fonte",
    "names": "trava: faltam nomes da frase",
    "fact_not_in_title": "trava: fato fora do título",
    "numbers": "trava: números diferentes",
    "polarity": "trava: sentido oposto",
    "claim_coverage": "trava: alegação não cobre a frase",
    "verdict_weak_match": "veredito com pouca semelhança",
    "no_verdict": "checagem sem veredito reconhecido",
    "unknown_source": "fonte não cadastrada",
    "denial": "manchete desmente outra coisa",
    "out_of_window": "reportagem fora da janela de data",
    "entailment_low": "modelo: não implica a frase",
    "relevance_low": "semelhança de palavras insuficiente",
}
STANCE_LABELS = {"supports": "sustenta", "contradicts": "desmente"}
NOT_DECISIVE_LABELS: dict[NotDecisiveReason, str] = {
    "not_independent": "não conta: republicação",
    "unknown_source": "não conta: fonte não cadastrada",
    "weak": "não conta: pouca força",
}
BELOW_OVERLAP_LABEL = "poucas palavras em comum: descartado antes"


def matching_evidence(trace: CandidateTrace, report: VerificationReport) -> EvidenceItem | None:
    key = canonical_url(trace.url)
    return next((e for e in report.evidences if canonical_url(e.url) == key and e.stance == trace.stance), None)


def trace_label(trace: CandidateTrace, report: VerificationReport, decision_service: DecisionService) -> str:
    """Motivo legível: a trava ou regra que deixou neutro, ou se a posição definida entrou na decisão."""
    if trace.stance is None or trace.stance == "neutral":
        return REASON_LABELS.get(trace.reason, trace.reason)
    stance = STANCE_LABELS[trace.stance]
    evidence = matching_evidence(trace, report)
    blocked = decision_service.why_not_decisive(evidence) if evidence is not None else None
    return f"{stance}: {NOT_DECISIVE_LABELS[blocked]}" if blocked else f"{stance} e decide"


def checkable(outcomes: Iterable["CaseOutcome"]) -> list["CaseOutcome"]:
    return [o for o in outcomes if o.case.veracity in CHECKABLE_VERACITIES]


def format_reasons(outcomes: list["CaseOutcome"], decision_service: DecisionService) -> list[str]:
    """Quantos candidatos pararam em cada motivo, nas notícias verdadeiras e nas falsas."""
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for outcome in checkable(outcomes):
        veracity = outcome.case.veracity
        counts[BELOW_OVERLAP_LABEL][veracity] += outcome.report.results_below_overlap
        for trace in outcome.report.candidate_traces:
            counts[trace_label(trace, outcome.report, decision_service)][veracity] += 1
    header = f"{'motivo':<46} {'verdadeiras':>12} {'falsas':>8} {'total':>7}"
    lines = ["Resultados da busca: o que aconteceu com cada um (notícias verificáveis)", header]
    for label, by_veracity in sorted(counts.items(), key=lambda item: -sum(item[1].values())):
        lines.append(f"{label:<46} {by_veracity['true']:>12} {by_veracity['false']:>8} {sum(by_veracity.values()):>7}")
    return lines


def format_providers(outcomes: list["CaseOutcome"], decision_service: DecisionService) -> list[str]:
    """Por fonte: candidatos, evidências e decisões, separando as que concordam com a veracidade conhecida."""
    stats: dict[str, Counter[str]] = defaultdict(Counter)
    for outcome in checkable(outcomes):
        right_stance = "supports" if outcome.case.veracity == "true" else "contradicts"
        for trace in outcome.report.candidate_traces:
            row = stats[trace.provider]
            row["candidates"] += 1
            if trace.stance is None:
                continue
            row["evidences"] += 1
            evidence = matching_evidence(trace, outcome.report)
            if trace.stance != "neutral" and evidence is not None and decision_service.is_decisive(evidence):
                row["right" if trace.stance == right_stance else "wrong"] += 1
    header = f"{'fonte':<26} {'candidatos':>11} {'evidências':>11} {'decide certo':>13} {'decide errado':>14}"
    lines = ["Por fonte (notícias verificáveis)", header]
    for provider, row in sorted(stats.items(), key=lambda item: -item[1]["candidates"]):
        lines.append(
            f"{provider:<26} {row['candidates']:>11} {row['evidences']:>11} {row['right']:>13} {row['wrong']:>14}"
        )
    return lines


def format_latency(latencies: dict[str, list[float]]) -> list[str]:
    """Tempo das consultas feitas agora; as respostas gravadas não têm tempo de rede."""
    if not latencies:
        return ["Latência por fonte: nenhuma busca nova nesta execução (todas vieram das gravadas)"]
    header = f"{'fonte':<26} {'consultas':>10} {'média':>8} {'máximo':>8}"
    lines = ["Latência por consulta (só as buscas feitas agora)", header]
    for source, values in sorted(latencies.items()):
        lines.append(f"{source:<26} {len(values):>10} {mean(values):>7.2f}s {max(values):>7.2f}s")
    return lines


def case_trace(outcome: "CaseOutcome") -> dict[str, Any]:
    """Uma linha do arquivo de rastreio (--trace): o caso, o resultado e cada candidato."""
    report = outcome.report
    return {
        "case": outcome.case.id,
        "veracity": outcome.case.veracity,
        "classification": report.classification.value,
        "stage": outcome.stage,
        "claim": report.claim,
        "keywords": list(report.keywords),
        "below_overlap": report.results_below_overlap,
        "candidates": [
            {
                "provider": t.provider,
                "title": t.title,
                "url": t.url,
                "relevance": t.relevance,
                "entailment": t.entailment,
                "verdict": t.verdict,
                "stance": t.stance,
                "reason": t.reason,
            }
            for t in report.candidate_traces
        ],
        "timings": [
            {"source": t.source, "seconds": round(t.seconds, 3), "status": t.status, "results": t.results}
            for t in report.source_timings
        ],
    }
