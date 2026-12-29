"""
shifted_years.py
Career seasons the port has one year off (docs/case-studies/2003-04/merge_rules.md): Alexandre, Atlético Mineiro, whose first three seasons
stand one year late (user, 2026-12-29: corrected only where FM 2008 and another source agree).
"""
import collections
import re
import typing

from retro2003.layer.career_gaps import MOVED, PERSON, cm0304_histories
from retro2003.layer.careers import _cell_number, fm13_histories, history_set
from retro2003.layer.installed_careers import FIRST_RETRO_YEAR, UNKNOWN, fm08_histories
from retro2003.layer.lists import _list_effect
from retro2003.layer.records import PLHS_ID, deleted_persons

Season = tuple[int, int, int | None, int | None]           # (year, club, games, goals)


def year_moves(own: list[Season], fm08: set[Season], others: list[set[Season]]) -> dict[int, int]:
    """{index in own: the right year}. A season moves by one year when FM 2008 and another source have the same club, games and goals in that
    year, and neither has them in the file's year. A season of fewer than MOVED games is no proof by itself: only with another one that
    moves the same way. It stays when a row that does not move is in the new year, at the same club or at one FM 2008 does not give there."""
    moves = {}
    for n, (year, club, games, goals) in enumerate(own):
        if not 1900 < year < FIRST_RETRO_YEAR or games in (None, UNKNOWN) or goals in (None, UNKNOWN) or (year, club, games, goals) in fm08:
            continue
        right = [y for y in (year - 1, year + 1) if (y, club, games, goals) in fm08
                 and any((y, club, games, goals) in s and (year, club, games, goals) not in s for s in others)]
        if len(right) == 1 and right[0] < FIRST_RETRO_YEAR:
            moves[n] = right[0]
    sure = {y - own[n][0] for n, y in moves.items() if own[n][2] >= MOVED}
    moves = {n: y for n, y in moves.items() if y - own[n][0] in sure}
    given = {s[:2] for s in fm08}
    while True:                                 # a season that stays can keep another one from moving
        stay = [x[:2] for n, x in enumerate(own) if n not in moves]
        taken = [s[:2] for s in ((y, own[n][1]) for n, y in moves.items())]
        refused = [n for n, y in moves.items() if taken.count((y, own[n][1])) > 1
                   or any(year == y and (club == own[n][1] or (year, club) not in given) for year, club in stay)]
        if not refused:
            return moves
        for n in refused:
            del moves[n]


def shifted_seasons(country: str, out: typing.Iterable[str]) -> dict[int, list[tuple[dict, int]]]:
    """{uid: [(row as in the file, the right year)]} (the build and silent_check)."""
    out = list(out)
    seasons = lambda rows: {(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in rows}
    fm08, others = fm08_histories(country), (fm13_histories(country), cm0304_histories(country))
    rows, unsure = collections.defaultdict(list), set()
    for r in out:
        m = PERSON.search(r[:400])
        if not m or m.group(2) != PLHS_ID or int(m.group(1)) not in fm08:
            continue
        u = int(m.group(1))
        if '"lsop" value="3"' in r:
            rows[u] = []
        elif not _list_effect(rows[u], r, {"clid": "column_id"}):
            unsure.add(u)
    res = {}
    for u in sorted(rows.keys() - unsure - deleted_persons(out)):
        cells = [x for x in rows[u] if x and _cell_number(x["year"]) and x["column_id"]]
        own = [(_cell_number(x["year"]), x["column_id"], _cell_number(x["apps"]), _cell_number(x["gols"])) for x in cells]
        moves = year_moves(own, seasons(fm08[u]), [seasons(s.get(u, [])) for s in others])
        if moves:
            res[u] = [(cells[n], y) for n, y in sorted(moves.items(), key=lambda x: (x[1], x[0]))]
    return res


def right_years(country: str, out: list[str], stats: dict[str, int]) -> list[str]:
    """The records, before the seasons of FM13 and FM 2008 are set against the file's: these are compared year by year."""
    res = []
    for u, moves in shifted_seasons(country, out).items():
        records = [history_set(u, row, "year", year) for row, year in moves]
        if None in records:
            stats["seasons one year off: persons left, a row of another form"] += 1
            continue
        res += records
        stats["seasons one year off: persons"] += 1
        stats["seasons one year off: seasons"] += len(records)
    return res
