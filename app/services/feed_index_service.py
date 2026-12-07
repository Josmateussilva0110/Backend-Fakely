"""Índice local dos feeds RSS: atualização periódica e busca, no lugar da busca no site do veículo.

Serve aos veículos sem API de busca cujos termos permitem ler o feed (conferidos em 07/12/2026: Agência
Brasil, Folha e Poder360). Guarda só título, link e data; o texto continua no site de origem.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Event, Thread

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.database.session import SessionFactory, session_scope
from app.integrations.rss_feed_client import FeedEntry, RssFeedClient
from app.integrations.search_client import HttpFetcher, Period, SearchError, SearchResult
from app.models.feed_item_model import SEARCH_TEXT_MAX_LENGTH, TITLE_MAX_LENGTH, URL_MAX_LENGTH, FeedItem
from app.models.feed_item_repository import FeedItemRepository
from app.services.text_processing_service import normalize_text, tokenize
from app.services.verification_config_service import VerificationConfig, VerificationSourceConfig

logger = logging.getLogger(__name__)

FEED_INDEX_CLIENT = "feed_index"
SECONDS_PER_MINUTE = 60
# Na parada da API, quanto esperar a atualização em andamento terminar
REFRESHER_STOP_TIMEOUT_SECONDS = 5.0

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def search_text_for(title: str) -> str:
    # Mesma normalização das palavras-chave (minúsculas, sem acento), entre espaços para achar pelo começo
    return f" {' '.join(tokenize(normalize_text(title)))} "[:SEARCH_TEXT_MAX_LENGTH]


class FeedIndexSearchClient:
    """Busca no índice local, com o mesmo contrato dos clientes que consultam os sites."""

    supports_period = True

    def __init__(self, session_factory: SessionFactory, source_key: str):
        self.session_factory = session_factory
        self.source_key = source_key

    def search(self, query: str, limit: int, period: Period | None = None) -> list[SearchResult]:
        words = tokenize(normalize_text(query))
        if not words:
            return []
        published_from, published_to = period if period is not None else (None, None)
        try:
            with session_scope(self.session_factory) as db:
                items = FeedItemRepository(db).search(self.source_key, words, limit, published_from, published_to)
                return [to_search_result(item) for item in items]
        except SQLAlchemyError as exc:
            # Banco fora do ar conta como fonte com falha: a análise segue com as outras
            raise SearchError(f"Falha ao consultar o índice de notícias ({self.source_key})") from exc


def to_search_result(item: FeedItem) -> SearchResult:
    # Sem trecho: o índice só guarda o título, que é o que o modelo compara com a afirmação
    return SearchResult(title=item.title, url=item.url, excerpt="", published_at=item.published_on)


@dataclass(frozen=True)
class FeedSource:
    config: VerificationSourceConfig
    client: RssFeedClient


def build_feed_sources(config: VerificationConfig, fetcher: HttpFetcher) -> list[FeedSource]:
    return [
        FeedSource(source, RssFeedClient(fetcher, str(source.search_url), source.allowed_domains))
        for source in config.sources
        if source.client == FEED_INDEX_CLIENT
    ]


class FeedIngestionService:
    """Lê os feeds e guarda as notícias novas; um feed fora do ar não impede os outros."""

    def __init__(
        self,
        settings: Settings,
        sources: Sequence[FeedSource],
        session_factory: SessionFactory,
        clock: Clock = utc_now,
    ):
        self.settings = settings
        self.sources = sources
        self.session_factory = session_factory
        self.clock = clock

    def refresh(self) -> dict[str, int]:
        """Notícias novas por veículo (-1 quando o feed falhou)."""
        now = self.clock()
        added = {source.config.name: self._refresh_source(source, now) for source in self.sources}
        removed = self._prune(now)
        logger.info(
            "Feeds RSS: %s; %d antigas removidas",
            ", ".join(f"{name} {count if count >= 0 else 'falhou'}" for name, count in added.items()),
            removed,
        )
        return added

    def _refresh_source(self, source: FeedSource, now: datetime) -> int:
        try:
            entries = source.client.fetch()
        except SearchError as exc:
            logger.warning("Falha ao ler o feed de %s: %s", source.config.name, exc)
            return -1
        try:
            with session_scope(self.session_factory) as db:
                return self._store(FeedItemRepository(db), source.config.key, entries, now)
        except SQLAlchemyError:
            # Inclui duas atualizações gravando o mesmo link ao mesmo tempo: a próxima completa
            logger.exception("Falha ao gravar o feed de %s", source.config.name)
            return -1

    @staticmethod
    def _store(repository: FeedItemRepository, source_key: str, entries: Sequence[FeedEntry], now: datetime) -> int:
        candidates: dict[str, FeedItem] = {}
        for entry in entries:
            item = build_item(source_key, entry, now)
            if item is not None:
                candidates.setdefault(item.url, item)
        existing = repository.find_existing_urls(list(candidates))
        new_items = [item for url, item in candidates.items() if url not in existing]
        repository.add_all(new_items)
        return len(new_items)

    def _prune(self, now: datetime) -> int:
        cutoff = now - timedelta(days=self.settings.feed_index_retention_days)
        try:
            with session_scope(self.session_factory) as db:
                return FeedItemRepository(db).delete_published_before(cutoff)
        except SQLAlchemyError:
            logger.exception("Falha ao remover notícias antigas do índice")
            return 0


def build_item(source_key: str, entry: FeedEntry, now: datetime) -> FeedItem | None:
    if len(entry.url) > URL_MAX_LENGTH:
        return None
    # Sem data no feed, vale a hora em que a notícia apareceu nele (os feeds trazem só as últimas)
    published = entry.published_at or now
    if published.tzinfo is None:
        published = published.replace(tzinfo=UTC)
    title = entry.title[:TITLE_MAX_LENGTH]
    return FeedItem(
        source_key=source_key,
        title=title,
        url=entry.url,
        search_text=search_text_for(title),
        published_at=published.astimezone(UTC),
        # O dia no fuso do veículo: uma notícia das 22 h de Brasília não muda de data
        published_on=published.date(),
        fetched_at=now,
    )


class FeedRefresher:
    """Atualiza o índice em segundo plano enquanto a API roda: na partida e depois a cada intervalo."""

    def __init__(self, ingestion: FeedIngestionService, interval_minutes: float):
        self.ingestion = ingestion
        self.interval_seconds = interval_minutes * SECONDS_PER_MINUTE
        self._stop = Event()
        self._thread = Thread(target=self._run, name="feed-refresher", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(REFRESHER_STOP_TIMEOUT_SECONDS)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.ingestion.refresh()
            except Exception:
                # Um erro inesperado não pode parar as próximas atualizações
                logger.exception("Falha ao atualizar o índice de feeds")
            if self._stop.wait(self.interval_seconds):
                return
