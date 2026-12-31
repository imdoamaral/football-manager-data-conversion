"""
favourite_clubs.py
FM24's favourite / disliked clubs of the players and staff the port created again (user, 2026-12-28: Mascherano without Barcelona).
Whoever keeps FM24's id gets them from base_lists.fm24_club_rows; one with another id was looked for under it and got none. They join the
clubs the file already gives him (the port's, FM13's or FM 2008's), which win: a club he has in either list is left as it is.

The same for who keeps the id (user, 2026-12-28): the save fm24_save_relations reads lacks the retired (Abbondanzieri, Frey, David James), and
its club table lacks some clubs (River, Boca: Walter Samuel). base_lists.fm24_club_rows completes them from the installed database.
Whom FM24's database no longer has (Ibrahimović, retired in 2023) gets FM23's, the most recent game that has him (user, 2026-12-31).
"""
import collections
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro import person_builder as PB
from retro2003.layer.personality import games
from retro2003.layer.records import KEY, MULT, prop_id, to_fm24

LISTS = {str(prop_id(p)): p for p in ("Pfvc", "Pdsc")}
CONTRACT, DELETED = str(prop_id("Pcti")), str(prop_id("DELE"))
CLUB = re.compile(r'<(?:integer|large) id="Cclu" value="(\d+)"')
TEAM = re.compile(r'<(?:integer|large) id="Ttea" value="(\d+)"')


def _low(number: str) -> int:
    n = int(number)
    return n // MULT if n >= 2 ** 32 else n


def base_persons() -> set[int]:
    """The persons the Empty Database deletes, by FM24's id: the merge keeps only the clubs the file writes for them."""
    with open(DB.src("empty_db_deleted.json"), encoding="utf-8") as f:
        return {int(p) * MULT for p in json.load(f)}


def most_recent(country: str) -> dict[str, dict]:
    """FM24's persons under the key of the file and, for those its database lacks, FM23's clubs (retro2003.fm23_clubs)."""
    fm24 = dict(games(country)).get("FM24")
    if not fm24:                                                     # a new country's first build
        return {}
    path = DB.src("fm23_clubs.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path}: missing, run python -m retro2003.fm23_clubs (clubs of the persons FM24 lacks)")
    with open(path, encoding="utf-8") as f:
        return {**json.load(f), **fm24}


def completed(read: dict[str, list[dict]], missing: dict[int, list[dict]], base: dict[str, dict]) -> dict[str, list[dict]]:
    """The save's rows (<country>_fm24_relations.json) and, behind them, the clubs only the installed database (base) has. A club of the
    save's that the database does not give him goes (201052: 131, read for 263)."""
    res = {}
    for k, rows in read.items():
        there = {x["club"] for x in (base.get(k) or {}).get("clubs") or []}
        res[k] = [x for x in rows if not there or x["club"] in there]
    for u, rows in missing.items():
        mine = res.get(str(u // MULT)) or []
        new = [x for x in rows if x["club"] not in {y["club"] for y in mine}]
        if new:
            res[str(u // MULT)] = mine + new
    return res


class AllClubs(set):
    """The clubs of a list the port clears."""
    def __contains__(self, club: object) -> bool:
        return True


def deleted_clubs(records: typing.Iterable[str]) -> dict[tuple[int, str], set[int]]:
    """{(person, list): clubs}: what the port takes away on purpose does not come back, by row (David Kitson) or by a clear of the
    whole list (Alejandro Fernández Sama)."""
    res = collections.defaultdict(set)
    for r in records:
        m = KEY.search(r[:400])
        if m and m[2] in LISTS and 'id="lsop" value="3"' in r:
            res[int(m[1]), LISTS[m[2]]] = AllClubs()
        elif m and m[2] in LISTS and 'id="lsop" value="2"' in r:
            res[int(m[1]), LISTS[m[2]]].update(_low(c) for c in CLUB.findall(r))
    return res


def missing_clubs(records: typing.Iterable[str], fm24: dict[str, dict], kept: typing.Container[int] = (),
                  deleted: dict[tuple[int, str], set[int]] | None = None) -> dict[int, list[dict]]:
    """{person: FM24's rows to add}. fm24: his data under the key of the file (personality.by_file_id). A disliked club that is his club
    of 2003/04 is left out. kept: the persons with FM24's id to look at too (base_persons)."""
    deleted = deleted or {}
    has, club, present, gone = collections.defaultdict(set), {}, set(), set()
    for r in records:
        m = KEY.search(r[:400])
        if not m or (int(m[1]) % MULT == 0 and int(m[1]) not in kept):
            continue
        u = int(m[1])
        present.add(u)
        if m[2] == DELETED:
            gone.add(u)
        elif m[2] in LISTS and 'id="lsop" value="2"' not in r:
            has[u].update(_low(c) for c in CLUB.findall(r))
        elif m[2] == CONTRACT and (t := TEAM.search(r.split('id="odvl"')[0])):
            club[u] = _low(t[1])
    res = {}
    for u in sorted(present - gone):
        rows = [x for x in (fm24.get(str(u // MULT if u % MULT == 0 else u)) or {}).get("clubs") or []
                if x["club"] not in has[u] and x["club"] not in deleted.get((u, x["list"]), ()) and not (x["list"] == "Pdsc" and x["club"] == club.get(u))]
        if rows:
            res[u] = rows
    return res


def fm24_clubs(out: list[str], stats: collections.Counter, fm24: dict[str, dict]) -> list[str]:
    """The records of the missing clubs, after the person's own ones."""
    new = []
    for u, rows in missing_clubs(out, fm24).items():
        b = PB.Builder(u)
        for x in rows:
            row = {"club": x["club"], "leve": x["leve"]}
            if x["list"] == "Pfvc" and x["rrea"]:
                row["rrea"] = x["rrea"]
            b.list_row(x["list"], row, last=("club",))
            stats[f"FM24 clubs of persons created again: {x['list']} added"] += 1
        new += [to_fm24(r) for r in b.out]
        stats["FM24 clubs of persons created again: persons"] += 1
    return out + new
