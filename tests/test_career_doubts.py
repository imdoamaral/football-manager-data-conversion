"""What silent_check shows of a finished career (retro2003/layer/career_doubts.py). The seasons are Alexandre's (Atlético Mineiro)."""
import unittest

from retro2003.layer import career_doubts as D

UNIAO, SAO_PAULO, SANTOS = 336, 337, 335
OWN = [(1994, UNIAO, 23, 3), (1995, SAO_PAULO, 12, 2), (1997, SANTOS, 18, 4)]
SOURCE = set(OWN)


class Doubts(unittest.TestCase):
    def test_right_career(self):
        self.assertEqual((D.written_twice(OWN), D.repeated(OWN, [SOURCE]), D.other_club(OWN, [SOURCE, SOURCE])), ([], [], []))

    def test_written_twice(self):
        self.assertEqual(D.written_twice(OWN + [(1997, SANTOS, 1, 0)]), [(1997, SANTOS)])

    def test_same_season_in_two_years(self):
        own = OWN + [(1998, SANTOS, 18, 4)]
        self.assertEqual(D.repeated(own, [SOURCE]), [(1997, SANTOS)])
        self.assertEqual(D.repeated(own, [set(own)]), [])

    def test_other_club_needs_two_sources(self):
        own = OWN[:2] + [(1997, UNIAO, 18, 4)]
        self.assertEqual(D.other_club(own, [SOURCE, SOURCE]), [1997])
        self.assertEqual(D.other_club(own, [SOURCE]), [])


if __name__ == "__main__":
    unittest.main()
