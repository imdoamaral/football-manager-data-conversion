"""
international_clubs.py
The complement of retro2003.international (titles of the national teams, awards): the history of the clubs' international competitions and
the records of competitions that belong to no country. To import once, not with every country.

Why: the splitter gives each competition to a country, so the port's edits of the Champions League or the Libertadores are in no file and
FM24 keeps every edition (user, 2026-12-27, first seen in the World Cup).

- History: FM24's own rows (retro2003.fm24_comp_history), as in the countries' files: every season that starts in 2003 or later (user,
  2026-12-10), so the 2003 Super Cup goes and the 2002/03 Champions League stays. The port's deletes stop between 2019 and 2022.
- Records: the port's clears in COMPETITIONS_WITH_RECORDS, and the World Cup's from the user's editor export (2026-12-27).
- Check: an edition of COMPETITIONS that no file deletes, or that two files delete (the second delete fails in the editor).

Usage: python -m retro2003.international_clubs
    writes output/2003/fm24/international_clubs_fm24.xml and checks it together with international_fm24.xml
"""
import collections
import mmap
import os
import re
import sys

from fmretro import db_profile as DB
from fmretro.fm21_club_history import CHST_PROP, chst_delete_record
from fmretro.record_ids import new_record_id, restart
from retro2003.fm24_comp_history import installed_rows
from retro2003.layer.records import FOOTER, HEADER, MULT, fourcc, to_fm24

# Ids: competitions whose history the port deletes. Names marked * are read from the winners, the others are confirmed (log, 2026-12-08)
COMPETITIONS = {
    1301394: "UEFA Champions League", 1301396: "UEFA Cup", 1301397: "UEFA Super Cup", 102415: "Copa Libertadores *",
    317567: "Copa Sudamericana *", 102418: "Recopa Sudamericana *", 127286: "AFC Champions League *", 127299: "CAF Champions League *",
    121092: "Club World Cup *", 1301393: "Intercontinental Cup *"}
COMPETITIONS_WITH_RECORDS = (1301394, 1301396, 1301397, 1301388)     # 1301388: European Championship
WORLD_CUP_EDITOR = "world_cup_editor.xml"
FIRST_SEASON = DB.SEASON_END_YEAR - 1
OUTPUT = "international_clubs_fm24.xml"
RECORD_RE = re.compile(r"\t\t<record>.*?\n\t\t</record>", re.S)
RECORD_FIELD = re.compile(r"C[A-Z]{2}[a-z]$")                        # CFGn, CWLs...: the competition's records, not its names or rules


def number(name: str, rec: str) -> int:
    return int(re.search(rf'id="{name}" value="(\d+)"', rec).group(1))


def edition_delete(comp: int, r: dict) -> str:
    """Delete of one row of installed_rows, in the form of the countries' files."""
    if not r["known"] or -1 in (*r["pla"], r["plwn"], r["host"]):
        sys.exit(f"competition {comp}, {r['year']}: a column of the row is not decoded: {r}")
    rec = to_fm24(chst_delete_record(comp, r))
    return re.sub(r'<integer id="stad" value="(\d+)"/>', lambda m: f'<large id="stad" value="{int(m.group(1)) * MULT}"/>', rec)


def port_record_clears(path: str) -> list[str]:
    """The port's clears of the records, the last edit of each field (UEFA Cup, CHGg: 17 → 1 → 0)."""
    last = {}
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        for comp in COMPETITIONS_WITH_RECORDS:
            for hit in re.finditer(rb'database_table_type" value="25"/>\s*<large id="db_unique_id" value="%d"/>\s*'
                                   rb'<unsigned id="property" value="(\d+)"/>' % (comp * MULT), m):
                field = fourcc(int(hit.group(1)))
                if RECORD_FIELD.match(field):
                    start = m.rfind(b"\t\t<record>", 0, hit.start())
                    end = m.find(b"\n\t\t</record>", hit.end()) + len(b"\n\t\t</record>")
                    last[comp, field] = m[start:end].decode("utf-8").replace("\r", "")
    for key, rec in last.items():
        if not re.search(r'<null id="new_value"/>|id="new_value" value="0?"', rec):
            sys.exit(f"{path}: record {key} is not a clear: {rec}")
    return [to_fm24(r) for r in last.values()]


def world_cup_record_clears(path: str) -> list[str]:
    """The records cleared by the user in the editor; its history deletes are in international_fm24.xml."""
    with open(path, encoding="utf-8") as f:
        return [r for r in RECORD_RE.findall(f.read()) if str(number("property", r)) != str(CHST_PROP)]


def history_deletes(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        return [r for r in RECORD_RE.findall(f.read()) if str(number("property", r)) == str(CHST_PROP)]


def deleted_editions(records: list[str]) -> collections.Counter:
    """{(competition, year): most times one row is deleted}. A year may have two rows (23114688, 2004: other stadium)."""
    out = collections.Counter()
    for rec, n in collections.Counter(re.sub(r'id="db_random_id" value="\d+"', "", r) for r in records).items():
        key = number("db_unique_id", rec) // MULT, number("year", rec)
        out[key] = max(out[key], n)
    return out


def edition_problems(expected: set[tuple[int, int]], deleted: collections.Counter) -> list[str]:
    return ([f"competition {c}, {y}: stays in FM24" for c, y in sorted(expected - set(deleted))]
            + [f"competition {c}, {y}: deleted {n} times" for (c, y), n in sorted(deleted.items()) if n > 1])


def main():
    restart("international_clubs")
    rows = installed_rows()
    late = [(c, r) for c in COMPETITIONS for r in sorted(rows[c], key=lambda r: r["year"]) if r["chsy"] >= FIRST_SEASON]
    out = [edition_delete(c, r) for c, r in late]
    clears = port_record_clears(DB.MASTER) + world_cup_record_clears(DB.ref("comp_history", WORLD_CUP_EDITOR))
    out += [re.sub(r'(id="db_random_id" value=")\d+', lambda m: m.group(1) + str(new_record_id()), r) for r in clears]
    path = DB.out(OUTPUT)
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEADER + "".join(r.rstrip("\n") + "\n" for r in out) + FOOTER)
    for c, n in collections.Counter(c for c, _ in late).items():
        print(f"  {COMPETITIONS[c]}: {n} editions deleted")
    print(f"  records cleared: {len(clears)}\n{len(out)} records → {path}")

    other = DB.out("international_fm24.xml")
    written = history_deletes(path) + (history_deletes(other) if os.path.exists(other) else [])
    problems = edition_problems({(c, r["year"]) for c, r in late}, deleted_editions(written))
    print("\n".join(problems) or "check: no edition left, none deleted twice")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
