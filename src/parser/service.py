import asyncio
import datetime
import json
import re
from io import BytesIO

import requests
import scrapy
import spacy
import trafilatura
from ddgs import DDGS
from parsel import Selector
from pdfminer.high_level import extract_text
from pymorphy3 import MorphAnalyzer
from requests.adapters import HTTPAdapter
from scrapy import signals
from scrapy.crawler import CrawlerProcess
from scrapy.http import Response
from urllib3.util.retry import Retry

from src.parser.config import SETTINGS_ISHIM_PRAVDA
from src.parser.utils import (
    ExtractionError,
    clean_text,
    make_request,
    phrase_to_regex,
)


class UniversalChamberSpider(scrapy.Spider):
    name = "universal_chamber"
    start_urls = []  # noqa: RUF012

    def __init__(
        self,
        base_link_str: str,
        params: dict,
        config: dict,
        from_date,
        to_date,
        is_plain=False,
        context=None,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.base_link = base_link_str
        self.config = config
        self.params = params
        self.from_date = from_date
        self.to_date = to_date
        self._date_output_mask = "%Y-%m-%d"
        self._date_field_name = "published_at"
        self.page = 0
        self.is_plain = is_plain
        self.dict_detail_parse_source_type = {
            "html": self.parse_detail,
            "pdf": self.parse_pdf,
        }
        self.nlp = spacy.load("ru_core_news_lg")
        self.morph = MorphAnalyzer()
        query = self.params.get("q", "")
        if len(query) == 0:
            query = self.params.get("s", "")

        self.phrase_re = None
        if len(query) > 0:
            self.phrase_re = phrase_to_regex(query)
            return

        if context:
            self.phrase_re = phrase_to_regex(context)  # type: ignore

    def _get_selector(self, source):
        if isinstance(source, Response):
            return source
        if isinstance(source, Selector):
            return source
        if isinstance(source, str):
            return Selector(text=source)
        raise ExtractionError(
            f"css/xpath неприменимы к источнику типа {type(source).__name__}"
        )

    def _replace_letter_month_to_num(self, date_str: str):
        num_to_letters = {
            1: "января",
            2: "февраля",
            3: "марта",
            4: "апреля",
            5: "мая",
            6: "июня",
            7: "июля",
            8: "августа",
            9: "сентября",
            10: "октября",
            11: "ноября",
            12: "декабря",
        }

        letters_to_num = {v: k for k, v in num_to_letters.items()}
        months = [
            num_to_letters[self.to_date.month - 1],
            num_to_letters[self.to_date.month],
            num_to_letters[self.to_date.month + 1],
        ]
        for month in months:
            date_str = date_str.replace(month, str(letters_to_num[month]))
        return date_str

    def _enchanse_date(self, date_str: str, mask):
        date_str = self._replace_letter_month_to_num(date_str)
        return datetime.datetime.strptime(date_str, mask)

    def _format_date_list(self, date_str_list: list[str], mask):
        date_datetime_list = []
        for date in date_str_list:
            date_datetime_list.append(self._enchanse_date(date.strip(), mask))
        return date_datetime_list

    def _materialize(self, nodes, rule):
        is_list = rule.get("is_list", False)
        strip = rule.get("strip", True)

        if is_list:
            values = nodes.getall()
            date_mask = rule.get("date_time_mask", "")
            if len(date_mask) > 0:
                return self._format_date_list(values, date_mask)
            if strip:
                new_ls = []
                for v in values:
                    new_v = v.strip()
                    if len(new_v) > 1:
                        new_ls.append(v.strip())
                return new_ls
            return values

        value = nodes.get()
        return value.strip() if (value is not None and strip) else value

    def _extract_css(self, source, rule):
        sel = self._get_selector(source)
        query = rule["query"]
        attr = rule.get("attribute")
        if attr:
            query = f"{query}::attr({attr})"
        elif not query.endswith(("::text", "::attr")) and not rule.get("raw_html"):
            # по умолчанию склеиваем текстовые узлы — удобнее для content
            query = f"{query}::text"
        return self._materialize(sel.css(query), rule)

    def _extract_xpath(self, source, rule):
        sel = self._get_selector(source)
        query = rule["query"]
        attr = rule.get("attribute")
        if attr and f"/@{attr}" not in query:
            query = f"{query}/@{attr}"
        elif (
            not attr
            and "/@" not in query
            and not query.endswith("/text()")
            and not rule.get("raw_html")
        ):
            query = f"{query}/text()"
        return self._materialize(sel.xpath(query), rule)

    def _as_text(self, source) -> str:
        if isinstance(source, Response):
            return source.text
        if isinstance(source, Selector):
            return source.get() or ""
        if isinstance(source, str):
            return source
        if isinstance(source, (dict, list)):
            return json.dumps(source, ensure_ascii=False)
        raise ExtractionError(f"Не могу превратить в текст: {type(source).__name__}")

    def _extract_main_text(self, source, rule):
        """
        Достаём основной текст статьи без селекторов. Отлично работает,
        когда вёрстка меняется часто. Возвращает None, если trafilatura
        не смогла определить статью — сработает следующий fallback.
        """

        html = self._as_text(source)
        return trafilatura.extract(
            html,
            include_comments=False,
            include_tables=False,
            favor_precision=True,
        )

    def _apply_single_rule(self, source, rule):
        handlers = {
            "css": self._extract_css,
            "xpath": self._extract_xpath,
            "main_text": self._extract_main_text,
        }
        try:
            handler = handlers[rule["type"]]
        except KeyError:
            raise ExtractionError(f"Неизвестный type: {rule['type']!r}")
        return handler(source, rule)

    def _post_process(self, value, rule):
        if isinstance(value, list):
            if rule.get("strip", True):
                value = [v.strip() if isinstance(v, str) else v for v in value]
            if rule.get("join") is not None:
                sep = rule["join"] if rule["join"] else "\n"
                return sep.join(str(v) for v in value)
            if rule.get("take_first") and value:
                return value[0]
            return value

        if isinstance(value, str):
            if rule.get("strip", True):
                value = value.strip()
            if rule.get("clean_whitespace"):
                value = value  # _clean_whitespace(value)
            if rule.get("lower"):
                value = value.lower()
            if rule.get("date_time_mask"):
                value = self._enchanse_date(value, rule.get("date_time_mask"))
            return value

        return value

    def apply_extraction(self, source, rule):
        try:
            value = self._apply_single_rule(source, rule)
            return self._post_process(value, rule)
        except ExtractionError as exc:
            last_error = exc
            self.logger.debug(
                "Правило #%d (%s) упало: %s",
                1,
                rule.get("type"),  # type: ignore
                exc,
            )
        return []

    def _extract_ents(self, text):
        text = clean_text(text)
        doc = self.nlp(text)
        ent_set = set()
        for ent in doc.ents:
            ent_set.add(ent.text)

        return ent_set

    async def start(self):
        self.start_urls.append(self.base_link)
        for url in self.start_urls:
            try:
                self.logger.info(
                    "start_requests called: base_url=%r params=%r",
                    getattr(self, "base_url", None),
                    getattr(self, "params", None),
                )

                req = make_request(
                    url, self.params, callback=self.parse, is_plain=self.is_plain
                )

                self.logger.info("yielding request: %r", getattr(req, "url", req))
                # yield req
            except Exception:
                self.logger.exception(f"Skipping start URL {url}")
            else:
                yield req

    def parse(self, response):
        # 1. Извлечь ссылки на статьи со страницы поиска/ленты
        info = {}
        for field, rule in self.config["list_page"]["data"].items():
            # links_and_dates.append(self.apply_extraction(response, rule))
            tmp = self.apply_extraction(response, rule)
            if len(tmp) > 0:  # type: ignore
                info[field] = tmp

        deep_parse = self.dict_detail_parse_source_type[self.config["source_type"]]

        lenght = max((len(v) for v in info.values() if v), default=0)

        for i in range(lenght):
            item = {
                name: (values[i] if i < len(values) else None)
                for name, values in info.items()
            }
            date = item.get("article_dates")
            context = item.get("article_context", "")
            if self.phrase_re and len(context.lower()) > 0:  # type: ignore
                if (
                    date > self.from_date
                    and date <= self.to_date
                    and self.phrase_re.search(context)
                ):
                    yield response.follow(item["article_links"], callback=deep_parse)
            elif date:
                if date > self.from_date and date <= self.to_date:
                    yield response.follow(item["article_links"], callback=deep_parse)
            else:
                yield response.follow(item["article_links"], callback=deep_parse)

        # if len(links_and_dates) == 2:
        #     for link, date in zip(links_and_dates[0], links_and_dates[1]):  # type: ignore
        #         if date > self.from_date and date <= self.to_date:
        #             yield response.follow(link, callback=deep_parse)
        # elif len(links_and_dates) == 1:
        #     for link in links_and_dates[0]:  # type: ignore
        #         yield response.follow(link, callback=deep_parse)

        # if len(links_and_dates) > 0:
        #     yield response.follow(build_url("/", self.params), callback=self.parse)

    def parse_detail(self, response):
        # 2. Извлечь поля детальной страницы
        item = {}
        item["link"] = response.url
        for field, rule in self.config["detail_page"]["fields"].items():
            item[field] = self.apply_extraction(response, rule)
            if field == self._date_field_name:
                item[field] = item[field].strftime(self._date_output_mask)
        yield item

    def _format_date(self, url):
        date_str = ""
        date_str_unform = url.split("/")[-1][:6]
        date_str = (
            f"20{date_str_unform[4:]}-{date_str_unform[2:4]}-{date_str_unform[:2]}"
        )
        try:
            datetime.datetime.strptime(date_str, "%Y-%m-%d")
        except Exception:
            return self.from_date
        return date_str

    def parse_pdf(self, response):
        ctype = response.headers.get(b"Content-Type", b"").decode("latin-1").lower()
        if "pdf" not in ctype:
            self.logger.warning(
                "Expected PDF, got %s at %s", ctype or "unknown", response.url
            )
            return

        try:
            text = extract_text(BytesIO(response.body))
        except Exception as exc:
            self.logger.error("PDF parse failed for %s: %s", response.url, exc)
            return

        text = text.strip()
        if not text:
            self.logger.warning("Empty text extracted from PDF %s", response.url)
            return

        entities = self._extract_ents(text)
        title = text.split("\n")[0]

        # 3. Формируем item
        yield {
            "link": response.url,
            "title": title,
            "entities": entities,
            "content": clean_text(text),
            "published_at": self._format_date(response.url),
        }


def run_spider_blocking(
    base_link_str: str,
    params: dict,
    config: dict,
    from_date,
    to_date,
    is_plain=False,
    context=None,
) -> list[dict]:
    collected: list[dict] = []

    def collect(item, response, spider):
        collected.append(dict(item))

    process = CrawlerProcess(settings=SETTINGS_ISHIM_PRAVDA)
    crawler = process.create_crawler(UniversalChamberSpider)
    crawler.signals.connect(collect, signal=signals.item_scraped)
    # print(base_link_str, params)
    process.crawl(
        crawler,
        base_link_str=base_link_str,
        params=params,
        config=config,
        from_date=from_date,
        to_date=to_date,
        context=context,
        is_plain=is_plain,
    )
    process.start()
    return collected


class VKAPIWall:
    def __init__(self, version, token) -> None:
        self.version = version
        self.token = token
        self.flag_out_of_date_range = False
        self.flag_before_date_range = True
        self.main_req = "https://api.vk.com/method/"
        self.club_id = ""
        self.enable_q_search = False
        self.key_result_key_post = {
            "published_at": "date",
            "title": "",
            "content": "text",
            "link": "",
            "is_repost": "",
        }
        self.nlp = spacy.load("ru_core_news_lg")
        # self.query_re = None

    def _extract_ents(self, text):
        text = clean_text(text)
        doc = self.nlp(text)
        ent_set = set()
        for ent in doc.ents:
            ent_set.add(ent.text)

        return ent_set

    def _send_request(self, method_, params):
        response = requests.get(
            self.main_req + method_,
            params=params,
            timeout=30,
        )
        if response.status_code == 200:
            return response
        print(response)
        return None

    def _send_request_wall_get(self, params):
        return self._send_request(method_="wall.get", params=params)

    def _send_request_get_club_id(self):
        return self._send_request(
            method_="groups.getById",
            params={
                "access_token": self.token,
                "v": self.version,
                "group_id": self.domain,
                "fields": "id",
            },
        )

    def _get_club_id(self):
        try:
            response = self._send_request_get_club_id()
            r_json = response.json()
            data = r_json["response"]
            self.club_id = str(data["groups"][0]["id"])
            return None
        except KeyError:
            print("No response", r_json["error"])
            return f"Ошибка _get_club_id! Код: {r_json['error']['error_code']}. Сообщение: {r_json['error']['error_msg']}"

    def _get_data_from_response(self, response):
        try:
            r_json = response.json()
            data = r_json["response"]
            posts = data["items"]
            return posts, None
        except KeyError:
            print("No response", r_json["error"])
            return (
                [],
                f"Ошибка _get_data_from_response! Код: {r_json['error']['error_code']}. Сообщение: {r_json['error']['error_msg']}",
            )

    def _is_in_date_range(self, date, date_range):
        return date_range[0] <= date <= date_range[1]

    def _remove_post_elemts(self, post, keys=[]):
        for key in keys:
            post.pop(key)
        return post

    def _remove_emoji(self, text):
        emoji_pattern = re.compile(
            "["
            "\U0001f600-\U0001f64f"  # emoticons
            "\U0001f300-\U0001f5ff"  # symbols & pictographs
            "\U0001f680-\U0001f6ff"  # transport & map symbols
            "\U0001f1e0-\U0001f1ff"  # flags (iOS)
            "\U00002500-\U00002bef"  # chinese char
            "\U00002702-\U000027b0"
            "\U000024c2-\U0001f251"
            "\U0001f926-\U0001f937"
            "\U00010000-\U0010ffff"
            "\u2640-\u2642"
            "\u2600-\u2b55"
            "\u200d"
            "\u23cf"
            "\u23e9"
            "\u231a"
            "\ufe0f"  # dingbats
            "\u3030"
            "]+",
            re.UNICODE,
        )
        return emoji_pattern.sub(r"", text)

    def _get_title(self, text):
        return text.split("\n")[0]

    def _create_post_link(self, post_id):
        return f"https://vk.ru/wall-{self.club_id}_{post_id}"

    def _filter_post_elemts(self, post):
        new_post = {}
        post["text"] = self._remove_emoji(post["text"])
        for key in self.key_result_key_post:
            data = None
            if key == "title":
                data = self._get_title(post["text"])
            elif key == "link":
                data = self._create_post_link(post["id"])
            elif key == "is_repost":
                data = "1" if post.get("copy_history", None) != None else "0"
            elif key == "published_at":
                data = datetime.datetime.fromtimestamp(post["date"]).strftime(
                    "%Y-%m-%d"
                )
            else:
                data = post[self.key_result_key_post[key]]

            new_post[key] = data

        new_post["content"] = clean_text(new_post["content"])
        if isinstance(new_post["content"], list):
            print(new_post["content"])
        new_post["entities"] = self._extract_ents(new_post["content"])
        return new_post

    def _filter_posts(self, posts, date_range):
        filtered_posts = []
        for post in posts:
            if not self._is_in_date_range(post["date"], date_range):
                print("no more posts in this date range", post["date"])
                self.flag_out_of_date_range = True
                if post["date"] >= date_range[1]:
                    self.flag_before_date_range = True
                    continue
                print("на выход", post["date"], date_range[1])
                self.flag_before_date_range = False
                return filtered_posts
            if (
                not self.query_re.search(post["text"].lower().replace("ё", "е"))
                and self.enable_q_search
            ):
                continue

            post = self._filter_post_elemts(post)

            if post["is_repost"] == "0":
                filtered_posts.append(post)

        print(
            "посты кончились", self.flag_out_of_date_range, self.flag_before_date_range
        )
        return filtered_posts

    def get_from_wall(self, domain, date_range, query=""):
        result = []
        offset = 0
        self.domain = domain
        params = {
            "access_token": self.token,
            "v": self.version,
            "domain": self.domain,
            "count": 100,
            "offset": offset,
        }
        err = self._get_club_id()
        if err:
            return [], err
        while not self.flag_out_of_date_range or self.flag_before_date_range:
            print("-" * 10, f"offset: {offset}", "-" * 10)
            params["offset"] = offset
            response = self._send_request_wall_get(params)
            if response is None:
                return [], "Ошибка сети!"
            print("request OK")
            posts, err = self._get_data_from_response(response)
            if len(posts) == 0 or err:
                print("No posts")
                return result, err
            print(f"posts: {len(posts)}")
            self.query_re = phrase_to_regex(query)
            filtered_posts = self._filter_posts(posts, date_range)
            if len(filtered_posts) == 0 and not self.flag_before_date_range:
                print("no posts for this date or query")
                return result, None
            print(f"filtered_posts: {len(filtered_posts)}")
            offset += 100
            result += filtered_posts
            print(f"total filtered_posts: {len(result)}")
            print(
                offset,
                "посты кончились",
                self.flag_out_of_date_range,
                self.flag_before_date_range,
            )
            if offset > 1000:
                print(offset, " > 1000")
                break
        print(self.club_id)
        return result, None


def extract_snippet(text_sp: str):
    text_sp = text_sp.replace("<b>", "")
    text_sp = text_sp.replace("</b>", "")
    text_sp = text_sp.replace("</a>", "")
    text_sp = text_sp[text_sp.find('">') + 2 :]
    return text_sp


def extract_text_from_url(url):
    # 1. Создаём сессию с реалистичными заголовками и сохранением куки
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://www.google.com/",  # Важный заголовок для обхода простых защит
        }
    )

    # 2. Настраиваем повторные попытки при ошибках соединения
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,  # Задержка между попытками (1с, 2с, 4с...)
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    try:
        # 3. Загружаем страницу. allow_redirects=True (по умолчанию) позволяет requests
        #    корректно обрабатывать редиректы, сохраняя куки в сессии.
        response = session.get(url, timeout=15, allow_redirects=True)
        response.raise_for_status()  # Проверяем на HTTP-ошибки (4xx, 5xx)

        # 4. Передаём полученный HTML в trafilatura для извлечения текста
        main_text = trafilatura.extract(
            response.text, output_format="json", with_metadata=True
        )
        return main_text

    except requests.exceptions.RequestException as e:
        print(f"Ошибка при загрузке {url}: {e}")
        return None


def _norm(s: str) -> str:
    """Приводим к нижнему регистру и унифицируем ё/е."""
    return (s or "").lower().replace("ё", "е")


def _word_pattern(word: str) -> str:
    """
    Строит regex для одного слова с учётом простых русских окончаний.
    Это не полноценная морфология, но для палат/округов работает неплохо.
    """
    word = _norm(word)
    word = re.sub(r"^[^\w-]+|[^\w-]+$", "", word)
    if not word:
        return ""

    # Короткие аббревиатуры и предлоги ищем точнее
    if len(word) <= 3:
        return rf"\b{re.escape(word)}\b"

    # Для длинных слов отрезаем 2 буквы, для 4-буквенных — 1
    if len(word) >= 5:
        stem = word[:-2]
        ending = r"\w{0,4}"
    else:
        stem = word[:-1]
        ending = r"\w{0,3}"

    return rf"\b{re.escape(stem)}{ending}\b"


def _build_pattern(q: str):
    q_norm = _norm(q)
    parts = []
    first = True

    # Ищем слова и скобочные группы: (Совет), (палата) и т.п.
    for m in re.finditer(r"\(([^)]*)\)|([\w-]+)", q_norm):
        if m.group(1) is not None:
            # Скобочная группа — необязательная часть
            inner_words = re.findall(r"[\w-]+", m.group(1))
            inner_parts = [_word_pattern(w) for w in inner_words]
            inner_parts = [p for p in inner_parts if p]
            if inner_parts:
                inner = r"\W+".join(inner_parts)
                # Ведущий разделитель внутри optional-группы
                parts.append(rf"(?:\W+\(?\s*{inner}\s*\)?)?")
        else:
            p = _word_pattern(m.group(2))
            if not p:
                continue
            if first:
                parts.append(p)
                first = False
            else:
                parts.append(r"\W+" + p)

    if not parts:
        return None

    return "".join(parts)


def check_record(q: str, body: str, text: str) -> bool:
    pattern = _build_pattern(q)
    if not pattern:
        return False

    rx = re.compile(pattern, re.IGNORECASE | re.UNICODE)

    body_norm = _norm(body)
    text_norm = _norm(text)

    if rx.search(body_norm):
        return True
    return bool(rx.search(text_norm))


async def run_ddgs(q: str, q_s: str, max_attemts=3):
    results = []
    min_delay = 10
    attempts = 0
    while attempts < max_attemts:
        try:
            results = DDGS().text(
                q,
                region="ru-ru",
                timelimit="y",
                max_results=20,
                # backend="duckduckgo",
            )
            if results:
                break
        except Exception as e:
            error_message = str(e)
            if "Ratelimit" in error_message or "No results found" in error_message:
                wait_time = min_delay + (attempts * 2)
                print(
                    f"Ratelimit/No results error: {e}. Waiting {wait_time} seconds on attempt {attempts + 1}..."
                )
                # self.logger.info(f"Ratelimit error: {e}. Waiting {wait_time} seconds on attempt {attempts+1}...")
                await asyncio.sleep(wait_time)
            else:
                # self.logger.error(f"Search error: {str(e)}")
                print("Неизвестная ошибка")
                return []
            attempts += 1
    if results:
        results_formed = {}
        for res in results:
            results_formed[res["href"]] = {"body": clean_text(res["body"])}
            try:
                site_cont = extract_text_from_url(res["href"])
                results_formed[res["href"]]["text"] = clean_text(
                    json.loads(site_cont).get("text", "")
                )
            except Exception as e:
                print(e)
                results_formed[res["href"]]["text"] = ""
        # print(results)
        print(len(results))
        filtered_res = []
        for res in results_formed:
            if check_record(
                q_s,
                results_formed[res]["body"],
                results_formed[res]["text"],
            ):
                print("+", res, results_formed[res]["body"])
                filtered_res.append(res)
            else:
                print("-", res, results_formed[res]["body"])

        print(f"{len(filtered_res)}/{len(results)}")
        return filtered_res
    print("No results")
    return results


class DuckDuckGoSpider(scrapy.Spider):
    name = "duckduckgo"
    allowed_domains = ["html.duckduckgo.com"]  # noqa: RUF012

    # Эндпоинт, который лучше всего переносит автоматические POST-запросы
    search_url = "https://html.duckduckgo.com/html/"

    def __init__(
        self,
        q="общественная палата тюменской области защита от мошенничества",
        from_date="2026-10-01",
        to_date="2026-10-31",
        max_pages=2,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.query = q
        # Формируем строку для параметра df (фильтр по дате)
        self.df = f"{from_date}..{to_date}"
        self.max_pages = max_pages
        self.headders = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://html.duckduckgo.com/",
            # "Content-Type": "application/x-www-form-urlencoded", # Scrapy ставит автоматически
        }
        self.proxy = ""
        # self.df = "y"

    async def start(self):
        """
        Отправляем POST-запрос, так как DDG блокирует GET от не-браузерных клиентов.
        """
        # Тело POST-запроса (form data)
        formdata = {
            "q": self.query,
            "df": self.df,  # Параметр фильтрации по дате
            # "sites": "toptyumen.ru,t-l.ru,tumentoday.ru,fedpress.ru",
            # "kl": "ru-ru",  # Можно раскомментировать для привязки к региону
        }

        yield scrapy.FormRequest(
            url=self.search_url,
            formdata=formdata,
            callback=self.parse,
            # Реалистичные заголовки, имитирующие браузер
            headers=self.headders,
            meta={"page": 1, "proxy": self.proxy},
            # dont_filter=True, # Раскомментируйте, если нужно несколько запросов подряд
        )

    def parse(self, response):
        """
        Парсинг HTML-страницы с результатами.
        """
        # Проверка на блокировку (DDG может вернуть 202 или страницу с капчей)
        if response.status == 202:
            self.logger.warning(
                "DuckDuckGo вернул 202 (возможна блокировка или rate-limit)."
            )
            # return

        # Селекторы для HTML-версии DDG (актуальны на момент написания)
        results = response.css("div.result:not(.result--no-result)")

        if not results:
            self.logger.info(
                "Результатов не найдено (возможно, пустая выдача или изменение HTML)."
            )
            return

        for res in results:
            # site_cont = extract_text_from_url(
            #     res.css("h2.result__title a::attr(href)").get()
            # )
            # content = ""
            # if not site_cont is None:
            #     content = json.loads(site_cont).get("text", "")
            yield {
                "title": res.css("h2.result__title a::text").get(default="").strip(),
                "href": res.css("h2.result__title a::attr(href)").get(),
                "body": extract_snippet(
                    res.css("a.result__snippet").get(default="").strip()
                ),
                # "content": content,
            }

        current_page = response.meta.get("page", 1)

        # Останавливаемся после второй страницы
        if current_page >= self.max_pages:
            self.logger.info("Достигнута вторая страница, останавливаем пагинацию.")
            return

        # 1. Находим форму "Next" внутри div.nav-link
        next_form = response.css("div.nav-link form")
        if not next_form:
            self.logger.info("Ссылка на следующую страницу не найдена.")
            return

        # 2. Собираем все скрытые поля формы в словарь formdata
        formdata = {}
        for input_el in next_form.css("input"):
            name = input_el.attrib.get("name")
            value = input_el.attrib.get("value", "")
            if name:
                formdata[name] = value

        # (опционально) Можно залогировать, что отправляем
        self.logger.info(f"Переход на страницу {current_page + 1}, formdata={formdata}")

        # 3. Определяем action формы (по умолчанию '/html/')
        action = next_form.attrib.get("action", "/html/")
        # Превращаем относительный путь в абсолютный URL
        next_url = response.urljoin(action)

        # 4. Отправляем POST-запрос с собранными полями
        yield scrapy.FormRequest(
            url=next_url,
            formdata=formdata,
            callback=self.parse,
            meta={"page": current_page + 1, "proxy": response.meta.get("proxy")},
            headers=self.headders,
        )


def run_all_spiders_blocking(tasks: list[dict]) -> list[dict]:
    """
    Запускает все задачи в одном reactor.
    tasks: список словарей с параметрами для каждого запуска.
    """
    collected: list[dict] = []

    def collect(item, response, spider):
        collected.append(dict(item))

    # 1. Создаем ОДИН процесс на весь пакет задач
    process = CrawlerProcess(settings=SETTINGS_ISHIM_PRAVDA)

    # 2. В цикле только ПЛАНИРУЕМ задачи, но НЕ запускаем
    for task_params in tasks:
        crawler = process.create_crawler(DuckDuckGoSpider)
        crawler.signals.connect(collect, signal=signals.item_scraped)

        process.crawl(
            crawler,
            q=task_params["q"],
            from_date=task_params["from_date"],
            to_date=task_params["to_date"],
            is_plain=task_params.get("is_plain", False),
            max_pages=1,
        )

    # 3. Запускаем reactor ОДИН раз после планирования всех задач
    process.start()

    return collected


def filter_res(results, q_s):
    results_formed = {}
    for res in results:
        results_formed[res["href"]] = {
            "body": clean_text(res["body"]),
            "title": res["title"],
        }
        try:
            site_cont = extract_text_from_url(res["href"])
            results_formed[res["href"]]["text"] = clean_text(
                json.loads(site_cont).get("text", "")
            )
        except Exception as e:
            print(e)
            results_formed[res["href"]]["text"] = ""
    # print(results)
    print(len(results))
    filtered_res = []
    for res in results_formed:
        if check_record(
            q_s,
            results_formed[res]["body"],
            results_formed[res]["text"],
        ):
            print("+", res, results_formed[res]["body"])
            filtered_res.append({"link": res, "title": results_formed[res]["title"]})
        else:
            print("-", res, results_formed[res]["body"])

    print(f"{len(filtered_res)}/{len(results)}")
    return filtered_res


def run_parser_ddg(all_tasks):
    # Сначала собираем все задачи в список
    all_tasks = []
    srch_agrs_ls = [
        "общественная палата симулятор программирование инфотех комов (site:toptyumen.ru OR site:t-l.ru OR site:tumentoday.ru OR site:fedpress.ru)"  #  (site:toptyumen.ru OR site:t-l.ru OR site:tumentoday.ru OR site:fedpress.ru)
    ]
    for agr in srch_agrs_ls:
        all_tasks.append(
            {
                "q": agr,
                "from_date": "2026-10-01",
                "to_date": "2026-10-31",
            }
        )

    # Запускаем все разом
    results = run_all_spiders_blocking(all_tasks)

    unq_results = {}

    for res in results:
        unq_results[res["url"]] = {
            "title": res["title"],
            "snippet": res["snippet"],
            "content": res["content"],
        }

    # print(unq_results)
    for ur in unq_results:
        print(ur, unq_results[ur]["snippet"])
    print(len(unq_results))
