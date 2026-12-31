"""
persons.py
Who a person of the file is: type in the port's game, names, facts, the added players and the persons FM24 and FM23 lack.
"""
import collections
import functools
import json
import os
import re
import unicodedata

from fmretro import db_profile as DB
from retro2003.layer.port import COPIED_PERSONS
from retro2003.layer.records import MULT, prop_id

ORPHAN_ABSENT = set()          # filled by main from <country>_orphans.json ("absent")


def norm(n):                                             # "Cafu" (FM24 legend) = "Cafú" (the file)
    return "".join(c for c in unicodedata.normalize("NFKD", n.replace("ı", "i")) if not unicodedata.combining(c)).lower()


def person_by_name(names, first, name, club):
    """The file's person of that name; namesakes (Aldair twice): the one with a spell at the club."""
    cand = {u for u, ns in names.items() if norm(name) in {norm(n) for n in ns}}
    if len(cand) > 1:                # base persons absent from FM24 with no creation (Del Piero 1915386321)
        cand = {u for u in cand if not (u % MULT == 0 and u // MULT in ORPHAN_ABSENT)} or cand
    if len(cand) > 1:
        cand = {u for u in cand if (u, club) in first} or cand
    return next(iter(cand)) if len(cand) == 1 else None


def file_persons(out):
    """{uid: set of names} and {(uid, club): first history year} of the persons of the file (not deleted)."""
    names, first, dele = {}, {}, set()
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    parts = {}
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if prop == "1145392197":
            dele.add(u)
        elif prop in ("1348890209", "1349742177", "1348693601"):          # Pfna Psna Pcna
            v = re.search(r'<string id="new_value" value="([^"]*)"', r)
            if v and v.group(1):
                parts.setdefault(u, {})[prop] = v.group(1)
        elif prop == "1349281907":           # Plhs: the clubs a record names and the years it states
            ys = [int(y) for y in re.findall(r'<integer id="year" value="(\d+)"', r) if y != "1900"]
            if '<unsigned id="id" value="2036687218"/>' in r:          # the year column of a row being built
                ys += [int(v) for v in re.findall(r'<integer id="value" value="(\d+)"', r)]
            if not ys:
                continue
            for form, v in re.findall(r'<(large|integer) id="Ttea" value="(\d+)"', r):
                k = (u, int(v) // MULT if form == "large" else int(v))   # FM19/FM20 port rows keep <integer>
                first[k] = min(first.get(k, 9999), min(ys))
    for u, d in parts.items():
        if u in dele:
            continue
        n = set()
        if "1348693601" in d:
            n.add(d["1348693601"])
        if "1348890209" in d or "1349742177" in d:
            n.add(" ".join(x for x in (d.get("1348890209"), d.get("1349742177")) if x))
        names[u] = n
    return names, first


def added_players(country, folders=("cm0304_players", "young_players")):
    """Ids of the players no retro database has: from CM 03/04 (reference/2003/cm0304_players) and the young ones of FM13
    (reference/2003/young_players)."""
    out = set()
    for folder in folders:
        path = DB.ref(folder, f"{country}.csv")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out |= {int(line.split(",")[0]) for line in f.read().split("\n")[1:] if line}
    return out


def fm_ids(country):
    """{FM id: uid of the file's person}: the pairs of the FM13, FM 2008 and CM 03/04 readers (one id in every version)."""
    out = {}
    for name, field in (("cm0304_history", "cm_id"), ("fm08", "fm08_id"), ("fm13", "fm13_id")):
        path = DB.src(f"{country}_{name}.json")
        for k, v in (json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}).items():
            if v.get(field):
                out[v[field]] = int(k) * MULT if int(k) < 2 ** 32 else int(k)
    return out


def person_facts(country, out):
    """{uid: {player, club, born}} of the file's persons: type (Ptyp, else the creation record), last club, real birth year.
    A player who is a non-player too (type 3, the future coaches) is a player (user, 2026-12-27: Simeone stayed disliked at Athletic)."""
    facts = collections.defaultdict(dict)
    props = {prop_id(k): k for k in ("Ptyp", "Pcti", "Pdob")}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    for r in out:
        if '<unsigned id="dcty"' in r:
            u = re.findall(r'<large id="db_unique_id" value="(\d+)"', r)[-1]
            facts[int(u)].setdefault("player", '<unsigned id="dcty" value="2"/>' in r)
            continue
        m = key.search(r[:400])
        name = m and props.get(m.group(2))
        if not name:
            continue
        d, r = facts[int(m.group(1))], r.split('id="odvl"')[0]
        if name == "Ptyp":
            v = re.search(r'id="new_value" value="(\d+)"', r)
            d["player"] = bool(v) and v.group(1) in ("2", "3")
        elif name == "Pcti":
            v = re.search(r'id="Ttea" value="(\d+)"', r)
            d["club"] = int(v.group(1)) & 0xFFFFFFFF if v else None
        else:
            v = re.search(r'id="new_value" day="\d+" month="\d+" year="(\d+)"', r)
            if v:
                d["born"] = int(v.group(1)) - 20
    return facts


@functools.lru_cache(maxsize=None)
def _save_types(country: str) -> dict[int, int | None]:
    types = {}
    for path in (DB.src("fm19_save_persons.json"), DB.src(f"{country}_fm23_persons.json")):
        if os.path.exists(path):
            types.update({int(k): v.get("rtype") for k, v in json.load(open(path, encoding="utf-8")).items()})
    types.update({p: 2 for p in COPIED_PERSONS if p in types})
    return types


def save_type(country: str, pid: int) -> int | None:
    """A person's record type in the port's game (FM23 save), else in the FM19 save: 1 non-player, 2 player,
    5 stub, 16 deleted; None when in neither."""
    return _save_types(country).get(pid)


FM13_SHIFT = 20                                   # file birth dates = real + 20 years
