"""Carrega a configuração dos provedores de busca usados na verificação."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, HttpUrl, field_validator

from app.services.text_processing_service import normalize_text

Verdict = Literal["false", "true"]
# feed_index: o feed RSS do veículo (search_url) é lido de tempos em tempos e a busca é no índice local
SearchClientType = Literal["wordpress", "folha", "google_fact_check", "feed_index"]
# keywords: palavras-chave (busca dos sites exige todas); sentence: a afirmação inteira (busca por semelhança)
QueryMode = Literal["keywords", "sentence"]


class VerificationSourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    key: str
    name: str
    client: SearchClientType
    search_url: HttpUrl
    allowed_domains: tuple[str, ...]
    default_verdict: Verdict | None = None
    query: QueryMode = "keywords"
    # Categorias do WordPress que são o veredito da agência (id → classificação, como "Falso"), na ordem
    # de prioridade. O E-farsas escreve o título como pergunta e põe o veredito só na categoria do post
    rating_categories: dict[int, str] = {}


class VerdictPatterns(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    false: tuple[str, ...]
    true: tuple[str, ...]

    # Padrões comparados com o texto normalizado (minúsculo e sem acento)
    @field_validator("false", "true", mode="before")
    @classmethod
    def normalize_patterns(cls, values: list[str]) -> tuple[str, ...]:
        return tuple(normalize_text(v) for v in values)


class VerificationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sources: tuple[VerificationSourceConfig, ...]
    # Frases de veredito no título/resumo das checagens ("é falso que...")
    verdict_patterns: VerdictPatterns
    # Classificações das APIs de checagem ("Falso", "Enganoso"), comparadas com a classificação inteira
    rating_patterns: VerdictPatterns
    # Termos que, no título de uma reportagem, indicam desmentido ("clube nega que...")
    denial_terms: frozenset[str]
    # Páginas que reúnem várias checagens ("veja o que já checamos sobre a COP30"): não julgam uma
    # afirmação, então não têm veredito, mesmo que o resumo fale em "falso"
    roundup_terms: frozenset[str] = frozenset()
    # Marcas que apresentam o boato como ele circulou ("É falso que X", "X #boato"): o resto da manchete
    # é o boato, com o "não" que ele tiver. Outras marcas ("é golpe") vêm na voz da agência
    rumor_markers: frozenset[str] = frozenset()
    # Resumo que traz a alegação pronta, entre uma marca e um fim ("Boato – X. Análise ..."): é o boato
    # como circulou, mais completo que o título ("Agora teremos casos de aids sem HIV... #boato")
    excerpt_rumor_markers: tuple[str, ...] = ()
    excerpt_rumor_ends: tuple[str, ...] = ()

    @field_validator("denial_terms", "roundup_terms", "rumor_markers", mode="before")
    @classmethod
    def normalize_terms(cls, values: list[str]) -> frozenset[str]:
        return frozenset(normalize_text(v) for v in values)


@lru_cache(maxsize=4)
def load_verification_config(path: Path) -> VerificationConfig:
    with path.open(encoding="utf-8") as file:
        return VerificationConfig.model_validate(json.load(file))
