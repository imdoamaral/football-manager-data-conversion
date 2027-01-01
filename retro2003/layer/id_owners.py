"""
id_owners.py
An id of CM 03/04 that FM24 gives to somebody else. FM24's data (identity, clubs, personality, staff) are joined to the file by the id alone:
Daniel Edfalk (6411027, born 1979) got the club, birth city and personality of Oscar Wretling (born 1987), today's owner of the id (Sweden,
2026-12-31). The players of reference/2003/cm0304_players bring CM 03/04's ids; those of young_players have FM13's, the ones FM24 has.
"""
import csv
import functools
import json
import os
import typing

from fmretro import db_profile as DB
from retro2003.layer.persons import norm

YEARS_APART = 2         # one person's birth years in two games, at most (André Oliveira Lima 310946, same name, has 1981 and 1985: the name decides)


def _words(*names: str | None) -> set[str]:
    return {w for w in norm(" ".join(n for n in names if n)).replace("-", " ").split() if len(w) > 2}


def is_another(person: str, birth: str, names: tuple[str | None, ...], born: str | None) -> bool:
    """The owner (names, born: FM24's) is not the player of the list (person, birth). Without a name in FM24 the birth date decides: the same
    day and month is one person with a wrong year (Juuso Ollikainen 511845, 1981 and 1991, same height, weight and club; Finland, 2027-01-01)."""
    if not born or born == birth:
        return False
    if any(names):
        return not _words(person) & _words(*names)
    return born[5:] != birth[5:] and abs(int(born[:4]) - int(birth[:4])) > YEARS_APART


@functools.cache
def another_s(country: str) -> frozenset[int]:
    """The ids of the country's added players that are somebody else's in FM24."""
    paths = DB.ref("cm0304_players", f"{country}.csv"), DB.src("fm24_db_persons.json"), DB.src(f"{country}_fm24_identity.json")
    if not all(map(os.path.exists, paths)):
        return frozenset()
    with open(paths[1], encoding="utf-8") as f:
        installed = json.load(f)
    with open(paths[2], encoding="utf-8") as f:
        identity = json.load(f)
    res = set()
    with open(paths[0], encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v, i = installed.get(r["cm_id"]) or {}, identity.get(r["cm_id"]) or {}
            if is_another(r["person"], r["birth"], (i.get("Pfna"), i.get("Psna"), i.get("Pcna"), v.get("Pfln")), v.get("dob")):
                res.add(int(r["cm_id"]))
    return frozenset(res)


def without_another_s(country: str, data: dict[str, typing.Any]) -> dict[str, typing.Any]:
    """FM24's data {id: ...} without those of another person. The key stays, empty: the id is one FM24 has, so its lists are still cleared."""
    others = another_s(country)
    return {k: type(v)() if k.isdigit() and int(k) in others else v for k, v in data.items()} if others else data
