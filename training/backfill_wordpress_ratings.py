"""Põe nas buscas gravadas a classificação que o cliente WordPress lê das categorias do post.

Fontes com `rating_categories` (o E-farsas) passaram a trazer o veredito da categoria. As buscas gravadas
antes disso não têm o campo; em vez de refazer todas (--refresh muda também os resultados dos outros sites),
consulta só as categorias dos posts já gravados, em lotes, e preenche `rating`. Os resultados não mudam.

    python -m training.backfill_wordpress_ratings
"""

import json
import sys
import time
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.integrations.search_client import is_allowed_url
from app.integrations.wordpress_search_client import rating_from_categories
from app.services.verification_config_service import VerificationSourceConfig, load_verification_config
from training.evaluate_verification import CACHE_PATH

# Slugs por requisição: a URL fica abaixo dos limites dos servidores
BATCH_SIZE = 40
# Pausa entre requisições, para não sobrecarregar o site
PAUSE_SECONDS = 0.5
# Um lote de 40 posts demora mais que uma busca comum
REQUEST_TIMEOUT_SECONDS = 20


def post_slug(url: str) -> str:
    return [part for part in urlparse(url).path.split("/") if part][-1].removesuffix(".html")


def fetch_categories(client: httpx.Client, source: VerificationSourceConfig, slugs: list[str]) -> dict[str, object]:
    categories: dict[str, object] = {}
    for start in range(0, len(slugs), BATCH_SIZE):
        batch = slugs[start : start + BATCH_SIZE]
        params = {"slug": ",".join(batch), "per_page": 100, "_fields": "link,slug,categories"}
        response = client.get(str(source.search_url), params=params)
        response.raise_for_status()
        for post in response.json():
            if is_allowed_url(str(post.get("link", "")), source.allowed_domains):
                categories[post["slug"]] = post.get("categories")
        time.sleep(PAUSE_SECONDS)
    return categories


def backfill(data: dict[str, list[dict]], source: VerificationSourceConfig, categories: dict[str, object]) -> int:
    filled = 0
    for key, results in data.items():
        if not key.startswith(f"{source.key}|"):
            continue
        for result in results:
            rating = rating_from_categories(categories.get(post_slug(result["url"])), source.rating_categories)
            if rating is not None and result.get("rating") != rating:
                result["rating"] = rating
                filled += 1
    return filled


def main() -> None:
    settings = get_settings()
    config = load_verification_config(settings.verification_sources_path)
    data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    headers = {"User-Agent": settings.verification_user_agent}
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS, headers=headers) as client:
        for source in config.sources:
            if source.client != "wordpress" or not source.rating_categories:
                continue
            urls = {r["url"] for key, results in data.items() if key.startswith(f"{source.key}|") for r in results}
            slugs = sorted({post_slug(url) for url in urls})
            categories = fetch_categories(client, source, slugs)
            filled = backfill(data, source, categories)
            print(
                f"{source.name}: {len(slugs)} posts, {len(categories)} com resposta, {filled} preenchidos",
                file=sys.stderr,
            )
    # Mesmo formato do SearchStore.save
    CACHE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
