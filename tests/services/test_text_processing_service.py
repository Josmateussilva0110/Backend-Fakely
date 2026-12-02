import pytest

from app.services.text_processing_service import (
    describe_style_signals,
    extract_features,
    extract_quantities,
    lacks_case,
    normalize_text,
    parse_number,
    quantities_conflict,
    restore_case,
)


def test_normalize_text_removes_accents_urls_and_spaces():
    assert normalize_text("  Atenção!   Veja https://x.com/a  AGORA ") == "atencao! veja agora"


def test_extract_features_detects_sensationalism(rules):
    text = "URGENTE!!! Compartilhe antes que apaguem: a mídia esconde a CURA DEFINITIVA!"
    features = extract_features(text, rules)
    assert "urgente" in features.sensational_terms
    assert "antes que apaguem" in features.sensational_terms
    assert features.repeated_punctuation_count >= 1
    assert features.uppercase_ratio > 0.3


def test_describe_style_signals(rules):
    text = "URGENTE!!! Compartilhe antes que apaguem: a mídia esconde a CURA DEFINITIVA!"
    signals = describe_style_signals(extract_features(text, rules), rules)
    assert any(s.startswith("Termos sensacionalistas") for s in signals)
    assert "Uso excessivo de letras maiúsculas" in signals

    neutral = "O governo anunciou uma nova medida para a saúde"
    assert describe_style_signals(extract_features(neutral, rules), rules) == []


def quantities(text: str) -> dict[str, set[float]]:
    return extract_quantities(normalize_text(text))


@pytest.mark.parametrize(
    ("raw", "value"), [("1.518", 1518), ("5.000", 5000), ("0,37", 0.37), ("0.37", 0.37), ("2,5", 2.5)]
)
def test_parse_number_reads_brazilian_and_american_formats(raw, value):
    assert parse_number(raw) == value


def test_extracts_age_percent_and_money():
    assert quantities("Pelé morre aos 82 anos") == {"age": {82}}
    assert quantities("tarifa de 50% sobre produtos") == {"percent": {50}}
    assert quantities("isenção até R$ 5 mil") == quantities("isenção até 5.000 reais") == {"money": {5000}}


def test_numbers_without_unit_are_ignored():
    # "70 anos no trono" e "acima de 5 mil" não dizem o que medem com segurança
    assert quantities("70 anos no trono; acima de 5 mil; após 30 anos de debate") == {}


def test_year_needs_a_preposition_or_a_date():
    assert quantities("Lula venceu as eleições de 2026") == {"year": {2026}}
    assert quantities("amistoso em 14/11/2026") == {"year": {2026}}
    # Número solto não é ano
    assert quantities("vai pagar 2000 por mês") == {}
    assert quantities_conflict(quantities("eleições de 2026"), quantities("venceu em 2022"))
    assert not quantities_conflict(quantities("eleições de 2026"), quantities("Lula é reeleito presidente"))


def test_prison_sentence_is_a_quantity():
    # "STF condena Eduardo Bolsonaro a 1 ano de prisão" sustentava a condenação a 27 anos
    assert quantities("condena a 27 anos e 3 meses de prisão") == {"sentence": {27}}
    assert quantities("condena a 1 ano de prisão") == {"sentence": {1}}
    assert quantities_conflict(quantities("27 anos de prisão"), quantities("1 ano de prisão"))
    assert not quantities_conflict(quantities("27 anos e 3 meses de prisão"), quantities("27 anos de prisão"))


def test_conflict_only_when_both_texts_have_the_same_kind():
    assert quantities_conflict(quantities("aos 93 anos"), quantities("aos 86 anos"))
    assert not quantities_conflict(quantities("aos 93 anos"), quantities("morreu em São Paulo"))
    assert not quantities_conflict(quantities("aos 93 anos"), quantities("50% dos votos"))
    assert not quantities_conflict(quantities("R$ 5 mil"), quantities("5.000 reais"))


# --- Caixa das letras recuperada pelos títulos (etapa 4 do plano: texto informal) ---

TITLES = [
    "STF condena Bolsonaro a 27 anos e 3 meses de prisão",
    "Defesa de Bolsonaro recorre ao STF contra a prisão",
]


@pytest.mark.parametrize(("text", "expected"), [
    ("STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO.", True),
    ("stf condena bolsonaro a 27 anos de prisão", True),
    ("STF condena Bolsonaro a 27 anos", False),
    ("27/11", False),
])
def test_lacks_case(text, expected):
    assert lacks_case(text) == expected


@pytest.mark.parametrize("text", [
    "STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO.",
    "stf condena bolsonaro a 27 anos de prisão.",
])
def test_restore_case_follows_the_titles(text):
    # Os acentos da frase original ficam; só a caixa muda
    assert restore_case(text, TITLES) == "STF condena Bolsonaro a 27 anos de prisão."


def test_word_missing_from_titles_stays_lowercase_and_first_letter_is_capital():
    assert restore_case("ZAGALLO MORREU AOS 92 ANOS", ["Morte comove o futebol"]) == "Zagallo morreu aos 92 anos"


@pytest.mark.parametrize("reference", [
    # Primeira palavra do título é maiúscula em qualquer frase
    "Lula fala sobre o assunto",
    # Título gritado ou com toda palavra em maiúscula não diz quem é nome
    "LULA FALA SOBRE O ASSUNTO",
    "O Presidente Lula Fala Sobre Assunto Importante",
])
def test_titles_that_say_nothing_about_names_are_ignored(reference):
    assert restore_case("O PRESIDENTE DISSE", [reference]) == "O presidente disse"
