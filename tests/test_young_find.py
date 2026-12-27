"""The search for the missing young players (retro2003/young_find.py). Names, dates, clubs and PA are FM13's and the retro's."""
import unittest
from unittest import mock

from fmretro.readers.fm13 import MULT
from retro2003 import cm0304_find as F
from retro2003 import young_find as Y

ENGLAND, SPAIN, BRAZIL = 765, 796, 1651


def player(first, sur, common, dob, pa=140, nation=BRAZIL, history=()):
    return {"Pfna": first, "Psna": sur, "Pcna": common, "dob": dob, "Ppab": pa, "nation": nation, "attributes": {"PDac": 14},
            "history": [{"year": y, "Ttea": club, "flag": flag} for y, club, flag in history]}


HUTCHINSON = player("Sam", "Hutchinson", None, "1989-08-03", -8, ENGLAND, [(2005, 630, 2), (2006, 630, 2)])
COLUNGA = player("Adrián", "Colunga", None, "1984-11-17", 140, SPAIN, [(2002, 1744, 2), (2003, 7452, 1), (2004, 4212, 0)])
MONREAL = player("Natxo", "Monreal", None, "1986-02-26", 155, SPAIN)
BOTELHO = player("Pedro Roberto", "Silva Botelho", "Pedro Botelho", "1989-12-14")


def who(v, *people, i=1):
    return [(sure, why) for sure, why, _ in Y.who_is(i, v, F.Finder(list(people)))]


class YoungFind(unittest.TestCase):
    def test_potential_and_age_limits(self):
        self.assertEqual(Y.potential(-8), 145)
        self.assertTrue(Y.candidate(HUTCHINSON))
        self.assertFalse(Y.candidate(dict(HUTCHINSON, Ppab=139)))
        self.assertFalse(Y.candidate(dict(HUTCHINSON, dob="1981-07-01")))
        self.assertFalse(Y.candidate(dict(HUTCHINSON, dob="1990-01-01")))

    def test_row_of_a_player_of_13_years(self):
        row = Y.proposal(5131229, HUTCHINSON, {630}, {"630": {"name": "Chelsea"}})
        self.assertEqual((row["club"], row["club_name"], row["ca"], row["pa"]), (630, "Chelsea", 45, 145))
        self.assertEqual(row["basis"], "PA FM13 (-8, middle of the draw); first club known, 2005")

    def test_a_loan_is_not_his_club(self):
        self.assertEqual([r["Ttea"] for r in Y.careers_from_2003(COLUNGA)], [4212])

    def test_country_is_the_clubs_then_his_own(self):
        self.assertEqual(Y.nation_of(COLUNGA, {4212: 776}), 776)
        self.assertEqual(Y.nation_of(COLUNGA, {}), SPAIN)
        self.assertEqual(Y.nation_of(HUTCHINSON, {630: 776}), ENGLAND)           # his first club is of 2005

    def test_the_countrys_clubs_are_its_own(self):
        """FM13 has Goias (102555) under Iraq: nobody of Goias was in Brazil's list (2026-12-27)."""
        with mock.patch.object(Y.R, "club_nations", return_value={102555: 115, 1100: 776}):
            self.assertEqual({k: Y.club_nations(["brazil"])[k] for k in (102555, 1100)}, {102555: BRAZIL, 1100: 776})

    def test_common_names_are_not_the_same_person(self):
        """cm0304_find held Pedro Botelho for Ze Roberto."""
        self.assertEqual(who(BOTELHO, ("fm19 save", 448145477703574, ("José Roberto", "da Silva Júnior", "Zé Roberto"), {"1974-07-06", "1989-07-06"}, set())), [])

    def test_same_person(self):
        same = ("spain", 7, ("Natxo", "Monreal", None), {"1986-02-26"}, set())
        self.assertEqual(who(MONREAL, same), [(True, "same date and name")])
        other_day = ("spain", 7, ("Natxo", "Monreal", None), {"1986-02-27"}, set())
        self.assertEqual(who(MONREAL, other_day), [(True, "same name, another birth date")])
        self.assertEqual(who(MONREAL, ("spain", 9 * MULT, (None, None, None), set(), set()), i=9), [(True, "same id")])

    def test_doubt_is_left_to_the_user(self):
        nacho = ("fm23", 626707031240523475, ("Ignacio", "Monreal Eraso", "Nacho Monreal"), {"1986-02-26"}, set())
        self.assertEqual([sure for sure, _ in who(MONREAL, nacho)], [False])

    def test_search(self):
        listed, pairs = {5131229: "england"}, {1: ("spain", "7")}
        missing, doubtful, _ = Y.search({"5131229": HUTCHINSON, "1": MONREAL, "2": dict(HUTCHINSON, attributes={}, Psna="Other")}, ENGLAND, F.Finder([]),
                                        {}, {630}, {}, listed, pairs)
        self.assertEqual([(r["fm13_id"], r["listed"]) for r in missing], [(5131229, "england")])
        self.assertEqual([(r["fm13_id"], r["why"]) for r in doubtful], [(2, "no attributes in FM13")])
        self.assertEqual(Y.search({"1": MONREAL}, SPAIN, F.Finder([]), {}, set(), {}, {}, pairs)[0], [])     # FM13 reader's pair


if __name__ == "__main__":
    unittest.main()
