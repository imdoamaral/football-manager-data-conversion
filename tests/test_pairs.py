"""The table of pairs (retro2003/pairs.py), with persons of Denmark's file as FM13, FM 2008 and CM 03/04 have them (2026-12-29)."""
import unittest

from retro2003.pairs import MULT, Entry, Pair, decide, judge

RICHTER = ("Jonathan", "Richter", None)
TWIN = ("Simon", "Richter", None)
BORN = "1985-01-16"


def entry(names, born, *seasons):
    return Entry(names, born, frozenset(seasons))


class Judge(unittest.TestCase):
    def test_own_id(self):
        found = {"fm13": entry(RICHTER, BORN)}
        self.assertEqual(judge(1706690 * MULT, RICHTER, BORN, set(), set(), found, 1706690).level, 1)

    def test_a_twin_is_another_person(self):
        """The present pair with FM13 gives Jonathan the id of Simon, born on the same day."""
        self.assertIsNone(judge(1706690 * MULT, RICHTER, BORN, set(), set(), {"fm13": entry(TWIN, BORN)}, 1703289))

    def test_two_games_or_one(self):
        both = {g: entry(RICHTER, BORN) for g in ("fm13", "fm08")}
        self.assertEqual(judge(7, RICHTER, BORN, set(), set(), both, 1706690).level, 2)
        self.assertEqual(judge(7, RICHTER, BORN, set(), set(), {"fm13": both["fm13"]}, 1706690).level, 3)

    def test_a_season_in_common_is_a_proof(self):
        found = {"cm0304": entry(RICHTER, BORN, (2002, 932443))}
        self.assertEqual(judge(7, RICHTER, BORN, {(2002, 932443)}, {932443}, found, 1706690).level, 2)

    def test_day_near_but_years_apart(self):
        """Kim Larsen, 4 July 1979, and another one of 8 July 1985."""
        names = ("Kim", "Larsen", None)
        self.assertIsNone(judge(7, names, "1979-07-04", set(), set(), {"fm13": entry(names, "1985-07-08")}, 765191))
        self.assertEqual(judge(7, names, "1979-07-04", set(), set(), {"fm13": entry(names, "1979-04-07")}, 765191).level, 4)

    def test_same_day_and_month_in_another_year(self):
        """The port has coaches some years off (Capello, Trapattoni)."""
        names = ("Ebbe", "Skovdahl", None)
        self.assertEqual(judge(7, names, "1942-06-05", set(), set(), {"fm13": entry(names, "1945-06-05")}, 3400616).level, 4)


class Decide(unittest.TestCase):
    GAMES = {929026: {"cm0304"}, 933316: {"cm0304"}, 936380: {"cm0304", "fm08"}, 27072375: {"fm13"}, 1100499: {"fm08", "fm13"}}

    def decide(self, judged):
        return decide(judged, lambda i: self.GAMES[i])

    def test_more_seasons_in_common_win(self):
        better, other = Pair(929026, 2, "", 3, True), Pair(933316, 2, "", 0, True)
        self.assertEqual(self.decide({1: [other, better]})[0], {1: [better]})

    def test_two_equal_candidates_are_undecided(self):
        best, left = self.decide({1: [Pair(929026, 2, ""), Pair(933316, 2, "")]})
        self.assertEqual((best, left[1][0]), ({}, "several candidates"))

    def test_a_new_id_in_a_later_game(self):
        """Anders Jensen: no game has the two ids. A weak proof is not enough for the second one."""
        old, new = Pair(936380, 2, ""), Pair(27072375, 3, "")
        self.assertEqual(self.decide({1: [new, old]})[0], {1: [old, new]})
        self.assertEqual(self.decide({1: [new._replace(level=4), old]})[0], {1: [old]})

    def test_one_id_for_two_persons(self):
        own, copy = Pair(1100499, 1, ""), Pair(1100499, 4, "")
        best, left = self.decide({1: [own], 2: [copy]})
        self.assertEqual((set(best), set(left)), ({1}, {2}))
        self.assertEqual(self.decide({1: [own], 2: [own]})[0], {})


if __name__ == "__main__":
    unittest.main()
