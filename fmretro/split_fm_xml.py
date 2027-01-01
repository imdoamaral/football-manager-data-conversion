"""
split_fm_xml.py
Two-pass streaming split of a retro database's XML (the source of the active db_profile) into one file per country.

Pass 1: scan the entire file to build uid->nation lookup dicts.
Pass 2: re-scan and write only records belonging to the TARGET nation.

A country with <country>_cm0304.xml (retro2003/cm0304_reader.py) or <country>_young.xml (retro2003/young_reader.py) gets those
players at the end of the file.

Two created persons with one high half of the id: one of them gets another id here (created_ids.py).

Which records belong to a country: "Files and person ownership" and is_target below.
Output: output/<profile>/src/<country>.xml
"""

import json
import re
import glob
import os
from fmretro import db_profile as DB
from fmretro import save_club_nations
from fmretro.club_country import club_country
from fmretro.created_ids import with_own_ids
from fmretro.nations import CM0304_COUNTRIES, COMP_NATION, NNAT_NATION, REGIONS
import sys
import random

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
filepath   = DB.MASTER          # source XML of the active profile (db_profile.py, FM_DB)
output_dir = DB.SRC_DIR

if len(sys.argv) < 2:
    print("Usage: python -m fmretro.split_fm_xml <country|region>  (e.g.: italy, south_america)")
    sys.exit(1)
TARGET = sys.argv[1].lower()

# ── Regex patterns ────────────────────────────────────────────────
TYPE_RE = re.compile(r'<integer id="database_table_type" value="(\d+)"')
PROP_RE = re.compile(r'<unsigned id="property" value="(\d+)"')
UID_RE  = re.compile(r'<large id="db_unique_id" value="(\d+)"')
TTEA_RE        = re.compile(r'<integer id="Ttea" value="(\d+)"')
COMP_RE        = re.compile(r'<integer id="competition" value="(\d+)"')
NNAT_RE        = re.compile(r'<integer id="Nnat" value="(\d+)"')
PERS_RE        = re.compile(r'<integer id="Pers" value="(\d+)"')
YEAR_RE        = re.compile(r'<(?:unsigned|integer) id="year" value="(\d+)"')
# Parse new_value / odvl Ttea separately to handle <null id="new_value"/> cases
NEWVAL_TTEA_RE = re.compile(r'<record id="new_value">[\s\S]*?<integer id="Ttea" value="(\d+)"', re.DOTALL)
ODVL_TTEA_RE   = re.compile(r'<record id="odvl">[\s\S]*?<integer id="Ttea" value="(\d+)"', re.DOTALL)

# FM22+ layers (in the FM23 port) write references as <large id="Ttea" value="uid"/> + DBID instead of FM21's
# <integer id="Ttea" value="id"/>. For MATCHING only (records are written unchanged), large refs are rewritten in
# the FM21 form: base entity (uid = id × MULT) → its id; created entity → its full uid (as FM21 wrote them);
# person refs (Pers) → the uid, since persons are matched by uid. Negative values (-1 = none) stay large.
LARGE_REF_RE = re.compile(r'<large id="(Ttea|competition|Nnat|Cclu|Pers)" value="(\d+)"/>')


def norm_refs(blob):
    def f(m):
        name, v = m.group(1), int(m.group(2))
        if name != "Pers" and v % (2**32 + 1) == 0:
            v //= 2**32 + 1
        return f'<integer id="{name}" value="{v}"/>'
    return LARGE_REF_RE.sub(f, blob) if "<large id=" in blob else blob

# FourCC property IDs (unsigned integer form)
PCTI_PROP      = "1348695145"   # current club contract  → Ttea
PNTI_PROP      = "1349416041"   # nationality            → Nnat
PLHS_PROP      = "1349281907"   # league history         → Ttea + competition + year
CDVI_PROP      = "1130657385"   # club current division  → competition
FREE_AGENT_TTEA = "1171" if DB.NAME == "2001" else None   # 2001/02 source: used as a free-agents team. In 2003/04 it is a
                                 # real club, Sora: its players were in no file (2026-12-24)
ADDR_PROP       = "1094992978"   # FourCC 'ADDR' — entity creation record (rtype=55)
MULT            = 2**32 + 1      # base entities: db_unique_id = entity_id * MULT
                                 # created entities: (random_hi << 32) | entity_id
CLHS_PROP       = "1131178099"   # club league history season  → competition + year
CLDI_PROP       = "1131177065"   # club last division          → competition
SEASON_END_YEAR = DB.SEASON_END_YEAR   # 2003/04 → 2004

# ── Files and person ownership (user, 2026-12-05) ─────────────────
# Every person the mod changes belongs to exactly ONE file: a country with its own file (a configured
# competition and not in REGIONS) or "rest_of_world" (every other nation, regions included). Owner = nation
# of the retro season's club (club_country.py); no club, or a club of a nation without its own file →
# nationality (the source's, else FM24's: retro2003/fm24_nations.py). No departure rule: the old club
# never decides (re-created persons were created twice - Ribéry in Italy, 9 persons in Italy and Spain).
# rest_of_world takes persons only (no clubs / competitions / nation records: those leagues are not playable).
REST = "rest_of_world"
REGION_NATIONS = frozenset(n for ns in REGIONS.values() for n in ns)
OWN_COUNTRIES = frozenset(n for n in COMP_NATION.values() if n not in REGION_NATIONS)
if TARGET != REST and TARGET not in OWN_COUNTRIES:
    if TARGET in CM0304_COUNTRIES:
        sys.exit(f"'{TARGET}' has no competition ids in fmretro/nations.py: confirm them in the editor first "
                 f"(docs/case-studies/2003-04/ids_to_confirm.md; python -m retro2003.competition_ids {TARGET})")
    sys.exit(f"'{TARGET}' is not a file: use one of {sorted(OWN_COUNTRIES)} or {REST} "
             f"(regions are merged into {REST})")
TARGET_NATIONS = frozenset() if TARGET == REST else frozenset([TARGET])


def owner_of(nation):
    """Nation name (NNAT_NATION / COMP_NATION) or unknown nation id → file that owns its persons."""
    return nation if nation in OWN_COUNTRIES else REST

# ── Record streamer ───────────────────────────────────────────────
def stream_records(fpath):
    """Yield (rec_type, prop, uid, blob) for every top-level <record> block."""
    in_rec = False
    depth  = 0
    rtype = prop = uid = None
    lines = []

    with open(fpath, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            content = line.rstrip("\n\r")

            if not in_rec:
                if content == "\t\t<record>":
                    in_rec = True
                    depth  = 0
                    rtype = prop = uid = None
                    lines = [content]
                continue

            lines.append(content)
            s = content.strip()

            if rtype is None:
                m = TYPE_RE.search(content)
                if m: rtype = m.group(1)
            if prop is None:
                m = PROP_RE.search(content)
                if m: prop = m.group(1)
            if uid is None:
                m = UID_RE.search(content)
                if m: uid = m.group(1)

            if re.match(r"<record[\s>]", s) and not s.endswith("/>"):
                depth += 1
            elif s == "</record>":
                if depth > 0:
                    depth -= 1
                else:
                    yield rtype, prop, uid, "\n".join(lines)
                    in_rec = False
                    lines  = []

# ═══════════════════════════════════════════════════════════════════
# PASS 1 — build lookup dicts
# ═══════════════════════════════════════════════════════════════════
print("Pass 1: scanning for nation lookups...", flush=True)

uid_ttea          = {}   # uid str  → Ttea str           (from Pcti new_value)
uid_prev_ttea     = {}   # uid str  → prev Ttea str      (from Pcti odvl — departure tracking)
uid_nnat          = {}   # uid str  → Nnat int            (from Pnti)
ttea_nation       = {}   # Ttea str → nation str          (from Plhs × COMP_NATION)
ttea_best_year    = {}   # Ttea str → best year int       (for recency tie-break)
club_uid_nation   = {}   # club db_unique_id → nation str  (from Cdvi)
club_clhs_entries = {}   # club uid → {year: comp_id}        (from Clhs)

person_changed    = set()  # person uids with a record other than a delete
person_deleted    = set()  # person uids with DELE true
person_ability    = set()  # person uids with a CA, as player or staff
person_type       = {}     # uid str → last person type
PERSON_TYPE_RE    = re.compile(r'<integer id="new_value" value="(\d+)"/>')
REMOVED_TYPE      = "5"    # the FM19 mod's way of removing a person (layer/port_base.py, persons_of_type_5)
PTYP_PROP, PCAB_PROP, NCRA_PROP = (str(int.from_bytes(p, "big")) for p in (b"Ptyp", b"PCAB", b"Ncra"))
DELE_PROP_P1      = str(int.from_bytes(b"DELE", "big"))

n = 0
for rtype, prop, uid, blob in stream_records(filepath):
    n += 1
    blob = norm_refs(blob)
    if n % 300_000 == 0:
        print(f"  {n:>9,} recs | uid_ttea={len(uid_ttea):,}"
              f"  ttea_nat={len(ttea_nation):,}"
              f"  clubs={len(club_uid_nation):,}", flush=True)

    if rtype == "1":
        if uid and prop != DELE_PROP_P1:
            person_changed.add(uid)
        elif uid and '<boolean id="new_value" value="true"/>' in blob:
            person_deleted.add(uid)
        if uid and prop in (PCAB_PROP, NCRA_PROP):
            person_ability.add(uid)
        elif uid and prop == PTYP_PROP and (m := PERSON_TYPE_RE.search(blob)):
            person_type[uid] = m.group(1)
        if prop == PCTI_PROP:
            if uid:
                # Parse new_value and odvl separately so <null id="new_value"/> cases
                # (contract deletion) don't accidentally inherit the odvl Ttea as new club.
                nv_m = NEWVAL_TTEA_RE.search(blob)
                if nv_m and nv_m.group(1) != FREE_AGENT_TTEA:
                    uid_ttea[uid] = nv_m.group(1)
                od_m = ODVL_TTEA_RE.search(blob)
                if od_m and od_m.group(1) != FREE_AGENT_TTEA:
                    uid_prev_ttea[uid] = od_m.group(1)

        elif prop == PNTI_PROP:
            ns = NNAT_RE.findall(blob)
            if ns and uid:
                uid_nnat[uid] = int(ns[0])

        elif prop == PLHS_PROP:
            ts = TTEA_RE.findall(blob)
            cs = COMP_RE.findall(blob)
            ys = YEAR_RE.findall(blob)
            if ts and cs:
                t = ts[0]
                y = int(ys[0]) if ys else 0
                for c_s in cs:
                    c = int(c_s)
                    if c in COMP_NATION:
                        if t not in ttea_best_year or y > ttea_best_year[t]:
                            ttea_best_year[t] = y
                            ttea_nation[t]    = COMP_NATION[c]
                        break   # first recognised competition per record is enough

    elif rtype == "3" and prop == CDVI_PROP and uid:
        for c_s in COMP_RE.findall(blob):
            c = int(c_s)
            if c in COMP_NATION:
                club_uid_nation[uid] = COMP_NATION[c]
                break

    elif rtype == "3" and prop == CLHS_PROP and uid:
        cs = COMP_RE.findall(blob)
        ys = YEAR_RE.findall(blob)
        if ys and cs:
            comp = int(cs[0])
            if comp in COMP_NATION:
                year = int(ys[0])
                club_clhs_entries.setdefault(uid, {})[year] = comp

print(f"\nPass 1 done. {n:,} records scanned.")
print(f"  uid_ttea:        {len(uid_ttea):,}")
print(f"  uid_nnat:        {len(uid_nnat):,}")
print(f"  ttea_nation:     {len(ttea_nation):,}")
print(f"  club_uid_nation: {len(club_uid_nation):,}")

# Resolve uid → nation
uid_nation = {}

# Primary: the retro season's club (club_country.py: division lists, the club's own record, a player's career row).
# A club of a nation without its own file decides nothing: its persons go by nationality (Marques, at Nagoya Grampus, is in Brazil's file;
# user, 2026-12-27) and only those without a file of their own nationality stay for rest_of_world.
CLUB_NATION = {str(club): NNAT_NATION.get(nation, nation) for club, nation in save_club_nations.load().items()}
if not CLUB_NATION:
    print("  WARNING: save_club_nations.json missing (python -m retro2003.fm24_nations): the country of a club comes from the career "
          "rows of its players, and one wrong row takes the whole squad to another country")
# 2003/04: the club ids of the country's division lists too (Ttea = club id) - a club with no history row in a
# configured competition gave its foreign players to their nationality, i.e. to no built file (Spain 2026-12-22:
# Garaycochea, Cociancich, Arias, Toro Delgado)
ROSTER_NATION = {}
if DB.NAME == "2003":
    for path in glob.glob(DB.ref("rosters", "*.json")):
        with open(path, encoding="utf-8") as f:
            for clubs in (json.load(f).get("target") or {}).values():
                for club in clubs:
                    ROSTER_NATION.setdefault(str(club), os.path.basename(path)[:-5])
known_clubs = set(ttea_nation) | set(ROSTER_NATION)      # the clubs whose own records and deleted persons a file takes
moved = {t: nat for t, nat in ttea_nation.items() if club_country(t, ROSTER_NATION, CLUB_NATION, ttea_nation) != nat}
if moved:
    print(f"  {len(moved):,} clubs with a career row of another country's competition: the club's own nation kept")
ttea_nation = {t: club_country(t, ROSTER_NATION, CLUB_NATION, ttea_nation) for t in known_clubs | set(uid_ttea.values())}
# The same for a club's division: the port has seven clubs of Montenegro in Serbia's divisions (Sutjeska 401748, Zeta, Kom; one league in 2003/04, two
# nations in FM24), and their records would put them there (2027-01-01)
abroad = {}
for uid, nat in club_uid_nation.items():
    own = club_country(str(int(uid) // MULT), ROSTER_NATION, CLUB_NATION, {}) if int(uid) % MULT == 0 else None
    if own and own != nat:
        abroad[uid] = own
club_uid_nation.update(abroad)
if abroad:
    print(f"  {len(abroad):,} clubs in a division of another country: the club's own nation kept")
by_club = by_rest_club = 0
rest_club_persons = set()
for uid, ttea in uid_ttea.items():
    nat = ttea_nation.get(ttea)
    if nat in OWN_COUNTRIES:
        uid_nation[uid] = nat
        by_club += 1
    elif nat:
        rest_club_persons.add(uid)
        by_rest_club += 1

# Deleted persons without a new club: the FM21-base club (Pcti odvl) - the delete removes that old person,
# so the country of its old club owns it (Italy: Magnanelli and the other modern players the mod deletes).
# Only clubs of the configured competitions (user, 2026-12-05: fewer changes in the editor - with the save's
# club table Italy went from 293 to 3,023 deletes, mostly amateur/youth clubs); other deletes are in no file.
by_old_club = 0
for uid in person_deleted:
    prev = uid_prev_ttea.get(uid)
    if uid in uid_nation or not prev:
        continue
    nat = ttea_nation.get(prev) if prev in known_clubs else None
    if nat:
        uid_nation[uid] = owner_of(nat)
        by_old_club += 1

# Fallback: nationality (any nation id: one without a name belongs to rest_of_world)
for uid, nnat in uid_nnat.items():
    if uid not in uid_nation:
        uid_nation[uid] = owner_of(NNAT_NATION.get(nnat, nnat))

# Fallback 2: FM24's own nationality (else the FM19 save's), for base persons the source gives neither a club of a country with a file nor a
# nationality: Guardiola (1120), at a club of Qatar, was in no file and the Empty Database deletes him (user, 2026-12-27).
# Only those the source gives a club or a CA: of the others it changes a date or a former contract, or removes them (type 5), and a file
# with their records would bring modern persons back after the merge (Italy: 231 of 274)
SAVE_NAT_PATH = os.path.join(output_dir, "save_nationality.json")
by_save_nationality = 0
if os.path.exists(SAVE_NAT_PATH):
    with open(SAVE_NAT_PATH, encoding="utf-8") as f:
        save_nationality = json.load(f)
    in_the_season = {u for u in person_ability | set(uid_ttea) if person_type.get(u) != REMOVED_TYPE}
    for uid in (person_changed & in_the_season) - person_deleted - set(uid_nation):
        nid = save_nationality.get(uid)
        if nid:
            uid_nation[uid] = owner_of(NNAT_NATION.get(nid, nid))
            by_save_nationality += 1
else:
    print("  WARNING: save_nationality.json missing (python -m retro2003.fm24_nations): base persons without a nationality in the source "
          "may be in no file")
for uid in rest_club_persons - person_deleted:
    uid_nation.setdefault(uid, REST)
unassigned = sorted(u for u in person_changed if u not in uid_nation and u not in person_deleted and int(u) % MULT == 0)
with open(os.path.join(output_dir, "unassigned_persons.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(unassigned))

# Persons of the source whom a country's list adds under another id (silent_check finds them): in no file, as the source's records of any added player
ADDED_UNDER_ANOTHER_ID = {"3014401426940402928"}      # Emmanuel Olisadebe without a contract, by nationality in Poland's file; 710487 in Greece's list (2026-12-31)
for uid in ADDED_UNDER_ANOTHER_ID & set(uid_nation):
    uid_nation[uid] = "added by a country's list"

target_person_uids = frozenset(u for u, owner in uid_nation.items() if owner == TARGET)
unowned = [u for u in person_changed if u not in uid_nation and u not in person_deleted]
print(f"  owners: {by_club:,} by club, {by_old_club:,} deleted persons by their old club, {by_save_nationality:,} by FM24's nationality, rest "
      f"by the source's nationality ({by_rest_club:,} are at clubs of nations without a file); {len(unowned):,} persons with changes and no "
      f"owner (in no file)")


# Fix 1 — extend target_club_uids with Ttea-derived UIDs so we capture
# all type=3 club records (reputation, finances, history…) for clubs that
# have no Cdvi record in the patch (they were already in the correct division
# in FM 2021 base, so the patch records no change).
cdvi_club_uids = frozenset(u for u, nat in club_uid_nation.items() if nat in TARGET_NATIONS)
for ttea_str in known_clubs:
    nat = ttea_nation[ttea_str]
    ttea_uid = str(int(ttea_str) * MULT)
    if ttea_uid not in club_uid_nation:
        club_uid_nation[ttea_uid] = nat
target_club_uids = frozenset(u for u, nat in club_uid_nation.items() if nat in TARGET_NATIONS)

# Fix 2 — clubs in the FM21 base league rosters of this country (reference/<profile>/rosters/<country>.json,
# sortitoutsi). Clubs the mod touches only with records like Cext (extinct) are neither in a
# Cdvi nor referenced by a Ttea, and would be missed (e.g. Giana Erminio, extinct by the mod,
# stayed active in FM24's Serie C). The old Fix 2 (synthetic Cdvi/Cldi from the club's last
# Clhs row) was dropped: it invented divisions the mod never sets (Lucchese/Livorno/Monza → 34,
# Foggia → 38, all extinct competitions). the build reconciles divisions instead.
_rosters = DB.ref("rosters", f"{TARGET}.json")
roster_club_uids = frozenset()
if os.path.exists(_rosters):
    roster_club_uids = frozenset(str(c * MULT) for clubs in (json.load(open(_rosters, encoding="utf-8")).get("fm21") or {}).values()
                                 for c in clubs)
    target_club_uids = target_club_uids | roster_club_uids

# Competition entity UIDs — only captured for rtype=25 (avoids collision with nation IDs
# that share the same integer, e.g. comp 34=Serie C1/A and nation 34=Morocco).
target_comp_uids = frozenset(
    str(c * MULT) for c, nat in COMP_NATION.items() if nat in TARGET_NATIONS
)

# Nation entity UIDs — only captured for rtype=9 (NTRv/NWGv financial records).
target_nation_uids = frozenset(
    str(n * MULT) for n, nat in NNAT_NATION.items() if nat in TARGET_NATIONS
)

# Summary by nation
from collections import Counter
nat_counts = Counter(uid_nation.values())
print(f"\nuid_nation summary (top 15):")
for nat, cnt in nat_counts.most_common(15):
    marker = " <-- TARGET" if nat == TARGET else ""
    print(f"  {nat:15}  {cnt:>7,}{marker}")

print(f"\nPersons        : {len(target_person_uids):,}  ")
print(f"Clubs (cdvi)   : {len(cdvi_club_uids):,}")
print(f"Clubs (+ttea)  : {len(target_club_uids):,}  (+{len(target_club_uids) - len(cdvi_club_uids):,} via Ttea)")
print(f"Clubs (roster) : {len(roster_club_uids):,}  (FM21 league rosters, reference/<profile>/rosters/)")
print(f"Comp UIDs      : {len(target_comp_uids):,}  (competition entity records, rtype=25)")
print(f"Nation UIDs    : {len(target_nation_uids):,}  (nation financial records, rtype=9 only)", flush=True)

# ═══════════════════════════════════════════════════════════════════
# PASS 2 — write output file
# ═══════════════════════════════════════════════════════════════════
os.makedirs(output_dir, exist_ok=True)
out_path = os.path.join(output_dir, f"{TARGET}.xml")


def is_target(rtype, prop, uid, blob):
    if rtype == "55" and prop == ADDR_PROP:
        # Creation record: the outer uid is a constant (4294967297); the created
        # entity's uid is the nested (last) db_unique_id. Without this record the
        # editor drops every property record of a mod-created person/club.
        created = UID_RE.findall(blob)[-1]
        return created in target_person_uids or created in target_club_uids
    # base entities of every table share uid = id × MULT (club 826 Monaco = person 826): person uids only
    # select person records, club uids only club records (Monaco, Betis, Badajoz… were swallowed into the
    # Italy file through Italian persons with the same id)
    # (and competitions: persons 45/60/68 brought the Scottish, Portuguese and Spanish leagues' history in)
    if uid in target_person_uids and rtype not in ("3", "25", "9"):
        return True
    if uid in target_club_uids and rtype not in ("1", "25", "9"):
        return True
    if rtype == "25":
        # Direct competition entity records (uid IS the competition's own UID)
        if uid in target_comp_uids:
            return True
        # Competition HISTORY records: have their own UID but reference a TARGET
        # competition via an internal <integer id="competition" value="..."/> field.
        # This captures clearing/updating records (e.g. nulling out the record-goals
        # scorer) whose own UID is not the competition's entity UID.
        for c_s in COMP_RE.findall(blob):
            if int(c_s) in COMP_NATION and COMP_NATION[int(c_s)] in TARGET_NATIONS:
                return True
    # Nation financial records (rtype=9 only — NTRv/NWGv)
    if rtype == "9" and uid in target_nation_uids:
        return True
    # a record of a person of another file who only names one of this file: his owner has it. Two rows of Clarence Seedorf (Italy) that name his
    # brother Jurgen brought him into the Netherlands' file, and the build wrote him whole (2026-12-31)
    if rtype == "1" and uid_nation.get(uid, TARGET) != TARGET:
        return False
    for p in PERS_RE.findall(blob):
        if p in target_person_uids:
            return True
    return False


print(f"\nPass 2: writing {out_path}...", flush=True)

# header = source lines up to and including <list id="db_changes"> (16 lines in FM21, 22 in FM23)

written = skipped = 0
TOTAL_EST = DB.P.get("records_est", 1_141_867)   # approximate, for progress %

# Players of the Championship Manager 03/04 database, and young ones of FM13, that the retro does not have (cm0304_reader, young_reader): their
# records go to the end of the file; what the source says of the same ids (the mass deletes) is left out, in the file of every country:
# Joãozinho (19010554), a young player of Brazil, was deleted by Spain's file, where his old club is (2026-12-27)
extra_paths = [p for p in (os.path.join(output_dir, f"{TARGET}_{x}.xml") for x in ("cm0304", "young")) if os.path.exists(p)]
extra = "".join(open(p, encoding="utf-8").read() for p in extra_paths)
extra_uids = frozenset(u for x in ("cm0304", "young") for p in glob.glob(os.path.join(output_dir, f"*_{x}.xml"))
                       for u in UID_RE.findall(open(p, encoding="utf-8").read()))

with open(out_path, "w", encoding="utf-8") as out:

    # ── Header (copied verbatim up to <list id="db_changes">) ────
    with open(filepath, "r", encoding="utf-8", errors="replace") as src:
        for line in src:
            out.write(line)
            if '<list id="db_changes">' in line:
                break

    # ── Records ──────────────────────────────────────────────────
    for rtype, prop, uid, blob in stream_records(filepath):
        if not (rtype == "1" and uid in extra_uids) and is_target(rtype, prop, uid, norm_refs(blob)):
            out.write(with_own_ids(blob) + "\n")
            written += 1
        else:
            skipped += 1

        done = written + skipped
        if done % 200_000 == 0:
            pct = done * 100 / TOTAL_EST
            print(f"  {done:>9,} ({pct:.0f}%) | written={written:,}  skipped={skipped:,}",
                  flush=True)

    out.write(extra)
    if extra:
        print(f"  {len(set(UID_RE.findall(extra))):,} persons added from {" + ".join(map(os.path.basename, extra_paths))}")

    # ── Footer ───────────────────────────────────────────────────
    out.write("\t</list>\n</record>\n")

print(f"\nDone.")
print(f"  Written : {written:,} records")
print(f"  Skipped : {skipped:,} records")
print(f"  Output  : {out_path}")
