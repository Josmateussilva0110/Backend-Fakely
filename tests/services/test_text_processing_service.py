import time

import pytest

from app.services.text_processing_service import (
    clean_for_analysis,
    describe_style_signals,
    extract_features,
    extract_quantities,
    lacks_case,
    normalize_text,
    parse_number,
    quantities_conflict,
    remove_control_chars,
    restore_case,
    truncate_at_word,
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


def test_deaths_and_cases_are_quantities():
    assert quantities("Surto de ebola deixa 65 mortos no Congo") == {"deaths": {65}}
    assert quantities("o ebola já matou mais de 40 mil pessoas") == {"deaths": {40000}}
    assert quantities("5,3 mil mortes; 11 mil casos") == {"deaths": {5300}, "cases": {11000}}
    # "pessoas" sem o verbo de matar não diz o que conta
    assert quantities("evento reuniu 40 mil pessoas") == {}


def test_counts_tolerate_updates_but_not_invented_numbers():
    # O número inventado (40 mil x 65) é outro fato
    assert quantities_conflict(quantities("matou mais de 40 mil pessoas"), quantities("deixa 65 mortos"))
    # Contagem atualizada dias depois continua sendo o mesmo fato
    assert not quantities_conflict(quantities("mais de 4 mil mortes"), quantities("5,3 mil mortos"))
    assert quantities_conflict(quantities("11 mil casos"), quantities("110 mil casos"))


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


# --- Limpeza do texto colado (entrega: qualquer texto) ---


@pytest.mark.parametrize(("text", "expected"), [
    ("<script>alert(1)</script><p>O <b>STF</b> condenou Bolsonaro.</p>", "O STF condenou Bolsonaro."),
    ("*URGENTE* _compartilhem_ ~antes que apaguem~ ```o pix```", "URGENTE compartilhem antes que apaguem o pix"),
    ("O\u200b governo\u200b vai\u00a0taxar\ufeff o Pix", "O governo vai taxar o Pix"),
    ("O governo\x07 vai\x1b taxar o Pix\x00", "O governo vai taxar o Pix"),
    # Emoji marca fim de frase, mesmo antes de minúscula, como nas mensagens reais
    ("o Pelé morreu no Einstein 😢 o rei do futebol se foi", "o Pelé morreu no Einstein\no rei do futebol se foi"),
    # Valores, comparações e entidades HTML ficam com o sentido
    ("R$ 5.000,00 e 50% &amp; mais", "R$ 5.000,00 e 50% & mais"),
    ("2 < 3 e 5 > 4", "2 < 3 e 5 > 4"),
    # Símbolos que não são emoji ficam: temperatura, marca registrada, potência
    ("Hoje faz 40°C em São Paulo", "Hoje faz 40°C em São Paulo"),
    ("Marca® nova e 2^10", "Marca® nova e 2^10"),
])
def test_clean_for_analysis(text, expected):
    assert clean_for_analysis(text) == expected


def test_remove_control_chars_keeps_line_breaks():
    assert remove_control_chars("a\x00b\u200bc\nd\te") == "abc\nd\te"


def test_remove_control_chars_drops_lone_surrogates():
    # "\\ud800" num JSON vira um caractere que não é UTF-8 válido: o PostgreSQL recusaria ao gravar
    assert remove_control_chars("a\ud800b\udfffc") == "abc"


def test_clean_for_analysis_long_text_after_lone_less_than_is_fast():
    # Com o padrão antigo de tag HTML, isto levava 47 s de CPU (retrocesso quadrático)
    text = "<" + " " * 99_999
    started = time.perf_counter()
    assert clean_for_analysis(text) == "<"
    assert time.perf_counter() - started < 1


def test_truncate_at_word_keeps_short_text():
    assert truncate_at_word("Vacinas de mRNA não alteram o DNA", 300) == "Vacinas de mRNA não alteram o DNA"


def test_truncate_at_word_cuts_at_last_word_with_ellipsis():
    text = "Vacinas de mRNA são degradadas pelo organismo em poucos dias e não chegam ao núcleo celular"
    result = truncate_at_word(text, 85)
    assert result == "Vacinas de mRNA são degradadas pelo organismo em poucos dias e não chegam ao núcleo…"
    assert len(result) <= 85


def test_truncate_at_word_cuts_long_unbroken_word_in_the_middle():
    # Um link enorme não tem espaço: recuar até o início dele apagaria quase todo o trecho
    text = "Leia em https://www.exemplo.example.com.br/" + "a" * 300
    result = truncate_at_word(text, 100)
    assert len(result) == 100
    assert result.endswith("…")
