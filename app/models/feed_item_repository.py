from collections.abc import Sequence
from datetime import date, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.feed_item_model import FeedItem

LIKE_ESCAPE = "\\"


def escape_like(value: str) -> str:
    # As palavras vêm do texto do usuário: % e _ não podem virar curinga
    return value.replace(LIKE_ESCAPE, LIKE_ESCAPE * 2).replace("%", r"\%").replace("_", r"\_")


class FeedItemRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_existing_urls(self, urls: Sequence[str]) -> set[str]:
        if not urls:
            return set()
        return set(self.db.scalars(select(FeedItem.url).where(FeedItem.url.in_(urls))))

    def add_all(self, items: Sequence[FeedItem]) -> None:
        self.db.add_all(items)
        self.db.flush()

    def search(
        self,
        source_key: str,
        words: Sequence[str],
        limit: int,
        published_from: date | None = None,
        published_to: date | None = None,
    ) -> list[FeedItem]:
        """Itens do veículo cujo título tem todas as palavras (cada uma pelo começo), mais recentes primeiro."""
        conditions = [FeedItem.source_key == source_key]
        # search_text começa e termina com espaço: " morre" acha "morre" e "morreu", mas não "comorre"
        conditions += [FeedItem.search_text.like(f"% {escape_like(word)}%", escape=LIKE_ESCAPE) for word in words]
        if published_from is not None:
            conditions.append(FeedItem.published_on >= published_from)
        if published_to is not None:
            conditions.append(FeedItem.published_on <= published_to)
        query = select(FeedItem).where(*conditions).order_by(FeedItem.published_at.desc()).limit(limit)
        return list(self.db.scalars(query))

    def delete_published_before(self, cutoff: datetime) -> int:
        result = self.db.execute(delete(FeedItem).where(FeedItem.published_at < cutoff))
        return result.rowcount or 0
