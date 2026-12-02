from types import SimpleNamespace

from app.ml.part_of_speech_tagger import PartOfSpeechTagger


class CountingPipeline:
    """Substitui o spaCy: cada palavra vira substantivo e as chamadas são contadas."""

    def __init__(self):
        self.calls = 0

    def __call__(self, text: str):
        self.calls += 1
        return [SimpleNamespace(text=word, pos_="NOUN", is_punct=False, is_space=False) for word in text.split()]


def test_repeated_text_is_tagged_once():
    nlp = CountingPipeline()
    tagger = PartOfSpeechTagger(nlp, cache_max_entries=10)
    first = tagger.tag("STF condena Bolsonaro")
    first.append(("alterado", "X"))
    # A lista devolvida é nova: alterá-la não muda a próxima resposta
    assert tagger.tag("STF condena Bolsonaro") == [("STF", "NOUN"), ("condena", "NOUN"), ("Bolsonaro", "NOUN")]
    assert nlp.calls == 1


def test_cache_is_bounded_and_can_be_disabled():
    nlp = CountingPipeline()
    tagger = PartOfSpeechTagger(nlp, cache_max_entries=1)
    tagger.tag("primeira frase")
    tagger.tag("segunda frase")
    tagger.tag("primeira frase")
    assert nlp.calls == 3

    nlp = CountingPipeline()
    tagger = PartOfSpeechTagger(nlp)
    tagger.tag("frase")
    tagger.tag("frase")
    assert nlp.calls == 2
