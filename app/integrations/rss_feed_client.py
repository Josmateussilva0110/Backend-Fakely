"""Leitura de feeds RSS (2.0 e 0.91) dos veículos: título, link e data de cada notícia."""

import html
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime

from app.integrations.search_client import HttpFetcher, SearchError, is_allowed_url

# Feed não precisa de DTD; recusar entidades declaradas fecha a porta para XML malicioso, além da proteção
# do próprio expat contra expansão em massa
FORBIDDEN_XML_MARKERS = (b"<!DOCTYPE", b"<!ENTITY")
# A Folha passa o link por um redirecionador: ".../rss091/*https://www1.folha.uol.com.br/..."
REDIRECT_TARGET_MARKER = "*http"


@dataclass(frozen=True)
class FeedEntry:
    title: str
    url: str
    # Com o fuso do veículo; None quando o feed não traz data
    published_at: datetime | None


class RssFeedClient:
    def __init__(self, fetcher: HttpFetcher, feed_url: str, allowed_domains: tuple[str, ...]):
        self.fetcher = fetcher
        self.feed_url = feed_url
        self.allowed_domains = allowed_domains

    def fetch(self) -> list[FeedEntry]:
        body = self.fetcher.get_bytes(self.feed_url, self.allowed_domains)
        return parse_feed(body, self.allowed_domains)


def parse_feed(body: bytes, allowed_domains: tuple[str, ...]) -> list[FeedEntry]:
    head = body[:2048].upper()
    if any(marker in head for marker in FORBIDDEN_XML_MARKERS):
        raise SearchError("Feed com DTD ou entidades declaradas")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as exc:
        raise SearchError("Feed não é XML válido") from exc
    entries = []
    for item in root.iter("item"):
        entry = parse_item(item, allowed_domains)
        if entry is not None:
            entries.append(entry)
    return entries


def parse_item(item: ET.Element, allowed_domains: tuple[str, ...]) -> FeedEntry | None:
    title = clean_text(item.findtext("title"))
    url = unwrap_redirect(clean_text(item.findtext("link")))
    # Link de outro domínio é descartado, como nos clientes de busca
    if not title or not is_allowed_url(url, allowed_domains):
        return None
    return FeedEntry(title=title, url=url, published_at=parse_rss_date(item.findtext("pubDate")))


def clean_text(value: str | None) -> str:
    # Alguns feeds escapam o HTML duas vezes ("&amp;apos;")
    return " ".join(html.unescape(value or "").split())


def unwrap_redirect(url: str) -> str:
    position = url.find(REDIRECT_TARGET_MARKER)
    return url[position + 1 :] if position >= 0 else url


def parse_rss_date(value: str | None) -> datetime | None:
    """Data no formato do RSS (RFC 822), com ou sem o dia da semana: "07 Dec 2026 06:00:00 -0300"."""
    if not value:
        return None
    try:
        return parsedate_to_datetime(value.strip())
    except (TypeError, ValueError, IndexError):
        return None
