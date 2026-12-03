"""Baixa o modelo NLI para o cache configurado, sem carregá-lo: python -m app.ml.download_model

Usado no build da imagem Docker, para o contêiner já subir com o modelo e não baixar 1,1 GB a cada partida.
"""

import logging

from app.core.config import get_settings
from app.ml.entailment_model import download_model_files

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
logger = logging.getLogger("app")


def main() -> None:
    settings = get_settings()
    files = download_model_files(
        settings.nli_model_repo, settings.nli_model_revision, settings.nli_model_file, settings.nli_cache_dir
    )
    for name, path in files.items():
        logger.info("%s: %s", name, path)


if __name__ == "__main__":
    main()
