"""
competition_ids.py
The competitions a country's clubs play in, with their ids and names, to confirm in the editor before the country gets a file of its own
(COMP_NATION in fmretro/split_fm_xml.py; docs/case-studies/2003-04/ids_confirmed.md). Nothing is guessed: each row comes from the data.

Usage: python -m retro2003.competition_ids <country> [<country> ...]     (names of NNAT_NATION; --todo = those of CM 03/04 without ids)
    prints a table per country; needs save_club_nations.json (python -m retro2003.fm24_nations)

  2003/04  clubs whose last division (Cdvi) in the source is this competition: a club whose division the source leaves as it was does not count
  FM24     clubs whose division in FM24's installed database is this competition (table_24.dat)
  name     FM24's own, by id: lang_db.dat, then the later lang_update_db.dat (<language>_25.dat, 8 = English)
"""
import collections
import glob
import json
import os
import re
import struct
import sys
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro import fm21_save_reader as R
from fmretro.nations import CM0304_COUNTRIES, COMP_NATION, NNAT_NATION
from retro2003 import fm24_club_history as C24
from retro2003.cm0304_clubs import team_values

LANGUAGE_FILE, NATION_FILE = "8_25.dat", "8_9.dat"
NONE32, MIN_CLUBS = 0xFFFFFFFF, 4            # fewer clubs than MIN_CLUBS in both columns: left out
DIVISION = f'property" value="{int.from_bytes(b"Cdvi", "big")}"'


def names_in(x: bytes) -> dict[int, str]:
    """{competition id: name}: [u32 count] at byte 8, then per entry [u32 id] and three texts, each [u32 length][utf-8][u8 gender]."""
    out, p = {}, 12
    for _ in range(struct.unpack_from("<I", x, 8)[0]):
        comp = struct.unpack_from("<I", x, p)[0]
        p += 4
        for text in range(3):
            size = struct.unpack_from("<I", x, p)[0]
            if text == 0:
                out[comp] = x[p + 4:p + 4 + size].decode("utf-8")
            p += 5 + size
    return out


def nations_in(x: bytes) -> dict[int, str]:
    """{nation id: name}: [u32 count] at byte 8, then per entry [u32 id], the name and the short name with a gender byte, the code of three
    letters without one, the nationality with one."""
    out, p = {}, 12
    for _ in range(struct.unpack_from("<I", x, 8)[0]):
        nation = struct.unpack_from("<I", x, p)[0]
        p += 4
        for text, gender in enumerate((1, 1, 0, 1)):
            size = struct.unpack_from("<I", x, p)[0]
            if text == 0:
                out[nation] = x[p + 4:p + 4 + size].decode("utf-8")
            p += 4 + size + gender
    return out


def competition_names() -> dict[int, str]:
    return installed_names(LANGUAGE_FILE, names_in)


def nation_names() -> dict[int, str]:
    return installed_names(NATION_FILE, nations_in)


def installed_names(name: str, read: typing.Callable[[bytes], dict[int, str]]) -> dict[int, str]:
    """The newest file last: an update names only what it changes."""
    out = {}
    root = os.path.dirname(os.path.dirname(C24.FM24_DB))
    for path in sorted(glob.glob(os.path.join(root, "*", "*", "lang*db.dat"))):
        copy = DB.src("save_cache", "fm24_" + os.path.basename(os.path.dirname(path)) + "_lang.fmf")
        os.makedirs(os.path.dirname(copy), exist_ok=True)
        with open(path, "rb") as f, open(copy, "wb") as g:
            g.write(f.read()[8:])                                  # the container follows 8 bytes, as in server_db.dat
        files, data = R.read_container(copy)
        out.update(read(R.extract(data, files[name])))
        os.remove(copy)
    return out


def source_divisions(path: str) -> dict[int, int]:
    """{club id: competition id} of the source, its last record."""
    out = {}
    for r in H.records(path):
        if DIVISION in r[:400]:
            value = re.split(r'id="o[ld]vl"', r)[0]
            m = re.search(r'id="competition" value="(\d+)"', value)
            if m:
                out[int(re.search(r'db_unique_id" value="(\d+)"', r)[1]) & NONE32] = int(m[1]) & NONE32
    return out


def fm24_divisions() -> dict[int, int]:
    t = C24.server_tables(C24.FM24_DB, ["table_24.dat", "table_25.dat"])
    comps = C24.index_table(t["table_25.dat"])
    return {club: comps[v[1]] for club, v in team_values(t["table_24.dat"]).items() if v[1] in comps}


def main() -> None:
    countries = [a.lower() for a in sys.argv[1:] if a != "--todo"]
    if "--todo" in sys.argv:
        countries += [c for c in CM0304_COUNTRIES if c not in set(COMP_NATION.values())]
    unknown = [c for c in countries if c not in NNAT_NATION.values()]
    if not countries or unknown:
        sys.exit(f"{__doc__}\nnot in NNAT_NATION: {unknown}" if unknown else __doc__)
    with open(DB.src("save_club_nations.json"), encoding="utf-8") as f:
        nation = {int(club): NNAT_NATION.get(n) for club, n in json.load(f).items()}
    names, found = competition_names(), collections.defaultdict(lambda: [0, 0])
    for column, divisions in enumerate((source_divisions(DB.MASTER), fm24_divisions())):
        for club, comp in divisions.items():
            found[nation.get(club), comp][column] += 1
    for country in countries:
        print(f"\n### {country}\n\n| Id | Name in FM24 | Clubs 2003/04 | Clubs FM24 |\n|---|---|---|---|")
        for (_, comp), (then, now) in sorted(((k, v) for k, v in found.items() if k[0] == country), key=lambda x: (-x[1][0], -x[1][1])):
            if max(then, now) >= MIN_CLUBS:
                print(f"| {comp} | {names.get(comp, '(not in FM24)')} | {then} | {now} |")


if __name__ == "__main__":
    main()
