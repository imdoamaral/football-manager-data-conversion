"""
port_base.py
The first half of the build: what the port's file has, and what the layer writes over it from the FM19 database (fields, wages, careers,
achievements). Each function adds its records to `out`, in the order of retro2003/fm24_layer.py's main.
"""
import collections
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.person_builder import Builder
from retro2003.layer.records import (MULT, PACL_ID, PLHS_ID, PROP_RE, RID_RE, UID_RE, clear_record, dele_record, fourcc, from_template,
                                     new_random, olvl_block, prop_id, set_uid, shift_new_value_date, to_fm24)
from retro2003.layer.careers import history_rows, installed_clubs
from retro2003.layer.port import port_file
from retro2003.layer.identity import FM23_TO_FM24_YEARS
from retro2003.layer.person_lists import ACHIEVEMENTS_REBUILT, fm19_history_block
from retro2003.layer.base_lists import FM19_TO_FM24_YEARS

RECOVER = {"Pwes", "Pcex", "Psnu", "Ppsq", "Piap", "Pigl", "Puia", "Puig",
           "PDcy", "PDdt", "PDim", "PDij", "PDvt", "Pcwg"}
PERSONALITY = {"Pada", "Pamb", "Ploy", "Ppre", "Ppro", "Pspo", "Ptem", "Pcvy"}
PCWG_ID = "1348695911"   # Pcwg, current wage
# FM13's place of a title → FM24's: a relegation is 6 there, 50 here (572 rows of one person, team, competition and year in both; 2026-12-29)
FM13_PLACES = {6: 50}
# (person uid, team, competition) → year of an achievement FM19 holds without one (user 2026-12-22)
ACHIEVEMENT_YEARS = {
    (4200618 * MULT, 796, 150783): 1998,    # Salgado: under-21 title with Spain, year of his team-mates' rows
}                                           # (Casillas's cup final with Porto, after 2003, is dropped)


class Port(typing.NamedTuple):
    """The records of the port's country file the layer asks about."""
    last: dict
    templates: dict
    deleted: set
    port_pacl: set
    port_plhs_del: dict
    dated_olvl: dict


def read_port(country_xml: str) -> Port:
    print("reading the country file...")
    last = {}                         # (uid, prop name) → last record (person scalars)
    templates = {}                    # prop name → a record with a non-null new value (highest version)
    deleted = set()
    port_pacl = set()                 # persons with achievement records in the port (the MadScientist's edits)
    port_plhs_del = collections.defaultdict(set)   # person → (year, team id) of the history rows the port deletes
    dated_olvl = {}                   # db_random_id → (uid, property) of list records with a date in the olvl
    for r in port_file(country_xml):
        if 'id="olvl"' in r and "<date " in r.split('id="olvl"', 1)[1]:
            m = RID_RE.search(r)
            if m:
                dated_olvl[m.group(1)] = (UID_RE.search(r).group(1), PROP_RE.search(r).group(1))
        if f'value="{PACL_ID}"' in r and '<integer id="database_table_type" value="1"/>' in r[:120]:
            port_pacl.add(int(UID_RE.search(r).group(1)))
        if f'value="{PLHS_ID}"' in r and 'lsop" value="2"' in r and '<integer id="database_table_type" value="1"/>' in r[:120]:
            o = r.split('<record id="olvl">', 1)[1]
            y, t = re.search(r'id="year" value="(\d+)"', o), re.search(r'id="Ttea" value="(\d+)"', o)
            port_plhs_del[int(UID_RE.search(r).group(1))].add(
                (int(y.group(1)) if y else None, int(t.group(1)) & 0xFFFFFFFF if t else None))
        if '<integer id="database_table_type" value="1"/>' not in r[:120] or 'id="lsop"' in r:
            continue
        mu = re.search(r'\t\t\t<large id="db_unique_id" value="(\d+)"', r)
        mp = re.search(r'<unsigned id="property" value="(\d+)"', r)
        if not mu or not mp:
            continue
        u, prop = int(mu.group(1)), fourcc(mp.group(1))
        if prop == "DELE":
            if '<boolean id="new_value" value="true"/>' in r:
                deleted.add(u)
            continue
        last[(u, prop)] = r
        if '<null id="new_value"/>' not in r:
            v = int(re.search(r'id="version" value="(\d+)"', r).group(1))
            if prop not in templates or v >= templates[prop][0]:
                templates[prop] = (v, r)
    return Port(last, templates, deleted, port_pacl, port_plhs_del, dated_olvl)


def persons_of_type_5(last: dict, save19: dict, deleted: set, out: list, stats: collections.Counter) -> None:
    # person type 5 (FM19 layer, the MadScientist's way of removing persons: they are type-5 stubs without data
    # in the FM19 save) is refused by FM24 ("Criado" Não - Tomei 7980298, 2026-12-07): written as a delete
    # instead, so all their other changes are dropped like those of the deleted persons
    for (u, prop), r in last.items():
        if prop == "Ptyp" and '<integer id="new_value" value="5"/>' in r and u not in deleted:
            sp = save19.get(str(u // MULT), {}) if u % MULT == 0 else {}
            # a real birth date too: 956682 decoded as "Kishan Raj" with DOB 1900 and three persons' names - a
            # misaligned save record; kept, FM24 refused all 88 changes (user's import 2026-12-14)
            if sp.get("rtype") in (1, 2, 3) and sp.get("Psna") and not str(sp.get("Pdob", "1900")).startswith("1900"):
                stats["person type 5 kept (alive in the FM19 save)"] += 1
                continue
            deleted.add(u)
            out.append(dele_record(u))
            stats["person type 5 → delete"] += 1


def dates_one_year_later(last: dict, deleted: set, out: list, stats: collections.Counter) -> None:
    # 1. dates +1
    for (u, prop), r in last.items():
        if u in deleted or '<date id="new_value"' not in r or 'year="1900"' in r.split('id="new_value"')[1][:60]:
            continue
        out.append(new_random(shift_new_value_date(r, FM23_TO_FM24_YEARS)))
        stats[f"date +{FM23_TO_FM24_YEARS} {prop}"] += 1


def lost_fields(compare: dict, port: Port, out: list, stats: collections.Counter) -> tuple[dict, dict]:
    """→ olvl19, wage19 (see below), read in the same pass of the FM19 XML."""
    templates, deleted, dated_olvl = port.templates, port.deleted, port.dated_olvl
    # 2. lost fields from FM19
    wanted19 = collections.defaultdict(set)       # FM19 uid → props to copy from the FM19 XML
    plan = []
    for u23, c in compare.items():
        u23 = int(u23)
        if u23 in deleted:
            continue
        props = RECOVER | (PERSONALITY if c["kind"] == "created" else set())
        for k, v in c["lost"].items():
            if k in props:
                plan.append((u23, int(c["fm19"]), k, v, k in c["from_xml"]))
                if k in c["from_xml"]:
                    wanted19[int(c["fm19"])].add(k)
    print("reading the FM19 XML...")
    rec19 = {}
    olvl19 = {}                       # (db_random_id, uid, property) → the MadScientist's original olvl (real dates)
    wage19 = {}                       # FM19 uid → the MadScientist's last current wage (Pcwg)
    for r in H.records(DB.VALIDATION_XML):
        if f'property" value="{PCWG_ID}"' in r[:400] and '<integer id="database_table_type" value="1"/>' in r[:120]:
            mw = re.search(r'<integer id="new_value" value="(\d+)"', r)
            if mw:
                wage19[int(UID_RE.search(r).group(1))] = int(mw.group(1))
        m = RID_RE.search(r)
        if m and m.group(1) in dated_olvl and 'id="olvl"' in r and \
                (UID_RE.search(r).group(1), PROP_RE.search(r).group(1)) == dated_olvl[m.group(1)]:
            olvl19[(m.group(1), *dated_olvl[m.group(1)])] = olvl_block(r)
        mu =re.search(r'\t\t\t<large id="db_unique_id" value="(\d+)"', r)
        if not mu or int(mu.group(1)) not in wanted19 or 'id="lsop"' in r:
            continue
        mp = re.search(r'<unsigned id="property" value="(\d+)"', r)
        k = fourcc(mp.group(1)) if mp else None
        if k in wanted19[int(mu.group(1))]:
            rec19[(int(mu.group(1)), k)] = r
    for u23, u19, k, v, in_xml in plan:
        if in_xml and (u19, k) in rec19:
            r = set_uid(new_random(rec19[(u19, k)]), u23)
            out.append(shift_new_value_date(r, FM19_TO_FM24_YEARS))
            stats[f"FM19 xml {k}"] += 1
        elif k in templates:
            if isinstance(v, list):
                v = ["date", v[1] + FM23_TO_FM24_YEARS, v[2], v[3]]   # compare json dates are in FM23 terms
            out.append(from_template(templates[k][1], u23, v))
            stats[f"FM19 save {k}"] += 1
        else:
            stats[f"skipped (no template) {k}"] += 1
    return olvl19, wage19


def fm19_wages(compare: dict, last: dict, deleted: set, wage19: dict, out: list, stats: collections.Counter) -> None:
    # wages: the FM19 original's (user 2026-12-15) - a port layer (version 2961, also 3029 / 3035) raised them x2.5
    # median (Montella 49,500 → 175,000); the port's value stays only where FM19 has none
    u19_of = {int(u23): int(c["fm19"]) for u23, c in compare.items()}
    for (u, prop), r in last.items():
        if prop != "Pcwg" or u in deleted:
            continue
        w19 = wage19.get(u19_of.get(u, u))
        mw = re.search(r'<integer id="new_value" value="(\d+)"', r)
        if w19 and mw and int(mw.group(1)) != w19:
            out.append(re.sub(r'(<integer id="odvl" value=")\d+', rf"\g<1>{mw.group(1)}",
                              from_template(r, u, w19)))
            stats["wage: FM19 original value restored"] += 1


def fm13_history(country: str) -> dict:
    p13 = DB.src(f"{country}_fm13.json")
    return {k: v["history"] for k, v in json.load(open(p13, encoding="utf-8")).items()
                 if v.get("history")} if os.path.exists(p13) else {}


def fm13_rows(v13):
    """FM13's rows before the retro season (its 2003 row holds the 2003/04 season's games: Handanovic 7 apps;
    the FM19 blocks end in 2002)."""
    return [r for r in v13 if r["year"] < DB.SEASON_END_YEAR - 1]


def checked_block(u, block, how, fm13_hist, stats):
    """An FM19 / FM23 block (aligned by anchors, no pointer from the person) checked against FM13's player
    history (pl_hist, the person's own id): when fewer than half of its (season, club) rows before the retro
    season match FM13's in the seasons both have, it is another person's career - Cannavaro had Crespo's
    (River, Parma, Lazio, Inter; user 2026-12-21) - and FM13's rows are written instead."""
    v13 = fm13_hist.get(str(u)) or fm13_hist.get(str(u // MULT))
    if not v13 or not block:
        return block, how
    ref = {(r["year"], r["Ttea"]) for r in v13 if r["year"] < DB.SEASON_END_YEAR - 1}
    best = 0
    for shift in (0, 1, -1):          # FM13 often one season later than FM19 (Handanovic's Domzale 2002 / 2003)
        sref = {(y - shift, t) for y, t in ref}
        years = {y for y, _ in sref}
        mine = {(r["year"], r["Ttea"]) for r in block if r["year"] in years}
        if mine:
            best = max(best, len(mine & sref) / len(mine))
        else:
            best = max(best, 1)
    if best < 0.5:
        stats["history: block contradicted by FM13, FM13 rows written"] += 1
        return fm13_rows(v13), "FM13 (block contradicted)"
    return block, how


def fm19_check_blocks(country: str) -> dict:
    # FM19 blocks the FM23 save contradicts, the port facts supporting the FM23 block (fm23_history.py; Nesta
    # had Chamot's career - a shifted FM19 alignment): the FM23 rows replace them
    pc = DB.src(f"{country}_fm19_check.json")
    return json.load(open(pc, encoding="utf-8")) if os.path.exists(pc) else {}


def fm19_careers(country: str, compare: dict, save19: dict, deleted: set, fm13_hist: dict, out: list, stats: collections.Counter) -> set:
    plhs = prop_id("Plhs")
    fm19_check = fm19_check_blocks(country)
    layer_cleared = set()             # FM23-base persons whose history the layer clears and rebuilds
    for u23, c in compare.items():
        n19, n23 = c["lists"].get("Plhs", [0, 0])
        if not n19 or n23 > 0 or int(u23) in deleted:
            continue
        sp = save19.get(str(int(c["fm19"]) // MULT)) if int(c["fm19"]) % MULT == 0 else None
        hist = (sp or {}).get("history") or []
        if c.get("xml_history"):
            # FM19 base stub revived by the MadScientist: the XML's rows are the whole career; the save's block
            # is another person's (Kaka had Pirlo's career - fm19_lost_fields.stub_history, 2026-12-18)
            hist = c["xml_history"]
            stats["history: FM19 XML career (revived stub)"] += 1
        elif int(u23) % MULT == 0 and str(int(u23) // MULT) in fm19_check:
            hist = fm19_check[str(int(u23) // MULT)]["rows"]
            stats["history: FM19 block replaced by the FM23 block (check)"] += 1
        hist, _ = checked_block(int(u23), hist, "", fm13_hist, stats) if not c.get("xml_history") else (hist, "")
        rows = history_rows(hist, DB.SEASON_END_YEAR)
        if not rows:
            continue
        if c["kind"] == "base":
            layer_cleared.add(int(u23))
            out.append(clear_record(u23, plhs))
            stats["history clear (base person)"] += 1
        b = Builder(int(u23))
        for row, yror in rows:
            b.history_row(row, yror)
        out.extend(to_fm24(x) for x in b.out)
        stats["history persons"] += 1
        stats["history rows"] += len(rows)
    return layer_cleared


def careers_the_port_deletes(country: str, port: Port, layer_cleared: set, fm13_hist: dict, out: list, stats: collections.Counter) -> None:
    plhs = prop_id("Plhs")
    fm19_check = fm19_check_blocks(country)
    port_plhs_del, deleted = port.port_plhs_del, port.deleted
    # FM23-base persons whose history the port edits with row deletes but who get no FM19 rows above (user
    # 2026-12-07, option A): the deletes are the post-2003 career (Italy 9,876 of 9,881 rows >= 2003), and they
    # fail where FM24's row has a join date (FM19 rows have no join / leaving: written as 1900 - Musacco 826261,
    # Roma test: 17 of 20 "Entrada apagada" Não). Cleared instead, all their port history records dropped (the
    # few sets edit rows the clear removes); then their rows before the retro season are written back from the
    # FM19 save when a block is found (fm19_history_block): the block minus the rows the port deletes.
    hb = json.load(open(DB.src("fm19_history_blocks.json"), encoding="utf-8"))
    no_history = {}                   # person id → why no FM19 block (part 2: the FM23 save's pl_hist)
    # part 2 (2026-12-10): blocks of the FM23 day-one save for persons without an FM19 block (fm23_history.py,
    # which reads the no_history list written below - run it after a first fm24_layer run)
    p23 = DB.src(f"{country}_fm23_history.json")
    fm23 = json.load(open(p23, encoding="utf-8")) if os.path.exists(p23) else {}
    for u in sorted(port_plhs_del):
        if u % MULT or u in deleted or u in layer_cleared:
            continue
        layer_cleared.add(u)
        out.append(clear_record(u, plhs))
        stats["history clear (base person, port deletes only)"] += 1
        j, how = fm19_history_block(u // MULT, port_plhs_del[u], hb)
        if j is None:
            stats[f"history clear: no FM19 block ({how})"] += 1
            no_history[u // MULT] = how
            if str(u // MULT) in fm23:
                block, how = fm23[str(u // MULT)]["rows"], "FM23 save"
            else:
                # neither save holds his career (retired in FM19 / FM23's base: Helveg, Kily Gonzalez, Okan -
                # user 2026-12-20): FM13's player history (fm13_db_reader.player_history), FM ids, real years
                v13 = fm13_hist.get(str(u)) or fm13_hist.get(str(u // MULT))
                if not v13:
                    stats["history clear: no FM19 / FM23 / FM13 rows"] += 1
                    continue
                block, how = fm13_rows(v13), "FM13"
        elif how == "same id" and str(u // MULT) in fm19_check:
            block, how = fm19_check[str(u // MULT)]["rows"], "FM23 save, FM19 block contradicted"
        else:
            block = hb["blocks"][j]
        if how != "FM13":
            block, how = checked_block(u, block, how, fm13_hist, stats)
        kept = [r for r in block if (r["year"], r["Ttea"]) not in port_plhs_del[u]]
        rows = history_rows(kept, DB.SEASON_END_YEAR)
        if not rows:
            stats["history clear: block without rows to keep"] += 1
            continue
        b = Builder(u)
        for row, yror in rows:
            b.history_row(row, yror)
        out.extend(to_fm24(x) for x in b.out)
        stats[f"history clear: rows written back ({how})"] += 1
        stats["history clear: rows written back"] += len(rows)
    with open(DB.src(f"{country}_history_missing.json"), "w", encoding="utf-8") as f:
        json.dump(no_history, f, indent=0)


def of_known_clubs(rows: list[dict], clubs: typing.Container[int], stats: collections.Counter) -> list[dict]:
    """The achievements whose team and opponent FM24 has. The editor says yes to the change that names an absent club and stores none; every
    later change of the row fails (André Cunha's debut against the "Unknown Club" 16027118: 4 failures and an empty row, 2026-12-29)."""
    known = [r for r in rows if r["team"] in clubs and (not r.get("otea") or r["otea"] in clubs)]
    if len(known) < len(rows):
        stats["achievements at / against a club FM24 lacks: dropped"] += len(rows) - len(known)
    return known


def known_clubs(country: str) -> set[int]:
    """The clubs of FM24's installed database and those `references.successor_refs` turns into one of them later in the build (Giulianova
    1133, Avellino 1148): their achievements stay."""
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        return set(installed_clubs()) | {int(c) for c in json.load(f).get("successor") or {}}


def achievements(country: str, compare: dict, save19: dict, port: Port, out: list, stats: collections.Counter) -> set:
    port_pacl, deleted = port.port_pacl, port.deleted
    # achievements (user 2026-12-06, option 2): rebuilt up to the season before the retro season from the FM19
    # save (the database WITH the MadScientist's patch: his deletes of later titles already applied)
    #  - FM23-base persons whose achievements the port edits (deletes / clears): Pacl cleared - FM24-only rows
    #    (titles after 2018, rows the deletes miss) go - then the FM19 rows; their port Pacl records dropped
    #  - persons the port created (no FM24 person behind) matched to an FM19 person, without port Pacl: rows
    #    added (Totti 3965281820113271952 = FM19 12230; the port re-created him without achievements)
    #  persons without an FM19 achievement block (none, or not decoded): FM13's rows alone when the port edits the list of a base person
    #  and FM13 has some; else the port's records stay. Paul Lambert (Scotland, 2026-12-30): five of the port's eight deletes failed, and
    #  the merge empties the list; FM13 has twelve titles of his, the Champions League of 1997 among them
    pacl = prop_id("Pacl")
    ach_cleared, clubs = set(), known_clubs(country)
    f13path = DB.src(f"{country}_fm13.json")
    fm13 = json.load(open(f13path, encoding="utf-8")) if os.path.exists(f13path) else {}
    ach_cutoff = f"{DB.SEASON_END_YEAR - 1}-07-01"          # as fm19_save_reader (season before the retro one)
    for u23, c in compare.items():
        u23 = int(u23)
        if u23 in deleted or int(c["fm19"]) % MULT:
            continue
        sp = save19.get(str(int(c["fm19"]) // MULT)) or {}
        rows = list(sp.get("achievements", []))
        # FM13 rows up to the same cutoff ADDED where FM19 lacks the (team, competition, year) (merge_rules:
        # achievements ADD; FM13 pass, user 2026-12-15)
        f13 = fm13.get(str(u23 // MULT) if u23 % MULT == 0 else str(u23), {}).get("achievements") or []
        have, added = {(r["team"], r["comp"], r["year"]) for r in rows}, 0
        for r in f13:
            if r.get("date", f"{r['year']}-01-01") >= ach_cutoff or (r["team"], r["comp"], r["year"]) in have:
                continue
            rows.append({"team": r["team"], "comp": r["comp"], "plac": FM13_PLACES.get(r["plac"], r["plac"]), "year": r["year"]})
            have.add((r["team"], r["comp"], r["year"]))
            added += 1
        if "achievements" not in sp and not (rows and c["kind"] == "base" and u23 in port_pacl):
            stats["achievements: no FM19 block (port records kept)"] += u23 in port_pacl
            continue
        stats["achievements rows added from FM13"] += added
        # rows without a year (FM19: 1900): the editor stores no year, then the competition / team sets that name
        # it fail (user's Spain import 2026-12-22) → the known year, else the row is left out
        for row in [r for r in rows if r["year"] == 1900]:
            year = ACHIEVEMENT_YEARS.get((u23, row["team"], row["comp"]))
            if year:
                row["year"] = year
                stats["achievements without a year: year filled in"] += 1
            else:
                rows.remove(row)
                stats["achievements without a year: dropped"] += 1
        # FM19 and FM13 both credit Real Madrid's Champions League (1301394) to team 1738 = Real Madrid C in FM24
        # (Panucci 1998, user print 2026-12-16) → Real Madrid 1736 (user 2026-12-16)
        for row in rows:
            if row["team"] == 1738 and row["comp"] == 1301394:
                row["team"] = 1736
                stats["achievements: Champions League of Real Madrid C → Real Madrid"] += 1
        rows = of_known_clubs(rows, clubs, stats)
        if c["kind"] == "base":
            if u23 not in port_pacl:
                continue
            ach_cleared.add(u23)
            out.append(clear_record(u23, pacl))
            stats["achievements clear (base person)"] += 1
        elif u23 in port_pacl or not rows:
            continue
        b = Builder(u23)
        for row in rows:
            b.list_row("Pacl", row, last=("comp", "team"))
        # Baiocco 705928 (team 2232, absent in FM24): the team set "passed" with a blank team and every later set
        # of the row failed (olvl names the team) - references last, the team the very last
        out.extend(to_fm24(x) for x in b.out)
        stats[f"achievements persons ({c['kind']})"] += 1
        stats[f"achievements rows ({c['kind']})"] += len(rows)
    for pid, extra in ACHIEVEMENTS_REBUILT.items():
        u = pid * MULT
        if u not in port_pacl or u in deleted or u in ach_cleared:
            continue
        ach_cleared.add(u)
        out.append(clear_record(u, pacl))
        b = Builder(u)
        for row in of_known_clubs([*save19[str(pid)].get("achievements", []), *extra], clubs, stats):
            b.list_row("Pacl", row, last=("comp", "team"))
        out.extend(to_fm24(x) for x in b.out)
        stats["achievements rebuilt by exception"] += 1
    return ach_cleared
