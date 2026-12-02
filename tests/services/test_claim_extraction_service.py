import pytest

from app.core.config import get_settings
from app.ml.part_of_speech_tagger import PartOfSpeechTagger
from app.services.analysis_rules_service import load_analysis_rules
from app.services.claim_extraction_service import ClaimExtractionService
from app.services.evidence_search_service import EvidenceSearchService
from app.services.intent_service import IntentService
from app.services.text_processing_service import normalize_text
from tests.claim_dataset import (
    CATEGORIES,
    CHECKABLE_VERACITIES,
    DISTORTION_SPLIT,
    INTENTS,
    OUT_OF_TIME_SPLIT,
    SPLITS,
    TEST_SPLIT,
    TRAIN_SPLIT,
    VALIDATION_SPLIT,
    VERACITIES,
    compute_metrics,
    evaluate_case,
    format_report,
    format_summary,
    has_keyword,
    in_split,
    keyword_alternatives,
    load_cases,
)
from tests.conftest import SENSATIONAL_TEXT

# Piso do conjunto de avaliação (sem melhorias: 72% e 55%; com regras: 95% e 69%); suba ao melhorar.
# Com 150 casos (48 novos de notícia, WhatsApp e título chamativo) o resultado ficou em 92,7% e 69,3%:
# os 102 antigos seguem em 95% e 76%, a queda vem dos casos novos, mais difíceis.
# Palavras-chave na ordem da frase e sem termos genéricos (datas, "anos"): 69,3% -> 74,6%.
# Nome composto só com a primeira e a última palavra ("Donald Trump", não "Donald John Trump"): 75,8%.
# Com 250 casos o piso vale só para o treinamento (139). Entraram previsões e perguntas abertas, que ainda
# viram afirmação (0% até existir a etapa de intenção): treinamento em 86% e 77%.
# Com a etapa de intenção, previsões e perguntas abertas deixam de virar afirmação: 86% -> 90%;
# intenção certa em 88% do treinamento.
# Com 320 casos (178 no treinamento) entram boatos com "vai + verbo" e títulos vagos com nome próprio,
# mais difíceis: afirmação 90% -> 88,8%, intenção 88% -> 86,5%; palavras-chave 77% -> 79,8%.
# Verbos do fato ("condena", "morreu") disputando a busca com os nomes e texto em maiúsculas passando pelo
# modelo em minúsculas: palavras-chave 79,8% -> 82,5%; título vago com "Brasil": afirmação 88,8% -> 89,3%.
# Aberturas de conversa ("Meu Deus gente", "Me contaram que"), rótulo de fala ("... e falou:"), emojis e o
# comentário depois do fato na mensagem: afirmação 89,3% -> 92,7%; intenção 86,5% -> 88,2%.
MIN_DATASET_CLAIM_ACCURACY = 0.92
MIN_DATASET_KEYWORD_RECALL = 0.82
MIN_DATASET_INTENT_ACCURACY = 0.88


@pytest.fixture
def claim_service(rules, settings):
    return ClaimExtractionService(rules, settings.min_words, settings.claim_max_length)


PAPA = "O papa Francisco morreu nesta segunda-feira, aos 88 anos, no Vaticano."
ANCELOTTI = "A CBF confirmou Carlo Ancelotti como técnico da seleção brasileira."
MARILIA = "A cantora Marília Mendonça morreu na queda do avião em que viajava para um show em Minas Gerais."
BRUMADINHO = "A barragem da mina Córrego do Feijão, da Vale, rompeu em Brumadinho e a lama atingiu a área da empresa."


@pytest.mark.parametrize(("text", "title", "expected"), [
    # Título descritivo é a afirmação principal
    ("Texto qualquer da notícia com várias palavras.", "Vacina X foi proibida no Brasil",
     "Vacina X foi proibida no Brasil"),
    # Título vago: vale a frase mais específica do texto
    ("Compartilhe antes que apaguem! O Ministério da Saúde suspendeu a vacina X em 12 estados nesta semana. "
     "Veja mais detalhes aqui.", "BOMBA!!!", "O Ministério da Saúde suspendeu a vacina X em 12 estados nesta semana."),
    (PAPA, "Você não vai acreditar no que aconteceu hoje", PAPA),
    # Título sem nome nem número, ou cujo único nome é "Brasil", perde para o texto
    (ANCELOTTI, "Ninguém esperava essa reviravolta no futebol", ANCELOTTI),
    (MARILIA, "A notícia que parou o Brasil nesta sexta", MARILIA),
    ("Isso é falso", None, None),
    # Pergunta vira afirmação, sem a alternativa
    ("É verdade que o governo vai taxar o Pix a partir de janeiro?", None,
     "O governo vai taxar o Pix a partir de janeiro"),
    ("O avião que caiu em Vinhedo era da Voepass ou da Latam?", None, "O avião que caiu em Vinhedo era da Voepass"),
    # Rótulo de alarme ou de fala antes dos dois-pontos sai; outros rótulos ficam
    ("Atenção aposentados: o governo vai confiscar a poupança na segunda.", None,
     "O governo vai confiscar a poupança na segunda."),
    ("Agora é lei: celular está proibido nas escolas do Brasil.", None,
     "Agora é lei: celular está proibido nas escolas do Brasil."),
    ("Minha cunhada é médica e falou: a cloroquina cura a Covid em poucos dias, só não divulgam porque é barata.",
     None, "A cloroquina cura a Covid em poucos dias"),
    ("URGENTE: STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO. ACABOU DE SAIR O RESULTADO", None,
     "STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO."),
    # Opinião não é afirmação; o fato ao lado de uma opinião é
    ("Na minha opinião o Ancelotti não vai dar certo na seleção brasileira.", None, None),
    ("Acho um absurdo tudo isso. O governo federal vai taxar as compras internacionais em 20%.", None,
     "O governo federal vai taxar as compras internacionais em 20%."),
    # Mensagens: abertura de conversa, emoji, comentário e pedido ao leitor saem
    ("Graças a Deus o Faustão conseguiu fazer o transplante de coração, deu tudo certo na cirurgia 🙏", None,
     "O Faustão conseguiu fazer o transplante de coração"),
    ("Meu Deus gente a ponte entre Tocantins e Maranhão caiu agora 😱 quem tiver parente que passa por lá avisa",
     None, "A ponte entre Tocantins e Maranhão caiu agora"),
    ("O governo vai confiscar a poupança igual o Collor fez, saquem o dinheiro antes de segunda.", None,
     "O governo vai confiscar a poupança igual o Collor fez"),
    # Em notícia as vírgulas são do próprio fato
    (BRUMADINHO, None, BRUMADINHO),
])
def test_extract(claim_service, text, title, expected):
    assert claim_service.extract(text, title) == expected


@pytest.mark.parametrize(("text", "opinion"), [
    ("Na minha opinião o Ancelotti não vai dar certo na seleção brasileira.", True),
    ("Acho um absurdo tudo isso. O governo federal vai taxar as compras internacionais em 20%.", False),
])
def test_is_opinion(claim_service, text, opinion):
    assert claim_service.is_opinion(text) == opinion


def test_call_to_action_is_not_preferred(claim_service):
    claim = claim_service.extract(SENSATIONAL_TEXT)
    assert claim is not None
    assert not claim.lower().startswith("urgente")


def test_vague_title_is_used_when_body_is_too_short(claim_service):
    assert claim_service.extract("Veja.", "Ninguém esperava essa reviravolta no futebol") is not None


def test_claim_is_truncated(rules, settings):
    service = ClaimExtractionService(rules, settings.min_words, max_length=20)
    assert len(service.extract("Palavra " * 50)) == 20


# Conjunto de avaliação com textos reais (tests/data/claim_extraction_cases.json).
# Para ver o relatório por categoria: pytest tests/services/test_claim_extraction_service.py -k dataset -s
@pytest.fixture(scope="module")
def dataset_results():
    settings = get_settings()
    rules = load_analysis_rules(settings.analysis_rules_path)
    claim_service = ClaimExtractionService(rules, settings.min_words, settings.claim_max_length)
    # Mesma configuração da API: siglas e classe gramatical (spaCy) na escolha das palavras-chave
    tagger = PartOfSpeechTagger.load(settings.pos_tagger_model)
    search_service = EvidenceSearchService(
        settings,
        rules.stopwords,
        [],
        acronyms=rules.acronyms,
        tagger=tagger,
        generic_terms=rules.generic_terms,
        fact_verb_stems=rules.fact_verb_stems,
    )
    try:
        intent_service = IntentService(rules, claim_service, tagger)
        return [
            evaluate_case(case, claim_service, intent_service, search_service, rules.stopwords) for case in load_cases()
        ]
    finally:
        search_service.close()


def test_dataset_is_well_formed():
    cases = load_cases()
    assert len(cases) >= 100
    assert len({case.id for case in cases}) == len(cases)
    assert {case.category for case in cases} == set(CATEGORIES)
    for case in cases:
        assert case.veracity in VERACITIES, case.id
        assert case.split in SPLITS, case.id
        assert case.intent in INTENTS, case.id
        assert case.checkable == (case.veracity in CHECKABLE_VERACITIES), case.id
        assert bool(case.expected_keywords) == case.checkable, case.id
        # Palavras-chave esperadas já normalizadas, como as devolvidas pela busca
        assert all(k == normalize_text(k) for k in case.expected_keywords), case.id
        assert all(all(keyword_alternatives(k)) for k in case.expected_keywords), case.id


@pytest.mark.parametrize(
    ("split", "share"), [(TRAIN_SPLIT, (0.5, 0.65)), (VALIDATION_SPLIT, (0.2, 0.3)), (TEST_SPLIT, (0.15, 0.25))]
)
def test_dataset_splits_cover_every_category(split, share):
    # Cada grupo precisa ter todos os tipos de texto, senão não mede nada sobre eles
    cases = load_cases(split)
    assert {case.category for case in cases} == set(CATEGORIES)
    low, high = share
    assert low <= len(cases) / len(load_cases()) <= high


def test_dataset_metrics_do_not_regress(dataset_results):
    """Piso com o resultado atual: ao melhorar a interpretação, suba os valores."""
    # O piso vale para o treinamento; a validação só aparece em totais e o teste nem isso
    metrics = compute_metrics(in_split(dataset_results, TRAIN_SPLIT))
    # Na saída só a tabela; os erros caso a caso aparecem quando o piso é violado
    print("\n" + format_summary(dataset_results))
    report = format_report(dataset_results)
    assert metrics.claim_accuracy >= MIN_DATASET_CLAIM_ACCURACY, report
    assert metrics.keyword_recall >= MIN_DATASET_KEYWORD_RECALL, report
    assert metrics.intent_accuracy >= MIN_DATASET_INTENT_ACCURACY, report


def test_expected_keyword_accepts_any_alternative():
    assert has_keyword("cirurgia|operado", ("lula", "operado"))
    assert not has_keyword("cirurgia|operado", ("lula", "hemorragia"))
    assert has_keyword("lula", ("lula",))


def test_out_of_time_cases_are_well_formed():
    cases = load_cases(OUT_OF_TIME_SPLIT)
    assert len(cases) >= 100
    assert {case.split for case in cases} == {OUT_OF_TIME_SPLIT}
    assert {case.veracity for case in cases} <= set(VERACITIES)
    assert {case.category for case in cases} <= set(CATEGORIES)
    # Só fatos e boatos de 2026, posteriores ao conjunto principal
    assert all("2026)" in case.event for case in cases)
    main_ids = {case.id for case in load_cases()}
    assert not main_ids & {case.id for case in cases}
    assert all(case.expected_claim and case.expected_keywords for case in cases)


def test_out_of_time_origin_sources_exist(production_verification_config):
    # A fonte de origem é desligada na avaliação --without-origin: precisa ser uma fonte consultada
    keys = {source.key for source in production_verification_config.sources}
    cases = load_cases(OUT_OF_TIME_SPLIT) + load_cases(DISTORTION_SPLIT)
    assert {case.origin_source for case in cases} - {None} <= keys
    # Boatos novos não saem só de uma fonte consultada diretamente pelo sistema
    assert any(case.origin_source == "google_fact_check" for case in cases)


def test_distortion_cases_are_false_and_out_of_the_main_set():
    cases = load_cases(DISTORTION_SPLIT)
    assert len(cases) >= 10
    assert {case.veracity for case in cases} == {"false"}
    assert all(case.origin_source is None and "Distorção de:" in case.event for case in cases)
    other_ids = {case.id for case in load_cases()} | {case.id for case in load_cases(OUT_OF_TIME_SPLIT)}
    assert not other_ids & {case.id for case in cases}


# --- Texto que é uma frase curta só (entrega: qualquer texto) ---


@pytest.mark.parametrize(("text", "claim"), [
    ("Lula morreu?", "Lula morreu"),
    ("Pelé morreu", "Pelé morreu"),
    # Sem fato, opinião, várias frases ou só uma palavra de conteúdo: continua sem afirmação
    ("Eu odeio isso", None),
    ("Compartilhem!!!", None),
    ("Quem ganhou?", None),
    ("Lula morreu? Que absurdo, gente", None),
])
def test_single_short_sentence_is_the_claim(rules, settings, text, claim):
    service = ClaimExtractionService(
        rules, settings.min_words, settings.claim_max_length, settings.short_text_min_content_words
    )
    assert service.extract(text) == claim


def test_short_text_rule_is_off_without_the_setting(rules, settings):
    assert ClaimExtractionService(rules, settings.min_words, settings.claim_max_length).extract("Lula morreu?") is None
