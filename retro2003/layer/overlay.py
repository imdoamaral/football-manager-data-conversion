"""
overlay.py
FM13 and FM 2008 over the retro database (docs/case-studies/2003-04/merge_rules.md), birth dates and future coaches.
"""
import collections
import json
import os
import re

from fmretro import db_profile as DB
from retro2003.layer.id_owners import without_another_s
from retro2003.layer.persons import FM13_SHIFT, save_type
from retro2003.layer.positions import POSITIONS, main_positions, positions_of_2003
from retro2003.layer.records import ADDR_ID, MULT, fourcc, from_template, prop_id, to_fm24

# Birth dates the retro database has wrong and no database corrects: {uid: real date}
BIRTH_DATES = {21874309008622156: (1984, 12, 17),       # Andrew Davies, Middlesbrough: the file has 1979 (Wikipedia, 11v11; 2026-12-26)
               2988890416334142779: (1976, 8, 18),      # Paraskevas Antzas, Olympiakos: the port has 1975 (CM 03/04, FM 2008)
               2753661804925844969: (1940, 1, 4),        # Aldo Spinelli: the file has 1936 and 1937 (FM13)
               2781125389269245334: (1977, 4, 2),        # Hamilton Júnior, Marítimo: the file has 4 February (FM13, FM 2008, CM 03/04; 2026-12-29)
               3379385621660990587: (1977, 7, 2),        # Christian Steen, Aalesund: the file has 2 January 1880 (FM13, FM 2008, CM 03/04; 2026-12-31)
               1497174697348594882: (1962, 3, 27)}      # Ricardo Annes Guimarães, president of Atlético Mineiro: the port has 1991; date of
                                                        # Banco BMG's public reference form of 2019 (user 2026-12-25)

# created players the port gives no birth date: the game leaves them out (Italy's save, 2026-12-26). CM 03/04's, with the file's club and CA;
# FM13 and FM 2008 have the same dates.
NO_BIRTH_DATE = {435145296409427258: (1976, 6, 9),       # Raúl González (club 1113, CA 98)
                 1419636755105742169: (1976, 3, 29),     # Domenico Cristiano (club 1105, CA 89)
                 934326440162917875: (1975, 4, 4),       # Morris Molinari (club 2229, CA 107)
                 913990371311779561: (1977, 11, 4),      # Dalibor Mitrović (club 400362, CA 120; France, 2026-12-29)
                 3467782984984853905: (1979, 12, 8),     # Laurent Delchié (club 2025, CA 102; France, 2026-12-29)
                 187460373604629965: (1973, 9, 27),      # Nikolaj Rasmussen (club 2159, CA 105; Sweden, 2026-12-29)
                 380688804768024517: (1977, 8, 25),      # Yunus Altun (club 130377, CA 120; Turkey, 2026-12-30)
                 3064674847984090604: (1982, 8, 6)}      # Ben Mangaka Mbemba (club 199, CA 110; Belgium, 2026-12-31)


def birth_dates(out, stats):
    """The dates of BIRTH_DATES, in the file's years (real + 20), in the person's own record."""
    pdob = f'"property" value="{prop_id("Pdob")}"'
    for i, r in enumerate(out):
        if pdob in r[:400]:
            m = re.search(r'"db_unique_id" value="(\d+)"', r)
            if int(m.group(1)) in BIRTH_DATES:
                y, mo, d = BIRTH_DATES[int(m.group(1))]
                out[i] = re.sub(r'<date id="new_value"[^>]*/>', f'<date id="new_value" day="{d}" month="{mo}" year="{y + FM13_SHIFT}" time="0"/>', r)
                stats["birth dates corrected by hand"] += 1
    return out


def missing_birth_dates(out, stats):
    """The dates of NO_BIRTH_DATE, as a new record after the first one of the person."""
    key, left, res = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"'), dict(NO_BIRTH_DATE), []
    pdob = f'"property" value="{prop_id("Pdob")}"'
    template = next(r for r in out if pdob in r[:400])
    for r in out:
        res.append(r)
        m = key.search(r[:300])
        if m and int(m.group(1)) in left:
            y, mo, d = left.pop(int(m.group(1)))
            res.append(from_template(template, int(m.group(1)), ["date", y + FM13_SHIFT, mo, d]))
            stats["birth dates of created players the port gives none"] += 1
    return res


# persons whose positions stay the port's 2003/04 ones - no FM13 / FM 2008 positions (user 2026-12-18): file keys
POSITIONS_FROM_PORT = {
    "1869285690301906018",      # Mancini (Roma): right winger in 2003/04; FM13 made him a striker
}

# positions decided by the user for one player (2026-12-26); the ones not named are 0
POSITIONS_DECIDED = {
    "2387112884815166601": {"Pmls": 20, "Paml": 20, "Pmrs": 18, "Pamr": 18, "Pmce": 14, "Pamc": 14, "Pace": 13},   # Robert Pirès
}


def born_from_1984(k, dob):
    """Whether FM13's injury proneness stays over FM 2008's (user 2026-12-23: Messi 14 in FM 2008, 5 in FM13 and the retro DB).
    k: the person's key in the readers' files; dob: the date of the sources (iso) - a date of BIRTH_DATES, written only at
    the end of the build, goes first (Andrew Davies, 1979 in the file: 14 -> 10; 2026-12-26)."""
    by_hand = BIRTH_DATES.get(int(k) * MULT if int(k) < 2 ** 32 else int(k))
    return (by_hand[0] if by_hand else int((dob or "0")[:4])) >= 1984


def fm08_fill(country, data, stats, out):
    """FM 2008 overlay (merge_rules.md; the game's own database, user 2026-12-24 - before that a 2007/08 retro XML built on
    it, since 2026-12-16): for each 2003/04 person, the field groups FM13 gives no value for (positions / feet / hidden all
    0 or absent, no staff, no moves) take FM 2008's (<country>_fm08.json, fm08_db_reader.py) - only the fields it names;
    FM13's groups are kept as they are. Personality: layer/personality.py. Exception: injury proneness also over FM13's (user 2026-12-18), but for persons born 1984 or later (user
    2026-12-23). Positions of POSITIONS_FROM_PORT: neither source; of POSITIONS_DECIDED: the user's. FM13's give way to
    2003's where FM 2008 supports 2003 (positions_of_2003). FM 2008's
    positions are not taken when no main one (18 or more) is a main one of 2003 (user 2026-12-24: Zé Maria, right back, a
    midfielder there). Players, coaches and directors alike; staff attributes
    still only for 2003/04 non-players (fm13_records)."""
    path = DB.src(f"{country}_fm08.json")
    if not os.path.exists(path):
        print(f"  FM 2008: {path} missing - run python -m retro2003.fm08_db_reader {country}")
        return data
    f08 = json.load(open(path, encoding="utf-8"))
    pid, now = {prop_id(f): f for f in POSITIONS}, collections.defaultdict(dict)
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in pid:
            v = re.search(r'id="new_value" value="(\d+)"', r)
            u = int(m.group(1))
            now[str(u // MULT) if u % MULT == 0 else str(u)][pid[m.group(2)]] = int(v.group(1)) if v else 0
    merged = {k: dict(v) for k, v in data.items()}
    for k in POSITIONS_FROM_PORT:
        if (merged.get(k) or {}).pop("positions", None) is not None:
            stats["positions kept from the port (exception list)"] += 1
    # 2003's positions: the port's file only; the file being built also has values of the saves (Nizzetto, Shishkin)
    port = collections.defaultdict(dict)
    with open(DB.src(f"{country}.xml"), encoding="utf-8") as f:
        for r in f.read().split("\n\t\t</record>"):
            m = key.search(r[:400])
            if m and m.group(2) in pid:
                x, u = re.search(r'id="new_value" value="(\d+)"', r), int(m.group(1))
                port[str(u // MULT) if u % MULT == 0 else str(u)][pid[m.group(2)]] = int(x.group(1)) if x else 0
    kept = {}                        # → <country>_positions_2003.json, for silent_check
    for k, v in merged.items():
        if k in POSITIONS_FROM_PORT or k in POSITIONS_DECIDED or not v.get("positions"):
            continue
        own = positions_of_2003(port.get(k, {}), v["positions"], (f08.get(k) or {}).get("positions") or {})
        if own:
            stats["positions of 2003 over FM13's (FM 2008 supports them)"] += 1
            stats["positions of 2003 over FM13's: secondary ones lowered to 14"] += sum(x != (port[k].get(f) or 0) for f, x in own.items())
            v["positions"] = kept[k] = own
    for k, own in POSITIONS_DECIDED.items():
        if k in now:
            merged.setdefault(k, {})["positions"] = kept[k] = {f: own.get(f, 0) for f in POSITIONS}
            stats["positions decided by the user"] += 1
    with open(DB.src(f"{country}_positions_2003.json"), "w", encoding="utf-8") as f:
        json.dump(kept, f)
    for k, g in f08.items():
        if k in POSITIONS_FROM_PORT:
            g = {x: y for x, y in g.items() if x != "positions"}
        v = merged.setdefault(k, {})
        used = False
        # CM 03/04 has the same date for the same id (user 2026-12-24); also over the file's date of a pair confirmed one by one
        # (Paul Gallagher, Nathan Clarke, England 2026-12-26). First: the injury proneness below depends on it
        if g.get("dob_confirmed") and (not v.get("dob") or v.get("match") == "confirmed"):
            v["dob"] = g["dob"]
        a, b = main_positions(now.get(k, {})), main_positions(g.get("positions") or {})
        if a and b and not a & b and not any((v.get("positions") or {}).values()):
            g = {x: y for x, y in g.items() if x != "positions"}
            stats["FM 2008: positions left at 2003's, no main one in common"] += 1
        pdij = (g.get("hidden") or {}).get("PDij")
        if pdij and (v.get("hidden") or {}).get("PDij") and born_from_1984(k, v.get("dob")):
            stats["FM 2008: injury proneness left at FM13's (born 1984+)"] += v["hidden"]["PDij"] != pdij
            pdij = None
        if pdij and any(x for x in (v.get("hidden") or {}).values() if x) and v["hidden"].get("PDij") != pdij:
            # injury proneness: FM 2008 over FM13 (user 2026-12-18 - FM13 is 2012, veterans' values inflated:
            # Buffon 17 → 10, Nesta 19 → 9); the other hidden attributes stay FM13's
            v["hidden"] = dict(v["hidden"], PDij=pdij)
            stats["FM 2008: injury proneness over FM13"] += 1
        for grp in ("positions", "feet", "hidden", "staff"):
            mine = v.get(grp) or {}
            if g.get(grp) and not any(x for x in mine.values() if x):
                v[grp] = g[grp]
                stats[f"FM 2008: {grp} (persons)"] += 1
                used = True
        if g.get("moves") and not v.get("moves"):
            v["moves"] = g["moves"]
            stats["FM 2008: moves (persons)"] += 1
            used = True
        if g.get("relations") and not any(x["list"] in ("Pfvc", "Pdsc") for x in v.get("relations") or []):
            # favourite / disliked clubs (user 2026-12-24: Marques, Atletico Mineiro)
            v["relations"] = [*(v.get("relations") or []), *g["relations"]]
            stats["FM 2008: favourite / disliked clubs (persons)"] += 1
            used = True
        for f, x in (g.get("body") or {}).items():       # height / weight: FM 2008 over FM13 (user 2026-12-20:
            if x and v.get(f) != x:                       # 2007/08 is closer to 2003/04 than FM13's 2012)
                stats[f"FM 2008: {f} ({'over FM13' if v.get(f) else 'FM13 has none'})"] += 1
                v[f] = x
                used = True
        stats["FM 2008: persons"] += used
    return merged


def of_the_file(data: dict[str, dict], out: list[str], stats: collections.Counter) -> dict[str, dict]:
    """The readers' persons who are in the file being built. The readers take their persons from the BUILT file, so one who left the country
    (Spartak Moscow's Belozorov and Bagui, Spain 2026-12-27) came back with every build: records of a person nobody creates."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"')
    present = {int(m[1]) for r in out if (m := key.search(r[:400]))}
    here = {k: v for k, v in data.items() if (int(k) * MULT if int(k) < 2 ** 32 else int(k)) in present}
    stats["FM13 / FM 2008: persons not in the country's file left out"] += len(data) - len(here)
    return here


def fm13_records(country, out, stats):
    """FM13 late overlay (user 2026-12-13, merge_rules.md): REPLACE fields - positions, feet (personality: layer/personality.py),
    staff attributes and staff CA / PA (non-players in 2003/04: the port's / FM19's game type 1), preferred
    moves ADDED (a true set per FM13 move; FM24's / the port's moves stay),
    hidden attributes (consistency, dirtiness, important matches, injury proneness, versatility) and the birth
    day where FM13 differs on a first name + surname + year match - from <country>_fm13.json
    (fm13_db_reader.py, FM13 database 13.3). The file's records of those properties for the person are dropped,
    one set record with the FM13 value is written (template = any record of the property). Scales: all 1-20
    in the file; FM13 position 0 written as 0 (user 2026-12-15: it shows 0)."""
    path = DB.src(f"{country}_fm13.json")
    if not os.path.exists(path):
        print(f"  FM13: {path} missing - run fm13_db_reader.py {country}")
        return out
    data = of_the_file(fm08_fill(country, json.load(open(path, encoding="utf-8")), stats, out), out, stats)
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    # birth date as the file has it before this pass (the reader matches against the built file, so its
    # own "day differs" flag is empty once a build has applied FM13's dates)
    dob_now, ptyp_last = {}, {}
    # height / weight (user 2026-12-20): FM 2008's (else FM13's) only for persons the file creates and writes
    # no value for - FM19 / FM23 / FM24 values are never replaced
    created, has_body = set(), set()
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in (prop_id("Phes"), prop_id("Pwes")):
            has_body.add((int(m.group(1)), fourcc(m.group(2))))
        elif f'<unsigned id="property" value="{ADDR_ID}"' in r:
            created.add(int(re.findall(r'id="db_unique_id" value="(\d+)"', r)[-1]))
    for r in out:
        if f'"property" value="{prop_id("Ptyp")}"' in r[:400]:
            m = re.search(r'<large id="db_unique_id" value="(\d+)"', r)
            t = re.search(r'<integer id="new_value" value="(\d+)"', r)
            if m and t:
                ptyp_last[int(m.group(1))] = int(t.group(1))
        if f'"property" value="{prop_id("Pdob")}"' in r[:400]:
            m = re.search(r'<large id="db_unique_id" value="(\d+)"', r)
            dm = re.search(r'<date id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', r)
            if m and dm:
                dob_now[int(m.group(1))] = (int(dm.group(3)), int(dm.group(2)), int(dm.group(1)))
    new = {}
    for k, v in data.items():
        u = int(k) * MULT if int(k) < 2 ** 32 else int(k)
        vals = {}
        # 0 written as 0 (user 2026-12-15): position 0 = none, shown 0 in the game (1 showed as 1 in the editor)
        if v.get("positions") and any(v["positions"].values()):
            vals.update(v["positions"])
        if v.get("feet") and any(v["feet"].values()):
            vals.update({f: max(1, x) for f, x in v["feet"].items()})
        if v.get("hidden") and any(v["hidden"].values()):
            vals.update({f: max(1, x) for f, x in v["hidden"].items()})
        if v.get("staff") and save_type(country, int(k)) == 1:      # staff attributes: non-players in 2003/04 only
            if ptyp_last.get(u) == 2:
                # the file makes him a player (its last Ptyp wins in the editor): staff values fail on a pure
                # player (user's import 2026-12-16: Aladino Valoti, staff attributes / CA / PA "Não")
                stats["FM13: staff left out, the file's person type is player"] += 1
            else:
                vals.update(v["staff"])
                stats["FM13: staff (non-players)"] += 1
        for f in v.get("moves") or []:                    # preferred moves: ADD (union) - a true set per move
            vals[f] = True
        if v.get("dob") and u in dob_now:              # matched on name + year: a different day is FM13's fix
            y, mo, d = map(int, v["dob"].split("-"))
            if dob_now[u] != (y + FM13_SHIFT, mo, d):
                vals["Pdob"] = ["date", y + FM13_SHIFT, mo, d]
        if u in created:
            for f in ("Phes", "Pwes"):
                if v.get(f) and (u, f) not in has_body:
                    vals[f] = v[f]
                    stats[f"FM 2008 / FM13: {f} filled (created persons)"] += 1
        if vals:
            new[u] = vals
    names = {f for vals in new.values() for f in vals}
    pid = {prop_id(f): f for f in names}
    tpl, kept = {}, []
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in pid:
            tpl.setdefault(pid[m.group(2)], r)
            if int(m.group(1)) in new and pid[m.group(2)] in new[int(m.group(1))]:
                stats["FM13: replaced record dropped"] += 1
                continue
        kept.append(r)
    # a property with no record in the file: a record of its family (PM* boolean, ND* integer) with the
    # property id swapped
    for f in names - set(tpl):
        fam = next((tpl[g] for g in sorted(tpl) if g[:2] == f[:2]
                    and ('<boolean id="new_value" value="true"' in tpl[g] or f[:2] != "PM")), None)
        if fam:
            tpl[f] = re.sub(r'(<unsigned id="property" value=")\d+', lambda m: m.group(1) + prop_id(f), fam, count=1)
    for u, vals in new.items():
        for f, x in vals.items():
            if f not in tpl:
                stats[f"FM13: no template for {f}"] += 1
                continue
            rec = from_template(tpl[f], u, x)                # templates are final (FM24) records
            if x is True:
                rec = re.sub(r'<boolean id="new_value" value="\w+"', '<boolean id="new_value" value="true"', rec)
                rec = re.sub(r'<boolean id="odvl" value="\w+"', '<boolean id="odvl" value="false"', rec)
            kept.append(rec)
            stats["FM13: values written"] += 1
        stats["FM13: persons"] += 1
    stats["FM13: birth days fixed"] = sum("Pdob" in v for v in new.values())
    # the dates before the fix, for the readers: a wrong pair once wrote its own birth date into the file and was
    # "exact" in the next reading (75 persons, 2026-12-23)
    json.dump({str(u): "%04d-%02d-%02d" % (dob_now[u][0] - FM13_SHIFT, *dob_now[u][1:]) for u, v in new.items() if "Pdob" in v},
              open(DB.src(f"{country}_original_dob.json"), "w", encoding="utf-8"), indent=0)
    kept += fm13_club_relations(country, data, kept, stats)
    return kept


PLAYER_MANAGER = 17
FUTURE_COACH_CUT_2003 = 1973      # real birth year: 30+ in 2003/04 (user 2026-12-15; 2001/02 work: 1971)


def coach_group(v: dict, job24: int | None) -> tuple[str | None, int | None, bool]:
    """(group, job, job from FM24) of a player of 2003/04, as future_coaches describes them; v = his FM13 data, job24 = his job in FM24."""
    from fmretro import person_builder as PB
    job13 = v.get("job") if v.get("job") not in (None, 1) else None
    job = job24 if job13 is None else job13
    if job not in PB.JOB_PREFERENCE and job != PLAYER_MANAGER:
        return None, None, False
    if job not in PB.COACHING_JOBS and job != PLAYER_MANAGER:
        return "C", job, job13 is None
    born = int(v["dob"][:4]) if v.get("dob") else 9999
    staff = born <= FUTURE_COACH_CUT_2003 and "Ncra" in (v.get("staff") or {})     # CA / PA required (user 2026-12-16)
    return "A" if staff else "B", job, job13 is None


def _coach_data(country: str) -> tuple[dict, dict]:
    """FM13's persons and the FM24 jobs of the country, by the person's id as text."""
    p13, jp = DB.src(f"{country}_fm13.json"), DB.src(f"{country}_fm24_jobs.json")
    if not os.path.exists(p13):        # a new country's first build: fm13_db_reader matches against its output
        return {}, {}
    with open(p13, encoding="utf-8") as f:
        data = json.load(f)
    if not os.path.exists(jp):
        return data, {}
    with open(jp, encoding="utf-8") as f:
        return data, {k: j.get("job") for k, j in json.load(f).items()}


def players_who_coach(country: str) -> dict[int, dict]:
    """{uid: FM13's staff attributes} of group A, for silent_check."""
    data, jobs24 = _coach_data(country)
    return {int(k) * MULT if int(k) < 2 ** 32 else int(k): v["staff"] for k, v in data.items()
            if save_type(country, int(k)) == 2 and coach_group(v, jobs24.get(k))[0] == "A"}


def future_coaches(country, out, stats):
    """Future coaches / directors (user 2026-12-15, the 2001/02 rule on FM13 + FM24): persons who are players in
    2003/04 (the port's / FM19's game type 2) with a club job other than player, in FM13 (2012, fm13_db_reader 'job') or,
    when FM13 gives no job (player or none in 2012), in FM24 (2023, fm24_save_relations.py):
      - coaching job and born <= 1973 → group A: player AND non-player (Ptyp 3) with FM13's staff attributes and staff
        CA / PA, + job preference 20 - only when FM13 has the staff CA / PA (user 2026-12-16: Davids had 3 attributes and no
        CA / PA; without it → B). With an FM24 job too since 2026-12-27 (user: Luis Enrique 1123, without a club in 2012, had
        only the preference although FM13 has his 29 staff attributes)
      - coaching job, younger → B: job preference 20 only (Pirlo, Nesta, Gattuso)
      - other job (director, scout, youth director) → C: job preference 20
    and 2003/04 non-players (type 1) with an FM13 job → S: that job's preference 20. Job codes 21 and 5 (unknown;
    Rizzo / Lang, Kallon) left out; 17 (Davids, player-manager at Barnet in 2012) = manager."""
    from fmretro import person_builder as PB
    pref = {**PB.JOB_PREFERENCE, PLAYER_MANAGER: "PPmn"}
    data, jobs24 = _coach_data(country)
    res = []
    for k, v in data.items():
        u = int(k) * MULT if int(k) < 2 ** 32 else int(k)
        t = save_type(country, int(k))
        b = PB.Builder(u)
        if t == 1 and v.get("job") != 1 and v.get("job") in pref:
            b.integer(pref[v["job"]], 20, 0)
            stats["future coaches: S (2003/04 non-player, FM13 job preference)"] += 1
        elif t == 2:
            group, job, from_fm24 = coach_group(v, jobs24.get(k))
            if group == "A":
                b.integer("Ptyp", 3, 2)
                for prop, x in v["staff"].items():
                    b.integer(prop, x, 0)
            if group:
                b.integer(pref[job], 20, 0)
                stats[f"future coaches: group {group}"] += 1
                stats["future coaches: job from FM24 (2023)"] += from_fm24
        res += [to_fm24(r) for r in b.out]
    return res


def fm13_club_relations(country, data, out, stats):
    """FM13 favourite / disliked clubs (Pfvc / Pdsc) ADDED (user 2026-12-15: person relations NOT taken from
    FM13 - they describe 2012: Totti dislikes Cassano and Capello, his 2003 team-mate and coach). A club FM24
    already holds for the person (<country>_fm24_relations.json, fm24_save_relations.py) keeps FM24's row and level
    (the level sets failed in the editor, 2026-12-16); a club the file already adds (port /
    FM19) is left as the file has it; a disliked club that is the person's 2003/04 club is left out."""
    from fmretro import person_builder as PB
    path = DB.src(f"{country}_fm24_relations.json")
    if not os.path.exists(path):
        print(f"  FM13 clubs: {path} missing - run fm24_save_relations.py <FM24 save> {country}")
        return []
    fm24 = without_another_s(country, json.load(open(path, encoding="utf-8")))
    known = {int(c) for c in json.load(open(DB.src("fm24_club_ids.json"), encoding="utf-8"))}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    lists = {prop_id("Pfvc"): "Pfvc", prop_id("Pdsc"): "Pdsc"}
    pcti = prop_id("Pcti")
    in_file, deleted, club = set(), set(), {}
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u = int(m.group(1))
        if m.group(2) in lists:
            for c in re.findall(r'<(?:integer|large) id="Cclu" value="(\d+)"', r):
                c = int(c) // MULT if int(c) >= 2 ** 32 else int(c)
                (deleted if 'lsop" value="2"' in r else in_file).add((u, lists[m.group(2)], c))
        elif m.group(2) == pcti:
            d = re.search(r'<integer id="DBID" value="(\d+)"', r) or re.search(r'<large id="Ttea" value="(\d+)"', r)
            if d:
                club[u] = int(d.group(1)) // MULT if int(d.group(1)) >= 2 ** 32 else int(d.group(1))
    res = []
    for k, v in data.items():
        rows = [x for x in v.get("relations") or [] if x["list"] in ("Pfvc", "Pdsc")]
        if not rows:
            continue
        u = int(k) * MULT if int(k) < 2 ** 32 else int(k)
        have = {(x["list"], x["club"]): x for x in fm24.get(k, []) if (u, x["list"], x["club"]) not in deleted}
        b = PB.Builder(u)
        for x in rows:
            if x["club"] not in known:
                stats["FM13 / FM 2008 clubs: club not in FM24, left out"] += 1
                continue
            if x["list"] == "Pdsc" and club.get(u) == x["club"]:
                stats["FM13 clubs: disliked = own 2003/04 club, left out"] += 1
                continue
            if (u, x["list"], x["club"]) in in_file:
                stats["FM13 clubs: already added by the file, left"] += 1
                continue
            old = have.get((x["list"], x["club"]))
            if old:
                # no level set on FM24's row (user's import 2026-12-16: Sicignano's 5 sets "Não" - the rows read
                # from the FM24 save do not match the database rows exactly); FM24's level stays
                stats["FM13 clubs: club FM24 already holds, FM24's level kept" if old["leve"] != x["leve"]
                      else "FM13 clubs: same as FM24"] += 1
                continue
            b.list_row(x["list"], {"club": x["club"], "leve": x["leve"]}, last=("club",))
            stats[f"FM13 clubs: {x['list']} added"] += 1
        res += [to_fm24(r) for r in b.out]
    return res
