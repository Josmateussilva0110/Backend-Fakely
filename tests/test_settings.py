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
