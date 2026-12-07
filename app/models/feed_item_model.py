from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base

SOURCE_KEY_MAX_LENGTH = 50
TITLE_MAX_LENGTH = 500
URL_MAX_LENGTH = 2048
# O título normalizado entre espaços (" morre warren buffett ") para achar palavras pelo começo
SEARCH_TEXT_MAX_LENGTH = TITLE_MAX_LENGTH + 2


class FeedItem(Base):
    """Notícia lida do feed RSS de um veículo. Só título, link e data: o texto fica no site de origem."""

    __tablename__ = "feed_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_key: Mapped[str] = mapped_column(String(SOURCE_KEY_MAX_LENGTH), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH), nullable=False)
    url: Mapped[str] = mapped_column(String(URL_MAX_LENGTH), nullable=False, unique=True)
    search_text: Mapped[str] = mapped_column(String(SEARCH_TEXT_MAX_LENGTH), nullable=False)
    # Instante em UTC, para ordenar e expirar; o dia é o do fuso do veículo, como aparece no site
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    published_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
