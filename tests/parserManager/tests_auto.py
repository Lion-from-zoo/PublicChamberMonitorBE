import pytest

from src.parserManager.utils import _str_sites_include, str_dates_to_unix_set


@pytest.mark.parametrize(
    "sites_ls,sites_text",
    [
        (
            ["tumentoday.ru", "t-l.ru", "toptyumen.ru"],
            "(site:tumentoday.ru OR site:t-l.ru OR site:toptyumen.ru)",
        ),
        ([], ""),
        (["t-l.ru"], "(site:t-l.ru)"),
    ],
    ids=[
        "16) Проверка составления фильтра по доменам: 3 домена(tumentoday.ru, t-l.ru, toptyumen.ru)",
        "17) Проверка составления фильтра по доменам: 0 доменов",
        "15) Проверка составления фильтра по доменам: 1 домен (t-l.ru)",
    ],
)
def test__str_sites_include(sites_ls, sites_text):
    assert _str_sites_include(sites_ls) == sites_text


@pytest.mark.parametrize(
    "dates_ls,dates_unix_set",
    [
        (
            ["2026-12-01", "2026-12-12"],
            (1796065200.0, 1797015600.0),
        ),
    ],
    ids=[
        "18) Проверка перевода даты из строки в unix",
    ],
)
def test_str_dates_to_unix_set(dates_ls, dates_unix_set):
    assert str_dates_to_unix_set(dates_ls[0], dates_ls[1]) == dates_unix_set
