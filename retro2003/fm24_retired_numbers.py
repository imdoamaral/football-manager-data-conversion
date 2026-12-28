"""
fm24_retired_numbers.py
The retired numbers FM24's installed database gives the clubs of a country's rosters json, to decide which were valid in 2003/04.
Reads only; the decisions go to reference/2003/retired_numbers_<country>.json, which the build applies (layer/base_lists.py).

table_extra_3.dat, one entry per club: [u8 count] + rows of 6 bytes [u8 number][u32 person position, ffffffff none][u8 reason], after
[ff + 3 bytes] twice and [00 00]. A row's club is the last entry start before it; where the next clubs' starts were not found, the row
may be theirs: they are listed as 'or' (Rogério Ceni's 1 was read at União São João and is São Paulo's, 2026-12-25).

Usage:
    python -m retro2003.fm24_retired_numbers <country>
"""

import bisect
import json
import re
import struct
import sys

from fmretro import db_profile as DB
from retro2003 import fm24_club_history as H
from retro2003 import fm24_club_relations as R
from retro2003 import fm24_db_reader as D

LIST = re.compile(rb"(?s)(?<=\xff.{3}\xff.{3}\0\0)(?=([\x01-\x28])[\x00-\x63](?:.{3}\x00|\xff{4})[\x00-\x08])")
ROW = re.compile(rb"(?s)([\x00-\xff])(.{4})([\x00-\x08])")
START = re.compile(rb"(?s)(?=(.{3}\x00).(?:.)\x00..\x01\x00\x00\x00\x01)")
NOBODY = -1
MAX_GAP = 60                      # clubs in a row whose start may be missed


def number_lists(x: bytes, persons) -> list[tuple[int, list[tuple[int, int | None, int]]]]:
    """[(offset, [(number, person id or None, reason)])] of every list whose persons all exist."""
    res = []
    for m in LIST.finditer(x):
        rows = []
        for k in range(m.group(1)[0]):
            r = ROW.match(x, m.start() + 1 + 6 * k)
            person = struct.unpack("<i", r.group(2))[0] if r else 0
            if not r or person != NOBODY and (person not in persons or person < 2):
                break
            rows.append((r.group(1)[0], None if person == NOBODY else persons[person], r.group(3)[0]))
        if len(rows) == m.group(1)[0]:
            res.append((m.start(), rows))
    return res


def club_starts(x: bytes, clubs) -> dict[int, int]:
    """{offset: club position} of the entries, which stand in the order of the positions."""
    starts, last = {}, 0
    for m in START.finditer(x):
        i = struct.unpack("<I", m.group(1))[0]
        if i in clubs and last < i <= last + MAX_GAP:
            starts[m.start()], last = i, i
    return starts


def retired_numbers(wanted: set[int]) -> list[tuple[int, list[int], list[tuple[int, int | None, int]]]]:
    """[(club, clubs of `wanted` it may be instead, rows)] of the lists of the clubs in `wanted`."""
    t = H.server_tables(H.FM24_DB, ["table_3.dat", "table_extra_3.dat"])
    clubs, _ = R.club_records(t["table_3.dat"])
    x = t["table_extra_3.dat"]
    starts = club_starts(x, clubs)
    order, res = sorted(starts), []
    for o, rows in number_lists(x, R.person_ids()):
        k = bisect.bisect(order, o) - 1
        if k < 0:
            continue
        position = starts[order[k]]
        end = starts[order[k + 1]] if k + 1 < len(order) else position + 1
        others = [clubs[p] for p in range(position + 1, end) if clubs.get(p) in wanted]
        if clubs[position] in wanted or others:
            res.append((clubs[position], others, rows))
    return res


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(DB.ref("rosters", f"{sys.argv[1].lower()}.json"), encoding="utf-8") as f:
        rosters = json.load(f)
    wanted, names = {int(c) for d in rosters["target"].values() for c in d}, rosters.get("names", {})
    found = retired_numbers(wanted)
    who = {p for _, _, rows in found for _, p, _ in rows if p}
    full = {u: (D.identity(r) or (None, ""))[1] for u, r in D.records(D.database(), R.person_ids(), who).items()}
    for club, others, rows in found:
        print(club, names.get(str(club)), "or " + ", ".join(f"{c} {names.get(str(c))}" for c in others) if others else "")
        for number, person, reason in rows:
            print(f"    {number:3} reason {reason} {person or '-'} {full.get(person, '')}")


if __name__ == "__main__":
    main()
