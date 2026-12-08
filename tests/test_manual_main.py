# run_spider.py

# importing necessary functions from dotenv library
import datetime
import json

from dotenv import load_dotenv

from src.parserManager.utils import get_url_params
from tests.parser.tests_manual import (
    test_ddg_spider,
    test_manual_spyder,
    test_manual_VKAPIWall,
    test_manual_VKAPIWall_wt,
)

# loading variables from .env file
load_dotenv()


def test_get_url_params():
    pn1 = {
        "q": {"local_name": "q", "default": ""},
        "page": {"local_name": "page", "default": "0"},
    }

    pn2 = {
        "month": {"local_name": "month", "default": "january", "type": "string"},
        "year": {"local_name": "year", "default": "2026"},
    }

    pn3 = {
        "q": {"local_name": "query", "default": ""},
        "page": {"local_name": "page", "default": "0"},
        "month": {"local_name": "month", "default": "1", "type": "numeric"},
        "year": {"local_name": "year", "default": "2026"},
    }

    p = {
        "q": {"value": "общественная палата тюменской области"},
        "dateFrom": {"value": "2026-10-01", "atom": ["month", "year"]},
        "dateTo": {"value": "2026-10-31", "atom": ["month", "year"]},
    }
    print(get_url_params(pn1, p))
    print(get_url_params(pn2, p))
    print(get_url_params(pn3, p))


def _print_result_list_in_console(result):
    print(result[0], result[-1])
    print(len(result))


def _save_result_list_in_json(out, result):
    with open(out, "w", encoding="utf-8") as outfile:
        json.dump(result, outfile, indent=4, ensure_ascii=False)


def _parse_link(
    link: str,
    params: dict[str:any],
    config: dict[str:any],
    from_date: datetime.datetime,
    to_date: datetime.datetime,
):
    result = test_manual_spyder(
        link,
        params,
        config,
        from_date=from_date,
        to_date=to_date,
    )

    return result


def _load_config_from_json_file(path_file):
    config = None
    with open(path_file, "r") as file:
        config = json.load(file)
    return config


def test_media_tumentoday():
    params = {
        "q": "общественная палата тюменской области",
        "page": "0",
    }
    config = _load_config_from_json_file("tests/tt_ru.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=40)
    print(from_date, to_date)
    result = _parse_link(
        "https://tumentoday.ru/poisk/", params, config, from_date, to_date
    )
    _save_result_list_in_json("tumentoday_results.json", result)


def test_ddg_parse():
    params = {
        "q": "общественная палата тюменской области защита от мошенников",
        "df": "2026-10-01..2026-10-31",
    }


def test_media_tl_agr():
    params = {
        "npage": "17",
    }
    config = _load_config_from_json_file("tests/tl_ru.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=50)
    print(from_date, to_date)
    result = _parse_link(
        "https://tumen.bezformata.com/newsmakers/list/39187/",
        params,
        config,
        from_date,
        to_date,
    )
    _save_result_list_in_json("tumenline_results.json", result)


def test_official_site_op72():
    params = {}
    config = _load_config_from_json_file("tests/op72.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=40)
    print(from_date, to_date)
    result = _parse_link(
        "https://www.op72.ru/october_26.html", params, config, from_date, to_date
    )
    print(result)  # _save_result_list_in_json("op72_results.json", result)


def test_vkclub_oprf_72():
    test_manual_VKAPIWall(
        "общественной молодежной палаты",
        "oprf_72",
        (1789801392, 1792393392),
    )


def test_parse_no_dns():
    params = {}
    config = _load_config_from_json_file("tests/op72.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=40)
    print(from_date, to_date)
    result = _parse_link(
        "https://www.op782.ru/october_26.html", params, config, from_date, to_date
    )
    print(result)
    # _save_result_list_in_json("op72_results.json", result)


def test_parse_404():
    params = {}
    config = _load_config_from_json_file("tests/op72.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=40)
    print(from_date, to_date)
    result = _parse_link(
        "https://www.op72.ru/october_2026.html", params, config, from_date, to_date
    )
    print(result)
    # _save_result_list_in_json("op72_results.json", result)


def test_official_site_op72_inv_conf():
    params = {}
    config = _load_config_from_json_file("tests/op72_inv.json")
    to_date = datetime.datetime.now()
    from_date = to_date - datetime.timedelta(days=40)
    print(from_date, to_date)
    result = _parse_link(
        "https://www.op72.ru/october_26.html", params, config, from_date, to_date
    )
    _save_result_list_in_json("op72_results.json", result)


def test_vkclub_404():
    test_manual_VKAPIWall(
        "общественной палаты",
        "oprf_72888",
        (1789801392, 1792393392),
    )


def test_vkclub_wrng_token():
    test_manual_VKAPIWall_wt(
        "общественной палаты",
        "oprf_72888",
        (1789801392, 1792393392),
    )


def test_ddg_search_200():
    print(
        test_ddg_spider(
            "общественная палата симулятор программирование инфотех комов",
            "2025-12-01",
            "2026-12-12",
        )
    )


def test_ddg_search_notfound():
    print(
        test_ddg_spider(
            "''''''''''''''''''''''''''''''''''''''''''''''''''''",
            "2026-12-01",
            "2026-12-02",
        )
    )


if __name__ == "__main__":
    print("tests started")
    # nlp = spacy.load("ru_core_news_lg")
    # print(nlp)
    # test_parse_no_dns()
    # test_parse_404()
    # test_official_site_op72()
    # test_official_site_op72_inv_conf()
    test_get_url_params()
    # test_vkclub_oprf_72()
    # test_vkclub_404()
    # test_vkclub_wrng_token()
    # test_ddg_search_200()
    # test_ddg_search_notfound()
    print("finish")
