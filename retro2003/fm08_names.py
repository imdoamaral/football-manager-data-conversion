"""Names of FM 2008 for the persons of a country no source names and who have no copy (user, 2026-12-28: Emerson Pereira da Silva
308073, CA 133, left out of Brazil's file).

A base person absent from FM23 and FM24 without a name in the port, the FM19 save or the FM23 save is dropped by the build: nearly all of
them are in the port again under another id (user 2026-12-12). One whom FM23 has would be created without a name. This script finds those
who are not in the port again:

    python -m retro2003.fm08_names <country> [<country> ...] [--db "<FM 2008 db folder>"]
    → output/2003/src/<country>_fm08_names.json    {person id: {Pfna, Psna, Pcna, Pnti}}, read by layer.identity.create_absent_persons

FM 2008 has the same id and the same birth date, and nobody in the WHOLE port is the same person (is_copy): a copy may be in another
country's file or in rest_of_world (Julian Watts 2005865), and under another first name (Stephen / Steve Thomas 108294).
"""
import json
import os
import re
import sys
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.readers import fm08
from retro2003 import fm13_db_reader as X
from retro2003.layer.records import DELE_ID, MULT, prop_id

SOURCE_SHIFT = X.FILE_SHIFT - DB.DATE_SHIFT_YEARS          # birth dates of the port = real + 19 years
NAMES = {prop_id(k): i for i, k in enumerate(("Pfna", "Psna", "Pcna"))}
BORN, TYPE = prop_id("Pdob"), prop_id("Ptyp")
STUB = "5"                       # a person the port empties: no player, no staff (Raffaele Ioime 1408639)
PERSON = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
TEXT = re.compile(r'<string id="new_value" value="([^"]*)"')
DATE = re.compile(r'<date id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"')


class Known(typing.NamedTuple):
    """What a file says of a person: (first name, surname, common name) and the real birth date (year, month, day)."""
    names: tuple[str, str, str]
    born: tuple[int, int, int] | None


def persons(records: typing.Iterable[str]) -> dict[int, Known]:
    """{uid: Known} of the persons of a port file, without those it deletes or empties."""
    names, born, deleted, kind = {}, {}, set(), {}
    for r in records:
        m = PERSON.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        if prop == DELE_ID:
            deleted.add(u)
        elif prop == TYPE:
            v = re.search(r'id="new_value" value="(\d+)"', r)
            kind[u] = v and v.group(1)
        elif prop in NAMES:
            v = TEXT.search(r)
            if v:
                names.setdefault(u, ["", "", ""])[NAMES[prop]] = v.group(1)
        elif prop == BORN:
            v = DATE.search(r)
            if v and v.group(3) != "1900":
                born[u] = int(v.group(3)) - SOURCE_SHIFT, int(v.group(2)), int(v.group(1))
    deleted |= {u for u, k in kind.items() if k == STUB}
    return {u: Known(tuple(names.get(u, ("", "", ""))), born.get(u)) for u in (names.keys() | born.keys()) - deleted}


def is_copy(a: Known, b: Known) -> bool:
    """Whether b may be a in the port under another id. Wide on purpose, a duplicate in the game is worse than one person
    less: a word of the name in common with the same birth date, or the same full name born a year apart at most."""
    if not a.born or not b.born:
        return False
    if a.born == b.born:
        return bool(X.words(*a.names) & X.words(*b.names))
    return abs(a.born[0] - b.born[0]) <= 1 and X.same_name(a.names, b.names)


def names_for(absent: set[int], source: dict[int, Known], port: dict[int, Known], p08: dict[int, dict],
              named: set[int]) -> dict[int, dict]:
    """{person id: FM 2008's person} of the absent ones without a name (`named`: ids a save names) and without a copy."""
    found = {}
    for pid in sorted(absent - named):
        me, v = source.get(pid * MULT), p08.get(pid)
        if not me or any(me.names) or not me.born or not v or not v["dob"] or not (v["Psna"] or v["Pcna"]):
            continue
        him = Known(tuple(v[k] or "" for k in ("Pfna", "Psna", "Pcna")), tuple(int(x) for x in v["dob"].split("-")))
        if him.born == me.born and not any(u != pid * MULT and is_copy(him, x) for u, x in port.items()):
            found[pid] = v
    return found


def base_ids(source: dict[int, Known]) -> set[int]:
    """The base persons of a country's file. Not only those FM23 lacks: it has Gilbert Bodart (1742, coach of Oostende), whom no save names
    (Belgium, 2026-12-31)."""
    return {u // MULT for u in source if u % MULT == 0}


def saved_names(country: str) -> set[int]:
    """Ids the FM19, FM23 or FM24 save names: the build takes the name from there."""
    f19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))
    named = {int(k) for k, v in f19.items() if v.get("Psna") or v.get("Pcna")}
    for name in ("fm23_names", "fm24_identity"):
        path = DB.src(f"{country}_{name}.json")
        if os.path.exists(path):
            named |= {int(k) for k in json.load(open(path, encoding="utf-8"))}
    return named


def main() -> None:
    args = sys.argv[1:]
    db = fm08.DEFAULT_DB
    if "--db" in args:
        i = args.index("--db")
        db = args[i + 1]
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    p08, nations = fm08.both(db), fm08.nations(fm08.load(db, "server_db.dat"))
    port = persons(H.records(DB.MASTER))
    for country in (a.lower() for a in args):
        source = persons(H.records(DB.src(f"{country}.xml")))            # with the players the country's lists add
        found = names_for(base_ids(source), source, port | source, p08, saved_names(country))
        path = DB.src(f"{country}_fm08_names.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({str(i): {"Pfna": v["Pfna"], "Psna": v["Psna"], "Pcna": v["Pcna"],
                                "Pnti": nations.get(v.get("nation_at"), (None,))[0]} for i, v in found.items()},
                      f, ensure_ascii=False, indent=0)
        print(f"{country}: {len(found)} without a name or a copy, named by FM 2008 → {path}")
        for i, v in found.items():
            print(f"  {i} {v['Pfna']} {v['Psna']} ({v['Pcna']}) {v['dob']}")


if __name__ == "__main__":
    main()
