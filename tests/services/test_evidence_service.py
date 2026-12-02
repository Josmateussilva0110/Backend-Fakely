from datetime import date

import pytest

from app.core.exceptions import ServiceUnavailableError
from app.services.evidence_service import EvidenceService, to_hypothesis
from tests.fakes import FakeEntailmentModel, FakeTagger, make_outcome, make_result

CLAIM = "Ivermectina tem 70% de eficácia contra a Covid, diz estudo"
SEEDORF_CLAIM = "Seedorf é o novo técnico do Corinthians"
SEEDORF_HEADLINE = "Corinthians anuncia Clarence Seedorf como novo técnico"
CAMARA_CLAIM = "Rafael Câmara contratado para formula 1 em 2027"
CAMARA_HEADLINE = "Brasileiro Rafael Câmara é anunciado como piloto da Haas na F1 em 2027"
# A categoria vem do cadastro de fontes, pelo domínio da URL
URLS = {
    "lupa": "https://www.agencialupa.org/checagem/x",
    "boatos": "https://www.boatos.org/x.html",
    "folha": "https://www1.folha.uol.com.br/x.shtml",
    "veja": "https://veja.abril.com.br/x",
    "google_fact_check": "https://www.aosfatos.org/noticias/x/",
}


def build_for(service, verification_config, claim, results, reference_date=None):
    outcome = make_outcome(verification_config, results)
    return service.build_evidences(outcome, claim, reference_date=reference_date)


def build(service, verification_config, results):
    return build_for(service, verification_config, CLAIM, results)


def make_service(settings, verification_config, registry, rules, scores=None, tags=None):
    """scores: notas do modelo falso (None: sem modelo); tags: classes gramaticais (None: sem tagger)."""
    return EvidenceService(
        settings,
        verification_config,
        registry,
        rules.stopwords,
        entailment_model=FakeEntailmentModel(scores) if scores is not None else None,
        tagger=FakeTagger(tags) if tags is not None else None,
    )


def assert_stance(evidences, expected):
    """"not X": nenhuma evidência com a posição X (pode nem ter virado evidência); senão, uma só com X."""
    stances = [e.stance for e in evidences]
    if expected.startswith("not "):
        assert expected.removeprefix("not ") not in stances
    else:
        assert stances == [expected]


# --- Veredito das agências de checagem ---


def test_fact_check_false_contradicts(evidence_service, verification_config):
    evidences = build(evidence_service, verification_config, {"lupa": [
        make_result("É falso que a ivermectina tenha 70% de eficácia contra a Covid", URLS["lupa"]),
        make_result("Paracetamol não causa autismo", "https://www.agencialupa.org/checagem/y"),
    ]})
    assert len(evidences) == 1
    evidence = evidences[0]
    assert evidence.stance == "contradicts"
    assert evidence.verdict == "false"
    assert evidence.category == "fact_checker"
    assert evidence.source_name == "Agência Lupa"
    assert evidence.position == 1
    assert evidence.accessed_at is not None


ROUNDUP_EXCERPT = "É falso que a COP30 foi cancelada"


@pytest.mark.parametrize(("title", "excerpt", "category", "expected"), [
    # "não é verdade" contém "é verdade": os padrões de falso vêm primeiro
    ("Não é verdade que X", "", "fact_checker", "false"),
    ("É verdade que X", "", "fact_checker", "true"),
    ("Entenda o caso X", "", "fact_checker", None),
    # Só agências de checagem dão veredito
    ("É falso que X", "", "news_outlet", None),
    # Outras formas de desmentido
    ("Foto de Flávio com elefante abatido foi gerada por IA", "", "fact_checker", "false"),
    ("Vídeos de doação circulam fora de contexto", "", "fact_checker", "false"),
    ("Post distorce falas de Lula sobre analfabetismo", "", "fact_checker", "false"),
    # Pergunta não julga nada
    ("É verdade que o TSE destruiu 200 mil urnas eletrônicas?", "É verdade que o TSE se livrou de urnas?",
     "fact_checker", None),
    # Páginas que reúnem checagens: o resumo fala em "falso" sobre outras afirmações
    ("O que já checamos sobre a COP30 em Belém; confira", ROUNDUP_EXCERPT, "fact_checker", None),
    ("Metanol em bebidas alcoólicas: confira o que já checamos", ROUNDUP_EXCERPT, "fact_checker", None),
    ("Debate entre presidenciáveis na TV: checamos em tempo real", ROUNDUP_EXCERPT, "fact_checker", None),
])
def test_detect_verdict(evidence_service, verification_config, title, excerpt, category, expected):
    lupa = verification_config.sources[0]
    assert evidence_service.detect_verdict(lupa, make_result(title, "u", excerpt=excerpt), category) == expected


def test_provider_default_verdict_applies_without_pattern(evidence_service, verification_config):
    # Provedor que só publica desmentidos pode declarar um veredito padrão
    provider = verification_config.sources[0].model_copy(update={"default_verdict": "false"})
    result = make_result("Ivermectina tem eficácia de 70% contra Covid", "https://www.agencialupa.org/x")
    assert evidence_service.detect_verdict(provider, result, "fact_checker") == "false"


@pytest.mark.parametrize(("claim", "source", "headline", "excerpt", "expected"), [
    # Boato antigo da morte (86 anos) não desmente a morte real (93 anos): fato verdadeiro virava falso
    ("Silvio Santos morre aos 93 anos em São Paulo", "boatos", "Silvio Santos morreu hoje aos 86 anos #boato", "",
     "not contradicts"),
    ("WhatsApp vai cobrar 0,37 centavos por mensagem", "boatos",
     "WhatsApp vai cobrar 0.37 centavos por mensagem #boato", "", "contradicts"),
    # O boato julgado falso é "não morreu": a checagem confirma a morte, não a desmente
    ("A cantora Marília Mendonça morreu na queda do avião", "boatos",
     "Marília Mendonça não morreu e está bem #boato", "", "not contradicts"),
    # O "não" é da agência ("cobrança é golpe"): o boato julgado é a taxação, a mesma afirmação
    ("A Receita Federal está taxando o Pix", "lupa", "Receita Federal não está taxando o Pix; cobrança é golpe", "",
     "contradicts"),
    ("A COP30 vai ser em Belém", "lupa", "O que já checamos sobre a COP30 em Belém; confira",
     "É falso que a COP30 foi transferida", "not contradicts"),
])
def test_fact_check_stance_by_words(evidence_service, verification_config, claim, source, headline, excerpt, expected):
    result = make_result(headline, URLS[source], excerpt=excerpt)
    assert_stance(build_for(evidence_service, verification_config, claim, {source: [result]}), expected)


def test_fact_check_about_other_fact_of_the_same_people_does_not_contradict(evidence_service, verification_config):
    # Mesmos nomes, outro fato: antes os nomes bastavam e um fato verdadeiro virava "provavelmente falso"
    evidences = build_for(evidence_service, verification_config, "STF condena Bolsonaro a 27 anos de prisão", {
        "lupa": [make_result("Bolsonaro no STF é falso", URLS["lupa"])],
    })
    assert evidences[0].verdict == "false"
    assert evidences[0].stance == "neutral"


@pytest.mark.parametrize(
    ("title", "rumor"),
    [
        ("É falso que as vacinas contra a Covid-19 vêm com aids", "as vacinas contra a Covid-19 vêm com aids"),
        ("Silvio Santos morreu hoje aos 86 anos #boato", "Silvio Santos morreu hoje aos 86 anos"),
        # Checagem escrita como negação: sem o "não" sobra o boato
        ("Caminhões com doações ao RS não estão sendo retidos", "Caminhões com doações ao RS estão sendo retidos"),
        # O "não" do próprio boato fica quando o veredito já foi retirado
        ("É falso que a vacina não protege contra a gripe", "a vacina não protege contra a gripe"),
    ],
)
def test_rumor_is_the_headline_without_the_verdict(evidence_service, title, rumor):
    assert evidence_service.rumor(title, "false") == rumor


# --- Veredito com o modelo de inferência: o boato julgado precisa ser a mesma afirmação ---


@pytest.mark.parametrize(("claim", "source", "headline", "excerpt", "scores", "expected", "entailment"), [
    # O modelo compara o boato, sem o "É falso que"; boato e afirmação dizem o mesmo nos dois sentidos
    ("Tony Ramos morreu aos 89 anos", "boatos",
     "É falso que Tony Ramos morreu aos 89 anos em setembro de 2026 e morte foi anunciada na TV", "",
     {("Tony Ramos morreu aos 89 anos",
       "Tony Ramos morreu aos 89 anos em setembro de 2026 e morte foi anunciada na TV"): 0.61,
      ("Tony Ramos morreu aos 89 anos em setembro de 2026 e morte foi anunciada na TV",
       "Tony Ramos morreu aos 89 anos"): 0.8},
     "contradicts", 0.61),
    # Checagem escrita como negação: o modelo recebe o boato sem o "não"
    ("Os caminhões com doação pro Rio Grande do Sul estão sendo parados sem nota fiscal", "lupa",
     "Caminhões com doações ao Rio Grande do Sul não estão sendo retidos por falta de nota fiscal",
     "É falso que caminhões...",
     {("Os caminhões com doação pro Rio Grande do Sul estão sendo parados sem nota fiscal",
       "Caminhões com doações ao Rio Grande do Sul estão sendo retidos por falta de nota fiscal"): 0.9,
      ("Caminhões com doações ao Rio Grande do Sul estão sendo retidos por falta de nota fiscal",
       "Os caminhões com doação pro Rio Grande do Sul estão sendo parados sem nota fiscal"): 0.95},
     "contradicts", 0.9),
    # A carta é o boato; a morte é verdadeira. O boato implica a morte, mas a morte não implica o boato
    ("O papa Francisco morreu", "boatos", "É falso que o papa Francisco enviou uma carta ao padre antes de morrer", "",
     {"o papa Francisco enviou uma carta ao padre antes de morrer": 0.99,
      ("O papa Francisco morreu", "o papa Francisco enviou uma carta ao padre antes de morrer"): 0.02},
     "not contradicts", ...),
    # Mesmos nomes (Brasil, Japão), outro fato: o modelo real deu 0,7; sem palavra do fato, nem vai ao modelo
    ("Brasil perde para o Japão de 3x2 no amistoso", "boatos",
     "É falso que Brasil virou desenho animado no Japão com Iron Tariffs",
     "Circulam mensagens afirmando que o caso das tarifas teria virado um desenho animado no Japão.",
     {"É falso que Brasil virou desenho animado no Japão com Iron Tariffs. Circulam mensagens afirmando que o caso "
      "das tarifas teria virado um desenho animado no Japão.": 0.71},
     "not contradicts", None),
])
def test_fact_check_stance_with_model(
    settings, verification_config, registry, rules, claim, source, headline, excerpt, scores, expected, entailment
):
    service = make_service(settings, verification_config, registry, rules, scores)
    evidences = build_for(service, verification_config, claim, {source: [make_result(headline, URLS[source],
                                                                                     excerpt=excerpt)]})
    assert_stance(evidences, expected)
    if entailment is not ...:
        assert all(e.entailment == entailment for e in evidences)


@pytest.mark.parametrize(("claim", "headline", "forward", "backward"), [
    # O modelo deu 0,80 para esta checagem contra "A notícia que parou o Brasil" e o fato verdadeiro virou falso
    ("A notícia que parou o Brasil nesta sexta",
     "Notícia sobre fábricas da Coca-Cola fechadas não tem relação com unidades da empresa no Brasil", 0.8, 0.0),
    # O modelo viu 0,92 da emergência para o lockdown; o lockdown não implica a emergência
    ("A OMS declarou emergência mundial por causa da mpox",
     "É falso que OMS tenha decretado lockdown por causa de Mpox", 0.92, 0.1),
])
def test_fact_check_needs_entailment_both_ways(settings, verification_config, registry, rules,
                                               claim, headline, forward, backward):
    rumor = make_service(settings, verification_config, registry, rules).rumor(headline, "false")
    scores = {(claim, rumor): forward, (rumor, claim): backward}
    service = make_service(settings, verification_config, registry, rules, scores)
    evidences = build_for(service, verification_config, claim, {"boatos": [make_result(headline, URLS["boatos"])]})
    assert_stance(evidences, "not contradicts")


@pytest.mark.parametrize(("excerpt", "rumor"), [
    ("Boato – Vacinas contra a Covid-19 estão causando Aids. Análise Circula nas redes...",
     "Vacinas contra a Covid-19 estão causando Aids"),
    ("Boato — Lula vai confiscar a poupança", "Lula vai confiscar a poupança"),
    # Sem a marca o resumo não traz a alegação pronta
    ("Confira 10 fake news que circularam nas Olimpíadas", None),
    ("", None),
])
def test_excerpt_rumor_is_the_claim_between_the_marks(evidence_service, excerpt, rumor):
    assert evidence_service.excerpt_rumor(make_result("x", URLS["boatos"], excerpt=excerpt)) == rumor


def test_fact_check_contradicts_through_the_rumor_in_the_excerpt(settings, verification_config, registry, rules):
    # O título ("Agora teremos casos de aids sem HIV...") ficou longe da frase para o modelo; o resumo, não
    claim = "A vacina da Covid causa AIDS"
    excerpt_rumor = "Vacinas contra a Covid-19 causam Aids"
    hypothesis = to_hypothesis(claim)
    scores = {(hypothesis, excerpt_rumor): 0.9, (excerpt_rumor, hypothesis): 0.9}
    service = make_service(settings, verification_config, registry, rules, scores)
    headline = "Agora teremos casos de aids sem HIV por causa da vacina contra Covid #boato"
    result = make_result(headline, URLS["boatos"], excerpt=f"Boato – {excerpt_rumor}. Análise O boato é falso.")
    evidences = build_for(service, verification_config, claim, {"boatos": [result]})
    assert_stance(evidences, "contradicts")
    # Sem o resumo, a mesma checagem não decide
    plain = make_result(headline, URLS["boatos"])
    assert_stance(build_for(service, verification_config, claim, {"boatos": [plain]}), "not contradicts")


def test_word_overlap_alone_does_not_skip_the_names_rule(settings, verification_config, registry, rules):
    # Sem os nomes o modelo nem compara, e 0,71 de semelhança desmentia o ouro de Beatriz Souza
    tags = {"Beatriz": "PROPN", "Souza": "PROPN", "Brasil": "PROPN", "Paris": "PROPN", "Bolsonaro": "PROPN"}
    service = make_service(settings, verification_config, registry, rules, scores={}, tags=tags)
    claim = "Beatriz Souza ganhou a medalha de ouro no judô, primeiro ouro do Brasil em Paris"
    evidences = build_for(service, verification_config, claim, {
        "lupa": [make_result("É falso que Beatriz Souza dedicou medalha de ouro no judô a Bolsonaro", URLS["lupa"])],
    })
    assert_stance(evidences, "not contradicts")


# --- Reportagens: quando sustentam a afirmação ---


@pytest.mark.parametrize(("claim", "headline", "expected"), [
    # Sem o modelo vale a semelhança de palavras: reportagem igual sustenta; só sobre o assunto, não
    (CLAIM, "Ivermectina tem 70% de eficácia contra Covid, diz estudo", "supports"),
    (CLAIM, "Estudo sobre ivermectina e Covid gera debate entre médicos", "not supports"),
    # Manchete com mais detalhes que a afirmação curta
    (SEEDORF_CLAIM, SEEDORF_HEADLINE, "supports"),
    (SEEDORF_CLAIM, "Corinthians surpreende e anuncia Clarence Seedorf como novo técnico", "supports"),
    # Desmentido na manchete não sustenta, a menos que a própria afirmação o traga
    (SEEDORF_CLAIM, "Corinthians nega que Seedorf seja o novo técnico", "neutral"),
    ("Corinthians nega que Seedorf seja o novo técnico", "Corinthians nega que Seedorf seja o novo técnico do time",
     "supports"),
    ("Lula morreu", "Lula visita hospital onde paciente morreu", "not supports"),
    # Palavras diferentes ("anunciado", "F1") não bastam sem o modelo
    (CAMARA_CLAIM, CAMARA_HEADLINE, "neutral"),
])
def test_report_stance_by_words(evidence_service, verification_config, claim, headline, expected):
    results = {"folha": [make_result(headline, URLS["folha"])]}
    assert_stance(build_for(evidence_service, verification_config, claim, results), expected)


@pytest.mark.parametrize(("claim", "source", "headline", "excerpt", "scores", "expected", "entailment"), [
    # O modelo reconhece a paráfrase ("anunciado como piloto da Haas na F1" x "contratado para a fórmula 1")
    (CAMARA_CLAIM, "folha", CAMARA_HEADLINE, "", {CAMARA_HEADLINE: 0.79}, "supports", 0.79),
    # Mesmas palavras, outro fato: o modelo não vê implicação
    (SEEDORF_CLAIM, "folha", SEEDORF_HEADLINE, "", {SEEDORF_HEADLINE: 0.05}, "neutral", ...),
    ("Flamengo empata com Estudiantes pela libertadores", "veja",
     "Paquetá aprova empate do Flamengo com o Estudiantes",
     "Equipes ficaram no 0 a 0 pela semifinal da Copa Libertadores",
     # Manchete e resumo vão separados ao modelo; vale a maior nota
     {"Paquetá aprova empate do Flamengo com o Estudiantes": 0.1,
      "Equipes ficaram no 0 a 0 pela semifinal da Copa Libertadores": 0.99},
     "supports", ...),
    # Manchete praticamente igual à afirmação: o modelo real deu 0,48 para ela contra ela mesma
    ("Vini Jr faz hat-trick e Brasil encerra 2026 com 7 a 0 sobre Singapura", "veja",
     "Vini Jr faz hat-trick e Brasil encerra 2026 com 7 a 0 sobre Singapura", "",
     {"Vini Jr faz hat-trick e Brasil encerra 2026 com 7 a 0 sobre Singapura": 0.48}, "supports", ...),
    # Desmentido e veredito de falso bloqueiam, mesmo com nota alta do modelo
    (SEEDORF_CLAIM, "folha", "Corinthians nega que Seedorf seja o novo técnico", "",
     {"Corinthians nega que Seedorf seja o novo técnico": 0.9}, "neutral", ...),
    ("Japão declarou ivermectina mais eficaz do que vacinas", "folha",
     "É falso que o Japão declarou ivermectina mais eficaz do que vacinas contra a covid", "",
     {"É falso que o Japão declarou ivermectina mais eficaz do que vacinas contra a covid": 0.82}, "neutral", ...),
    # Pergunta não afirma: o modelo deu 0,64 e o boato da taxação do Pix virou verdadeiro
    ("A Receita Federal vai cobrar imposto do Pix acima de 5 mil", "veja",
     "Como a Receita vai monitorar o Pix acima de R$ 5 mil? Entenda as mudanças", "",
     {"Como a Receita vai monitorar o Pix acima de R$ 5 mil? Entenda as mudanças": 0.64}, "not supports", ...),
    # Nota alta do modelo, mas quase nenhuma palavra em comum (0,25): "taxar o país" não é taxar o Pix
    ("A partir de agora o governo vai taxar o Pix", "folha",
     "EUA decidem taxar produtos do Brasil em 25% após investigação comercial sobre Pix e etanol", "",
     {"EUA decidem taxar produtos do Brasil em 25% após investigação comercial sobre Pix e etanol": 0.88},
     "not supports", ...),
    # Pena diferente é outra condenação: 1 ano (Eduardo) não sustenta 27 anos, mesmo com nota alta
    ("STF condena Bolsonaro a 27 anos de prisão", "folha",
     "STF condena Eduardo Bolsonaro a 1 ano de prisão por difamação", "",
     {"STF condena Eduardo Bolsonaro a 1 ano de prisão por difamação": 0.95}, "not supports", ...),
    # Mesmas entidades (Real Madrid), outro protagonista: sem os nomes da afirmação, nem vai ao modelo
    ("Neymar foi contratado pelo Real Madrid", "veja", "Courtois renova com o Real Madrid e fica até 2027, diz jornal",
     "", {"Courtois renova com o Real Madrid e fica até 2027, diz jornal": 0.92}, "not supports", None),
])
def test_report_stance_with_model(
    settings, verification_config, registry, rules, claim, source, headline, excerpt, scores, expected, entailment
):
    service = make_service(settings, verification_config, registry, rules, scores)
    evidences = build_for(service, verification_config, claim, {source: [make_result(headline, URLS[source],
                                                                                     excerpt=excerpt)]})
    assert_stance(evidences, expected)
    if entailment is not ...:
        assert all(e.entailment == entailment for e in evidences)


def test_model_compares_the_claim_without_date_and_with_written_score(settings, verification_config, registry, rules):
    headline = "Brasil leva gol no fim e perde duelo com o Japão"
    excerpt = "Um gol nos acréscimos definiu a vitória por 3 a 2 do Japão sobre o Brasil em amistoso."
    model = FakeEntailmentModel({excerpt: 0.94})
    service = EvidenceService(settings, verification_config, registry, rules.stopwords, entailment_model=model)
    evidences = build_for(service, verification_config, "Brasil perde para o Japão de 3x2 no amistoso em 14/11/2026", {
        "folha": [make_result(headline, URLS["folha"], excerpt=excerpt)],
    })
    assert model.hypotheses == ["Brasil perde para o Japão de 3 a 2 no amistoso"]
    assert evidences[0].stance == "supports"


@pytest.mark.parametrize(("claim", "hypothesis"), [
    ("Brasil perde para o Japão de 3x2 no dia 14/11/2026", "Brasil perde para o Japão de 3 a 2"),
    ("Lula sanciona a lei em 05/01/2025 em Brasília", "Lula sanciona a lei em Brasília"),
    ("Seedorf é o novo técnico do Corinthians", "Seedorf é o novo técnico do Corinthians"),
    # O ano sai: as manchetes quase nunca o citam (0,96 sem o ano, 0,001 com ele)
    ("Lula venceu as eleições de 2026", "Lula venceu as eleições"),
    ("Brasil encerra 2026 com 7 a 0", "Brasil encerra 2026 com 7 a 0"),
])
def test_to_hypothesis(claim, hypothesis):
    assert to_hypothesis(claim) == hypothesis


def test_busy_model_returns_service_unavailable(settings, verification_config, registry, rules):
    service = EvidenceService(settings.model_copy(update={"nli_queue_timeout_seconds": 0.01}), verification_config,
                              registry, rules.stopwords, entailment_model=FakeEntailmentModel({}))
    service.inference_slots.acquire()  # outra análise ocupando o modelo
    with pytest.raises(ServiceUnavailableError):
        results = {"folha": [make_result(SEEDORF_HEADLINE, URLS["folha"])]}
        build_for(service, verification_config, SEEDORF_CLAIM, results)


# --- Data de publicação ---


@pytest.mark.parametrize(("published_at", "reference_date", "stance", "out_of_window"), [
    # Análise em 06/10/2026: matéria de 4 anos antes é só contexto
    (date(2022, 10, 6), None, "neutral", True),
    # Perto da data da notícia, sustenta
    (date(2024, 10, 6), date(2024, 10, 1), "supports", False),
])
def test_report_must_be_close_to_the_news_date(evidence_service, verification_config, published_at, reference_date,
                                               stance, out_of_window):
    result = make_result(SEEDORF_HEADLINE, URLS["folha"], published_at=published_at)
    evidence = build_for(evidence_service, verification_config, SEEDORF_CLAIM, {"folha": [result]}, reference_date)[0]
    assert evidence.stance == stance
    assert evidence.out_of_window == out_of_window


def test_fact_check_verdict_ignores_the_window(evidence_service, verification_config):
    # Boatos antigos voltam a circular
    evidences = build(evidence_service, verification_config, {"lupa": [
        make_result("É falso que a ivermectina tenha 70% de eficácia contra a Covid", URLS["lupa"],
                    published_at=date(2020, 5, 1)),
    ]})
    assert evidences[0].stance == "contradicts"


# --- Fontes: cadastro, deduplicação e independência ---


def test_same_organization_and_republications_are_not_independent(evidence_service, verification_config):
    evidences = build(evidence_service, verification_config, {"folha": [
        make_result("Ivermectina tem 70% de eficácia contra Covid, diz estudo", "https://www1.folha.uol.com.br/a"),
        make_result("Ivermectina tem 70% de eficácia contra Covid, diz estudo", "https://www1.folha.uol.com.br/b"),
    ], "veja": [
        # Republicação do mesmo texto em outro veículo
        make_result("Ivermectina tem 70% de eficácia contra Covid, diz estudo", "https://g1.globo.com/c"),
    ]})
    assert len([e for e in evidences if e.independent]) == 1


def test_unregistered_domain_is_unknown(evidence_service, verification_config):
    evidences = build(evidence_service, verification_config, {"veja": [
        make_result("Ivermectina tem 70% de eficácia contra a Covid", "https://blog-desconhecido.net/x",
                    published_at=date(2020, 1, 1)),
    ]})
    assert evidences[0].category == "unknown"
    assert evidences[0].organization == "blog-desconhecido.net"


# --- Nomes que a manchete precisa citar e oração do fato ---


@pytest.mark.parametrize(("tags", "text", "keywords", "expected"), [
    # Sem a classe gramatical, "Depois" (começo da frase) era exigido e a checagem nem ia ao modelo
    ({"Depois": "ADV"}, "Depois que tomei a vacina da covid o ímã gruda no braço", ("vacina", "covid"),
     {"vacin", "covid"}),
    # Com a classe gramatical, os nomes no começo da frase continuam
    ({"Neymar": "PROPN", "Real": "PROPN", "Madrid": "PROPN", "foi": "AUX", "pelo": "ADP"},
     "Neymar foi contratado pelo Real Madrid", (), {"neyma", "real", "madri"}),
    # Em maiúsculas toda palavra parecia nome: valem as palavras-chave
    (None, "VACINAS CAUSAM AUTISMO", ("vacinas", "autismo"), {"vacin", "autis"}),
])
def test_required_names(settings, verification_config, registry, rules, tags, text, keywords, expected):
    service = make_service(settings, verification_config, registry, rules, tags=tags)
    assert service.required_names([text, ""], keywords).all == expected


def test_subject_is_required_but_not_every_place(settings, verification_config, registry, rules):
    # Exigir todos os nomes barrava a reportagem da queda em Vinhedo por não citar "Cascavel"
    tags = {"Voepass": "PROPN", "Vinhedo": "PROPN", "Cascavel": "PROPN"}
    service = make_service(settings, verification_config, registry, rules, tags=tags)
    required = service.required_names(["Avião da Voepass que saiu de Cascavel cai em Vinhedo", ""], ())
    assert required.subject == {"voepa"}
    assert required.covered_by(service.stems("Avião da Voepass cai em Vinhedo"), 0.5)
    # Sem o sujeito não basta
    assert not required.covered_by(service.stems("Avião cai entre Cascavel e Vinhedo"), 0.5)


def test_fact_check_still_needs_every_name_to_contradict(settings, verification_config, registry, rules):
    # O modelo deu 0,92 para esta checagem de outro fato; com a regra relaxada ela desmentia um fato verdadeiro
    tags = {"OMS": "PROPN", "África": "PROPN", "Mpox": "PROPN"}
    service = make_service(settings, verification_config, registry, rules, tags=tags)
    required = service.required_names(["A OMS declarou emergência pela mpox por uma variante nova na África", ""], ())
    headline = "É falso que OMS tenha decretado lockdown por causa de Mpox"
    assert service.names_covered(required, headline, verdict=None)
    assert not service.names_covered(required, headline, verdict="false")


@pytest.mark.parametrize(("tags", "claim", "keywords", "expected"), [
    # Os detalhes que a manchete não traz derrubavam a nota do modelo (0,03 -> 0,85)
    ({"Alemão": "PROPN", "Penha": "PROPN", "operação": "NOUN", "deixou": "VERB", "nos": "ADP"},
     "Uma operação policial nos complexos do Alemão e da Penha deixou mortos, na zona norte do Rio", (),
     "Uma operação policial nos complexos do Alemão e da Penha deixou mortos"),
    # O aposto entre vírgulas fica; a vírgula decimal não separa orações
    ({"Estados": "PROPN", "Unidos": "PROPN", "Donald": "PROPN", "Trump": "PROPN", "anunciou": "VERB"},
     "O presidente dos Estados Unidos, Donald Trump, anunciou uma tarifa, diz a Casa Branca", (),
     "O presidente dos Estados Unidos, Donald Trump, anunciou uma tarifa"),
    ({"Guaíba": "PROPN", "atinge": "VERB"}, "Guaíba atinge 5,35 metros, diz órgão", (), "Guaíba atinge 5,35 metros"),
    # "Que notícia triste gente" tem verbo, mas nem nome nem palavra-chave: não é o fato
    ({"é": "AUX", "Preta": "PROPN", "Gil": "PROPN", "morreu": "VERB"},
     "Que notícia triste é essa, a Preta Gil morreu nos Estados Unidos", ("preta", "morreu"),
     "Que notícia triste é essa, a Preta Gil morreu nos Estados Unidos"),
])
def test_fact_clause(settings, verification_config, registry, rules, tags, claim, keywords, expected):
    service = make_service(settings, verification_config, registry, rules, tags=tags)
    assert service.fact_clause(claim, keywords) == expected


@pytest.mark.parametrize(("tags", "claim", "expected"), [
    # Dois verbos com o mesmo sujeito: a manchete costuma trazer só o primeiro (0,28 -> 0,82)
    ({"Robert": "PROPN", "Prevost": "PROPN", "é": "AUX", "eleito": "VERB", "adota": "VERB", "Leão": "PROPN"},
     "Robert Prevost é eleito papa e adota o nome de Leão XIV", "Robert Prevost é eleito papa"),
    ({"Brasil": "PROPN", "perde": "VERB", "Croácia": "PROPN", "está": "AUX"},
     "Brasil perde para a Croácia e está fora da Copa", "Brasil perde para a Croácia"),
    # Outro sujeito depois do "e": as duas orações ficam
    ({"Papa": "PROPN", "Francisco": "PROPN", "morre": "VERB", "Vaticano": "PROPN", "decreta": "VERB"},
     "Papa Francisco morre e Vaticano decreta luto", "Papa Francisco morre e Vaticano decreta luto"),
    # "e" entre nomes, antes do verbo, não separa
    ({"Lula": "PROPN", "Alckmin": "PROPN", "visitam": "VERB", "China": "PROPN"},
     "Lula e Alckmin visitam a China", "Lula e Alckmin visitam a China"),
])
def test_fact_clause_keeps_only_the_first_coordinated_verb(settings, verification_config, registry, rules, tags,
                                                           claim, expected):
    service = make_service(settings, verification_config, registry, rules, tags=tags)
    assert service.fact_clause(claim) == expected


# --- Checagens da Google Fact Check (alegação julgada e classificação da agência) ---


def test_rating_from_fact_check_api_defines_verdict(evidence_service, verification_config):
    evidences = build(evidence_service, verification_config, {"google_fact_check": [
        make_result(CLAIM, "https://www.aosfatos.org/noticias/x/", rating="Falso", publisher_name="Aos Fatos"),
        make_result(CLAIM, "https://checamos.afp.com/y", rating="Sem contexto", publisher_name="AFP Checamos"),
    ]})
    by_source = {e.source_name: e for e in evidences}
    assert by_source["Aos Fatos"].stance == "contradicts"
    assert by_source["Aos Fatos"].rating == "Falso"
    assert by_source["Aos Fatos"].retrieved_via == "Google Fact Check Tools"
    assert by_source["AFP Checamos"].stance == "neutral"
    assert by_source["AFP Checamos"].verdict is None
    # Checagens de agências diferentes sobre a mesma alegação são independentes
    assert all(e.independent for e in evidences)


@pytest.mark.parametrize("rating, verdict", [
    ("Falso", "false"), ("FALSO.", "false"), ("Enganoso", "false"), ("Fora de contexto", "false"),
    ("Verdadeiro", "true"), ("Verdadeiro, mas", None), ("Sem contexto", None), ("Exagerado", None),
    ("ENGANOSO: Publicação não menciona que a OMS não recomenda o remédio", "false"),
    ("Comprovado: o texto não é falso", "true"),
])
def test_rating_must_match_a_whole_label(evidence_service, rating, verdict):
    assert evidence_service.match_rating(rating) == verdict


def test_rating_from_unregistered_publisher_has_no_verdict(evidence_service, verification_config):
    # Só agências cadastradas dão veredito, mesmo que a API traga a checagem
    evidences = build(evidence_service, verification_config, {"google_fact_check": [
        make_result("Ivermectina tem 70% de eficácia contra a Covid", "https://checador-desconhecido.net/x",
                    rating="Falso", publisher_name="Checador Desconhecido"),
    ]})
    assert evidences[0].category == "unknown"
    assert evidences[0].verdict is None
    assert evidences[0].stance == "neutral"
    assert evidences[0].source_name == "Checador Desconhecido"


def test_claim_from_fact_check_api_is_the_rumor_itself(evidence_service, verification_config):
    # A API traz a alegação julgada pronta: o "não" é do boato, não da agência
    claim = "A cantora Marília Mendonça morreu na queda do avião"
    evidences = build_for(evidence_service, verification_config, claim, {"google_fact_check": [
        make_result("Marília Mendonça não morreu na queda do avião", "https://www.aosfatos.org/m",
                    rating="Falso", publisher_name="Aos Fatos"),
    ]})
    assert_stance(evidences, "not contradicts")
    result = make_result("Marília Mendonça não morreu", "https://www.aosfatos.org/m", rating="Falso")
    assert evidence_service.judged_claim(result, "false") == "Marília Mendonça não morreu"


def test_same_page_from_two_providers_is_deduplicated_keeping_the_verdict(evidence_service, verification_config):
    evidences = build(evidence_service, verification_config, {
        "lupa": [make_result("Ivermectina tem 70% de eficácia contra Covid, diz estudo",
                             "https://www.agencialupa.org/checagem/x")],
        "google_fact_check": [make_result("Ivermectina tem 70% de eficácia contra a Covid",
                                          "https://agencialupa.org/checagem/x/", rating="Falso")],
    })
    assert len(evidences) == 1
    assert evidences[0].verdict == "false"


def test_broader_rumor_from_fact_check_api_does_not_contradict_narrower_claim(
    settings, verification_config, registry, rules
):
    # "STF liberou a maconha" é falso; liberar o porte para uso pessoal, não. O modelo os viu como iguais
    claim = "O STF liberou o porte de maconha para uso pessoal"
    rumor = "STF liberou a maconha no Brasil"
    service = make_service(settings, verification_config, registry, rules, {rumor: 0.95, (claim, rumor): 0.95})
    evidences = build_for(service, verification_config, claim, {"google_fact_check": [
        make_result(rumor, "https://www.aosfatos.org/stf-maconha/", rating="Falso", publisher_name="Aos Fatos"),
    ]})
    assert_stance(evidences, "not contradicts")


def test_judged_claim_must_cover_most_of_the_claim(evidence_service):
    claim_stems = evidence_service.stems("Pix acima de R$ 5 mil será taxado pela Receita Federal")
    assert evidence_service.covers_claim("Pix acima de R$ 5.000 será taxado pela Receita Federal", claim_stems)
    assert not evidence_service.covers_claim("Pix será taxado", claim_stems)


# --- Rastreio dos candidatos (etapa 1 do plano: instrumentação) ---


def assess(service, verification_config, claim, results):
    return service.assess(make_outcome(verification_config, results), claim)


def test_assess_returns_the_same_evidences_as_build(evidence_service, verification_config):
    results = {"lupa": [make_result("É falso que a ivermectina tenha 70% de eficácia contra a Covid", URLS["lupa"])]}
    assessment = assess(evidence_service, verification_config, CLAIM, results)
    assert assessment.evidences == build(evidence_service, verification_config, results)
    assert [(t.stance, t.reason) for t in assessment.traces] == [("contradicts", "verdict")]
    assert assessment.evidences[0].reason == "verdict"


def test_trace_names_the_lock_that_kept_the_verdict_neutral(evidence_service, verification_config):
    # O mesmo caso do teste de mesmos nomes e outro fato: o rastreio diz qual trava segurou
    assessment = assess(evidence_service, verification_config, "STF condena Bolsonaro a 27 anos de prisão", {
        "lupa": [make_result("Bolsonaro no STF é falso", URLS["lupa"])],
    })
    trace = assessment.traces[0]
    assert (trace.verdict, trace.stance, trace.reason) == ("false", "neutral", "fact_not_in_title")


def test_trace_keeps_results_that_did_not_become_evidence(evidence_service, verification_config):
    assessment = assess(evidence_service, verification_config, CLAIM, {
        "folha": [
            # Duas palavras em comum, mas pouca semelhança: candidato que não vira evidência
            make_result("Covid: estudo sobre vacinas e ivermectina em idosos do interior paulista", URLS["folha"]),
            # Nenhuma palavra em comum: nem chega a candidato
            make_result("Paracetamol não causa autismo", "https://www1.folha.uol.com.br/y.shtml"),
        ],
    })
    assert assessment.evidences == []
    assert [(t.stance, t.reason) for t in assessment.traces] == [(None, "low_relevance")]
    assert assessment.below_overlap == 1


def test_trace_marks_the_dropped_copy_of_a_repeated_page(evidence_service, verification_config):
    assessment = assess(evidence_service, verification_config, CLAIM, {
        "lupa": [make_result("Ivermectina tem 70% de eficácia contra Covid, diz estudo",
                             "https://www.agencialupa.org/checagem/x")],
        "google_fact_check": [make_result("Ivermectina tem 70% de eficácia contra a Covid",
                                          "https://agencialupa.org/checagem/x/", rating="Falso")],
    })
    dropped = [t for t in assessment.traces if t.reason == "duplicate_url"]
    assert len(dropped) == 1
    assert dropped[0].stance is None
    assert len(assessment.traces) == 2
    assert len(assessment.evidences) == 1


@pytest.mark.parametrize(("kwargs", "expected"), [
    ({"verdict": "false", "category": "fact_checker", "relevance": 0.9}, ("contradicts", "verdict")),
    ({"verdict": "false", "category": "fact_checker", "relevance": 0.9, "same_fact": False,
      "blocked_by": "numbers"}, ("neutral", "numbers")),
    ({"verdict": "false", "category": "fact_checker", "relevance": 0.1}, ("neutral", "verdict_weak_match")),
    ({"verdict": None, "category": "fact_checker", "relevance": 0.9}, ("neutral", "no_verdict")),
    ({"verdict": None, "category": "unknown", "relevance": 0.9}, ("neutral", "unknown_source")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.9, "denial": True}, ("neutral", "denial")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.9, "out_of_window": True},
     ("neutral", "out_of_window")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.9, "numbers_match": False}, ("neutral", "numbers")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.99}, ("supports", "identical")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.6, "entailment": 0.9}, ("supports", "entailment")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.6, "entailment": 0.1},
     ("neutral", "entailment_low")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.8}, ("supports", "relevance")),
    ({"verdict": None, "category": "news_outlet", "relevance": 0.5}, ("neutral", "relevance_low")),
])
def test_classify_stance_explains_every_branch(evidence_service, kwargs, expected):
    assert evidence_service.classify_stance(**kwargs) == expected
    # A posição é sempre a mesma do detect_stance, que a decisão usa
    kwargs.pop("blocked_by", None)
    assert evidence_service.detect_stance(**kwargs) == expected[0]



# --- Texto gritado ou em minúsculas (etapa 4) ---


def test_shouted_claim_reaches_the_model_with_the_case_of_the_titles(settings, verification_config, registry, rules):
    headline = "STF condena Bolsonaro a 27 anos de prisão"
    model = FakeEntailmentModel({headline: 0.9})
    service = EvidenceService(settings, verification_config, registry, rules.stopwords, entailment_model=model)
    evidences = build_for(service, verification_config, "STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO", {
        "folha": [make_result(headline, URLS["folha"])],
        # A primeira palavra de um título não conta: a sigla no meio deste diz que "STF" é sigla
        "veja": [make_result("Defesa de Bolsonaro recorre ao STF", URLS["veja"])],
    })
    assert model.hypotheses == ["STF condena Bolsonaro a 27 anos de prisão"]
    assert evidences[0].stance == "supports"


def test_claim_with_normal_case_is_untouched(settings, verification_config, registry, rules):
    model = FakeEntailmentModel({})
    service = EvidenceService(settings, verification_config, registry, rules.stopwords, entailment_model=model)
    build_for(service, verification_config, "Seedorf é o novo técnico do Corinthians", {
        "folha": [make_result("CORINTHIANS ANUNCIA SEEDORF COMO NOVO TÉCNICO", URLS["folha"])],
    })
    assert model.hypotheses == ["Seedorf é o novo técnico do Corinthians"]
