"""Contrato e utilitários HTTP comuns aos clientes de busca dos sites externos."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.integrations.http_utils import ResponseTooLargeError, read_limited, read_limited_bytes


class SearchError(Exception):
    pass


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    excerpt: str
    published_at: date | None
    # Preenchidos pelas APIs de checagem (ClaimReview): o título é a alegação julgada, a classificação
    # é a da agência ("Falso", "Enganoso") e o publicador é quem fez a checagem
    rating: str | None = None
    publisher_name: str | None = None


# Primeiro e último dia aceitos na publicação
Period = tuple[date, date]


class SearchClient(Protocol):
    # Clientes que filtram pela data de publicação; os demais ignoram o período
    supports_period: bool

    def search(self, query: str, limit: int, period: Period | None = None) -> list[SearchResult]: ...


def html_to_text(html: str) -> str:
    return " ".join(BeautifulSoup(html, "html.parser").get_text(" ").split())


def is_allowed_url(url: str, allowed_domains: tuple[str, ...]) -> bool:
    # Só repassa ao cliente links http(s) do próprio site consultado
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme in ("http", "https") and any(
        host == domain or host.endswith("." + domain) for domain in allowed_domains
    )


class HttpFetcher:
    """GET com limite de tamanho da resposta e validação do domínio final."""

    def __init__(self, client: httpx.Client, max_response_bytes: int):
        self.client = client
        self.max_response_bytes = max_response_bytes

    def get_text(
        self, url: str, params: dict, allowed_domains: tuple[str, ...], headers: dict[str, str] | None = None
    ) -> str:
        return self._get(url, params, allowed_domains, headers, read_limited)

    def get_bytes(self, url: str, allowed_domains: tuple[str, ...]) -> bytes:
        # Sem decodificar: o XML declara a própria codificação (a Folha usa ISO-8859-1)
        return self._get(url, {}, allowed_domains, None, read_limited_bytes)

    def _get[T](
        self,
        url: str,
        params: dict,
        allowed_domains: tuple[str, ...],
        headers: dict[str, str] | None,
        read: Callable[[httpx.Response, int], T],
    ) -> T:
        try:
            with self.client.stream("GET", url, params=params, headers=headers) as response:
                if response.status_code != 200:
                    raise SearchError(f"HTTP {response.status_code} em {url}")
                # Redirecionamento para outro domínio é rejeitado
                if not is_allowed_url(str(response.url), allowed_domains):
                    raise SearchError(f"Redirecionamento inesperado para {response.url.host}")
                return read(response, self.max_response_bytes)
        except ResponseTooLargeError as exc:
            raise SearchError(f"Resposta maior que o limite em {url}") from exc
        except httpx.HTTPError as exc:
            raise SearchError(f"Falha de rede em {url}: {exc.__class__.__name__}") from exc
