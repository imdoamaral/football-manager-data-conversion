"""
base_lists.py
Lists FM24's base already fills: which are emptied, and which operations on them would fail or leave FM24's rows.
"""
import collections
import json
import os
import re

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.favourite_clubs import completed, missing_clubs, most_recent
from retro2003.layer.id_owners import without_another_s
from retro2003.layer.persons import person_facts, save_type
from retro2003.layer.records import ADDR_ID, CLHS_ID, DELE_ID, MULT, PTYP_ID, UID_RE, clear_record, fourcc, prop_id, to_fm24

FM19_TO_FM24_YEARS = 5     # FM19 world 2018/19 = 2003/04 = FM24 world 2023/24

CLEAR_WHEN_EMPTIED = {str(int.from_bytes(x, "big")): x.decode() for x in (b"Cafl", b"Coin", b"CSrs")}


def deletes_only_lists_to_clear(out, stats):
    """Club lists the mod ONLY deletes from (no add, no set): the FM19 original deletes every row of its base's
    other income (Coin: Lecce 57, Benevento 30) and affiliations (Cafl: Milan / Inter 26) of 71 Italian lists
    and adds none - the author wants them EMPTY in 2003; the port copied those FM19 records unchanged
    (versions 2636 / 2640), so in FM24 (and in the port's own FM23 game) they name rows that do not exist and
    fail, FM24's modern rows staying (user's import 2026-12-12: Lecce 57 failures). The faithful FM24 form is
    one clear (lsop 3) per such list (user 2026-12-12: the FM19 original prevails over the port). Mixed lists
    (Sassuolo reserve teams: deletes + 2003 adds) are left as they are."""
    key = re.compile(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    ops, rows = collections.defaultdict(list), collections.defaultdict(list)
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if m and m.group(2) in CLEAR_WHEN_EMPTIED:
            affiliate = re.search(r'id="Cclu" value="(\d+)"', r.split('<record id="olvl">')[-1]) if CLEAR_WHEN_EMPTIED[m.group(2)] == "Cafl" else None
            rows[m.groups()].append(int(affiliate[1]) & 0xFFFFFFFF if affiliate else None)
            op = re.search(r'<integer id="lsop" value="(\d)"', r)
            ops[m.groups()].append(op.group(1) if op else "?")
    only = {k for k, v in ops.items() if v and all(x == "2" for x in v)}
    # mixed lists with deletes (Napoli / Juventus income: 5 deletes + 1 edit of an FM19 base row; Como / Torino
    # reserve teams: FM19 adds + deletes of base rows - user's import 2026-12-12): one clear first, deletes
    # dropped, edits of base rows (before any add) → an add of the edited row (FM19-world dates +5 years),
    # the mod's adds and their edits kept
    def base_edit(k):           # an edit before the list's first add = an edit of a row the mod keeps
        v = ops[k]
        first = next((i for i, x in enumerate(v) if x in ("0", "3")), len(v))
        # unless the mod deletes that row afterwards: Red Star's link with Grafičar (1955, 5743879), B team in FM23 and another kind in FM24,
        # where the edit and the delete were refused and the link of 2016 stayed (Serbia's first import, 2027-01-01)
        gone = {row for x, row in zip(v[:first], rows[k]) if x == "2" and row}
        return any(x == "1" and row not in gone for x, row in zip(v[:first], rows[k]))
    # reserve teams with a kept, edited base row (1124, 43058693...: a clear would remove the club's youth
    # team) are left as they are; income edits become adds
    # income lists with an edit of a base row and no deletes too (Treviso 1176: the FM19 edit failed - user's
    # import 2026-12-12 #4)
    mixed = {k for k, v in ops.items() if k not in only and
             (("2" in v and (CLEAR_WHEN_EMPTIED[k[1]] == "Coin" or not base_edit(k)))
              or (CLEAR_WHEN_EMPTIED[k[1]] == "Coin" and base_edit(k)))}
    out = mixed_lists(out, mixed, key, stats)
    res, done = [], set()
    for r in out:
        m = key.search(r[:400])
        if m and m.groups() in only:
            name = CLEAR_WHEN_EMPTIED[m.group(2)]
            if m.groups() not in done:
                done.add(m.groups())
                res.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                                       f'\t\t\t<large id="db_unique_id" value="{m.group(1)}"/>',
                                       f'\t\t\t<unsigned id="property" value="{m.group(2)}"/>',
                                       '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="lsop" value="3"/>',
                                       "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
                                       f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                                       "\t\t</record>"]))
                stats[f"club {name}: deletes-only list → one clear (FM19 intent)"] += 1
            stats[f"club {name}: row deletes replaced by the clear"] += 1
            continue
        res.append(r)
    return res


def mixed_lists(out, mixed, key, stats):
    def clear(u, prop):
        return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                          f'\t\t\t<large id="db_unique_id" value="{u}"/>', f'\t\t\t<unsigned id="property" value="{prop}"/>',
                          '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="lsop" value="3"/>', "\t\t\t</record>",
                          '\t\t\t<integer id="version" value="3569"/>',
                          f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])
    started, added, res = set(), set(), []
    pending = {}            # (club, prop) → [(olvl text, row dict)] edited base rows, emitted as adds at the end
    for r in out:
        m = key.search(r[:400])
        if not m or m.groups() not in mixed:
            res.append(r)
            continue
        k, name = m.groups(), CLEAR_WHEN_EMPTIED[m.group(2)]
        if k not in started:
            started.add(k)
            res.append(clear(*k))
            stats[f"club {name}: mixed list → clear first"] += 1
        op = re.search(r'<integer id="lsop" value="(\d)"', r)
        op = op.group(1) if op else "?"
        if op == "2":
            stats[f"club {name}: mixed list, row delete dropped"] += 1
            continue
        if op == "0":
            added.add(k)
        elif op == "1" and k not in added:
            # edit of a base row: the row as edited becomes an add (Coin columns; other lists: dropped)
            col = re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"/>\s*<(\w+) id="value" value="([^"]*)"', r)
            olvl = r[r.index('<record id="olvl">'):]
            row = dict(re.findall(r'<(?:integer|boolean) id="(\w+)" value="([^"]*)"', olvl))
            for d in ("start_date", "end_date"):
                dm = re.search(rf'<date id="{d}" day="(\d+)" month="(\d+)" year="(\d+)"', olvl)
                row[d] = dm.groups() if dm else None
            if name != "Coin" or not col:
                stats[f"club {name}: mixed list, edit of a base row dropped"] += 1
                continue
            row[int(col.group(1)).to_bytes(4, "big").decode("latin1")] = col.group(3)
            pending.setdefault(k, []).append(row)
            continue
        res.append(r)
    for (u, prop), rows in pending.items():
        for row in rows:
            res.extend(coin_add(u, prop, row))
            stats["club Coin: edited base row → added (FM19 value, dates +5)"] += 1
    return res


def coin_add(u, prop, row):
    """lsop 0 + column sets on the default row (port form: cash 0, dates 1900, type 6, rnin / fxin false)."""
    state = {"cash": ("integer", "0"), "start_date": ("date", ("1", "1", "1900")),
             "end_date": ("date", ("1", "1", "1900")), "type": ("integer", "6"),
             "rnin": ("boolean", "false"), "fxin": ("boolean", "false")}
    want = {"cash": ("integer", row.get("cash", "0")), "type": ("integer", row.get("type", "6")),
            "rnin": ("boolean", row.get("rnin", "false")), "fxin": ("boolean", row.get("fxin", "false"))}
    for d in ("start_date", "end_date"):
        if row.get(d) and row[d][2] != "1900":
            want[d] = ("date", (row[d][0], row[d][1], str(int(row[d][2]) + FM19_TO_FM24_YEARS)))
    cols = {"cash": "cash", "start_date": "stdt", "end_date": "endt", "type": "type", "rnin": "rnin", "fxin": "fxin"}
    def cell(tag, name, v):
        if tag == "date":
            return f'<date id="{name}" day="{v[0]}" month="{v[1]}" year="{v[2]}" time="0"/>'
        return f'<{tag} id="{name}" value="{v}"/>'
    def rec(body):
        return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                          f'\t\t\t<large id="db_unique_id" value="{u}"/>', f'\t\t\t<unsigned id="property" value="{prop}"/>',
                          '\t\t\t<record id="new_value">', *["\t\t\t\t" + x for x in body], "\t\t\t</record>",
                          '\t\t\t<integer id="version" value="3569"/>',
                          f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])
    out = [rec(['<unsigned id="id" value="1853322860"/>', '<integer id="lsop" value="0"/>'])]
    for c, (tag, v) in want.items():
        if state[c][1] == v:
            continue
        olvl = ['<record id="olvl">', '\t<unsigned id="id" value="1869379180"/>'] + \
               ["\t" + cell(t, n, x) for n, (t, x) in state.items()] + ["</record>"]
        out.append(rec([f'<unsigned id="id" value="{int.from_bytes(cols[c].encode(), "big")}"/>',
                        cell(tag, "value", v), '<integer id="lsop" value="1"/>'] + olvl))
        state[c] = (tag, v)
    return out


def clear_emptied_lists(out, stats):
    """Club affiliations (Cafl), other income (Coin), reserve teams to create (CSrs): the port DELETES (and
    sometimes edits) their FM23-era rows and FM24's rows differ - the deletes fail (user's imports 2026-12-12:
    Inter affiliations / income, Juventus income 2015-2021, Sassuolo reserve teams). The port's records of a
    club list before its first add (deletes and sets of old rows) become one clear (lsop 3) at that place;
    adds and what follows them are kept. A list with deletes after an add is left as it is."""
    key = re.compile(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    ops, rows = collections.defaultdict(list), collections.defaultdict(list)
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if m and m.group(2) in CLEAR_WHEN_EMPTIED:
            affiliate = re.search(r'id="Cclu" value="(\d+)"', r.split('<record id="olvl">')[-1]) if CLEAR_WHEN_EMPTIED[m.group(2)] == "Cafl" else None
            rows[m.groups()].append(int(affiliate[1]) & 0xFFFFFFFF if affiliate else None)
            op = re.search(r'<integer id="lsop" value="(\d)"', r)
            ops[m.groups()].append((n, op.group(1) if op else "?"))
    replace = {}
    for k, v in ops.items():
        first_add = next((i for i, (n, op) in enumerate(v) if op in ("0", "3")), len(v))
        head = v[:first_add]
        if any(op == "2" for n, op in head) and all(op != "2" for n, op in v[first_add:]):
            replace[k] = {n for n, op in head}
    res, done = [], set()
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if m and m.groups() in replace and n in replace[m.groups()]:
            name = CLEAR_WHEN_EMPTIED[m.group(2)]
            if m.groups() not in done:
                done.add(m.groups())
                res.append("\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                                       f'\t\t\t<large id="db_unique_id" value="{m.group(1)}"/>',
                                       f'\t\t\t<unsigned id="property" value="{m.group(2)}"/>',
                                       '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="lsop" value="3"/>',
                                       "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
                                       f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                                       "\t\t</record>"]))
                stats[f"club {name}: deletes → one clear (lists)"] += 1
            stats[f"club {name}: deletes / old-row sets replaced"] += 1
            continue
        res.append(r)
    return res


def drop_ops_on_empty_lists(out, stats):
    """Persons the file CREATES (an ADDR: port creations, create_absent_persons, the squad persons) start with
    every list empty: a row delete, a clear or a column set before the first add of that list names a row
    that does not exist and always fails (user's import 2026-12-12: Couto languages, Berlusconi non-player
    history set + career plan clear, Buffon / Ekong language deletes - FM19 / FM23 base rows) → dropped."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    created = set()
    for r in out:
        if 'value="1094992978"' in r[:400]:
            m = re.findall(r'<large id="db_unique_id" value="(\d+)"', r)
            if len(m) > 1:
                created.add(int(m[-1]))
    added, res = set(), []
    for r in out:
        m = key.search(r[:400])
        if m and int(m.group(1)) in created:
            k = (int(m.group(1)), m.group(2))
            op = re.search(r'<record id="new_value">\s*(?:<unsigned id="id" value="\d+"/>\s*)?(?:.*?)'
                           r'<integer id="lsop" value="(\d)"/>', r, re.S)
            lsop = op.group(1) if op else None
            if lsop == "0":
                added.add(k)
            elif lsop in ("1", "2", "3") and k not in added:
                stats[f"created persons: list op {lsop} on an empty list dropped"] += 1
                continue
        res.append(r)
    return res


LOW_REPUTATION = {"argentina", "brazil", "england", "france", "germany", "italy", "portugal", "spain"}        # tried in Brazil first, wages right in the game (user 2026-12-24)


def drop_low_reputations(country, out, stats):
    """Reputations left out for a player of the national divisions with CA 110 or more, current reputation below 80 and no wage:
    the game takes the wage from the reputation (Alexandre, Atletico Mineiro: CA 143, reputation 60, 40 euros a week) and
    seems to work out a missing one (Paulao: none in the file, CA 133, 3,600)."""
    if country not in LOW_REPUTATION:
        return out
    clubs = {int(c) for cl in json.load(open(DB.ref("rosters", f"{country}.json"), encoding="utf-8"))["target"].values() for c in cl}
    props = {prop_id(p): p for p in ("PCRP", "PHRP", "PWRP", "PCAB", "Pcwg")}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    values = collections.defaultdict(dict)
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in props:
            v = re.search(r'id="new_value" value="(-?\d+)"', r)
            values[int(m.group(1))][props[m.group(2)]] = int(v.group(1)) if v else 0
    facts = person_facts(country, out)
    low = {u for u, v in values.items() if v.get("PCAB", 0) >= 110 and 0 < v.get("PCRP", 0) < 80 and v.get("Pcwg", 0) <= 0
           and facts[u].get("player") and facts[u].get("club") in clubs}
    stats["low reputations left out: players"] = len(low)
    drop = {prop_id(p) for p in ("PCRP", "PHRP", "PWRP")}
    return [r for r in out if not ((m := key.search(r[:400])) and m.group(2) in drop and int(m.group(1)) in low)]


def retired_number_record(club: int, operation: str) -> str:
    """One operation on a club's list of retired numbers (Cren)."""
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                      f'\t\t\t<large id="db_unique_id" value="{club * MULT}"/>', f'\t\t\t<unsigned id="property" value="{prop_id("Cren")}"/>',
                      '\t\t\t<record id="new_value">', operation, "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def retired_number_deletes(country, stats):
    """FM24 retired numbers not valid in 2003/04 (reference/2003/retired_numbers_<country>.json, user 2026-12-25): the honoree was active
    in 2003 or came later, the number was retired later, or FM24 names nobody and a player of the file wears it (reason 4, 'famous',
    does not keep a number from being worn: Bruno Conti's 7 of Roma stays).

    The merge deletes FM24's honoree before it reads the file, and the row stays without a name: a delete that names him finds nothing
    and the number is blocked in the game (Maldini 17 instead of 3, Javier Zanetti 16 instead of 4, Italy 2026-12-28). So
      - a club of `_whole_lists`, all of whose rows in FM24's table_extra_3.dat go: one clear;
      - the others keep a number (Baresi's 6) and no form to add a row is known: the row is deleted as the merge leaves it, without
        the honoree. In the editor these deletes fail after the import and pass after the merge."""
    path = os.path.join(DB.REF_DIR, f"retired_numbers_{country}.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        clubs = json.load(f)
    with open(DB.src("empty_db_deleted.json"), encoding="utf-8") as f:
        gone = {int(x) * MULT for x in json.load(f)}
    new = []
    for c, rows in clubs.items():
        if c.startswith("_"):
            continue
        if c in clubs.get("_whole_lists", ()):
            new.append(retired_number_record(int(c), '\t\t\t\t<integer id="lsop" value="3"/>'))
            stats["club retired numbers: lists cleared"] += 1
            continue
        for row in rows:
            honoree = None if row["rsnp"] in gone else row["rsnp"]
            rsnp = ('\t\t\t\t\t<null id="rsnp"/>' if honoree is None else
                    f'\t\t\t\t\t<record id="rsnp">\n\t\t\t\t\t\t<large id="Pers" value="{honoree}"/>\n\t\t\t\t\t</record>')
            new.append(retired_number_record(int(c), "\n".join([
                '\t\t\t\t<integer id="lsop" value="2"/>', '\t\t\t\t<record id="olvl">', rsnp,
                f'\t\t\t\t\t<integer id="rsnn" value="{row["rsnn"]}"/>', f'\t\t\t\t\t<integer id="rsnr" value="{row["rsnr"]}"/>',
                "\t\t\t\t</record>"])))
            stats["club retired numbers deleted" + (", honoree deleted by the merge" if row["rsnp"] in gone else "")] += 1
    return new


PDCN_ID = 1348756334      # 'Pdcn' days in club / nation (list)


def days_in_nation_clears(country, out, stats):
    """'Dias no Clube/País' emptied for every 2003/04 person of the file (game type 1 / 2) the FM19 original
    does not already clear (user 2026-12-15: FM24 keeps the real career up to 2023 - Pirlo: United States 1,091,
    Juventus Next Gen 335, Fatih Karagümrük 353). Persons with any Pdcn record of their own are left as they are."""
    rx = re.compile(r'<integer id="database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                    r'<unsigned id="property" value="(\d+)"')
    persons, has = set(), set()
    for r in out:
        m = rx.search(r[:400])
        if m:
            persons.add(int(m.group(1)))
            if int(m.group(2)) == PDCN_ID:
                has.add(int(m.group(1)))
    res = []
    for u in sorted(persons - has):
        k = u // MULT if u % MULT == 0 else u
        if save_type(country, k) in (1, 2):
            res.append(clear_record(u, PDCN_ID))
    stats["days in club / nation emptied (FM24's post-2003 values)"] = len(res)
    return res


# {(person, club)}: favourite clubs FM24 holds that stay although the port deletes them (user 2026-12-26)
KEEP_CLUBS = {(735216, 1736)}      # Cristiano Ronaldo, Real Madrid
ROW_DELETE = '<integer id="lsop" value="2"/>'
PERSON_LISTS = ("Pfvp", "Pdsp")


def port_club_deletes(out):
    """{(person, list): clubs} of the port's row deletes of the favourite / disliked clubs."""
    res, lists = collections.defaultdict(set), {prop_id("Pfvc"), prop_id("Pdsc")}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) in lists and ROW_DELETE in r:
            for c in re.findall(r'<(?:integer|large) id="Cclu" value="(\d+)"', r):
                res[(int(m.group(1)), m.group(2))].add(int(c) // MULT if int(c) >= 2 ** 32 else int(c))
    return res


def fm24_club_rows(country, out, persons, cleared, stats):
    """{person: records}: FM24's favourite / disliked clubs (<country>_fm24_relations.json) of the persons the Empty
    Database deletes, written into the file behind a clear of the list. The editor shows FM24's rows, but the merge
    keeps only what the file writes (Ronaldo and Messi without their clubs in game; merged Italy save: 0 of 1,495
    rows only FM24 had, user 2026-12-23). They go in front of the file's own rows of the list, whose sets and
    deletes then find the same list as in FM24. A disliked club that is the person's 2003/04 club is left out.
    What the save lacks (the retired, some clubs) comes from the installed database, beside the clubs the file has (user, 2026-12-28)."""
    from fmretro import person_builder as PB
    path = DB.src(f"{country}_fm24_relations.json")
    if not os.path.exists(path):
        return {}
    pcti, club, deleted = prop_id("Pcti"), {}, set()
    for r in out:
        if f'"property" value="{DELE_ID}"' in r[:400]:
            deleted.add(int(UID_RE.search(r).group(1)))
        elif f'"property" value="{pcti}"' in r[:400]:
            u = int(UID_RE.search(r).group(1))
            d = re.search(r'<integer id="DBID" value="(\d+)"', r) or re.search(r'<(?:large|integer) id="Ttea" value="(\d+)"', r)
            if u in persons and d:
                club[u] = int(d.group(1)) // MULT if int(d.group(1)) >= 2 ** 32 else int(d.group(1))
    res = {}
    gone = port_club_deletes(out)
    fm24 = json.load(open(path, encoding="utf-8"))
    held = {(k, x["list"]) for k, rows in fm24.items() for x in rows}      # cleared even when no row of the save's stays (201052)
    fm24 = without_another_s(country, fm24)
    base = most_recent(country)                      # also under the file's id where FM24's is another (Michele Anaclerio)
    if base:
        kept = {u: rows for u, rows in missing_clubs(out, base, persons).items() if u in persons}
        full = completed(fm24, kept, base)
        stats["FM24 clubs: persons completed from the installed database"] += sum(full[k] != fm24.get(k) for k in full)
        fm24 = full
    for k, rows in fm24.items():
        u = int(k) * MULT if int(k) < 2 ** 32 else int(k)
        if u not in persons or u in deleted:
            continue
        recs = []
        for lst in ("Pfvc", "Pdsc"):
            mine = [x for x in rows if x["list"] == lst]
            if (not mine and (k, lst) not in held) or (u, prop_id(lst)) in cleared:
                continue
            b = PB.Builder(u)
            for x in mine:
                if lst == "Pdsc" and club.get(u) == x["club"]:
                    stats["FM24 clubs: disliked = own 2003/04 club, left out"] += 1
                    continue
                if x["club"] in gone.get((u, prop_id(lst)), ()) and (u // MULT, x["club"]) not in KEEP_CLUBS:
                    stats["FM24 clubs: row the port deletes, not written"] += 1
                    continue
                row = {"club": x["club"], "leve": x["leve"]}
                if lst == "Pfvc" and x["rrea"]:
                    row["rrea"] = x["rrea"]
                b.list_row(lst, row, last=("club",))
                stats[f"FM24 clubs: {lst} row written (the merge loses FM24's)"] += 1
            recs += [clear_record(u, prop_id(lst))] + [to_fm24(r) for r in b.out]
        if recs:
            res[u] = recs
            stats["FM24 clubs: persons"] += 1
    return res


def fm24_list_clears(country, out, stats):
    """Lists the merge brings back from FM24 for the persons kept under an FM24 id (the Empty Database deletes them,
    the merge re-creates them with FM24's list rows - a career up to 2023), cleared where the port does not clear
    them; right after the person's type (Ptyp), else after his ADDR, else after his first record. An empty FM24
    list gives a 'Lista limpa' failure at import (noise).
    - retirements (PErt, editor 'Reformas': type, date): FM24's rows are real dates before the game start, so the
      game retires them - Obafemi Martins (player retirement 30/6/2023) missing in game; Inzaghi / Legrottaglie
      (FM24 coaches) players in 2003/04 (user 2026-12-21). Every such person.
    - languages (PElg): Martins' Chinese / German / Russian / Spanish (user 2026-12-21, A). Every such person; the
      port's / FM19's rows written after the clear stay.
    - favourite / disliked clubs (Pfvc / Pdsc) of the persons absent from the FM24 save (retired in FM24, their
      rows unknown to favourite_club_duplicates - Martins had Inter twice; user 2026-12-21, B)."""
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    idp = DB.src(f"{country}_fm24_identity.json")
    in_save = set(json.load(open(idp, encoding="utf-8"))) if os.path.exists(idp) else None
    lists_all = [prop_id("PErt"), prop_id("PElg")]
    lists_absent = [prop_id("Pfvc"), prop_id("Pdsc")]
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    persons, cleared, has_type, created = set(), set(), set(), set()
    for r in out:
        if f'value="{ADDR_ID}"' in r[:400]:
            created.add(int(UID_RE.findall(r)[-1]))
            continue
        m = key.search(r[:400])
        if not m:
            continue
        u = int(m.group(1))
        if u % MULT == 0 and u // MULT in gone:
            persons.add(u)
            if re.search(r'lsop" value="3"', r):
                cleared.add((u, m.group(2)))
            if m.group(2) == PTYP_ID:
                has_type.add(u)
    todo, clubs = {}, fm24_club_rows(country, out, persons, cleared, stats)
    # favourite / disliked persons the port only deletes rows of: its deletes name FM23's rows and fail where FM24's differ
    # (Ronaldo: 8, user 2026-12-26); the merge keeps only what the file writes → one clear
    person_ops = collections.defaultdict(set)
    for r in out:
        m = key.search(r[:400])
        if m and int(m.group(1)) in persons and m.group(2) in {prop_id(p) for p in PERSON_LISTS}:
            person_ops[(int(m.group(1)), m.group(2))].add(ROW_DELETE in r)
    only_deletes = {k for k, v in person_ops.items() if v == {True} and k not in cleared}
    rewritten = {(u, prop_id(p)) for u in clubs for p in ("Pfvc", "Pdsc")
                 if any(f'"property" value="{prop_id(p)}"' in r[:400] for r in clubs[u])}
    for u in persons:
        props = lists_all + (lists_absent if in_save is not None and str(u // MULT) not in in_save else [])
        props = [p for p in props if (u, p) not in cleared and (u, p) not in rewritten]     # the rows bring their own clear
        props += [p for p in map(prop_id, PERSON_LISTS) if (u, p) in only_deletes]
        if props or u in clubs:
            todo[u] = props
    res, done = [], set()
    for r in out:
        is_addr = f'value="{ADDR_ID}"' in r[:400]
        m = None if is_addr else key.search(r[:400])
        u = int(UID_RE.findall(r)[-1]) if is_addr else (int(m.group(1)) if m else None)
        drop = m is not None and ROW_DELETE in r and (u, m.group(2)) in only_deletes | rewritten
        stats["row deletes replaced by the list's clear"] += drop
        before = m is not None and u in todo and u not in done and u not in has_type and u not in created
        if not before and not drop:
            res.append(r)
        if u in todo and u not in done and ((m and m.group(2) == PTYP_ID) or (is_addr and u not in has_type)
                                            or before):
            done.add(u)
            for p in todo[u]:
                res.append(clear_record(u, p))
                stats[f"FM24 lists cleared ({fourcc(p)}): persons under an FM24 id"] += 1
            res.extend(clubs.get(u, ()))
        if before and not drop:
            res.append(r)          # no type / creation record: the clears go before his first record
    return res


def language_ops_after_clear(out, stats):
    """The port's language (PElg) row deletes and proficiency edits name rows of the base list; after the list's
    clear they always fail (user's Spain import 2026-12-22: Roberto Carlos 3, Beckham 2...). A delete is dropped; an
    edit becomes an add of that language with the edited proficiency (Ronaldo, Roberto Carlos: language 15), else
    the player loses it. Same for club league history (Clhs) deletes after a clear: dropped."""
    elg = prop_id("PElg")
    key = re.compile(r'<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    lang = re.compile(r'<record id="lang">\s*<unsigned id="id" value="\d+"/>\s*<(?:large|integer) id="lang" '
                      r'value="(\d+)"/>')
    adds = {}
    for r in out:                                            # the add form of the port's own rows
        if f'"property" value="{elg}"' in r[:400]:
            if 'lsop" value="0"' in r:
                adds.setdefault("row", r)
            elif '<null id="lang"/>' in r and '<integer id="prof" value="10"/>' in r:
                adds.setdefault("lang", r)
            elif f'<unsigned id="id" value="{int.from_bytes(b"prof", "big")}"/>' in r and \
                    '<integer id="prof" value="10"/>' in r and '<integer id="proe" value="2"/>' in r:
                adds.setdefault("prof", r)

    def new(tpl, u, subs=()):
        r = re.sub(r'(<large id="db_unique_id" value=")\d+', rf'\g<1>{u}', adds[tpl], count=1)
        for pat, val in subs:
            r, n = re.subn(pat, rf'\g<1>{val}', r, count=1)
            assert n == 1
        return re.sub(r'(<integer id="db_random_id" value=")\d+', rf'\g<1>{new_record_id()}', r)

    clear, rows, res = set(), collections.defaultdict(set), []
    for r in out:
        m = key.search(r[:400])
        if not m or m.group(2) not in (elg, CLHS_ID):
            res.append(r)
            continue
        k, u = (m.group(1), m.group(2)), m.group(1)
        op = re.search(r'<integer id="lsop" value="(\d)"/>', r)
        op = op.group(1) if op else None
        if op == "3":
            clear.add(k)
            rows[k].clear()
        elif k in clear and m.group(2) == CLHS_ID:
            if op == "0":
                rows[k].add(0)
            elif op == "2" and not rows[k]:
                stats["list ops after the list's clear: club history deletes dropped"] += 1
                continue
        elif k in clear and op in ("1", "2"):
            old = lang.search(r.split('<record id="olvl">', 1)[-1])
            if old is None:                                  # the language of a row just added
                x = re.search(r'<record id="value">.*?<integer id="lang" value="(\d+)"', r, re.S)
                if x:
                    rows[k].add(int(x.group(1)))
            else:
                g = int(old.group(1))
                g = g // MULT if g > MULT else g
                if g not in rows[k]:
                    v = re.search(r'<unsigned id="id" value="(\d+)"/>\s*<integer id="value" value="(\d+)"/>', r)
                    if op == "1" and v and int(v.group(1)) == int.from_bytes(b"prof", "big") and len(adds) == 3:
                        rows[k].add(g)
                        res.append(new("row", u))
                        res.append(new("lang", u, [(r'(<integer id="lang" value=")\d+', g)]))
                        if v.group(2) != "10":
                            res.append(new("prof", u, [(r'(<integer id="value" value=")\d+', v.group(2)),
                                                       (r'(<large id="lang" value=")\d+', g * MULT)]))
                        stats["list ops after the list's clear: language edits written as adds"] += 1
                    else:
                        stats[f"list ops after the list's clear: language op {op} dropped"] += 1
                    continue
        res.append(r)
    return res


def favourite_club_duplicates(country, out, stats):
    """A favourite / disliked club row the file adds (port / FM19: an add + its sets) for a club FM24 already holds
    for the person (<country>_fm24_relations.json) is dropped (user 2026-12-18: Del Piero had Juventus twice, as a
    player and as a fan) - the rule the FM13 rows already follow."""
    path = DB.src(f"{country}_fm24_relations.json")
    if not os.path.exists(path):
        return out
    fm24 = without_another_s(country, json.load(open(path, encoding="utf-8")))
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    lists = {prop_id("Pfvc"): "Pfvc", prop_id("Pdsc"): "Pdsc"}
    groups, open_g = [], {}
    for n, r in enumerate(out):
        m = key.search(r[:400])
        if not m or m.group(2) not in lists:
            continue
        u, lst = int(m.group(1)), lists[m.group(2)]
        op = re.search(r'lsop" value="(\d)"', r)
        op = int(op.group(1)) if op else None
        if op == 0:
            open_g[(u, lst)] = [n]
            groups.append((u, lst, open_g[(u, lst)]))
        elif op == 1 and (u, lst) in open_g:
            open_g[(u, lst)].append(n)
        else:
            open_g.pop((u, lst), None)
    drop = set()
    for u, lst, idx in groups:
        k = str(u // MULT) if u % MULT == 0 else str(u)
        have = {x["club"] for x in fm24.get(k, []) if x["list"] == lst}
        clubs = set()
        for n in idx:
            nv = out[n].split('<record id="new_value">', 1)[-1].split('<record id="olvl">', 1)[0]
            for c in re.findall(r'<(?:integer|large) id="Cclu" value="(\d+)"', nv):
                clubs.add(int(c) // MULT if int(c) >= 2 ** 32 else int(c))
        if clubs & have:
            drop.update(idx)
            stats[f"favourite clubs: {lst} row FM24 already holds, dropped"] += 1
    return [r for n, r in enumerate(out) if n not in drop]
