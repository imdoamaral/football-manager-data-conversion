"""
checks.py
The end of the build: records FM24 refuses, edits by hand, persons of absent clubs and what the merge would not have.
"""
import collections
import json
import os
import re
import sys

from fmretro import db_profile as DB
from retro2003.layer.persons import save_type
from retro2003.layer.records import ADDR_ID, DELE_ID, MULT, PCTI_ID, PLHS_ID, PTYP_ID, UID_RE, clear_record, fourcc, from_template, prop_id

# Amantino Mancini's Venezia loan: FM19 has 2001/02 Serie A, really 2002/03 Serie B (user 2026-12-22); the row is
# number 2 of 2001 (Coritiba number 1) and becomes number 1 of 2002 (Atletico Mineiro number 0)
MANCINI = 1869285690301906018


def mancini_venezia(out, stats):
    res = []
    for r in out:
        if f'db_unique_id" value="{MANCINI}"' in r[:300] and f'property" value="{PLHS_ID}"' in r[:400]:
            new, _, old = r.partition('<record id="olvl">')
            if '<integer id="yror" value="2"/>' in old:
                new = new.replace('<integer id="value" value="2001"/>', '<integer id="value" value="2002"/>')
                new = new.replace(f'value="{32 * MULT}"/>', f'value="{33 * MULT}"/>')
                new = new.replace('<integer id="DBID" value="32"/>', '<integer id="DBID" value="33"/>')
                old = (old.replace('<integer id="yror" value="2"/>', '<integer id="yror" value="1"/>')
                       .replace('<integer id="year" value="2001"/>', '<integer id="year" value="2002"/>')
                       .replace(f'value="{32 * MULT}"/>', f'value="{33 * MULT}"/>'))
                stats["Mancini, Venezia 2001 Serie A → 2002 Serie B: records"] += 1
            elif '<unsigned id="id" value="2037542770"/>' in new and '<integer id="value" value="2"/>' in new:
                new = new.replace('<integer id="value" value="2"/>', '<integer id="value" value="1"/>')
                stats["Mancini, Venezia 2001 Serie A → 2002 Serie B: records"] += 1
            r = new + _ + old
        res.append(r)
    return res


ACHIEVEMENTS_CLEARED = {6701096,      # Reina: two of the port's deletes fail, seven titles after 2003 stay
                        5106363}      # Milner: a row deleted twice and edited after, FM24's titles of 2019-2023 stay

# Presidents / chairmen, managing directors, directors: no signing date, release clause or contract expiry
BOARD_JOBS = {"1", "2", "38"}
BOARD_PERSONS = {43272272, 703173, 7861434}      # Vino, Cellino, Asher Alon (Israel, 2027-01-02): refused, the file writes no job


def empty_db_deleted() -> set[int]:
    """Uids of the base persons the Empty Database deletes."""
    with open(DB.src("empty_db_deleted.json"), encoding="utf-8") as f:
        return {int(x) * MULT for x in json.load(f)}


def refused_records(out, stats):
    """Changes the editor refuses, seen in the user's imports (prints of 2026-12-24 for Spain), last:
      - contract expiry of a person without a club (Ivan de la Pena, Sabatini);
      - emptied signing date of a national-team contract, on a person the file creates (Inaki Saez: the date stays) or, with FM24's
        own id, creates again because the Empty Database deletes him (Nils Johan Semb, Norway, 2026-12-31);
      - squad number of a non-player (Queiroz);
      - language changes the list's own clear undoes further down (Rustu, Thuram);
      - title deletes of ACHIEVEMENTS_CLEARED: one clear of the list instead;
      - signing date, release clause and contract expiry of base persons of the board (Italy, 2026-12-25: Berlusconi,
        Galliani, Braida, Cellino, Giraldi, Ienca, Leonardo, Vino);
      - refused after the merge (France, 2026-12-29), of persons the Empty Database deletes: an emptied contract expiry of who has no club
        (Stassin), a second nation deleted from "P2ni" (Courtois; Margiotta, Dichio): the merge has emptied both. The day-one saves of Italy,
        England and Argentina have none of the nations deleted."""
    gone = empty_db_deleted()
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    props = {prop_id(k): k for k in ("Pcti", "Pcex", "Pnjd", "Psnu", "PElg", "Pacl", "Ptyp", "PCJO", "Pcsd", "Pmfr", "P2ni")}
    club, kind, job, clear, rows = {}, {}, {}, {}, []
    for i, r in enumerate(out):
        m = key.search(r[:400])
        k = props.get(m.group(2)) if m else None
        u = int(m.group(1)) if k else None
        rows.append((k, u))
        if k == "Pcti":
            club[u] = 'id="Ttea"' in r.split('id="odvl"')[0]
        elif k == "Ptyp":
            kind[u] = re.search(r'id="new_value" value="(\d+)"', r).group(1)
        elif k == "PCJO":
            v = re.search(r'id="new_value" value="(\d+)"', r)
            job[u] = v and v.group(1)
        elif k == "PElg" and 'id="lsop" value="3"' in r:
            clear[u] = i
    res, done, nations = [], set(), set()
    for i, (r, (k, u)) in enumerate(zip(out, rows)):
        why = None
        if k == "Pcex" and not club.get(u) and '<date id="new_value"' in r:
            why = "contract expiry without a club"
        elif k == "Pcex" and not club.get(u) and '<null id="new_value"' in r and u in gone:
            why = "contract expiry emptied without a club"
        elif k == "P2ni" and 'id="lsop" value="2"' in r and u in gone:
            why = "second nation deleted, the merge empties the list"
            if u not in nations:                 # a clear passes and still says that the port took a nation out (lost_second_nations)
                nations.add(u)
                res.append(clear_record(u, prop_id("P2ni")))
        elif k == "P2ni":
            nations.add(u)                       # a clear after the port's own add would undo it (Margiotta, Venezuela)
        elif (k in ("Pcex", "Pcsd", "Pmfr") and u % MULT == 0 and kind.get(u) == "1"
              and (job.get(u) in BOARD_JOBS or u // MULT in BOARD_PERSONS)):
            why = "contract date / clause of a board member"
        elif k == "Pcex" and u % MULT and kind.get(u) not in ("2", "3") and job.get(u) in BOARD_JOBS:
            why = "contract date / clause of a board member"       # created persons: Kenyon, Mandaric
        elif k == "Pnjd" and (u % MULT or u in gone) and '<null id="new_value"' in r:
            why = "national-team signing date emptied"
        elif k == "Psnu" and kind.get(u) == "1":
            why = "squad number of a non-player"
        elif k == "PElg" and i < clear.get(u, -1):
            why = "language change before the list's clear"
        elif k == "Pacl" and u % MULT == 0 and u // MULT in ACHIEVEMENTS_CLEARED:
            why = "title deletes replaced by a clear"
            if u not in done:
                done.add(u)
                res.append(clear_record(u, prop_id("Pacl")))
        if why:
            stats[f"refused by the editor, dropped: {why}"] += 1
        else:
            res.append(r)
    return res


def manual_edits(country, out, stats):
    """The user's manual edits in the FM24 editor (editor_edits.py → reference/2003/manual_edits/<country>.csv),
    applied LAST: the user's value wins over the port, FM19 and FM13 (2026-12-16). Replace, as fm13_records: the
    file's records of the property for the person are dropped, one set record with the value is written."""
    import csv
    path = DB.ref("manual_edits", f"{country}.csv")
    if not os.path.exists(path):
        return out
    new = collections.defaultdict(dict)
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if "--no-manual-edits" in sys.argv and ".xml" in row["edited_file"]:
                stats["manual edits: not applied (--no-manual-edits)"] += 1
                continue
            new[int(row["uid"])][row["property"]] = (row["value"], row["type"])
    pid = {prop_id(p): p for vals in new.values() for p in vals}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    tpl, kept, present = {}, [], set()
    for r in out:
        m = key.search(r[:400])
        if m:
            present.add(int(m.group(1)))
            if m.group(2) in pid:
                tpl.setdefault(pid[m.group(2)], r)
                if pid[m.group(2)] in new.get(int(m.group(1)), {}):
                    stats["manual edits: replaced record dropped"] += 1
                    continue
        kept.append(r)
    for u, vals in new.items():
        if u not in present:
            stats["manual edits: person not in the file (skipped)"] += 1
            continue
        for p, (x, typ) in vals.items():
            if p not in tpl:
                stats[f"manual edits: no template for {p}"] += 1
                continue
            if typ == "boolean":
                rec = from_template(tpl[p], u, 0)
                rec = re.sub(r'<boolean id="new_value" value="\w+"', f'<boolean id="new_value" value="{x}"', rec)
                rec = re.sub(r'<boolean id="odvl" value="\w+"', '<boolean id="odvl" value="false"', rec)
            else:
                rec = from_template(tpl[p], u, x)
            kept.append(rec)
            stats["manual edits: values written"] += 1
        stats["manual edits: persons"] += 1
    return kept


CONTRACT_PROPS = {prop_id(x) for x in ("Pcti", "PCJO", "Pcjd", "Pcex", "Pcsd", "Pcwg", "Psnu", "Ppsq", "PCNj", "Pces")}


def roster_clubs(country: str) -> set[int]:
    """The clubs of the rosters json: read from FM24's installed database, which the editor opens. fm24_club_ids.json is a save's list, and a
    save leaves out small clubs that do not play (680 of Germany's 1,663 of the lowest division, LFV Sachsen Leipzig 35105532 among
    them: its 24 players became free agents; 2026-12-28)."""
    path = DB.ref("rosters", f"{country}.json")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        rosters = json.load(f)
    return {int(c) for clubs in rosters["target"].values() for c in clubs} - {int(c) for c in rosters.get("absent_fm24") or []}


def absent_club_persons(out, country):
    """{person uid: club id} of the persons whose last club (Pcti) is a club the FM24 database lacks and the file
    does not create; club ids of FM24 from output/2003/src/fm24_club_ids.json (retro2003.fm24_save_relations).
    None when that json is missing."""
    path = DB.src("fm24_club_ids.json")
    if not os.path.exists(path):
        return None
    fm24 = set(json.load(open(path, encoding="utf-8"))) | roster_clubs(country)
    created = {int(u) & 0xFFFFFFFF for r in out if f'value="{ADDR_ID}"' in r[:400] for u in UID_RE.findall(r)[-1:]}
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    last = {}
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) == PCTI_ID:
            nv = r.split('<record id="new_value">', 1)[-1].split("</record>", 1)[0]
            # the port may give the club as a large alone, without a DBID (Alexandropoulos, Greece's import, 2026-12-30)
            t = re.search(r'<(?:integer|large) id="(?:DBID|Ttea)" value="(\d+)"', nv)
            last[int(m.group(1))] = int(t.group(1)) & 0xFFFFFFFF if t and '<null id="new_value"/>' not in r else None
    return {u: c for u, c in last.items() if c and c not in fm24 and c not in created}


def free_absent_club_persons(country, out, stats):
    """Persons at a club FM24 lacks become free agents (user 2026-12-16: Valenzana 6100166, 17 persons, nobody of
    high potential): their contract records (club, job, dates, wage, squad number...) and the relation rows naming
    that club are dropped - for a created person nothing then gives him a club; Buglio (FM24 base) has none in
    FM24 either."""
    bad = absent_club_persons(out, country)
    if not bad:
        return out
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    rel = {prop_id("Pfvc"), prop_id("Pdsc")}
    res = []
    for r in out:
        m = key.search(r[:400])
        if m and int(m.group(1)) in bad:
            prop = m.group(2)
            club = bad[int(m.group(1))]
            if int(prop) in CONTRACT_PROPS or prop in CONTRACT_PROPS:
                stats["free agents (club absent from FM24): contract records dropped"] += 1
                continue
            if (int(prop) in rel or prop in rel) and re.search(rf'<(?:integer|large) id="(?:DBID|Ttea)" value="{club}"', r):
                stats["free agents (club absent from FM24): relation rows dropped"] += 1
                continue
        res.append(r)
    stats["free agents (club absent from FM24): persons"] = len(bad)
    return res


def club_check(country, out):
    """Persons the file still puts at a club the FM24 database lacks (user 2026-12-16, HIGH PRIORITY manual work:
    the club cell stays empty and the job / contract changes fail). free_absent_club_persons runs first, so the
    list is empty unless a source is missing. Writes output/2003/fm24/<country>_absent_clubs.md."""
    bad = absent_club_persons(out, country)
    if bad is None:
        print("CLUB CHECK - skipped: run retro2003.fm24_save_relations first")
        return
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    names = {}
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in ("1348890209", "1349742177", "1348693601"):
            v = re.search(r'<string id="new_value" value="([^"]*)"', r)
            if v and v.group(1):
                names.setdefault(int(m.group(1)), []).append(v.group(1))
    rows = sorted((c, u) for u, c in bad.items())
    print(f"CLUB CHECK - persons at a club FM24 lacks (pick the club by hand in the editor): {len(rows)}")
    lines = [f"# {country.title()}: persons at a club the FM24 database lacks", "",
             "HIGH PRIORITY, manual (user 2026-12-16): the file cannot set these clubs; in the FM24 editor pick the "
             "person's club (Contrato > Clube) - the job / contract changes fail until then.", "",
             "| Club id (FM23) | Person (file key) | Name |", "|---|---|---|"]
    for c, u in rows:
        k = u // MULT if u % MULT == 0 else u
        lines.append(f"| {c} | {k} | {' '.join(names.get(u, ['?']))} |")
        print(f"    club {c}  {k}  {' '.join(names.get(u, ['?']))}")
    open(DB.out(f"{country}_absent_clubs.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def person_check(country, out):
    """Persons the merge would not have (user 2026-12-15: ~123 created persons missed, then Chiellini / Nedved /
    Ancelotti - absent after the merge). Every person the file changes, not deleted, must
    (1) exist in FM24 under that id (the FM24 save's identity json) or have a creation record (ADDR) before his
        first change;
    (2) when the Empty Database deletes him (the merge re-creates him), carry a person type (Ptyp) as his first
        change - the merge drops a deleted person without one (Ancelotti, Galliani). Persons the port creates get
        their type from the ADDR (dcty).
    Prints the persons that fail; both lists must be empty before an import."""
    ident = DB.src(f"{country}_fm24_identity.json")
    ident24 = set(json.load(open(ident, encoding="utf-8"))) if os.path.exists(ident) else None
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    first, addr, dele, names = {}, set(), set(), {}
    for r in out:
        if f'value="{ADDR_ID}"' in r[:400]:
            addr.add(int(UID_RE.findall(r)[-1]))
            continue
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if prop == DELE_ID:
            dele.add(u)
        if prop in ("1349742177", "1348693601"):
            v = re.search(r'<string id="new_value" value="([^"]*)"', r)
            if v and v.group(1):
                names[u] = v.group(1)
        if u not in first:
            first[u] = (prop, u in addr)
    no_addr = [u for u in first if u not in dele and not first[u][1] and
               (u % MULT or (ident24 is not None and str(u // MULT) not in ident24))]
    no_type = [u for u in first if u not in dele and u % MULT == 0 and u // MULT in gone and first[u][0] != PTYP_ID
               and save_type(country, u // MULT) in (1, 2)]
    for title, us in (("not in FM24 and no creation record (ADDR)", no_addr),
                      ("deleted by the Empty Database, first change is not the person type", no_type)):
        print(f"PERSON CHECK - {title}: {len(us)}")
        for u in us[:30]:
            print(f"    {u // MULT if u % MULT == 0 else u}  {names.get(u, '?')}  first change {fourcc(first[u][0])}")
