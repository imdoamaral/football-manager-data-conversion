"""Runs of seasons one year off and clubs under two ids (Denmark, 2026-12-29). The rows are those of the port, FM 2008 and CM 03/04."""
import collections
import unittest

from retro2003.layer import career_doubts as D
from retro2003.layer import career_trust as T
from retro2003.layer import career_years as Y
from retro2003.layer import one_career as O
from retro2003.layer import same_clubs as C
from tests.test_installed_careers import rows
from tests.test_one_career import career, sources

FREMAD, IKAST, MIDTJYLLAND, AB = 485, 7300002, 526, 480
LUNDBERG = [(1996, 526, 26, 15), (1997, 526, 26, 21), (1998, 526, 32, 22), (1999, AB, 9, 2), (1999, 526, 8, 3), (2000, AB, 19, 8), (2001, 925050, 26, 18)]
LUNDBERG_FM08 = [(1996, IKAST, 30, 18), (1997, IKAST, 33, 15), (1998, IKAST, 28, 21), (1999, 526, 32, 22), (2000, 526, 8, 3), (2000, AB, 9, 2), (2001, AB, 19, 8),
                 (2002, FREMAD, 28, 18)]
LUNDBERG_CM = [(1997, IKAST, 26, 15), (1998, IKAST, 26, 21), (1999, 526, 32, 22), (2000, 526, 8, 3), (2000, AB, 9, 2), (2001, AB, 19, 8)]
# Lykke: Lyngby, FC København, Lille; superstats.dk has 1991/92 to 1994/95
LYKKE, LYKKE_CM = [(1990, 533, 7, 0), (1991, 533, 22, 2), (1993, 858, 11, 0)], [(1991, 533, 7, 0), (1992, 533, 22, 2), (1994, 858, 11, 0)]
FARUM = [(2000, 2108, 5, 1), (2001, 2108, 25, 5), (2002, 2108, 29, 7)]
NORDSJAELLAND = [(y, 932443, a, g) for y, _, a, g in FARUM]
UID = 2407215380459848725


def compared(seasons):
    return {(y, C.one_id(c), a, g) for y, c, a, g in seasons}


class Years(unittest.TestCase):
    def test_a_whole_run_moves(self):
        own = [(y, C.one_id(c), a, g) for y, c, a, g in LUNDBERG]
        moves = Y.right_years(own, [compared(LUNDBERG_FM08), compared(LUNDBERG_CM)])
        self.assertEqual({n: y - own[n][0] for n, y in moves.items()}, {n: 1 for n in range(len(own))})

    def test_one_source_is_only_shown_unless_confirmed(self):
        self.assertEqual(Y.right_years(LYKKE, [set(LYKKE_CM)]), {})
        self.assertEqual(Y.doubtful_run(LYKKE, [set(LYKKE_CM)]), [1990, 1991, 1993])
        self.assertEqual(Y.right_years(LYKKE, [set(LYKKE_CM)], sure=True), {0: 1991, 1: 1992, 2: 1994})

    def test_both_ways_in_one_career(self):
        """3551670645532820638: Bankstown a year late, Parramatta a year early."""
        right = {(1993, 428569, 22, 4), (1994, 428569, 3, 1), (1997, 130202, 21, 16), (1998, 130202, 20, 14)}
        own = [(1997, 130202, 20, 14), (1996, 130202, 21, 16), (1995, 428569, 3, 1), (1994, 428569, 22, 4)]
        self.assertEqual(Y.right_years(own, [right, right]), {0: 1998, 1: 1997, 2: 1994, 3: 1993})

    def test_up_to_three_years(self):
        """Hust 2787005835067950164."""
        right = {(1997, 526, 7, 0), (1999, 526, 3, 0), (1999, AB, 2, 0), (2000, AB, 5, 0), (2001, AB, 3, 0), (2001, 482, 8, 0), (2002, 482, 6, 0)}
        own = [(2002, 482, 0, 0), (2001, 482, 6, 0), (2000, 482, 8, 0), (1999, AB, 3, 0), (1998, AB, 5, 0), (1997, AB, 2, 0), (1996, 526, 3, 0), (1995, 526, 7, 0)]
        moves = Y.right_years(own, [right, right])
        self.assertEqual({(moves.get(n, x[0]), *x[1:]) for n, x in enumerate(own)}, right | {(2002, 482, 0, 0)})

    def test_the_same_numbers_before_and_after(self):
        """Jesper Andersen 3708908642325136531: 5 games in 1997 and in 1999."""
        right = {(1997, 545, 5, 0), (1998, 545, 10, 0), (1999, 545, 5, 0), (1999, 482, 11, 0)}
        own = [(1999, 482, 11, 0), (1998, 545, 5, 0), (1997, 545, 10, 0), (1996, 545, 5, 0)]
        self.assertEqual(Y.right_years(own, [right, right]), {1: 1999, 2: 1998, 3: 1997})

    def test_right_years_stay(self):
        self.assertEqual(Y.right_years(LYKKE_CM, [set(LYKKE_CM), set(LYKKE_CM)]), {})

    def test_never_into_the_retro_season(self):
        self.assertEqual(Y.right_years([(2002, AB, 9, 2)], [{(2003, AB, 9, 2)}, {(2003, AB, 9, 2)}]), {})

    def test_the_records_written_give_the_run(self):
        people = O.gather(career(UID, *LUNDBERG))
        people[UID].player = True
        given = sources(fm08={UID: rows(*LUNDBERG_FM08)}, cm0304={UID: rows(*LUNDBERG_CM)})
        O.years_by_trust(people[UID], given, collections.Counter())
        after = O.gather(career(UID, *LUNDBERG) + people[UID].written)[UID].seasons
        self.assertEqual(sorted(after), sorted((y + 1, *x) for y, *x in LUNDBERG))


class Clubs(unittest.TestCase):
    CLUBS = {2108, 932443, 526, IKAST, AB, 925050, 925010, 3400016}

    def test_a_season_at_the_other_id_is_not_added(self):
        self.assertEqual(T.decide(NORDSJAELLAND, rows(*FARUM), rows(*FARUM), rows(*FARUM), self.CLUBS), ([], []))

    def test_a_season_added_takes_the_id_of_the_career(self):
        """Bechmann (116121791451792451): 1999 at Aarhus Fremad, 485 in the sources, which FM24 lacks."""
        theirs = rows((1999, FREMAD, 15, 6), (2000, FREMAD, 30, 13), (2001, FREMAD, 30, 10))
        added = T.decide([(2000, 925050, 30, 13), (2001, 925050, 30, 10)], theirs, theirs, [], self.CLUBS)[1]
        self.assertEqual([(r["year"], r["Ttea"], r["apps"], r["goals"]) for r in added], [(1999, 925050, 15, 6)])
        self.assertNotIn("given", added[0])

    def test_one_source_with_a_season_of_another_year(self):
        """Lykke (2482082626138702974): FM 2008 alone has his 17 games of 1996 for FC København in 1994 too."""
        own = [(1994, 526, 11, 0), (1996, 505, 17, 0)]
        fm08, cm = rows((1994, 526, 11, 0), (1994, 505, 17, 0), (1996, 505, 17, 0)), rows((1994, 526, 11, 0), (1996, 505, 17, 0))
        self.assertEqual(T.decide(own, [], fm08, cm, self.CLUBS | {505})[1], [])

    def test_the_same_numbers_at_an_unknown_pair(self):
        """Skjold's two ids (2696162238760911938) may be two clubs, but 23 games and 4 goals of one year are one season."""
        self.assertNotEqual(C.one_id(3400016), C.one_id(925010))
        theirs, own = rows((2001, AB, 9, 2), (2002, 925010, 23, 4)), [(2001, AB, 9, 2), (2002, 3400016, 23, 4)]
        self.assertEqual(T.decide(own, theirs, theirs, theirs, self.CLUBS)[1], [])

    def test_two_clubs_in_one_year_are_shown(self):
        self.assertEqual(D.at_two_clubs(FARUM + NORDSJAELLAND, [set(FARUM)]), [2000, 2001, 2002])
        self.assertEqual(D.at_two_clubs([(1999, AB, 9, 2), (1999, 526, 8, 3)], []), [])
        lent = [(2002, AB, 6, 0), (2002, 526, 6, 0)]
        self.assertEqual(D.at_two_clubs(lent, [set(lent)]), [])


if __name__ == "__main__":
    unittest.main()
