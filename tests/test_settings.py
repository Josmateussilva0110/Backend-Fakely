import pytest

from app.core.config import Settings


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_secrets_count_as_not_configured(blank):
    # "CHAVE=" em branco no .env não pode valer como chave: o admin aceitaria um X-API-Key vazio
    settings = Settings(admin_api_key=blank, google_fact_check_api_key=blank)
    assert settings.admin_api_key is None
    assert settings.google_fact_check_api_key is None


def test_filled_secret_is_kept():
    settings = Settings(google_fact_check_api_key="abc")
    assert settings.google_fact_check_api_key.get_secret_value() == "abc"


def test_response_dates_are_always_utc():
    from datetime import UTC, datetime, timedelta, timezone

    from app.schemas.common import as_utc

    assert as_utc(datetime(2026, 10, 6)) == datetime(2026, 10, 6, tzinfo=UTC)
    brasilia = timezone(timedelta(hours=-3))
    assert as_utc(datetime(2026, 10, 6, 9, tzinfo=brasilia)) == datetime(2026, 10, 6, 12, tzinfo=UTC)
