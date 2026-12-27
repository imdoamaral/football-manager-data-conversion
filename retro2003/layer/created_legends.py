"""
created_legends.py
Legends and icons whom the file creates: as a favourite of the club only, when the legend row would show twice or not at all.

Test in the game (user, 2026-12-27, eight created persons at Deportivo): legend + favourite shows twice, with or without the name of the
row (Raul, Xavi, Puyol in Spain's game); icon + favourite shows among the icons and again among the favourites; one row of any of the
lists shows once, and the level of a favourite places him (100 among the legends, 95 among the icons). Persons under FM24's own id show
once with both rows (Roberto Carlos, Luis Enrique) and keep them.

A created person who is legend or icon only and has a number the merge gives anew does not show (Mauro Silva, Djalminha, Naybet): the merge
renumbers the created persons from FIRST_RENUMBERED on, and in the game his number of the file is another person's. The favourites are not touched by it
(Iniesta), so his row becomes a favourite's with the same level (user, 2026-12-27).

The column perm of the favourite says in which list the game shows him: true = among the legends / icons, false = among the favoured personnel, whatever
the level (Deportivo and Barcelona in Spain's game, 2026-12-27: Mauro Silva, level 100 and false, was in the favoured personnel). All persons with both rows
agree in the four countries: true with a Clgl row, false with a CIcl row.
"""
import collections

from retro2003.layer.club_lists import relation_row
from retro2003.layer.lists import list_operation, merged_lists
from retro2003.layer.records import MULT

LEGEND_LISTS = ("Clgl", "CIcl")
# the first new number in the day-one saves of Spain, Italy and England; the last one grows with the persons of the file
FIRST_RENUMBERED = 2002042189


def twice(lists: dict) -> set[tuple]:
    """{(club, list, person)} of the legends / icons under an id the file creates who are favourites of the same club too."""
    favourites = {(club, row["person"]) for (club, prop), rows in lists.items() if prop == "Cfvp" for row in rows if row["person"]}
    return {(club, prop, row["person"]) for (club, prop), rows in lists.items() if prop in LEGEND_LISTS for row in rows
            if row["person"] and row["person"] % MULT and (club, row["person"]) in favourites}


def lost(lists: dict) -> dict[tuple, dict]:
    """{(club, list, person): row} of the created legends / icons, no favourites of the club, whose number the merge gives to another person."""
    both = twice(lists)
    return {(club, prop, row["person"]): row for (club, prop), rows in lists.items() if prop in LEGEND_LISTS for row in rows
            if row["person"] and row["person"] % MULT and row["person"] & 0xFFFFFFFF >= FIRST_RENUMBERED
            and (club, prop, row["person"]) not in both}


def created_as_favourites(records: list[str], stats: collections.Counter) -> list[str]:
    """The club lists written anew, with the created legends / icons of `twice` and `lost` as favourites only."""
    lists = merged_lists(records, merge=False)[0]
    gone = lost(lists)
    out = drop_legend_rows(records, twice(lists) | gone.keys())
    for prop in LEGEND_LISTS:
        stats[f"club {prop}s: left out (created person, favourite too: would show twice)"] += sum(k[1] == prop for k in twice(lists))
    levels, permanent = {}, {(club, person) for club, prop, person in gone if prop == "Clgl"}
    for (club, _, person), row in gone.items():             # legend and icon of one club: one favourite row, the higher level
        if (club, person) not in levels or int(row["ratio"]) > levels[club, person][0]:
            levels[club, person] = int(row["ratio"]), int(row["rrea"])
    for (club, person), (level, reason) in sorted(levels.items(), key=lambda x: (int(x[0][0]), -x[1][0], x[0][1])):
        out += relation_row({"club": int(club) // MULT, "list": "Cfvp", "leve": level, "perm": (club, person) in permanent, "rrea": reason, "rnsp": False}, person)
        stats["club favourites: created legend / icon whose number the merge gives to another person"] += 1
    return out


def drop_legend_rows(records: list[str], out_of: set[tuple]) -> list[str]:
    """The records without these (club, list, person) rows. A row = the operation that adds it and the sets up to the next one of its list."""
    rows, left_out = {}, []
    for i, r in enumerate(records):
        o = 'id="lsop"' in r and list_operation(r)
        if not o or o[0][1] not in LEGEND_LISTS:
            continue
        key, op, column, value, _ = o
        if op == 0:
            rows[key] = []
        rows.setdefault(key, []).append(i)
        if column == "person" and (*key, value) in out_of:
            left_out.append(rows[key])
    gone = {i for row in left_out for i in row}
    return [r for i, r in enumerate(records) if i not in gone]
