import asyncio
import datetime
import logging
import os
import string
from concurrent.futures import ProcessPoolExecutor

import nltk
from dotenv import load_dotenv
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from src.classificator.service import classify, to_minhash
from src.dao import (
    ActivityDAO,
    ActivityInMMDAO,
    ChamberMemberDAO,
    ChamberOfficialLinkDAO,
    MemberActivityDAO,
)
from src.models import Activity, ChamberMember, ChamberOfficialLink
from src.parser.service import (
    VKAPIWall,
    filter_res,
    run_all_spiders_blocking,
    run_spider_blocking,
)
from src.parserManager.config import NOT_WORKING_STATUS
from src.parserManager.utils import (
    _str_sites_include,
    build_base_url,
    get_datetime_now_str,
    get_url_params,
    lemma,
    str_dates_to_unix_set,
)
from src.rb import RBChamberMember, RBChamberOfficialLink, RBMemberActivity

load_dotenv()


class ParserManager:
    def __init__(self) -> None:
        self.timer = 600
        # self.is_working = False
        self.status = {
            "status": NOT_WORKING_STATUS,
            "startedAt": None,
            "finishedAt": None,
            "dateFrom": None,
            "dateTo": None,
            "chamber": None,
            "logs": [],
        }
        self.data = []
        self.pairs = []
        self.expected_url_params = {
            "q": {"value": ""},
            "page": {"value": "0"},
            "dateFrom": {"value": "", "atom": ["month", "year"]},
            "dateTo": {"value": "", "atom": ["month", "year"]},
            "format": {"value": None},
        }
        logger_name = "parserManager"
        self.logger_parser_manager = logging.getLogger(logger_name)
        self.logger_parser_manager.setLevel(logging.INFO)
        py_handler = logging.FileHandler(
            f"{logger_name}.log", mode="a+", encoding="utf-8"
        )
        py_formatter = logging.Formatter(
            "%(name)s %(asctime)s %(levelname)s %(message)s"
        )
        py_handler.setFormatter(py_formatter)
        self.logger_parser_manager.addHandler(py_handler)

        self.logger_parser_manager.info("Parser manager started")
        self.model = None
        self._init_model()

        v = str(os.getenv("VK_VERSION_API"))
        token = str(os.getenv("VK_TOKEN_API"))
        self.VK_api_wall = VKAPIWall(v, token)
        nltk.download("stopwords")
        nltk.download("punkt")
        nltk.download("punkt_tab")
        self.stop_words = set(stopwords.words("russian"))
        self.punctuation = set(string.punctuation)

    def _init_model(self):
        try:
            self.model = SentenceTransformer(
                os.path.join("./src/parserManager/", "LLMs/sbert_large_nlu_ru")
            )
            self.logger_parser_manager.info("Модель успешно инициализирована!")
        except FileNotFoundError as e:
            self.logger_parser_manager.critical(f"Модель не нйдена! {e}")
        except Exception as e:
            self.logger_parser_manager.critical(f"Ошибка инициализации модели! {e}")

    def _is_model_init(self) -> bool:
        return not self.model is None

    def set_up(self, timer):
        self.timer = timer

    def get_status(self):
        return self.status

    def get_data(self):
        return self.data

    def get_pairs(self):
        return self.data

    def is_running(self):
        return self.status["status"] != NOT_WORKING_STATUS

    async def _get_links_by_chamber_id(
        self, chamber_id, link_type
    ) -> ChamberOfficialLink:
        request_body = RBChamberOfficialLink(chamber=chamber_id, link_type=link_type)
        return await ChamberOfficialLinkDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]

    async def _get_chambers_members_by_chamber(self, chamber_id):
        request_body = RBChamberMember(chamber=chamber_id)
        return await ChamberMemberDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]

    def _set_status(self, msg, level="info"):
        self.status["status"] = msg
        self.status["logs"].append(
            {
                "datetime": get_datetime_now_str(),
                "level": level,
                "status": msg,
            }
        )

    def _overlap(self, a, b):
        return len(a & b) / min(len(a), len(b)) if a and b else 0.0

    def _pair_overlap(self, parse_results):
        pair_links = []
        cap = 0.7
        for s_type in parse_results:
            for it1 in parse_results[s_type]["extracted"]:
                sim = []
                for s_type2 in parse_results:
                    for it2 in parse_results[s_type2]["extracted"]:
                        metric_overlap = self._overlap(it1["entities"], it2["entities"])
                        if metric_overlap > cap and it1["link"] != it2["link"]:
                            sim.append(it2["link"])
                pair_links.append([it1["link"], sim])
        return pair_links

    # дописать сбор ссылок
    async def _get_links_from_db(self, id, dateFrom, dateTo):
        db_links = []
        await asyncio.sleep(1)
        return db_links

    def check_pairs(self, pairs: list, unpaired: list):
        valid_pairs = []
        for pair in pairs:
            score, url1, url2 = pair
            # берём домен как часть строки между "://" и первым "/"
            d1 = url1.split("://", 1)[-1].split("/", 1)[0].lower()
            d2 = url2.split("://", 1)[-1].split("/", 1)[0].lower()
            if d1 == d2:
                unpaired.append(url1)
                unpaired.append(url2)
            else:
                valid_pairs.append(pair)
        return valid_pairs, unpaired

    def _pair_sources(self, data, links_db):
        texts = []
        links = []
        link_info_dict = {}

        for src in data:
            for info in data[src]["extracted"]:
                if not info["link"] in links_db:
                    texts.append(info["content"])
                    links.append(info["link"])
                    link_info_dict[info["link"]] = info

        # 3. Получаем эмбеддинги
        emb = self.model.encode(
            texts,
            normalize_embeddings=True,  # L2-нормализация для косинусного сходства
            batch_size=32,  # сколько текстов обрабатывать за раз
            show_progress_bar=True,  # показывать прогресс
        )

        # Косинусное сходство: раз векторы нормализованы, это просто скалярное произведение
        S = emb @ emb.T  # матрица (N, N)

        threshold = 0.96

        pairs = []
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                if S[i, j] >= threshold:
                    pairs.append((i, j, S[i, j]))

        result = []
        unpaired = []
        used = set()

        for i, j, score in sorted(pairs, key=lambda x: -x[2]):
            result.append([score, links[i], links[j]])
            used.add(links[i])
            used.add(links[j])

        unpaired = list(set(links) - used)

        return result, unpaired, link_info_dict

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _check_dates_input(self, dates: list[str]) -> bool:
        datesF = []
        for date in dates:
            try:
                datesF.append(datetime.datetime.fromisoformat(date))
            except ValueError as e:
                self.logger_parser_manager.critical(
                    f"Неверный формат входных данных даты! {e}"
                )
                return False
            except Exception as e:
                # print(e)
                self.logger_parser_manager.critical(
                    f"Не известная ошибка при форматировании даты! {e}"
                )
                return False

        if datesF[0] > datesF[1]:
            print("Неверный диапазон дат: дата1 > дата2")
            return False
        return True

    def _make_db_line(self, data, link1, link2, data_dict, c_members_hash):
        line = {}
        lik = None
        likOf = ""
        src = data["source_type1"]["source"][0].domain
        if src in link1:
            lik = link1
        elif src in link2:
            lik = link2
        likOf = lik
        line["siteOffic"] = lik
        if not lik is None:
            line["content"] = data_dict[lik]["content"]

        lik = None
        src = "vk.ru"
        if src in link1:
            lik = link1
        elif src in link2:
            lik = link2
        line["VK"] = lik

        if lik is None:
            return {}

        # if not lik is None:
        #     line["VK_content"] = data_dict[lik]["content"]

        clc_results = classify(
            line["content"], data_dict[link1]["entities"], c_members_hash
        )

        line["kind"] = clc_results.kind
        line["event_kind"] = clc_results.eventkind
        line["role"] = clc_results.chamberrole
        line["members"] = clc_results.members

        line["ents"] = data_dict[likOf]["entities"]
        line["title"] = (
            data_dict[link1].get("title", None)
            if data_dict[link1].get("title", None)
            else data_dict[link2].get("title", None)
        )
        line["published_at"] = (
            data_dict[link1].get("published_at", None)
            if data_dict[link1].get("published_at", None)
            else data_dict[link2].get("published_at", None)
        )

        return line

    def _make_db_line_single(self, data, link, data_dict, c_members_hash):
        line = {}
        lik = None
        src = data["source_type1"]["source"][0].domain
        if src in link:
            lik = link
        line["siteOffic"] = lik
        if not lik is None:
            line["content"] = data_dict[lik]["content"]

        lik = None
        src = "vk.ru"
        if src in link:
            lik = link
        line["VK"] = lik
        if not lik is None:
            line["content"] = data_dict[lik]["content"]

        clc_results = classify(
            data_dict[link]["content"], data_dict[link]["entities"], c_members_hash
        )
        line["kind"] = clc_results.kind
        line["event_kind"] = clc_results.eventkind
        line["role"] = clc_results.chamberrole
        line["members"] = clc_results.members

        line["ents"] = data_dict[link]["entities"]
        line["title"] = data_dict[link].get("title", None)
        line["published_at"] = data_dict[link].get("published_at", None)

        return line

    async def _db_add_members(self, act_id, members):
        for m_id in members:
            data = {"member": m_id, "acttivity": act_id}
            await MemberActivityDAO.add(**data)

    async def _db_add_to_db_activity(self, db_line, ch_id):
        mapped_line = {
            "link_os": db_line["siteOffic"],
            "link_vk": db_line["VK"],
            "title": db_line["title"],
            "kind": db_line["kind"],
            "event_kind": db_line["event_kind"],
            "chamber": ch_id,
            "chamber_role": db_line["role"],
            "published_at": datetime.datetime.strptime(
                db_line["published_at"], "%Y-%m-%d"
            ),
            "entitis": ";".join(db_line["ents"]),
            "content": db_line["content"],
            "summury": None,
        }
        res = await ActivityDAO.add(**mapped_line)
        tmp = await self._db_add_members(res.id, db_line["members"])

    async def _make_db_lines(
        self,
        data,
        paired_links,
        unpaired_links,
        data_dict,
        c_members: list[ChamberMember],
        chamber_id,
    ):
        result = []
        if len(c_members) == 0:
            raise (ValueError)
        c_members_hash = [
            {
                "id": mem.id,
                "name": f"{mem.last_name} {mem.first_name}",
                "hash": to_minhash(f"{mem.last_name} {mem.first_name}".lower()),
            }
            for mem in c_members
        ]
        for pair in paired_links:
            # print(pair)
            db_line = self._make_db_line(
                data, pair[1], pair[2], data_dict, c_members_hash
            )
            if not db_line is None or len(db_line) > 0:
                try:
                    tmp = await self._db_add_to_db_activity(db_line, chamber_id)
                except Exception as e:
                    print(e)
                    self._set_status(
                        f"Ошибка сохранения в БД парной ссылки {e} {db_line}",
                        level="error",
                    )
                    self.logger_parser_manager.critical(
                        f"Ошибка сохранения в БД парной ссылки {e} {db_line}"
                    )
                result.append(db_line)

        print("записал парные ссылки")

        for link in unpaired_links:
            db_line = None
            try:
                db_line = self._make_db_line_single(
                    data, link, data_dict, c_members_hash
                )
                tmp = await self._db_add_to_db_activity(db_line, chamber_id)
            except Exception as e:
                print(e)
                self._set_status(
                    f"Ошибка сохранения в БД ссылки {e} {db_line}", level="error"
                )
                self.logger_parser_manager.critical(
                    f"Ошибка сохранения в БД ссылки {e} {db_line}"
                )
            result.append(db_line)
        print("записал одиночные ссылки")
        return result

    def _prepare_for_parse(self, id, link_data):
        print("!!!")
        is_plain = id == 27
        base_link = build_base_url(link_data.domain, link_data.part)
        print("!!!2")
        params = get_url_params(link_data.params_notation, self.expected_url_params)
        print("!!!3")
        if id == 27 and params.get("month", "") == "october":
            params["year"] = "26"
        print("параметры", base_link, params)
        return base_link, params, is_plain

    async def run(self, id: int, dateFrom: str, dateTo: str):
        self._set_status("checking")
        if not self._is_model_init:
            # print("Модель не инициализированна")
            self.logger_parser_manager.critical("Модель не инициализированна!")
            self._set_status("Модель не инициализированна!", "error")
            self._set_status(NOT_WORKING_STATUS)
            return

        if not self._check_dates_input([dateFrom, dateTo]):
            self.logger_parser_manager.critical(
                f"Входные даты не корретны! Парсинг палаты: {id}. {dateFrom}, {dateTo}"
            )
            self._set_status("Неверные даты!", "error")
            self._set_status(NOT_WORKING_STATUS)
            return

        self._executor = ProcessPoolExecutor(max_workers=1)

        self.status["logs"] = []
        # self.is_working = True
        # self.status["status"] = "started"
        self._set_status("started")
        self.status["startedAt"] = get_datetime_now_str()
        self.status["finishedAt"] = None
        self.status["dateFrom"] = dateFrom
        self.status["dateTo"] = dateTo
        self.status["chamber"] = id

        results = {}
        self.expected_url_params["dateFrom"]["value"] = dateFrom
        self.expected_url_params["dateTo"]["value"] = dateTo
        for i in range(1, 3):
            self.logger_parser_manager.info(f"Получение ссылок {i} для палаты {id}")
            try:
                results[f"source_type{i}"] = {"source": [], "extracted": []}
                results[f"source_type{i}"][
                    "source"
                ] += await self._get_links_by_chamber_id(id, i)
            except Exception as e:
                self.logger_parser_manager.critical(
                    f"Ошибка получения ссылок! Парсинг палаты: {id}. {e}"
                )
                # print("Ошибка получения ссылок", e)
                self._set_status(f"Ошибка получения ссылок! Парсинг палаты: {id}. {e}")
                self._set_status(NOT_WORKING_STATUS)
                self.shutdown()
                continue
            if len(results[f"source_type{i}"]["source"]) == 0:
                self._set_status(f"Ссылки для палаты {id} не найдены!", "error")
                self._set_status(NOT_WORKING_STATUS)
                self.shutdown()
                return

            self.logger_parser_manager.info(
                f"Ссылки {i} для палаты {id} получены! {results[f'source_type{i}']['source']}"
            )
            for link_data in results[f"source_type{i}"]["source"]:
                loop = asyncio.get_running_loop()
                try:
                    if i != 2:
                        self.logger_parser_manager.info(
                            f"Подготовка к запросу. Источник {i} для палаты {id}"
                        )

                        base_link, params, is_plain = self._prepare_for_parse(
                            id, link_data
                        )

                        self.logger_parser_manager.info(
                            f"Параметры к запросу готовы. Источник {i} для палаты {id}, {base_link}, {params}, {is_plain}"
                        )

                        self._set_status(
                            f"Парсинг. Источник {i} для палаты {id}, {base_link}, {params}, {is_plain}"
                        )

                        res = await loop.run_in_executor(
                            self._executor,
                            run_spider_blocking,
                            base_link,
                            params,
                            link_data.config,
                            dateFrom,
                            dateTo,
                            is_plain,
                            None,
                        )

                        results[f"source_type{i}"]["extracted"] += res

                        self.logger_parser_manager.info(
                            f"Получены данные {len(res)}. источник {i} для палаты {
                                id
                            }, {base_link}, {params}, {is_plain}"
                        )
                    else:
                        self.logger_parser_manager.info(
                            f"Запрос к API VK. Для палаты {id}, {link_data.domain}, {dateFrom}, {dateTo}"
                        )

                        self._set_status(
                            f"Запрос к API VK. Для палаты {id}, {link_data.domain}, {dateFrom}, {dateTo}"
                        )

                        res, err = await asyncio.to_thread(
                            self.VK_api_wall.get_from_wall,
                            link_data.domain,
                            str_dates_to_unix_set(dateFrom, dateTo),
                        )

                        results[f"source_type{i}"]["extracted"] += res

                        if not err:
                            self.logger_parser_manager.info(
                                f"Получены данные {len(res)}. Из API VK. для палаты {
                                    id
                                }, {link_data.domain}, {dateFrom}, {dateTo}"
                            )
                        else:
                            self.logger_parser_manager.critical(
                                f"Ошибка при обращении к API VK! Для палаты {id}, {err}"
                            )
                            self._set_status(
                                f"Ошибка при обращении к API VK! Для палаты {id}, {err}",
                                level="error",
                            )
                except Exception as e:
                    self.logger_parser_manager.critical(
                        f"Ошибка извлечения данных! источник {i} для палаты {id}. {e}"
                    )
                    self._set_status(
                        f"Ошибка извлечения данных! источник {i} для палаты {id}. {e}",
                        level="error",
                    )
                    print(e)

        self.shutdown()
        self._set_status(f"Групппировка ссылок. Палата {id}.")
        self.data = results
        self.logger_parser_manager.info(f"Групппировка ссылок. Палата {id}.")
        links_db = await self._get_links_from_db(id, dateFrom, dateTo)
        self.pairs, self.unpaired, data_l_i_dict = await asyncio.to_thread(
            self._pair_sources, self.data, links_db
        )
        self.logger_parser_manager.info(
            f"Групппировка ссылок завершена. Палата {id}. Пар {len(self.pairs)}. Без пары {len(self.unpaired)}"
        )

        self.pairs, self.unpaired = self.check_pairs(self.pairs, self.unpaired)

        # print(self.pairs)
        # print(len(self.unpaired))
        # print(self.unpaired)
        tmp = []
        self._set_status(f"Запись данных в БД. Палата {id}.")
        self.logger_parser_manager.info(f"Запись данных в БД. Палата {id}.")
        # chamber_members = await self._get_chambers_members_by_chamber(id)
        # tmp = await self._make_db_lines(
        #     self.data, self.pairs, self.unpaired, data_l_i_dict, chamber_members, id
        # )
        # self.logger_parser_manager.info(
        #     f"Запись данных в БД завершена {len(tmp)}. Палата {id}."
        # )
        try:
            chamber_members = await self._get_chambers_members_by_chamber(id)
            tmp = await self._make_db_lines(
                self.data, self.pairs, self.unpaired, data_l_i_dict, chamber_members, id
            )
            self.logger_parser_manager.info(
                f"Запись данных в БД завершена {len(tmp)}. Палата {id}."
            )
        except Exception as e:
            self.logger_parser_manager.critical(f"Ошибка записи в БД. Палата {id}. {e}")
            print(e)
        self.data = tmp
        print(tmp[:2])
        print(tmp[-1:])
        print(len(tmp))
        self._set_status(f"Закончил. Палата {id}")
        self.status["finishedAt"] = get_datetime_now_str()
        self._set_status(NOT_WORKING_STATUS)

    def _preprocess_text(self, text):
        noise_words = ["тюменской", "области", "также", "россии"]
        words = word_tokenize(
            text.lower()
        )  # Привести к нижнему регистру и токенизировать
        filtered_words = [
            word
            for word in words
            if word not in self.stop_words
            and word not in self.punctuation
            and word not in noise_words
        ]
        return " ".join(filtered_words)

    def _extract_kwords(self, text):
        documents = [self._preprocess_text(text)]
        tfidf_vectorizer = TfidfVectorizer()

        # Применение TF-IDF к текстовым данным
        tfidf_matrix = tfidf_vectorizer.fit_transform(documents)
        tfidf_matrix = normalize(tfidf_matrix, norm="l2", axis=1)

        # Получение списка ключевых слов и их значения TF-IDF для первого документа
        feature_names = tfidf_vectorizer.get_feature_names_out()
        tfidf_scores = tfidf_matrix.toarray()[0]

        # Сортировка слов по значениям TF-IDF
        sorted_keywords = [
            word for _, word in sorted(zip(tfidf_scores, feature_names), reverse=True)
        ]
        # print(f"Ключевые слова все {i}:", sorted_keywords)
        sorted_keywords = {lemma(word): "" for word in sorted_keywords[:10]}
        sorted_keywords = list(sorted_keywords.keys())
        # print(f"Ключевые слова {i}:", sorted_keywords)
        # print(f"Ключевые слова {i} строка ", " ".join(sorted_keywords[:3]))
        return " ".join(sorted_keywords[:3])

    def _make_query(self, row_event: Activity, sites: list, members: list):
        op = "общественная палата"
        kwords = self._extract_kwords(row_event.content)
        sites_str = _str_sites_include(
            sites
        )  # "(site:toptyumen.ru OR site:t-l.ru OR site:tumentoday.ru OR site:fedpress.ru)"
        members_str = " ".join(members)
        q = f"{op} {kwords} {members_str} {sites_str}"
        return q

    async def _get_activity(self, event_id) -> Activity:
        return await ActivityDAO.find_one_or_none_by_id(event_id)

    async def _get_SM_links(self, op_id) -> ChamberOfficialLink:
        return await self._get_links_by_chamber_id(op_id, 4)

    async def _get_members_from_act(self, event_id) -> list[str]:
        request_body = RBMemberActivity(act_id=event_id)
        member_activity = await MemberActivityDAO.find_all(**request_body.to_dict())
        member_ids = [m_a.member for m_a in member_activity]
        members = []
        for id in member_ids:
            member = await ChamberMemberDAO.find_one_or_none_by_id(id)
            if member:
                members.append(member.last_name.lower())
        return members

    async def _save_to_db_mm_links(self, act_id, links):
        for link_d in links:
            mapped_line = {
                "acttivity": act_id,
                "MMlink": link_d["link"],
                "title": link_d["title"],
            }
            try:
                res = await ActivityInMMDAO.add(**mapped_line)
            except Exception as e:
                print(e)

    # Повысить точность!
    async def run_search_single(self, event_id: int, from_date: str, to_date: str):
        results = []
        try:
            loop = asyncio.get_running_loop()
            self._executor = ProcessPoolExecutor(max_workers=1)
            row = await self._get_activity(event_id)
            SM_links = await self._get_SM_links(row.chamber)
            SM_links_ls = [link.domain for link in SM_links]
            members_ls = await self._get_members_from_act(event_id)
            query = self._make_query(row, SM_links_ls, members_ls)
            print(query)
            results = await loop.run_in_executor(
                self._executor,
                run_all_spiders_blocking,
                [
                    {
                        "q": query,
                        "from_date": from_date,  # "2026-10-01"
                        "to_date": to_date,  # "2026-10-31"
                    }
                ],
            )  # await run_ddgs(query, "общественная палата")
            self.shutdown()
            print(results)
            results = filter_res(results, "общественная палата")
        except Exception as e:
            print(e)
        print(results)
        await self._save_to_db_mm_links(event_id, results)
        print("saved")
