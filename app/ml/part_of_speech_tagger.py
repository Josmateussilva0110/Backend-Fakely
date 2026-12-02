"""Classe gramatical das palavras (spaCy): substantivos e nomes identificam o assunto melhor que adjetivos."""

from threading import Lock
from typing import Protocol

import spacy
from cachetools import LRUCache
from spacy.language import Language

# Só o necessário para a classe gramatical; análise sintática e entidades deixariam cada frase ~2,5x mais lenta
EXCLUDED_COMPONENTS = ("parser", "ner", "lemmatizer")


class WordTagger(Protocol):
    def tag(self, text: str) -> list[tuple[str, str]]: ...


class PartOfSpeechTagger:
    """Modelo carregado uma vez na inicialização e compartilhado entre as requisições."""

    def __init__(self, nlp: Language, cache_max_entries: int = 0):
        self.nlp = nlp
        # O spaCy não garante uso simultâneo do mesmo pipeline; cada frase leva ~2 ms
        self.lock = Lock()
        # A mesma frase é marcada várias vezes numa análise (palavras-chave, nomes, oração do fato): 70% das
        # chamadas da avaliação eram repetidas. O modelo é fixo, então a marcação não expira
        self.cache: LRUCache[str, tuple[tuple[str, str], ...]] | None = (
            LRUCache(maxsize=cache_max_entries) if cache_max_entries > 0 else None
        )

    @classmethod
    def load(cls, model_name: str, cache_max_entries: int = 0) -> "PartOfSpeechTagger":
        return cls(spacy.load(model_name, exclude=list(EXCLUDED_COMPONENTS)), cache_max_entries)

    def tag(self, text: str) -> list[tuple[str, str]]:
        """Pares (palavra, classe) no padrão Universal Dependencies: NOUN, PROPN, VERB, ADJ..."""
        with self.lock:
            cached = self.cache.get(text) if self.cache is not None else None
            if cached is None:
                doc = self.nlp(text)
                cached = tuple((token.text, token.pos_) for token in doc if not token.is_punct and not token.is_space)
                if self.cache is not None:
                    self.cache[text] = cached
        # Lista nova a cada chamada: quem chama pode alterá-la sem mexer no cache
        return list(cached)
