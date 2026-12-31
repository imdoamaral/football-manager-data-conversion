"""
personality.py
The eight personality fields come whole from one game, the most recent one that has the person (user, 2026-12-28):
    FM24 -> FM13 -> FM 2008 -> the original (what the port and CM 03/04 already give him)
Never field by field: a mixture of games is nobody's personality. Accepted with it: an older player may have lost ambition by then.
A field the chosen game leaves empty is written 0, and the game draws it at the start (user, 2026-12-15).
Before it FM13 came first: Tevez, professionalism 2 there (researched in 2012), 13 in FM24 and 14 in CM 03/04.
"""
import collections
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro import person_builder as PB
from retro2003.layer.id_owners import without_another_s
from retro2003.layer.records import KEY, MULT, prop_id, to_fm24

FIELDS = ("Pada", "Pamb", "Pcvy", "Ploy", "Ppre", "Ppro", "Pspo", "Ptem")
SOURCES = (("FM24", "fm24_db_persons.json"), ("FM13", "{c}_fm13.json"), ("FM 2008", "{c}_fm08.json"))
IDS = {str(prop_id(f)): f for f in FIELDS}
VALUE = re.compile(r'id="new_value" value="(-?\d+)"')

Games = list[tuple[str, dict[str, dict]]]


def games(country: str) -> Games:
    """[(game, {person's key: his data})], the most recent first. A new country's first build has no FM13 / FM 2008 file yet."""
    res = []
    for name, file in SOURCES:
        path = DB.src(file.format(c=country))
        if not os.path.exists(path):
            print(f"  personality: {path} missing, {name} left out")
            continue
        with open(path, encoding="utf-8") as f:
            res.append((name, json.load(f)))
    data = dict(res)
    if "FM24" in data:
        res[0] = ("FM24", by_file_id(without_another_s(country, data["FM24"]), [data[n] for n in ("FM13", "FM 2008") if n in data]))
    return res


def by_file_id(fm24: dict[str, dict], others: list[dict[str, dict]]) -> dict[str, dict]:
    """FM24's persons under the key the file has them by. Whom the port created again has another id there (Tevez, 950298 in every game):
    his FM13 / FM 2008 pair gives the real one. The same birth date is asked for: an id alone proves nothing."""
    res = dict(fm24)
    for data in others:
        for key, p in data.items():
            real = fm24.get(str(p.get("fm13_id") or p.get("fm08_id")))
            if real and real.get("dob") and real["dob"] == p.get("dob") and not (res.get(key) or {}).get("personality"):
                res[key] = real
    return res


def chosen(uid: int, sources: Games) -> tuple[str, dict[str, int]] | None:
    """(game, the eight values) of the first game with any value for him; None: the original stays."""
    key = str(uid // MULT if uid % MULT == 0 else uid)
    for name, data in sources:
        p = (data.get(key) or {}).get("personality") or {}
        if any(p.get(f) for f in FIELDS):
            return name, {f: p.get(f) or 0 for f in FIELDS}
    return None


def in_file(records: typing.Iterable[str]) -> dict[int, dict[str, int]]:
    """{person: the personality the file gives him}, the persons it deletes left out."""
    res, gone = collections.defaultdict(dict), set()
    for r in records:
        if not (m := KEY.search(r[:400])):
            continue
        u, field = int(m[1]), IDS.get(m[2])
        res[u]                                                   # a person without any personality counts too
        if m[2] == str(prop_id("DELE")):
            gone.add(u)
        elif field:
            v = VALUE.search(r)
            res[u][field] = int(v[1]) if v else 0
    return {u: v for u, v in res.items() if u not in gone}


def one_game_personality(out: list[str], stats: collections.Counter, sources: Games) -> list[str]:
    """Replaces the personality of every person a game has."""
    new = {u: c for u in in_file(out) if (c := chosen(u, sources))}
    res = []
    for r in out:
        m = KEY.search(r[:400])
        if not (m and m[2] in IDS and int(m[1]) in new):
            res.append(r)
    for u, (name, values) in new.items():
        w = PB.Builder(u)
        for field, x in values.items():
            w.integer(field, x, 0)
        res += [to_fm24(r) for r in w.out]
        stats[f"personality from {name} (persons)"] += 1
    return res


def not_from_one_game(records: typing.Iterable[str], sources: Games) -> list[tuple[int, str]]:
    """(person, game) whose personality is not that game's, for silent_check."""
    return [(u, c[0]) for u, has in in_file(records).items() if (c := chosen(u, sources))
            and any(has.get(f) != x for f, x in c[1].items())]
