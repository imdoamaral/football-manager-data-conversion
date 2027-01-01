"""
fm24_club_links.py
The reserve teams FM24 links to each club (type 4: B team, 5: another reserve team), read from its installed database. The link is a
row of the main club's affiliations (Cafl): a build that clears the list has to write it again (layer.affiliations.reserve_team_links;
Barcelona B without Barcelona in the user's game, 2026-12-27).

Where (docs/formats/fm24_save.md): club_links.dat of server_db.dat, 12 bytes, then rows of 47 bytes:
[u32 position of the main club][u8 type][u32 options][u32 position of the affiliated club][2 x (u16 day, u16 year): start, end]...
The options are one bit each, in the order of the editor's row. Checked against 303 affiliation deletes of the FM19 / FM23 sources
whose row FM24 still has; UsSK (8) and cpsd (15) only by their place in the row.

Usage: python -m retro2003.fm24_club_links <country> [<country> ...]
    writes output/2003/src/<country>_fm24_club_links.json: [{"club", "team", "type", "start": year or null, "options": [names]}] of
    the clubs of the rosters' divisions
"""
import json
import struct
import sys

from fmretro import db_profile as DB
from retro2003 import fm24_club_history as C24

HEAD, ROW = 12, 47
RESERVES = (4, 5)
OPTIONS = {1: "frly", 2: "golo", 3: "fotb", 4: "plfr", 5: "yutr", 6: "perm", 7: "smbo", 8: "UsSK", 9: "fnhl", 10: "hlwf", 13: "mrrl",
           14: "scks", 15: "cpsd", 16: "ualf", 17: "lpfs"}


def read_links(table: bytes, clubs: dict[int, int]) -> list[dict]:
    """Every link to a reserve team. clubs: {position: club id}."""
    count = struct.unpack_from("<I", table, 8)[0]
    if len(table) != HEAD + ROW * count:
        raise ValueError(f"club_links.dat: {len(table)} bytes, expected {HEAD + ROW * count} for {count} rows of {ROW}")
    out = []
    for o in range(HEAD, len(table), ROW):
        club, kind, options, team, _, year = struct.unpack_from("<IBIIHH", table, o)
        if kind in RESERVES and club in clubs and team in clubs:
            out.append({"club": clubs[club], "team": clubs[team], "type": kind, "start": None if year == 1900 else year,
                        "options": [name for bit, name in OPTIONS.items() if options >> bit & 1]})
    return out


def linked_clubs(table: bytes, clubs: dict[int, int]) -> set[int]:
    """The clubs of every link of any type, on either side. clubs: {position: club id}."""
    rows = (struct.unpack_from("<IBII", table, o) for o in range(HEAD, len(table), ROW))
    return {clubs[c] for main_club, _, _, other in rows for c in (main_club, other) if c in clubs}


def link_types(table: bytes, clubs: dict[int, int]) -> dict[tuple[int, int], set[int]]:
    """{(main club, affiliate): types} of every link. clubs: {position: club id}."""
    res: dict[tuple[int, int], set[int]] = {}
    for o in range(HEAD, len(table), ROW):
        club, kind, _, team = struct.unpack_from("<IBII", table, o)
        if club in clubs and team in clubs:
            res.setdefault((clubs[club], clubs[team]), set()).add(kind)
    return res


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    t = C24.server_tables(C24.FM24_DB, ["table_3.dat", "club_links.dat"])
    links = read_links(t["club_links.dat"], C24.index_table(t["table_3.dat"]))
    for country in sys.argv[1:]:
        with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
            clubs = {int(c) for l in json.load(f)["target"].values() for c in l}
        mine = [r for r in links if r["club"] in clubs]
        path = DB.src(f"{country}_fm24_club_links.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(mine, f, indent=0)
        print(f"{country}: {len(mine)} reserve teams of {len({r['club'] for r in mine})} clubs → {path}")


if __name__ == "__main__":
    main()
