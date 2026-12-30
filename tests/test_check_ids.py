"""Ids of nations.py against FM24's installed database (retro2003/check_ids.py)."""
import collections
import unittest

from retro2003 import check_ids as C
from retro2003.competition_ids import nations_in

# the start of FM24's 8_9.dat, its count set to the two nations kept
TWO_NATIONS = (b"\x03\x01tad.\xef\r\x02\0\0\0\x05\0\0\0\x07\0\0\0Algeria\xff\x07\0\0\0Algeria\xff\x03\0\0\0ALG\x08\0\0\0Algerian\0"
               b"\x06\0\0\0\x06\0\0\0Angola\xff\x06\0\0\0Angola\xff\x03\0\0\0ANG\x07\0\0\0Angolan\0")
CLUBS = {61063387: collections.Counter(scotland=16), 5290551: collections.Counter({"nation 1656": 19})}


class CheckIds(unittest.TestCase):
    def test_nation_names(self):
        self.assertEqual(nations_in(TWO_NATIONS), {5: "Algeria", 6: "Angola"})

    def test_competition(self):
        """The Lowland League is right; 23127172 was a typo of Serie C/A (43127172); a cup has no clubs."""
        names = {61063387: "Scottish Lowland League", 1301430: "Scottish Cup"}
        self.assertIsNone(C.competition(61063387, "scotland", names, CLUBS).problem)
        self.assertIsNone(C.competition(1301430, "scotland", names, CLUBS).problem)
        self.assertEqual(C.competition(23127172, "italy", names, CLUBS).problem, "no name in FM24")

    def test_clubs_of_another_country(self):
        found = C.competition(5290551, "peru", {5290551: "Peruvian First Division"}, CLUBS)
        self.assertIn("nation 1656", found.problem)

    def test_nation(self):
        """Peru stood as 156, which FM24 does not have; Türkiye is the same country under FM24's own name."""
        names = {1656: "Peru", 799: "Türkiye", 789: "Republic of Ireland"}
        of = collections.Counter()
        self.assertIsNotNone(C.nation(156, "peru", names, of).problem)
        self.assertIsNone(C.nation(1656, "peru", names, of).problem)
        self.assertIsNone(C.nation(799, "turkey", names, of).problem)
        self.assertIn("Republic of Ireland", C.nation(789, "scotland", names, of).problem)


if __name__ == "__main__":
    unittest.main()
