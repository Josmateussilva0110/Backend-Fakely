from datetime import UTC, date, datetime, timedelta, timezone
from threading import Event

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.integrations.rss_feed_client import FeedEntry
from app.integrations.search_client import SearchError
from app.models.feed_item_model import FeedItem
from app.models.feed_item_repository import FeedItemRepository
from app.services.evidence_search_service import EvidenceSearchService
from app.services.feed_index_service import (
    FeedIndexSearchClient,
    FeedIngestionService,
    FeedRefresher,
    FeedSource,
    build_feed_sources,
    build_item,
    search_text_for,
)
from app.services.verification_config_service import VerificationSourceConfig

BRASILIA = timezone(timedelta(hours=-3))
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
FEED_SOURCE = VerificationSourceConfig(
    key="agencia_brasil",
    name="Agência Brasil",
    client="feed_index",
    search_url="https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml",
    allowed_domains=("agenciabrasil.ebc.com.br",),
)


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


class FakeFeedClient:
    def __init__(self, entries=(), error: Exception | None = None):
        self.entries = list(entries)
        self.error = error

    def fetch(self):
        if self.error is not None:
            raise self.error
        return self.entries


def entry(title: str, slug: str, published_at: datetime | None = None) -> FeedEntry:
    return FeedEntry(title, f"https://agenciabrasil.ebc.com.br/geral/noticia/{slug}", published_at)


def ingest(session_factory, settings, entries, source=FEED_SOURCE, now=NOW) -> dict[str, int]:
    service = FeedIngestionService(
        settings, [FeedSource(source, FakeFeedClient(entries))], session_factory, clock=lambda: now
    )
    return service.refresh()


def stored_titles(session_factory) -> list[str]:
    with session_factory() as db:
        return list(db.scalars(select(FeedItem.title).order_by(FeedItem.id)))


def test_search_text_is_normalized_between_spaces():
    assert search_text_for("Morre o investidor Warren Buffett, aos 96 anos") == (
        " morre o investidor warren buffett aos 96 anos "
    )


def test_build_item_keeps_the_local_day_and_stores_utc():
    # 22h30 de Brasília já é o dia seguinte em UTC: o dia mostrado continua o do veículo
    item = build_item("agencia_brasil", entry("Fato", "fato", datetime(2026, 12, 1, 22, 30, tzinfo=BRASILIA)), NOW)
    assert item.published_on == date(2026, 12, 1)
    assert item.published_at == datetime(2026, 12, 2, 1, 30, tzinfo=UTC)


def test_build_item_without_date_uses_fetch_time():
    item = build_item("agencia_brasil", entry("Fato", "fato"), NOW)
    assert item.published_at == NOW
    assert item.published_on == NOW.date()


def test_build_item_rejects_overlong_url():
    long_entry = FeedEntry("Fato", "https://agenciabrasil.ebc.com.br/" + "a" * 3000, NOW)
    assert build_item("agencia_brasil", long_entry, NOW) is None


def test_refresh_stores_only_new_items(session_factory, settings):
    first = [entry("Governo anuncia novo programa", "a", NOW), entry("Chuva atinge capital", "b", NOW)]
    assert ingest(session_factory, settings, first) == {"Agência Brasil": 2}
    # A mesma notícia de novo (e repetida no próprio feed) não duplica
    again = [entry("Chuva atinge capital", "b", NOW), entry("Nova notícia", "c", NOW), entry("Nova notícia", "c", NOW)]
    assert ingest(session_factory, settings, again) == {"Agência Brasil": 1}
    assert stored_titles(session_factory) == ["Governo anuncia novo programa", "Chuva atinge capital", "Nova notícia"]


def test_failed_feed_does_not_stop_the_others(session_factory, settings):
    broken = FeedSource(
        FEED_SOURCE.model_copy(update={"key": "poder360", "name": "Poder360"}),
        FakeFeedClient(error=SearchError("HTTP 503")),
    )
    working = FeedSource(FEED_SOURCE, FakeFeedClient([entry("Fato do dia", "f", NOW)]))
    service = FeedIngestionService(settings, [broken, working], session_factory, clock=lambda: NOW)
    assert service.refresh() == {"Poder360": -1, "Agência Brasil": 1}


def test_refresh_removes_items_past_retention(session_factory, settings):
    old = NOW - timedelta(days=settings.feed_index_retention_days + 1)
    ingest(session_factory, settings, [entry("Notícia antiga", "old", old), entry("Notícia nova", "new", NOW)])
    assert stored_titles(session_factory) == ["Notícia nova"]


def test_search_requires_every_word_by_its_beginning(session_factory, settings):
    ingest(
        session_factory,
        settings,
        [
            entry("Morreu o investidor Warren Buffett", "buffett", NOW - timedelta(minutes=30)),
            entry("Buffett doa ações para fundações", "doacao", NOW - timedelta(hours=1)),
            entry("Comorreu algo sem relação com Buffett", "sem-relacao", NOW),
        ],
    )
    client = FeedIndexSearchClient(session_factory, "agencia_brasil")
    # "morre" acha "Morreu" pelo começo da palavra, mas não "Comorreu"
    assert [r.title for r in client.search("buffett morre", 10)] == ["Morreu o investidor Warren Buffett"]
    # Acentos e maiúsculas não importam; mais recentes primeiro
    assert [r.title for r in client.search("BUFFETT", 10)][:2] == [
        "Comorreu algo sem relação com Buffett",
        "Morreu o investidor Warren Buffett",
    ]
    assert len(client.search("buffett", 1)) == 1


def test_search_returns_title_link_and_local_day_without_excerpt(session_factory, settings):
    ingest(session_factory, settings, [entry("Fato às 22h", "fato", datetime(2026, 12, 1, 22, 0, tzinfo=BRASILIA))])
    [result] = FeedIndexSearchClient(session_factory, "agencia_brasil").search("fato", 5)
    assert result.url == "https://agenciabrasil.ebc.com.br/geral/noticia/fato"
    assert result.excerpt == ""
    assert result.published_at == date(2026, 12, 1)


def test_search_filters_by_source_and_period(session_factory, settings):
    ingest(session_factory, settings, [entry("Eleição municipal", "a", datetime(2026, 10, 4, 12, tzinfo=UTC))])
    poder = FEED_SOURCE.model_copy(update={"key": "poder360", "name": "Poder360"})
    ingest(
        session_factory, settings, [FeedEntry("Eleição municipal", "https://www.poder360.com.br/e", NOW)], source=poder
    )
    client = FeedIndexSearchClient(session_factory, "agencia_brasil")
    assert len(client.search("eleicao", 10)) == 1
    assert client.search("eleicao", 10, (date(2026, 10, 1), date(2026, 10, 4)))
    assert client.search("eleicao", 10, (date(2026, 10, 5), date(2026, 10, 31))) == []


def test_search_treats_like_wildcards_as_text(session_factory, settings):
    ingest(session_factory, settings, [entry("Inflação sobe", "inflacao", NOW)])
    client = FeedIndexSearchClient(session_factory, "agencia_brasil")
    assert client.search("%", 10) == []
    assert FeedItemRepository(session_factory()).search("agencia_brasil", ["_nfla"], 10) == []


def test_search_with_no_words_returns_nothing(session_factory):
    assert FeedIndexSearchClient(session_factory, "agencia_brasil").search("  !!  ", 10) == []


def test_database_failure_becomes_search_error():
    def broken_session():
        raise OperationalError("SELECT", {}, Exception("banco fora do ar"))

    with pytest.raises(SearchError, match="índice de notícias"):
        FeedIndexSearchClient(broken_session, "agencia_brasil").search("buffett", 10)


def test_feed_sources_come_only_from_feed_index_entries(production_verification_config):
    sources = build_feed_sources(production_verification_config, fetcher=None)
    assert {s.config.client for s in sources} <= {"feed_index"}


def test_search_service_uses_the_index_only_with_a_database(settings, verification_config, rules, session_factory):
    config = verification_config.model_copy(update={"sources": (*verification_config.sources, FEED_SOURCE)})
    enabled = settings.model_copy(update={"feed_index_enabled": True})
    with_db = EvidenceSearchService.build(
        enabled, config, rules.stopwords, http_client=None, session_factory=session_factory
    )
    without_db = EvidenceSearchService.build(enabled, config, rules.stopwords, http_client=None)
    switched_off = EvidenceSearchService.build(
        settings.model_copy(update={"feed_index_enabled": False}),
        config,
        rules.stopwords,
        http_client=None,
        session_factory=session_factory,
    )
    try:
        assert "Agência Brasil" in with_db.provider_names
        assert "Agência Brasil" not in without_db.provider_names
        assert "Agência Brasil" not in switched_off.provider_names
    finally:
        for service in (with_db, without_db, switched_off):
            service.close()


def test_refresher_runs_at_start_and_stops(settings):
    ran = Event()

    class Ingestion:
        sources = ()

        def refresh(self):
            ran.set()
            raise RuntimeError("falha inesperada não derruba a tarefa")

    refresher = FeedRefresher(Ingestion(), interval_minutes=60)
    refresher.start()
    assert ran.wait(2)
    refresher.stop()
    assert not refresher._thread.is_alive()
