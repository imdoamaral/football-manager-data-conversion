"""
one_career.py
One decision per player for the careers, in place of the steps from careers.cm0304_careers to installed_careers.complete_careers (pilot of
Denmark; user, 2026-12-29). All the rows of a player, the file's and each source's, are gathered first; what is missing or wrong is decided in
memory; only the differences from the file's rows are written, once, at the end of the build. The other countries keep the steps.

Stage 1, here: the rules are those of the steps, in their order, so that the records are the same (tests/test_one_career.py; proved on the
files of every country, log 2026-12-29). Stage 2 (career_trust.py), adopted for Denmark, Greece and Scotland, has one criterion in place of theirs. The legends and
favourites of the clubs see only the careers they saw before: for_the_lists.
"""
import collections
import dataclasses
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from retro2003.layer import career_gaps, career_trust, career_years, careers, installed_careers, same_clubs, shifted_years
from retro2003.layer.career_gaps import FIRST_RETRO_YEAR, PERSON
from retro2003.layer.careers import history_rows, history_set
from retro2003.layer.lists import _list_effect, replay_history
from retro2003.layer.persons import added_players
from retro2003.layer.records import ADDR_ID, MULT, PLHS_ID, clear_record, deleted_persons, fourcc, to_fm24

PILOT = {"denmark", "greece", "scotland", "turkey", "russia", "norway", "netherlands", "belgium", "poland", "mexico", "ukraine", "serbia", "finland", "japan", "israel"}   # with the criterion of trust (user, 2026-12-29 to 2027-01-02); the other countries stay as they are
Row = dict[str, typing.Any]
Season = tuple[int, int, int | None, int | None]               # (year, club, games, goals)
UNKNOWN = 255


@dataclasses.dataclass
class Career:
    """A person of the file and his career rows: cells = as the records name them (to change one), seasons = as they end."""
    uid: int
    created: bool = False
    player: bool = False
    club: int | None = None
    named: bool = False                                         # a record of his career names a club
    listed: bool = False                                        # the file touches his career, a lone clear included
    counted: int = 0                                            # records that leave a row, after the last clear
    told_apart: bool = True                                     # every record found its row
    cells: list[Row | None] = dataclasses.field(default_factory=list)
    seasons: list[Season] | None = dataclasses.field(default_factory=list)      # None: a form the replay does not know
    written: list[str] = dataclasses.field(default_factory=list)


@dataclasses.dataclass(frozen=True)
class Sources:
    """The rows of every source, {uid: rows}, and the clubs FM24 has."""
    fm08: dict[int, list[Row]]
    fm13: dict[int, list[Row]]
    cm0304: dict[int, list[Row]]
    cm0304_as_read: dict[int, list[Row]]                        # the clubs under their own ids: what the first step writes
    clubs: typing.Container[int]
    installed_clubs: typing.Container[int]
    young: frozenset[int]
    early: typing.Mapping[int, tuple[list[Row], bool]] = dataclasses.field(default_factory=dict)       # of for_the_lists
    sure_years: frozenset[int] = frozenset()                    # career_years.confirmed


def way(country: str, args: typing.Container[str]) -> tuple[bool, bool]:
    """(decided once per player, by the criterion of trust) of a build of the country."""
    if "--career-steps" in args:
        return False, False
    if "--one-career" in args or "--career-trust" in args:
        return True, "--career-trust" in args
    return country in PILOT, country in PILOT


def sources(country: str) -> Sources:
    path = DB.src(f"{country}_cm0304_history.json")
    raw = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            raw = {int(u): v["rows"] for u, v in json.load(f).items()}
    return Sources(installed_careers.fm08_histories(country), careers.fm13_histories(country), career_gaps.cm0304_histories(country), raw,
                   careers.fm24_club_ids(), careers.installed_clubs(), frozenset(u * MULT for u in added_players(country, ("young_players",))),
                   sure_years=career_years.confirmed(country))


def gather(out: typing.Iterable[str]) -> dict[int, Career]:
    """{uid: career} of the persons of the file, not the deleted ones."""
    people, records = {}, collections.defaultdict(list)
    out = list(out)
    for r in out:
        if f'<unsigned id="property" value="{ADDR_ID}"' in r:
            u = int(re.findall(r'id="db_unique_id" value="(\d+)"', r)[-1])
            people.setdefault(u, Career(u)).created = True
            continue
        m = PERSON.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), fourcc(m.group(2))
        p = people.setdefault(u, Career(u))
        if prop == "PCAB":
            p.player = True
        elif prop == "Pcti":
            t = re.search(r'id="Ttea" value="(\d+)"', r.split('id="odvl"')[0])
            p.club = int(t.group(1)) & 0xFFFFFFFF if t else None
        elif m.group(2) == PLHS_ID:
            records[u].append(r)
    gone = deleted_persons(out)
    for u, history in records.items():
        p = people[u]
        p.listed, p.named = True, any('"Ttea"' in r for r in history)
        for r in history:
            if '"lsop" value="3"' in r:
                p.cells, p.counted = [], 0
                continue
            p.counted += '"lsop" value="2"' not in r
            p.told_apart &= bool(_list_effect(p.cells, r, {"clid": "column_id"}))
        rows, number = replay_history(history, new_on_blank=True), lambda v: None if v is None else int(v)
        p.seasons = None if rows is None else [(int(x["year"]), int(x["clid"]) % 2 ** 32, number(x["apps"]), number(x["gols"]))
                                               for x in rows if x["year"] and x["clid"]]
    return {u: p for u, p in people.items() if u not in gone}


def _add(p: Career, rows: list[Row], blank_unknown: bool = True, after: bool = False) -> None:
    """New rows. after: numbered after the rows the file has in the same year."""
    b, there = Builder(p.uid), collections.Counter(x[0] for x in p.seasons or [])
    for row, yror in history_rows(rows, DB.SEASON_END_YEAR):
        b.history_row(row, there[row["year"]] + max(yror, 1) if after and there[row["year"]] else yror, blank_unknown=blank_unknown)
        number = lambda v: v if v != UNKNOWN else None if blank_unknown else 0
        p.counted += 1
        if p.seasons is not None:
            p.seasons.append((row["year"], row["Ttea"], number(row["apps"]), number(row["goals"])))
    records = [to_fm24(r) for r in b.out]
    for r in records:                                           # all the cells of the new rows: a later rule may change one
        p.told_apart &= bool(_list_effect(p.cells, r, {"clid": "column_id"}))
    p.written += records
    p.listed = p.listed or bool(records)                        # a later rule must not clear them (Denmark, id 7325521991566982)


def _change(p: Career, cell: Row, column: str, value: int) -> bool:
    """One number or year of a row the file has. False: a row of another form, left."""
    record = history_set(p.uid, cell, column, value)
    if not record:
        return False
    p.written.append(record)
    field = ("year", "clid", "apps", "gols").index(column)
    old = (careers._cell_number(cell["year"]), cell["column_id"], careers._cell_number(cell["apps"]), careers._cell_number(cell["gols"]))
    if p.seasons is not None and old in p.seasons:
        n = p.seasons.index(old)
        p.seasons[n] = (*old[:field], value, *old[field + 1:])
    cell[column] = f'value="{value}"'
    return True


def rows_of_empty(p: Career, s: Sources) -> tuple[list[Row], bool] | None:
    """(rows, an unknown number stays blank) for who has none: CM 03/04's for a person the file creates, else FM13's for a player at a club."""
    if p.created and not p.named and p.uid in s.cm0304_as_read:
        return s.cm0304_as_read[p.uid], False
    if p.player and p.club and not p.counted and p.uid in s.fm13:
        rows = careers.fm13_career(s.fm13[p.uid], p.club, s.clubs)
        if rows and not (p.uid in s.young and rows[0]["year"] == FIRST_RETRO_YEAR):
            return rows, True
    return None


def empty_career(p: Career, s: Sources, stats: dict[str, int]) -> None:
    if p.uid in s.early:
        _add(p, *s.early[p.uid])
        stats["one career: empty in the port, filled whole"] += 1


def right_years(p: Career, s: Sources, stats: dict[str, int]) -> None:
    if p.uid not in s.fm08 or not p.told_apart:
        return
    cells = [x for x in p.cells if x and careers._cell_number(x["year"]) and x["column_id"]]
    own = [(careers._cell_number(x["year"]), x["column_id"], careers._cell_number(x["apps"]), careers._cell_number(x["gols"])) for x in cells]
    as_set = lambda rows: {(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in rows}
    moves = shifted_years.year_moves(own, as_set(s.fm08[p.uid]), [as_set(x.get(p.uid, [])) for x in (s.fm13, s.cm0304)])
    moves = [(cells[n], y) for n, y in sorted(moves.items(), key=lambda x: (x[1], x[0]))]
    if not moves or any(history_set(p.uid, cell, "year", y) is None for cell, y in moves):
        return
    for cell, y in moves:
        _change(p, cell, "year", y)
    stats["one career: seasons one year off"] += len(moves)


def years_by_trust(p: Career, s: Sources, stats: dict[str, int]) -> None:
    """Stage 2's right_years: runs of seasons, any two sources (career_years.py)."""
    if not p.player or not p.told_apart:
        return
    value = careers._cell_number
    cells = [x for x in p.cells if x and value(x["year"]) and x["column_id"]]
    own = [(value(x["year"]), same_clubs.one_id(x["column_id"]), value(x["apps"]), value(x["gols"])) for x in cells]
    theirs = [{(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in same_clubs.compared(x.get(p.uid, []))} for x in (s.fm13, s.fm08, s.cm0304)]
    moves = career_years.right_years(own, theirs, p.uid in s.sure_years)
    if any(history_set(p.uid, cells[n], "year", y) is None for n, y in moves.items()):
        return
    # later: from the last one, earlier: from the first one, or a season would stand for a moment beside the one it follows
    for n, y in sorted(moves.items(), key=lambda x: (-x[1] if x[1] > own[x[0]][0] else x[1], x[0])):
        _change(p, cells[n], "year", y)
    stats["one career: seasons one year off"] += len(moves)


def earlier_seasons(p: Career, s: Sources, stats: dict[str, int]) -> None:
    """FM13's before the first one, with its numbers of the seasons in common."""
    if not p.player or p.uid not in s.fm13:
        return
    early, sets = careers.late_career(p.cells, s.fm13[p.uid], s.clubs, p.told_apart)
    for cell, column, value in sets:
        stats["one career: numbers of FM13"] += _change(p, cell, column, value)
    if early:
        _add(p, early)
        stats["one career: seasons before the first one, from FM13"] += len(early)


def seasons_inside(p: Career, s: Sources, stats: dict[str, int]) -> None:
    if not p.player or not p.seasons or not (p.uid in s.fm13 or p.uid in s.cm0304):
        return
    before = lambda rows: [r for r in rows if 1900 < r["year"] < FIRST_RETRO_YEAR]
    own = [(y, c, a or 0, g or 0) for y, c, a, g in p.seasons if 1900 < y < FIRST_RETRO_YEAR]
    rows = career_gaps.missing_seasons(own, [before(x.get(p.uid, [])) for x in (s.fm13, s.cm0304)], s.clubs)
    if rows:
        _add(p, rows)
        stats["one career: seasons inside"] += len(rows)


def seasons_of_fm08(p: Career, s: Sources, stats: dict[str, int]) -> None:
    if not p.player or not p.club or p.seasons is None or p.uid not in s.fm08:
        return
    rows = installed_careers.fm08_seasons(p.seasons, s.fm08[p.uid], s.clubs)
    if rows:
        _complete(p, rows)
        stats["one career: seasons of FM 2008"] += len(rows)


def by_trust(p: Career, s: Sources, stats: dict[str, int]) -> None:
    """Stage 2: numbers and seasons of a player decided at once (career_trust.py). Without a career nor a club: only who has one in CM 03/04
    (Mikkel Beck). For who is no player what the first stage does."""
    if not p.player or p.seasons is None or not p.told_apart:
        empty_career(p, s, stats)
        return
    alone = not p.seasons and not p.club and p.uid not in s.cm0304 and p.uid not in s.early
    fm13, fm08 = ([] if alone else x.get(p.uid, []) for x in (s.fm13, s.fm08))
    numbers, rows = career_trust.decide(p.seasons, fm13, fm08, s.cm0304.get(p.uid, []), s.clubs)
    value = careers._cell_number
    for season, (games, goals) in numbers:
        cell = next(x for x in p.cells if x and (value(x["year"]), x["column_id"], value(x["apps"]), value(x["gols"])) == season)
        for column, old, new in (("apps", season[2], games), ("gols", season[3], goals)):
            if old != new:
                stats["one career: numbers corrected"] += _change(p, cell, column, new)
    stats["one career: persons without a career who have one"] += bool(rows) and not p.seasons
    stats["one career: seasons added"] += len(rows)
    if rows:
        _complete(p, rows)
    elif not p.counted:
        empty_career(p, s, stats)                               # the season 2003/04 at another club (Fàbregas, Barcelona)


def _complete(p: Career, rows: list[Row]) -> None:
    if p.uid % MULT == 0 and not p.listed:                      # else added to the rows FM24 has
        p.written.append(clear_record(p.uid, PLHS_ID))
    _add(p, rows, after=True)


def keep_fm24_out(people: typing.Iterable[Career], s: Sources, stats: dict[str, int]) -> None:
    """A base person without a row: the game would show FM24's own career."""
    empty = {p.uid: p for p in people if p.uid % MULT == 0 and p.seasons is not None and not p.seasons}
    persons = {u: installed_careers.Person(p.player, p.club, p.listed, []) for u, p in empty.items()}
    for u, installed in installed_careers.shown_instead(persons).items():
        rows = installed_careers.own_row(persons[u], installed, s.installed_clubs)
        if rows:
            _complete(empty[u], rows)
            stats["one career: FM24's kept out"] += 1


def for_the_lists(country: str, out: list[str]) -> tuple[list[str], dict[int, tuple[list[Row], bool]]]:
    """(the careers of who has none, for the legends and favourites of the clubs to see: not records of the file; the same as rows, for
    `decide`). Chosen here: a later rule can take the club away, and he would stay without a career (Adauto Neto, Brazil; Ian Woan, England)."""
    s, res, early = sources(country), [], {}
    for p in gather(out).values():
        found = rows_of_empty(p, s)
        if found:
            early[p.uid] = found
            _add(p, *found)
            res += p.written
    return res, early


def decide(country: str, out: list[str], stats: dict[str, int], trust: bool = False,
           early: dict[int, tuple[list[Row], bool]] | None = None) -> list[str]:
    """The records that make every career of the file what it ends as, person by person. trust: the second stage. early: of for_the_lists."""
    people = gather(out)
    s = sources(country)
    s = dataclasses.replace(s, early={u: found for u, p in people.items() if (found := rows_of_empty(p, s))} if early is None else early)
    for p in people.values():
        for rule in (years_by_trust, by_trust) if trust else (empty_career, right_years, earlier_seasons, seasons_inside, seasons_of_fm08):
            rule(p, s, stats)
    keep_fm24_out(people.values(), s, stats)
    stats["one career: persons with a change"] = sum(bool(p.written) for p in people.values())
    return [r for p in people.values() for r in p.written]
