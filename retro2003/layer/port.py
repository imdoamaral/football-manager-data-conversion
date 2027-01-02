"""
port.py
The records of the port's country file: which are left out and which are put in FM24's form.
"""
import collections
import datetime
import functools
import json
import os
import re

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.person_builder import Builder
from retro2003.layer.port_history import unnamed_history_operations, with_operations
from retro2003.layer.records import (ADDR_ID, COPY_ID, DELE_ID, MULT, PACL_ID, PBNL_ID, PLHS_ID, PNRS_ID, PROP_RE, PWES_ID, RID_RE, UID_RE,
                                     olvl_block, port_history_to_fm24, port_pnrs_to_fm24, prop_id, to_fm24)

ODVL_DATE_RE = re.compile(r'<date id="odvl" day="(\d+)" month="(\d+)" year="(\d+)"')

# base persons the port deletes after duplicating them (property 'COPY' → a created uid): the copy is the player in the
# port's game, but its data are the base person's records, which the delete would drop. Kept alive under the base id
# instead (Spain 2026-12-22). Casillas 6700151 has a COPY too, but the port creates him again with full data
COPIED_PERSONS = {1123}             # Luis Enrique (Barcelona) → copy 3104255797705221695

# copies the port edits into somebody else (COPY of Keisuke Honda 788585 → Hiroaki Morishima, Cerezo Osaka): without a creation record the build drops
# them, and the same man added from CM 03/04 with them, as a duplicate (Japan, before its first import, 2027-01-01). Their records are not read
REPLACED_COPIES = {2170559469814709369}

# properties only Japan's copies of one person have (FM 2013's: his "actual" names, skin and pictures, all Hiroaki Morishima's). The FM24 editor refuses
# the four, 64 changes of 16 players, Narazaki and Ogasawara among them (Japan's first import, 2027-01-01)
REFUSED_PROPERTIES = ("PAfn", "PAna", "Pske", "port")

# loans of the season of 2003 that the port ends one year early, before the game starts: the players were back at their clubs in the game (Japan's
# day-one save, 2027-01-01). FM24's installed career has each of them at the loan's club in 2003; the others silent_check names have no such source
LOANS_A_YEAR_LATER = {3023681893404671164,          # Hayuma Tanaka, Tokyo Verdy
                      2584486633729064228,          # Shigeyoshi Mochizuki, Vegalta Sendai
                      91409876775501168,            # Hideaki Kitajima, Shimizu S-Pulse
                      2401748969423797710,          # Yohei Nishibe, Kashima Antlers
                      693879387655405061,           # Kentaro Suzuki, Albirex Niigata
                      3677862582895148853}          # Marcus Tulio Tanaka, Mito Hollyhock
LOAN_END_RE = re.compile(r'(<date id="new_value" day="\d+" month="\d+" year=")(\d+)"')


# created players the port leaves without any contract: {uid: (club, joined, end)}, CM 03/04's; the FM19 original has the same club and end for the
# first two (Greece, 2026-12-30; none in the ten countries before it, silent_check looks for them)
LOST_CONTRACTS = {1588095203721657864: (983, "2001-07-01", "2005-06-30"),        # Sotiris Kyrgiakos, Panathinaikos
                  2720781365048417400: (983, "2002-07-01", "2005-06-30"),        # Pantelis Konstantinidis, Panathinaikos
                  2743841839031565941: (129705, "2003-07-01", "2008-06-30"),     # Kostas Koutroubis, Patraikos
                  444910080735223190: (130364, "2003-08-26", "2004-08-26"),      # Ibrahim Mollaibrahimağaoğlu, Artvin Hopaspor (Turkey, 2026-12-30)
                  # a base person, whose club the port does not change and the merge deletes; joined = his first season there in FM13
                  43602507999144: (991, "1997-07-01", "2004-06-30")}             # Barry van Galen, AZ (the Netherlands, 2026-12-31)
REAL_TO_FILE = 20                                                                # years from a real date to the file's


@functools.lru_cache(maxsize=None)
def revived_persons(country):
    """Base persons with a delete in the file who are alive in the port's own game (person type 1-3 in the FM23 save;
    a deleted one is type 16): an early layer of the port deleted them all, a later one brought them back with club,
    contract and attributes (Pinna 3802891, Alberto Bernardi 14163, Geli 894; 2026-12-24). Their delete is dropped."""
    path = DB.src(f"{country}_fm23_persons.json")
    if not os.path.exists(path):
        return frozenset()
    return frozenset(int(k) for k, v in json.load(open(path, encoding="utf-8")).items() if v.get("rtype") in (1, 2, 3))


def port_file(path):
    """Records of the country file (split), without the deletes of COPIED_PERSONS and without the port's 'duplicate
    person' operations (COPY): the FM24 editor runs them on import and makes a second person under a new id, from FM24's
    data (Luis Enrique 2002043015, user 2026-12-23). The persons they were for have their own records in the file.
    Career operations that named no row for the port's author are left out too, and a career given as one value comes as
    operations (port_history). An old value that is no date is corrected."""
    replaced = tuple(f'value="{u}"' for u in REPLACED_COPIES)
    revived = revived_persons(os.path.basename(path)[:-4])
    refused = tuple(f'id="property" value="{prop_id(k)}"' for k in REFUSED_PROPERTIES)
    unnamed = unnamed_history_operations(path)
    for r in with_operations(H.records(path)):
        if f'value="{COPY_ID}"' in r[:400]:
            continue
        if '"database_table_type" value="1"' in r[:120] and any(u in r[:300] for u in replaced + refused):
            continue
        if f'value="{PLHS_ID}"' in r[:400] and (int(UID_RE.search(r).group(1)), RID_RE.search(r).group(1)) in unnamed:
            continue
        if DELE_ID in r[:400] and any(f'value="{p * MULT}"' in r[:300] for p in COPIED_PERSONS):
            continue
        if DELE_ID in r[:400] and '<integer id="database_table_type" value="1"/>' in r[:120]:
            u = int(UID_RE.search(r).group(1))
            if u % MULT == 0 and u // MULT in revived:
                continue
        yield possible_old_date(loan_of_the_season(r))


def loan_of_the_season(rec: str) -> str:
    """The end of a loan of LOANS_A_YEAR_LATER, one year later."""
    if f'id="property" value="{prop_id("PLed")}"' not in rec[:400] or int(UID_RE.search(rec).group(1)) not in LOANS_A_YEAR_LATER:
        return rec
    return LOAN_END_RE.sub(lambda m: f'{m[1]}{int(m[2]) + 1}"', rec, count=1)


def possible_old_date(rec: str) -> str:
    """An old value that is no date (day 177 of month 12 of 1900: birth of René Schnitzler, 2026-12-28) → 1 January 1900, FM's "no date"."""
    m = ODVL_DATE_RE.search(rec)
    if not m:
        return rec
    try:
        datetime.date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return rec[:m.start()] + '<date id="odvl" day="1" month="1" year="1900"' + rec[m.end():]
    return rec


def port_record(rec, olvl19, layer_cleared, stats, ach_cleared=frozenset(), deleted=frozenset()):
    """A port record for the single file (None = dropped).
    - list rows the port deletes / edits by their dates (achievements, contracts, loans...): the porter shifted
      every date in the XML text, olvl included, so the old value names no FM24 row (Walter Samuel's Inter
      titles: 22/05/2010 in the MadScientist's file, 2012 in the FM23 file; FM24 stores the real date -
      "Entrada apagada" Não, 2026-12-06). The record keeps its db_random_id through the ports: the FM19
      original's olvl is put back.
    - history records of persons whose history the layer clears and rebuilds: dropped (their deletes failed
      on FM24 rows that differ - Samuel - and the clear wipes those rows anyway); same for the achievements
      of persons whose achievements the layer clears and rebuilds (ach_cleared).
    - every other change of a person the file deletes (rule of the 2001/02 converter, where the deletes
      worked): Italy 204 deleted persons carried 12,750 changes of earlier port layers and their deletes
      failed ("Criado" Não - Marco Turati 830819, 2026-12-07); a person the port created and deletes loses
      the creation and the delete too."""
    rec = rec.rstrip("\n")
    uids = [int(x) for x in UID_RE.findall(rec)]
    if uids and uids[-1] in deleted and ('<integer id="database_table_type" value="1"/>' in rec[:120]
                                         or f'value="{ADDR_ID}"' in rec):
        if f'<unsigned id="property" value="{DELE_ID}"/>' not in rec or uids[-1] % MULT:
            stats["port changes of deleted persons dropped"] += 1
            return None
    m = RID_RE.search(rec)
    # the random id alone is not enough: 801327086 is an achievement of Bayern's 2006 cup and the birth city of another person (Germany, 2026-12-28)
    key = (m.group(1), UID_RE.search(rec).group(1), PROP_RE.search(rec).group(1)) if m and PROP_RE.search(rec) else None
    if key in olvl19:
        rec = rec.replace(olvl_block(rec), olvl19[key], 1)
        stats["port olvl dates restored from FM19"] += 1
    mp = PROP_RE.search(rec)
    if mp and mp.group(1) == PLHS_ID and int(UID_RE.search(rec).group(1)) in layer_cleared:
        stats["port history records dropped (layer clears)"] += 1
        return None
    if mp and mp.group(1) == PACL_ID and int(UID_RE.search(rec).group(1)) in ach_cleared:
        stats["port achievement records dropped (layer clears)"] += 1
        return None
    if mp and mp.group(1) == PBNL_ID and 'lsop" value="3"' in rec:
        # suspensions cleared by the FM19 / FM20 layers: "Lista limpa" Não in FM24 (Comotto 829632, Narciso
        # 3800030, Burzigotti 1408522 - 2026-12-07), most likely because the list is empty (no 2023 bans for
        # persons of the 2003 database): dropped
        stats["port suspension clears dropped"] += 1
        return None
    if mp and mp.group(1) == PWES_ID and '<integer id="new_value" value="0"/>' in rec:
        # weight 0 written by the port (236 Italy records, odvl 55 / 120 / 0): the editor shows no weight
        # (Kallon, Martins, Biabiany - user 2026-12-20); dropped, FM24's value stays
        stats["port weight 0 dropped"] += 1
        return None
    if mp and mp.group(1) == PNRS_ID:
        return port_pnrs_to_fm24(rec, stats)
    return port_history_to_fm24(rec)


def contract_of(uid: int) -> list[str]:
    """The records of a contract of LOST_CONTRACTS."""
    club, *dates = LOST_CONTRACTS[uid]
    joined, end = (f"{int(d[:4]) + REAL_TO_FILE}{d[4:]}" for d in dates)
    b = Builder(uid)
    b.ref("Pcti", "Ttea", club)
    b.date("Pcjd", joined)
    b.date("Pcex", end)
    return [to_fm24(x) for x in b.out]


def lost_contracts(records: list[str], stats: collections.Counter) -> list[str]:
    """The contracts of LOST_CONTRACTS after the creation record of the player (before the first record of one the port does not create: the
    build creates him in front of it), unless the port has it. A contract at another club goes: the
    port has Mollaibrahimağaoğlu at Edmonton Aviators (72001785), founded in 2004 and absent from FM24, which left him without a club."""
    pcti = f'"property" value="{prop_id("Pcti")}"'
    has, out = set(), []
    base = {str(u): u for u in LOST_CONTRACTS if u % MULT == 0}
    for r in records:
        uid = int(UID_RE.search(r).group(1)) if pcti in r[:400] else None
        if uid in LOST_CONTRACTS and f'value="{LOST_CONTRACTS[uid][0]}"' in r:
            has.add(uid)
    for r in records:
        if pcti in r[:400] and (uid := int(UID_RE.search(r).group(1))) in LOST_CONTRACTS and uid not in has:
            stats["contract at a club FM24 lacks: replaced"] += 1
            continue
        out.append(r)
        uid = int(UID_RE.findall(r)[-1]) if f'value="{ADDR_ID}"' in r[:400] else None
        first = base.pop(UID_RE.search(r).group(1), None) if base and '"database_table_type" value="1"/>' in r[:120] else None
        if uid in LOST_CONTRACTS and uid not in has:
            out += contract_of(uid)
            stats["contract the port lost written"] += 1
        elif first and first not in has:
            out[-1:] = [*contract_of(first), r]
            stats["contract the port lost written"] += 1
    return out


def creation_first(records: list[str], stats: collections.Counter) -> list[str]:
    """Every creation record (ADDR) before the first record of its person. In Greece's file the port writes ethnicity, hair and skin of 77
    created persons before it, and the merge would not have them (PERSON CHECK, 2026-12-30); in the ten countries before it, none."""
    first, late = {}, {}
    for n, r in enumerate(records):
        if f'value="{ADDR_ID}"' in r[:400]:
            uid = UID_RE.findall(r)[-1]
            if uid in first:
                late.setdefault(uid, n)
        elif '"database_table_type" value="1"/>' in r[:120]:
            first.setdefault(UID_RE.search(r).group(1), n)
    if not late:
        return records
    stats["creation record moved before the person's first record"] += len(late)
    before, moved = {first[uid]: records[n] for uid, n in late.items()}, set(late.values())
    out = []
    for n, r in enumerate(records):
        if n in before:
            out.append(before[n])
        if n not in moved:
            out.append(r)
    return out
