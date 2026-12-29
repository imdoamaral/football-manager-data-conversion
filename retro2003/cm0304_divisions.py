"""
cm0304_divisions.py
Which clubs really played each division in 2003/04, by the CM 03/04 database, against reference/2003/rosters/<country>.json.
First source of the rule for a country's divisions (docs/case-studies/2003-04/new_country.md). Writes nothing.

    python -m retro2003.cm0304_divisions <country>

The game's divisions have no FM id here: each one is shown by the division of the rosters json that has most of its clubs. "Last
division" is not always the season before (Belgrano, down in 2002, is still shown as relegated): confirm a relegation outside.
"""
import collections
import json
import sys

from fmretro import db_profile as DB
from fmretro.readers.cm0304 import NONE, club_chain, club_divisions, load


def compare(target: dict[int, str], read: dict[int, tuple[int, int, int, int]]) -> list[tuple[int, str, list[int], list[int]]]:
    """[(CM division, the json's division with most of its clubs, its clubs the json has elsewhere, clubs of the country in it)],
    the fullest first. Only divisions where at least half of the clubs are the json's: the others are other countries'."""
    clubs = collections.defaultdict(list)
    for club, (division, *_) in read.items():
        if division != NONE:
            clubs[division].append(club)
    out = []
    for division, members in clubs.items():
        ours = collections.Counter(target[c] for c in members if c in target)
        if sum(ours.values()) * 2 >= len(members):
            main_one = ours.most_common(1)[0][0]
            out.append((division, main_one, sorted(c for c in members if target.get(c) != main_one), sorted(members)))
    return sorted(out, key=lambda x: (-len(x[3]), x[0]))


def main():
    country = sys.argv[1].lower()
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        rosters = json.load(f)
    target = {int(c): d for d, clubs in rosters["target"].items() for c in clubs}
    name = lambda c: rosters["names"].get(str(c), str(c))
    s = load("server_db.dat")
    read = club_divisions(s, {c for _, c, _, _ in club_chain(s)})
    for division, ours, elsewhere, members in compare(target, read):
        print(f"CM division {division}: {len(members)} clubs, most of them in {ours}")
        for place, clubs in sorted(collections.Counter(str(target.get(c)) for c in elsewhere).items()):
            print(f"  {clubs} in {place}: " + ", ".join(name(c) for c in elsewhere if str(target.get(c)) == place))
    for d, clubs in rosters["target"].items():
        missing = [int(c) for c in clubs if int(c) not in read or read[int(c)][0] == NONE]
        if missing:
            print(f"{d}: {len(missing)} of {len(clubs)} without a division in CM 03/04: " + ", ".join(map(name, missing)))


if __name__ == "__main__":
    main()
