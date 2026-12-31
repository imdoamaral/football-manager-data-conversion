"""Favourite / disliked clubs of FM23 for the persons FM24's database no longer has.

FM24 drops who retired in 2023: of Zlatan Ibrahimović (142173) only the name is left there, and his favourites came from FM13, without Milan
(user, 2026-12-31: the most recent game's, so that a player has more chance to repeat his career). The port's own FM23 save still has them:

    python -m retro2003.fm23_clubs
    → output/2003/src/fm23_clubs.json   {person id: {"clubs": [{list, club, leve, rrea}]}}, for the base persons of every country's file

Once for every country, after the FM13 and FM 2008 readers. Rows: 33 bytes after the birth date, in FM24's form (fm24_db_reader.club_rows); the index
of a club is that of the save's own table, found from the clubs of ANCHORS. Extra 255 = drawn by the game, no row of the database.
"""
import csv
import glob
import json
import typing

from fmretro import db_profile as DB
from fmretro import fm21_save_reader as R
from retro2003 import fm24_club_relations as F
from retro2003 import fm24_identity as I
from retro2003.fm24_db_reader import NUMBERED_AGAIN, club_rows

MULT = R.MULT
# {index: club} in the port's FM23 save, by the vote of the persons FM24 has with one club at the same level (28 to 121 persons each, 2026-12-31)
ANCHORS = {681: 992, 697: 1013, 711: 1028, 811: 1139, 775: 1099, 808: 1135, 776: 1100, 1282: 1708, 464: 680}
IBRAHIMOVIC = 142173                                                  # with a record in the save


def wanted(in_fm24: typing.Container[int]) -> set[int]:
    """The base persons of the countries' files whom FM24's database lacks. Not the players added from CM 03/04 or FM13: the port does not have
    them, so the save's person with the same id may be somebody else."""
    added = {int(r[k]) for folder, k in (("cm0304_players", "cm_id"), ("young_players", "fm13_id")) for p in glob.glob(DB.ref(folder, "*.csv"))
             for r in csv.DictReader(open(p, encoding="utf-8")) if (r.get(k) or "").isdigit()}
    keys = {k for name in ("fm13", "fm08", "fm24_identity") for p in glob.glob(DB.src(f"*_{name}.json"))
            for k in json.load(open(p, encoding="utf-8"))}
    return {int(k) for k in keys if k.isdigit() and int(k) < NUMBERED_AGAIN and int(k) not in in_fm24 and int(k) not in added}


def main() -> None:
    ids = wanted(set(F.person_ids().values()))
    b = R.load_game_db(DB.SAVE)
    names = R.find_name_tables(b)
    clubs = R.table_from_pairs(b, list(ANCHORS.items()))
    if not clubs:
        raise ValueError(f"{DB.SAVE}: no club table with the indexes of ANCHORS; expected Ajax (992) at 681")
    records = I.person_records(b, names, [IBRAHIMOVIC * MULT])
    out = {}
    for i in sorted(ids):
        if i * MULT not in records:
            continue
        s, e = records[i * MULT]
        who = I.identity(b[s:e], *names)
        if who and who[0] + 35 < e - s and (rows := club_rows(b[s:e], who[0], clubs)):
            out[str(i)] = {"clubs": rows}
    with open(DB.src("fm23_clubs.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print(f"{len(ids):,} persons FM24 lacks, {len(out):,} with clubs in FM23 → {DB.src('fm23_clubs.json')}")


if __name__ == "__main__":
    main()
