import httpx
import pytest
from pydantic import SecretStr

from app.integrations.google_fact_check_client import GoogleFactCheckClient
from app.integrations.search_client import HttpFetcher, SearchError

SEARCH_URL = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
DOMAINS = ("factchecktools.googleapis.com",)


def build_client(handler, max_bytes: int = 100_000) -> GoogleFactCheckClient:
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return GoogleFactCheckClient(HttpFetcher(http, max_bytes), SEARCH_URL, DOMAINS, SecretStr("secret"), "pt-BR")


def test_parses_claim_reviews_and_sends_key_in_header():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Goog-Api-Key"] == "secret"
        # Chave fora da URL, para não aparecer em logs
        assert "key" not in request.url.params
        assert request.url.params["query"] == "vacina proibida"
        assert request.url.params["languageCode"] == "pt-BR"
        assert request.url.params["pageSize"] == "5"
        return httpx.Response(200, json={"claims": [
            {"text": "Vacina  X foi proibida no Brasil", "claimReview": [
                {"publisher": {"name": "Aos Fatos", "site": "aosfatos.org"},
                 "url": "https://www.aosfatos.org/noticias/vacina-x/", "title": "Vacina X não foi proibida",
                 "reviewDate": "2026-09-01T00:00:00Z", "textualRating": "Falso"},
                # Links internos ou de outro esquema são descartados
                {"publisher": {"name": "X"}, "url": "http://127.0.0.1/admin", "textualRating": "Falso"},
                {"publisher": {"name": "X"}, "url": "javascript:alert(1)", "textualRating": "Falso"},
            ]},
            {"claimReview": []},
            "inválido",
        ]})

    results = build_client(handler).search("vacina proibida", 5)
    assert len(results) == 1
    result = results[0]
    assert result.title == "Vacina X foi proibida no Brasil"
    assert result.excerpt == "Vacina X não foi proibida"
    assert result.url == "https://www.aosfatos.org/noticias/vacina-x/"
    assert result.rating == "Falso"
    assert result.publisher_name == "Aos Fatos"
    assert result.published_at.isoformat() == "2026-09-01"


def test_review_without_rating_or_publisher_keeps_fields_empty():
    body = {"claims": [{"text": "Alegação", "claimReview": [{"url": "https://checamos.afp.com/x"}]}]}
    result = build_client(lambda request: httpx.Response(200, json=body)).search("x y", 5)[0]
    assert result.rating is None
    assert result.publisher_name is None
    assert result.published_at is None


def test_limit_counts_reviews_not_claims():
    reviews = [{"url": f"https://aosfatos.org/{i}", "textualRating": "Falso"} for i in range(3)]
    body = {"claims": [{"text": "A", "claimReview": reviews}, {"text": "B", "claimReview": reviews}]}
    assert len(build_client(lambda request: httpx.Response(200, json=body)).search("x y", 4)) == 4


def test_empty_response_returns_no_results():
    assert build_client(lambda request: httpx.Response(200, json={})).search("x y", 5) == []


@pytest.mark.parametrize("response", [
    httpx.Response(403),
    httpx.Response(429),
    httpx.Response(200, text="<html>"),
    httpx.Response(200, json=[]),
    httpx.Response(200, json={"claims": "x"}),
])
def test_errors_raise_search_error(response):
    with pytest.raises(SearchError):
        build_client(lambda request: response).search("x y", 5)


def test_oversized_response_raises_search_error():
    body = {"claims": [{"text": "x" * 500, "claimReview": []}]}
    with pytest.raises(SearchError):
        build_client(lambda request: httpx.Response(200, json=body), max_bytes=100).search("x y", 5)
