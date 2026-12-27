"""
international.py
One small file for what belongs to no country: the titles of the national teams and the awards of the years the game has not played yet.
To import once, not with every country: a second delete of the same row fails in the editor.

Why: the splitter gives each record to a country, and the competition history (chst) of the World Cup or the Euros and the awards (AWsh)
of the retro database are of none: Spain still showed World Cup 2010 and Euro 2008 in game (user's prints, 2026-12-27). The nation's own
results (Tchl) are another list, deleted in the country's file.

- Titles: every row from SEASON_END_YEAR on of the competitions whose placed teams are nations at least half of the time (an old nation
  is not in the table; the best placed "other" competition has 8 %), read from FM24's installed database (retro2003.fm24_comp_history), as
  the retro database deletes the rows of FM19 / FM23.
- Awards: only those the retro database deletes; the rows are FM24's (retro2003.fm24_awards), those after 2018 too. A list the retro
  database clears is cleared.

Usage: python -m retro2003.international
    writes output/2003/fm24/international_fm24.xml and prints the rows it could not write (delete them in the editor)
"""
import collections
import glob
import json
import mmap
import re
import sys

from fmretro import db_profile as DB
from fmretro import fm21_club_history as F
from fmretro.record_ids import new_record_id, restart
from retro2003 import fm24_awards as A
from retro2003 import fm24_club_history as H
from retro2003 import fm24_comp_history as C
from retro2003.layer.records import FOOTER, HEADER, MULT, prop_id, to_fm24

AWSH_ID = prop_id("AWsh")
TITLE_FLAGS = 0                  # chtf: the others are 31 tournaments without a winner (8: 2020 and 2021) and one row of 2006 (1)
SEASON_NOT_SET = 2000            # chsy / chey of a tournament: the editor writes the year of the row


def national_competitions(rows: dict, nations: set[int]) -> list[int]:
    """Competitions whose placed teams are nations at least half of the time."""
    out = []
    for c, own in rows.items():
        placed = [t for r in own for t in r["pla"] if t is not None]
        if c is not None and placed and 2 * sum(t in nations for t in placed) >= len(placed):
            out.append(c)
    return sorted(out)


def title_delete(comp: int, r: dict) -> str | None:
    """Delete of a row of fm24_comp_history.installed_rows; None = a column of it is not known."""
    if -1 in (*r["pla"], *r["hosts"], r["plwn"], r["host"]) or r["chtf"] != TITLE_FLAGS or r["cnod"]:
        return None
    season = {k: r["year"] if r[k] == SEASON_NOT_SET else r[k] for k in ("chsy", "chey")}
    rec = to_fm24(F.chst_delete_record(comp, {**r, **season}))
    return re.sub(r'<integer id="stad" value="(\d+)"/>', lambda m: f'<large id="stad" value="{int(m.group(1)) * MULT}"/>', rec)


def award_record(award: int, body: list[str]) -> str:
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="0"/>',
                      f'\t\t\t<large id="db_unique_id" value="{award * MULT}"/>', f'\t\t\t<unsigned id="property" value="{AWSH_ID}"/>',
                      '\t\t\t<record id="new_value">', *("\t\t\t\t" + x for x in body), "\t\t\t</record>",
                      '\t\t\t<integer id="version" value="3569"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def award_delete(r: A.Award) -> str:
    """Delete of one year of an award, columns in the order of the retro database's own deletes. The form was confirmed in the editor by the
    user (2026-12-27): an empty place is a null team and an empty name, a position FM24's own number."""
    def simple(kind, k, v):
        return [f'<null id="{k}"/>' if v is None else f'<{kind} id="{k}" value="{v}"/>']

    def ref(k, field, v):
        if v is None:
            return [f'<null id="{k}"/>']
        # a created team keeps its own uid (hi x 2^32 + id), a base one is hi == id
        return [f'<record id="{k}">', f'\t<large id="{field}" value="{v}"/>', "</record>"]

    uid = lambda v: None if v is None else v * MULT
    # a tab inside a name (Darío Cvitanich, 2013) reads as a space unless it is written as a number
    text = lambda s: s.replace("&", "&amp;").replace("\t", "&#9;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
    old = simple("integer", "AHye", r.year)
    for k in range(3):
        old += [*ref(f"AH{k + 1}p", "Pers", uid(r.persons[k])), *ref(f"AH{k + 1}t", "Ttea", r.teams[k]),
                f'<string id="AH{k + 1}n" value="{text(r.names[k])}"/>', *simple("unsigned", f"AH{k + 1}i", r.points[k] or None)]
    for k in range(3):
        old += ref(f"AH{k + 1}c", "Nnat", uid(r.nations[k]))
    for k in range(3):
        old += simple("unsigned", f"A{k + 1}i2", r.second_points[k] or None)
    for k in range(3):
        old += simple("unsigned", f"AHp{k + 1}", r.positions[k] or None)
    for k in range(3):
        old += simple("integer", f"A{k + 1}ag", r.ages[k] or None)
    old += [f'<boolean id="{k}" value="{"true" if v else "false"}"/>' for k, v in zip(("AHnd", "Ahnt"), r.flags)]
    return award_record(r.award, ['<integer id="lsop" value="2"/>', '<record id="olvl">', *("\t" + x for x in old), "</record>"])


def source_awards(path: str) -> dict[int, list[tuple[str, str]]]:
    """{award: [(lsop, record text)]} of the retro database's award history records."""
    head = re.compile(rb'database_table_type" value="0"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                      rb'<unsigned id="property" value="' + AWSH_ID.encode() + rb'"/>')
    out = collections.defaultdict(list)
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        for hit in head.finditer(m):
            rec = m[hit.end():m.find(b'id="db_random_id"', hit.end())].decode("utf-8")
            out[int(hit.group(1)) // MULT].append((re.search(r'id="lsop" value="(\d+)"', rec).group(1), rec))
    return dict(out)


def competitions_of_countries() -> set[int]:
    """Competitions whose history the country files already delete (retro2003.fm24_comp_history and the editor's rows)."""
    out = set()
    for path in glob.glob(DB.src("*_save_comp_history.json")):
        with open(path, encoding="utf-8") as f:
            out |= {int(c) for c in json.load(f)}
    return out


def titles(stats: collections.Counter) -> tuple[list[str], list[tuple[int, dict]]]:
    """(deletes, rows left to the user)."""
    rows = C.installed_rows()
    nations = set(H.index_table(H.server_tables(H.FM24_DB, ["table_9.dat"])["table_9.dat"]).values())
    out, by_hand = [], []
    national = national_competitions(rows, nations)
    if twice := set(national) & competitions_of_countries():
        sys.exit(f"competitions a country file deletes too, the second import would fail: {sorted(twice)}")
    for c in national:
        for r in rows[c]:
            if r["year"] < DB.SEASON_END_YEAR:
                continue
            rec = title_delete(c, r)
            if rec is None:
                by_hand.append((c, r))
            else:
                out.append(rec)
                stats["titles of national teams deleted"] += 1
    return out, by_hand


def awards(source: dict, stats: collections.Counter) -> list[str]:
    cleared = sorted(a for a, own in source.items() if any(op == "3" for op, _ in own))
    out = [award_record(a, ['<integer id="lsop" value="3"/>']) for a in cleared]
    stats["award lists cleared, as in the retro database"] = len(cleared)
    for r in A.installed_awards(set(source) - set(cleared), DB.SEASON_END_YEAR):
        out.append(award_delete(r))
        stats["years of awards deleted"] += 1
    return out


def main():
    restart("international")
    stats = collections.Counter()
    out, by_hand = titles(stats)
    out += awards(source_awards(DB.MASTER), stats)
    path = DB.out("international_fm24.xml")
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEADER + "".join(r + "\n" for r in out) + FOOTER)
    for k, n in stats.items():
        print(f"  {k}: {n:,}")
    print(f"{len(out):,} records → {path}")
    print(f"by hand: {len(by_hand)}")
    for c, r in by_hand:
        print(f"  competition {c}, {r['year']}: {r['pla']}, hosts {r['hosts']}, chtf {r['chtf']}")


if __name__ == "__main__":
    sys.exit(main())
