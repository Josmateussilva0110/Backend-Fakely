"""Pré-processamento do texto (RN04) e extração de características de estilo."""

from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.analysis_rules_service import AnalysisRules

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
_WHITESPACE_PATTERN = re.compile(r"\s+")
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
# Palavras com acentos e maiúsculas preservados (antes da normalização)
WORD_PATTERN = re.compile(r"\w+(?:[-']\w+)*")
_REPEATED_PUNCTUATION_PATTERN = re.compile(r"[!?]{2,}")
# Acima dessa proporção de maiúsculas o texto está "gritando" e a caixa não indica nome próprio
SHOUTING_UPPERCASE_RATIO = 0.7
# Título em que a maioria das palavras longas começa com maiúscula ("O Desenho Os Simpsons Previu a Nota")
# não mostra quais são nomes: fica de fora ao recuperar a caixa de um texto
TITLE_CASE_RATIO = 0.8
TITLE_CASE_MIN_WORD_LENGTH = 4
# Títulos curtos com dois nomes ("Defesa de Bolsonaro recorre ao STF") não são títulos em maiúsculas
TITLE_CASE_MIN_WORDS = 4
ACRONYM_MIN_LENGTH = 2
ACRONYM_MAX_LENGTH = 5
# "Leão XIV", "século XX": algarismo romano não é sigla
_ROMAN_NUMERAL_PATTERN = re.compile(r"[IVXLCDM]+")

# Recuo máximo até o último espaço ao encurtar: uma palavra enorme (um link) é cortada no meio mesmo
_TRUNCATE_MIN_KEEP_RATIO = 0.5
_ELLIPSIS = "…"


@dataclass(frozen=True)
class TextFeatures:
    word_count: int
    uppercase_ratio: float
    exclamation_count: int
    question_count: int
    repeated_punctuation_count: int
    sensational_terms: tuple[str, ...]
    alarmist_terms: tuple[str, ...]


def remove_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def normalize_text(text: str) -> str:
    text = URL_PATTERN.sub(" ", text)
    text = remove_accents(text.lower())
    return _WHITESPACE_PATTERN.sub(" ", text).strip()


def tokenize(normalized_text: str) -> list[str]:
    return _TOKEN_PATTERN.findall(normalized_text)


def is_shouting(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    return bool(letters) and sum(char.isupper() for char in letters) / len(letters) > SHOUTING_UPPERCASE_RATIO


def is_acronym(word: str, known: frozenset[str], shouting: bool) -> bool:
    """Sigla conhecida em qualquer caixa, ou palavra curta toda em maiúsculas num texto que não grita."""
    if normalize_text(word) in known:
        return True
    return (
        not shouting
        and ACRONYM_MIN_LENGTH <= len(word) <= ACRONYM_MAX_LENGTH
        and word.isalpha()
        and word.isupper()
        and not _ROMAN_NUMERAL_PATTERN.fullmatch(word)
    )


def find_terms(normalized_text: str, terms: frozenset[str]) -> tuple[str, ...]:
    return tuple(term for term in sorted(terms) if re.search(rf"\b{re.escape(term)}\b", normalized_text))


def extract_features(text: str, rules: AnalysisRules, title: str | None = None) -> TextFeatures:
    raw = f"{title}\n{text}" if title else text
    normalized = normalize_text(raw)

    letters = [char for char in raw if char.isalpha()]
    uppercase = sum(1 for char in letters if char.isupper())

    return TextFeatures(
        word_count=len(tokenize(normalize_text(text))),
        uppercase_ratio=round(uppercase / len(letters), 3) if letters else 0.0,
        exclamation_count=raw.count("!"),
        question_count=raw.count("?"),
        repeated_punctuation_count=len(_REPEATED_PUNCTUATION_PATTERN.findall(raw)),
        sensational_terms=find_terms(normalized, rules.sensational_terms),
        alarmist_terms=find_terms(normalized, rules.alarmist_terms),
    )


def describe_style_signals(features: TextFeatures, rules: AnalysisRules) -> list[str]:
    """Sinais de estilo comuns em desinformação; são alertas, não provas de falsidade."""
    thresholds = rules.style_thresholds
    signals = []
    if features.sensational_terms:
        signals.append(f"Termos sensacionalistas: {', '.join(features.sensational_terms)}")
    if features.alarmist_terms:
        signals.append(f"Afirmações alarmistas: {', '.join(features.alarmist_terms)}")
    if features.repeated_punctuation_count:
        signals.append("Uso de pontuação repetida (ex.: '!!!', '?!')")
    elif features.exclamation_count >= thresholds.excess_exclamation_min:
        signals.append("Excesso de pontos de exclamação")
    if features.uppercase_ratio > thresholds.uppercase_ratio_min:
        signals.append("Uso excessivo de letras maiúsculas")
    return signals


# Quantidades que identificam um fato: "morreu aos 86 anos" e "morre aos 93 anos" são fatos diferentes.
# Só tipos com unidade clara; um número solto ("acima de 5 mil") não diz o que mede
_NUMBER = r"\d+(?:[.,]\d+)*"
_SCALE = r"(?:\s+(mil|milhao|milhoes|bilhao|bilhoes))?"
_SCALES = {None: 1, "mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "bilhao": 1e9, "bilhoes": 1e9}
_QUANTITY_PATTERNS = {
    "age": re.compile(rf"\b(?:aos|com)\s+({_NUMBER})()\s+anos\b"),
    "percent": re.compile(rf"\b({_NUMBER})()\s*(?:%|por cento)"),
    "money": re.compile(rf"(?:r\$|us\$|u\$)\s*({_NUMBER}){_SCALE}"),
    "money_words": re.compile(rf"\b({_NUMBER}){_SCALE}\s+(?:de\s+)?(?:reais|dolares)\b"),
    "cents": re.compile(rf"\b({_NUMBER})()\s+centavos\b"),
    # Pena: "27 anos e 3 meses de prisão" e "1 ano de prisão" são condenações diferentes. Só com
    # prisão/reclusão/detenção: "70 anos no trono" ou "30 anos de debate" não dizem o que medem
    # Ano só com preposição ou dentro de data: "pagar 2000 reais" não é ano. "Eleições de 2026" e uma
    # matéria "em 2022" falam de eleições diferentes
    "year": re.compile(r"(?:\b(?:de|em|desde|ate)\s+|\d{1,2}/\d{1,2}/)((?:19|20)\d{2})()\b"),
    "sentence": re.compile(
        rf"\b({_NUMBER})()\s+anos?(?:\s+e\s+{_NUMBER}\s+mes(?:es)?)?\s+de\s+(?:prisao|reclusao|detencao)\b"
    ),
    # Mortos e casos de doença: "Surto de ebola deixa 65 mortos" sustentava "o ebola já matou mais de 40 mil
    # pessoas". Número trocado é o boato mais comum, e a contagem tem unidade clara ("mortos", "casos")
    "deaths": re.compile(rf"\b({_NUMBER}){_SCALE}\s+(?:de\s+)?(?:mortos|mortes|obitos|vitimas fatais)\b"),
    "deaths_verb": re.compile(
        rf"\b(?:matou|mataram|mata|matam)\s+(?:(?:mais|menos)\s+de\s+|cerca\s+de\s+|quase\s+)?"
        rf"({_NUMBER}){_SCALE}\s+pessoas\b"
    ),
    "cases": re.compile(rf"\b({_NUMBER}){_SCALE}\s+(?:de\s+)?casos\b"),
}
# Dinheiro escrito com símbolo ou por extenso é a mesma medida; "matou 40 mil pessoas" são 40 mil mortos
_QUANTITY_KIND = {"money_words": "money", "deaths_verb": "deaths"}
# Contagens que a imprensa atualiza com o tempo ("mais de 4 mil mortes" e, dias depois, "5,3 mil mortos"):
# só conflitam quando um valor passa deste múltiplo do outro, o que pega o número inventado (65 x 40 mil)
_COUNT_KINDS = frozenset({"deaths", "cases"})
COUNT_MAX_RATIO = 2.0


def parse_number(raw: str) -> float:
    """Número no formato brasileiro ou americano: "1.518" e "5.000" são milhares; "0,37" e "0.37", decimais."""
    if "," in raw:
        return float(raw.replace(".", "").replace(",", "."))
    groups = raw.split(".")
    if len(groups) > 1 and all(len(group) == 3 for group in groups[1:]):
        return float("".join(groups))
    return float(raw)


def extract_quantities(normalized_text: str) -> dict[str, set[float]]:
    """Idades, porcentagens, dinheiro, penas, anos, mortos e casos do texto normalizado ("5 mil" = 5000)."""
    found: dict[str, set[float]] = {}
    for name, pattern in _QUANTITY_PATTERNS.items():
        for match in pattern.finditer(normalized_text):
            value = parse_number(match.group(1)) * _SCALES[match.group(2) or None]
            found.setdefault(_QUANTITY_KIND.get(name, name), set()).add(round(value, 6))
    return found


def quantities_conflict(first: dict[str, set[float]], second: dict[str, set[float]]) -> bool:
    """Os dois textos citam a mesma medida (idade, porcentagem...) com valores diferentes."""
    return any(not _values_match(kind, first[kind], second[kind]) for kind in first.keys() & second.keys())


def _values_match(kind: str, first: set[float], second: set[float]) -> bool:
    if kind not in _COUNT_KINDS:
        return bool(first & second)
    return any(max(a, b) <= COUNT_MAX_RATIO * min(a, b) for a in first for b in second if a > 0 and b > 0)


def lacks_case(text: str) -> bool:
    """Texto todo em maiúsculas ou todo em minúsculas: a caixa das letras não diz quem é nome próprio."""
    letters = [char for char in text if char.isalpha()]
    return bool(letters) and (is_shouting(text) or not any(char.isupper() for char in letters))


def restore_case(text: str, references: list[str]) -> str:
    """Devolve a caixa das palavras como aparecem nos textos de referência (títulos encontrados na busca).

    "STF CONDENA BOLSONARO" vira "STF condena Bolsonaro" quando os títulos escrevem assim. Conta só as
    palavras do meio dos títulos (a primeira é maiúscula em qualquer frase) e ignora títulos gritados
    ou com todas as palavras em maiúscula. Palavra que os títulos não citam fica em minúscula.
    """
    styles = _case_styles(references)

    def restore(match: re.Match[str]) -> str:
        word = match.group(0)
        votes = styles.get(word.lower())
        style = max(("lower", "capital", "upper"), key=lambda s: votes[s]) if votes else "lower"
        if style == "upper":
            return word.upper()
        return word[:1].upper() + word[1:].lower() if style == "capital" else word.lower()

    restored = WORD_PATTERN.sub(restore, text)
    first = next((i for i, char in enumerate(restored) if char.isalpha()), None)
    return restored if first is None else restored[:first] + restored[first].upper() + restored[first + 1 :]


def _case_styles(references: list[str]) -> dict[str, Counter[str]]:
    styles: dict[str, Counter[str]] = {}
    for reference in references:
        words = WORD_PATTERN.findall(reference)
        if not words or is_shouting(reference) or _is_title_case(words):
            continue
        for word in words[1:]:
            if word.isupper() and len(word) > 1:
                style = "upper"
            else:
                style = "capital" if word[0].isupper() else "lower"
            styles.setdefault(word.lower(), Counter())[style] += 1
    return styles


def _is_title_case(words: list[str]) -> bool:
    long_words = [w for w in words if len(w) >= TITLE_CASE_MIN_WORD_LENGTH and w[0].isalpha()]
    if len(long_words) < TITLE_CASE_MIN_WORDS:
        return False
    return sum(w[0].isupper() for w in long_words) / len(long_words) >= TITLE_CASE_RATIO


# Caracteres invisíveis que colam palavras ("governo\u200b") e caracteres de controle (o nulo quebra o
# PostgreSQL); quebras de linha e tabulação ficam
_INVISIBLE_CHARS = "\u200b\u200c\u200d\u2060\ufeff\u00ad"
# Surrogate solto ("\\ud800" num JSON) também sai: não é UTF-8 válido e o PostgreSQL recusa ao gravar
_CONTROL_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]|[" + _INVISIBLE_CHARS + "]")
# Um só \s* antes da barra opcional: com "<\s*/?\s*", um "<" seguido de 100 mil espaços levava 47 s de
# CPU (retrocesso quadrático), travando o processo inteiro
_HTML_TAG_PATTERN = re.compile(r"<\s*(?:/\s*)?[a-zA-Z!][^<>]*>")
_HTML_CODE_TAGS = ("script", "style")
# Marcas de formatação do WhatsApp e de markdown: *negrito*, _itálico_, ~riscado~, ```monoespaçado```
_FORMATTING_PATTERN = re.compile(r"[*_~`]+")
_SPACES_PATTERN = re.compile(r"[ \t\u00a0]+")
# Só emojis, nas mesmas faixas que a escolha da frase já usava (com cor de pele e seletores de variação).
# Por categoria Unicode, "40°C" virava "40" + quebra de frase + "C" e "®" sumia
_EMOJI_RUN_PATTERN = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0e\ufe0f\u200d]+")


def remove_control_chars(text: str) -> str:
    """Tira caracteres de controle e invisíveis; o espaço sem quebra vira espaço comum."""
    return _CONTROL_PATTERN.sub("", text).replace("\u00a0", " ")


def clean_for_analysis(text: str) -> str:
    """Texto como o usuário colou → texto para a análise, sem mudar palavras nem o sentido.

    Tira HTML (sem o conteúdo de <script> e <style>), marcas de formatação do WhatsApp e caracteres
    invisíveis, que entravam na frase e nas palavras-chave ("stf</b", "~antes", "governo\u200b"); emojis viram
    quebra de frase. O texto gravado e exibido é o original.
    """
    text = remove_control_chars(text)
    if _HTML_TAG_PATTERN.search(text):
        text = _strip_html(text)
    text = html.unescape(text)
    text = _drop_emojis(_FORMATTING_PATTERN.sub(" ", text))
    lines = (_SPACES_PATTERN.sub(" ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def _drop_emojis(text: str) -> str:
    """Cada sequência de emojis vira quebra de frase, como a escolha da frase já os tratava.

    Nas mensagens o emoji marca o fim da frase mesmo antes de minúscula ("morreu no Einstein 😢 o rei
    do futebol se foi"): trocar por espaço juntava a frase com o comentário seguinte.
    """
    return _EMOJI_RUN_PATTERN.sub("\n", text)


def _strip_html(text: str) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(text, "html.parser")
    for tag in soup(_HTML_CODE_TAGS):
        tag.decompose()
    return soup.get_text(" ")


def truncate_at_word(text: str, max_length: int) -> str:
    """Encurta para exibição sem partir a última palavra ("núcleo celula") e marca o corte com reticências."""
    if len(text) <= max_length:
        return text
    cut = text[: max_length - len(_ELLIPSIS)]
    last_space = cut.rfind(" ")
    if last_space >= max_length * _TRUNCATE_MIN_KEEP_RATIO:
        cut = cut[:last_space]
    return cut.rstrip(" ,;:.-–—") + _ELLIPSIS
