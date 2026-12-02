import pytest
from sqlalchemy import select

from app.core.dependencies import get_content_extraction_service, get_verification_service
from app.main import app
from app.models.news_analysis_model import NewsAnalysis
from app.services.content_extraction_service import ContentExtractionService
from tests.conftest import ADMIN_HEADERS, NEUTRAL_TEXT, SENSATIONAL_TEXT
from tests.fakes import FakeSearchService, make_outcome, make_result
from tests.services.test_content_extraction_service import PARAGRAPH, FakeWebPageClient

URL = "/api/v1/news-analyses"
TITLE = "Ivermectina tem 70% de eficácia contra a Covid, diz estudo"
LUPA_FALSE = make_result(
    "É falso que a ivermectina tenha 70% de eficácia contra a Covid", "https://www.agencialupa.org/checagem/x"
)


@pytest.fixture
def with_search(make_verification_service, verification_config):
    """Usa o pipeline com busca falsa; devolve o FakeSearchService para os testes ajustarem."""

    def install(results: dict, failed: tuple = ()) -> FakeSearchService:
        search = FakeSearchService(make_outcome(verification_config, results, failed))
        service = make_verification_service(search)
        app.dependency_overrides[get_verification_service] = lambda: service
        return search

    return install


def create(client, **payload):
    return client.post(URL, json={"text": SENSATIONAL_TEXT, **payload})


def test_health_and_security_headers(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_docs_disabled(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_create_returns_report_with_evidences(client, with_search):
    with_search({"lupa": [LUPA_FALSE]})
    response = client.post(URL, json={"text": NEUTRAL_TEXT, "title": TITLE, "source": "blogqualquer.net"})
    assert response.status_code == 201
    body = response.json()
    assert response.headers["Location"].endswith(f"{URL}/{body['id']}")
    result = body["result"]
    assert result["classification"] == "likely_false"
    assert result["label"] == "Possivelmente falsa"
    assert "Agência Lupa" in result["justification"]
    assert result["contradicting_sources"] == 1 and result["supporting_sources"] == 0
    # Uma fonte só: confiança média (nível com regra visível, nunca probabilidade)
    assert result["confidence"] == "medium" and result["confidence_label"] == "Média"
    assert "probability_fake" not in body and "probability" not in result
    assert body["claim"] == TITLE
    assert body["intent"] == "claim"
    assert body["intent_label"] == "Afirmação"
    assert body["verification"]["status"] == "complete"
    assert body["warnings"]["source_assessment"] == {
        "domain": "blogqualquer.net",
        "recognized": False,
        "name": None,
        "category": None,
    }
    assert body["evidences"]["supporting"] == []
    evidence = body["evidences"]["contradicting"][0]
    assert evidence["url"] == LUPA_FALSE.url
    assert evidence["category"] == "fact_checker"
    assert evidence["scores"]["relevance"] >= 0.7
    assert "organization" not in evidence and "retrieved_via" not in evidence
    assert body["disclaimer"]

    stored = client.get(f"{URL}/{body['id']}").json()
    assert stored["evidences"] == body["evidences"]
    assert stored["news"]["id"] == body["news"]["id"]


def test_fact_check_api_rating_is_returned_stored_and_cited(client, with_search):
    with_search({"google_fact_check": [make_result(
        TITLE, "https://www.aosfatos.org/noticias/x/", rating="Falso", publisher_name="Aos Fatos",
    )]})
    body = client.post(URL, json={"text": NEUTRAL_TEXT, "title": TITLE}).json()
    assert body["result"]["classification"] == "likely_false"
    evidence = body["evidences"]["contradicting"][0]
    assert evidence["source_name"] == "Aos Fatos"
    assert evidence["rating"] == "Falso"
    assert 'classificada como "Falso"' in body["result"]["justification"]
    assert client.get(f"{URL}/{body['id']}").json()["evidences"] == body["evidences"]


def test_without_evidence_result_is_inconclusive(client, with_search):
    with_search({"lupa": []})
    body = create(client).json()
    assert body["result"]["classification"] == "inconclusive"
    assert body["result"]["confidence"] == "low"
    assert body["warnings"]["style_indicators"]
    assert body["evidences"] == {"supporting": [], "contradicting": []}


def test_only_decisive_links_are_returned_but_all_are_stored(client, with_search, db_session):
    # Sobre o assunto, mas não confirma nem contradiz: fica no banco, fora da resposta
    related = make_result(
        "Ivermectina volta a ser debatida em estudo sobre Covid",
        "https://www1.folha.uol.com.br/equilibrioesaude/ivermectina.shtml",
    )
    with_search({"lupa": [LUPA_FALSE], "folha": [related]})
    body = client.post(URL, json={"text": NEUTRAL_TEXT, "title": TITLE}).json()
    returned = [e["url"] for group in body["evidences"].values() for e in group]
    assert returned == [LUPA_FALSE.url]
    stored = db_session.scalar(select(NewsAnalysis).where(NewsAnalysis.public_id == body["id"]))
    assert {e.url: e.stance for e in stored.evidences} == {LUPA_FALSE.url: "contradicts", related.url: "neutral"}


def test_search_disabled_is_inconclusive(client):
    body = create(client).json()
    assert body["result"]["classification"] == "inconclusive"
    assert body["verification"]["status"] == "skipped"


def test_create_from_url_only(client, with_search):
    with_search({"lupa": []})
    service = ContentExtractionService(FakeWebPageClient(), 10_000)
    app.dependency_overrides[get_content_extraction_service] = lambda: service
    body = client.post(URL, json={"url": "https://g1.globo.com/saude/boletim.ghtml"}).json()
    news = client.get(f"/api/v1/news/{body['news']['id']}", headers=ADMIN_HEADERS).json()
    assert news["text"] == PARAGRAPH
    assert news["title"] == "Boletim de vacinação é divulgado"
    assert news["published_at"] == "2026-10-05"


def test_url_that_cannot_be_read_returns_422(client):
    service = ContentExtractionService(None, 10_000)
    app.dependency_overrides[get_content_extraction_service] = lambda: service
    response = client.post(URL, json={"url": "http://127.0.0.1/admin"})
    assert response.status_code == 422
    assert client.get(URL, headers=ADMIN_HEADERS).json()["total"] == 0


@pytest.mark.parametrize(("payload", "field", "message"), [
    ({"title": "Só título"}, None, "Informe o texto ou a URL da notícia."),
    ({"text": ""}, "text", None),
    ({"text": "    "}, "text", None),
    # O cliente nunca define o resultado
    ({"text": SENSATIONAL_TEXT, "classification": "likely_true"}, "classification", "Campo não permitido."),
    # Mensagens em português
    ({"text": "texto", "url": "nao-e-url"}, "url", "URL inválida."),
    ({"text": SENSATIONAL_TEXT, "published_at": "2999-01-01"}, None, None),
])
def test_create_rejects_invalid_payload(client, payload, field, message):
    response = client.post(URL, json=payload)
    assert response.status_code == 422
    errors = response.json()["errors"]
    if field:
        assert field in {e["field"] for e in errors}
    if message:
        assert message in {e["message"] for e in errors}
    assert client.get(URL, headers=ADMIN_HEADERS).json()["total"] == 0  # RN08: nada foi analisado/salvo


def test_list_paginates_and_filters(client, with_search):
    with_search({"lupa": [LUPA_FALSE]})
    for _ in range(3):
        client.post(URL, json={"text": NEUTRAL_TEXT, "title": TITLE})
    with_search({"lupa": []})
    create(client)

    page = client.get(URL, params={"page_size": 2, "classification": "likely_false"}, headers=ADMIN_HEADERS).json()
    assert page["total"] == 3
    assert page["pages"] == 2
    assert len(page["items"]) == 2
    assert "evidences" not in page["items"][0]
    assert page["items"][0]["result"]["label"]
    assert page["items"][0]["news"]["title"] == TITLE


@pytest.mark.parametrize(("params", "message"), [
    ({"page_size": 1000}, "Deve ser menor ou igual a 100."),
    # Ordenação só pela lista branca; parâmetros desconhecidos são rejeitados
    ({"order_by": "classification"}, None),
    ({"unknown": "x"}, None),
])
def test_list_rejects_invalid_params(client, params, message):
    response = client.get(URL, params=params, headers=ADMIN_HEADERS)
    assert response.status_code == 422
    if message:
        assert response.json()["errors"][0]["message"] == message


def test_get_missing_returns_404(client):
    response = client.get(f"{URL}/naoexiste")
    assert response.status_code == 404
    assert response.json()["detail"] == "Análise não encontrada."


def test_list_requires_admin_key(client):
    # A listagem mostra textos enviados por outras pessoas
    create(client)
    for headers in ({}, {"X-API-Key": "wrong"}):
        response = client.get(URL, headers=headers)
        assert response.status_code == 403
        assert response.json()["detail"] == "Acesso negado."
    assert client.get(URL, headers=ADMIN_HEADERS).json()["total"] == 1


def test_analysis_opens_only_by_public_id(client, db_session):
    body = create(client).json()
    stored = db_session.scalar(select(NewsAnalysis).where(NewsAnalysis.public_id == body["id"]))
    # Identificador aleatório e longo; o id sequencial não sai na resposta e não abre a análise
    assert len(body["id"]) >= 22 and body["id"] != str(stored.id)
    assert client.get(f"{URL}/{body['id']}").status_code == 200
    assert client.get(f"{URL}/{stored.id}").status_code == 404
    assert create(client).json()["id"] != body["id"]


@pytest.mark.parametrize("public_id", ["a" * 33, "abc.def", "abc def", "%2e%2e"])
def test_malformed_public_id_is_rejected(client, public_id):
    assert client.get(f"{URL}/{public_id}").status_code == 422


def test_open_question_is_explained_in_the_response(client, with_search):
    search = with_search({"lupa": []})
    body = client.post(URL, json={"text": "Quem ganhou a eleição para presidente em 2022?"}).json()
    assert body["intent"] == "open_question"
    assert body["intent_label"] == "Pergunta aberta"
    assert body["claim"] is None
    assert body["result"]["classification"] == "inconclusive"
    assert "pergunta aberta" in body["result"]["justification"]
    assert search.calls == 0


def test_dates_are_utc_whether_read_from_memory_or_database(client, with_search, db_session):
    # O SQLite devolve a data sem fuso; o objeto em memória, com. A resposta precisa sair igual nos dois casos
    with_search({"lupa": [LUPA_FALSE]})
    body = client.post(URL, json={"text": NEUTRAL_TEXT, "title": TITLE}).json()
    db_session.expire_all()
    stored = client.get(f"{URL}/{body['id']}").json()
    assert stored["evidences"] == body["evidences"]
    assert stored["analyzed_at"] == body["analyzed_at"]
    assert body["analyzed_at"].endswith("Z")
    assert body["evidences"]["contradicting"][0]["accessed_at"].endswith("Z")
