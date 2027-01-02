"""Cases of Israel (2027-01-02)."""
import csv
import json
import unittest

from fmretro import db_profile as DB
from retro2003 import attributes, cm0304_history, fm08_db_reader
from retro2003.layer.checks import BOARD_PERSONS
from retro2003.layer.duplicates import SAME_PERSON
from retro2003.silent_check import added_namesakes

MULT = 2 ** 32 + 1


def read(*path: str) -> dict:
    with open(DB.ref(*path), encoding="utf-8") as f:
        return json.load(f)


class Divisions(unittest.TestCase):
    def setUp(self):
        self.roster = read("rosters", "israel.json")
        self.clubs = [c for d in self.roster["target"].values() for c in d]

    def test_places_of_fm24(self):
        self.assertEqual([len(d) for d in self.roster["target"].values()], [14, 16, 16, 16])
        self.assertEqual(len(self.clubs), len(set(self.clubs)))
        self.assertFalse(set(self.clubs) & set(self.roster["dropped"]))

    def test_relegated_of_2003_fill_the_first_level(self):
        """Kfar Saba and Rishon LeZion, not Hapoel Haifa and Nazareth-Ilit (7860420), who went up in 2004."""
        first, second = self.roster["target"]["7860000"], self.roster["target"]["7860001"]
        self.assertTrue({1300665, 1088} <= set(first))
        self.assertIn(7860420, second)

    def test_club_that_plays_the_season(self):
        """Hakoah Ramat-Gan, Hapoel Beit-She'an and Beitar Tel-Aviv are extinct in FM24 under their old ids."""
        for old, new in self.roster["contract_successor"].items():
            self.assertNotIn(int(old), self.clubs)
            self.assertNotEqual(int(old), new)


class NamelessCopies(unittest.TestCase):
    def test_added_from_cm0304(self):
        """Players the port has only as a copy without a name nor a creation record, which the build drops."""
        with open(DB.ref("cm0304_players", "israel.csv"), encoding="utf-8") as f:
            text = f.read()
        for cm_id in (2008542, 2467, 2008552, 2008541, 2008539, 116581, 116589):   # Davidovic, Revivo, Nimni, Katan, Brumer, Benado, Badir
            self.assertIn(str(cm_id), text)


class Added(unittest.TestCase):
    def test_players_and_young(self):
        """20 of CM 03/04 and six young ones (user, 2027-01-02). Three stay out, the port has them: 7862048 Amsha as Wiyam Amashe,
        7862308 Ogabuna as Ibezito Ogbonna, 116559 Talesnikov as Jan Telesnikov."""
        with open(DB.ref("cm0304_players", "israel.csv"), encoding="utf-8") as f:
            added = [int(r["cm_id"]) for r in csv.DictReader(f)]
        with open(DB.ref("young_players", "israel.csv"), encoding="utf-8") as f:
            young = [int(r["fm13_id"]) for r in csv.DictReader(f)]
        self.assertEqual((len(added), len(set(added)), len(young)), (27, 27, 6))
        self.assertFalse(set(added) & set(young))
        self.assertFalse({7862048, 7862308, 116559} & set(added))

    def test_namesake_in_the_file(self):
        """Talesnikov, one letter and the month of birth apart at one club; Cahila, at the later id of his club; two Dudu Biton, who are two persons."""
        def person(first, last, club, ca):
            return {"Pfna": f'id="new_value" value="{first}"', "Psna": f'id="new_value" value="{last}"', "PCAB": f'id="new_value" value="{ca}"',
                    "Pcti": f'id="Ttea" value="{club}"'}
        file = {116559 * MULT: person("Jan", "Talesnikov", 1091, 90), 1: person("Jan", "Telesnikov", 1091, 94),
                128350 * MULT: person("Ehud", "Cahila", 7860906, 80), 2: person("Ehud", "Cahila", 42102990, 80),
                7860326 * MULT: person("Dudu", "Biton", 1091, 76), 3: person("Dudu", "Biton", 1093, 61)}
        self.assertEqual(added_namesakes(file, {116559, 128350, 7860326}, {42102990: 7860906}), [(116559, 1), (128350, 2)])


class RefusedByTheEditor(unittest.TestCase):
    def test_asher_alon(self):
        """Signing date and release clause refused (user's print, 2027-01-02): a non-player for whom the file writes no job."""
        self.assertIn(7861434, BOARD_PERSONS)


class SamePerson(unittest.TestCase):
    def test_kept_at_the_club_of_the_season(self):
        self.assertEqual(SAME_PERSON[2008547698563923719], 3538404157362060957)     # Moshe Glam, Maccabi Nazareth
        self.assertEqual(SAME_PERSON[280870500718517324], 335379975078461067)       # Dandi Okongo, Ra'anana
        self.assertEqual(SAME_PERSON[2843665730918203055], 128350)                  # Ehud Cahila, CM 03/04
        self.assertEqual(SAME_PERSON[7861345], 1042688396408176438)                 # Gal Fibach, Kfar Kana
        self.assertEqual(SAME_PERSON[4264787876986387644], 7861518)                 # Lior Refaelov

    def test_pairs_name_the_one_who_stays(self):
        with open(DB.ref("fm13_matches", "israel.csv"), encoding="utf-8") as f:
            fm13 = {int(r["uid"]): int(r["fm13_id"]) for r in csv.DictReader(f)}
        for pairs in (fm13, cm0304_history.CONFIRMED, fm08_db_reader.CONFIRMED):
            self.assertEqual((pairs[3538404157362060957], pairs[1496289384414485594]), (2008543, 116572))   # Glam, Kornfein
            self.assertFalse(set(pairs) & {2008547698563923719, 280870500718517324, 4264787876986387644})


class TypingError(unittest.TestCase):
    def test_hezi_shirazi(self):
        """Aggression 145 in the port, whom FM13 and FM 2008 have without attributes: a typing error, so CM 03/04's 10 (128294)."""
        self.assertEqual(attributes.original(145), 0)
        self.assertEqual(attributes.cm0304_values("israel", table=True)["2652350346905951361"]["PDag"], 10)


if __name__ == "__main__":
    unittest.main()
