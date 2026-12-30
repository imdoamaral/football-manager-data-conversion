"""
careers.py
Club careers the file lacks or starts late: from CM 03/04 and from FM13 (docs/case-studies/2003-04/merge_rules.md).
"""
import collections
import functools
import json
import os
import re

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.lists import _list_effect
from retro2003.layer.persons import added_players
from retro2003.layer.records import ADDR_ID, MULT, UID_RE, deleted_persons, fourcc, prop_id, to_fm24


def history_rows(rows, season_end_year):
    """FM19 save rows → person_builder rows (seasons up to the retro season; yror 1, 2... when a year has
    several rows, 0 when alone)."""
    rows = [r for r in rows if r["year"] < season_end_year]
    per_year = collections.Counter(r["year"] for r in rows)
    seen, out = collections.Counter(), []
    for r in rows:
        seen[r["year"]] += 1
        comp = r["competition"]
        out.append(({"year": r["year"], "Ttea": r["Ttea"], "competition": -1 if comp in (0xFFFFFFFF, 0) else comp,
                     "apps": r["apps"], "goals": r["goals"], "flag": r["flag"], "cash": -1},
                    seen[r["year"]] if per_year[r["year"]] > 1 else 0))
    return out


def cm0304_careers(country, out, stats):
    """Careers of CM 03/04 (cm0304_history.py) for the persons the file creates whose history is empty (user 2026-12-24: Marques)."""
    path = DB.src(f"{country}_cm0304_history.json")
    if not os.path.exists(path):
        print(f"  CM 03/04 careers: {path} missing - run python -m retro2003.cm0304_history {country}")
        return []
    from fmretro import person_builder as PB
    plhs, created, has = f'"property" value="{prop_id("Plhs")}"', set(), set()
    for r in out:
        if f'<unsigned id="property" value="{ADDR_ID}"' in r:
            created.add(int(re.findall(r'id="db_unique_id" value="(\d+)"', r)[-1]))
        elif plhs in r[:400] and '"Ttea"' in r:
            has.add(int(UID_RE.search(r).group(1)))
    res = []
    for k, v in json.load(open(path, encoding="utf-8")).items():
        u = int(k)
        if u not in created or u in has:
            continue
        b = PB.Builder(u)
        for row, yror in history_rows(v["rows"], DB.SEASON_END_YEAR):
            b.history_row(row, yror)
        res += [to_fm24(r) for r in b.out]
        stats["CM 03/04 careers: persons"] += 1
        stats["CM 03/04 careers: seasons"] += len(v["rows"])
    return res


def fm13_career(rows, club, clubs):
    """FM13's career rows for a player at a club whose history is empty (user 2026-12-26): the seasons before 2003/04; when there is
    none, the rows of 2003 (2003/04) at other clubs, only if FM13 gives 0 games in all of them (Cesc Fàbregas,
    Barcelona). club = the club's id, clubs = the ids FM24 has."""
    first = DB.SEASON_END_YEAR - 1
    before = [r for r in rows if r["year"] < first]
    if not before:
        before = [r for r in rows if r["year"] == first and r["Ttea"] != club]
        before = before if all(r["apps"] == 0 for r in before) else []
    return [r for r in before if r["Ttea"] in clubs]


def fm24_club_ids():
    with open(DB.src("fm24_club_ids.json"), encoding="utf-8") as f:
        return {int(c) for c in json.load(f)}


@functools.cache
def installed_clubs() -> frozenset[int]:
    """Every club and team of FM24's installed database, which the editor opens; fm24_club_ids has only those of a save."""
    from retro2003 import fm24_club_history as C24, fm24_club_relations as FR      # here: they are scripts that import the layer's modules
    tables = C24.server_tables(C24.FM24_DB, ["table_3.dat", "table_24.dat"])
    return frozenset(FR.club_records(tables["table_3.dat"])[1]) | frozenset(C24.index_table(tables["table_24.dat"]).values())


def fm13_histories(country):
    """{uid: FM13's career rows} of the country's persons, the clubs under the id FM24 has them by (rosters json "successor")."""
    path = DB.src(f"{country}_fm13.json")
    if not os.path.exists(path):                   # the first build of a country, which the FM13 reader reads (Argentina, 2026-12-28)
        print(f"  FM13 careers: {path} missing - run python -m retro2003.fm13_db_reader {country}")
        return {}
    with open(path, encoding="utf-8") as f:
        fm13 = {int(k) * MULT if int(k) < 2 ** 32 else int(k): v["history"] for k, v in json.load(f).items() if v.get("history")}
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        successor = {int(a): int(b) for a, b in (json.load(f).get("successor") or {}).items()}
    return {u: [{**r, "Ttea": successor.get(r["Ttea"], r["Ttea"])} for r in rows] for u, rows in fm13.items()}


def empty_careers(country, out):
    """[(uid, FM13's rows)] of the players at a club without a career row in the file whom fm13_career can fill (the build and silent_check)."""
    fm13 = fm13_histories(country)
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    club, able, rows, clubs = {}, set(), collections.Counter(), fm24_club_ids()
    for r in out:
        m = key.search(r[:400])
        if not m or int(m.group(1)) not in fm13:
            continue
        u, prop = int(m.group(1)), fourcc(m.group(2))
        if prop == "Pcti":
            t = re.search(r'id="Ttea" value="(\d+)"', r.split('id="odvl"')[0])
            club[u] = t and int(t.group(1)) & 0xFFFFFFFF
        elif prop == "PCAB":
            able.add(u)
        elif prop == "Plhs":
            if '"lsop" value="3"' in r:
                rows[u] = 0
            elif '"lsop" value="2"' not in r:
                rows[u] += 1
    gone = deleted_persons(out)
    res = [(u, fm13_career(fm13[u], club[u], clubs)) for u in sorted(able) if club.get(u) and not rows[u] and u not in gone]
    # a young player's club of 2003/04 was checked in public sources: another one of FM13 in that season is wrong (Mouyokolo, at Le Mée:
    # FM13 has him at Châteauroux, where he came in 2005; France, 2026-12-29)
    young = {k * MULT for k in added_players(country, ("young_players",))}
    return [(u, career) for u, career in res if career and not (u in young and career[0]["year"] == DB.SEASON_END_YEAR - 1)]


def fm13_careers_of_empty(country, out, stats):
    """The careers of empty_careers, after CM 03/04's. No clear is needed: the rows written here
    keep FM24's own career out of the game (layer.installed_careers). Unknown games and goals stay empty."""
    from fmretro import person_builder as PB
    res = []
    for u, career in empty_careers(country, out):
        b = PB.Builder(u)
        for row, yror in history_rows(career, DB.SEASON_END_YEAR):
            b.history_row(row, yror, blank_unknown=True)
        res += [to_fm24(r) for r in b.out]
        stats["FM13 careers of players without one: persons"] += 1
        stats["FM13 careers of players without one: persons, 2003 row only"] += career[0]["year"] == DB.SEASON_END_YEAR - 1
        stats["FM13 careers of players without one: seasons"] += len(career)
        stats["FM13 careers of players without one: seasons with unknown games"] += sum(r["apps"] == 255 for r in career)
    return res


def _cell_number(cell):
    m = re.search(r"\d+", str(cell)) if cell is not None else None
    return int(m.group(0)) if m else None


PLAYED = 5            # games of a season in the file that a 0 of FM13 does not replace (user 2026-12-26: Kaká 2000, 27 games)


def late_careers(country, out):
    """[(uid, FM13's rows before the file's first season, [(row as in the file, column, FM13's value)])] of the players whose career
    starts later than FM13's (user 2026-12-26; César, Lazio: from 2001, FM13 from 1992). Only when both have a season in common (year
    and club, before 2003/04) with known games. Where the games or goals of such a season differ, FM13, the later game, is right,
    but for a 0 against PLAYED games or more."""
    fm13, clubs = fm13_histories(country), fm24_club_ids()
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    rows, able, unsure = collections.defaultdict(list), set(), set()
    for r in out:
        m = key.search(r[:400])
        if not m or int(m.group(1)) not in fm13:
            continue
        u, prop = int(m.group(1)), fourcc(m.group(2))
        if prop == "PCAB":
            able.add(u)
        elif prop == "Plhs":
            if '"lsop" value="3"' in r:
                rows[u] = []
            elif not _list_effect(rows[u], r, {"clid": "column_id"}):
                unsure.add(u)
    res, gone = [], deleted_persons(out)
    for u in sorted(able - gone):
        early, sets = late_career(rows[u], fm13[u], clubs, u not in unsure)
        if early:
            res.append((u, early, sets))
    return res


def late_career(cells, theirs_all, clubs, told_apart=True):
    """late_careers of one player: (FM13's rows before his first season, [(row, column, value)]). cells = his rows in _row_fields' form,
    told_apart: every operation of his career found its row."""
    last = DB.SEASON_END_YEAR - 1
    own = [(_cell_number(x["year"]), x["column_id"], _cell_number(x["apps"]), _cell_number(x["gols"]), x) for x in cells if x]
    own = [x for x in own if x[0] and 1900 < x[0] < last]
    if not own:
        return [], []
    first = min(x[0] for x in own)
    early = [r for r in theirs_all if 1900 < r["year"] < first and r["Ttea"] in clubs]
    if not early:
        return [], []
    theirs, ours = collections.defaultdict(list), collections.defaultdict(list)
    for r in theirs_all:
        theirs[r["year"], r["Ttea"]].append(r)
    for x in own:
        ours[x[0], x[1]].append(x)
    known = [k for k in ours.keys() & theirs.keys() if not any(255 in (r["apps"], r["goals"]) for r in theirs[k])
             and not any(x[2] in (None, 255) or x[3] in (None, 255) for x in ours[k])]
    if not known:
        return [], []
    sets = []
    for k in sorted(known):
        if len(ours[k]) == len(theirs[k]) == 1 and told_apart:            # two rows of one season and club: not told apart
            (_, _, apps, goals, x), r = ours[k][0], theirs[k][0]
            if r["apps"] == 0 and apps >= PLAYED:                         # FM13 lacks the season, it does not correct it
                continue
            sets += [(x, col, v) for col, old, v in (("apps", apps, r["apps"]), ("gols", goals, r["goals"])) if old != v]
    return early, sets


HISTORY_CELLS = (("year", "integer"), ("yror", "integer"), ("column_id", "Ttea"), ("onln", "boolean"), ("trib", "boolean"), ("ytht", "boolean"),
                 ("apps", "unsigned"), ("gols", "unsigned"), ("cash", "integer"), ("divi", "competition"), ("info", None), ("hsfl", "integer"),
                 ("join", "date"), ("leaving", "date"))


def history_set(uid, row, col, value):
    """The set of a number of a career row the file has: row = its cells in _row_fields' form. None when a cell has no known form."""
    if row.keys() - {c for c, _ in HISTORY_CELLS} or row.get("info") is not None:
        return None
    cells = []
    for c, kind in HISTORY_CELLS:
        if c not in row:
            continue
        v = row[c]
        if v is None:
            cells.append(f'\t\t\t\t\t<null id="{c}"/>')
        elif kind in ("Ttea", "competition"):
            cells += [f'\t\t\t\t\t<record id="{c}">', f'\t\t\t\t\t\t<large id="{kind}" value="{v * MULT if v < 2 ** 32 else v}"/>', '\t\t\t\t\t</record>']
        else:
            cells.append(f'\t\t\t\t\t<{kind} id="{c}" {v}/>')
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>', f'\t\t\t<large id="db_unique_id" value="{uid}"/>',
                      f'\t\t\t<unsigned id="property" value="{prop_id("Plhs")}"/>', '\t\t\t<record id="new_value">',
                      f'\t\t\t\t<unsigned id="id" value="{int.from_bytes(col.encode(), "big")}"/>', f'\t\t\t\t<integer id="value" value="{value}"/>',
                      '\t\t\t\t<integer id="lsop" value="1"/>', '\t\t\t\t<record id="olvl">', *cells, "\t\t\t\t</record>", "\t\t\t</record>",
                      '\t\t\t<integer id="version" value="3569"/>', f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                      "\t\t</record>"])


def fm13_careers_of_late(country, out, stats):
    """The seasons and the numbers of late_careers, after the person's own rows."""
    from fmretro import person_builder as PB
    res, name = [], "FM13 seasons before the file's first one"
    for u, career, sets in late_careers(country, out):
        now = {}
        for row, col, value in sets:
            state = {**row, **now.get(id(row), {})}               # the row as the set before left it
            r = history_set(u, state, col, value)
            if not r:
                stats[f"{name}: numbers not corrected, a row of another form"] += 1
                continue
            res.append(r)
            now.setdefault(id(row), {})[col] = f'value="{value}"'
        b = PB.Builder(u)
        for row, yror in history_rows(career, DB.SEASON_END_YEAR):
            b.history_row(row, yror, blank_unknown=True)
        res += [to_fm24(r) for r in b.out]
        stats[f"{name}: persons"] += 1
        stats[f"{name}: seasons"] += len(career)
        stats[f"{name}: seasons with unknown games"] += sum(r["apps"] == 255 for r in career)
        stats[f"{name}: common seasons with FM13's numbers"] += len({id(row) for row, _, _ in sets})
        stats[f"{name}: persons with such a season"] += bool(sets)
    return res
