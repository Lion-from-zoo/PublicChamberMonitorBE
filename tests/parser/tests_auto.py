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
    ids=["ishimpravda.ru", "op72.ru"],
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
    ids=["И.п.", "Р.п.", "Д.п.", "В.п.", "Upper case", "spaces"],
)
def test_matches_phrase_in_different_forms(pattern, text):
    assert pattern.search(text), f"Шаблон {pattern.pattern!r} должен находить {text!r}"


@pytest.mark.parametrize(
    "text,expected",
    [
        # Обычный текст с пунктуацией
        ("Привет, мир!", "привет мир"),
        ("Ёлка, ёж!", "ёлка ёж"),
        ("Цена: 100 руб.", "цена 100 руб"),
        # Регистр и пробелы
        ("Hello   WORLD", "hello   world"),
        ("  Пробелы  ", "  пробелы  "),
        # Переводы строк
        ("Первая строка\nВторая строка", "первая строка вторая строка"),
        ("Новая\n\nстрока", "новая строка"),
        # Литерал "\n" из двух символов: обратный слэш + n
        ("Строка\\nс переносом", "строка с переносом"),
        # Спецсимвол \x0c удаляется без замены на пробел
        ("Текст\x0c с формой", "текст с формой"),
        # Удаление ASCII-пунктуации
        ("a_b-c", "abc"),
        ("test@example.com", "testexamplecom"),
        ("!!!???", ""),
        ("123,45", "12345"),
        # Комплексный тест
        (
            "«Гордость нации\x0c – 2026»  \n\nТюменцы удостоились высокой награды VII Всероссийской \nобщественной премии   \n\nокружного \n\nнаграждения \n\nпобедителей \n\n5  октября  в  Челябинске  -  столице  Южного  Урала!",
            "«гордость нации – 2026»   тюменцы удостоились высокой награды vii всероссийской  общественной премии    окружного  награждения  победителей  5  октября  в  челябинске    столице  южного  урала",
        ),
    ],
    ids=[
        "Обычный текст с пунктуацией 1",
        "Обычный текст с пунктуацией 2",
        "Обычный текст с пунктуацией 3",
        "Регистр и пробелы 1",
        "Регистр и пробелы 2",
        "Переводы строк 1",
        "Переводы строк 2",
        'Литерал "\\n" из двух символов: обратный слэш + n',
        "Спецсимвол \\x0c удаляется без замены на пробел",
        "Удаление ASCII-пунктуации 1",
        "Удаление ASCII-пунктуации 2",
        "Удаление ASCII-пунктуации 3",
        "Удаление ASCII-пунктуации 4",
        "Комплексный тест",
    ],
)
def test_clean_text(text, expected):
    assert clean_text(text) == expected
