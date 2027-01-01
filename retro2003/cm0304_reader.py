"""
cm0304_reader.py
Players of the Championship Manager 03/04 original database (2003-11-21) that no retro file has, as records of the
country's source file. The retro databases come from this one, so its values are theirs; it completes the squads only and
is not a reference of attributes for the other players (user, 2026-12-24).

Who: reference/2003/cm0304_players/<country>.csv (cm_id, person, birth, club = FM24 club id, club_name, basis), proposed
by retro2003.cm0304_find, which leaves out everybody who may already be in the retro databases.
The database is read by fmretro/readers/cm0304.py. Format: docs/formats/cm0304_database.md.

Usage:
    python -m retro2003.cm0304_reader <country>      (before fmretro.split_fm_xml, which adds the records)
        writes output/2003/src/<country>_cm0304.xml  - records only, in the form and with the dates of the FM23 port
"""

import collections
import csv
import json
import sys

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from fmretro.readers import cm0304 as R
from fmretro.readers.cm0304 import (ATTRIBUTES, NONE, PERSONALITY, TABLES, day, decode, load, name_tables, nation_ids, persons_at,
                                    positions, u32)
from retro2003.layer.careers import history_rows

MULT = 2 ** 32 + 1
FILE_YEARS = 19                     # 2003 dates → the FM23 port's
DRAWN_PA = {-1: -8, -2: -9}         # the retro's own conversion of the drawn potential
def careers():
    """{person id: history rows} of the seasons before the case's."""
    of = R.careers()
    return lambda uid: [x for x in of(uid) if x["year"] < DB.SEASON_END_YEAR - 1]


def records(uid, club, v, history, nations, home):
    b = Builder(uid * MULT)
    iso = lambda d: d.replace(year=d.year + FILE_YEARS, day=28 if (d.month, d.day) == (2, 29) else d.day).isoformat()
    b.integer("Ptyp", 2, 1)
    # an id FM24 has comes back from the merge with its modern career: cleared (the layer drops the clears of the persons
    # it creates, whose lists are empty)
    for prop in ("Plhs", "Pnph", "Pacl"):
        b.rec(prop, ['<record id="new_value">', '\t<integer id="lsop" value="3"/>', "</record>"])
    for prop, name in zip(("Pfna", "Psna", "Pcna"), v["names"]):
        if name:
            b.string(prop, name)
    b.date("Pdob", iso(v["birth"]))
    b.ref("Pnti", "Nnat", nations[v["nation"]])
    b.ref("Pcti", "Ttea", club)
    if v["joined"]:
        b.date("Pcjd", iso(v["joined"]))
    if v["expires"] and v["expires"].year >= DB.SEASON_END_YEAR:
        b.date("Pcex", iso(v["expires"]))
    if v["wage"]:
        b.integer("Pcwg", v["wage"])
    for prop, k in (("PHRP", "home"), ("PCRP", "current"), ("PWRP", "world"), ("PCAB", "ca")):
        b.integer(prop, v[k])
    b.integer("PPAB", DRAWN_PA.get(v["pa"], v["pa"]))
    for prop, x in zip(PERSONALITY, v["personality"][1:]):
        if x:
            b.integer(prop, x, 10)
    for prop, x in positions(v["player"]).items():
        b.integer(prop, 0 if x <= 1 else x)
    for i, a in ATTRIBUTES.items():
        if v["player"][i]:                      # 0 = not set: left to the game, as in the original
            b.attribute("PD" + a, v["player"][i])
    if nations[v["nation"]] == home:                # home-grown in the country of the file
        b.list_row("Phgn", {"nati": home, "hgty": 1})
    for row, yror in history_rows(history, DB.SEASON_END_YEAR):
        b.history_row(row, yror)
    return b.out


def names_of(person: str, names: tuple[str | None, ...]) -> tuple[str | None, ...] | None:
    """CM 03/04's names of the player the list calls `person`; the first two change places when the list has them the other way round: most
    Turks have the surname first in the database (Kocabey Mustafa 457379; 2026-12-30). None: another person."""
    first, surname, common = names
    if person.startswith(" ".join(n for n in (first, surname) if n)):
        return names
    return (surname, first, common) if first and surname and person.startswith(f"{surname} {first}") else None


def fm24_club_ids(country: str) -> dict[int, int]:
    """{club id of CM 03/04: the id FM24 has the club by} (rosters json "cm_successor"), only for data read from CM 03/04: the id may be another
    club's since then (129564: Stasiak Opoczno in CM 03/04, KSZO Ostrowiec in every later game; Poland, 2026-12-31)."""
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        return {int(a): int(b) for a, b in (json.load(f).get("cm_successor") or {}).items()}


def in_fm24_ids(rows: list[dict], ids: dict[int, int]) -> list[dict]:
    """A career's rows under FM24's club ids."""
    return [{**r, "Ttea": ids.get(r["Ttea"], r["Ttea"])} for r in rows]


def main():
    country = sys.argv[1].lower()
    with open(DB.ref("cm0304_players", f"{country}.csv"), encoding="utf-8") as f:
        wanted = list(csv.DictReader(f))
    server = load("server_db.dat")
    with open(DB.ref("nations", f"{country}.json"), encoding="utf-8") as f:
        home = json.load(f)["nation"]
    p, names, career, nations = load("people_db.dat"), name_tables(server), careers(), nation_ids(server)
    at = persons_at(p, names)
    out, stats, ids = [], collections.Counter(), fm24_club_ids(country)
    for w in wanted:
        uid = int(w["cm_id"])
        v = decode(p, *at[uid], names, TABLES) if uid in at else None
        full = " ".join(n for n in v["names"][:2] if n) if v else None
        names_right = names_of(w["person"], v["names"]) if v else None
        if not names_right or v["birth"].isoformat() != w["birth"]:
            raise SystemExit(f"{uid} {w['person']} {w['birth']}: the database has {full} {v and v['birth']}")
        v["names"] = names_right
        rec = records(uid, int(w["club"]), v, in_fm24_ids(career(uid), ids), nations, home)
        out += rec
        stats["players"] += 1
        stats["records"] += len(rec)
        stats["without attributes"] += not any(v["player"][i] for i in ATTRIBUTES if i not in (38, 39))
        stats["without a career"] += not career(uid)
    path = DB.src(f"{country}_cm0304.xml")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(country, dict(stats), "→", path)


if __name__ == "__main__":
    main()
