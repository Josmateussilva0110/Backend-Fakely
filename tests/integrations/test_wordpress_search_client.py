import json
from datetime import date

import httpx
import pytest

from app.integrations.search_client import HttpFetcher, SearchError
from app.integrations.wordpress_search_client import WordpressSearchClient, rating_from_categories

SEARCH_URL = "https://www.example-checker.org/wp-json/wp/v2/posts"
DOMAINS = ("example-checker.org",)


def build_client(handler, max_bytes: int = 100_000) -> WordpressSearchClient:
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return WordpressSearchClient(HttpFetcher(http, max_bytes), SEARCH_URL, DOMAINS)


def test_parses_posts_and_cleans_html():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["search"] == "ivermectina covid"
        assert request.url.params["per_page"] == "5"
        return httpx.Response(200, json=[
            {"title": {"rendered": "&Eacute; falso que a <em>ivermectina</em> cure"},
             "link": "https://www.example-checker.org/post-1",
             "date": "2026-08-13T10:00:00",
             "excerpt": {"rendered": "<p>Boato &#8211; texto</p>"}},
            # Link de outro domínio é descartado
            {"title": {"rendered": "Externo"}, "link": "https://malicioso.com/x", "date": None,
             "excerpt": {"rendered": ""}},
            {"title": "formato inválido"},
        ])

    results = build_client(handler).search("ivermectina covid", 5)
    assert len(results) == 1
    assert results[0].title == "É falso que a ivermectina cure"
    assert results[0].excerpt == "Boato – texto"
    assert results[0].published_at.isoformat() == "2026-08-13"


def test_http_error_raises_search_error():
    client = build_client(lambda request: httpx.Response(503))
    with pytest.raises(SearchError):
        client.search("x y", 5)


def test_oversized_response_is_rejected():
    body = json.dumps([{"title": {"rendered": "x" * 5000}}])
    client = build_client(lambda request: httpx.Response(200, text=body), max_bytes=1000)
    with pytest.raises(SearchError):
        client.search("x y", 5)


def test_redirect_to_other_domain_is_rejected():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "www.example-checker.org":
            return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest"})
        return httpx.Response(200, json=[])

    http = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    client = WordpressSearchClient(HttpFetcher(http, 100_000), SEARCH_URL, DOMAINS)
    with pytest.raises(SearchError):
        client.search("x y", 5)


def test_invalid_json_raises_search_error():
    client = build_client(lambda request: httpx.Response(200, text="<html>erro</html>"))
    with pytest.raises(SearchError):
        client.search("x y", 5)


def test_period_becomes_after_and_before():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["after"] == "2022-11-09T00:00:00"
        assert request.url.params["before"] == "2023-01-08T23:59:59"
        return httpx.Response(200, json=[])

    client = build_client(handler)
    assert client.supports_period
    assert client.search("croacia brasil", 5, (date(2022, 11, 9), date(2023, 1, 8))) == []


def test_verdict_category_becomes_the_rating():
    # O E-farsas escreve o título como pergunta; o veredito está na categoria do post
    categories = {49: "Falso", 123: "Verdadeiro"}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["_fields"] == "title,link,date,excerpt,categories"
        return httpx.Response(200, json=[
            {"title": {"rendered": "O governo vai confiscar a poupança?"}, "link": "https://www.example-checker.org/a",
             "date": None, "excerpt": {"rendered": ""}, "categories": [8, 49]},
            {"title": {"rendered": "Sem veredito"}, "link": "https://www.example-checker.org/b",
             "date": None, "excerpt": {"rendered": ""}, "categories": [8]},
            # Formato inesperado nas categorias não derruba a busca
            {"title": {"rendered": "Categorias estranhas"}, "link": "https://www.example-checker.org/c",
             "date": None, "excerpt": {"rendered": ""}, "categories": "49"},
        ])

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WordpressSearchClient(HttpFetcher(http, 100_000), SEARCH_URL, DOMAINS, categories)
    assert [r.rating for r in client.search("poupança", 5)] == ["Falso", None, None]


def test_without_verdict_categories_nothing_changes():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["_fields"] == "title,link,date,excerpt"
        return httpx.Response(200, json=[{"title": {"rendered": "T"}, "link": "https://www.example-checker.org/a",
                                          "date": None, "excerpt": {"rendered": ""}, "categories": [49]}])

    assert build_client(handler).search("x", 5)[0].rating is None


def test_first_verdict_category_in_config_order_wins():
    assert rating_from_categories([123, 49], {49: "Falso", 123: "Verdadeiro"}) == "Falso"
    assert rating_from_categories([7], {49: "Falso"}) is None
