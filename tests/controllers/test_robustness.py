"""Qualquer texto que o usuário colar recebe uma resposta coerente: nunca erro 500.

Cada entrada passa pela API inteira (validação, frase, intenção, evidências, decisão, relatório e banco),
com uma busca falsa que devolve resultados genéricos. As entradas inválidas saem com 422 no formato único.
"""

import pytest

from app.core.config import get_settings
from app.core.dependencies import get_verification_service
from app.main import app
from tests.conftest import ADMIN_HEADERS
from tests.fakes import FakeSearchService, make_outcome, make_result

URL = "/api/v1/news-analyses"
CLASSIFICATIONS = {"likely_true", "likely_false", "inconclusive"}
GENERIC_RESULTS = {
    "folha": [make_result("Governo anuncia medidas para a economia", "https://www1.folha.uol.com.br/a.shtml")],
    "boatos": [make_result("É falso que vacina tenha chip #boato", "https://www.boatos.org/b.html")],
}
LONG_TEXT = "O governo anunciou hoje novas medidas econômicas para o país. " * 1500

# Textos que um usuário real pode colar; todos devem ser aceitos e analisados
ACCEPTED = {
    "uma letra": "a",
    "só emojis": "😱😱😱🔥🔥🔥 👇👇",
    "só um link": "https://www.instagram.com/p/C1abc2def3/",
    "só números": "123 456 789 2026",
    "só palavras vazias": "o a de que e do da em um",
    "risada": "kkkkkkkkkkkkkkkkkkkkkkkkkkkk",
    "pergunta curta": "Lula morreu?",
    "pergunta aberta": "Quem ganhou o jogo do Flamengo ontem?",
    "opinião": "Eu acho que esse governo é o pior da história, ninguém aguenta mais.",
    "previsão": "O dólar vai passar de 10 reais até o fim do ano, guardem dinheiro.",
    "tudo em maiúsculas": "URGENTE!!! O GOVERNO VAI CONFISCAR A POUPANÇA DE TODO MUNDO AMANHÃ!!!",
    "tudo em minúsculas sem pontuação": "governo vai taxar o pix a partir de janeiro quem fizer transferencia paga",
    "sem acentos": "nao e verdade que a vacina causa autismo nas criancas segundo o ministerio",
    "com erros de digitação": "o goveno vai tacha o pics de todo mundu a partir de janero",
    "inglês": "Breaking: the WHO declared a new global pandemic this morning.",
    "espanhol": "El gobierno de Brasil anunció que cerrará todas las iglesias el próximo mes.",
    "chinês": "新冠疫苗含有芯片，可以追踪人们的位置。",
    "árabe": "الحكومة البرازيلية ستغلق جميع الكنائس الشهر المقبل",
    "HTML colado": "<script>alert(1)</script><p>O <b>STF</b> condenou Bolsonaro a 27 anos de prisão.</p>",
    "formatação do WhatsApp": "*URGENTE* _compartilhem_ ~antes que apaguem~ ```o governo vai taxar o pix```",
    "corrente encaminhada": (
        "Encaminhada com frequência\nGente, minha cunhada que trabalha no banco falou:\n\n"
        "a partir de segunda o governo vai bloquear a poupança de todo mundo!!!\n\nREPASSEM"
    ),
    "várias afirmações": "O PT vai fechar as igrejas, distribuir mamadeira erótica nas creches e acabar com o Pix.",
    "datas e valores": "No dia 14/11/2026 às 15h30 a Receita vai cobrar R$ 5.000,00 de quem fez Pix, 50% a mais.",
    "emoji entre as palavras": "O 👉 governo 💰 vai 🚫 taxar 📱 o Pix 😡 amanhã",
    "caracteres invisíveis": "O​ governo​ vai taxar﻿ o‍ Pix",
    "caracteres de controle": "O governo\x07 vai\x1b taxar o Pix\x00 amanhã",
    "palavra enorme": "a" * 5000,
    "texto no limite": LONG_TEXT[: get_settings().max_text_length],
    "cara de SQL": "'; DROP TABLE news; -- o governo vai taxar o pix",
    "cara de JSON": '{"noticia": "o governo vai taxar o pix", "fonte": "whatsapp"}',
    "receita de bolo": "Misture 2 xícaras de farinha, 3 ovos e 1 copo de leite. Asse por 40 minutos.",
    "piada": "Por que a galinha atravessou a rua? Para chegar do outro lado kkkk",
    "link e texto": "Vejam isso https://bit.ly/3xyz o governo vai taxar o pix a partir de amanhã",
    "só pontuação": "!!! ??? ... ,,, ;;;",
}

# Entradas inválidas: 422 com a mensagem no formato único
REJECTED = {
    "texto vazio": {"text": ""},
    "só espaços": {"text": "   \n\t  "},
    "só caracteres invisíveis": {"text": "\u200b\u200b\x00\ufeff"},
    "sem texto e sem link": {"title": "Só o título"},
    "texto acima do limite": {"text": "a" * (get_settings().max_text_length + 1)},
    "texto que não é texto": {"text": 12345},
    "lista no lugar do texto": {"text": ["o governo", "vai taxar"]},
    "campo desconhecido": {"text": "O governo vai taxar o Pix", "probabilidade": 0.9},
    "data no futuro": {"text": "O governo vai taxar o Pix", "published_at": "2999-01-01"},
    "data inválida": {"text": "O governo vai taxar o Pix", "published_at": "ontem"},
    "link inválido": {"url": "isso não é um link"},
    "link sem http": {"url": "javascript:alert(1)"},
}


@pytest.fixture
def generic_search(make_verification_service, verification_config):
    service = make_verification_service(FakeSearchService(make_outcome(verification_config, GENERIC_RESULTS)))
    app.dependency_overrides[get_verification_service] = lambda: service


@pytest.mark.parametrize("text", ACCEPTED.values(), ids=ACCEPTED.keys())
def test_any_text_gets_a_coherent_answer(client, generic_search, text):
    response = client.post(URL, json={"text": text})
    assert response.status_code == 201, response.text
    body = response.json()
    result = body["result"]
    assert result["classification"] in CLASSIFICATIONS
    assert result["justification"]
    assert body["disclaimer"]
    # A resposta gravada é a mesma que foi devolvida
    assert client.get(f"{URL}/{body['id']}").status_code == 200


@pytest.mark.parametrize("payload", REJECTED.values(), ids=REJECTED.keys())
def test_invalid_input_is_rejected_with_a_clear_message(client, generic_search, payload):
    response = client.post(URL, json=payload)
    assert response.status_code == 422, response.text
    body = response.json()
    assert body["detail"]
    assert isinstance(body["errors"], list) and body["errors"]


def test_body_that_is_not_json_is_rejected(client, generic_search):
    response = client.post(URL, content=b"isso nao e json", headers={"Content-Type": "application/json"})
    assert response.status_code == 422


def test_null_and_invisible_chars_are_never_stored(client, generic_search):
    # O PostgreSQL recusa o caractere nulo: ele não pode chegar ao banco
    response = client.post(URL, json={"text": "O governo\x00 vai\u200b taxar o Pix amanhã", "title": "Pix\x00"})
    assert response.status_code == 201
    news = response.json()["news"]
    stored = client.get(f"/api/v1/news/{news['id']}", headers=ADMIN_HEADERS).json()
    assert "\x00" not in stored["text"] and "\u200b" not in stored["text"]
    assert stored["title"] == "Pix"


def test_lone_surrogate_in_json_is_rejected_not_stored(client, generic_search):
    # Não é UTF-8 válido: o PostgreSQL recusaria ao gravar. A validação da API já devolve 422
    body = b'{"text": "O governo \\ud800 vai taxar o Pix amanh\\u00e3"}'
    response = client.post(URL, content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "text"
