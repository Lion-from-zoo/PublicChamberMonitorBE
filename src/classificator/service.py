from dataclasses import dataclass, field

from datasketch import MinHash, MinHashLSH
from rapidfuzz import fuzz

from src.classificator.config import (
    CHAMBERROLES_DATA,
    EVENT_NOUN_RES,
    EVENT_VERB_RE,
    EVENTKINDS_DATA,
    NON_EVENT_RES,
    ROLE_ORGANIZER_RE,
    ROLE_PARTICIPANT_RE,
)


def to_minhash(s, num_perm=128):
    m = MinHash(num_perm=num_perm)
    for x in s:
        m.update(str(x).encode())
    return m


def find_members(ents, m_db_hash):
    hashs = [{"id": ent, "hash": to_minhash(ent)} for ent in ents]
    lsh = MinHashLSH(threshold=0.9, num_perm=128)
    tmp = m_db_hash + hashs
    for it in tmp:
        lsh.insert(it["id"], it["hash"])

    result = set()
    for mh in m_db_hash:
        # print(mh["id"])
        tmp_ls = lsh.query(mh["hash"])
        # print(tmp_ls)
        if len(tmp_ls) > 1:
            for ent in tmp_ls:
                if (
                    isinstance(ent, str)
                    and fuzz.token_sort_ratio(mh["name"], ent) > 80.0
                ):
                    result.add(mh["id"])

    return list(result)


@dataclass
class EventCheck:
    kind: int = 1
    eventkind: int = 1
    chamberrole: int = 1
    members: list[int] = field(default_factory=list)
    reasons: str = ""

    def __str__(self):
        return f"kind:{self.kind}, eventkind:{self.eventkind}, members:{self.members}, chamberrole:{self.chamberrole}, reasons:{self.reasons}"


def classify(text: str, ents, m_db_hash) -> EventCheck:
    # 1. Антипаттерны
    for r in NON_EVENT_RES:
        if r.search(text):
            return EventCheck(reasons=f"антипаттерн: {r.pattern}")

    # 2. Форматы
    formats = [name for name, r in EVENT_NOUN_RES.items() if r.search(text)]
    if not formats:
        return EventCheck(reasons="нет существительных-форматов")

    # 3. Глагол состоявшегося события
    if not EVENT_VERB_RE.search(text):
        return EventCheck(
            eventkind=EVENTKINDS_DATA.get(formats[0], 1),
            reasons="нет глагола состоявшегося события",
        )

    # 4. Связь с Палатой (К1 / К2 / К3 покрываются здесь)
    members = find_members(ents, m_db_hash)
    # has_palata = bool(PALATA_RE.search(text))
    if not (members):
        return EventCheck(
            eventkind=EVENTKINDS_DATA.get(formats[0], 1),
            reasons="нет упоминания Палаты или её членов",
        )

    # 5. Роль
    if ROLE_ORGANIZER_RE.search(text):
        role = "Организатор"
    elif ROLE_PARTICIPANT_RE.search(text) and members:
        role = "Участник"
    else:
        role = None

    return EventCheck(
        kind=2,
        eventkind=EVENTKINDS_DATA.get(formats[0], 1),
        members=members,
        chamberrole=CHAMBERROLES_DATA.get(role, 1),
        reasons="",
    )
