"""
career_doubts.py
What looks wrong in a finished career and no rule corrects: lists for silent_check to show, never changed by the build (user, 2026-12-29).
"""
import collections
import itertools
import typing

from retro2003.layer import career_years, same_clubs
from retro2003.layer.career_gaps import UNKNOWN, cm0304_histories
from retro2003.layer.careers import fm13_histories
from retro2003.layer.installed_careers import FIRST_RETRO_YEAR, Person, fm08_histories

Season = tuple[int, int, int | None, int | None]           # (year, club, games, goals)
SAME_SEASON = 5             # games from which the same numbers at one club in two years in a row look like one season written twice


def written_twice(own: list[Season]) -> list[tuple[int, int]]:
    """(year, club) with more than one row."""
    rows = collections.Counter(x[:2] for x in own)
    return sorted(k for k, n in rows.items() if n > 1)


def repeated(own: list[Season], sources: list[set[Season]]) -> list[tuple[int, int]]:
    """(first year, club) of the same games and goals at one club in two years in a row, which no source has in both."""
    rows = {x for x in own if x[2] not in (None, UNKNOWN) and x[2] >= SAME_SEASON}
    return sorted((year, club) for year, club, *numbers in rows
                  if (year + 1, club, *numbers) in rows
                  and not any((year, club, *numbers) in s and (year + 1, club, *numbers) in s for s in sources))


def other_club(own: list[Season], sources: list[set[Season]]) -> list[int]:
    """The years with games at clubs that none of the sources has in that year, when two or more of them agree on another club."""
    ours = collections.defaultdict(set)
    for year, club, games, _ in own:
        if games not in (None, 0, UNKNOWN):
            ours[year].add(club)
    res = []
    for year, clubs in ours.items():
        theirs = [c for s in sources if (c := {x[1] for x in s if x[0] == year and x[2] != 0})]
        if len(theirs) > 1 and set.intersection(*theirs) and not any(c & clubs for c in theirs):
            res.append(year)
    return sorted(res)


def at_two_clubs(own: list[Season], sources: list[set[Season]]) -> list[int]:
    """The years with the same games and goals at two clubs, or with a club under two ids, when no source has both. own under its own ids
    (Denmark 2585205240573755: 2000-2002 at Farum and at FC Nordsjælland)."""
    years = collections.defaultdict(set)
    for x in own:
        years[x[0]].add(x[1:])
    res = []
    for year, rows in years.items():
        for a, b in itertools.combinations(rows, 2):
            same = same_clubs.one_id(a[0]) == same_clubs.one_id(b[0])
            alike = a[1:] == b[1:] and a[1] not in (None, UNKNOWN) and a[1] >= SAME_SEASON
            if a[0] != b[0] and (same or alike) and not any({(year, *a), (year, *b)} <= s for s in sources):
                res.append(year)
    return sorted(set(res))


def doubts(country: str, persons: dict[int, Person]) -> typing.Iterator[tuple[str, int, list]]:
    """(kind, uid, what) of the players of the file."""
    histories = [f(country) for f in (fm08_histories, fm13_histories, cm0304_histories)]
    for u, p in persons.items():
        own = [x for x in p.rows if 1900 < x[0] < FIRST_RETRO_YEAR]
        if not p.player or not own:
            continue
        as_read = [{(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in h[u]} for h in histories if h.get(u)]
        two_clubs, own = at_two_clubs(own, as_read), [(x[0], same_clubs.one_id(x[1]), *x[2:]) for x in own]
        sources = [{(x[0], same_clubs.one_id(x[1]), *x[2:]) for x in s} for s in as_read]
        years = career_years.right_years(own, sources)
        for kind, found in (("career: one season and club twice", written_twice(own)),
                            ("career: the same season in two years in a row", repeated(own, sources)),
                            ("career: a season at another club than two sources", other_club(own, sources)),
                            ("career: the same season at two clubs", two_clubs),
                            ("career: seasons in another year by two sources", sorted(own[n][0] for n in years)),
                            ("career: a run of seasons one year off by one source, to look at", career_years.doubtful_run(own, sources))):
            if found:
                yield kind, u, found
