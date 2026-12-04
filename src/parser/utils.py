import re
import string
from urllib.parse import urlencode

import scrapy


class CustomRequestException(Exception):
    def __int__(self, *args):
        if args:
            self.message = args[0]
        else:
            self.message = None

    def __str__(self):
        if self.message:
            return f"Custom Request Exception: {self.message}"
        return "Custom Request Exception has been raised"


class ExtractionError(Exception):
    def __int__(self, *args):
        if args:
            self.message = args[0]
        else:
            self.message = None

    def __str__(self):
        if self.message:
            return f"Extraction exception: {self.message}"
        return "Extraction exception has been raised"


def build_url(base_url: str, params: dict, is_plain: bool = False) -> str:
    """
    Собирает URL с query-параметрами.

    build_url("https://ishimpravda.ru/search/",
              {"q": "общественная палата", "chapter": "all",
               "month": "10", "year": "2026", "mode": "2"})
    -> "https://ishimpravda.ru/search/?q=%D0%BE%D0%B1...&chapter=all&month=10&year=2026&mode=2"
    """
    if not params or len(params) == 0:
        return base_url

    if is_plain:
        return (
            f"{base_url}"
            + "_".join(list(params.values())[:-1])
            + list(params.values())[-1]
        )
    return f"{base_url}?{urlencode(params)}"


def make_request(
    url: str, params: dict, callback=None, is_plain=False, meta: dict | None = None
) -> scrapy.Request:
    """Формирует scrapy.Request с параметрами в URL."""
    meta = meta or {}
    meta.setdefault("search_params", params)
    return scrapy.Request(
        url=build_url(url, params, is_plain), callback=callback, meta=meta
    )


def phrase_to_regex(phrase: str) -> re.Pattern:
    """
    Готовит regex, устойчивый к падежным окончаниям русского языка.
    'общественная палата' -> r'\\bобщественн\\w*\\s+палат\\w*'
    """
    stems = []
    for w in phrase.lower().split():
        stem = re.escape(w[:-2]) if len(w) > 4 else re.escape(w)
        stems.append(rf"\b{stem}\w*")
    return re.compile(r"\s+".join(stems), re.IGNORECASE)


def clean_text(text):
    if text is None or len(str(text)) == 0:
        return []
    # text = str(text).lower()
    text = re.sub(r"\\[n]", " ", text)
    text = re.sub(r"[\n]+", " ", text)
    text = text.replace("\x0c", "")
    # text = text.replace("\\", "")
    text = re.sub(f"[{re.escape(string.punctuation)}]", "", text)

    return text.lower()
