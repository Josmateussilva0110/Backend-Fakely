import json

from tests.claim_dataset import TRAIN_SPLIT, load_cases
from training.evidence_pairs import PAIRS_PATH, Score, load_labels

KINDS = {"check", "report"}


def test_pairs_file_is_well_formed():
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))["pairs"]
    train_ids = {case.id for case in load_cases(TRAIN_SPLIT)}
    assert pairs
    for pair in pairs:
        assert set(pair) == {"case_id", "kind", "url", "label"}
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
