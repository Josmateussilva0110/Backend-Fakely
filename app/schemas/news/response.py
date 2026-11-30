from datetime import date

from pydantic import BaseModel, ConfigDict

from app.schemas.common import UtcDateTime


class NewsSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str | None
    url: str | None
    source: str | None
    published_at: date | None
    created_at: UtcDateTime


class NewsResponse(NewsSummaryResponse):
    text: str
