import threading
import time
from datetime import date, timedelta

import httpx
import pytest
from pydantic import SecretStr

from app.integrations.search_client import SearchError, SearchResult
from app.services.evidence_search_service import EvidenceSearchService, SearchProvider
from tests.fakes import FakeSearchClient, FakeTagger, make_result

USER_TITLE = "Ivermectina tem 70% de eficácia contra a Covid, diz estudo"
USER_CLAIM = "Um estudo divulgado nas redes afirma que a ivermectina tem 70% de eficácia contra a Covid-19."


def build_service(settings, config, rules, clients: dict) -> EvidenceSearchService:
    providers = [SearchProvider(source, clients[source.key]) for source in config.sources if source.key in clients]
    return EvidenceSearchService(settings, rules.stopwords, providers)


def without_extra_query(settings):
    # A consulta extra soma uma busca por site; estes testes contam só as da nova tentativa
    return settings.model_copy(update={"verification_extra_query_keywords": 0})


def with_extra_query(settings):
    # Desligada por padrão; os testes dela a ligam com 3 palavras
    return settings.model_copy(update={"verification_extra_query_keywords": 3})


def test_config_lists_search_providers(production_verification_config):
    # Só sites cujos robots.txt e termos de uso permitem a busca por programas. Fora: CNN Brasil e Comprova
    # (robots.txt veda /wp-json/), Lupa e Exame (termos proíbem coleta), InfoMoney (sem termos públicos)
    # e a API do Poder360 (leva ~20 s, acima do limite de tempo).
    # Feeds RSS no índice local (07/12/2026): Agência Brasil, Folha e Poder360. Fora: O Globo, UOL, Metrópoles
    # e Estadão (termos proíbem robôs), g1 (sem termos do site; o grupo proíbe), BBC (proíbe extrair títulos
    # do feed) e CNN Brasil (proíbe reproduzir o conteúdo, mesmo em parte)
    keys = [s.key for s in production_verification_config.sources]
    assert keys == [
        "folha", "veja", "boatos", "e_farsas", "agencia_publica", "google_fact_check",
        "agencia_brasil", "folha_rss", "poder360",
    ]  # fmt: skip


@pytest.mark.parametrize(("api_key", "enabled"), [(None, False), (SecretStr("k"), True)])
def test_google_fact_check_is_only_enabled_with_api_key(settings, production_verification_config, rules, api_key,
                                                        enabled):
    with_or_without = settings.model_copy(update={"google_fact_check_api_key": api_key})
    with httpx.Client() as http:
        service = EvidenceSearchService.build(with_or_without, production_verification_config, rules.stopwords, http)
    assert ("Google Fact Check Tools" in service.provider_names) == enabled


def keyword_service(settings, rules, tags=None, acronyms=False, generic=False, fact_verbs=False):
    """Serviço só para extrair palavras-chave, com as regras de cada teste ligadas."""
    return EvidenceSearchService(
        settings,
        rules.stopwords,
        [],
        acronyms=rules.acronyms if acronyms else frozenset(),
        tagger=FakeTagger(tags) if tags is not None else None,
        generic_terms=rules.generic_terms if generic else frozenset(),
        fact_verb_stems=rules.fact_verb_stems if fact_verbs else frozenset(),
    )


@pytest.mark.parametrize(("text", "tags", "rules_on", "expected"), [
    # Em maiúsculas não há como saber o que é nome: siglas conhecidas primeiro
    ("URGENTE: STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO", None, {"acronyms"},
     ["stf", "bolsonaro", "condena", "prisao"]),
    # Substantivos e nomes antes de verbos; adjetivos ficam de fora
    ("Donald anunciou tarifas elevadas sobre produtos importados",
     {"Donald": "PROPN", "anunciou": "VERB", "importados": "ADJ", "elevadas": "ADJ", "sobre": "ADP"}, {"acronyms"},
     ["donald", "tarifas", "produtos", "anunciou"]),
    # Por tamanho, "categoria" e "medalha" tirariam "ouro" da busca: vale a ordem da frase
    ("Beatriz Souza conquistou ouro acima da categoria medalha", {"conquistou": "VERB", "acima": "ADV"}, set(),
     ["beatriz", "souza", "ouro", "categoria"]),
    # De um nome composto ficam a primeira e a última parte: "Donald John Trump" tiraria "tarifa"
    ("Donald John Trump anuncia tarifa", {"Donald": "PROPN", "John": "PROPN", "Trump": "PROPN", "anuncia": "VERB"},
     set(), ["donald", "trump", "tarifa", "anuncia"]),
    # Dias e meses não identificam o assunto
    ("Mina rompeu domingo Maceió após anos", {"rompeu": "VERB"}, {"generic"}, ["mina", "maceio", "apos", "rompeu"]),
    # Em maiúsculas o modelo erra a classe ("TRUMP ANUNCIA" vira organização): ele recebe o texto em minúsculas
    ("URGENTE STF CONDENA BOLSONARO A 27 ANOS DE PRISÃO", {"urgente": "ADJ", "condena": "VERB"},
     {"acronyms", "generic", "fact_verbs"}, ["stf", "condena", "bolsonaro", "prisao"]),
    # Verbo do fato disputa com os substantivos pela posição: "prisao" e "trama" aparecem em qualquer notícia
    ("STF condena Bolsonaro por trama golpista e prisão",
     {"STF": "PROPN", "Bolsonaro": "PROPN", "condena": "VERB", "por": "ADP"}, {"acronyms", "fact_verbs"},
     ["stf", "condena", "bolsonaro", "trama"]),
])
def test_extract_keywords(settings, rules, text, tags, rules_on, expected):
    service = keyword_service(settings, rules, tags, "acronyms" in rules_on, "generic" in rules_on,
                              "fact_verbs" in rules_on)
    assert service.extract_keywords(text) == expected


def test_extract_keywords_prefers_specific_words(settings, rules):
    keywords = keyword_service(settings, rules).extract_keywords(USER_CLAIM, USER_TITLE)
    assert len(keywords) == settings.verification_max_keywords
    assert {"ivermectina", "eficacia"} <= set(keywords)


def test_extract_keywords_prioritizes_proper_nouns(settings, rules):
    text = "Fauci admitiu no Senado americano que Bolsonaro estava certo sobre o tratamento precoce."
    keywords = keyword_service(settings, rules).extract_keywords(text)
    assert keywords[:2] == ["bolsonaro", "senado"]
    assert "fauci" in keywords


def test_extract_keywords_handles_acronyms(settings, rules):
    service = keyword_service(settings, rules, acronyms=True)
    assert service.extract_keywords("o stf condenou o bolsonaro e o governo vai taxar o pix")[:2] == ["stf", "pix"]
    # Sigla desconhecida em maiúsculas também vale; número romano não
    keywords = service.extract_keywords("As chuvas foram provocadas pelo HAARP, segundo o papa Leão XIV")
    assert keywords[0] == "haarp"
    assert "xiv" not in keywords


def test_extract_keywords_joins_names_through_connectors_and_keeps_acronyms(settings, rules):
    tags = {"Banco": "PROPN", "Central": "PROPN", "Brasil": "PROPN", "ONU": "PROPN", "do": "ADP", "e": "CCONJ"}
    service = keyword_service(settings, rules, tags, acronyms=True)
    keywords = service.extract_keywords("Banco Central do Brasil ONU e taxa")
    assert set(keywords) == {"banco", "brasil", "onu", "taxa"}


def test_other_verbs_stay_behind_the_nouns(settings, rules):
    tags = {"Donald": "PROPN", "anunciou": "VERB", "sobre": "ADP"}
    service = keyword_service(settings, rules, tags, fact_verbs=True)
    assert service.extract_keywords("Donald anunciou tarifas sobre produtos importados")[-1] != "anunciou"


def test_extract_keywords_skips_dates_and_scores(settings, rules):
    text = "Brasil perde para o Japão de 3x2 no amistoso em 14/11/2026 na COP30"
    keywords = keyword_service(settings, rules, acronyms=True).extract_keywords(text)
    assert "3x2" not in keywords
    assert "14/11/2026" not in keywords
    assert "cop30" in keywords


def test_collects_results_per_source(settings, verification_config, rules):
    lupa = FakeSearchClient([make_result("É falso que a ivermectina tenha 70% de eficácia", "https://agencialupa.org/x")])
    outcome = build_service(settings, verification_config, rules, {"lupa": lupa}).search(USER_CLAIM, USER_TITLE)
    assert outcome.sources_checked == ("Agência Lupa",)
    assert outcome.results[0].source.key == "lupa"
    assert len(outcome.results[0].results) == 1
    assert outcome.accessed_at.tzinfo is not None


def test_failed_source_is_reported_without_breaking(settings, verification_config, rules):
    clients = {"lupa": FakeSearchClient(error=True), "folha": FakeSearchClient([])}
    outcome = build_service(settings, verification_config, rules, clients).search(USER_CLAIM, USER_TITLE)
    assert outcome.sources_failed == ("Agência Lupa",)
    assert outcome.sources_checked == ("Folha de S.Paulo",)


def test_each_source_reports_how_long_it_took(settings, verification_config, rules):
    clients = {
        "lupa": FakeSearchClient(error=True),
        "folha": FakeSearchClient([make_result("Ivermectina covid", "https://www1.folha.uol.com.br/a")]),
    }
    outcome = build_service(settings, verification_config, rules, clients).search(USER_CLAIM, USER_TITLE)
    timings = {t.source: t for t in outcome.timings}
    assert (timings["Agência Lupa"].status, timings["Agência Lupa"].results) == ("error", 0)
    assert (timings["Folha de S.Paulo"].status, timings["Folha de S.Paulo"].results) == ("ok", 1)
    assert all(t.seconds >= 0 for t in outcome.timings)


def test_source_over_the_total_time_is_reported_as_timeout(settings, verification_config, rules):
    class Slow(FakeSearchClient):
        def search(self, query, limit, period=None):
            time.sleep(0.3)
            return super().search(query, limit, period)

    fast = settings.model_copy(update={"verification_total_timeout_seconds": 0.05})
    service = build_service(fast, verification_config, rules, {"folha": Slow([])})
    outcome = service.search(USER_CLAIM, USER_TITLE)
    service.close()
    assert outcome.sources_failed == ("Folha de S.Paulo",)
    assert [(t.source, t.status) for t in outcome.timings] == [("Folha de S.Paulo", "timeout")]


def test_retries_with_fewer_keywords_when_empty(settings, verification_config, rules):
    lupa = FakeSearchClient([])
    service = build_service(without_extra_query(settings), verification_config, rules, {"lupa": lupa})
    service.search(USER_CLAIM, USER_TITLE)
    assert len(lupa.queries) == 2
    assert len(lupa.queries[1].split()) == settings.verification_min_keywords


def test_text_without_keywords_skips_search(settings, verification_config, rules):
    lupa = FakeSearchClient([])
    assert build_service(settings, verification_config, rules, {"lupa": lupa}).search("de o a e", None) is None
    assert lupa.queries == []


def test_retries_with_specific_keywords_when_results_are_off_topic(settings, verification_config, rules):
    folha = FakeSearchClient([make_result("Sob chuva, ato contra Temer em Curitiba reúne 250 pessoas",
                                          "https://www1.folha.uol.com.br/poder/ato.shtml")])
    service = build_service(without_extra_query(settings), verification_config, rules, {"folha": folha})
    outcome = service.search(USER_CLAIM, USER_TITLE)
    assert len(folha.queries) == 2
    # A página repetida na segunda busca não é duplicada
    assert len(outcome.results[0].results) == 1


def test_does_not_retry_when_results_mention_specific_keywords(settings, verification_config, rules):
    service = build_service(without_extra_query(settings), verification_config, rules, {})
    specific = service.extract_keywords(USER_CLAIM, USER_TITLE)[: settings.verification_min_keywords]
    folha = FakeSearchClient([make_result(" ".join(specific).title(), "https://www1.folha.uol.com.br/a.shtml")])
    service = build_service(without_extra_query(settings), verification_config, rules, {"folha": folha})
    service.search(USER_CLAIM, USER_TITLE)
    assert len(folha.queries) == 1


def test_news_date_adds_a_search_within_the_publication_window(settings, verification_config, rules):
    # A eliminação de 2022 ficava enterrada por matérias de 2026 com os mesmos nomes
    old = make_result("Brasil é eliminado pela Croácia nos pênaltis", "https://veja.abril.com.br/croacia")
    veja = FakeSearchClient([old])
    folha = FakeSearchClient([], supports_period=False)
    service = build_service(settings, verification_config, rules, {"veja": veja, "folha": folha})
    service.search("Brasil perde para a Croácia nos pênaltis", reference_date=date(2022, 12, 9))
    window = timedelta(days=settings.evidence_support_window_days)
    # A busca sem data continua: checagens de boatos antigos são de anos antes
    assert None in veja.periods
    assert (date(2022, 12, 9) - window, date(2022, 12, 9) + window) in veja.periods
    assert all(period is None for period in folha.periods)
    # Sem a data da notícia, nenhuma busca por período
    veja.periods.clear()
    service.search("Brasil perde para a Croácia nos pênaltis")
    assert veja.periods and all(period is None for period in veja.periods)


def test_extra_query_uses_the_words_that_did_not_fit(settings, verification_config, rules):
    service = build_service(with_extra_query(settings), verification_config, rules, {})
    keywords = service.extract_keywords(USER_CLAIM, USER_TITLE)
    extra = service.extra_query(USER_CLAIM, USER_TITLE, keywords)
    assert extra[0] == keywords[0]
    assert not set(extra[1:]) & set(keywords)
    assert 2 <= len(extra) - 1 <= 3


def test_extra_query_is_skipped_when_almost_nothing_is_left(settings, verification_config, rules):
    service = build_service(with_extra_query(settings), verification_config, rules, {})
    claim = "Ivermectina cura covid rapidamente hoje"
    assert service.extra_query(claim, None, service.extract_keywords(claim)) is None


def test_extra_query_results_are_merged_without_duplicates(settings, verification_config, rules):
    page = make_result("Ivermectina não tem eficácia contra a Covid", "https://agencialupa.org/x")
    lupa = FakeSearchClient([page])
    service = build_service(with_extra_query(settings), verification_config, rules, {"lupa": lupa})
    outcome = service.search(USER_CLAIM, USER_TITLE)
    assert len(lupa.queries) >= 2
    assert len(outcome.results[0].results) == 1


def test_sentence_provider_searches_the_whole_claim_once(settings, verification_config, rules):
    google, folha = FakeSearchClient([]), FakeSearchClient([])
    clients = {"google_fact_check": google, "folha": folha}
    outcome = build_service(settings, verification_config, rules, clients).search(
        USER_CLAIM, USER_TITLE, reference_date=date(2026, 8, 13)
    )
    # Só a afirmação, sem nova tentativa nem janela de data
    assert google.queries == [USER_CLAIM]
    # A consulta extra sai em paralelo: a ordem de chegada ao site não é fixa
    assert " ".join(outcome.keywords) in folha.queries


class ParallelOnlySite(FakeSearchClient):
    """Site que só responde quando as três consultas já chegaram: em sequência, a barreira esgota o tempo.

    A principal responde por último, para conferir que a ordem dos resultados não depende da chegada.
    """

    def __init__(self, main_query: str, pages: dict[str, list[SearchResult]]):
        super().__init__()
        self.main_query = main_query
        self.pages = pages
        self.all_arrived = threading.Barrier(3, timeout=5)

    def search(self, query, limit, period=None):
        super().search(query, limit, period)
        self.all_arrived.wait()
        kind = "period" if period else "main" if query == self.main_query else "extra"
        if kind == "main":
            time.sleep(0.05)
        return self.pages[kind]


def test_extra_and_period_queries_run_in_parallel_and_keep_the_order(settings, verification_config, rules):
    service = build_service(with_extra_query(settings), verification_config, rules, {})
    keywords = service.extract_keywords(USER_CLAIM, USER_TITLE)
    # A manchete principal cita as palavras mais específicas: sem nova tentativa com menos palavras
    main = make_result(" ".join(keywords).title(), "https://veja.abril.com.br/main")
    extra = make_result("Outra manchete", "https://veja.abril.com.br/extra")
    period = make_result("Manchete da época", "https://veja.abril.com.br/period")
    veja = ParallelOnlySite(" ".join(keywords), {"main": [main], "extra": [extra, main], "period": [period, extra]})
    service = build_service(with_extra_query(settings), verification_config, rules, {"veja": veja})
    outcome = service.search(USER_CLAIM, USER_TITLE, reference_date=date(2026, 8, 13))
    service.close()
    assert outcome.sources_failed == ()
    # Principal, extra e janela, nessa ordem e sem repetir páginas
    assert [r.url for r in outcome.results[0].results] == [main.url, extra.url, period.url]


def test_failure_in_a_parallel_query_fails_the_source(settings, verification_config, rules):
    class FailsWithPeriod(FakeSearchClient):
        def search(self, query, limit, period=None):
            if period is not None:
                raise SearchError("site indisponível")
            return super().search(query, limit, period)

    veja = FailsWithPeriod([make_result("Ivermectina covid", "https://veja.abril.com.br/a")])
    service = build_service(settings, verification_config, rules, {"veja": veja})
    outcome = service.search(USER_CLAIM, USER_TITLE, reference_date=date(2026, 8, 13))
    service.close()
    assert outcome.sources_failed == ("Veja",)
    assert outcome.results == ()
