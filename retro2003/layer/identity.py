"""
identity.py
Names, nationality and creation: what the merge would lose of a base person, and the persons no record creates.
"""
from xml.sax.saxutils import quoteattr
import collections
import json
import os
import re

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.persons import ORPHAN_ABSENT
from retro2003.layer.records import ADDR_ID, DELE_ID, MULT, NATI_COL, NTIN_COL, PNRS_ID, UID_RE, shift_new_value_date, to_fm24

FM23_TO_FM24_YEARS = DB.DATE_SHIFT_YEARS

IDENT_PROPS = {"Pfna": "1348890209", "Psna": "1349742177", "Pcna": str(int.from_bytes(b"Pcna", "big")),
               "Pnti": "1349416041", "Pcbi": "1348690537"}

# port typos in surnames FM13 has right (user 2026-12-22); before the merge of duplicates: Abruzzesse hid a second
# Giuseppe Abruzzese (3801814: same birth date, club, CA / PA)
SURNAME_FIX = {
    606092558227635673: ("Abruzzesse", "Abruzzese"),
    650727365985868883: ("Cacciagla", "Cacciaglia"),
    1762077852069960811: ("Gentillini", "Gentilini"),
    3596073038562972: ("Sars", "Sarr"),          # Mohamed Sarr 837276, Sarr in FM13, FM 2008 and CM 03/04 (user 2026-12-25)
}
# low id of a person FM24 does not have, named in relation lists → the file's person, None = row dropped (user's
# Italy import 2026-12-22)
PERSON_REF_FIX = {
    1915386331: 1270587255283826674,      # Roberto Baggio, FM19's id → the re-created person (Eddy's favourite)
    2000190: None,                        # Diego Maradona (his son's favourite)
}


def fix_surnames(out, stats):
    res = []
    for r in out:
        if 'property" value="1349742177"' in r[:400]:
            old, new = SURNAME_FIX.get(int(UID_RE.search(r).group(1)), (None, None))
            if old and f'id="new_value" value="{old}"' in r:
                r = r.replace(f'id="new_value" value="{old}"', f'id="new_value" value="{new}"')
                stats["surname typos of the port fixed"] += 1
        res.append(r)
    return res


def fix_person_refs(out, stats):
    ref = re.compile(r'<(?:integer|large) id="Pers" value="(\d+)"/>')
    low = {str(v): i for i in PERSON_REF_FIX for v in (i, i * MULT)}

    def entity_list(r):
        m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        return m.groups() if m else None
    drop = {entity_list(r) for r in out for v in ref.findall(r) if v in low and PERSON_REF_FIX[low[v]] is None}
    res = []
    for r in out:
        if drop and entity_list(r) in drop:
            stats["lists naming a person FM24 lacks dropped"] += 1
            continue
        if any(v in low for v in ref.findall(r)):
            r = ref.sub(lambda m: f'<large id="Pers" value="{PERSON_REF_FIX[low[m.group(1)]]}"/>'
                        if m.group(1) in low else m.group(0), r)
            stats["person references → the file's person"] += 1
        res.append(r)
    return res


def create_absent_persons(country, out, stats):
    """Base persons of the file FM24 does not have (not in the FM24 save, not among the Empty Database's
    deletes - Buffon 11133: user's import 2026-12-12, the editor made him on his first change, a nameless
    retired person under a new id): a creation record (ADDR, dcty 2 with player data, else 1) right before
    the person's first record, as the 2001/02 project's promoted persons (Assunção). An ADDR on a person that
    exists does nothing."""
    sq = DB.src(f"{country}_fm23_squad_check.json")
    SQUAD_MISSING.update({x["uid"]: x["person"] for x in json.load(open(sq, encoding="utf-8"))
                          if x.get("person")} if os.path.exists(sq) else {})
    ident = DB.src(f"{country}_fm24_identity.json")
    ident24 = set(json.load(open(ident, encoding="utf-8"))) if os.path.exists(ident) else set()
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    first, player, dele = {}, set(), set()
    pdata = {str(int.from_bytes(x, "big")) for x in (b"Plhs", b"PCAB", b"PPAB")}
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if u % MULT:
            continue
        first.setdefault(u, n)
        if prop == "1145392197":
            dele.add(u)
        if prop in pdata or int(prop).to_bytes(4, "big")[:2] == b"PD":
            player.add(u)
    # the Empty Database's deletes too (user's merged editor 2026-12-15: Chiellini 831079, Quagliarella 6100739,
    # Nedved 8440 absent - FM24 retired them under new ids, Nedved = retired person 2002041317, so their old ids
    # are not re-created by the merge); an ADDR on a person that exists does nothing
    absent = {u for u in first if u not in dele and str(u // MULT) not in ident24}
    # absent orphans (records that applied to nobody in the port's game) with no name in any source: the port
    # re-created them under other ids (41 of Italy's 47 have a port creation with the same birth date -
    # Chiumento 837115) → dropped, never created (user 2026-12-12: list of created persons)
    f19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))
    p23 = DB.src(f"{country}_fm23_names.json")
    f23 = json.load(open(p23, encoding="utf-8")) if os.path.exists(p23) else {}
    named = {int(m.group(1)) for r in out for m in [key.search(r[:400])]
             if m and m.group(2) in (IDENT_PROPS["Pfna"], IDENT_PROPS["Psna"], IDENT_PROPS["Pcna"])}
    ghost = {u for u in absent if u // MULT in ORPHAN_ABSENT and u not in named and str(u // MULT) not in f23
             and not ((f19.get(str(u // MULT)) or {}).get("Psna") or (f19.get(str(u // MULT)) or {}).get("Pcna"))}
    # the few without a copy anywhere in the port are created with FM 2008's name (Emerson Pereira 308073, user 2026-12-28)
    named08 = fm08_names(country)
    saved = {u for u in ghost if str(u // MULT) in named08}
    ghost -= saved
    stats["absent orphans without a copy: named by FM 2008"] += len(saved)
    if ghost:
        out = [r for r in out if not ((m := key.search(r[:400])) and int(m.group(1)) in ghost)]
        stats["absent orphans without a name anywhere: persons dropped"] = len(ghost)
        first = {}
        for n, r in enumerate(out):
            m = key.search(r[:400])
            if m:
                first.setdefault(int(m.group(1)), n)
    want = {first[u]: u for u in absent - ghost}
    res = []
    for n, r in enumerate(out):
        if n in want:
            u = want[n]
            res.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="55"/>',
                '\t\t\t<large id="db_unique_id" value="4294967297"/>', f'\t\t\t<unsigned id="property" value="{ADDR_ID}"/>',
                '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="database_table_type" value="1"/>',
                f'\t\t\t\t<unsigned id="dcty" value="{2 if u in player else 1}"/>',
                f'\t\t\t\t<large id="db_unique_id" value="{u}"/>', "\t\t\t</record>",
                '\t\t\t<integer id="version" value="3569"/>',
                f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"]))
            stats["base persons absent from FM24: creation record (ADDR) added"] += 1
            ABSENT_CREATED.add(u)
        res.append(r)
    return absent_person_fill(country, res, stats)


def fm08_names(country: str) -> dict[str, dict]:
    """{person id: {Pfna, Psna, Pcna, Pnti}} of retro2003/fm08_names.py; empty before its first run."""
    path = DB.src(f"{country}_fm08_names.json")
    if not os.path.exists(path):
        print(f"  FM 2008 names: {path} missing - run python -m retro2003.fm08_names {country}")
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


ABSENT_CREATED = set()
SQUAD_MISSING = {}      # uid → FM23-save person: under contract in the port's game, never named by the file


def absent_person_fill(country, out, stats):
    """The persons create_absent_persons creates start EMPTY in FM24 (Buffon, user's import 2026-12-12: no
    height, no birth city, not declared for his nation): every field the file does not write comes from the
    FM19 save (2003 values, same id) - ethnicity / hair / skin, personality, height / weight, reputations,
    positions, international caps (+ declared for the nation, PnrI 83), attributes, heritage nation; birth
    city / nationality where the FM19 index maps (identity_fm19). Records go after the person's last one."""
    from fmretro import person_builder as PB
    f19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    have, last = collections.defaultdict(set), {}
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if m and int(m.group(1)) in ABSENT_CREATED:
            have[int(m.group(1))].add(int(m.group(2)).to_bytes(4, "big").decode("latin1"))
            last[int(m.group(1))] = n
    nat_map = IDENT_MAPS.get("Pnti", {})
    add = {}
    p23 = DB.src(f"{country}_fm23_names.json")
    f23 = json.load(open(p23, encoding="utf-8")) if os.path.exists(p23) else {}
    p23p = DB.src(f"{country}_fm23_persons.json")
    fm23 = json.load(open(p23p, encoding="utf-8")) if os.path.exists(p23p) else {}
    squad, named08 = SQUAD_MISSING, fm08_names(country)
    for u in ABSENT_CREATED | set(squad):
        pid = str(u // MULT)
        p19 = dict(f19.get(pid) or {})
        for k, ik in (("Pnti", "Pnti_index"), ("Pcbi", "Pcbi_index")):
            p19[k] = IDENT_MAPS.get(k, {}).get(p19.get(ik))
        # the port's own game first (FM23 save, fm23_save_reader.py: the 2003 world as the port has it), the
        # FM19 save for what it lacks (orphans of group B are only there; hair colour only there)
        p23 = squad.get(u) or fm23.get(pid) or {}
        p = dict(p19)
        for k, v in p23.items():
            if v not in (None, {}, "") and not (k in ("Pfna", "Psna", "Pcna") and (p19.get("Psna") or p19.get("Pcna"))):
                p[k] = v
        if not (p.get("Psna") or p.get("Pcna")) and pid in f23:
            p.update(dict(zip(("Pfna", "Psna", "Pcna"), f23[pid])))   # names: FM23 save (Filipe da Costa)
        if not (p.get("Psna") or p.get("Pcna")) and pid in named08:       # Emerson Pereira: in no save
            p.update({k: v for k, v in named08[pid].items() if v and not p.get(k)})
        if not p:
            continue
        b, h = PB.Builder(u), have[u]
        if u in squad:      # never named by the file: creation + identity + contract (Sora: Baldini, Battisti)
            b.out.append(addr_record(u, 2))
            # they EXIST in FM24's default database (Empty Database deletes them), there as non-players: the
            # ADDR does nothing and every player field failed (Baldini: 73 of 94, user 2026-12-12) - person type
            # 2 first, as the port writes it for Buffon
            if p.get("rtype") in (2, 3) and "Ptyp" not in h:
                b.integer("Ptyp", 2, 0)
            if p.get("Pdob"):
                b.date("Pdob", p["Pdob"])
            c = p.get("contract") or {}
            if c.get("Ttea"):
                b.ref("Pcti", "Ttea", c["Ttea"])
                b.date("Pcex", c["Pcex"])
                b.date("Pcjd", c["Pcjd"])
        for prop in ("Pfna", "Psna", "Pcna"):          # absent orphans (identity_fm19 skips them): Fernando Couto
            if p.get(prop) and prop not in h:
                b.string(prop, p[prop])
        for prop, f in (("Pnti", "Nnat"), ("Pcbi", "city")):
            if p.get(prop) and prop not in h:
                b.ref(prop, f, p[prop])
        for prop, odvl in (("Peth", -1), ("Phcl", 0), ("Pskt", -1)):
            if p.get(prop) is not None and prop not in h:
                b.integer(prop, p[prop], odvl)
        for prop, v in (p.get("personality") or {}).items():
            if prop not in h:
                b.integer(prop, v, 10)
        for prop in ("Phes", "Pwes", "PCAB", "PPAB"):
            # 0 = not set (FM23: 555 of 1,062 players have no weight - the game generates it; Filipe da Costa)
            if p.get(prop) and prop not in h:
                b.integer(prop, p[prop])
        for prop in ("PCRP", "PHRP", "PWRP"):
            if p.get(prop) is not None and prop not in h:
                b.integer(prop, round(p[prop]))
        pos = dict(p.get("positions") or {})
        if p.get("Pgoa") is not None:
            pos["Pgoa"] = p["Pgoa"]
        for prop, v in pos.items():
            if prop not in h:
                b.integer(prop, 0 if v == 1 else v)
        intl = p.get("international") or {}
        for prop, v in intl.items():
            if v and prop not in h:
                b.rec(prop, [f'<integer id="new_value" value="{v}"/>', '<unsigned id="odvl" value="0"/>'])
        if (intl.get("Piap") or intl.get("Puia")) and "PnrI" not in h:
            b.integer("PnrI", 83)                       # declared for his nation (person_builder: 83)
        for group in ("attributes_ca_shifted_1_100", "attributes_non_ca_1_100"):
            for prop, v in (p.get(group) or {}).items():
                if prop not in h:
                    b.attribute(prop, PB.to20(v))
        if "Phgn" not in h:
            for x in p.get("relations") or []:
                if x["list"] == "Phgn" and x["extra"] != 255 or x["list"] != "Phgn":
                    continue
                idx = int(x["raw"][:8], 16).to_bytes(4, "big")[::-1]
                nat = nat_map.get(int.from_bytes(idx, "big"))
                if nat:
                    b.list_row("Phgn", {"nati": nat, "hgty": 1})
        if b.out:
            add[u] = [shift_new_value_date(to_fm24(r), FM23_TO_FM24_YEARS) if u in squad else to_fm24(r)
                      for r in b.out]
            stats["absent persons: fields filled (FM23 save, then FM19 save)"] += len(b.out)
            if u in squad:
                stats["persons of the port's squads the file never names: created (FM23 save)"] += 1
    res = []
    at = {last[u]: u for u in add if u in last}
    for n, r in enumerate(out):
        res.append(r)
        if n in at:
            res.extend(add[at[n]])
    for u in add:
        if u not in last:
            res.extend(add[u])
    return res


def addr_record(u, dcty):
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="55"/>',
        '\t\t\t<large id="db_unique_id" value="4294967297"/>', f'\t\t\t<unsigned id="property" value="{ADDR_ID}"/>',
        '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="database_table_type" value="1"/>',
        f'\t\t\t\t<unsigned id="dcty" value="{dcty}"/>', f'\t\t\t\t<large id="db_unique_id" value="{u}"/>',
        "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
        f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
        '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"])


def persons_without_creation(country, out, stats):
    """Port-created persons (random uid) the file changes but no layer creates (user 2026-12-22). With a name in the
    file and alive in the port's FM23 save (Graziano, Canella): creation record before the first change, plus the
    nationality of the save when the file has none. The others (1-13 records, no name: leftovers of persons no
    version creates) are dropped."""
    d23 = json.load(open(DB.src(f"{country}_fm23_created_persons.json"), encoding="utf-8"))
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    created, props = set(), collections.defaultdict(set)
    for r in out:
        if f'value="{ADDR_ID}"' in r[:400]:
            created.add(int(UID_RE.findall(r)[-1]))
        elif m := key.search(r[:400]):
            props[int(m.group(1))].add(m.group(2))
    lost = {u for u in props if u % MULT and u not in created and DELE_ID not in props[u]}
    make = {u for u in lost if IDENT_PROPS["Psna"] in props[u] and (d23.get(str(u)) or {}).get("Psna")}
    res, done = [], set()
    for r in out:
        m = key.search(r[:400])
        u = int(m.group(1)) if m else None
        if u in lost and u not in make:
            stats["persons no layer creates: record dropped"] += 1
            continue
        if u in make and u not in done:
            done.add(u)
            sp = d23[str(u)]
            res.append(addr_record(u, 2 if sp.get("rtype") == 2 else 1))
            print(f"  created (the port has no creation record): {u} {sp.get('Pfna')} {sp['Psna']}")
            if IDENT_PROPS["Pnti"] not in props[u] and sp.get("Pnti"):
                res.append(to_fm24("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                    f'\t\t\t<large id="db_unique_id" value="{u}"/>',
                    f'\t\t\t<unsigned id="property" value="{IDENT_PROPS["Pnti"]}"/>', '\t\t\t<record id="new_value">',
                    '\t\t\t\t<unsigned id="id" value="1853322860"/>',
                    f'\t\t\t\t<integer id="Nnat" value="{sp["Pnti"]}"/>', "\t\t\t</record>",
                    '\t\t\t<integer id="version" value="3569"/>',
                    f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])))
        res.append(r)
    stats["persons no layer creates: created"] = len(make)
    stats["persons no layer creates: persons dropped"] = len(lost) - len(make)
    return res


WRITE_PNRS = False


def identity_records(country, out, stats):
    """Identity of the FM24-base persons of the file (fm24_identity.py → <country>_fm24_identity.json): the
    merge with the Empty Database creates the persons it deletes anew with only the fields the file carries
    (user's tests 2026-12-10: Montella without a name, Samuel / Dellas / Tomic / Chivu Italian, birth city
    wrong). Every field no record of the file sets is written with odvl = the same value (names test OK)."""
    path = DB.src(f"{country}_fm24_identity.json")
    if not os.path.exists(path):
        return []
    have, uids = set(), set()
    for r in out:
        m = re.search(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and '"database_table_type" value="1"' in r[:120]:
            have.add((int(m.group(1)), m.group(2)))
            uids.add(int(m.group(1)))
    new = []
    # persons the file deletes (DELE): identity changes on them fail (user's import 2026-12-12: Rincón,
    # Berisha... 4 failed changes each)
    deleted = {u for u, prop in have if prop == "1145392197"}
    for pid, v in json.load(open(path, encoding="utf-8")).items():
        u = int(pid) * MULT
        if u not in uids or u in deleted:
            stats["identity: skipped, person deleted by the file"] += u in deleted
            continue
        for k, prop in IDENT_PROPS.items():
            if v.get(k) is None or (u, prop) in have:
                continue
            if k in ("Pnti", "Pcbi"):
                f = "Nnat" if k == "Pnti" else "city"
                val = (f'\t\t\t<record id="new_value">\n\t\t\t\t<unsigned id="id" value="1853322860"/>\n'
                       f'\t\t\t\t<integer id="{f}" value="{v[k]}"/>\n\t\t\t</record>')
                odvl = (f'\t\t\t<record id="odvl">\n\t\t\t\t<unsigned id="id" value="1868854892"/>\n'
                        f'\t\t\t\t<integer id="{f}" value="{v[k]}"/>\n\t\t\t</record>')
            else:
                val = f'\t\t\t<string id="new_value" value={quoteattr(v[k])}/>'
                odvl = f'\t\t\t<string id="odvl" value={quoteattr(v[k])}/>'
            rec = "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                              f'\t\t\t<large id="db_unique_id" value="{u}"/>',
                              f'\t\t\t<unsigned id="property" value="{prop}"/>', val,
                              '\t\t\t<integer id="version" value="3569"/>',
                              f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                              odvl, "\t\t</record>"])
            new.append(to_fm24(rec))
            stats[f"identity (FM24 save): {k} written"] += 1
        # (FM19 fallback below)
        # second nationalities: NOT written. The merge keeps FM24's rows of the persons it re-creates (user's
        # Roma test 2026-12-12: Samuel got Spain twice, no failed change) - pnrs_row kept for a case that needs it
        if WRITE_PNRS and v.get("empty_db_deleted") and (u, PNRS_ID) not in have:
            for row in v.get("PNRs") or []:
                new += pnrs_row(u, row["nation"], row["ntin"])
                stats["identity (FM24 save): second nationalities added"] += 1
    new += identity_fm19(json.load(open(path, encoding="utf-8")), have, uids, deleted, stats)
    return new


IDENT_MAPS = {}


def identity_fm19(ident24, have, uids, deleted, stats):
    """Base persons of the file with no identity in the FM24 save (not in FM24 at all - Buffon 11133: the editor
    creates him on the first change, nameless "Registo não encontrado" - or not loaded in the save: Martins
    831776; user 2026-12-12): names from the FM19 save (same id); nationality / birth city from its indexes,
    mapped to ids by the persons both saves have (majority)."""
    f19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))
    maps = {}
    for k, ik in (("Pnti", "Pnti_index"), ("Pcbi", "Pcbi_index")):
        votes = collections.defaultdict(collections.Counter)
        for pid, v in ident24.items():
            x = f19.get(pid)
            if x and x.get(ik) is not None and v.get(k) is not None:
                votes[x[ik]][v[k]] += 1
        maps[k] = {i: c.most_common(1)[0][0] for i, c in votes.items()
                   if c.most_common(1)[0][1] >= 2 and c.most_common(1)[0][1] >= 0.8 * sum(c.values())}
    new = []
    for u in sorted(uids):
        pid = str(u // MULT)
        if u % MULT or pid in ident24 or u in deleted or u // MULT in ORPHAN_ABSENT or not (f19.get(pid) or {}).get("Psna"):
            continue
        x = f19[pid]
        vals = {"Pfna": x.get("Pfna"), "Psna": x.get("Psna"), "Pcna": x.get("Pcna"),
                "Pnti": maps["Pnti"].get(x.get("Pnti_index")), "Pcbi": maps["Pcbi"].get(x.get("Pcbi_index"))}
        for k, prop in IDENT_PROPS.items():
            if vals.get(k) in (None, "") or (u, prop) in have:
                continue
            if k in ("Pnti", "Pcbi"):
                f = "Nnat" if k == "Pnti" else "city"
                val = (f'\t\t\t<record id="new_value">\n\t\t\t\t<unsigned id="id" value="1853322860"/>\n'
                       f'\t\t\t\t<integer id="{f}" value="{vals[k]}"/>\n\t\t\t</record>')
                odvl = (f'\t\t\t<record id="odvl">\n\t\t\t\t<unsigned id="id" value="1868854892"/>\n'
                        f'\t\t\t\t<integer id="{f}" value="{vals[k]}"/>\n\t\t\t</record>')
            else:
                val = f'\t\t\t<string id="new_value" value={quoteattr(vals[k])}/>'
                odvl = f'\t\t\t<string id="odvl" value={quoteattr(vals[k])}/>'
            new.append(to_fm24("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                f'\t\t\t<large id="db_unique_id" value="{u}"/>', f'\t\t\t<unsigned id="property" value="{prop}"/>', val,
                '\t\t\t<integer id="version" value="3569"/>',
                f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', odvl, "\t\t</record>"])))
            stats[f"identity (FM19 save, not in the FM24 save): {k} written"] += 1
    stats["identity: FM19 nation / city index maps"] = len(maps["Pnti"]) * 10000 + len(maps["Pcbi"])
    IDENT_MAPS.update(maps)
    return new


def pnrs_row(u, nation, ntin):
    def rec(body):
        return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                          f'\t\t\t<large id="db_unique_id" value="{u}"/>',
                          f'\t\t\t<unsigned id="property" value="{PNRS_ID}"/>', '\t\t\t<record id="new_value">',
                          *["\t\t\t\t" + x for x in body], "\t\t\t</record>",
                          '\t\t\t<integer id="version" value="3569"/>',
                          f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                          "\t\t</record>"])

    def olvl(n):
        return ['<record id="olvl">', f'\t<integer id="ntin" value="{n}"/>', '\t<null id="nation"/>', "</record>"]
    out = [rec(['<integer id="lsop" value="0"/>'])]
    if ntin != 80:
        out.append(rec([f'<unsigned id="id" value="{NTIN_COL}"/>', f'<integer id="value" value="{ntin}"/>',
                        '<integer id="lsop" value="1"/>', *olvl(80)]))
    out.append(rec([f'<unsigned id="id" value="{NATI_COL}"/>', '<record id="value">',
                    f'\t<large id="Nnat" value="{nation * MULT}"/>', f'\t<integer id="DBID" value="{nation}"/>',
                    "</record>", '<integer id="lsop" value="1"/>', *olvl(ntin)]))
    return out
