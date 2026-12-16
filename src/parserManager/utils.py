import datetime

import pymorphy3

from src.parserManager.config import MONTH_NUM_TO_STRING


def get_datetime_now_str() -> str:
    return datetime.datetime.strftime(datetime.datetime.now(), "%Y-%m-%d %H:%M")


def get_url_params(params_notation: dict, params: dict) -> dict:
    url_params = {}
    print(params_notation, params)
    for param in params:
        if params_notation.get(param, None):
            if params[param].get("value", None):
                url_params[params_notation[param]["local_name"]] = params[param][
                    "value"
                ]
            else:
                url_params[params_notation[param]["local_name"]] = params_notation[
                    param
                ]["default"]
            continue
        if param == "dateFrom":
            if params_notation.get("month", None) == None:
                continue
            value = (
                params[param]["value"].split("-")[1]
                if params_notation["month"]["type"] == "numeric"
                else MONTH_NUM_TO_STRING[params[param]["value"].split("-")[1]]
            )
            url_params[params_notation["month"]["local_name"]] = value
            if params_notation.get("year", None) == None:
                continue
            url_params[params_notation["year"]["local_name"]] = params[param][
                "value"
            ].split("-")[0]
    return url_params


def build_base_url(base, part=None):
    if part:
        return f"https://{base}/{part}/"
    return f"https://{base}/"


def str_dates_to_unix_set(dateFrom_str, dateTo_str):
    format_ = "%Y-%m-%d"
    dateFrom = datetime.datetime.strptime(dateFrom_str, format_)
    dateTo = datetime.datetime.strptime(dateTo_str, format_)
    return (dateFrom.timestamp(), dateTo.timestamp())


def lemma(w: str) -> str:
    morph = pymorphy3.MorphAnalyzer()
    _cache = {}
    if w not in _cache:
        _cache[w] = morph.parse(w)[0].normal_form
    return _cache[w]


def _str_sites_include(ls_sites: list) -> str:
    if len(ls_sites) == 0:
        return ""
    res = "("
    for site in ls_sites:
        res += "site:" + str(site)
        if site != ls_sites[-1]:
            res += " OR "
    res += ")"
    return res
