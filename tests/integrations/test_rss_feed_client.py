from datetime import UTC, datetime, timedelta, timezone

import httpx
import pytest

from app.integrations.rss_feed_client import RssFeedClient, parse_feed, parse_rss_date, unwrap_redirect
from app.integrations.search_client import HttpFetcher, SearchError

FEED_URL = "https://www.example-news.com.br/feed/"
DOMAINS = ("example-news.com.br",)
BRASILIA = timezone(timedelta(hours=-3))

RSS_20 = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel>
  <title>Últimas</title>
  <item>
    <title>Morre Warren Buffett, investidor, aos 96 anos</title>
    <link>https://www.example-news.com.br/economia/morre-warren-buffett</link>
    <pubDate>Tue, 01 Dec 2026 22:30:00 -0300</pubDate>
    <dc:creator>Redação</dc:creator>
  </item>
  <item>
    <title>Link de outro site</title>
    <link>https://malicioso.com/x</link>
  </item>
  <item>
    <title></title>
    <link>https://www.example-news.com.br/sem-titulo</link>
  </item>
  <item>
    <title>Sem data no feed</title>
    <link>https://www.example-news.com.br/sem-data</link>
  </item>
</channel>
</rss>"""


def test_parses_items_and_drops_invalid_ones():
    entries = parse_feed(RSS_20.encode(), DOMAINS)
    assert [e.title for e in entries] == ["Morre Warren Buffett, investidor, aos 96 anos", "Sem data no feed"]
    assert entries[0].url == "https://www.example-news.com.br/economia/morre-warren-buffett"
    # A data fica no fuso do veículo
    assert entries[0].published_at == datetime(2026, 12, 1, 22, 30, tzinfo=BRASILIA)
    assert entries[1].published_at is None


def test_respects_declared_encoding_and_unwraps_redirect():
    # Como a Folha: ISO-8859-1, RSS 0.91, data sem dia da semana e link por um redirecionador
    feed = (
        '<?xml version="1.0" encoding="ISO-8859-1" ?>\n<rss version="0.91"><channel><item>'
        "<title>Inteligência artificial resiste à troca por &apos;superinteligência&apos;</title>"
        "<link>https://redir.example.com/redir/online/rss091/*https://www1.example-news.com.br/ciencia/ia.shtml</link>"
        "<pubDate>07 Dec 2026 06:00:00 -0300</pubDate>"
        "</item></channel></rss>"
    ).encode("iso-8859-1")
    [entry] = parse_feed(feed, DOMAINS)
    assert entry.title == "Inteligência artificial resiste à troca por 'superinteligência'"
    assert entry.url == "https://www1.example-news.com.br/ciencia/ia.shtml"
    assert entry.published_at == datetime(2026, 12, 7, 6, 0, tzinfo=BRASILIA)


def test_redirect_to_other_domain_is_dropped():
    feed = (
        b"<rss><channel><item><title>Golpe</title>"
        b"<link>https://redir.example-news.com.br/*https://malicioso.com/x</link></item></channel></rss>"
    )
    assert parse_feed(feed, DOMAINS) == []


@pytest.mark.parametrize("marker", ["<!DOCTYPE rss [", '<!ENTITY a "aaaa">'])
def test_rejects_declared_entities(marker):
    with pytest.raises(SearchError):
        parse_feed(f'<?xml version="1.0"?>{marker}<rss></rss>'.encode(), DOMAINS)


def test_rejects_invalid_xml():
    with pytest.raises(SearchError):
        parse_feed(b"<rss><channel><item>", DOMAINS)


@pytest.mark.parametrize("value", [None, "", "ontem à noite", "32 Foo 2026"])
def test_invalid_dates_become_none(value):
    assert parse_rss_date(value) is None


def test_date_without_timezone_is_kept_as_given():
    assert parse_rss_date("Mon, 07 Dec 2026 09:12:52 +0000") == datetime(2026, 12, 7, 9, 12, 52, tzinfo=UTC)


def test_unwrap_redirect_keeps_plain_links():
    assert unwrap_redirect("https://www.example-news.com.br/a") == "https://www.example-news.com.br/a"


def test_fetch_reads_the_feed_with_size_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == FEED_URL
        return httpx.Response(200, content=RSS_20.encode())

    http = httpx.Client(transport=httpx.MockTransport(handler))
    entries = RssFeedClient(HttpFetcher(http, 100_000), FEED_URL, DOMAINS).fetch()
    assert len(entries) == 2

    small = RssFeedClient(HttpFetcher(http, 100), FEED_URL, DOMAINS)
    with pytest.raises(SearchError, match="maior que o limite"):
        small.fetch()


def test_fetch_reports_http_errors():
    http = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503)))
    with pytest.raises(SearchError, match="HTTP 503"):
        RssFeedClient(HttpFetcher(http, 100_000), FEED_URL, DOMAINS).fetch()
