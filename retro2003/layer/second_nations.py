"""
second_nations.py
Second nationalities FM24 has and the merge loses. The merge creates the base persons the Empty Database deletes again without them: in
the day-one saves of Italy, England, Argentina and France none of the rows of the 476 persons the file is silent on is there (Javier Zanetti
without Italy, seen in the game by the user, 2026-12-29). Before, the build relied on the merge keeping them (Samuel, 2026-12-12: twice in the
editor, which holds FM24's row and the file's until the merge).
Written in the port's own form, one record a nation ("P2ni", lsop 0). It gives one row in the game also where FM24 had the same nation
(Bernt Haas, Austria). A row the game shows as "born there" (ntin 85) without any record is its own work: he was born in that country.
"""
import collections
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.id_owners import without_another_s
from retro2003.layer.records import DELE_ID, KEY, MULT, PNRS_ID, prop_id

P2NI, PNTI = str(prop_id("P2ni")), str(prop_id("Pnti"))
NATION = re.compile(r'id="Nnat" value="(\d+)"')


def nation_of(text: str) -> int | None:
    """The nation a record names: its id, or the id x MULT of FM24's references."""
    m = NATION.search(text)
    n = int(m[1]) if m else None
    return n // MULT if n and n % MULT == 0 else n


def second_nation_record(uid: int, nation: int) -> str:
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>', f'\t\t\t<large id="db_unique_id" value="{uid}"/>',
                      f'\t\t\t<unsigned id="property" value="{P2NI}"/>', '\t\t\t<record id="new_value">',
                      '\t\t\t\t<unsigned id="id" value="1853322860"/>', '\t\t\t\t<integer id="lsop" value="0"/>', '\t\t\t\t<record id="value">',
                      '\t\t\t\t\t<unsigned id="id" value="1986096245"/>', f'\t\t\t\t\t<integer id="Nnat" value="{nation}"/>', "\t\t\t\t</record>",
                      "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def lost_second_nations(country: str, records: typing.Iterable[str]) -> list[tuple[int, int]]:
    """[(uid, nation)] of FM24's second nations the merge loses and the file does not write. Left out: the nation he has in the file, those
    the port deletes (Laurent Courtois, 390) and every one where it empties the list (Robbie Keane)."""
    path = DB.src(f"{country}_fm24_identity.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path}: missing, run python -m retro2003.fm24_identity (second nations of the base persons)")
    with open(path, encoding="utf-8") as f:
        wanted = {int(k) * MULT: v for k, v in without_another_s(country, json.load(f)).items() if v.get("PNRs") and v.get("empty_db_deleted")}
    own: dict[int, int | None] = {}
    named, out_of_it, present = collections.defaultdict(set), set(), set()
    # an element can hold two records (records.port_pnrs_to_fm24)
    for r in (x for element in records for x in re.split(r'(?<=\n\t\t</record>)\n', element)):
        m = KEY.search(r[:400])
        u = int(m[1]) if m else None
        if u not in wanted:
            continue
        present.add(u)
        body = r.split('<record id="olvl">')[0]
        if m[2] == PNTI:
            own[u] = nation_of(body.split('id="odvl"')[0])
        elif m[2] == DELE_ID or m[2] in (P2NI, PNRS_ID) and 'id="lsop" value="3"' in body:
            out_of_it.add(u)
        elif m[2] == P2NI and 'id="lsop" value="2"' in body:
            named[u].add(int(re.search(r'id="olvl" value="(\d+)"', body)[1]))
        elif m[2] in (P2NI, PNRS_ID):
            named[u].add(nation_of(body))
    return [(u, n) for u, v in wanted.items() if u in present and u not in out_of_it
            for n in dict.fromkeys(row["nation"] for row in v["PNRs"]) if n not in named[u] and n != own.get(u, v.get("Pnti"))]


def without_repeated_blank_sets(out: list[str], stats: collections.Counter) -> list[str]:
    """The "ntin 80 → 0" that port_pnrs_to_fm24 writes before a nation, left out when no blank row of the person still has 80: it would fail.
    Michael Allyn (2780361134198660178): the port sets Estonia, empties it and sets another nation on the same row (Sweden, 2026-12-29).
    Persons without an added row in the file are left alone: the row may be FM24's. So is a nation set on a row the port writes with 80
    (653773013196783537 and four persons of France's and Portugal's files)"""
    blank: dict[int, int] = {}

    def keep(r: str) -> bool:
        m = KEY.search(r[:400])
        if not m or m[2] != PNRS_ID:
            return True
        u = int(m[1])
        if 'id="lsop" value="0"' in r:
            blank[u] = blank.get(u, 0) + 1
        elif u in blank and '<integer id="value" value="0"/>' in r and 'id="ntin" value="80"' in r and '<null id="nation"/>' in r:
            blank[u] -= 1
            if blank[u] < 0:
                blank[u] = 0
                stats["second nations: ntin 80 → 0 set twice on one row dropped"] += 1
                return False
        return True

    res = []
    for element in out:         # one element can hold two records (records.port_pnrs_to_fm24)
        kept = [r for r in re.split(r'(?<=\n\t\t</record>)\n', element) if keep(r)]
        if kept:
            res.append("\n".join(kept))
    return res


def second_nations(country: str, out: list[str], stats: collections.Counter) -> list[str]:
    """The records of lost_second_nations. Before checks.refused_records, which drops the port's deletes they depend on."""
    lost = lost_second_nations(country, out)
    stats["second nations of FM24 the merge loses: written"] += len(lost)
    return out + [second_nation_record(u, n) for u, n in lost]
