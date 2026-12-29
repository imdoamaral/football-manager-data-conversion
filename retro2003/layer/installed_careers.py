"""
installed_careers.py
The careers the other sources leave empty or short: FM 2008's seasons, and the players in whose place the game would show FM24's own career
(docs/case-studies/2003-04/merge_rules.md).

A save holds career rows only of the persons the file gives rows (pl_hist_dt.cmt; a save of FM24's own database has no such file). For anyone
else the game reads the installed database by the person's id: a career cleared and left empty shows FM24's whole one (Fernandinho 8825061,
Atlético Paranaense: Shakhtar, Manchester City... to 2022; user, 2026-12-29). Created persons have ids the installed database lacks.
"""
import collections
import functools
import io
import json
import os
import re
import struct
import typing

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from retro2003.layer.career_gaps import MOVED
from retro2003.layer.careers import fm24_club_ids, history_rows, installed_clubs
from retro2003.layer.lists import replay_history
from retro2003.layer.records import MULT, PLHS_ID, clear_record, deleted_persons, fourcc, to_fm24

FIRST_RETRO_YEAR = DB.SEASON_END_YEAR - 1         # 2003 = 2003/04
UNKNOWN = 255
PERSON = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
Rows = list[dict]


class Person(typing.NamedTuple):
    player: bool                    # the file gives him a CA
    club: int | None                # of his contract
    listed: bool                    # the file touches his career, a lone clear included
    rows: list[tuple[int, int, int | None, int | None]]      # (year, club, games, goals)


def file_careers(out: typing.Iterable[str]) -> dict[int, Person]:
    """The persons of the file, not the deleted ones, with the career they end with."""
    out = list(out)
    players, club, careers, seen = set(), {}, collections.defaultdict(list), set()
    for r in out:
        m = PERSON.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), fourcc(m.group(2))
        seen.add(u)
        if prop == "PCAB":
            players.add(u)
        elif prop == "Pcti":
            t = re.search(r'id="Ttea" value="(\d+)"', r.split('id="odvl"')[0])
            club[u] = int(t.group(1)) & 0xFFFFFFFF if t else None
        elif m.group(2) == PLHS_ID:
            careers[u].append(r)
    number = lambda v: None if v is None else int(v)
    res = {}
    for u in seen - deleted_persons(out):
        rows = replay_history(careers[u], new_on_blank=True) if u in careers else []
        if rows is not None:                    # None: a form the replay does not know, so nothing is said of him
            res[u] = Person(u in players, club.get(u), u in careers,
                            [(int(x["year"]), int(x["clid"]) % 2 ** 32, number(x["apps"]), number(x["gols"]))
                             for x in rows if x and x["year"] and x["clid"]])
    return res


@functools.cache
def _fm08_history() -> dict[int, Rows]:
    from fmretro.readers import fm08
    return fm08.history(fm08.DEFAULT_DB)


def fm08_histories(country: str) -> dict[int, Rows]:
    """{uid: FM 2008's career rows before 2003/04} of the persons paired with it, the clubs under the id FM24 has them by."""
    path = DB.src(f"{country}_fm08.json")
    if not os.path.exists(path):
        print(f"  FM 2008 careers: {path} missing - run python -m retro2003.fm08_db_reader {country}")
        return {}
    with open(path, encoding="utf-8") as f:
        pairs = {int(k) * MULT if int(k) < 2 ** 32 else int(k): v["fm08_id"] for k, v in json.load(f).items()}
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        successor = {int(a): int(b) for a, b in (json.load(f).get("successor") or {}).items()}
    rows = {u: [{**r, "Ttea": successor.get(r["Ttea"], r["Ttea"]), "competition": -1} for r in _fm08_history().get(i, [])
                if 1900 < r["year"] < FIRST_RETRO_YEAR] for u, i in pairs.items()}
    return {u: v for u, v in rows.items() if v}


def fm08_seasons(own: list[tuple], source: Rows, clubs: typing.Container[int]) -> Rows:
    """FM 2008's seasons before 2003/04 the career lacks; all of them when it has none. With a career, both must have a season in common
    (year and club) with known games, and most seasons in common must be at the same club, else the pair is doubtful (47472273533741, Italy:
    8 of 9 at other clubs). From the first season on only rows with games, in a year the file has no row for, has one of the source's clubs in
    or has only rows without games in (Rafael Scheidt: Celtic 2000, 0 games, lent to Corinthians). Nothing when a season to add stands in the
    file under a year FM 2008 does not give it: it would be there twice (Alexandre 1973117611309434683, 1993 as 1994). No number is changed."""
    own = [x for x in own if 1900 < x[0] < FIRST_RETRO_YEAR]
    if not own:
        return [r for r in source if r["Ttea"] in clubs]
    if not any((r["year"], r["Ttea"]) in {x[:2] for x in own if x[2] not in (None, UNKNOWN)} and r["apps"] != UNKNOWN for r in source):
        return []
    ours, theirs = collections.defaultdict(set), collections.defaultdict(set)
    for year, club, _, _ in own:
        ours[year].add(club)
    for r in source:
        theirs[r["year"]].add(r["Ttea"])
    common = ours.keys() & theirs.keys()
    if 2 * sum(bool(ours[y] & theirs[y]) for y in common) <= len(common):
        return []
    played = {x[0] for x in own if x[2] not in (None, 0, UNKNOWN)}

    def lacks(r: dict) -> bool:
        year = r["year"]
        if year < min(ours):
            return True
        return r["apps"] not in (0, UNKNOWN) and r["Ttea"] not in ours[year] and (year not in played or bool(ours[year] & theirs[year]))
    found = [r for r in source if lacks(r)]
    given = {(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in source}
    odd = {x[1:] for x in own if (x[2] or 0) >= MOVED and x not in given}
    if any((r["Ttea"], r["apps"], r["goals"]) in odd for r in found):
        return []
    return [r for r in found if r["Ttea"] in clubs]


def fm08_careers(country: str, persons: dict[int, Person]) -> dict[int, Rows]:
    """{uid: the rows of fm08_seasons} of the players at a club (the build and silent_check)."""
    source, clubs = fm08_histories(country), fm24_club_ids()
    found = {u: fm08_seasons(persons[u].rows, source[u], clubs) for u in sorted(source.keys() & persons.keys())
             if persons[u].player and persons[u].club}
    return {u: rows for u, rows in found.items() if rows}


@functools.cache
def _installed_files() -> tuple[bytes, bytes, bytes]:
    import zstandard
    from retro2003.fm24_club_history import FM24_DB
    res = []
    for x in ("index", "id", "dt"):
        with open(os.path.join(FM24_DB, f"pl_hist_{x}.dat"), "rb") as f:
            raw = f.read()[8:]
        res.append(raw if raw[:4] != b"\x28\xb5\x2f\xfd" else
                   zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw), read_across_frames=True).read())
    return tuple(res)


def installed_careers(ids: typing.Container[int]) -> dict[int, Rows]:
    """{FM24 id: his career rows in the installed database} (docs/formats/fm24_save.md)."""
    index, span, rows = _installed_files()
    out = collections.defaultdict(list)
    for i, slot in struct.iter_unpack("<II", index[4:4 + (len(index) - 4) // 8 * 8]):
        if i not in ids or slot == 0xFFFFFFFF:
            continue
        first, last = struct.unpack_from("<II", span, slot * 8)
        for o in range(first, min(last, len(rows) - 44) + 1, 44):
            out[i].append({"year": struct.unpack_from("<H", rows, o)[0], "flag": rows[o + 4], "apps": rows[o + 5], "goals": rows[o + 6],
                           "Ttea": struct.unpack_from("<I", rows, o + 11)[0], "competition": -1})
    return out


def shown_instead(persons: dict[int, Person]) -> dict[int, Rows]:
    """{uid: FM24's career} of the base persons without a career row in the file in whose place the game shows seasons from 2003/04 on."""
    empty = {u // MULT for u, p in persons.items() if u % MULT == 0 and not p.rows}
    return {i * MULT: rows for i, rows in installed_careers(empty).items() if any(r["year"] >= FIRST_RETRO_YEAR for r in rows)}


def own_row(person: Person, installed: Rows, clubs: typing.Container[int]) -> Rows:
    """What keeps FM24's career out: its own seasons before 2003/04; without one, the season 2003/04 at the player's club with unknown
    games, which is true and says nothing more."""
    before = [r for r in installed if 1900 < r["year"] < FIRST_RETRO_YEAR and r["Ttea"] in clubs]
    if before or not (person.player and person.club in clubs):
        return before
    return [{"year": FIRST_RETRO_YEAR, "Ttea": person.club, "competition": -1, "apps": UNKNOWN, "goals": UNKNOWN, "flag": 0}]


def _records(u: int, person: Person, rows: Rows) -> list[str]:
    b = Builder(u)
    there = collections.Counter(x[0] for x in person.rows)
    for row, yror in history_rows(rows, DB.SEASON_END_YEAR):
        b.history_row(row, there[row["year"]] + max(yror, 1) if there[row["year"]] else yror, blank_unknown=True)
    clear = [clear_record(u, PLHS_ID)] if u % MULT == 0 and not person.listed else []         # else added to the rows FM24 has
    return clear + [to_fm24(r) for r in b.out]


def complete_careers(country: str, out: list[str], stats: dict[str, int]) -> list[str]:
    """The records, after the person's own rows and the clubs' lists (which do not use them: careers.fm13_careers_of_late)."""
    persons, res = file_careers(out), []
    from_fm08 = fm08_careers(country, persons)
    for u, rows in from_fm08.items():
        res += _records(u, persons[u], rows)
        stats["FM 2008 seasons the file lacks: persons"] += 1
        stats["FM 2008 seasons the file lacks: persons without a career"] += not persons[u].rows
        stats["FM 2008 seasons the file lacks: seasons"] += len(rows)
    clubs = installed_clubs()
    for u, installed in shown_instead({u: p for u, p in persons.items() if u not in from_fm08}).items():
        rows = own_row(persons[u], installed, clubs)
        if not rows:
            stats["FM24's career shown in the game: nothing to write"] += 1
            continue
        res += _records(u, persons[u], rows)
        only = rows[0]["year"] == FIRST_RETRO_YEAR
        stats[f"FM24's career kept out: {'the season 2003/04 at his club' if only else 'its seasons before 2003/04'}"] += 1
    return res
