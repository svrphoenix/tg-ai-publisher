import re
from functools import lru_cache

from pymorphy3 import MorphAnalyzer

_UKRAINIAN_TOKEN = re.compile(
    r"[а-яіїєґ]+(?:['’ʼʻ][а-яіїєґ]+)*(?:-[а-яіїєґ]+(?:['’ʼʻ][а-яіїєґ]+)*)*",
    re.IGNORECASE,
)
_APOSTROPHES = "'’ʼʻ"
_APOSTROPHE_PATTERN = re.compile(f"[{re.escape(_APOSTROPHES)}]")


@lru_cache(maxsize=1)
def _morph_analyzer() -> MorphAnalyzer:
    return MorphAnalyzer(lang="uk")


@lru_cache(maxsize=1024)
def _keyword_pattern(keyword: str) -> re.Pattern[str]:
    matches = list(_UKRAINIAN_TOKEN.finditer(keyword))
    if not matches:
        return _literal_pattern(keyword)

    parts: list[str] = []
    previous_end = 0
    for match in matches:
        separator = keyword[previous_end : match.start()]
        if separator and not separator.isspace():
            return _literal_pattern(keyword)
        if separator:
            parts.append(r"\s+")
        token = match.group()
        parts.append("-".join(_word_pattern(part) for part in token.split("-")))
        previous_end = match.end()

    if keyword[previous_end:].strip():
        return _literal_pattern(keyword)

    return re.compile(
        r"(?<!\w)" + "".join(parts) + r"(?!\w)",
        re.IGNORECASE,
    )


def _literal_pattern(keyword: str) -> re.Pattern[str]:
    return re.compile(
        r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
        re.IGNORECASE,
    )


def _word_pattern(word: str) -> str:
    forms = sorted(dict.fromkeys(_word_forms(_normalize_apostrophes(word))))
    return "(?:" + "|".join(_escape_apostrophes(form) for form in forms) + ")"


def _normalize_apostrophes(word: str) -> str:
    return _APOSTROPHE_PATTERN.sub("'", word)


def _escape_apostrophes(word: str) -> str:
    parts = _APOSTROPHE_PATTERN.split(word)
    return "['’ʼʻ]".join(re.escape(part) for part in parts)


@lru_cache(maxsize=1024)
def _word_forms(word: str) -> frozenset[str]:
    analyzer = _morph_analyzer()
    forms: set[str] = {word}
    for parse in analyzer.parse(word):
        if all(
            unit.__class__.__name__ == "DictionaryAnalyzer"
            for unit, *_ in parse.methods_stack
        ):
            forms.update(form.word for form in parse.lexeme)
    return frozenset(forms)


def keyword_matches(keyword: str, text: str | None) -> bool:
    """Return whether text contains a whole-word or inflected keyword."""
    normalized = " ".join(keyword.strip().casefold().split())
    if not normalized or not text or not text.strip():
        return False
    return _keyword_pattern(normalized).search(text) is not None