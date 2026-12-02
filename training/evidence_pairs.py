"""Pares (frase, publicação) rotulados à mão: mede a ligação das evidências com a frase, isolada do resto.

Na avaliação completa, a ligação se mistura com a busca e a decisão. Aqui cada par diz só se a
publicação trata da mesma afirmação:
- checagem com veredito ("check"): a agência julga a mesma alegação da frase, e o veredito vale para ela;
- reportagem ("report"): a manchete (ou o resumo) afirma o fato da frase.

O arquivo tests/data/evidence_pairs.json guarda só o caso, a URL e o rótulo. Títulos e trechos são
de terceiros e ficam no cache local (training/cache), fora do Git, como na avaliação completa.
Só entram casos de treinamento: os de validação e teste continuam sem ser vistos caso a caso.

    python -m training.evidence_pairs                  # mede a ligação atual nos pares rotulados
    python -m training.evidence_pairs --export arq.json # candidatos sem rótulo, para rotular
    python -m training.evidence_pairs --label-page      # página para rotular as checagens sem rótulo
    python -m training.evidence_pairs --merge rotulos.json  # junta os rótulos exportados pela página
"""

import argparse
import json
import logging
import sys
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.services.evidence_service import REPORTING_CATEGORIES, Candidate, canonical_url, normalize_text
from app.services.verification_service import VerificationService
from tests.claim_dataset import TRAIN_SPLIT, ClaimCase, load_cases
from training.entailment_cache import EntailmentStore
from training.evaluate_verification import (
    CACHE_PATH,
    ENTAILMENT_CACHE_PATH,
    SearchStore,
    build_service,
    entailment_model_id,
)
from training.label_page import page_items, render_page

PAIRS_PATH = Path(__file__).resolve().parent.parent / "tests" / "data" / "evidence_pairs.json"
# A página traz títulos de terceiros: fica no cache local, fora do Git
LABEL_PAGE_PATH = Path(__file__).resolve().parent / "cache" / "rotular_pares.html"
PAIR_KINDS = ("check", "report")
# Quem rotulou, quando não foi uma pessoa: separa esses rótulos dos feitos à mão nas medições
ANNOTATORS = ("claude",)
# Candidatos exportados para rotular: abaixo disso quase nunca tratam do mesmo fato
EXPORT_MIN_CHECK_RELEVANCE = 0.3
EXPORT_MIN_REPORT_RELEVANCE = 0.4
EXCERPT_PREVIEW = 200


@dataclass(frozen=True)
class PairRow:
    case_id: str
    veracity: str
    claim: str
    kind: str
    url: str
    source: str
    title: str
    rumor: str | None
    excerpt: str
    relevance: float
    entailment: float | None
    names_covered: bool
    fact_in_title: bool
    same_numbers: bool
    same_polarity: bool
    covers_claim: bool
    category: str
    denial: bool
    # Fração das palavras da frase que o título cita, e do título que a frase cita
    claim_coverage: float
    title_coverage: float
    has_excerpt_rumor: bool
    # Decisão atual do sistema, sem a janela de data (aqui só importa a ligação)
    stance: str

    @property
    def key(self) -> tuple[str, str]:
        return self.case_id, canonical_url(self.url)

    @property
    def linked(self) -> bool:
        return self.stance != "neutral"


def kind_of(candidate: Candidate) -> str | None:
    if candidate.verdict is not None:
        return "check"
    if candidate.category in REPORTING_CATEGORIES:
        return "report"
    return None


def case_rows(service: VerificationService, case: ClaimCase) -> Iterator[PairRow]:
    """Candidatos do caso, com as mesmas etapas da verificação (frase, busca, filtro e modelo)."""
    assert service.search_service is not None and service.evidence_service is not None
    evidence = service.evidence_service
    claim = service.intent_service.detect(case.text, service.claim_service.extract(case.text, case.title)).claim
    if claim is None:
        return
    outcome = service.search_service.search(claim, case.title)
    if outcome is None:
        return
    claim_text = normalize_text(f"{case.title or ''} {claim}")
    claim_stems = evidence.stems(claim_text)
    candidates, entailments = evidence.score_candidates(outcome, claim, case.title)
    for candidate, entailment in zip(candidates, entailments, strict=True):
        kind = kind_of(candidate)
        if kind is None:
            continue
        result = candidate.result
        stance = evidence.detect_stance(
            candidate.verdict,
            candidate.category,
            candidate.relevance,
            entailment,
            denial=evidence.is_denial(result.title, claim_text),
            same_fact=candidate.is_same_fact and evidence.names_allow_verdict(candidate),
            numbers_match=candidate.same_numbers,
        )
        if not evidence.is_relevant(candidate.relevance, entailment):
            stance = "neutral"
        title_stems = evidence.stems(result.title)
        shared = len(title_stems & claim_stems)
        yield PairRow(
            case_id=case.id,
            veracity=case.veracity,
            claim=claim,
            kind=kind,
            url=result.url,
            source=candidate.registered.name if candidate.registered else candidate.provider.name,
            title=result.title,
            rumor=evidence.judged_claim(result, candidate.verdict) if candidate.verdict else None,
            excerpt=result.excerpt[:EXCERPT_PREVIEW],
            relevance=round(candidate.relevance, 3),
            entailment=entailment,
            names_covered=candidate.names_covered,
            fact_in_title=candidate.fact_in_title,
            same_numbers=candidate.same_numbers,
            same_polarity=candidate.same_polarity,
            covers_claim=candidate.covers_claim,
            category=candidate.category,
            denial=evidence.is_denial(result.title, claim_text),
            claim_coverage=round(shared / len(claim_stems), 3) if claim_stems else 0.0,
            title_coverage=round(shared / len(title_stems), 3) if title_stems else 0.0,
            has_excerpt_rumor=candidate.excerpt_rumor is not None,
            stance=stance,
        )


def collect(service: VerificationService, cases: list[ClaimCase]) -> list[PairRow]:
    rows: dict[tuple[str, str], PairRow] = {}
    for case in cases:
        for row in case_rows(service, case):
            # A mesma página pode vir de duas fontes; fica a primeira
            rows.setdefault(row.key, row)
    return list(rows.values())


def worth_labeling(row: PairRow) -> bool:
    minimum = EXPORT_MIN_CHECK_RELEVANCE if row.kind == "check" else EXPORT_MIN_REPORT_RELEVANCE
    return row.relevance >= minimum or row.linked


def load_labels(path: Path = PAIRS_PATH) -> dict[tuple[str, str], dict]:
    if not path.exists():
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))["pairs"]
    return {(item["case_id"], canonical_url(item["url"])): item for item in items}


@dataclass(frozen=True)
class Score:
    labeled: int
    positives: int
    linked_right: int
    linked_wrong: int

    @property
    def recall(self) -> float:
        return self.linked_right / self.positives if self.positives else 0.0

    @property
    def precision(self) -> float:
        linked = self.linked_right + self.linked_wrong
        return self.linked_right / linked if linked else 1.0


def score(rows: list[PairRow], labels: dict[tuple[str, str], dict], kind: str) -> Score:
    labeled = [(row, labels[row.key]["label"]) for row in rows if row.kind == kind and row.key in labels]
    return Score(
        labeled=len(labeled),
        positives=sum(label for _, label in labeled),
        linked_right=sum(row.linked and label for row, label in labeled),
        linked_wrong=sum(row.linked and not label for row, label in labeled),
    )


def format_scores(rows: list[PairRow], labels: dict[tuple[str, str], dict]) -> str:
    lines = [f"{'tipo':<12} {'pares':>5} {'devem ligar':>11} {'ligou certo':>11} {'ligou errado':>12} "
             f"{'recall':>7} {'precisão':>9}"]
    for kind, name in (("check", "checagem"), ("report", "reportagem")):
        s = score(rows, labels, kind)
        lines.append(f"{name:<12} {s.labeled:>5} {s.positives:>11} {s.linked_right:>11} {s.linked_wrong:>12} "
                     f"{s.recall:>7.0%} {s.precision:>9.0%}")
    missing = len(set(labels) - {row.key for row in rows})
    if missing:
        lines.append(f"\n{missing} pares rotulados não apareceram nos candidatos (cache incompleto ou regra mudou)")
    return "\n".join(lines)


def unlabeled_rows(rows: list[PairRow], labels: dict[tuple[str, str], dict], kind: str) -> list[dict]:
    return [asdict(row) for row in rows if row.kind == kind and row.key not in labels and worth_labeling(row)]


def selected_rows(rows: list[PairRow], selection: list[dict]) -> list[dict]:
    """Só os pares da lista (caso e URL), tenham ou não rótulo: para revisar rótulos já dados."""
    keys = {(item["case_id"], canonical_url(item["url"])) for item in selection}
    return [asdict(row) for row in rows if row.key in keys]


def merge_labels(
    new_pairs: list[dict],
    train_ids: set[str],
    path: Path = PAIRS_PATH,
    annotator: str | None = None,
    replace: bool = False,
) -> tuple[int, int]:
    """Acrescenta os pares rotulados na página; os que já tinham rótulo ficam como estavam.

    Só entram casos de treinamento, com tipo e rótulo válidos (validação e teste nunca são rotulados).
    annotator: quem rotulou, quando não foi uma pessoa (ex.: "claude"); par sem o campo é rotulado à mão.
    replace: revisão; o rótulo novo substitui o antigo e o par passa a ter o autor da revisão.
    Devolve quantos foram gravados (novos ou substituídos) e quantos foram ignorados.
    """
    content = json.loads(path.read_text(encoding="utf-8"))
    positions = {(item["case_id"], canonical_url(item["url"])): i for i, item in enumerate(content["pairs"])}
    known = set(positions)
    added = skipped = 0
    for pair in new_pairs:
        valid = (
            pair.get("case_id") in train_ids
            and pair.get("kind") in PAIR_KINDS
            and isinstance(pair.get("label"), bool)
            and isinstance(pair.get("url"), str)
        )
        key = (pair.get("case_id"), canonical_url(str(pair.get("url", ""))))
        if not valid or (key in known and not replace):
            skipped += 1
            continue
        entry = {field: pair[field] for field in ("case_id", "kind", "url", "label")}
        if annotator:
            entry["annotator"] = annotator
        if key in positions:
            # Mantém a URL gravada antes, para a mesma página não aparecer escrita de dois jeitos
            content["pairs"][positions[key]] = entry | {"url": content["pairs"][positions[key]]["url"]}
        else:
            content["pairs"].append(entry)
        known.add(key)
        added += 1
    path.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return added, skipped


def build_offline_service() -> tuple[VerificationService, SearchStore, EntailmentStore, httpx.Client]:
    store = SearchStore(CACHE_PATH, "offline")
    http_client = httpx.Client(headers={"User-Agent": get_settings().verification_user_agent})
    entailments = EntailmentStore(ENTAILMENT_CACHE_PATH, entailment_model_id())
    return build_service(store, http_client, entailments), store, entailments, http_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Mede a ligação das evidências com a frase nos pares rotulados.")
    parser.add_argument("--export", type=Path, help="grava os candidatos (com título) para rotular")
    parser.add_argument(
        "--label-page", type=Path, nargs="?", const=LABEL_PAGE_PATH, help="gera a página para rotular os pares"
    )
    parser.add_argument("--kind", choices=PAIR_KINDS, default="check", help="tipo de par da página (padrão: check)")
    parser.add_argument("--merge", type=Path, help="junta ao arquivo de pares os rótulos exportados pela página")
    parser.add_argument("--annotator", choices=ANNOTATORS, help="no --merge: rótulos feitos por um modelo, não à mão")
    parser.add_argument("--replace", action="store_true", help="no --merge: revisão, substitui os rótulos existentes")
    parser.add_argument("--only", type=Path, help="na --label-page: só os pares desta lista ({pairs: [case_id, url]})")
    args = parser.parse_args()
    if args.merge:
        pairs = json.loads(args.merge.read_text(encoding="utf-8"))["pairs"]
        train_ids = {case.id for case in load_cases(TRAIN_SPLIT)}
        written, skipped = merge_labels(pairs, train_ids, annotator=args.annotator, replace=args.replace)
        print(f"{written} pares gravados em {PAIRS_PATH}; {skipped} ignorados", file=sys.stderr)
        return
    # Uma linha de log por busca ajuda na API; aqui as respostas vêm gravadas
    logging.getLogger("app.services.evidence_search_service").setLevel(logging.WARNING)
    service, _, entailments, http_client = build_offline_service()
    try:
        rows = collect(service, load_cases(TRAIN_SPLIT))
    finally:
        entailments.save()
        if service.search_service is not None:
            service.search_service.close()
        http_client.close()
    labels = load_labels()
    if args.label_page:
        if args.only:
            selection = json.loads(args.only.read_text(encoding="utf-8"))["pairs"]
            items, storage_key = page_items(selected_rows(rows, selection)), f"fakely-pairs-review-{args.only.stem}"
        else:
            items, storage_key = page_items(unlabeled_rows(rows, labels, args.kind)), f"fakely-pairs-{args.kind}"
        args.label_page.parent.mkdir(parents=True, exist_ok=True)
        args.label_page.write_text(render_page(items, storage_key), encoding="utf-8")
        print(f"{len(items)} pares na página {args.label_page}", file=sys.stderr)
        return
    if args.export:
        export = [asdict(row) | {"label": labels.get(row.key, {}).get("label")} for row in rows if worth_labeling(row)]
        args.export.write_text(json.dumps(export, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(export)} candidatos gravados em {args.export}", file=sys.stderr)
        return
    print(format_scores(rows, labels))


if __name__ == "__main__":
    main()
