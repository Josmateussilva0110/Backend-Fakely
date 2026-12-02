import json

from tests.claim_dataset import TRAIN_SPLIT, load_cases
from training.evidence_pairs import ANNOTATORS, PAIRS_PATH, Score, load_labels

KINDS = {"check", "report"}


def test_pairs_file_is_well_formed():
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))["pairs"]
    train_ids = {case.id for case in load_cases(TRAIN_SPLIT)}
    assert pairs
    for pair in pairs:
        # "annotator" só aparece em rótulos feitos por um modelo; sem ele, o par foi rotulado à mão
        assert set(pair) - {"annotator"} == {"case_id", "kind", "url", "label"}
        assert pair.get("annotator") in (None, *ANNOTATORS)
        assert pair["kind"] in KINDS
        assert isinstance(pair["label"], bool)
        # Só casos de treinamento: validação e teste não são vistos caso a caso
        assert pair["case_id"] in train_ids, pair["case_id"]
    # Sem pares repetidos (mesmo caso e mesma página)
    assert len(load_labels()) == len(pairs)


def test_score_counts_right_and_wrong_links():
    score = Score(labeled=10, positives=4, linked_right=3, linked_wrong=1)
    assert score.recall == 0.75
    assert score.precision == 0.75
    assert Score(labeled=2, positives=0, linked_right=0, linked_wrong=0).precision == 1.0


# --- Página de rotulagem ---


def test_merge_adds_only_new_valid_training_pairs(tmp_path):
    from training.evidence_pairs import merge_labels

    path = tmp_path / "pairs.json"
    existing = {"case_id": "a", "kind": "check", "url": "https://x.org/1", "label": False}
    path.write_text(json.dumps({"description": "d", "pairs": [existing]}), encoding="utf-8")
    new = [
        {"case_id": "a", "kind": "check", "url": "https://x.org/2", "label": True},
        # Já rotulado (a URL canônica é a mesma): fica o rótulo antigo
        {"case_id": "a", "kind": "check", "url": "https://x.org/1/", "label": True},
        # Caso fora do treinamento, tipo inválido e rótulo que não é booleano
        {"case_id": "validacao", "kind": "check", "url": "https://x.org/3", "label": True},
        {"case_id": "a", "kind": "outro", "url": "https://x.org/4", "label": True},
        {"case_id": "a", "kind": "check", "url": "https://x.org/5", "label": "sim"},
    ]
    assert merge_labels(new, {"a"}, path) == (1, 4)
    content = json.loads(path.read_text(encoding="utf-8"))
    assert content["description"] == "d"
    assert content["pairs"] == [existing, {"case_id": "a", "kind": "check", "url": "https://x.org/2", "label": True}]


def test_label_page_groups_by_case_and_hides_the_system_decision():
    from training.label_page import page_items, render_page

    rows = [
        {"case_id": "a", "claim": "A", "url": "1", "title": "t1", "stance": "contradicts", "relevance": 0.9},
        {"case_id": "b", "claim": "B", "url": "2", "title": "t2", "stance": "neutral", "relevance": 0.4},
        {"case_id": "a", "claim": "A", "url": "3", "title": "</script><script>alert(1)</script>"},
    ]
    items = page_items(rows)
    assert [item["url"] for item in items] == ["1", "3", "2"]
    assert all("stance" not in item and "relevance" not in item for item in items)
    page = render_page(items, "chave")
    # Texto de terceiros não fecha a tag de dados
    assert "</script><script>alert" not in page
    assert '"chave"' in page


def test_merge_records_who_labeled_when_it_was_a_model(tmp_path):
    from training.evidence_pairs import merge_labels

    path = tmp_path / "pairs.json"
    path.write_text(json.dumps({"description": "d", "pairs": []}), encoding="utf-8")
    new = [{"case_id": "a", "kind": "check", "url": "https://x.org/1", "label": True}]
    assert merge_labels(new, {"a"}, path, annotator="claude") == (1, 0)
    assert json.loads(path.read_text(encoding="utf-8"))["pairs"][0]["annotator"] == "claude"


def test_review_replaces_the_label_and_marks_it_as_human(tmp_path):
    from training.evidence_pairs import merge_labels

    path = tmp_path / "pairs.json"
    old = {"case_id": "a", "kind": "check", "url": "https://x.org/1", "label": True, "annotator": "claude"}
    path.write_text(json.dumps({"description": "d", "pairs": [old]}), encoding="utf-8")
    review = [{"case_id": "a", "kind": "check", "url": "https://x.org/1/", "label": False}]
    # Sem --replace o rótulo antigo fica
    assert merge_labels(review, {"a"}, path) == (0, 1)
    assert merge_labels(review, {"a"}, path, replace=True) == (1, 0)
    assert json.loads(path.read_text(encoding="utf-8"))["pairs"] == [
        {"case_id": "a", "kind": "check", "url": "https://x.org/1", "label": False}
    ]
