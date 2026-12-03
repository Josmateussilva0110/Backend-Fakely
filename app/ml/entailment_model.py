"""Inferência textual (NLI): estima se uma manchete implica a afirmação analisada."""

import json
from pathlib import Path
from typing import Protocol

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

PAD_TOKEN = "[PAD]"
CONFIG_FILE = "config.json"
TOKENIZER_FILE = "tokenizer.json"


def download_model_files(repo: str, revision: str, model_file: str, cache_dir: Path) -> dict[str, Path]:
    """Baixa (ou acha no cache) os arquivos do modelo. Revisão fixa: sempre o mesmo arquivo que foi avaliado."""
    return {
        name: Path(hf_hub_download(repo, name, revision=revision, cache_dir=cache_dir))
        for name in (CONFIG_FILE, TOKENIZER_FILE, model_file)
    }


class EntailmentScorer(Protocol):
    def entailment(self, premises: list[str], hypothesis: str) -> list[float]: ...


class EntailmentModel:
    """Modelo ONNX carregado uma vez na inicialização e compartilhado entre as requisições."""

    def __init__(self, session: ort.InferenceSession, tokenizer: Tokenizer, entailment_index: int):
        self.session = session
        self.tokenizer = tokenizer
        self.entailment_index = entailment_index
        self.input_names = {item.name for item in session.get_inputs()}

    @classmethod
    def load(cls, repo: str, revision: str, model_file: str, cache_dir: Path, max_tokens: int) -> "EntailmentModel":
        files = download_model_files(repo, revision, model_file, cache_dir)
        config = json.loads(files[CONFIG_FILE].read_text(encoding="utf-8"))
        labels = {label.lower(): int(index) for index, label in config["id2label"].items()}
        tokenizer = Tokenizer.from_file(str(files[TOKENIZER_FILE]))
        tokenizer.enable_truncation(max_tokens)
        tokenizer.enable_padding(pad_id=tokenizer.token_to_id(PAD_TOKEN) or 0, pad_token=PAD_TOKEN)
        session = ort.InferenceSession(str(files[model_file]), providers=["CPUExecutionProvider"])
        return cls(session, tokenizer, labels["entailment"])

    def entailment(self, premises: list[str], hypothesis: str) -> list[float]:
        """Probabilidade (0 a 1) de cada premissa implicar a hipótese, em um único lote."""
        if not premises:
            return []
        encodings = self.tokenizer.encode_batch([(premise, hypothesis) for premise in premises])
        inputs = {
            "input_ids": np.array([e.ids for e in encodings], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encodings], dtype=np.int64),
            "token_type_ids": np.array([e.type_ids for e in encodings], dtype=np.int64),
        }
        logits = self.session.run(None, {k: v for k, v in inputs.items() if k in self.input_names})[0]
        probabilities = np.exp(logits - logits.max(axis=1, keepdims=True))
        probabilities /= probabilities.sum(axis=1, keepdims=True)
        return [float(p) for p in probabilities[:, self.entailment_index]]
