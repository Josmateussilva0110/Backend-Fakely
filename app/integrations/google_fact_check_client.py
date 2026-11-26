"""Busca checagens publicadas via Google Fact Check Tools API (claims:search)."""

import json
from typing import Any

from pydantic import SecretStr

from app.core.parsing import parse_iso_date
from app.integrations.search_client import HttpFetcher, Period, SearchError, SearchResult
from app.integrations.url_safety import is_public_web_url


class GoogleFactCheckClient:
    # A API só filtra pela idade máxima, não por um intervalo de datas
    supports_period = False

    def __init__(
        self,
        fetcher: HttpFetcher,
        search_url: str,
        allowed_domains: tuple[str, ...],
        api_key: SecretStr,
        language_code: str,
    ):
        self.fetcher = fetcher
        self.search_url = search_url
        self.allowed_domains = allowed_domains
        self.api_key = api_key
        self.language_code = language_code

    def search(self, query: str, limit: int, period: Period | None = None) -> list[SearchResult]:
        params = {"query": query, "languageCode": self.language_code, "pageSize": limit}
        # Chave no cabeçalho, e não na URL, para não aparecer em logs de requisição
        headers = {"X-Goog-Api-Key": self.api_key.get_secret_value()}
        body = self.fetcher.get_text(self.search_url, params, self.allowed_domains, headers=headers)
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise SearchError("Resposta do Google Fact Check não é JSON válido") from exc
        claims = data.get("claims", []) if isinstance(data, dict) else None
        if not isinstance(claims, list):
            raise SearchError("Formato inesperado na resposta do Google Fact Check")

        results: list[SearchResult] = []
        for claim in claims:
            results.extend(self._parse_claim(claim))
            if len(results) >= limit:
                break
        return results[:limit]

    def _parse_claim(self, claim: Any) -> list[SearchResult]:
        if not isinstance(claim, dict):
            return []
        claim_text = clean(claim.get("text"))
        reviews = claim.get("claimReview")
        if not claim_text or not isinstance(reviews, list):
            return []
        results = []
        for review in reviews:
            if not isinstance(review, dict):
                continue
            url = clean(review.get("url"))
            # Os links apontam para os sites das agências e só são exibidos: aceita http(s) público
            if not is_public_web_url(url):
                continue
            publisher = review.get("publisher")
            publisher_name = clean(publisher.get("name")) if isinstance(publisher, dict) else ""
            results.append(
                SearchResult(
                    # A alegação julgada é o que se compara com a afirmação do usuário
                    title=claim_text,
                    url=url,
                    excerpt=clean(review.get("title")),
                    published_at=parse_iso_date(review.get("reviewDate")),
                    rating=clean(review.get("textualRating")) or None,
                    publisher_name=publisher_name or None,
                )
            )
        return results


def clean(value: Any) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""
