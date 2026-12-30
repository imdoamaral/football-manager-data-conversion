"""
check_ids.py
The competition and nation ids of fmretro/nations.py against FM24's installed database, the one the editor opens: before a new country, and
whenever ids are added. Only what it cannot confirm has to be looked at in the editor (user, 2026-12-30). Reads only.

Usage: python -m retro2003.check_ids [<country> ...]     (default: every country with ids)
       python -m retro2003.check_ids <id> [<id> ...]     (what FM24 has under these ids, before they go to nations.py)
    needs output/2003/src/save_club_nations.json (python -m retro2003.fm24_nations); exit code 1 when something is to be looked at

  confirmed   a competition: FM24 has a name for the id and no club of another country plays in it; the name is printed, as only a person can
              say that it is the competition meant (competition and nation ids share their numbers). A nation: FM24's name is the country's
  look        no name in FM24 (it may be extinct: Denmark's super cup, 920953), most clubs of another country, or a nation with another name
              (Peru stood as 156, which FM24 does not have; its clubs are of 1656)
"""
import collections
import json
import sys
import typing

from fmretro import db_profile as DB
from fmretro.nations import COMP_NATION, NNAT_NATION
from retro2003 import competition_ids as K

# FM24's own name where it is not the key of nations.py with spaces
FM24_NAMES = {
    "bosnia": "Bosnia and Herzegovina", "brunei": "Brunei Darussalam", "china": "China PR", "chinese_taipei": "Chinese Taipei (China PR)",
    "czech_republic": "Czechia", "dr_congo": "Democratic Republic of Congo", "hong_kong": "Hong Kong (China PR)", "ireland": "Republic of Ireland",
    "macau": "Macau (China PR)", "macedonia": "North Macedonia", "timor_leste": "East Timor", "trinidad_tobago": "Trinidad and Tobago",
    "turkey": "Türkiye", "uae": "United Arab Emirates", "usa": "United States",
}


class Found(typing.NamedTuple):
    id: int
    kind: str                 # "competition" or "nation"
    name: str | None
    clubs: int
    problem: str | None


def competition(comp: int, country: str, names: dict[int, str], clubs: dict[int, collections.Counter]) -> Found:
    """`clubs` = {competition: how many clubs of each country FM24 has in it}. A cup has none, which says nothing."""
    of = clubs.get(comp) or collections.Counter()
    problem = None
    if comp not in names:
        problem = "no name in FM24"
    elif of and of.most_common(1)[0][0] != country:
        other, n = of.most_common(1)[0]
        problem = f"{n} of its {sum(of.values())} clubs are of {other}, expected {country}"
    return Found(comp, "competition", names.get(comp), sum(of.values()), problem)


def nation(uid: int, country: str, names: dict[int, str], clubs: collections.Counter) -> Found:
    """`clubs` = {nation id: clubs FM24 has of it}."""
    name = names.get(uid)
    problem = None
    if name is None:
        problem = "no nation of FM24 has this id"
    elif plain(name) != plain(FM24_NAMES.get(country, country)):
        problem = f"FM24's nation is {name}, expected {country}"
    return Found(uid, "nation", name, clubs[uid], problem)


def plain(name: str) -> str:
    return " ".join(name.lower().replace("_", " ").replace("-", " ").split())


def main() -> None:
    asked = [a.lower() for a in sys.argv[1:]]
    ids = [int(a) for a in asked if a.isdigit()]
    countries = [a for a in asked if not a.isdigit()] or ([] if ids else sorted(set(COMP_NATION.values())))
    unknown = [c for c in countries if c not in NNAT_NATION.values()]
    if unknown:
        sys.exit(f"not in NNAT_NATION of fmretro/nations.py: {unknown}")
    with open(DB.src("save_club_nations.json"), encoding="utf-8") as f:
        of_club = {int(club): n for club, n in json.load(f).items()}
    comp_names, nation_names, inside = K.competition_names(), K.nation_names(), collections.defaultdict(collections.Counter)
    for club, comp in K.fm24_divisions().items():
        if club in of_club:                       # a reserve team has no nation of its own
            inside[comp][NNAT_NATION.get(of_club[club], f"nation {of_club[club]}")] += 1
    per_nation = collections.Counter(of_club.values())
    for i in ids:
        clubs = ", ".join(f"{n} of {c}" for c, n in inside[i].most_common(3)) if i in inside else "none"
        print(f"{i}: competition {comp_names.get(i, '-')} (clubs: {clubs}); nation {nation_names.get(i, '-')} ({per_nation[i]} clubs)")
    look = 0
    for country in countries:
        found = [nation(n, country, nation_names, per_nation) for n, c in NNAT_NATION.items() if c == country]
        found += [competition(n, country, comp_names, inside) for n, c in COMP_NATION.items() if c == country]
        bad = [x for x in found if x.problem]
        look += len(bad)
        print(f"\n{country}: {len(found) - len(bad)} of {len(found)} ids confirmed")
        for x in found if asked else bad:
            print(f"  {'look     ' if x.problem else 'confirmed'}  {x.kind} {x.id}  {x.name or '-'}  ({x.clubs} clubs)"
                  + (f": {x.problem}" if x.problem else ""))
    if countries:
        print(f"\n{look} ids to look at in the editor")
    sys.exit(1 if look else 0)


if __name__ == "__main__":
    main()
