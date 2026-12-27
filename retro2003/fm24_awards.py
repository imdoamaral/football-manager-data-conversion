"""
fm24_awards.py
Award history (AWsh) of FM24's own database, as installed: read where the rows have to match (retro2003.international).

server_db.dat, table_12.dat (decoded 2026-12-27; 639 of the 647 rows the FM19 original deletes found by award, year and winner,
their three names equal in all): header 13 bytes (the number of rows is the u32 at 8), then rows of
variable length, then 9 bytes:
  u8, u32 award INDEX (table_0.dat), u16 year, 3 x u32 person INDEX,
  3 x u16 points (AH1i-AH3i), 3 x u16 (A1i2-A3i2), 3 x u32 position (AHp1-AHp3),
  3 x string (u32 length, UTF-8), 3 x (u32 team id, u32 its high half), 3 x u32 nation INDEX, 3 x u8 age, 2 x u8 (AHnd, Ahnt),
  u32 row number, u32 id, u32 id.
Points, ages: 0 = null in the XML. Persons, teams, nations: all ones = none.
The position is one bit, 0 = null, written in the XML as it is here (confirmed in the editor, 2026-12-27); the FM19 / FM23 XMLs have the bits
in another order and write some of the zeros as 16384.
"""
import struct
import sys
import typing

from retro2003 import fm24_club_history as H
from retro2003.fm24_club_relations import person_ids

NONE = 0xFFFFFFFF
HEAD, TAIL = struct.Struct("<xIH3I6H3I"), struct.Struct("<6I3I3B2B3I")


class Award(typing.NamedTuple):
    """One year of an award; the tuples have the first, second and third."""
    award: int | None
    year: int
    names: tuple[str, ...]
    persons: tuple[int | None, ...]
    teams: tuple[int | None, ...]
    nations: tuple[int | None, ...]
    points: tuple[int, ...]
    second_points: tuple[int, ...]
    positions: tuple[int, ...]            # 0 = null
    ages: tuple[int, ...]
    flags: tuple[int, int]


def parse_row(x: bytes, o: int, awards: dict, persons: dict, nations: dict) -> tuple[Award, int]:
    """The row at `o` and the place of the next one."""
    start = o
    award, year, *v = HEAD.unpack_from(x, o)
    o += HEAD.size
    names = []
    for _ in range(3):
        n = struct.unpack_from("<I", x, o)[0]
        names.append(x[o + 4:o + 4 + n].decode("utf-8"))
        o += 4 + n
    t = TAIL.unpack_from(x, o)
    if t[15] != t[16]:
        sys.exit(f"table_12: no award row at {start}: ids {t[15]} and {t[16]}")
    look = lambda table, i: None if i == NONE else table[i]            # an unknown index stops the script
    teams = tuple(None if t[k] == NONE else t[k + 1] << 32 | t[k] for k in (0, 2, 4))
    return Award(awards.get(award), year, tuple(names), tuple(look(persons, i) for i in v[:3]), teams,
                 tuple(look(nations, i) for i in t[6:9]), tuple(v[3:6]), tuple(v[6:9]),
                 tuple(v[9:12]), t[9:12], t[12:14]), o + TAIL.size


def installed_awards(wanted: typing.Container[int], first_year: int) -> list[Award]:
    """The rows of the awards `wanted` from `first_year` on."""
    t = H.server_tables(H.FM24_DB, ["table_0.dat", "table_9.dat", "table_12.dat"])
    awards, nations, persons, x = H.index_table(t["table_0.dat"]), H.index_table(t["table_9.dat"]), person_ids(), t["table_12.dat"]
    out, o, n = [], 13, struct.unpack_from("<I", x, 8)[0]
    for _ in range(n):
        row, o = parse_row(x, o, awards, persons, nations)
        if row.award in wanted and row.year >= first_year:
            out.append(row)
    if len(x) - o != 9:
        sys.exit(f"table_12: {len(x) - o} bytes left (9 expected) after the {n} rows of its header")
    return out
