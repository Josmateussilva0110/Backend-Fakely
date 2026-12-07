from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    app_name: str = "Fake News Detection API"
    app_version: str = "2.0.0"
    environment: Literal["development", "test", "production"] = "development"
    api_prefix: str = "/api/v1"
    # 127.0.0.1 por padrão: só aceita conexões da própria máquina
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False
    # Documentação fechada por padrão; habilite só em desenvolvimento
    docs_enabled: bool = False
    cors_origins: list[str] = []

    database_url: str

    # Chave das rotas administrativas (listagem de análises e /news); sem chave, elas ficam desabilitadas
    admin_api_key: SecretStr | None = None

    rate_limit_enabled: bool = True
    rate_limit_create: str = "10/minute"
    rate_limit_storage_uri: str = "memory://"
    # IPs dos proxies reversos (Nginx, Caddy) autorizados a informar o IP real em X-Forwarded-For.
    # Vazio: o cabeçalho é ignorado (senão qualquer cliente poderia forjar o IP e fugir do limite)
    trusted_proxies: list[str] = []
    # Plataformas sem IP fixo de proxy (Cloud Run): quantos proxies confiáveis acrescentam IPs no FIM do
    # X-Forwarded-For. O limite por IP lê a entrada N a partir da direita; o começo é do cliente e pode ser forjado.
    # 0 ignora o cabeçalho. Use isto OU trusted_proxies, nunca os dois
    forwarded_ip_hops: int = Field(0, ge=0)

    analysis_rules_path: Path = BASE_DIR / "app" / "data" / "analysis_rules.json"
    source_registry_path: Path = BASE_DIR / "app" / "data" / "source_registry.json"
    # Identifica a versão das regras de decisão gravada em cada análise (auditoria)
    analysis_version: str = "evidence-rules-10"
    max_text_length: int = 100_000
    # Abaixo deste número de palavras não há afirmação verificável (RN07)
    min_words: int = 5
    # Texto que é uma frase curta só ("Lula morreu?"): aceito a partir deste número de palavras de conteúdo.
    # Entre várias frases, continua valendo min_words (frases curtas soltas costumam ser comentário)
    short_text_min_content_words: int = 2
    claim_max_length: int = 500

    # Busca de evidências (provedores em app/data/verification_sources.json)
    verification_enabled: bool = True
    verification_sources_path: Path = BASE_DIR / "app" / "data" / "verification_sources.json"
    verification_user_agent: str = "FakeNewsDetectionMVP/1.0 (projeto academico)"
    verification_timeout_seconds: float = 5.0
    verification_max_redirects: int = 3
    verification_total_timeout_seconds: float = 12.0
    verification_max_response_bytes: int = 2_000_000
    # 10 e não 5: a matéria certa ficava logo abaixo dos 5 primeiros ("papa francisco morre vaticano" trazia
    # só o conclave). Com o piso de relevância das reportagens, a validação subiu sem erro grave novo
    verification_max_results: int = 10
    # Texto com várias afirmações: quantas são verificadas, na ordem (cada uma faz uma busca completa, em paralelo)
    multiple_claims_max_checked: int = 3
    # Buscas completas ao mesmo tempo (análises simultâneas e partes de um texto com várias afirmações).
    # Cada uma consulta todos os sites; com menos vagas, a espera na fila contava nos 12 s do limite total
    verification_concurrent_searches: int = Field(3, ge=1)
    verification_max_keywords: int = 4
    verification_min_keywords: int = 2
    # Google Fact Check Tools API (gratuita); sem chave, o provedor fica desativado
    google_fact_check_api_key: SecretStr | None = None
    google_fact_check_language_code: str = "pt-BR"
    # Consulta extra com a palavra principal e as N seguintes que não couberam na principal; 0 desliga.
    # Antes desligada (1 erro grave a mais na validação). Com o piso de relevância das reportagens, 3 subiu
    # o acerto nas verificáveis (validação sem data 19% -> 21%, 2026: 45% -> 47%) sem erro grave novo.
    # Custo: cada site pode fazer até 4 consultas; a extra e a da janela de data saem em paralelo com a principal
    verification_extra_query_keywords: int = 3

    # Evidências: relevância mínima para listar e para pesar na decisão
    evidence_min_relevance: float = 0.5
    evidence_min_overlap: int = 2
    # Fração dos nomes da afirmação, além do sujeito (sempre exigido), que a manchete precisa citar (para baixo)
    evidence_min_name_share: float = 0.5
    evidence_excerpt_max_length: int = 300
    evidence_outdated_after_days: int = 730
    # Reportagem só sustenta se publicada até N dias da data da notícia (ou da análise, sem data):
    # evita que "X é o novo técnico" seja confirmado pela passagem anterior do mesmo técnico.
    # 730 vem do ajuste (training/tuning/best_params.json): sem data, 60 dias barrava fatos de meses atrás
    evidence_support_window_days: int = 730
    decision_min_relevance: float = 0.7
    # Veredito de checagem ligado pelo modelo NLI ainda exige palavras em comum: abaixo disso as
    # checagens eram de outro assunto (cloroquina ligada a "Médicos por la Verdad...", 0,19 a 0,30)
    verdict_min_relevance: float = 0.4
    # Reportagem sustentada pelo modelo NLI também precisa de palavras em comum com a frase: com 0,25 de
    # relevância, "EUA decidem taxar produtos do Brasil após investigação sobre Pix" (0,88 no modelo)
    # sustentava "o governo vai taxar o Pix". Nos pares rotulados, 0,3 tirou 4 ligações erradas e 3 certas
    report_min_relevance: float = 0.3
    # Checagem das APIs (alegação julgada pronta): fração mínima das palavras da afirmação que a alegação
    # precisa citar. "STF liberou a maconha" (falso) não desmente "STF liberou o porte de maconha para uso pessoal"
    verdict_min_claim_coverage: float = 0.7
    # Manchete praticamente igual à afirmação: sustenta mesmo quando o modelo NLI discorda
    # (ele deu 0,48 para "Vini Jr faz hat-trick e Brasil encerra 2026 com 7 a 0 sobre Singapura" contra ela mesma)
    evidence_identical_relevance: float = 0.95
    # Suficiência: fontes independentes necessárias para concluir
    decision_min_supporting_sources: int = 1
    decision_min_contradicting_sources: int = 1
    # Confiança alta: ao menos N fontes independentes concordam, nenhuma discorda e todas responderam
    confidence_high_min_sources: int = 2

    # Índice local dos feeds RSS (fontes "feed_index" em verification_sources.json). Guarda só título, link
    # e data. Os feeds menores trazem ~10 notícias (1 a 7 h): lidos a cada 30 min, nada se perde
    feed_index_enabled: bool = True
    feed_index_refresh_minutes: float = Field(30.0, gt=0)
    # Notícias mais antigas que isso saem do índice; igual à janela em que uma reportagem sustenta a afirmação
    feed_index_retention_days: int = Field(730, ge=1)

    # Inferência textual (NLI): decide quando uma reportagem sustenta a afirmação.
    # Desligado, volta a valer só a semelhança de palavras (decision_min_relevance)
    nli_enabled: bool = True
    nli_model_repo: str = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
    nli_model_revision: str = "b5113eb38ab63efdd7f280f8c144ea8b13f978ce"
    nli_model_file: str = "onnx/model.onnx"
    nli_cache_dir: Path = BASE_DIR / ".models"
    nli_max_tokens: int = 256
    # 0,5 vem do ajuste (training/tuning/best_params.json), sem erro grave a mais na validação
    nli_min_entailment: float = 0.5
    # O modelo usa todos os núcleos da CPU: inferências em paralelo só disputariam o processador
    nli_max_concurrent: int = 1
    nli_queue_timeout_seconds: float = 30.0

    # Classe gramatical (spaCy) para escolher as palavras-chave da busca: substantivos antes de adjetivos.
    # Desligado, volta a valer só a regra da letra maiúscula
    pos_tagger_enabled: bool = True
    pos_tagger_model: str = "pt_core_news_sm"
    # Frases já marcadas guardadas em memória (a mesma frase é marcada várias vezes por análise); 0 desliga
    pos_tagger_cache_max_entries: int = Field(4096, ge=0)

    # Leitura da página quando o usuário envia só a URL (com proteção contra SSRF)
    page_fetch_enabled: bool = True
    page_fetch_timeout_seconds: float = 8.0
    page_fetch_max_bytes: int = 3_000_000
    page_fetch_max_redirects: int = 3

    default_page_size: int = 20
    max_page_size: int = 100

    analysis_cache_ttl_seconds: int = 3600
    analysis_cache_max_entries: int = 1024
    # Resultado com alguma fonte fora do ar: por padrão não entra no cache (tenta de novo no próximo pedido).
    # Numa apresentação, alguns minutos evitam refazer a mesma análise a cada clique; 0 desliga
    analysis_cache_partial_ttl_seconds: int = Field(0, ge=0)
    # Análises novas calculadas ao mesmo tempo (resultado do cache não conta). Cada uma faz buscas e usa o
    # modelo NLI, que atende uma por vez: acima disso a espera só cresce e a tela parece travada.
    # Igual a verification_concurrent_searches: uma análise a mais esperaria a vez da busca e as fontes
    # estourariam o tempo (resultado parcial). Textos com várias afirmações ainda buscam as partes em
    # paralelo (multiple_claims_max_checked), então sob carga esse limite pode ser passado
    analysis_max_concurrent: int = Field(3, ge=1)
    # Quanto uma análise nova espera por vaga antes de receber 503 ("tente de novo em instantes")
    analysis_queue_timeout_seconds: float = Field(10.0, ge=0)
    # Quanto um pedido igual a outro em andamento espera o resultado dele antes de receber 503
    analysis_wait_timeout_seconds: float = Field(45.0, gt=0)

    @model_validator(mode="after")
    def single_forwarded_ip_source(self) -> "Settings":
        # Com os dois, o uvicorn já trocaria o IP do cliente e a contagem de saltos leria a entrada errada
        if self.trusted_proxies and self.forwarded_ip_hops:
            raise ValueError("Use TRUSTED_PROXIES ou FORWARDED_IP_HOPS, não os dois.")
        return self

    @field_validator("admin_api_key", "google_fact_check_api_key", mode="before")
    @classmethod
    def blank_secret_is_none(cls, value: object) -> object:
        # "CHAVE=" em branco no .env vira None: senão a chave vazia valeria como configurada
        if isinstance(value, str) and not value.strip():
            return None
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
