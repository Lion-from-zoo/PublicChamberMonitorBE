import datetime
import operator

from src.dao import ActivityDAO, ChamberMemberDAO, MemberActivityDAO, PublicChamberDAO
from src.reportMaker.config import QUARTER_TO_MONTHS
from src.utiles import activity_to_dict, chamberMember_to_dict, member_activity_to_dict


class Report_data:
    def __init__(self):
        self.report_info = {"quarter": 1, "year": 0, "chamber": "имя"}
        self.activities = {
            "items": [],
            "stats": {
                "all": {
                    "amount": 0,
                    "events": 0,
                    "congrats": 0,
                    "info": 0,
                    "other": 0,
                },
                "event_types": {
                    "заседание": 0,
                    "форум": 0,
                    "конференция": 0,
                    "круглый_стол": 0,
                    "слушания": 0,
                    "акция": 0,
                    "совещание": 0,
                    "семинар": 0,
                    "встреча": 0,
                    "приём_граждан": 0,
                    "другое": 0,
                },
            },
        }
        self.members = {}
        self.evaluation = {"value": 5, "reason": "гладиолус"}
        self.recomendation = ""

    def to_dict(self):
        # self.activities["items"] = activity_to_dict(self.activities["items"])
        return {
            "report_info": self.report_info,
            "activities": self.activities,
            "members": self.members,
            "evaluation": self.evaluation,
            "recomandations": self.recomendation,
        }


def quarter_to_dates(quarter: int, year: int):
    mounths = QUARTER_TO_MONTHS[quarter]
    print(quarter, mounths)
    month_from = mounths[0] + 1
    month_to = mounths[1] + 1
    dateFrom = datetime.date(year, month_from, 1)
    dateTo = datetime.date(
        year + 1 if mounths[1] + 1 == 12 else year, (mounths[1] + 1) % 12 + 1, 1
    )
    return [dateFrom, dateTo]


async def fill_report_activities(report_body: Report_data, chamber: int, quarter, year):
    date_from, date_to = quarter_to_dates(quarter, year)
    print(date_from, date_to)
    report_body.activities = await ActivityDAO.get_report_stats_data(
        chamber, date_from, date_to
    )
    return report_body


def _get_ids_list(activities):
    ids = []
    for activity in activities:
        ids.append(activity["id"])
    return ids


def _count_member_activities(ch_mem_id, activities):
    count = 0
    for act in activities:
        if act["member"] == ch_mem_id:
            count += 1

    return count


async def fill_report_memebers(
    report_body: Report_data, chamber: int, act_ids: list[int]
):
    members_act_stats = {}
    print("!!!")
    rb = {"chamber": chamber}
    chambers_members = await ChamberMemberDAO.find_all(**rb)
    chambers_members = chamberMember_to_dict(chambers_members)
    print("!!!")
    members_in_activites = await MemberActivityDAO.filter_by_activities_id(act_ids)
    print(
        members_in_activites, type(members_in_activites), len(members_in_activites) == 0
    )
    if len(members_in_activites) == 0:
        print("нет активностей выход")
        return report_body

    members_in_activites = member_activity_to_dict(members_in_activites)
    for ch_member in chambers_members:
        members_act_stats[ch_member["name"]] = _count_member_activities(
            ch_member["id"], members_in_activites
        )
    members_act_stats = dict(
        sorted(members_act_stats.items(), key=operator.itemgetter(1), reverse=True)
    )
    # # dict(
    #     sorted(members_act_stats.items(), key=lambda item: item, reverse=True)
    # )
    report_body.members = members_act_stats

    return report_body


async def _create(is_now: bool, data: dict, chamber_name):
    report_data = Report_data()
    if is_now:
        report_data.report_info["quarter"] = data["quarter"] + 1
        report_data.report_info["year"] = data["year"]
    else:
        report_data.report_info["quarter"] = (data["quarter"] - 1) % 4 + 1
        report_data.report_info["year"] = (
            data["year"] if data["quarter"] != 0 else data["year"] - 1
        )

    report_data.report_info["chamber"] = chamber_name
    report_data = await fill_report_activities(
        report_data,
        data["chamber"],
        report_data.report_info["quarter"],
        report_data.report_info["year"],
    )
    # print(report_data.activities["items"])
    print("to dict act")
    report_data.activities["items"] = activity_to_dict(report_data.activities["items"])
    activities_ids = _get_ids_list(report_data.activities["items"])
    report_data = await fill_report_memebers(
        report_data, data["chamber"], activities_ids
    )
    return report_data


async def report_create(data: dict):
    chamber_obj = await PublicChamberDAO.find_one_or_none_by_id(data["chamber"])
    chamber_name = chamber_obj.full_name
    report_data_now = await _create(is_now=True, data=data, chamber_name=chamber_name)

    report_data_prev = await _create(is_now=False, data=data, chamber_name=chamber_name)

    print("завершение")

    return report_data_now.to_dict(), report_data_prev.to_dict()
