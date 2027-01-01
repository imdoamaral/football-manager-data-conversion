"""
same_clubs.py
The ids of one club (reference/2003/same_clubs.json): the port plays with the club FM24 has today, FM13 / FM 2008 / CM 03/04 name the old one. Only
to compare seasons and to know who played for a club (user, 2026-12-29: Farum and FC Nordsjælland had the same three seasons, 2585205240573755); the ids of the file stay.
"""
import functools
import json
import typing

from fmretro import db_profile as DB

Row = dict[str, typing.Any]


@functools.cache
def _first_ids() -> dict[int, int]:
    with open(DB.ref("same_clubs.json"), encoding="utf-8") as f:
        groups = [c["ids"] for c in json.load(f)["clubs"]]
    ids = [i for g in groups for i in g]
    if len(ids) != len(set(ids)):
        raise ValueError(f"same_clubs.json: ids {sorted({i for i in ids if ids.count(i) > 1})} stand in two clubs, expected in one")
    return {i: g[0] for g in groups for i in g}


@functools.cache
def _all_ids() -> dict[int, list[int]]:
    res: dict[int, list[int]] = {}
    for i, first in _first_ids().items():
        res.setdefault(first, []).append(i)
    return res


def one_id(club: int) -> int:
    """The id a club is compared by."""
    return _first_ids().get(club, club)


def first_years(first: dict[tuple[int, int], int]) -> dict[int, dict[int, int]]:
    """{person: {club: first year there}} of {(person, club): first year}, under every id of the club: Rami Nieminen, at Jazz from 1992 on under
    810, is a favourite of 33004788 (Finland, 2027-01-01)."""
    res: dict[int, dict[int, int]] = {}
    for (u, club), year in first.items():
        for c in _all_ids().get(one_id(club), (club,)):
            own = res.setdefault(u, {})
            own[c] = min(year, own.get(c, year))
    return res


def compared(rows: typing.Iterable[Row]) -> list[Row]:
    """A source's rows under the ids to compare; given = the source's own id."""
    return [{**r, "Ttea": one_id(r["Ttea"]), "given": r["Ttea"]} for r in rows]


def written(row: Row, own: typing.Iterable[tuple], clubs: typing.Container[int]) -> Row:
    """A row to add: at the source's own id when FM24 has it (Ikast before 1999), else at the one the career has nearest in time."""
    club, year, given = row["Ttea"], row["year"], row.get("given", row["Ttea"])
    there = [x for x in own if one_id(x[1]) == club]
    best = given if given in clubs else min(there, key=lambda x: (abs(x[0] - year), x[0]))[1] if there else club
    return {k: v for k, v in {**row, "Ttea": best}.items() if k != "given"}
