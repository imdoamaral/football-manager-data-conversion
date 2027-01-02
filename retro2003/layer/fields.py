"""
fields.py
The simple fields of a person: weight and height, attributes, positions, contract, what the merge would leave empty.
"""
import collections
import json
import os
import re

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.personality import FIELDS as PERSONALITY
from retro2003.layer.id_owners import another_s
from retro2003.layer.persons import ORPHAN_ABSENT, file_persons, save_type
from retro2003.layer.positions import POSITIONS
from retro2003.layer.records import FM24_VERSION, MULT, PCTI_ID, PTYP_ID, PWES_ID, UID_RE, fourcc, from_template, prop_id, to_fm24


def unit_weights(country, out, stats):
    """The port's 2640 layer writes weight 1 kg for ~275 players (Martins, Messi, L. Vitiello). Real value by the
    height / weight order (user 2026-12-22): FM19 save, FM 2008, FM13; none → record dropped. Review list:
    output/2003/fm24/<country>_weights.md (differences of 10 kg or more between FM19 and FM13 marked)."""
    def load(name):
        path = DB.src(name)
        return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    f19, match = load("fm19_save_persons.json"), load("fm19_fm23_match.json")
    f08, f13 = load(f"{country}_fm08.json"), load(f"{country}_fm13.json")
    names, _ = file_persons(out)
    res, rows = [], []
    for r in out:
        if f'property" value="{PWES_ID}"' not in r[:400]:
            res.append(r)
            continue
        v = re.search(r'id="new_value" value="(-?\d+)"', r)
        if not v or not 0 <= int(v.group(1)) < MIN_WEIGHT:
            res.append(r)
            continue
        u = int(UID_RE.search(r).group(1))
        k = str(u // MULT) if u % MULT == 0 else str(u)
        a = (f19.get((match.get(k) or {}).get("fm19") or k) or {}).get("Pwes")
        x08, d = f08.get(k) or {}, (f13.get(k) or {}).get("Pwes")
        b = x08.get("Pwes") or (x08.get("body") or {}).get("Pwes")
        order = [("FM19", a), ("FM 2008", b), ("FM13", d)]
        if u % MULT == 0 and u // MULT in WEIGHT_FROM_FM13:
            order.reverse()
        src, new = next(((n, w) for n, w in order if w and w >= MIN_WEIGHT),
                        ("none", None))
        stats[f"weight under {MIN_WEIGHT} kg: value from {src}" if new else
              f"weight under {MIN_WEIGHT} kg, no source: dropped"] += 1
        rows.append((" / ".join(sorted(names.get(u) or [])), k, v.group(1), new, src, a, b, d))
        if new:
            res.append(r.replace(v.group(0), f'id="new_value" value="{new}"', 1))
    with open(os.path.join(os.path.dirname(DB.src("x")), "..", "fm24", f"{country}_weights.md"), "w",
              encoding="utf-8") as f:
        f.write(f"# {country}: weights under {MIN_WEIGHT} kg in the port, replaced\n\n`!` = FM19 and FM13 differ by 10 kg "
                "or more\n\n| Player | id | port | written | source | FM19 | FM 2008 | FM13 | |\n|---|---|---|---|---|---|---|---|---|\n")
        for n, k, old, new, src, a, b, d in sorted(rows):
            f.write(f"| {n} | {k} | {old} | {new or '-'} | {src} | {a or ''} | {b or ''} | {d or ''} | "
                    f"{'!' if a and d and abs(a - d) >= 10 else ''} |\n")
    return res


MIN_WEIGHT = 40
# teenagers in 2003 with 100+ kg in the FM19 save: FM13's weight instead (user 2026-12-22)
WEIGHT_FROM_FM13 = {7989973, 7981225, 1408717, 1401008}      # De Falco, Piovaccari, Salviato, Gerardi


def contract_leftovers(out, wage19, stats):
    """The contract of a base person at a club of the file (user, 2026-12-24: Messi, 367,050 a week and a 70M clause).
      - No minimum fee release clause (Pmfr): the FM19 original has none, the port's 151 of Spain go.
      - A wage only the port has, above every wage of the FM19 original, goes (Figo 250,000).
      - What the file does not write shows FM24's own contract until the merge: wage 0 (the game then draws one from the
        nation's bands: 600 of the 601 zero wages of the port, day-one save), signing date (Pcsd) and clause empty.
      - Not the last two for a non-player FM24 lacks whose contract has no dates (Valdano, user's print 2026-12-24):
        already empty, the changes fail."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    props = {prop_id(k): k for k in ("Pcti", "Pcwg", "Pcsd", "Pmfr", "Pcex", "Pcjd", "Ptyp", "DELE")}
    kind = {}
    top19, kept, has, club = max(wage19.values()), [], collections.defaultdict(set), {}
    for r in out:
        m = key.search(r[:400])
        k = m and props.get(m.group(2))
        if k:
            u = int(m.group(1))
            if k == "Pmfr":
                stats["contract: release clause of the port dropped"] += 1
                continue
            if k == "Pcwg":
                w = re.search(r'id="new_value" value="(\d+)"', r)
                if w and int(w.group(1)) > top19:
                    stats[f"contract: wage above the FM19 original's highest ({top19:,}) dropped"] += 1
                    continue
            if k == "Pcti":
                v = re.search(r'id="Ttea" value="(\d+)"', r.split('id="odvl"')[0])
                club[u] = bool(v)
            if k == "Ptyp":
                kind[u] = re.search(r'id="new_value" value="(\d+)"', r).group(1)
            has[u].add(k)
        kept.append(r)
    empty = {"Pcwg": ('<integer id="new_value" value="0"/>', '<integer id="odvl" value="0"/>'),
             "Pcsd": ('<null id="new_value"/>', '<date id="odvl" day="1" month="1" year="1900" time="0"/>'),
             "Pmfr": ('<null id="new_value"/>', '<integer id="odvl" value="0"/>')}
    for u in sorted(u for u, c in club.items() if c and u % MULT == 0 and "DELE" not in has[u]):
        for k, (new, old) in empty.items():
            if k in has[u] or (k != "Pcwg" and u // MULT in ORPHAN_ABSENT and kind.get(u) == "1"
                               and not has[u] & {"Pcex", "Pcjd"}):
                continue
            kept.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                                   f'\t\t\t<large id="db_unique_id" value="{u}"/>',
                                   f'\t\t\t<unsigned id="property" value="{prop_id(k)}"/>', f"\t\t\t{new}",
                                   '\t\t\t<integer id="version" value="3569"/>',
                                   f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', f"\t\t\t{old}",
                                   "\t\t</record>"]))
            stats[f"contract: FM24's own {k} emptied"] += 1
    return kept


def pa_below_ca(out, stats):
    """A PA below the CA is impossible: the game draws another (John Filan, CA 128 and PA 127 → 154; Tom Williamson, PA 12 → 113;
    day-one save of England, 2026-12-26) → the CA. A PA of 0 or below is a draw on purpose and stays."""
    able, where = collections.defaultdict(dict), {}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     rf'<unsigned id="property" value="({prop_id("PCAB")}|{prop_id("PPAB")})"')
    for i, r in enumerate(out):
        m = key.search(r[:400])
        v = m and re.search(r'<integer id="new_value" value="(-?\d+)"', r)
        if v:
            able[m[1]][m[2]], where[m[1], m[2]] = int(v[1]), i
    for u, d in able.items():
        ca, pa = d.get(prop_id("PCAB")), d.get(prop_id("PPAB"))
        if ca and pa and 0 < pa < ca:
            i = where[u, prop_id("PPAB")]
            out[i] = out[i].replace(f'<integer id="new_value" value="{pa}"', f'<integer id="new_value" value="{ca}"', 1)
            stats["PA below the CA: the CA"] += 1
    return out


def contract_ends(out, stats):
    """A club contract that ended before the game starts (Paul Groves, Grimsby: 31 May 2023) would leave the person without a
    club on the first day → the same day a year later. One the port empties (1 January 1900) → the old value it names, a year
    later like every date (Denis Arnaud, France 2026-12-29)."""
    pcex = f'"property" value="{prop_id("Pcex")}"'
    for i, r in enumerate(out):
        m = pcex in r[:400] and re.search(r'<date id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', r)
        if m and (2022, 7, 1) <= (int(m[3]), int(m[2]), int(m[1])) < (2023, 7, 1):
            out[i] = r.replace(m[0], m[0].replace(f'year="{m[3]}"', f'year="{int(m[3]) + 1}"'))
            stats["contracts that ended before the game starts: a year later"] += 1
        old = m and m[3] == "1900" and re.search(r'<date id="odvl" day="(\d+)" month="(\d+)" year="(\d+)"', r)
        if old and (int(old[3]), int(old[2]), int(old[1])) >= (2022, 7, 1):     # still valid at the start (Marius Røvde: 31 December 2022)
            out[i] = r.replace(m[0], f'<date id="new_value" day="{old[1]}" month="{old[2]}" year="{int(old[3]) + 1}"')
            stats["contracts whose end the port empties: its old value"] += 1
    return out


PCEX_ID = str(int.from_bytes(b"Pcex", "big"))


def contract_expiry_odvl(r, stats):
    """Contract expiry (Pcex) without an odvl fails on an FM24 person without a club contract (user's import
    2026-12-12: Leonardo, Giraldi - port directors); the editor writes odvl 1 Jan 1900 (sample above)."""
    if f'property" value="{PCEX_ID}"' in r[:400] and 'id="odvl"' not in r:
        stats["contract expiry: odvl 1900 added"] += 1
        return r.replace("\n\t\t</record>",
                         '\n\t\t\t<date id="odvl" day="1" month="1" year="1900" time="0"/>\n\t\t</record>')
    return r


ATTRIBUTE_RESET_CLUBS = {1100}      # Roma (user 2026-12-16)


def attribute_reset(country, out, stats):
    """Every attribute (technical / mental / physical, hidden, feet) of the players of ATTRIBUTE_RESET_CLUBS written
    explicitly (user 2026-12-16): manual edits saved into the user's editor database became its default, and an
    attribute the file does not name keeps the edited value on import. Attributes the file already writes are left
    as they are; the others get the FM23 save's value (<country>_fm23_persons.json and, for the port-created
    persons, <country>_fm23_created_persons.json; 1-100 → 1-20, the port's
    ability scale - merge_rules: attributes from FM23). Runs before fm13_records, whose REPLACE fields (hidden
    attributes, feet) then win. The save's shift (save_attributes) is taken out of the CA-weighted ones where the
    file's own values give it, i.e. most of them agree (2026-12-22: 15 youngsters came out 1-4 points low - Cerci,
    Scurto, De Martino)."""
    from fmretro import person_builder as PB
    p23 = json.load(open(DB.src(f"{country}_fm23_persons.json"), encoding="utf-8"))
    pc = DB.src(f"{country}_fm23_created_persons.json")             # port-created persons (file uid keys)
    if os.path.exists(pc):
        p23.update(json.load(open(pc, encoding="utf-8")))
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    club, has = {}, {}
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if prop == PCTI_ID:
            nv = r.split('<record id="new_value">', 1)[-1].split("</record>", 1)[0]
            t = re.search(r'<integer id="(?:DBID|Ttea)" value="(\d+)"', nv)
            club[u] = int(t.group(1)) if t and '<null id="new_value"/>' not in r else None
        elif fourcc(prop).startswith("PD"):
            v = re.search(r'id="new_value" value="(\d+)"', r)
            has[u, fourcc(prop)] = int(v.group(1)) if v else None
    res = []
    for u, c in club.items():
        if c not in ATTRIBUTE_RESET_CLUBS:
            continue
        k = str(u // MULT) if u % MULT == 0 else str(u)
        p = p23.get(k) or {}
        if p.get("rtype") != 2:
            continue
        b = PB.Builder(u)
        shifted = p.get("attributes_ca_shifted_1_100") or {}
        ds = collections.Counter(v - 5 * min(has[u, a], 20) for a, v in shifted.items()
                                 if v > 2 and a not in GK_ATTRIBUTES and has.get((u, a)))
        d, n = ds.most_common(1)[0] if ds else (0, 0)
        if n * 3 < sum(ds.values()) * 2:
            d = 0
        keeper = p.get("Pgoa") == 20
        for prop, v in shifted.items():
            if (u, prop) not in has:
                x = editor_value(prop, v, d, keeper) if d else None
                b.attribute(prop, x or PB.to20(v if prop in (KEEPER_LOW if keeper else GK_ATTRIBUTES) else v - d))
        for prop, v in (p.get("attributes_non_ca_1_100") or {}).items():
            if (u, prop) not in has:
                b.attribute(prop, PB.to20(v))
        if b.out and d:
            stats["attribute reset (Roma): players with the save's shift taken out"] += 1
        if b.out:
            stats["attribute reset (Roma): players"] += 1
            stats["attribute reset (Roma): attributes written (FM23 save)"] += len(b.out)
        res += [to_fm24(r) for r in b.out]
    return res


# port players who get the attributes the file does not name from the FM23 save (user 2026-12-22): Messi, Spain's list
# (output/2003/fm24/spain_save_attributes.md) less the 9 whose values nothing confirms, Italy's list
# (italy_save_attributes.md)
ATTRIBUTES_FROM_SAVE = {
    "spain": (
        7458500, 950349, 4209813, 7458272, 7458277, 1501170, 67010608, 7456688, 1501655, 7456721, 67011232,
        1504803, 67011213, 1510305, 1510602, 67006173, 7458309, 8051189, 67006488, 1512305, 1509231, 67018266,
        8085570,
    ),
    "italy": (
        827054, 3801503, 829683, 836980, 915688, 829890, 7982744, 7990880, 7989257, 7990132, 7990138, 7990442,
        1401013, 128834, 834420, 7988458, 1410956, 7990128, 43006356, 7988366, 7986987, 43000095, 1400814,
        43008540, 1408492, 43006340, 1414195, 1405268, 43002297, 1401054, 1400424, 1408691, 7991221, 1400634,
        1405604, 7983989, 1408602, 1411758, 7990034, 1400563, 1400830, 1400894, 1405155, 1400815, 43000153,
        1401450, 7988368, 7990240, 7990059, 1401008, 7990244, 1401377, 1412047, 1400836, 1408812, 1405060,
        1409791, 1414241, 1400488, 7990165, 1414504, 1410438, 1400937, 43006885, 1401069, 43006548, 1401363,
        43001205, 1400763, 43000080, 1400413, 1411024, 43006782, 43002866,
    ),
}
GK_ATTRIBUTES = {"PDhn", "PDae", "PDca", "PDcm", "PDkc", "PDth", "PDoo", "PDrf"}
KEEPER_LOW = {"PDcr", "PDdr", "PDfn", "PDls", "PDmr", "PDmv", "PDtk", "PDlt"}      # a goalkeeper's outfield skills


def editor_value(a, v, d, keeper):
    """Editor value of a CA-weighted attribute the save stores as v (shift d); None = off the grid or ambiguous."""
    if a in (KEEPER_LOW if keeper else GK_ATTRIBUTES):
        return max(1, v // 5) if v % 5 == 0 else None
    if v <= 2:
        return max(1, (2 - d) // 5)
    if keeper and d % 5 == 0 and a in ("PDcs", "PDfk", "PDpn"):
        return None                                     # shifted or not: both readings fit
    if (v - d) % 5 == 0:
        return max(1, min(20, (v - d) // 5))
    return v // 5 if keeper and v % 5 == 0 else None


def save_attributes(country, out, stats):
    """Visible attributes no record names, from the FM23 save, for ATTRIBUTES_FROM_SAVE. The save stores the
    CA-weighted ones as 5 x editor + d, d = one shift per player that fits them to his CA (Messi, CA 115: -22,
    the same on pace, agility, stamina, strength, against the port's own values) → d is read from the attributes
    the file names (all must agree) and taken out. Save values of 1-2 are cut off (editor value unknown, at most
    (2 - d) // 5): that maximum is written. Outfield players' goalkeeping attributes are stored without the
    shift; a goalkeeper's have it, but not his LOW ones. save - d must be a multiple of 5: a value off that grid
    was generated by the game and is not written. Hidden attributes and feet are left to the FM13 / FM 2008
    overlays, which run after this."""
    from fmretro import person_builder as PB
    p23 = json.load(open(DB.src(f"{country}_fm23_persons.json"), encoding="utf-8"))
    hidden = {"PDlf", "PDri", "PDcy", "PDdt", "PDim", "PDij", "PDvt"}
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    uids = {p * MULT for p in ATTRIBUTES_FROM_SAVE.get(country, ())}
    has = collections.defaultdict(dict)
    for r in out:
        m = key.search(r[:400])
        if m and int(m.group(1)) in uids and fourcc(m.group(2)).startswith("PD"):
            v = re.search(r'id="new_value" value="(\d+)"', r)
            has[int(m.group(1))][fourcc(m.group(2))] = int(v.group(1)) if v else None
    res = []
    for u, named in has.items():
        p = p23.get(str(u // MULT)) or {}
        shifted = p.get("attributes_ca_shifted_1_100") or {}
        d = {shifted[a] - 5 * min(v, 20) for a, v in named.items() if v and a not in GK_ATTRIBUTES
             and shifted.get(a, 0) > 2}
        if len(d) != 1:
            print(f"  attributes from the FM23 save: {u // MULT} skipped, no single shift ({sorted(d)})")
            continue
        d = d.pop()
        b = PB.Builder(u)
        keeper = p.get("Pgoa") == 20
        # the other role's skills are random in each game (Italy's list leaves them out; Spain's had them)
        skip = set() if country == "spain" else KEEPER_LOW if keeper else GK_ATTRIBUTES | {"PDec", "PDro", "PDtp"}
        for a, v in shifted.items():
            x = editor_value(a, v, d, keeper) if a not in named and a not in skip else None
            if x:
                b.attribute(a, x)
        for a, v in (p.get("attributes_non_ca_1_100") or {}).items():
            if a not in named and a not in hidden and a not in skip:
                b.attribute(a, PB.to20(v))
        stats["attributes from the FM23 save (ATTRIBUTES_FROM_SAVE): values"] += len(b.out)
        print(f"  attributes from the FM23 save: {u // MULT}, shift {d}, {len(b.out)} values")
        res += [to_fm24(r) for r in b.out]
    return res


def positions_complete(country, out, stats):
    """Every player the file gives positions gets all 14 (user 2026-12-18): a position no source names is
    written 0 - otherwise it keeps FM24's value (Rui Costa, FM24 base: centre back from his 2023 record) or the
    editor's default for a created person (Emerson, Nakamura: a centre-back value). The last record of each
    position wins, so only missing ones are added. Non-players (last person type 1, else the game type) left
    out - FM24 refuses positions on them."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    pid = {prop_id(f): f for f in POSITIONS}
    has, tpl, ptyp = collections.defaultdict(set), {}, {}
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if prop in pid:
            has[u].add(pid[prop])
            if '<integer id="new_value"' in r:
                tpl.setdefault(pid[prop], r)
        elif prop == PTYP_ID:
            t = re.search(r'<integer id="new_value" value="(\d+)"', r)
            if t:
                ptyp[u] = int(t.group(1))
    res = []
    for u, got in has.items():
        t = ptyp.get(u)
        if t is None:
            t = save_type(country, u // MULT if u % MULT == 0 else u)
        if t == 1:
            continue
        miss = [f for f in POSITIONS if f not in got and f in tpl]
        for f in miss:
            res.append(from_template(tpl[f], u, 0))
        if miss:
            stats["positions completed with 0: players"] += 1
            stats["positions completed with 0: values"] += len(miss)
    return out + res


def fill_lost_fields(country, out, stats):
    """The merge creates a base person again with the simple fields the file carries only (user's print of Messi,
    2026-12-24: no full name, height 0, unknown ethnicity and skin, no preferred number). Fields no record of the file
    names, base persons only, nothing replaced. After the FM13 / FM 2008 overlay and before the attribute repairs and
    the balancing (which reads the feet). Sources (user 2026-12-24): a value the FM19 and the FM23 saves agree on -
    one save alone may hold a number the game drew - then FM24's own database (fm24_db_reader), which never does.
        full name, hair colour, preferred number      FM24 (full name: else the FM19 save)
        ethnicity, skin                               the saves, else FM24
        personality                                   the saves only; a game that has him comes after (layer/personality.py)
        height, weight                                the saves, else FM 2008, FM13, FM24 (order of 2026-12-20)
        feet, reputations, caps                       the saves only: FM24's are of 2023 or missing
        staff attributes, staff CA / PA               FM24, non-players the file gives fewer than 5
    Not filled: visible and hidden attributes without a source (mostly drawn in the saves), hair length (user's rule),
    Porl (preferred role), which one save alone has. PnrI (declared for his country) comes from the caps: layer/declared.py.
    Also: hair colours this module wrote in the scale of FM19 (1-6) go to FM24's (2 x old + 5), and 255 (= not set) in
    hair or skin is dropped."""
    from fmretro import person_builder as PB

    def load(name):
        path = DB.src(name)
        return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    f24, f19, f23 = load("fm24_db_persons.json"), load("fm19_save_persons.json"), load(f"{country}_fm23_persons.json")
    f08, f13, pairs = load(f"{country}_fm08.json"), load(f"{country}_fm13.json"), load(f"{country}_fm19_compare.json")
    if not f24:
        print("  lost fields: fm24_db_persons.json missing - run python -m retro2003.fm24_db_reader")
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    have, kind, res, look = collections.defaultdict(set), {}, [], (prop_id("Phcl"), prop_id("Pskt"), prop_id("Peth"))
    for r in out:
        m = key.search(r[:400])
        if m:
            u, prop = int(m.group(1)), m.group(2)
            v = re.search(r'<integer id="new_value" value="(-?\d+)"', r)
            if prop in look and v and f'"version" value="{FM24_VERSION}"' in r:
                x = int(v.group(1))
                if x > 20:
                    stats["lost fields: appearance out of range dropped"] += 1
                    continue
                if prop == look[0] and 1 <= x <= 6:
                    r = r.replace(v.group(0), f'<integer id="new_value" value="{2 * x + 5}"', 1)
                    stats["lost fields: hair colour FM19 scale → FM24's"] += 1
            have[u].add(fourcc(prop))
            if prop == prop_id("Ptyp") and v:
                kind[u] = int(v.group(1))
        res.append(r)
    new, others = [], another_s(country)
    for u, props in have.items():
        if u % MULT or "DELE" in props:
            continue
        k = str(u // MULT)
        old = int((pairs.get(str(u)) or {}).get("fm19") or u)
        a, b, d, e, g = (f19.get(str(old // MULT)) or {} if old % MULT == 0 else {}), f23.get(k) or {}, f24.get(k) or {}, \
            (f08.get(k) or {}).get("body") or {}, f13.get(k) or {}
        if int(k) in others:                                      # the saves and FM24 have somebody else under his id
            a, b, d = {}, {}, {}

        def agreed(prop, group=None, low=1, high=250):
            x, y = ((p.get(group) or {}).get(prop) if group else p.get(prop) for p in (a, b))
            return x if x == y and x is not None and low <= x <= high else None
        val = {"Pfln": d.get("Pfln") or a.get("Pfln"), "Phcl": d.get("Phcl"), "Ppsq": d.get("Ppsq")}
        for prop in ("Peth", "Pskt"):
            x = agreed(prop, low=0)
            val[prop] = d.get(prop) if x is None else x
        for prop in PERSONALITY:
            val[prop] = agreed(prop, "personality", high=20)
        for prop, low, high in (("Phes", 140, 220), ("Pwes", MIN_WEIGHT, 130)):
            val[prop] = agreed(prop, low=low, high=high) or e.get(prop) or g.get(prop) or d.get(prop)
        for prop in ("PWRP", "PHRP", "PCRP"):
            val[prop] = agreed(prop)
        is_player = kind.get(u, save_type(country, int(k))) in (2, 3)
        if is_player:
            for prop in ("PDlf", "PDri"):
                x = agreed(prop, "attributes_non_ca_1_100", high=100)
                val[prop] = x and PB.to20(x)
            for prop in ("Piap", "Pigl", "Puia", "Puig"):
                val[prop] = agreed(prop, "international")
        elif sum(x.startswith("ND") for x in props) < 5:          # Mateu Alemany: one attribute in FM 2008, 26 in FM24
            val.update(d.get("staff") or {})
        w = PB.Builder(u)
        for prop, x in val.items():
            if x is None or prop in props:
                continue
            if prop == "Pfln":
                w.string(prop, x)
            elif prop in ("PDlf", "PDri"):
                w.attribute(prop, x)
            elif prop in ("Piap", "Pigl", "Puia", "Puig"):
                w.rec(prop, [f'<integer id="new_value" value="{x}"/>', '<unsigned id="odvl" value="0"/>'])
            else:
                w.integer(prop, round(x), -1 if prop in ("Peth", "Pskt") else 0)
            stats[f"lost fields: {'staff attributes' if prop[0] == 'N' else 'personality' if prop in PERSONALITY else prop} written"] += 1
        new += [to_fm24(r) for r in w.out]
    return res + new


HEIGHTS, WEIGHTS = (150, 210), (50, 115)         # cm, kg no player is outside of


# a foot of 100 or more is a typing error of the port and FM13 / FM 2008 have no value: CM 03/04's (4102079 and 7002246). The game took
# Serginho's 743 as 10 and made him left-footed (Portugal's day-one save, 2026-12-29)
TYPED_FEET = {(166635606279363892, "PDri"): 20, (387339518760885568, "PDri"): 20}        # Serginho, Kali
TYPED_FEET[2016119 * MULT, "PDtm"] = 20           # not a foot: Sandy Stewart's teamwork of 143, no other source than CM 03/04 (Scotland, 2026-12-30)


# a CA or PA no record of the port names, of a created player: the game draws it. CM 03/04's, whose player has the port's other value or nearly
# all its attributes (Japan, before its first import, 2027-01-01)
MISSING_ABILITY = {(2490388444349103236, "PCAB"): 132,         # Yutaka Akita, Kashima: PA 143 in both
                   (1791626690110848135, "PPAB"): 150,         # Tomokazu Myojin, Kashiwa: the port has this 150 as his CA
                   (1956618060650151390, "PPAB"): 114}         # Kenji Fukuda, Sendai


def missing_ability(out: list[str], stats: collections.Counter) -> list[str]:
    """The records with the CA / PA of MISSING_ABILITY, for a player of the file who still has none."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    wanted = {(str(u), prop_id(p)): v for (u, p), v in MISSING_ABILITY.items()}
    players = {u for u, _ in wanted}
    has, template = set(), {}
    for r in out:
        m = key.search(r[:400])
        if m and m[1] in players:
            has.add(m.groups())
        if m and m[2] in (prop_id("PCAB"), prop_id("PPAB")):
            template.setdefault(m[2], r)
    new = [from_template(template[p], int(u), v) for (u, p), v in wanted.items() if (u, p) not in has and any(h[0] == u for h in has)]
    stats["CA / PA the port lacks: CM 03/04's"] += len(new)
    return out + new


def typed_feet(out: list[str], stats: collections.Counter) -> list[str]:
    """The records with the values of TYPED_FEET corrected; only a value of 100 or more is replaced."""
    wanted = {(str(u), prop_id(p)): v for (u, p), v in TYPED_FEET.items()}
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    res = []
    for r in out:
        m = key.search(r[:400])
        if m and m.groups() in wanted:
            r, n = re.subn(r'(id="new_value" value=")\d{3,}"', rf'\g<1>{wanted[m.groups()]}"', r, count=1)
            stats["feet: typing errors corrected"] += n
        res.append(r)
    return res


def drop_impossible_body(out, stats):
    """The port's heights / weights no player has (120 kg on Kanu, 73 cm, 0 cm): the record goes, so that a later
    source or the game gives the value (user 2026-12-26)."""
    limits = {prop_id("Phes"): HEIGHTS, prop_id("Pwes"): WEIGHTS}
    key = re.compile(r'<unsigned id="property" value="(\d+)"')
    res = []
    for r in out:
        m = key.search(r[:400])
        if m and m.group(1) in limits and '"database_table_type" value="1"' in r[:200]:
            v = re.search(r'id="new_value" value="(\d+)"', r)
            if v and not limits[m.group(1)][0] <= int(v.group(1)) <= limits[m.group(1)][1]:
                stats["impossible height / weight: record dropped"] += 1
                continue
        res.append(r)
    return res
