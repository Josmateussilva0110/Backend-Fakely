"""Busca via API REST pública do WordPress (/wp-json/wp/v2/posts)."""

import json

from app.core.parsing import parse_iso_date
from app.integrations.search_client import (
    HttpFetcher,
    Period,
    SearchError,
    SearchResult,
    html_to_text,
    is_allowed_url,
)


class WordpressSearchClient:
    supports_period = True

    def __init__(
        self,
        fetcher: HttpFetcher,
        search_url: str,
        allowed_domains: tuple[str, ...],
        rating_categories: dict[int, str] | None = None,
    ):
        self.fetcher = fetcher
        self.search_url = search_url
        self.allowed_domains = allowed_domains
        self.rating_categories = rating_categories or {}

    def search(self, query: str, limit: int, period: Period | None = None) -> list[SearchResult]:
        params = {
            "search": query,
            "per_page": limit,
            "orderby": "relevance",
            "_fields": "title,link,date,excerpt" + (",categories" if self.rating_categories else ""),
        }
        if period is not None:
            # A API compara data e hora (ISO 8601): o dia final entra inteiro
            params["after"] = f"{period[0].isoformat()}T00:00:00"
            params["before"] = f"{period[1].isoformat()}T23:59:59"
        body = self.fetcher.get_text(self.search_url, params, self.allowed_domains)
        try:
            posts = json.loads(body)
        except json.JSONDecodeError as exc:
            raise SearchError("Resposta do WordPress não é JSON válido") from exc
        if not isinstance(posts, list):
            raise SearchError("Formato inesperado na resposta do WordPress")

        results = []
        for post in posts[:limit]:
            result = self._parse_post(post)
            if result is not None:
                results.append(result)
        return results

    def _parse_post(self, post: dict) -> SearchResult | None:
        try:
            url = str(post["link"])
            title = html_to_text(post["title"]["rendered"])
            excerpt = html_to_text(post.get("excerpt", {}).get("rendered", ""))
        except (KeyError, TypeError):
            return None
        if not title or not is_allowed_url(url, self.allowed_domains):
            return None
        return SearchResult(
            title=title,
            url=url,
            excerpt=excerpt,
            published_at=parse_iso_date(post.get("date")),
            rating=rating_from_categories(post.get("categories"), self.rating_categories),
        )


def rating_from_categories(categories: object, rating_categories: dict[int, str]) -> str | None:
    """A classificação da primeira categoria de veredito do post, na ordem da configuração."""
    if not rating_categories or not isinstance(categories, list):
        return None
    present = {c for c in categories if isinstance(c, int)}
    return next((label for category, label in rating_categories.items() if category in present), None)
