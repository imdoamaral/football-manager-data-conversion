"""
fm24_layer.py
The FM24 layer of the 2003/04 retro database: what the "port 5" adds on top of the FM23 editor file opened in
the FM24 editor (the base: its records load unchanged, 2026-12-06). One XML per country, loaded AFTER the base
file (last record wins).

Usage: python -m retro2003.fm24_layer <country> [--club <team id> | --uids <id or uid,...>] [--no-manual-edits]
                                        [--balance-players]  (FM_DB=2003)
    --no-manual-edits: the user's edits made in the FM24 editor are not applied (user 2026-12-22: original database
    values); rows of the csv that did not come from an editor XML (weights checked by hand) still are.
    --balance-players: with the OPTIONAL balancing of extras/player_balancing (rule of thirds, CA / PA of young
    players); without it the players keep the retro database's values
    --club: a small TEST file instead (e.g. 1100 Roma): the country file's records of the persons whose
    current club (last Pcti) is that team, their creation (ADDR) records, then their layer records - one XML
    to open over the default FM24 database (the layer alone fails there: the port's created persons do not
    exist without the port's records, user 2026-12-06), small enough to read the "Sucesso" column
    reads  output/2003/src/<country>.xml (split), <country>_fm19_compare.json (fm19_lost_fields.py),
           fm19_save_persons.json (fm19_save_reader.py), the FM19 XML
    writes output/2003/fm24/<country>_fm24_final.xml: the country file's port records (history in the FM24
           row form) + the layer, one XML to open over the default FM24 database; --layer-only: the layer alone

Contents (user, 2026-12-06):
  1. dates +1 year: FM23 starts in 2022, FM24 in 2023; every person date the port sets (last record of each
     date property, not 1900) is written again one year later - the record itself is copied, only the year
     changes, so the format is one FM24 already reads. History join / leaving dates are real dates: untouched.
  2. fields the port lost, from the FM19 database (MadScientistFM), only where the FM23 port has no value
     (docs/case-studies/2003-04/merge_rules.md; report fm19_lost_fields.py): career history up to 2002/03, weight, contract
     end, squad / preferred number, caps (senior, U21), hidden attributes (consistency, dirtiness, important
     matches, injury proneness, versatility), wage; personality only for persons the port created (no FM24
     person behind them).
     - value set in the FM19 XML → the MadScientist's record copied (uid → the FM23 person, dates + 5 years:
       FM19 starts in 2018); FM24 reads FM19-version records (the FM19 file opens in the FM24 editor)
     - value only in the FM19 save → a record of the same property from the FM23 file used as the template
     - history: rows of the FM19 save (person_builder rows, converted with the FM24 rules verified in the
       2001/02 imports); FM23-base persons get a clear first (their FM24 base history runs to 2023); persons
       without an FM19 block: the FM23 day-one save's block (fm23_history.py → <country>_fm23_history.json)
  3. achievements up to the season before the retro season from the FM19 save (see main: FM23-base persons
     whose achievements the port edits are cleared and rebuilt; port-created persons get rows added)
  4. divisions: Cdvi records to the 2003/04 rosters of reference/2003/rosters/<country>.json (division_records)
  5. records of base persons absent from the FM23 base that the port re-created are dropped (fm23_history.py →
     <country>_orphans.json; they revived FM24's base person next to the re-creation: duplicates)
  7. identity of the FM24-base persons (names, nationality, birth city) the merge would lose (fm24_identity.py)
  6. club league history: FM24's rows of seasons >= 2003/04 deleted (fm24_club_history.py → <country>_fm24_club_history.json)
Not yet: deletes of FM24-only persons (competition history: comp_history_records).
"""

import collections
import functools
import json
import os
from xml.sax.saxutils import quoteattr
import re
import struct
import sys
import unicodedata

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro import record_ids
from fmretro.person_builder import Builder
from fmretro.record_ids import new_record_id
from retro2003 import attributes
from retro2003 import cm0304_clubs
from retro2003.layer.records import (ADDR_ID, CLHS_ID, COPY_ID, DELE_ID, FM24_VERSION, FOOTER, HEADER, MULT, NATI_COL, NTIN_COL, PACL_ID,
                                     PBNL_ID, PCTI_ID, PLHS_ID, PNRS_ID, PROP_RE, PTYP_ID, PWES_ID, RID_RE, UID_RE, clear_record,
                                     dele_record, deleted_persons, fourcc, from_template, new_random, null_record, olvl_block,
                                     port_history_to_fm24, port_pnrs_to_fm24, prop_id, set_uid, shift_new_value_date, to_fm24)
from retro2003.layer.lists import _list_effect, persons_last, replay_history
from retro2003.layer.positions import POSITIONS, main_positions, natural_position_first, positions_of_2003
from retro2003.layer.careers import cm0304_careers, fm13_careers_of_empty, fm13_careers_of_late, history_rows
from retro2003.layer.port import COPIED_PERSONS, port_file, port_record
from retro2003.layer.persons import (FM13_SHIFT, ORPHAN_ABSENT, added_players, file_persons, fm_ids, norm, person_by_name, person_facts,
                                     save_type)
from retro2003.layer.identity import (FM23_TO_FM24_YEARS, create_absent_persons, fix_person_refs, fix_surnames, identity_records,
                                      persons_without_creation)
from retro2003.layer.duplicates import merge_orphan_duplicates, merge_port_duplicates
from retro2003.layer.overlay import birth_dates, fm13_records, future_coaches, missing_birth_dates
from retro2003.layer.club_lists import club_relation_records, drop_rewritten, legend_records
from retro2003.layer.clubs import (clear_finance_lists, club_history_records, club_nulls, club_record_nulls, comp_history_records,
                                   division_records, drop_extinct_roster_clubs, rebuild_kits)
from retro2003.layer.person_lists import (ACHIEVEMENTS_REBUILT, career_plan_deletes, existing_created_clears, fix_person_lists,
                                          fixed_achievement_deletes, fm19_history_block, ops_that_cannot_apply, port_person_refs,
                                          ptyp_first, repeated_history_sets)
from retro2003.layer.base_lists import (FM19_TO_FM24_YEARS, days_in_nation_clears, deletes_only_lists_to_clear, drop_low_reputations,
                                        drop_ops_on_empty_lists, favourite_club_duplicates, fm24_list_clears, language_ops_after_clear,
                                        retired_number_deletes)
from retro2003.layer.references import (csrs_fm19_base_ops, drop_foreign_refs, late_person_refs_last, nation_records,
                                        national_history_deletes, olvl_large_refs, successor_refs)
from retro2003.layer.fields import (attribute_reset, contract_ends, contract_expiry_odvl, contract_leftovers, drop_impossible_body,
                                    fill_lost_fields, pa_below_ca, positions_complete, save_attributes, unit_weights)

RECOVER = {"Pwes", "Pcex", "Psnu", "Ppsq", "Piap", "Pigl", "Puia", "Puig",
           "PDcy", "PDdt", "PDim", "PDij", "PDvt", "Pcwg"}
PERSONALITY = {"Pada", "Pamb", "Ploy", "Ppre", "Ppro", "Pspo", "Ptem", "Pcvy"}


PCWG_ID = "1348695911"   # Pcwg, current wage


CHST_ID = str(int.from_bytes(b"chst", "big"))


FM19_TO_FM24_YEARS = 5     # FM19 world 2018/19 = 2003/04 = FM24 world 2023/24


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


                                                        # Banco BMG's public reference form of 2019 (user 2026-12-25)


# Presidents / chairmen, managing directors, directors: no signing date, release clause or contract expiry
BOARD_JOBS = {"1", "2", "38"}
BOARD_PERSONS = {43272272, 703173}      # Vino, Cellino: directors of FM24, the file writes no job


def refused_records(out, stats):
    """Changes the editor refuses, seen in the user's imports (prints of 2026-12-24 for Spain), last:
      - contract expiry of a person without a club (Ivan de la Pena, Sabatini);
      - emptied signing date of a national-team contract, on a person the file creates (Inaki Saez: the date stays);
      - squad number of a non-player (Queiroz);
      - language changes the list's own clear undoes further down (Rustu, Thuram);
      - title deletes of ACHIEVEMENTS_CLEARED: one clear of the list instead;
      - signing date, release clause and contract expiry of base persons of the board (Italy, 2026-12-25: Berlusconi,
        Galliani, Braida, Cellino, Giraldi, Ienca, Leonardo, Vino)."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    props = {prop_id(k): k for k in ("Pcti", "Pcex", "Pnjd", "Psnu", "PElg", "Pacl", "Ptyp", "PCJO", "Pcsd", "Pmfr")}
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
    res, done = [], set()
    for i, (r, (k, u)) in enumerate(zip(out, rows)):
        why = None
        if k == "Pcex" and not club.get(u) and '<date id="new_value"' in r:
            why = "contract expiry without a club"
        elif (k in ("Pcex", "Pcsd", "Pmfr") and u % MULT == 0 and kind.get(u) == "1"
              and (job.get(u) in BOARD_JOBS or u // MULT in BOARD_PERSONS)):
            why = "contract date / clause of a board member"
        elif k == "Pcex" and u % MULT and kind.get(u) not in ("2", "3") and job.get(u) in BOARD_JOBS:
            why = "contract date / clause of a board member"       # created persons: Kenyon, Mandaric
        elif k == "Pnjd" and u % MULT and '<null id="new_value"' in r:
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


NRCJ_ID = str(int.from_bytes(b"NRCJ", "big"))


# (person uid, team, competition) → year of an achievement FM19 holds without one (user 2026-12-22)
ACHIEVEMENT_YEARS = {
    (4200618 * MULT, 796, 150783): 1998,    # Salgado: under-21 title with Spain, year of his team-mates' rows
}                                           # (Casillas's cup final with Porto, after 2003, is dropped)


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


def absent_club_persons(out):
    """{person uid: club id} of the persons whose last club (Pcti) is a club the FM24 database lacks and the file
    does not create; club ids of FM24 from output/2003/src/fm24_club_ids.json (retro2003.fm24_save_relations).
    None when that json is missing."""
    path = DB.src("fm24_club_ids.json")
    if not os.path.exists(path):
        return None
    fm24 = set(json.load(open(path, encoding="utf-8")))
    created = {int(u) & 0xFFFFFFFF for r in out if f'value="{ADDR_ID}"' in r[:400] for u in UID_RE.findall(r)[-1:]}
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    last = {}
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) == PCTI_ID:
            nv = r.split('<record id="new_value">', 1)[-1].split("</record>", 1)[0]
            t = re.search(r'<integer id="(?:DBID|Ttea)" value="(\d+)"', nv)
            last[int(m.group(1))] = int(t.group(1)) if t and '<null id="new_value"/>' not in r else None
    return {u: c for u, c in last.items() if c and c not in fm24 and c not in created}


def free_absent_club_persons(out, stats):
    """Persons at a club FM24 lacks become free agents (user 2026-12-16: Valenzana 6100166, 17 persons, nobody of
    high potential): their contract records (club, job, dates, wage, squad number...) and the relation rows naming
    that club are dropped - for a created person nothing then gives him a club; Buglio (FM24 base) has none in
    FM24 either."""
    bad = absent_club_persons(out)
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
    bad = absent_club_persons(out)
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


def main():
    if len(sys.argv) < 2 or DB.NAME != "2003":
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    record_ids.restart(country)                # the same code and data give the same file
    country_xml = DB.src(f"{country}.xml")
    compare = json.load(open(DB.src(f"{country}_fm19_compare.json"), encoding="utf-8"))
    save19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))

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

    out, stats = [], collections.Counter()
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
    # 1. dates +1
    for (u, prop), r in last.items():
        if u in deleted or '<date id="new_value"' not in r or 'year="1900"' in r.split('id="new_value"')[1][:60]:
            continue
        out.append(new_random(shift_new_value_date(r, FM23_TO_FM24_YEARS)))
        stats[f"date +{FM23_TO_FM24_YEARS} {prop}"] += 1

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
    olvl19 = {}                       # db_random_id → the MadScientist's original olvl (real dates)
    wage19 = {}                       # FM19 uid → the MadScientist's last current wage (Pcwg)
    for r in H.records(DB.VALIDATION_XML):
        if f'property" value="{PCWG_ID}"' in r[:400] and '<integer id="database_table_type" value="1"/>' in r[:120]:
            mw = re.search(r'<integer id="new_value" value="(\d+)"', r)
            if mw:
                wage19[int(UID_RE.search(r).group(1))] = int(mw.group(1))
        m = RID_RE.search(r)
        if m and m.group(1) in dated_olvl and 'id="olvl"' in r and \
                (UID_RE.search(r).group(1), PROP_RE.search(r).group(1)) == dated_olvl[m.group(1)]:
            olvl19[m.group(1)] = olvl_block(r)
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

    # history
    plhs = prop_id("Plhs")
    p13 = DB.src(f"{country}_fm13.json")
    fm13_hist = {k: v["history"] for k, v in json.load(open(p13, encoding="utf-8")).items()
                 if v.get("history")} if os.path.exists(p13) else {}

    def fm13_rows(v13):
        """FM13's rows before the retro season (its 2003 row holds the 2003/04 season's games: Handanovic 7 apps;
        the FM19 blocks end in 2002)."""
        return [r for r in v13 if r["year"] < DB.SEASON_END_YEAR - 1]

    def checked_block(u, block, how):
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
    layer_cleared = set()             # FM23-base persons whose history the layer clears and rebuilds
    # FM19 blocks the FM23 save contradicts, the port facts supporting the FM23 block (fm23_history.py; Nesta
    # had Chamot's career - a shifted FM19 alignment): the FM23 rows replace them
    pc = DB.src(f"{country}_fm19_check.json")
    fm19_check = json.load(open(pc, encoding="utf-8")) if os.path.exists(pc) else {}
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
        hist, _ = checked_block(int(u23), hist, "") if not c.get("xml_history") else (hist, "")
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
            block, how = checked_block(u, block, how)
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

    # achievements (user 2026-12-06, option 2): rebuilt up to the season before the retro season from the FM19
    # save (the database WITH the MadScientist's patch: his deletes of later titles already applied)
    #  - FM23-base persons whose achievements the port edits (deletes / clears): Pacl cleared - FM24-only rows
    #    (titles after 2018, rows the deletes miss) go - then the FM19 rows; their port Pacl records dropped
    #  - persons the port created (no FM24 person behind) matched to an FM19 person, without port Pacl: rows
    #    added (Totti 3965281820113271952 = FM19 12230; the port re-created him without achievements)
    #  persons without an FM19 achievement block (none, or not decoded) keep the port's records
    pacl = prop_id("Pacl")
    ach_cleared = set()
    f13path = DB.src(f"{country}_fm13.json")
    fm13 = json.load(open(f13path, encoding="utf-8")) if os.path.exists(f13path) else {}
    ach_cutoff = f"{DB.SEASON_END_YEAR - 1}-07-01"          # as fm19_save_reader (season before the retro one)
    for u23, c in compare.items():
        u23 = int(u23)
        if u23 in deleted or int(c["fm19"]) % MULT:
            continue
        sp = save19.get(str(int(c["fm19"]) // MULT)) or {}
        if "achievements" not in sp:
            stats["achievements: no FM19 block (port records kept)"] += u23 in port_pacl
            continue
        rows = list(sp["achievements"])
        # FM13 rows up to the same cutoff ADDED where FM19 lacks the (team, competition, year) (merge_rules:
        # achievements ADD; FM13 pass, user 2026-12-15)
        f13 = fm13.get(str(u23 // MULT) if u23 % MULT == 0 else str(u23), {}).get("achievements") or []
        have = {(r["team"], r["comp"], r["year"]) for r in rows}
        for r in f13:
            if r.get("date", f"{r['year']}-01-01") >= ach_cutoff or (r["team"], r["comp"], r["year"]) in have:
                continue
            rows.append({"team": r["team"], "comp": r["comp"], "plac": r["plac"], "year": r["year"]})
            have.add((r["team"], r["comp"], r["year"]))
            stats["achievements rows added from FM13"] += 1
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
        for row in [*save19[str(pid)]["achievements"], *extra]:
            b.list_row("Pacl", row, last=("comp", "team"))
        out.extend(to_fm24(x) for x in b.out)
        stats["achievements rebuilt by exception"] += 1

    path = DB.out(f"{country}_fm24_final.xml")
    if "--layer-only" in sys.argv:
        path = DB.out(f"{country}_layer_fm24.xml")
    elif "--club" not in sys.argv and "--uids" not in sys.argv:
        # the single file (user 2026-12-06: XMLs are opened over the default FM24 database, no .fmf first):
        # the country file's port records, history in the FM24 row form, then the layer (last record wins)
        base = [port_record(r, olvl19, layer_cleared, stats, ach_cleared, deleted) for r in port_file(country_xml)]
        base = [r for r in base if r]
        chst, chst_comps, chst_manual = comp_history_records(country, stats)
        n = len(base)
        base = [r for r in base if not (f'<unsigned id="property" value="{CHST_ID}"/>' in r
                                        and int(UID_RE.search(r).group(1)) in chst_comps)]
        stats["competition history: port deletes replaced"] = n - len(base)
        base, clhs = club_history_records(country, base, stats)
        stats["port records"] = len(base)
        stats["port history records → FM24 form"] = sum(1 for r in base if PLHS_ID in r[:300])
        out = ptyp_first(country, fix_person_lists(base + out, stats), templates.get("Ptyp", (0, None))[1], stats)
        divs, sizes = division_records(country, country_xml, stats)
        out += divs + chst + clhs
        for c, r in chst_manual:
            print(f"competition history, delete by hand: competition {c} {r['chsy']}/{r['chey']} "
                  f"(FM24 row not fully known: places {r['pla']})")
        print("expected clubs per division (B teams counted where FM24 has them):",
              ", ".join(f"{k} {n}" for k, n in sizes.items()))
    if "--club" in sys.argv or "--uids" in sys.argv:
        club = int(sys.argv[sys.argv.index("--club") + 1]) if "--club" in sys.argv else None
        squad = set()
        if "--uids" in sys.argv:          # person ids or uids (id x MULT for base persons)
            for x in sys.argv[sys.argv.index("--uids") + 1].split(","):
                squad.add(int(x) * MULT if int(x) < 2 ** 32 else int(x))
        for (u, prop), r in last.items():
            if club is not None and prop == "Pcti" and u not in deleted:
                m = re.search(r'<record id="new_value">.*?<(integer|large) id="Ttea" value="(\d+)"', r, re.S)
                if m and (int(m.group(2)) if m.group(1) == "integer" else int(m.group(2)) // MULT) == club:
                    squad.add(u)
        base = []
        for r in port_file(country_xml):
            uids = [int(x) for x in re.findall(r'<large id="db_unique_id" value="(\d+)"', r)]
            if uids and uids[-1] in squad and ('<integer id="database_table_type" value="1"/>' in r[:120]
                                                or 'value="1094992978"' in r):
                r = port_record(r, olvl19, layer_cleared, stats, ach_cleared, deleted)
                if r:
                    base.append(r)
        layer = [r for r in out if int(re.search(r'db_unique_id" value="(\d+)"', r).group(1)) in squad]
        out = ptyp_first(country, fix_person_lists(base + layer, stats), templates.get("Ptyp", (0, None))[1], stats)
        path = DB.out(f"{country}_{club}_test_fm24.xml" if club is not None else f"{country}_uids_test_fm24.xml")
        print(f"test file: {len(squad)} persons ({'club ' + str(club) if club is not None else '--uids'}), {len(base):,} port records + "
              f"{len(layer):,} layer records")
    # base persons absent from the FM23 base that the port re-created (fm23_history.py → <country>_orphans.json):
    # their records revived FM24's base person next to the port's re-creation (duplicates: Roque Junior,
    # Pelizzoli - user 2026-12-10) → every record of theirs dropped
    po = DB.src(f"{country}_orphans.json")
    if os.path.exists(po):
        gone = {int(k) * MULT for k in json.load(open(po, encoding="utf-8"))["replaced"]}
        n = len(out)
        # person records only: entity ids are shared across tables (orphan person 1157 = club Perugia 1157,
        # whose Serie A Cdvi was dropped - Serie A 19 / Serie C Girone B 21, user's merge 2026-12-14)
        out = [r for r in out if not (int(UID_RE.search(r).group(1)) in gone
                                      and '<integer id="database_table_type" value="1"/>' in r[:120])]
        stats["records of base persons the port re-created (orphans) dropped"] = n - len(out)
    po_ = DB.src(f"{country}_orphans.json")
    if os.path.exists(po_):
        ORPHAN_ABSENT.update(int(k) for k in json.load(open(po_, encoding="utf-8")).get("absent", {}))
    out = [contract_expiry_odvl(r, stats) for r in out]
    # recommended-CA job (NRCJ) on port-created persons: rejected by FM24 in the editor's own form (Lippi,
    # Sonzogni; same record works on Zanetti, sample above) - an editor helper field, the value stays: dropped
    n = len(out)
    out = [r for r in out if not (f'property" value="{NRCJ_ID}"' in r[:400]
                                  and int(UID_RE.search(r).group(1)) % MULT)]
    stats["recommended-CA job of created persons dropped"] = n - len(out)
    out += identity_records(country, out, stats)
    out = fix_surnames(out, stats)
    out = merge_orphan_duplicates(country, out, stats)          # after the names: base targets get theirs there
    out = merge_port_duplicates(out, stats)
    out = create_absent_persons(country, out, stats)
    out = persons_without_creation(country, out, stats)
    out = drop_ops_on_empty_lists(out, stats)
    out += nation_records(country, stats)
    out += national_history_deletes(country, stats)
    out = successor_refs(country, out, stats)
    out = olvl_large_refs(out, stats)
    out = csrs_fm19_base_ops(out, stats)
    for c in json.load(open(DB.ref("rosters", f"{country}.json"), encoding="utf-8")).get("extinct") or []:
        out.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                              f'\t\t\t<large id="db_unique_id" value="{c * MULT}"/>',
                              f'\t\t\t<unsigned id="property" value="{int.from_bytes(b"Cext", "big")}"/>',
                              '\t\t\t<boolean id="new_value" value="true"/>', '\t\t\t<integer id="version" value="3569"/>',
                              f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                              '\t\t\t<boolean id="odvl" value="false"/>', '\t\t\t<boolean id="is_client_field" value="true"/>',
                              "\t\t</record>"]))
        stats["clubs made extinct (rosters json)"] += 1
    out = fix_person_refs(out, stats)
    out = drop_foreign_refs(out, stats)
    out = deletes_only_lists_to_clear(out, stats)
    # clear_emptied_lists (port deletes of Cafl / Coin / CSrs → one clear): REVERTED, user 2026-12-12 - row
    # deletes as the port writes them (the port never clears; failures of rows FM24 differs on stay)
    out += clear_finance_lists(country, out, stats)
    out += club_nulls(country, out, stats)
    out += club_record_nulls(country, out, stats)
    out += cm0304_careers(country, out, stats)
    out += fm13_careers_of_empty(country, out, stats)
    legends = legend_records(country, out, stats)       # written at the end
    out += attribute_reset(country, out, stats)
    out += save_attributes(country, out, stats)
    out = drop_impossible_body(out, stats)
    out = drop_extinct_roster_clubs(country, out, stats)
    out = fm13_records(country, out, stats)
    out += future_coaches(country, out, stats)
    out = positions_complete(country, out, stats)
    out = favourite_club_duplicates(country, out, stats)
    out += days_in_nation_clears(country, out, stats)
    out = existing_created_clears(out, stats)
    out = fm24_list_clears(country, out, stats)
    out = language_ops_after_clear(out, stats)
    out = ops_that_cannot_apply(out, stats)
    out = fixed_achievement_deletes(port_person_refs(out, stats), stats)
    out = free_absent_club_persons(out, stats)
    out = unit_weights(country, out, stats)
    out = mancini_venezia(out, stats)
    out = missing_birth_dates(out, stats)               # before the balancing, which needs the age
    out = repeated_history_sets(out, stats)
    out = career_plan_deletes(out, stats)
    out = rebuild_kits(country, out, stats)
    out = cm0304_clubs.complete(country, out, stats)
    out = fill_lost_fields(country, out, stats)
    out = attributes.repair(country, out, stats, prop_id, from_template, ADDR_ID)
    if "--balance-players" in sys.argv:                 # optional extra, off by default
        from extras.player_balancing.balance import balance
        out = balance(country, out, stats, prop_id, from_template, ADDR_ID)
    out = drop_low_reputations(country, out, stats)
    out = contract_leftovers(out, wage19, stats)
    out = refused_records(out, stats)
    out = birth_dates(out, stats)
    out = contract_ends(out, stats)
    out = pa_below_ca(out, stats)
    out = manual_edits(country, out, stats)            # last: the user's editor values win
    out = natural_position_first(out, stats)
    out = late_person_refs_last(out, stats)
    anew = club_relation_records(country, out, stats)[len(out):] + legends
    out = drop_rewritten(out, anew, stats) + anew                         # last: they name the persons of the file
    # after the clubs' lists: youth rows without a game would make a legend of who came later as a player (Iniesta, 1996)
    out += fm13_careers_of_late(country, out, stats)
    out = persons_last(out, stats)
    out = retired_number_deletes(country, stats) + out                   # first: before any person record
    person_check(country, out)
    club_check(country, out)
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEADER)
        for r in out:
            f.write(r + "\n")
        f.write(FOOTER)
    for k, n in sorted(stats.items()):
        print(f"  {k}: {n:,}")
    print(f"{len(out):,} records → {path}")


if __name__ == "__main__":
    main()
