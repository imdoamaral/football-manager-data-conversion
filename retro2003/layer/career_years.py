"""
career_years.py
Seasons the port has in a wrong year, for the criterion of trust (Denmark; user, 2026-12-29). shifted_years.py moves a season only by one year, only
when FM 2008 and another source agree, and gives up where a whole career is off, as each season stands in the way of the one before (Lundberg
2407215380459848725, 1998-2001). Here all the seasons of a player are judged at once, with any two of the sources; one career can be off both ways
(3551670645532820638: 1994 is 1993, 1996 is 1997) or by up to three years (Hust 2787005835067950164). What one source alone says is shown by
silent_check, and moved only when an outside page confirms it (reference/2003/career_years_<country>.json: Lykke 2482082626138702974, Lille).
"""
import collections
import json
import os
import typing

from fmretro import db_profile as DB
from retro2003.layer.career_gaps import FIRST_RETRO_YEAR, MOVED, UNKNOWN

Season = tuple[int, int, int | None, int | None]               # (year, club, games, goals), the club under the id to compare it by
RUN = 2                                                         # seasons that make a run
FARTHEST = 3


def confirmed(country: str) -> frozenset[int]:
    path = DB.ref(f"career_years_{country}.json")
    if not os.path.exists(path):
        return frozenset()
    with open(path, encoding="utf-8") as f:
        return frozenset(int(u) for u in json.load(f)["confirmed"])


def _voices(season: Season, by: int, sources: list[set[Season]]) -> int:
    """The sources that have the season `by` years away and not in its own year."""
    year, *rest = season
    return sum((year + by, *rest) in s and season not in s for s in sources)


def _known(own: list[Season]) -> dict[int, Season]:
    return {n: x for n, x in enumerate(own) if 1900 < x[0] < FIRST_RETRO_YEAR and x[2] not in (None, 0, UNKNOWN) and x[3] not in (None, UNKNOWN)}


def _proved(own: list[Season], sources: list[set[Season]], needed: int, least: int) -> dict[int, int]:
    """{index: years to move by} of the seasons enough sources have in one other year. Farther than one year only beside another one that moves."""
    res, either = {}, {}
    for n, x in _known(own).items():
        said = {by: v for by in range(-FARTHEST, FARTHEST + 1) if by and x[0] + by < FIRST_RETRO_YEAR and (v := _voices(x, by, sources)) >= needed}
        best = [by for by, v in said.items() if v == max(said.values())]
        nearest = [by for by in best if abs(by) == min(map(abs, best))]
        if len(nearest) == 1:
            res[n] = nearest[0]
        elif nearest:
            either[n] = nearest
    # the same numbers in the year before and in the one after (Jesper Andersen 3708908642325136531, 5 games in 1997 and in 1999): as his others go
    ways = collections.Counter(res.values())
    for n, both in either.items():
        if ways[both[0]] != ways[both[1]]:
            res[n] = max(both, key=lambda by: ways[by])
    big = [n for n in res if own[n][2] >= least]
    return res if len(big) >= RUN else {n: by for n, by in res.items() if abs(by) == 1} if big else {}


def _beside(own: list[Season], by: int, moved: dict[int, int], sources: list[set[Season]]) -> dict[int, int]:
    """The seasons next to a run that moves by `by`: the same numbers in one source there, or other numbers at a club the sources have there; and
    none has them in the file's year."""
    places = [{x[:2] for x in s} for s in sources]
    found = {n for n, x in enumerate(own) if n not in moved and 1900 < x[0] < FIRST_RETRO_YEAR and 1900 < x[0] + by < FIRST_RETRO_YEAR
             and (any((x[0] + by, x[1]) in p for p in places) and not any(x[:2] in p for p in places)
                  or n in _known(own) and _voices(x, by, sources) and not any(x in s for s in sources))}
    res = {n for n, b in moved.items() if b == by}
    while more := {n for n in found - res if any(abs(own[n][0] - own[m][0]) <= 1 for m in res)}:
        res |= more
    return {n: by for n in res}


def _stands_right(season: Season, row: Season, sources: list[set[Season]]) -> bool:
    """A source has the row that stays as the file has it, and none has the season beside it: the season would stand there as a second row of one club
    (Cuauhtémoc Blanco 1622065912455265439: FM13 has the file's years from 1992 on, FM 2008 and CM 03/04 two of the seasons a year later)."""
    beside = (row[0], *season[1:])
    return row[1] == season[1] and any(row in s for s in sources) and not any(row in s and beside in s for s in sources)


def right_years(own: list[Season], sources: list[set[Season]], sure: bool = False) -> dict[int, int]:
    """{index in own: the right year}. sure: an outside page confirms the years of the one source."""
    needed, least = (1, 1) if sure else (2, MOVED)
    moved = _proved(own, sources, needed, least)
    runs = collections.Counter(by for n, by in moved.items() if own[n][2] >= MOVED and abs(by) == 1)
    for by, n in runs.most_common():
        if n >= RUN:
            moved |= _beside(own, by, moved, sources)
    places = {x[:2] for s in sources for x in s}
    while True:                                                 # a season that stays can keep another one from moving
        stay = [x for n, x in enumerate(own) if n not in moved]
        run = len(moved) >= RUN
        refused = set()
        for n, by in moved.items():
            year, club, *numbers = own[n]
            there = [x for x in stay if x[0] == year + by]
            if any(x[1:] == own[n][1:] or _stands_right(own[n], x, sources) for x in there) or not run and any(x[1] == club or x[:2] not in places for x in there):
                refused.add(n)
        if not refused:
            return {n: own[n][0] + by for n, by in moved.items()}
        moved = {n: by for n, by in moved.items() if n not in refused}


def doubtful_run(own: list[Season], sources: list[set[Season]]) -> list[int]:
    """The years of a run of seasons that only one source has a year away, and none in the file's year."""
    if right_years(own, sources):
        return []
    found = max(([x[0] for x in _known(own).values() if x[2] >= MOVED and x[0] + by < FIRST_RETRO_YEAR and _voices(x, by, sources)
                  and not any(x in s for s in sources) and (x[0] + by, *x[1:]) not in own] for by in (1, -1)), key=len)
    return sorted(found) if len(found) >= RUN else []
