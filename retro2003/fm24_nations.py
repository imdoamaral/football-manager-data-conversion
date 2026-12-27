"""
fm24_nations.py
Nation of every club and nationality of every base person, from FM24's installed database: what the split needs when the source does not
say it (Guardiola, 1120, is a base person at a club of Qatar and the port writes no nationality of his: he was in no file, 2026-12-27).
The persons FM24 does not have come from the FM19 save.

Usage: python -m retro2003.fm24_nations      (once for all the countries, before fmretro.split_fm_xml; needs fm19_save_persons.json)
    → output/2003/src/save_club_nations.json   {club id: nation id}
      output/2003/src/save_nationality.json    {person uid: nation id}

Where (docs/formats/fm24_save.md): table_3.dat, u32 nation position at byte 13 of the club's record (662 of 662 clubs of the four rosters);
people_db.dat, u32 nation position at +9 of the birth date (3,585 of 3,640 persons as in the FM24 save). The FM19 save numbers the nations
in the same way (2,032 of 2,052 persons).
"""
import json
import re
import struct

from fmretro import db_profile as DB
from retro2003 import fm24_club_history as C24
from retro2003 import fm24_club_relations as FR
from retro2003 import fm24_db_reader as D

MULT, NONE = 2 ** 32 + 1, 0xFFFFFFFF
CLUB_NATION, PERSON_NATION = 13, 9            # the second one counted from the birth date


def nation_table(x: bytes) -> dict[int, int]:
    """{position: nation id} of table_9.dat. Each nation's record ends with [u32 position][u32 id][u32 id]; read from the last one back, the
    nearest one before the next nation's with a lower id (the ids rise): the first look-alike in the file gave Ukraine, Albania, Algeria,
    the Faroe Islands and Hong Kong a wrong id."""
    count = struct.unpack_from("<I", x, 8)[0]
    found = [[] for _ in range(count)]
    for m in re.finditer(rb"(?s)(?=(.{4})(.{4})\2)", x):
        position, nation = struct.unpack("<II", m[1] + m[2])
        if position < count and nation not in (0, NONE):
            found[position].append((m.start(), nation))
    out, end, above = {}, len(x), NONE
    for position in reversed(range(count)):
        before = [(o, n) for o, n in found[position] if o < end and n < above]
        if not before:
            raise SystemExit(f"table_9.dat: no nation at position {position} before byte {end} with an id below {above}")
        end, above = max(before)
        out[position] = above
    return out


def nation_at(record: bytes, offset: int, nations: dict[int, int]) -> int | None:
    """The nation id behind the position stored at the offset; None for a position that is no nation (-1 = none)."""
    return nations.get(struct.unpack_from("<I", record, offset)[0]) if len(record) >= offset + 4 else None


def club_nations(clubs: dict[int, bytes], nations: dict[int, int]) -> dict[int, int]:
    found = {club: nation_at(record, CLUB_NATION, nations) for club, record in clubs.items()}
    return {club: n for club, n in found.items() if n}


def person_nations(nations: dict[int, int], fm19_persons: dict[str, dict]) -> dict[int, int]:
    """{person id: nation id}: FM24's own value, else the one of the FM19 save."""
    ids = FR.person_ids()
    out = {}
    for person, record in D.records(D.database(), ids, set(ids.values())).items():
        found = D.identity(record)
        nation = nation_at(record, found[0] + PERSON_NATION, nations) if found else None
        if nation:
            out[person] = nation
    for person, values in fm19_persons.items():
        nation = nations.get(values.get("Pnti_index"))
        if nation:
            out.setdefault(int(person), nation)
    return out


def main() -> None:
    tables = C24.server_tables(C24.FM24_DB, ["table_3.dat", "table_9.dat"])
    nations = nation_table(tables["table_9.dat"])
    clubs = club_nations(FR.club_records(tables["table_3.dat"])[1], nations)
    with open(DB.src("fm19_save_persons.json"), encoding="utf-8") as f:
        persons = person_nations(nations, json.load(f))
    for name, values in (("save_club_nations.json", clubs), ("save_nationality.json", {p * MULT: n for p, n in persons.items()})):
        with open(DB.src(name), "w", encoding="utf-8") as f:
            json.dump(values, f)
    print(f"{len(clubs):,} clubs and {len(persons):,} persons with a nation → {DB.SRC_DIR}")


if __name__ == "__main__":
    main()
