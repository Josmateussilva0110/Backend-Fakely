"""Atualiza o índice dos feeds RSS uma vez, sem subir a API: python -m app.refresh_feeds

A API já atualiza sozinha a cada FEED_INDEX_REFRESH_MINUTES; este comando serve para a primeira carga
e para quem prefere agendar a leitura no sistema (cron, Agendador de Tarefas).
"""

import logging
import sys

import httpx

from app.core.config import get_settings
from app.main import build_feed_refresher


def main() -> int:
    settings = get_settings()
    with httpx.Client(
        timeout=settings.verification_timeout_seconds,
        follow_redirects=True,
        max_redirects=settings.verification_max_redirects,
        headers={"User-Agent": settings.verification_user_agent},
    ) as http_client:
        refresher = build_feed_refresher(settings, http_client)
        if refresher is None:
            logging.getLogger("app").warning("Índice de feeds desligado ou sem feeds configurados")
            return 1
        added = refresher.ingestion.refresh()
    # Código de saída diferente de zero se algum feed falhou, para o agendador avisar
    return 1 if any(count < 0 for count in added.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
