import json
import os

from dotenv import load_dotenv

from src.parser.service import VKAPIWall, run_all_spiders_blocking, run_spider_blocking

# loading variables from .env file
load_dotenv()


def test_manual_spyder(
    link: str,
    params: dict,
    config: dict,
    from_date,
    to_date,
) -> None:
    result = run_spider_blocking(
        link,
        params,
        config,
        from_date=from_date,
        to_date=to_date,
    )
    return result


def test_manual_VKAPIWall(
    query: str, domain: str, date_range, out: str = "VK_API_results.json"
):
    v = str(os.getenv("VK_VERSION_API"))
    token = str(os.getenv("VK_TOKEN_API"))
    VKAPI_obj = VKAPIWall(v, token)
    posts, err = VKAPI_obj.get_from_wall(domain, date_range, query)
    print(err)
    # with open(out, "w", encoding="utf-8") as outfile:
    #     json.dump(posts, outfile, indent=4, ensure_ascii=False)
    print(posts)
    with open("file.txt", "w", encoding="utf-8") as f:
        f.writelines(f"content: {post['content']}\n" for post in posts)


def test_manual_VKAPIWall_wt(
    query: str, domain: str, date_range, out: str = "VK_API_results.json"
):
    v = str(os.getenv("VK_VERSION_API"))
    token = "dfgdfgd3gh"
    VKAPI_obj = VKAPIWall(v, token)
    posts, err = VKAPI_obj.get_from_wall(domain, date_range, query)
    print(err)
    with open(out, "w", encoding="utf-8") as outfile:
        json.dump(posts, outfile, indent=4, ensure_ascii=False)


def test_ddg_spider(q: str, from_date: str, to_date: str):
    res = run_all_spiders_blocking(
        [
            {
                "q": q,
                "from_date": from_date,  # "2026-10-01"
                "to_date": to_date,  # "2026-10-31"
            }
        ]
    )
    return res
