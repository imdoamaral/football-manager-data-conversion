"""
career_gaps.py
Seasons the source lacks inside a career, from FM13 and CM 03/04 (docs/case-studies/2003-04/merge_rules.md).
"""
import collections
import json
import os
import re

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from retro2003.layer.careers import fm13_histories, fm24_club_ids, history_rows
from retro2003.layer.lists import replay_history
from retro2003.layer.records import MULT, PLHS_ID, deleted_persons, prop_id, to_fm24

FIRST_RETRO_YEAR = DB.SEASON_END_YEAR - 1         # 2003 = 2003/04: only the seasons before it
UNKNOWN = 255
IN_COMMON = 2           # seasons the file and the source must share, all of them with the same club
MOVED = 3               # games from which the same club, games and goals in another year are the same season
PERSON = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')


def cm0304_histories(country: str) -> dict[int, list[dict]]:
    """{uid: CM 03/04's career rows}, the clubs under the id FM24 has them by (rosters json "successor")."""
    path = DB.src(f"{country}_cm0304_history.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        rows = {int(u): v["rows"] for u, v in json.load(f).items()}
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        successor = {int(a): int(b) for a, b in (json.load(f).get("successor") or {}).items()}
    return {u * MULT if u < 2 ** 32 else u: [{**r, "Ttea": successor.get(r["Ttea"], r["Ttea"])} for r in v] for u, v in rows.items()}


def missing_seasons(own: list[tuple[int, int, int, int]], sources: list[list[dict]], clubs: set[int]) -> list[dict]:
    """The source rows of the seasons a career lacks between its first and its last one. own = its rows (year, club, games, goals);
    sources = the person's rows in each source, the first one wins; clubs = the ids FM24 has. All or nothing (user 2026-12-27, the
    list's group A): every source used must have the same club in every season in common, at least IN_COMMON; no missing season may be
    at a club FM24 lacks, nor stand in the file under a year no source gives it (Seaman's 1996/97, in 1995/96: it would be there twice)."""
    years = collections.defaultdict(set)
    for year, club, _, _ in own:
        years[year].add(club)
    if len(years) < 2:
        return []
    known = {(r["year"], r["Ttea"], r["apps"], r["goals"]) for rows in sources for r in rows}
    odd = {row[1:] for row in own if row[2] >= MOVED and row not in known}
    found = {}
    for rows in sources:
        gaps = [r for r in rows if min(years) < r["year"] < max(years) and r["year"] not in years and r["apps"] not in (0, UNKNOWN)]
        if any((r["Ttea"], r["apps"], r["goals"]) in odd for r in gaps):
            return []
        gaps = [r for r in gaps if r["year"] not in found]
        if not gaps:
            continue
        theirs = collections.defaultdict(set)
        for r in rows:
            theirs[r["year"]].add(r["Ttea"])
        common = years.keys() & theirs.keys()
        if len(common) < IN_COMMON or any(not years[y] & theirs[y] for y in common) or any(r["Ttea"] not in clubs for r in gaps):
            return []
        for r in gaps:
            found.setdefault(r["year"], []).append(r)
    return [r for year in sorted(found) for r in found[year]]


def career_gaps(country: str, out: list[str]) -> dict[int, list[dict]]:
    """{uid: the rows of missing_seasons} of the players of the file (the build and silent_check)."""
    before = lambda rows: [r for r in rows if 1900 < r["year"] < FIRST_RETRO_YEAR]
    sources, clubs = (fm13_histories(country), cm0304_histories(country)), fm24_club_ids()
    careers, players, pcab = collections.defaultdict(list), set(), prop_id("PCAB")
    for r in out:
        m = PERSON.search(r[:400])
        if m and m.group(2) == pcab:
            players.add(int(m.group(1)))
        elif m and m.group(2) == PLHS_ID and any(int(m.group(1)) in s for s in sources):
            careers[int(m.group(1))].append(r)
    res = {}
    for u in sorted((players & careers.keys()) - deleted_persons(out)):
        own = [(int(x["year"]), int(x["clid"]) % 2 ** 32, int(x["apps"] or 0), int(x["gols"] or 0))
               for x in replay_history(careers[u], new_on_blank=True) or [] if x["year"] and x["clid"]]
        rows = missing_seasons([x for x in own if 1900 < x[0] < FIRST_RETRO_YEAR], [before(s.get(u, [])) for s in sources], clubs)
        if rows:
            res[u] = rows
    return res


def fill_career_gaps(country: str, out: list[str], stats: dict[str, int]) -> list[str]:
    """The records of the missing seasons, after the person's own rows. Unknown goals stay empty."""
    res = []
    for u, rows in career_gaps(country, out).items():
        b = Builder(u)
        for row, yror in history_rows(rows, DB.SEASON_END_YEAR):
            b.history_row(row, yror, blank_unknown=True)
        res += [to_fm24(r) for r in b.out]
        stats["seasons missing inside a career: persons"] += 1
        stats["seasons missing inside a career: seasons"] += len({r["year"] for r in rows})
    return res
