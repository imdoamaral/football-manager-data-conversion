"""
international_all.py
The two files that belong to no country in one, because the editor loads one XML at a time (user, 2026-12-27): the titles of the national
teams and the awards (retro2003.international) and the clubs' international competitions (retro2003.international_clubs).
Runs both, joins their records and stops when an edition or a field is written by both: the second change would fail in the editor.

Usage: python -m retro2003.international_all
    writes output/2003/fm24/international_all_fm24.xml
"""
import re
import sys

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id, restart
from retro2003 import international, international_clubs
from retro2003.layer.records import FOOTER, HEADER

RECORD_RE = re.compile(r"\t\t<record>.*?\n\t\t</record>", re.S)
RANDOM_ID = re.compile(r'(id="db_random_id" value=")\d+')


def key(rec: str) -> tuple[str, ...]:
    """What a record changes: entity, property and, for a row of a list, its year."""
    year = re.search(r'id="(?:year|AHye)" value="(\d+)"', rec)
    return tuple(re.search(rf'id="{k}" value="(\d+)"', rec).group(1)
                 for k in ("database_table_type", "db_unique_id", "property")) + ((year.group(1),) if year else ())


def join(first: list[str], second: list[str]) -> list[str]:
    """The records of both, with new record ids."""
    if both := {key(r) for r in first} & {key(r) for r in second}:
        sys.exit(f"changes in both files (table type, id, property, year): {sorted(both)[:10]}")
    return [RANDOM_ID.sub(lambda m: m.group(1) + str(new_record_id()), r) for r in first + second]


def main() -> int:
    international.main()
    if international_clubs.main():
        return 1
    parts = []
    for name in ("international_fm24.xml", international_clubs.OUTPUT):
        with open(DB.out(name), encoding="utf-8") as f:
            parts.append(RECORD_RE.findall(f.read()))
    restart("international_all")
    out = join(*parts)
    path = DB.out("international_all_fm24.xml")
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEADER + "".join(r + "\n" for r in out) + FOOTER)
    print(f"{len(parts[0]):,} + {len(parts[1]):,} = {len(out):,} records → {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
