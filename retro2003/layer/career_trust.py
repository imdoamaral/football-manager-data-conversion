"""
career_trust.py
One criterion of trust for the seasons before 2003/04, in place of the four rules of one_career.py's first stage (pilot of Denmark, 2026-12-29).
Adopted for Denmark (user, 2026-12-29) and Greece, Scotland and Turkey (user, 2026-12-30), Russia, Norway, the Netherlands, Belgium and Poland (user, 2026-12-31), Mexico, Ukraine, Serbia, Finland and Japan (user, 2027-01-01), Israel (user, 2027-01-02): one_career.PILOT; the other countries keep the steps.

  who is heard   a source speaks for a player whose career the file lacks, or with whom it has a season with games in common and the same club in
                 most of the years both have. FM13, FM 2008, CM 03/04: this order decides between equal voices
  numbers        a file's row changes only when FM13 and another source agree against it, or two sources do and the numbers it has are those of
                 the season next to it (Denmark 3551670645532820638: 22 games of 1993 stand in 1994)
  seasons        a club in a year the file has no row for: the one with most voices. In a year the file has: two voices, or a source that has the
                 file's club there too (a player lent). Never one without games inside the career, nor one the file has under another year
                 or at another club in the same year (Skjold's two ids, 2696162238760911938)
  clubs          the ids of one club count as one (same_clubs.py); a row added takes the id the career has it by
  what stays     every row of the file; a club FM24 lacks is not written
"""
import collections
import dataclasses
import typing

from retro2003.layer import same_clubs
from retro2003.layer.career_gaps import FIRST_RETRO_YEAR, MOVED

UNKNOWN = 255
Row = dict[str, typing.Any]
Season = tuple[int, int, int | None, int | None]               # (year, club, games, goals)
Key = tuple[int, int]


@dataclasses.dataclass
class Voice:
    """A source's rows of the player."""
    rows: list[Row]
    recent: bool                                                # FM13: worked on after the two others, which share most of their errors
    years: dict[int, set[int]] = dataclasses.field(default_factory=lambda: collections.defaultdict(set))
    at: dict[Key, list[Row]] = dataclasses.field(default_factory=lambda: collections.defaultdict(list))

    def __post_init__(self) -> None:
        for r in self.rows:
            self.years[r["year"]].add(r["Ttea"])
            self.at[r["year"], r["Ttea"]].append(r)

    def one(self, key: Key) -> tuple[int, int] | None:
        """The numbers of a season with one row, both known."""
        rows = self.at.get(key, ())
        return (rows[0]["apps"], rows[0]["goals"]) if len(rows) == 1 and UNKNOWN not in (rows[0]["apps"], rows[0]["goals"]) else None


def _before(rows: typing.Iterable[Row]) -> list[Row]:
    return [r for r in rows if 1900 < r["year"] < FIRST_RETRO_YEAR]


def _unknown_as_such(rows: list[Row]) -> list[Row]:
    """CM 03/04 has 0 games where FM 2008 and FM13 say unknown, also with goals (Denmark 1475704061346612307: 0 games, 17 goals)."""
    return [{**r, "apps": UNKNOWN, "goals": r["goals"] or UNKNOWN} if r["apps"] == 0 else r for r in rows]


def voices(own: list[Season], fm13: list[Row], fm08: list[Row], cm0304: list[Row]) -> list[Voice]:
    """The sources heard for this player."""
    ours, played = collections.defaultdict(set), {x[:2] for x in own if x[2] not in (None, UNKNOWN)}
    for year, club, *_ in own:
        ours[year].add(club)
    res = []
    for rows, recent in ((_before(fm13), True), (_before(fm08), False), (_unknown_as_such(_before(cm0304)), False)):
        v = Voice(rows, recent)
        common = ours.keys() & v.years.keys()
        known = any((r["year"], r["Ttea"]) in played and r["apps"] != UNKNOWN for r in rows)
        if rows and (not own or known and 2 * sum(bool(ours[y] & v.years[y]) for y in common) > len(common)):
            res.append(v)
    return res


def _twice(season: Season, own: typing.Iterable[Season], heard: list[Voice]) -> bool:
    """The season stands in the file in the year before or after, and no source has it in both."""
    year, club, games, goals = season
    return (games or 0) >= MOVED and any((y, club, games, goals) in own and not any(
        all((games, goals) in [(r["apps"], r["goals"]) for r in v.at.get((z, club), ())] for z in (year, y)) for v in heard) for y in (year - 1, year + 1))


def right_numbers(own: list[Season], heard: list[Voice]) -> list[tuple[Season, tuple[int, int]]]:
    """[(row of the file, its right games and goals)]."""
    rows, res = collections.Counter(x[:2] for x in own), []
    for x in own:
        year, club, *numbers = x
        said = [(n, v.recent) for v in heard if (n := v.one((year, club)))]
        if rows[year, club] > 1 or x[2] in (None, UNKNOWN) or len(said) < 2:            # no row to tell apart, no number to correct
            continue
        games, n = collections.Counter(s[0] for s, _ in said).most_common(1)[0]
        best = next(s for s, _ in said if s[0] == games)                                    # of two goals, the first source's
        if n < 2 or games == 0 or best == tuple(numbers) or tuple(numbers) in [s for s, _ in said]:
            continue
        neighbour = x[2] >= MOVED and any(v.one((y, club)) == tuple(numbers) for v in heard for y in (year - 1, year + 1))
        if neighbour or any(recent and s[0] == games for s, recent in said):
            res.append((x, best))
    while True:                                                 # a row that stays as it is can hold the same season
        new = dict(res)
        after = [(*x[:2], *new[x]) if x in new else x for x in own]
        kept = [(x, n) for x, n in res if not _twice((*x[:2], *n), after, heard)]
        if len(kept) == len(res):
            return res
        res = kept


def _best(heard: list[Voice], key: Key) -> list[Row]:
    """The rows most sources have for the season, those with known games first."""
    said = [v.at[key] for v in heard if key in v.at]
    numbers = lambda rows: sorted((r["apps"], r["goals"]) for r in rows)
    known = [s for s in said if all(r["apps"] != UNKNOWN for r in s)] or said
    return max(known, key=lambda s: sum(numbers(s) == numbers(o) for o in known))           # equal voices: the first one


def _at_another_club(season: Season, own: typing.Iterable[Season], heard: list[Voice]) -> bool:
    """The file has these numbers at another club in the same year, and no source has both."""
    year, club, games, goals = season
    if games in (None, UNKNOWN) or games < MOVED:
        return False
    there = {x[1] for x in own if x[0] == year and x[1] != club and x[2:] == (games, goals)}
    return any(not any({c, club} <= v.years.get(year, set()) for v in heard) for c in there)


def missing(own: list[Season], heard: list[Voice], clubs: typing.Container[int], given: set[Season]) -> list[Row]:
    """The rows to add. own = the file's, their numbers already right; given = every season of every source, heard or not."""
    ours = collections.defaultdict(set)
    for year, club, *_ in own:
        ours[year].add(club)
    alone = lambda season: (season[2] or 0) >= MOVED and season[2] != UNKNOWN and sum(season[1:] in [(season[1], r["apps"], r["goals"]) for r in v.at.get(
        season[:2], ())] for v in heard) == 1 and any(x[1:] == season[1:] for x in own)     # one source, and the file has it in another year (Lykke, 1994)
    odd = {x[1:] for x in own if (x[2] or 0) >= MOVED and x not in given}
    res = []
    for year in sorted({y for v in heard for y in v.years}):
        there = [v for v in heard if year in v.years]
        votes = collections.Counter(c for v in there for c in v.years[year] if c not in ours.get(year, ()))
        if not votes:
            continue
        if year in ours:
            taken = {c for c, n in votes.items() if n > 1 or any(c in v.years[year] and v.years[year] & ours[year] for v in there)}
        elif max(votes.values()) > 1:
            taken = {c for c, n in votes.items() if n > 1}
        else:
            taken = there[0].years[year]
        for club in sorted(taken):
            rows = _best(heard, (year, club))
            inside = own and year >= min(ours)
            if club not in clubs or inside and all(r["apps"] in (0, UNKNOWN) for r in rows) \
                    or any((club, r["apps"], r["goals"]) in odd or _twice((year, club, r["apps"], r["goals"]), own, heard)
                           or alone((year, club, r["apps"], r["goals"])) or _at_another_club((year, club, r["apps"], r["goals"]), own, heard) for r in rows):
                continue
            res += rows
    return res


def decide(own: list[Season], fm13: list[Row], fm08: list[Row], cm0304: list[Row], clubs: typing.Container[int]) \
        -> tuple[list[tuple[Season, tuple[int, int]]], list[Row]]:
    """(the file's rows with other numbers, the rows to add) of one player."""
    file = [x for x in own if 1900 < x[0] < FIRST_RETRO_YEAR]
    own = [(x[0], same_clubs.one_id(x[1]), *x[2:]) for x in file]
    fm13, fm08, cm0304 = (same_clubs.compared(rows) for rows in (fm13, fm08, cm0304))
    heard = voices(own, fm13, fm08, cm0304)
    numbers = right_numbers(own, heard)
    new = dict(numbers)
    own = [(*x[:2], *new[x]) if x in new else x for x in own]
    given = {(r["year"], r["Ttea"], r["apps"], r["goals"]) for rows in (fm13, fm08, cm0304) for r in rows}
    as_in_file = dict(zip([(x[0], same_clubs.one_id(x[1]), *x[2:]) for x in file], file))
    return [(as_in_file[x], n) for x, n in numbers], [same_clubs.written(r, file, clubs) for r in missing(own, heard, clubs, given)]
