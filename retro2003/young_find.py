"""
young_find.py
Which young players of 2003 a country's file lacks although FM13 shows them as high potentials (Smalling, Azpilicueta): the
list from which the user chooses the rows of reference/2003/young_players/<country>.csv, the input of retro2003.young_reader.
It only proposes: nothing is added to the reference data or to an XML.

A player is proposed when
  - he was born from 1981-07-02 to 1989-12-31 (13 to 21 years old on 1 July 2003);
  - his PA in FM13 is 140 or more, a negative PA counting as the middle of its draw (Sam Hutchinson, -8: 145). FM13 only
    (user, 2026-12-26: FM17 adds little);
  - he belongs to the country: the nation of his club of 2003/04 in FM13's career (2004/05 without one, loans not counted),
    else his nationality;
  - nobody of the retro database, or added from CM 03/04, can be him (`who_is`). Its persons are those of
    retro2003.cm0304_find, its name rule is not: it holds Pedro Roberto Silva Botelho for Jose Roberto da Silva Junior.
Proposed values: CA = PA - the age's gap (extras/player_balancing, rule 2); club = the first one from 2003 on that FM24 has,
loans not counted. That club is only a start: the one of 2003/04 is to be checked in public sources, above all when the
year in `basis` is later than 2004.

Usage:
    python -m retro2003.young_find <country>        (after fmretro.readers.fm13, fmretro.split_fm_xml and the first retro2003.fm24_layer)
        writes output/2003/fm24/<country>_young_missing.csv   - proposed, in the form of reference/2003/young_players/
                                                                (listed = the country whose list has him already)
               output/2003/fm24/<country>_young_doubtful.csv  - left out: the person who may be him, or no attributes in FM13
"""
import collections
import csv
import difflib
import glob
import json
import os
import sys

from extras.player_balancing.balance import DRAW, GAP, age_2003
from fmretro import db_profile as DB
from fmretro.readers import fm13 as R
from retro2003 import cm0304_find as F
from retro2003 import fm13_db_reader as X

FIRST_BIRTH, LAST_BIRTH, MIN_PA, LOAN = "1981-07-02", "1989-12-31", 140, 1
HEAD = ("fm13_id", "person", "birth", "club", "club_name", "ca", "pa", "basis")        # the columns young_reader reads


def read_json(path: str, made_by: str):
    if not os.path.exists(path):
        raise SystemExit(f"{path} missing: run python -m {made_by}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def rows_of(folder: str, country: str) -> list[dict]:
    path = DB.ref(folder, f"{country}.csv")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def potential(pa: int) -> int:
    """The PA, or the middle of the draw a negative one stands for."""
    return sum(DRAW[pa]) // 2 if pa in DRAW else pa


def careers_from_2003(v: dict) -> list[dict]:
    """The seasons from 2003/04 on at his own clubs."""
    return sorted((r for r in v.get("history", []) if r["year"] >= 2003 and r["flag"] != LOAN and r["Ttea"]), key=lambda r: r["year"])


def nation_of(v: dict, club_nations: dict[int, int]) -> int | None:
    """The nation whose file he belongs to: the one of his club of 2003/04 or 2004/05, else his own."""
    club = next((r["Ttea"] for r in careers_from_2003(v) if r["year"] <= 2004), None)
    return club_nations.get(club) or v.get("nation")


def club_nations(countries: list[str]) -> dict[int, int]:
    """{club: nation}: the country's file for the clubs of its rosters json, FM13 for the others (it has Goias, 102555, under
    nation 115 and not Brazil, 2026-12-27)."""
    out = R.club_nations(R.DEFAULT_DB)
    for country in countries:
        roster, nation = DB.ref("rosters", f"{country}.json"), DB.ref("nations", f"{country}.json")
        if os.path.exists(roster) and os.path.exists(nation):
            home = read_json(nation, "")["nation"]
            out.update({int(c): home for clubs in read_json(roster, "")["target"].values() for c in clubs})
    return out


def candidate(v: dict) -> bool:
    return FIRST_BIRTH <= (v.get("dob") or "") <= LAST_BIRTH and potential(v.get("Ppab") or 0) >= MIN_PA


def proposal(i: int, v: dict, fm24_clubs: set[int], names: dict) -> dict:
    """The row of the list. 13 years old: the gap of 14."""
    pa, age = potential(v["Ppab"]), max(14, age_2003([int(x) for x in v["dob"].split("-")]))
    first = next((r for r in careers_from_2003(v) if r["Ttea"] in fm24_clubs), None)
    full = " ".join(n for n in (v["Pfna"], v["Psna"]) if n)
    basis = "PA FM13" + (f" ({v['Ppab']}, middle of the draw)" if v["Ppab"] < 0 else "")
    return {"fm13_id": i, "person": f"{full} ({v['Pcna']})" if full and v["Pcna"] else full or v["Pcna"], "birth": v["dob"],
            "club": first["Ttea"] if first else "", "club_name": (names.get(str(first["Ttea"])) or {}).get("name", "") if first else "",
            "ca": pa - GAP[age], "pa": pa, "basis": basis + (f"; first club known, {first['year']}" if first else "; no club known")}


def added_from_cm() -> list[tuple]:
    """The players added from CM 03/04 as persons of cm0304_find.living, which leaves them out."""
    out = []
    for country in F.COUNTRIES:
        for r in rows_of("cm0304_players", country):
            full, _, common = r["person"].partition(" (")
            first, _, sur = full.partition(" ")
            out.append((f"cm0304_players {country}", int(r["cm_id"]) * R.MULT, (first, sur or first, common.rstrip(")") or None), {r["birth"]},
                        {int(r["club"])} if r["club"] else set()))
    return out


def paired() -> dict[int, tuple[str, str]]:
    """{FM13 id: (country, file key)}: the persons of the files whom the FM13 reader found."""
    out = {}
    for path in glob.glob(DB.src("*_fm13.json")):
        for key, v in read_json(path, "retro2003.fm13_db_reader").items():
            if v.get("fm13_id"):
                out[v["fm13_id"]] = (os.path.basename(path)[:-len("_fm13.json")], key)
    return out


def who_is(i: int, v: dict, finder: F.Finder) -> list[tuple]:
    """[(certain, why, person)] of the persons who are or may be the player i, the certain ones first. FM's birth dates are
    exact, the retro's may have another day or year: the fewer parts of the date agree, the more of the name must."""
    names, born = (v["Pfna"], v["Psna"], v["Pcna"]), v["dob"]
    mine, whole, common = F.words(names), X.norm(f"{names[0] or ''}{names[1] or ''}").replace(" ", ""), X.norm(names[2])
    around = {*finder.by_id.get(i * R.MULT, []), *finder.by_day.get(born[5:], []), *(k for w in mine for k in finder.by_word.get(w, []))}
    out = []
    for person in (finder.people[k] for k in sorted(around)):
        _, uid, other, dates, _ = person
        parts = max((sum(a == b for a, b in zip(d.split("-"), born.split("-"))) for d in dates), default=0)
        shared = mine & F.words(other)
        theirs = X.norm(f"{other[0] or ''}{other[1] or ''}").replace(" ", "")
        if uid == i * R.MULT:
            out.append((True, "same id", person))
        elif parts == 3 and shared:
            sure = X.names_agree(names, other)
            out.append((sure, "same date and name" if sure else "same date, a name in common", person))
        elif parts and len(mine) > 1 and difflib.SequenceMatcher(None, whole, theirs).ratio() >= 0.93:
            out.append((parts == 2, "same name, another birth date", person))
        elif parts == 2 and (len(shared) > 1 or common and common == X.norm(other[2])):
            out.append((False, "names in common, one part of the birth date differs", person))
    return sorted(out, key=lambda x: not x[0])


def search(persons: dict, home: int, finder: F.Finder, club_nations: dict, fm24_clubs: set, names: dict, listed: dict,
           pairs: dict):
    """(proposed rows, rows left out, counts)."""
    missing, doubtful, stats = [], [], collections.Counter()
    for key, v in persons.items():
        if not candidate(v) or nation_of(v, club_nations) != home:
            continue
        i, row = int(key), proposal(int(key), v, fm24_clubs, names)
        row.update(attributes=len(v.get("attributes") or {}), listed=listed.get(i, ""))
        same = who_is(i, v, finder)
        if same and same[0][0] or i in pairs and not row["listed"]:
            stats["in the retro"] += 1
        elif same or not row["attributes"]:
            stats["doubtful"] += 1
            _, why, (where, uid, other, dates, _) = same[0] if same else (False, "no attributes in FM13", ("", "", (), (), ()))
            doubtful.append({**row, "why": why, "where": where, "uid": uid, "person_there": " ".join(n for n in other if n),
                             "birth_there": " ".join(sorted(dates))})
        else:
            stats["proposed, already listed" if row["listed"] else "proposed, new"] += 1
            missing.append(row)
    order = lambda r: (-r["pa"], r["fm13_id"])
    return sorted(missing, key=order), sorted(doubtful, key=order), stats


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    home = read_json(DB.ref("nations", f"{country}.json"), "nothing: write it by hand, see new_country.md")["nation"]
    persons = read_json(os.path.join(R.OUT_DIR, "persons.json"), "fmretro.readers.fm13")
    names = read_json(os.path.join(R.OUT_DIR, "clubs.json"), "fmretro.readers.fm13")
    fm24_clubs = set(read_json(DB.src("fm24_club_ids.json"), "retro2003.fm24_save_relations"))
    lists = sorted({*F.COUNTRIES, country})
    listed = {int(r["fm13_id"]): c for c in lists for r in rows_of("young_players", c)}
    # a listed player is in the files because of the list: not a reason to leave him out of it
    finder = F.Finder([p for p in F.living() + added_from_cm() if p[1] % R.MULT or p[1] // R.MULT not in listed])
    missing, doubtful, stats = search(persons, home, finder, club_nations(lists), fm24_clubs, names, listed, paired())
    for name, extra, rows in (("missing", ("attributes", "listed"), missing),
                              ("doubtful", ("attributes", "listed", "why", "where", "uid", "person_there", "birth_there"), doubtful)):
        path = DB.out(f"{country}_young_{name}.csv")
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, (*HEAD, *extra))
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: {len(rows)} → {path}")
    print(country, dict(stats))


if __name__ == "__main__":
    main()
