"""
references.py
References between records: persons, clubs and nations the FM24 base lacks or numbers in another way; the records of the nations.
"""
import collections
import json
import os
import re
import struct

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.record_ids import new_record_id
from retro2003.layer.records import ADDR_ID, MULT, UID_RE, prop_id, to_fm24


def drop_foreign_refs(out, stats):
    """Rows pointing at a person created in ANOTHER country's file (port-created: random hi, no ADDR here) cannot
    be written - each country is imported on its own (user's import 2026-12-12: Seedorf's favourite person
    = Jurgen Seedorf, Netherlands). Every record of that (entity, property) list is dropped."""
    created = set()
    for r in out:
        if 'value="1094992978"' in r[:400]:
            created.add(int(re.findall(r'db_unique_id" value="(\d+)"', r)[-1]))
    bad = set()
    for r in out:
        for v in re.findall(r'<large id="Pers" value="(\d+)"/>', r):
            if int(v) % MULT and int(v) not in created:
                m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r)
                bad.add((m.group(1), m.group(2)))
    if not bad:
        return out
    keep = []
    for r in out:
        m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and (m.group(1), m.group(2)) in bad:
            stats["records pointing at a person of another country's file dropped"] += 1
            continue
        keep.append(r)
    return keep


def rows_of_person_list(records: list[str]) -> list[tuple[int | None, list[int]]] | None:
    """The rows a created person's list ends with: (person's uid or None, the positions of the records that make the row). None = a delete, a clear
    or a change of a row nobody added: not followed."""
    named = re.compile(r'id="Pers" value="(\d+)"')
    rows: list[list] = []
    for n, r in enumerate(records):
        op = re.search(r'id="lsop" value="(\d)"', r)
        new, _, old = r.partition('<record id="olvl">')
        if op and op[1] == "0":
            rows.append([None, [n]])
            continue
        was, now = ([int(v) if int(v) >= MULT else int(v) * MULT for v in named.findall(x)] for x in (old, new))
        row = next((x for x in reversed(rows) if x[0] == (was[0] if was else None)), None)
        if not op or op[1] != "1" or row is None:
            return None
        row[0] = now[0] if now else row[0]
        row[1].append(n)
    return [(person, positions) for person, positions in rows]


def lists_of_deleted(out: list[str], stats: collections.Counter) -> list[str]:
    """The favourite / disliked persons of somebody the file creates, when a row names a person the file deletes: the row stays blank and the
    later changes of it fail (Jurgen Seedorf, whose list the port fills with 856032, deleted; 2026-12-31). That row goes and the others stay
    of persons the merge has, but for one named by an <integer>, whose row is blank too (person_lists.port_person_refs:
    Clarence Seedorf, of Italy's file); a list that cannot be followed goes whole."""
    key = re.compile(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    props = {prop_id("Pfvp"), prop_id("Pdsp")}
    gone = {int(UID_RE.search(r).group(1)) for r in out if f'"property" value="{prop_id("DELE")}"' in r[:400]
            and '"database_table_type" value="1"' in r[:120]}
    created = {UID_RE.findall(r)[-1] for r in out if f'"property" value="{ADDR_ID}"' in r[:400]}
    lists = collections.defaultdict(list)
    for n, r in enumerate(out):
        if (m := key.search(r[:400])) and m[2] in props and m[1] in created and int(m[1]) % MULT:
            lists[m.groups()].append(n)
    drop = set()
    for positions in lists.values():
        records = [out[n] for n in positions]
        if not gone & {int(v) if int(v) >= MULT else int(v) * MULT for r in records for v in re.findall(r'id="Pers" value="(\d+)"', r)}:
            continue
        rows = rows_of_person_list(records)
        if rows is None:
            drop.update(positions)
        else:
            nobody = gone | {int(v) * MULT for r in records for v in re.findall(r'<integer id="Pers" value="(\d+)"', r.partition('<record id="olvl">')[0])}
            drop.update(positions[n] for person, own in rows if person in nobody for n in own)
    if drop:
        stats["person lists of a created person: records of a row that names a deleted one dropped"] += len(drop)
    return [r for n, r in enumerate(out) if n not in drop]


def late_person_refs_last(out, stats):
    """Person lists naming a person the file creates further down go to the end of the file: the editor refuses the
    row (Eddy Baggio's favourite, Roberto, created 68,000 records later: 2 failures; Roberto's row naming Eddy,
    created before, passes - user's import 2026-12-23)."""
    ref = re.compile(r'<large id="Pers" value="(\d+)"/>')
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    born = {UID_RE.findall(r)[-1]: i for i, r in enumerate(out) if f'"property" value="{ADDR_ID}"' in r[:400]}
    late = set()
    for i, r in enumerate(out):
        if 'id="Pers"' in r and 'id="lsop"' in r and any(born.get(v, -1) > i for v in ref.findall(r)):
            m = key.search(r[:400])
            if m:
                late.add(m.groups())
    if not late:
        return out
    first, last = [], []
    for r in out:
        m = key.search(r[:400])
        (last if m and m.groups() in late else first).append(r)
    stats["person lists naming a person created later → end of the file"] = len(late)
    return first + last


OLVL_REF_RE = re.compile(r'<integer id="(competition|stad|Ttea|Nnat|city|Cclu|Pers|lang)" value="(\d+)"/>')


def olvl_large_refs(out, stats):
    """Entity refs inside olvl as <large> (the FM24 rule; FM19-era rows the port copied keep FM19's <integer>
    form: the 2026-12-12 import failed every reserve-team edit with it - Juve Stabia, Cosenza... - and passed
    every one with <large>). uid = the one the file uses for that id elsewhere, else id x MULT."""
    seen = {}
    for r in out:
        for k, v in re.findall(r'<large id="(\w+)" value="(\d+)"/>', r):
            seen.setdefault((k, int(v) & 0xFFFFFFFF), int(v))
    res = []
    for r in out:
        i = r.find('<record id="olvl">')
        if i >= 0 and OLVL_REF_RE.search(r, i):
            def big(m):
                stats[f"olvl refs: <integer {m.group(1)}> → <large>"] += 1
                return f'<large id="{m.group(1)}" value="{seen.get((m.group(1), int(m.group(2))), int(m.group(2)) * MULT)}"/>'
            r = r[:i] + OLVL_REF_RE.sub(big, r[i:])      # after the olvl: only version / db_random_id
        res.append(r)
    return res


CSRS_PROP = int.from_bytes(b"CSrs", "big")


def csrs_fm19_base_ops(out, stats):
    """Reserve teams to create (CSrs): the FM19 copies (version <= 2961) of edits / deletes of base rows (before
    the list's first add or clear) name FM19's rows - 2026-12-12 import: Union Brescia, Giana, Imolese, Olbia,
    Pisa... all failed (with <large> refs too). Structure follows FM23 / FM24 (merge_rules.md) → dropped; FM24's
    reserve teams stay. The port's own ops (3029 / 3507) are kept."""
    started, res = set(), []
    for r in out:
        if f'<unsigned id="property" value="{CSRS_PROP}"/>' in r[:400]:
            u = UID_RE.search(r).group(1)
            op = re.search(r'<integer id="lsop" value="(\d)"', r)
            op = op.group(1) if op else "?"
            if op in ("0", "3"):
                started.add(u)
            elif op in ("1", "2") and u not in started and int(re.search(r'id="version" value="(\d+)"', r).group(1)) <= 2961:
                stats["club CSrs: FM19 copy of a base-row edit / delete dropped"] += 1
                continue
        res.append(r)
    return res


def successor_refs(country, out, stats):
    """References to clubs absent from FM24 → the FM24 successor (rosters json "successor"); the absent club's
    own records are left (they name nothing in FM24). "contract_successor": the extinct club is in FM24 as well, so the
    past stays with it and only the contracts go to the club that plays the 2003/04 season (Rushden & Diamonds)."""
    try:
        with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
            rosters = json.load(f)
    except FileNotFoundError:
        return out
    succ = rosters.get("successor") or {}
    contract, pcti = rosters.get("contract_successor") or {}, f'"property" value="{prop_id("Pcti")}"'
    for i, r in enumerate(out):
        if contract and pcti in r[:400] and '"database_table_type" value="1"' in r[:120]:
            new_value, sep, before = r.partition('id="odvl"')
            for old, new in contract.items():
                new_value = new_value.replace(f'id="Ttea" value="{old}"', f'id="Ttea" value="{new}"')
                new_value = new_value.replace(f'id="Ttea" value="{int(old) * MULT}"', f'id="Ttea" value="{int(new) * MULT}"')
                new_value = new_value.replace(f'id="DBID" value="{old}"', f'id="DBID" value="{new}"')
            if new_value + sep + before != r:
                out[i] = new_value + sep + before
                stats["contracts of an extinct club → the club that plays its season"] += 1
    if not succ:
        return out
    # a club the port created has a random high half: its large is not id x MULT (2000230155, Panathinaikos' stand-in, 2026-12-30)
    larges = {old: {old_uid} for old, old_uid in ((int(o), int(o) * MULT) for o in succ)}
    for r in out:
        for v in re.findall(r'<large id="(?:Ttea|Cclu|team|club)" value="(\d+)"', r):
            if int(v) & 0xFFFFFFFF in larges:
                larges[int(v) & 0xFFFFFFFF].add(int(v))
    res = []
    for r in out:
        r2 = r
        for old, new in succ.items():
            old, new = int(old), int(new)
            if str(old) not in r2 and not any(str(v) in r2 for v in larges[old]):
                continue
            head = re.search(r'<large id="db_unique_id" value="(\d+)"', r2)
            if head and int(head.group(1)) == old * MULT:
                continue
            r2 = re.sub(rf'(<large id="(?:Ttea|Cclu|team|club)" value=")(?:{'|'.join(map(str, sorted(larges[old])))})("/>(\s*<integer id="DBID" value="){old}")?',
                        lambda m: f'{m.group(1)}{new * MULT}' + (f'"/>{m.group(3)}{new}"' if m.group(2) else ""), r2)       # without a DBID the end stays
            r2 = re.sub(rf'(<integer id="(?:Ttea|Cclu|team|club)" value="){old}"', rf'\g<1>{new}"', r2)
        if r2 != r:
            stats["references to clubs absent from FM24 → successor"] += 1
        res.append(r2)
    return res


def rivals_unchanged(out: list[str], stats: collections.Counter) -> list[str]:
    """Without the rival rows (Crvc) that set the club the row already has. The port turns the rival Panathinaikos into its stand-in 2000230155
    and back; with the stand-in, which FM24 lacks, the way back failed for AEK, Olympiacos and PAOK (Greece's import, 2026-12-30), and
    `successor_refs` leaves both changes with Panathinaikos on the two sides."""
    crvc, club = f'"property" value="{prop_id("Crvc")}"', re.compile(r'id="Cclu" value="(\d+)"')
    res = []
    for r in out:
        if crvc in r[:400] and 'id="lsop" value="1"' in r:
            new, _, old = r.partition('<record id="olvl">')
            now, before = club.search(new), club.search(old)
            if now and before and int(now[1]) & 0xFFFFFFFF == int(before[1]) & 0xFFFFFFFF:
                stats["rivals: change to the club the row has dropped"] += 1
                continue
        res.append(r)
    return res


def _bands(v) -> bool:
    """20 amounts by reputation band: rising, but for the highest bands a nation leaves empty (0: Belgium and Scotland, from
    161 and 151) and one lower amount between two (Mexico: 22,853 then 9,141; both 2027-01-01)."""
    used = list(v)
    while used and used[-1] == 0:
        used.pop()
    return sum(x > y for x, y in zip(used, used[1:])) <= 1


def fm24_nation_values(nation):
    """FM24's stored transfer values / weekly wages of a nation by reputation band, from the installed database (table_9.dat):
    [u8 20][20 x u32 NTRv][u8 20][20 x u32 NWGv] before the nation's closing [u32 position][u32 id][u32 id]
    (docs/formats/fm24_save.md; equal to the editor's screens of Italy and Spain). They stand 233 to 600 bytes before it;
    a record's start is not always found, and further back stand the values of another nation (160, 2027-01-01)."""
    from retro2003 import fm24_club_history as F24
    x = next(iter(F24.server_tables(F24.FM24_DB, ["table_9.dat"]).values()))
    end = [m.start() for m in re.finditer(re.escape(struct.pack("<II", nation, nation)), x)]
    if len(end) != 1:
        raise SystemExit(f"nation {nation}: {len(end)} records in FM24's nation table, 1 expected")
    previous = struct.pack("<I", struct.unpack_from("<I", x, end[0] - 4)[0] - 1)          # closes the previous nation
    start = max(m.start() for m in re.finditer(b"(?s)" + re.escape(previous) + rb"(.{4})\1", x[:end[0]]) if any(m.group(1)))
    for m in re.finditer(rb"(?s)(?=\x14(.{80})\x14(.{80}))", x[max(start, end[0] - 600):end[0]]):
        v = struct.unpack("<40I", m.group(1) + m.group(2))
        if _bands(v[:20]) and _bands(v[20:]) and max(v[20:]) < max(v[:20]) > 10_000:
            return {"NTRv": v[:20], "NWGv": v[20:]}
    return None


def nation_records(country, stats):
    """The nation's own values. Transfer values (NTRv) / weekly wages (NWGv) by reputation band: the FM19 original sets
    them for 2003 (Italy 19 sets: 191-200 transfer 85,000,000 → 55,000,000, wage 245,000 → 100,000), the FM23 port lost
    them (user 2026-12-12: "detalhes que só o mod original trata"); olvl = FM24's stored value (fm24_nation_values).
    Reputation: from reference/2003/nations/<country>.json. Written in FM24 form: every nation record that FM24 itself
    wrote has table type 10. The FM19 records are cached in <country>_fm19_nation_tables.json."""
    d = json.load(open(DB.ref("nations", f"{country}.json"), encoding="utf-8"))
    nation_uid = d["nation"] * MULT
    props = {int.from_bytes(x, "big"): x.decode() for x in (b"NTRv", b"NWGv")}
    cache = DB.src(f"{country}_fm19_nation_tables.json")
    if os.path.exists(cache):
        rows = json.load(open(cache, encoding="utf-8"))
    else:
        rx = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"/>')
        rows = []
        for r in H.records(DB.VALIDATION_XML):
            m = rx.search(r, 0, 400)
            if m and int(m.group(1)) == nation_uid and int(m.group(2)) in props:
                v = re.search(r'<integer id="value" value="(\d+)"/>\s*<integer id="lsop" value="1"/>\s*'
                              r'<record id="olvl">\s*<integer id="value" value="(\d+)"/>\s*<integer id="repu" '
                              r'value="(\d+)"', r)
                if v:
                    rows.append([props[int(m.group(2))], int(v.group(3)), int(v.group(1))])
        json.dump(rows, open(cache, "w"))

    def record(prop, new):
        return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="10"/>',
                          f'\t\t\t<large id="db_unique_id" value="{nation_uid}"/>',
                          f'\t\t\t<unsigned id="property" value="{int.from_bytes(prop.encode(), "big")}"/>', *new,
                          '\t\t\t<integer id="version" value="3569"/>',
                          f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])
    out, state = [], fm24_nation_values(d["nation"]) if rows else {}
    if rows and not state:
        stats["nation tables: not found in FM24's database - skipped"] += 1
        rows = []
    state = {k: list(v) for k, v in state.items()} if rows else {}
    for name, repu, value in rows:
        out.append(record(name, [
            '\t\t\t<record id="new_value">', '\t\t\t\t<unsigned id="id" value="1986096245"/>',
            f'\t\t\t\t<integer id="value" value="{value}"/>', '\t\t\t\t<integer id="lsop" value="1"/>',
            '\t\t\t\t<record id="olvl">', f'\t\t\t\t\t<integer id="value" value="{state[name][repu]}"/>',
            f'\t\t\t\t\t<integer id="repu" value="{repu}"/>', "\t\t\t\t</record>", "\t\t\t</record>"]))
        state[name][repu] = value
        stats[f"nation tables (FM19 original): {name} sets"] += 1
    if d.get("reputation"):
        out.append(record("Nrep", [f'\t\t\t<integer id="new_value" value="{d["reputation"]}"/>']))
        stats["nation reputation (Nrep)"] += 1
    return out


def national_history_deletes(country, stats):
    """National team results after 2003 (Tchl) deleted, the rows FM24's installed database has
    (retro2003.fm24_national_history; user 2026-12-22 and 2026-12-25). Nations are table type 10 in FM24."""
    nation = json.load(open(DB.ref("nations", f"{country}.json"), encoding="utf-8"))["nation"]
    rows = json.load(open(DB.src(f"{country}_national_history.json"), encoding="utf-8"))
    stats["national team results after 2003 deleted (installed database)"] = len(rows)
    simple = lambda kind, k, v: f'<null id="{k}"/>' if v is None else f'<{kind} id="{k}" value="{v}"/>'

    def ref(k, field, v):
        return [f'<null id="{k}"/>'] if v is None else [f'<record id="{k}">', f'\t<integer id="{field}" value="{v}"/>', "</record>"]

    out = []
    for r in rows:
        old = [*ref("tchc", "competition", r["competition"]), simple("unsigned", "start_year", r["start_year"]),
               simple("unsigned", "edyr", r["edyr"]), *ref("mstn", "stgn", r["mstn"]), *ref("sstn", "stgn", r["sstn"]),
               simple("integer", "dbrt", r["dbrt"]), *ref("cquf", "competition", r["cquf"]), simple("integer", "posi", r["posi"]),
               *ref("tcop", "Ttea", r["tcop"])]
        out.append(to_fm24("\n".join(
            ["\t\t<record>", '\t\t\t<integer id="database_table_type" value="10"/>',
             f'\t\t\t<large id="db_unique_id" value="{nation * MULT}"/>', f'\t\t\t<unsigned id="property" value="{TCHL_ID}"/>',
             '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="lsop" value="2"/>', '\t\t\t\t<record id="olvl">',
             *("\t\t\t\t\t" + x for x in old), "\t\t\t\t</record>", "\t\t\t</record>",
             '\t\t\t<integer id="version" value="2640"/>',
             f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])))
    return out


TCHL_ID = str(int.from_bytes(b"Tchl", "big"))
