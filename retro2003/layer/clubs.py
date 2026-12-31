"""
clubs.py
Clubs and competitions: divisions, histories, records, finances and kits.
"""
import collections
import json
import os
import re

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.record_ids import new_record_id
from retro2003.layer.persons import file_persons, person_by_name
from retro2003.layer.port import port_file
from retro2003.layer.records import (CLHS_ID, FM24_VERSION, MULT, PROP_RE, UID_RE, clear_record, fourcc, new_random, null_record, port_history_to_fm24,
                                     prop_id, to_fm24)

KIT_LISTS = {str(int.from_bytes(x, "big")) for x in (b"Tko1", b"Tko2")}      # club home / away kit
KIT_COLOURS = ("ksfg", "ksbg", "ksou", "nmcl", "nmoc")
KIT_PARTS = ["1", "2", "3", "4", "5"]
# kits the port creates row by row, written whole too: Gretna's away kit, three colours refused (user's print, 2026-12-30). The other clubs
# with such a chain passed, one of them with a colour set twice as well: they stay. Ankaraspor 130355 (Turkey, 2026-12-30): three failed changes, and
# the only club of the file with such kits
CREATED_KITS = {(5100045, "Tko2"), (130355, "Tko1"), (130355, "Tko2")}


def kit_value(col: str, head: str) -> str | tuple[int, ...]:
    """The new value of a kit edit. A colour is a signed ARGB integer, or a colour element (Greece: 27 of the port's 31 edits, 2026-12-30)."""
    colour = re.search(r'<colour id="value" red="(\d+)" green="(\d+)" blue="(\d+)"', head)
    if colour:
        return tuple(int(x) for x in colour.groups())
    number = re.search(r'<integer id="value" value="(-?\d+)"', head)
    if not number:
        raise ValueError(f"kit edit of {col}: expected an integer or a colour as the new value, found {head[-300:]}")
    return tuple(int(number.group(1)) >> k & 255 for k in (16, 8, 0)) if col in KIT_COLOURS else number.group(1)


def kit_row(record: str) -> dict[str, str | tuple[int, ...] | None]:
    """The whole kit row of an edit's old value."""
    row = {}
    for t, f, a in re.findall(r'<(\w+) id="(\w+)"([^>]*?)/>', record.partition('<record id="olvl">')[2].split("</record>")[0]):
        if f != "id":
            row[f] = tuple(int(x) for x in re.findall(r'(?:red|green|blue)="(\d+)"', a)) if t == "colour" \
                else None if t == "null" else re.search(r'value="(-?\d+)"', a).group(1)
    return row


def rebuild_kits(country, out, stats):
    """Club kits (Tko1 home, Tko2 away): the port edits single cells of FM23's kit rows, FM24's rows differ and
    every edit fails (user's Brazil import 2026-12-22: ~740 failures). Each edit's olvl holds the whole row, so the
    chain of edits gives the final rows: a kit whose five parts are all known, once each, is written whole (clear +
    row list, the form Spain's import accepted); the edits of the others are dropped, FM24's kit stays (user
    2026-12-22). Kits the port clears or adds rows to are left as they are, but for CREATED_KITS."""
    lists = collections.defaultdict(list)
    for n, r in enumerate(out):
        mp = PROP_RE.search(r[:400])
        if mp and mp.group(1) in KIT_LISTS and '<integer id="database_table_type" value="3"/>' in r[:120]:
            lists[int(UID_RE.search(r).group(1)), mp.group(1)].append(n)
    drop, put = set(), {}
    for (u, prop), idx in lists.items():
        created = (u // MULT, fourcc(prop)) in CREATED_KITS
        if not created and any('id="lsop" value="1"' not in out[n] for n in idx):
            continue
        rows = []
        for n in idx:
            head, row = out[n].split('<record id="olvl">', 1)[0], kit_row(out[n])
            if 'id="lsop" value="3"' in head:       # the port clears the list first (Ankaraspor); ours does it too
                rows = []
                continue
            if 'id="lsop" value="0"' in head:       # the blank row: the next edit's old value has it
                continue
            if 'id="lsop" value="4"' in head:       # a copy
                rows.append(row)
                continue
            col = fourcc(re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', head).group(1))
            col = {"ktpr": "kit_part"}.get(col, col)
            assert col in row, col
            v = kit_value(col, head)
            if row in rows:
                rows[rows.index(row)] = {**row, col: v}
            else:
                rows.append({**row, col: v})
        drop.update(idx)
        name = fourcc(prop)
        parts = sorted(x["kit_part"] for x in rows)
        if parts != (sorted(set(parts)) if created else KIT_PARTS):
            stats[f"kits {name}: parts missing or repeated, FM24's kit kept"] += 1
            stats["kits: edits dropped"] += len(idx)
            continue
        cells = []
        for x in sorted(rows, key=lambda x: x["kit_part"]):
            cells.append("\t\t\t\t<record>")
            for f, v in x.items():
                cells.append(f'\t\t\t\t\t<null id="{f}"/>' if v is None else
                             f'\t\t\t\t\t<colour id="{f}" red="{v[0]}" green="{v[1]}" blue="{v[2]}" alpha="255"/>'
                             if isinstance(v, tuple) else f'\t\t\t\t\t<integer id="{f}" value="{v}"/>')
            cells.append("\t\t\t\t</record>")

        def rec(value):
            return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                              f'\t\t\t<large id="db_unique_id" value="{u}"/>',
                              f'\t\t\t<unsigned id="property" value="{prop}"/>', *value,
                              f'\t\t\t<integer id="version" value="{FM24_VERSION}"/>',
                              f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                              '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"])
        put[idx[0]] = [rec(['\t\t\t<record id="new_value">', '\t\t\t\t<unsigned id="id" value="1853322860"/>',
                            '\t\t\t\t<integer id="lsop" value="3"/>', "\t\t\t</record>"]),
                       rec(['\t\t\t<list id="new_value">', *cells, "\t\t\t</list>"])]
        stats[f"kits {name}: written whole"] += 1
    res = []
    for n, r in enumerate(out):
        res.extend(put.get(n, ()))
        if n not in drop:
            res.append(r)
    return res


CDVI_ID = "1130657385"
CNDI_ID = str(int.from_bytes(b"Cndi", "big"))       # next division

C2DV_ID = "1127375990"   # club: division of its B team


def division_records(country, country_xml, stats):
    """Cdvi records that give FM24's tracked divisions the 2003/04 rosters of reference/2003/rosters/<country>.json
    (user 2026-12-08). The state after the port = FM24's division (json "fm24"), then the port's last Cdvi of the
    club; a record is written for every club whose 2003/04 division ("target", null for "dropped") differs from
    it, after the port's records (last record wins). B teams ("fixed": FM24 ignores their Cdvi; their division is the parent's C2dv, "b_team_division") and clubs absent
    from FM24 ("absent_fm24") get none. Returns (records, expected size per division)."""
    rpath = DB.ref("rosters", f"{country}.json")
    try:
        R = json.load(open(rpath, encoding="utf-8"))
    except FileNotFoundError:
        print(f"(no {rpath}: divisions not reconciled)")
        return [], {}
    state = {c: comp for comp, clubs in R["fm24"].items() for c in clubs}
    following = dict(state)          # next division (Cndi): FM24's own is taken as equal to the division
    for r in port_file(country_xml):
        if f'property" value="{CNDI_ID}"' in r[:400] and 'database_table_type" value="3"' in r[:120]:
            m = re.search(r'<record id="new_value">.*?id="competition" value="(\d+)"', r.split('id="odvl"')[0], re.S)
            following[int(UID_RE.search(r).group(1)) & 0xFFFFFFFF] = str(int(m.group(1)) & 0xFFFFFFFF) if m else None
        if f'property" value="{CDVI_ID}"' not in r or 'database_table_type" value="3"' not in r[:120]:
            continue
        c = int(re.search(r'db_unique_id" value="(\d+)"', r).group(1)) & 0xFFFFFFFF
        nv = r.split('id="odvl"')[0]
        m = re.search(r'<record id="new_value">.*?<(?:integer|large) id="competition" value="(\d+)"', nv, re.S)
        state[c] = None if m is None else str(int(m.group(1)) & 0xFFFFFFFF)
    target = {c: comp for comp, clubs in R["target"].items() for c in clubs}
    target.update({c: None for c in R["dropped"]})
    skip = set(R.get("fixed", [])) | set(R.get("absent_fm24", []))

    def comp_xml(tag, comp):
        if comp is None:
            return [f'\t\t\t<null id="{tag}"/>']
        dbid = [f'\t\t\t\t<integer id="DBID" value="{comp}"/>'] if tag == "new_value" else []
        return ['\t\t\t<record id="%s">' % tag, f'\t\t\t\t<large id="competition" value="{int(comp) * MULT}"/>',
                *dbid, '\t\t\t</record>']

    def club_record(eid, prop, new, old):
        return "\n".join([
            "\t\t<record>",
            '\t\t\t<integer id="database_table_type" value="3"/>',
            f'\t\t\t<large id="db_unique_id" value="{eid * MULT}"/>',
            f'\t\t\t<unsigned id="property" value="{prop}"/>',
            *comp_xml("new_value", new),
            f'\t\t\t<integer id="version" value="{FM24_VERSION}"/>',
            f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
            *comp_xml("odvl", old),
            "\t\t</record>"])

    out = []
    for c in sorted(target):
        t, now = target[c], state.get(c)
        if c in skip or t == now:
            continue
        odvl = next((k for k, v in R["fm24"].items() if c in v), None)
        out.append(club_record(c, CDVI_ID, t, odvl))
        stats["divisions: Cdvi to " + ("null (out of Serie D)" if t is None else "a tracked division")] += 1
    # calendar-year countries (Brazil): the port sets the next division with the division; the clubs the json moves
    # and those the port moves without it need it too, or they would leave the 2003 division at the first change
    if R.get("next_division"):
        final = {**state, **target}
        for c in sorted(final):
            if c not in skip and following.get(c) != final[c]:
                odvl = next((k for k, v in R["fm24"].items() if c in v), None)
                out.append(club_record(c, CNDI_ID, final[c], odvl))
                stats["divisions: next division (Cndi) = the division"] += 1
    # B teams: their division is the PARENT club's C2dv (editor export 2026-12-08, Atalanta U23 → Atalanta 1106)
    final_b = {}
    for parent, b in R.get("b_team_division", {}).items():
        parent, t = int(parent), b["target"]
        out.append(club_record(parent, C2DV_ID, t, b["fm24"]))
        final_b[b["team"]] = t
        stats["divisions: B team division (parent C2dv)"] += 1
    final = {**state, **{c: t for c, t in target.items() if c not in skip}, **final_b}
    absent = set(R.get("absent_fm24", []))
    sizes = {k: sum(1 for c, v in final.items() if v == k and c not in absent) for k in R["fm24"]}
    return out, sizes


# club finance lists FM24 fills with 2023 data (user's import 2026-12-12: Milan's debt from 2022 left, Inter's
# installments for Casadei / Onana): cleared for every club of the country's divisions (FM24 and 2003/04 sides)
# the five finance lists the editor clears on Inter (sample italy_fm24_finances_contract_role.xml):
# Coin other income, Cdbt debts, Csoc / Camc (sell-on / sale clauses), Cmti installments (Inter keeps
# Casadei / Onana after the port's Csoc + Camc clears: Cmti is the one the port does not clear there)
# + Cbbl sell-on clauses (sample italy_roma_finances_numbers_records.xml: Roma, Tammy Abraham)
FINANCE_CLEAR = {x: str(int.from_bytes(x.encode(), "big")) for x in ("Coin", "Cdbt", "Csoc", "Camc", "Cmti", "Cbbl")}


def roster_clubs(country):
    try:
        ros = json.load(open(DB.ref("rosters", f"{country}.json"), encoding="utf-8"))
    except FileNotFoundError:
        return set()
    clubs = {int(c) for side in ("fm24", "target") for cl in ros[side].values() for c in cl}
    return clubs - set(ros.get("absent_fm24", []))


def club_nulls(country, out, stats):
    """Captain and vice-captain (Tcap / Tvcp: the port nulls them for some clubs only - Roma kept Pellegrini /
    Mancini) nulled for every roster club the port does not set them for; the game picks them at the start.
    Club records whose NAME the port blanks (C??n = "") also lose their player (C??p): the port leaves FM24's
    player there (Roma's transfer record: Alisson; 66 records)."""
    clubs = roster_clubs(country)
    seen, blank = set(), set()
    for r in out:
        m = re.search(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                      r'<unsigned id="property" value="(\d+)"', r[:400])
        if not m:
            continue
        u, name = int(m.group(1)), int(m.group(2)).to_bytes(4, "big").decode("latin1")
        seen.add((u, name))
        # record families only: Csxn is the six-letter name (user's Brazil import: Csxp, 14 clubs with a failure)
        if name[:3] in RECORD_FIELDS and name[3] == "n" and '<string id="new_value" value=""/>' in r:
            blank.add((u, name[:3]))
    cap = {}
    cp = os.path.join(DB.REF_DIR, f"captains_{country}.json")
    if os.path.exists(cp):           # 2003/04 captains researched (user 2026-12-12)
        names, first = file_persons(out)
        for c, v in json.load(open(cp, encoding="utf-8")).items():
            if c.startswith("_"):
                continue
            for name, key in (("Tcap", "captain"), ("Tvcp", "vice")):
                if key in v:
                    u = person_by_name(names, first, v[key], int(c))
                    if u is None:
                        print(f"  captain not in the file: {c} {v[key]}")
                    else:
                        cap[(int(c), name)] = u
    new = []
    for c in sorted(clubs):
        for name in ("Tcap", "Tvcp"):
            if (c, name) in cap:
                u = cap[(c, name)]
                new.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                    f'\t\t\t<large id="db_unique_id" value="{c * MULT}"/>',
                    f'\t\t\t<unsigned id="property" value="{int.from_bytes(name.encode(), "big")}"/>',
                    '\t\t\t<record id="new_value">', f'\t\t\t\t<large id="Pers" value="{u}"/>',
                    f'\t\t\t\t<integer id="DBID" value="{u & 0xFFFFFFFF}"/>', "\t\t\t</record>",
                    '\t\t\t<integer id="version" value="3569"/>',
                    f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"]))
                stats[f"club {name} set (2003/04, researched)"] += 1
            elif (c * MULT, name) not in seen:
                new.append(null_record(c * MULT, int.from_bytes(name.encode(), "big")))
                stats[f"club {name} nulled"] += 1
    for u, g in sorted(blank):
        if (u, g + "p") not in seen:
            new.append(null_record(u, int.from_bytes((g + "p").encode(), "big")))
            stats["club record: player nulled where the port blanks the name"] += 1
    return new


# fields of each club record family (FM23 port's records): n name (""), integers set to 0, the rest null
RECORD_FIELDS = {"CMA": "npa", "CMG": "npg", "CMO": "npg", "CHG": "npgc", "CGL": "npgcod", "CGM": "npgcod",
                 "CHF": "npfsd", "CHR": "npfbd", "COP": "npcomd", "COS": "npcomd", "CYP": "npcomd",
                 "CYS": "npcomd", "CFG": "npsomd", "CMC": "npsd",
                 "CWR": "gse", "CLR": "gse", "CWL": "gse", "CWW": "gse", "CWC": "gse", "CWS": "gse",
                 "CBW": "ofadc", "CBD": "ofadc", "CHS": "ofadc", "CHL": "ofadc", "CHA": "aodc", "CLA": "aodc",
                 "CAA": "ad"}
RECORD_INTS = {"CMA": "a", "CMG": "g", "CMO": "g", "CHG": "g", "CGL": "g", "CGM": "g", "CHF": "f", "CHR": "f",
               "CFG": "s", "CMC": "s", "CWR": "g", "CLR": "g", "CWL": "g", "CWW": "g", "CWC": "g", "CWS": "g"}


def club_record_nulls(country, out, stats):
    """Club records of FM24 dated from the retro season on (fm24_club_records.py → <country>_fm24_club_records
    .json: Roma Dzeko 2016/17, De Sanctis 2013/14, Totti 2009...) blanked, unless the port writes that record."""
    path = DB.src(f"{country}_fm24_club_records.json")
    if not os.path.exists(path):
        return []
    touched = set()
    for r in out:
        m = re.search(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                      r'<unsigned id="property" value="(\d+)"', r[:400])
        if m:
            touched.add((int(m.group(1)), int(m.group(2)).to_bytes(4, "big").decode("latin1")[:3]))
    new, done = [], set()
    for e in json.load(open(path, encoding="utf-8")):
        u, fam = e["club"] * MULT, e["family"]
        if (u, fam) in touched or (u, fam) in done:
            stats["club record: kept, the port writes it"] += (u, fam) in touched
            continue
        done.add((u, fam))
        for f in RECORD_FIELDS[fam]:
            prop = int.from_bytes((fam + f).encode(), "big")
            if f == "n":
                rec = null_record(u, prop).replace('<null id="new_value"/>', '<string id="new_value" value=""/>')
            elif f in RECORD_INTS.get(fam, ""):
                rec = null_record(u, prop).replace('<null id="new_value"/>', '<integer id="new_value" value="0"/>')
            else:
                rec = null_record(u, prop)
            new.append(rec)
        stats[f"club record {fam} blanked (FM24, dated from the retro season on)"] += 1
    return new


def clear_finance_lists(country, out, stats):
    clubs = roster_clubs(country)
    have = set()
    for r in out:
        m = re.search(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                      r'<unsigned id="property" value="(\d+)"', r[:400])
        # a list the port already clears, or keeps / edits a row of (lsop 0/1: Coin of 3 clubs), is left as is
        if m and 'lsop" value="2"' not in r:
            have.add((int(m.group(1)), m.group(2)))
    new = []
    for c in sorted(clubs):
        for name, prop in FINANCE_CLEAR.items():
            if (c * MULT, prop) in have:
                continue
            new.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                                   f'\t\t\t<large id="db_unique_id" value="{c * MULT}"/>',
                                   f'\t\t\t<unsigned id="property" value="{prop}"/>', '\t\t\t<record id="new_value">',
                                   '\t\t\t\t<integer id="lsop" value="3"/>', "\t\t\t</record>",
                                   '\t\t\t<integer id="version" value="3569"/>',
                                   f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                                   "\t\t</record>"]))
            stats[f"club finance list {name} cleared (FM24 2023 rows)"] += 1
    return new


BLANK = {"posi": 255, "play": 255, "wins": 255, "draw": 255, "lost": 255, "poin": 65535, "gfor": 65535, "gaga": 65535}


def club_history_records(country, base, stats):
    """Club league history (Clhs) of the seasons not played yet (year = season end >= 2004): FM24's rows of the
    division clubs and the clubs of the upper competitions, read from FM24's installed database (fm24_club_history.py → <country>_fm24_club_history.json).
    For those clubs the port's deletes of later seasons are kept only where they name an FM24 row (their olvl
    has the row's orde, the save does not); the others are dropped (they name FM19-FM23 rows FM24 lacks) and
    every FM24 row left gets a delete. Returns (port records filtered, new deletes)."""
    path = DB.src(f"{country}_fm24_club_history.json")
    if not os.path.exists(path):
        return base, []
    js = json.load(open(path))
    rebuild = {int(c) * MULT: e["keep"] for c, e in js.items() if "keep" in e}
    want = {int(c) * MULT: {H.row_key(r): r for r in e["delete"]} for c, e in js.items() if "keep" not in e}
    emptied = {int(c) * MULT for c, e in js.items() if e.get("clear")}      # fm24_club_history: every row goes, one the editor refuses
    covered, kept = collections.defaultdict(set), []
    for r in base:
        if f'<unsigned id="property" value="{CLHS_ID}"/>' in r[:400] and int(UID_RE.search(r).group(1)) in rebuild:
            stats["club history: port records of rebuilt clubs dropped"] += 1
            continue
        if f'<unsigned id="property" value="{CLHS_ID}"/>' in r[:400] and 'lsop" value="2"' in r:
            u = int(UID_RE.search(r).group(1))
            if u in emptied:
                continue
            y = re.search(r'id="year" value="(\d+)"', r)
            if y and int(y.group(1)) < DB.SEASON_END_YEAR:
                # the port deletes 5 played seasons (2002/03: Roma 8th, 49 pts - real; user's test 2026-12-10:
                # Roma's history ended in 2002) → kept in FM24
                stats["club history: port deletes of played seasons (2002/03) dropped"] += 1
                continue
            o = r[r.index('<record id="olvl">'):]
            v = {k: int(x) for k, x in re.findall(r'id="(\w+)" value="(-?\d+)"', o)}
            if u in want and v.get("year", 0) >= DB.SEASON_END_YEAR:
                k = tuple(v.get(c) for c in H.ROW_KEY)
                # two rows in one season (Acireale 2009 / 2010): the port's delete failed, ours (orde null) works
                # (user's imports 2026-12-12: orde null Sim, orde 1 / 2 Não) → ours
                two = sum(1 for r2 in want[u].values() if r2["year"] == v.get("year")) > 1
                # the stored row's team count too (Paternò 2010, Pizzighettone 2014: port 16, FM24 15 / 13 -
                # user's import 2026-12-12) - else ours, from FM24's row
                # and its competition (England 2009 / 2018: the port names a competition FM24's row no longer has -
                # Nuneaton, Cambridge City, Rushden, user's import 2026-12-26)
                comp = v.get("competition", 0)
                # and its orde (Argentina 2013: the port 1, FM24 2; ten failed, Rafaela kept the season - user's import 2026-12-28)
                same = (k in want[u] and want[u][k].get("teams") == v.get("maximum_number_teams")
                        and ("orde" not in want[u][k] or want[u][k]["orde"] == v.get("orde"))
                        and want[u][k].get("competition") == (comp // MULT if comp and comp % MULT == 0 else comp))
                if same and k not in covered[u] and not two:
                    covered[u].add(k)
                    stats["club history: port deletes of FM24 rows kept"] += 1
                else:
                    stats["club history: port deletes of rows FM24 lacks dropped"] += 1
                    continue
        kept.append(r)
    # a club whose list the port clears (Cisco Roma 43460739: lsop 3, then our 5 deletes failed - user's import
    # 2026-12-12) needs no deletes
    cleared = {int(UID_RE.search(r).group(1)) for r in kept
               if f'<unsigned id="property" value="{CLHS_ID}"/>' in r[:400] and 'lsop" value="3"' in r}
    new = []
    for u, rows in want.items():
        if u in cleared:
            stats["club history: list cleared by the port, deletes skipped"] += len(rows)
            continue
        if u in emptied:
            stats["club history: list cleared (a row the editor would refuse)"] += 1
            new.append(clear_record(u, CLHS_ID).replace('database_table_type" value="1"', 'database_table_type" value="3"'))
            continue
        for k, row in rows.items():
            if k not in covered[u]:
                rec = port_history_to_fm24(H.delete_record(u // MULT, row))
                # blank columns (database: u8 255 / u16 65535) are null in the stored row (FM23 XML; Castel
                # di Sangro 2021 Eccellenza row, test 2026-12-11: the delete with 255 failed)
                rec = re.sub(r'<integer id="(posi|poin|play|wins|draw|lost|gfor|gaga)" value="(255|65535)"/>',
                             lambda m: f'<null id="{m.group(1)}"/>' if int(m.group(2)) == BLANK[m.group(1)]
                             else m.group(0), rec)
                if row.get("orde"):
                    # the database's own orde (fm24_club_history: u8 before teams); before 2026-12-12 the 2004/05
                    # and 2005/06 rows were sent in both forms, one failing (Reggina / Ancona, user's import)
                    rec = rec.replace('<null id="orde"/>', f'<integer id="orde" value="{row["orde"]}"/>')
                elif "orde" not in row and row["year"] in (2005, 2006):
                    new.append(new_random(rec.replace('<null id="orde"/>', '<integer id="orde" value="1"/>')))
                new.append(rec)
    stats["club history: FM24 rows deleted (FM24 database)"] = len(new)
    for u, rows in rebuild.items():
        new += [port_history_to_fm24(r) for r in H.build_records(u // MULT, rows)]
        stats["club history: cleared and rebuilt (played seasons of the club FM24 keeps them under)"] += 1
    return kept, new


def comp_history_records(country, stats):
    """Competition history (chst): deletes of the FM24 rows after the 2002/03 season, read from its installed
    database (retro2003.fm24_comp_history → output/2003/src/<country>_save_comp_history.json). The port's own
    deletes are FM19 rows (chsy = chey = year, chtf 0) and miss FM24's (season start = year - 1, chtf 4):
    Juventus 2004/05, 2011/12, 2014/15, 2015/16 and Napoli 2022/23 survived the Italy import (2026-12-08).
    Returns (records, competition uids whose port deletes are replaced, rows left to the user)."""
    path = DB.src(f"{country}_save_comp_history.json")
    if not os.path.exists(path):
        return [], set(), []
    out, comps, manual = [], set(), []
    data = json.load(open(path, encoding="utf-8"))
    # FM24 save rows of competitions the port's history never touches (Spain: Primera / Segunda Federacion)
    more = DB.ref("comp_history", f"{country}_save_rows.json")
    if os.path.exists(more):
        data.update(json.load(open(more, encoding="utf-8")))
    for c, e in data.items():
        comps.add(int(c) * MULT)
        # kept: seasons that started before the game's (2003/04 → season start 2003). FM24's year = season END
        # (Serie A 2004 = Milan, 2003/04) and the Supercoppa's season starts with the August match (2003 row,
        # chsy 2003, played after the game starts) → the season start chsy decides (user 2026-12-10: Serie A
        # showed a 2004 champion)
        first = DB.SEASON_END_YEAR - 1
        for r in e["delete"]:
            if r["chsy"] < first:
                continue
            rec = H.chst_delete_record(int(c), r)
            rec = re.sub(r'<integer id="(stad|stgn)" value="(\d+)"/>',
                         lambda m: f'<large id="{m.group(1)}" value="{int(m.group(2)) * MULT}"/>', rec)
            out.append(to_fm24(rec))
            stats["competition history: FM24 rows deleted"] += 1
        manual += [(int(c), r) for r in e["manual"] if r["chsy"] >= first]
    # the latest season (2022/23), absent from the save: the user's editor export (FM24 default database, the
    # rows deleted in the editor - exact FM24 rows: Serie B's play-off winner plwn, cup final venue and date)
    ed = DB.ref("comp_history", f"{country}_2022-23.xml")
    if os.path.exists(ed):
        done = {int(UID_RE.search(rec).group(1)) // MULT for rec in H.records(ed)}
        # a row rebuilt from the league history gives way to the editor's (Primera Division: the same row twice)
        out = [r for r in out if not (int(UID_RE.search(r).group(1)) // MULT in done
                                      and '<integer id="year" value="2023"/>' in r)]
        for rec in H.records(ed):
            out.append(re.sub(r'(<integer id="db_random_id" value=")\d+', lambda m: m.group(1) + str(
                new_record_id()), rec.rstrip("\n")))
            stats["competition history: FM24 rows deleted (editor export, 2022/23)"] += 1
        manual = [(c, r) for c, r in manual if not (c in done and r["year"] == 2023)]
    return out, comps, manual


def extinct_records(country: str, stats: dict[str, int]) -> list[str]:
    """Cext of the rosters json: "extinct" = clubs that did not exist in 2003/04; "revived" = clubs of the season's divisions extinct in FM24
    but not in FM23, for which the port has no record (Sète 2008, Poissy 2041; France, 2026-12-28)."""
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        roster = json.load(f)
    out = []
    for key, extinct in (("extinct", "true"), ("revived", "false")):
        for c in roster.get(key) or []:
            out.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                                  f'\t\t\t<large id="db_unique_id" value="{c * MULT}"/>',
                                  f'\t\t\t<unsigned id="property" value="{prop_id("Cext")}"/>',
                                  f'\t\t\t<boolean id="new_value" value="{extinct}"/>', '\t\t\t<integer id="version" value="3569"/>',
                                  f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                                  f'\t\t\t<boolean id="odvl" value="{"false" if extinct == "true" else "true"}"/>',
                                  '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"]))
            stats[f"clubs made {'extinct' if extinct == 'true' else 'not extinct'} (rosters json)"] += 1
    return out


def drop_extinct_roster_clubs(country: str, out: list[str], stats: dict[str, int]) -> list[str]:
    """A club of the rosters' divisions is not extinct, whatever the port marks (Bury; user 2026-12-26). Where the port takes the mark
    back itself (Málaga B, Lugo) both records stay: the mark removes the club's affiliations and the port then writes them again, and
    without it those edits fail (Málaga 2, Málaga B 1; user's import 2026-12-27)."""
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        roster = json.load(f)
    clubs = {int(c) * MULT for l in roster["target"].values() for c in l} - {c * MULT for c in roster.get("extinct") or []}
    marks = [(n, int(UID_RE.search(r).group(1)), '<boolean id="new_value" value="true"/>' in r)
             for n, r in enumerate(out) if f'property" value="{prop_id("Cext")}"' in r[:400]]
    last = {club: extinct for _, club, extinct in marks}
    drop = {n for n, club, extinct in marks if extinct and last[club] and club in clubs}
    res = []
    for n, r in enumerate(out):
        if n in drop:
            stats["clubs of the divisions marked extinct: record dropped"] += 1
            continue
        res.append(r)
    return res
