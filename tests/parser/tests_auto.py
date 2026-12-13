import pytest

from src.parser.utils import build_url, clean_text, phrase_to_regex


@pytest.mark.parametrize(
    "bu,prm,is_p,res_correct",
    [
        (
            "https://ishimpravda.ru/search/",
            {
                "q": "общественная палата",
                "chapter": "all",
                "month": "10",
                "year": "2026",
                "mode": "2",
            },
            False,
            "https://ishimpravda.ru/search/?q=%D0%BE%D0%B1%D1%89%D0%B5%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D0%B0%D1%8F+%D0%BF%D0%B0%D0%BB%D0%B0%D1%82%D0%B0&chapter=all&month=10&year=2026&mode=2",
        ),
        (
            "https://www.op72.ru/",
            {"month": "october", "year": "26", "format": ".html"},
            True,
            "https://www.op72.ru/october_26.html",
        ),
    ],
    ids=[
        "2) Проверка составления url для ishimpravda.ru поиск на сайте",
        "1) Проверка составления url для op72.ru архив сентября",
    ],
)
def test_build_url(bu, prm, is_p, res_correct):

    res = build_url(bu, prm, is_p)

    assert res == res_correct


PHRASE = "общественная палата"


@pytest.fixture()
def pattern():
    return phrase_to_regex(PHRASE)


@pytest.mark.parametrize(
    "text",
    [
        "общественная палата",
        "общественной палаты",
        "общественную палату",
        "общественных палат",
        "Общественная Палата",
        "общественная   палата",
    ],
    ids=[
        "3) Проверка поиска общественная палата в тексте в И.п.",
        "4) Проверка поиска общественная палата в тексте в Р.п.",
        "x) Проверка поиска общественная палата в тексте в Д.п.",
        "5) Проверка поиска общественная палата в тексте в В.п.",
        "6) Проверка поиска общественная палата в тексте в верхнем регистре",
        "7) Проверка поиска общественная палата в тексте с множеством проблеов",
    ],
)
def test_matches_phrase_in_different_forms(pattern, text):
    assert pattern.search(text), f"Шаблон {pattern.pattern!r} должен находить {text!r}"


@pytest.mark.parametrize(
    "text,expected",
    [
        # Обычный текст с пунктуацией
        ("Привет, мир!", "привет мир"),
        # Регистр и пробелы
        ("Hello WORLD", "hello world"),
        # Переводы строк
        ("Новая\n\nстрока", "новая строка"),
        # Литерал "\n" из двух символов: обратный слэш + n
        ("Строка\\nс переносом", "строка с переносом"),
        # Спецсимвол \x0c удаляется без замены на пробел
        ("Текст\x0c с формой", "текст с формой"),
    ],
    ids=[
        "8) Проверка очитки текста от пунктуации",
        "9) Проверка очитки текста перевод в нижний регистр",
        "10) Проверка очистки текста от символа переноса строки \n",
        "11) D1-fixed Проверка очистки текста от символа переноса строки \\n",
        "D2-fixed) Спецсимвол \\x0c удаляется без замены на пробел",
    ],
)
def test_clean_text(text, expected):
    assert clean_text(text) == expected
