"""
declared.py
Which players are declared for their country (PnrI 83), modelled on the FIFA rules in force when the game starts (user, 2026-12-28).
Until early 2004 a match in an official competition of any age group tied a player to the country for good; from then on who had played
for a youth team only could change once, before he was 21.
    senior caps                                       declared
    youth caps only, one nationality (Tevez)          declared
    youth caps only, two nationalities                not declared by us: he could change months after the start
Not known: the data do not tell friendlies, which never tied, from official matches. The port creates most of these players without the
field: Riise (25 caps), Rooney and Coloccini were undeclared in the day-one saves of England and Italy.
"""
import collections
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.id_owners import without_another_s
from retro2003.layer.records import KEY, MULT, NTIN_COL, UID_RE, prop_id

DECLARED = 83
NEW_INTEGER = re.compile(r'<integer id="new_value" value="(-?\d+)"/>')


def wants_declaration(senior: int, youth: int, second_nation: bool) -> bool:
    return senior > 0 or youth > 0 and not second_nation


def _facts(records: typing.Iterable[str]) -> dict[str, typing.Any]:
    """What the file ends up with: CA, caps and declaration of each person, who has a second nation and who is declared for that one."""
    watched = {str(prop_id(p)): p for p in ("PCAB", "Piap", "Puia", "PnrI", "PNRs", "P2ni")}
    values, second, elsewhere = collections.defaultdict(dict), set(), set()
    # an element can hold two records (the port's second nation, `port_pnrs_to_fm24`: Zabaleta, Garay)
    for r in (x for element in records for x in re.split(r'(?<=\n\t\t</record>)\n', element)):
        m = KEY.search(r[:400])
        prop = m and watched.get(m[2])
        if not prop:
            continue
        u = int(m[1])
        if prop not in ("PNRs", "P2ni"):          # "P2ni": the port's form (25 players of 2026-12-29 declared by mistake)
            if v := NEW_INTEGER.search(r):
                values[u][prop] = int(v[1])
            continue
        body = r.split('<record id="olvl">')[0]
        if 'id="lsop" value="3"' in body:
            second.discard(u)
            elsewhere.discard(u)
        if re.search(r'id="Nnat" value="\d+"', body):
            second.add(u)
        if re.search(rf'value="{NTIN_COL}"/>\s*<integer id="value" value="{DECLARED}"/>', body):
            elsewhere.add(u)
    return {"values": values, "second": second, "elsewhere": elsewhere}


def fm24_second_nations(country: str) -> set[int]:
    """Base persons with a second nation in FM24 (written by second_nations.py unless the port deletes it)."""
    path = DB.src(f"{country}_fm24_identity.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path}: missing, run python -m retro2003.fm24_identity (second nations of the base persons)")
    with open(path, encoding="utf-8") as f:
        return {int(k) * MULT for k, v in without_another_s(country, json.load(f)).items() if v.get("PNRs")}


def undeclared(records: typing.Iterable[str], second_in_fm24: typing.Container[int] = ()) -> list[int]:
    """Players of the file whom the rule declares and the file does not."""
    f = _facts(records)
    return [u for u, v in f["values"].items()
            if "PCAB" in v and v.get("PnrI") != DECLARED and u not in f["elsewhere"]
            and wants_declaration(v.get("Piap", 0), v.get("Puia", 0), u in f["second"] or u in second_in_fm24)]


def declare_players(out: list[str], stats: collections.Counter, second_in_fm24: typing.Container[int] = ()) -> list[str]:
    """One record per player the rule declares; another value the port wrote for him (0) goes."""
    todo = undeclared(out, second_in_fm24)
    gone, pnri = set(todo), prop_id("PnrI")
    res = [r for r in out if not (f'property" value="{pnri}"' in r[:400] and int(UID_RE.search(r)[1]) in gone)]
    stats["players declared for their country (caps)"] += len(todo)
    return res + ["\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                             f'\t\t\t<large id="db_unique_id" value="{u}"/>', f'\t\t\t<unsigned id="property" value="{pnri}"/>',
                             f'\t\t\t<integer id="new_value" value="{DECLARED}"/>', '\t\t\t<integer id="version" value="3569"/>',
                             f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', '\t\t\t<integer id="odvl" value="0"/>',
                             "\t\t</record>"]) for u in todo]
