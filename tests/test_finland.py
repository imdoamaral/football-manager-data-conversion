"""Cases of Finland (2027-01-01)."""
import csv
import json
import unittest

from fmretro import db_profile as DB
from retro2003 import cm0304_history, fm08_db_reader
from retro2003.layer.duplicates import SAME_PERSON
from retro2003.layer.same_clubs import first_years
from retro2003.merged_check import MULT, empty_records


class BornTheSameDayAtTheSameClub(unittest.TestCase):
    """Two persons with one birth date and one club, whom the rules give the same id: the Heinänen twins, Peter and Tommy Lundberg
    (Mariehamn), Markus and Magnus Berg (Korsholm)."""
    PASI, PETRI, PETER, TOMMY, MARKUS = 2489024027815100369, 4246961619603987802, 451917757967286197, 2283372824654823350, 3168344131551674043

    def test_ids_of_the_other_games(self):
        for confirmed in (cm0304_history.CONFIRMED, fm08_db_reader.CONFIRMED):
            self.assertEqual([confirmed[u] for u in (self.PASI, self.PETRI, self.PETER, self.MARKUS)], [511476, 511466, 513931, 516374])

    def test_fm13_refused(self):
        with open(DB.ref("fm13_matches", "finland.csv"), encoding="utf-8") as f:
            pairs = {int(r["uid"]): r["fm13_id"] for r in csv.DictReader(f)}
        self.assertEqual([pairs[u] for u in (self.PASI, self.TOMMY, self.MARKUS, self.PETRI)], ["", "", "", "511466"])


class Divisions(unittest.TestCase):
    def setUp(self):
        with open(DB.ref("rosters", "finland.json"), encoding="utf-8") as f:
            self.roster = json.load(f)

    def test_places_of_fm24(self):
        clubs = [c for d in self.roster["target"].values() for c in d]
        self.assertEqual([len(d) for d in self.roster["target"].values()], [12] * 5)
        self.assertEqual(len(clubs), len(set(clubs)))
        self.assertFalse(set(clubs) & set(self.roster["dropped"]))

    def test_club_that_plays_the_season(self):
        """Jokerit and KooTeePee are extinct in FM24: the port's squads are at 33062383 and 521105."""
        clubs = {c for d in self.roster["target"].values() for c in d}
        for old, new in self.roster["contract_successor"].items():
            self.assertIn(new, clubs)
            self.assertNotIn(int(old), clubs)


class Jazz(unittest.TestCase):
    """FC Jazz is 810 in the past and 33004788 in the season."""
    def test_past_stays(self):
        self.assertEqual(self.roster()["contract_successor"]["810"], 33004788)
        self.assertNotIn("cm_successor", self.roster())

    def test_favourite_by_the_old_id(self):
        """Rami Nieminen, 1992 to 2002 at 810, was left out of the favourites of 33004788."""
        self.assertEqual(first_years({(1, 810): 1992, (2, 816): 1999, (3, 33004788): 2002, (3, 810): 2000}),
                         {1: {810: 1992, 33004788: 1992}, 2: {816: 1999}, 3: {810: 2000, 33004788: 2000}})

    @staticmethod
    def roster():
        with open(DB.ref("rosters", "finland.json"), encoding="utf-8") as f:
            return json.load(f)


class Trimmed(unittest.TestCase):
    def test_empty_record_is_not_a_present_player(self):
        """510630 Vesa-Pekka Virtanen (Atlantis) has only an empty record in the game; 511845 Ollikainen is complete."""
        virtanen, ollikainen = 510630 * MULT, 511845 * MULT
        persons = {virtanen: {}, ollikainen: {}, 512556 * MULT: {}, 1 * MULT: {"deleted": True}}
        self.assertEqual(empty_records(persons, {510630, 511845, 1}, {511845}), [virtanen])


class SamePerson(unittest.TestCase):
    def test_gustafsson(self):
        self.assertEqual(SAME_PERSON[519867], 1200282132456718191)


if __name__ == "__main__":
    unittest.main()
