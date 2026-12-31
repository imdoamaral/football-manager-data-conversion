"""Cases of Russia: python -m unittest tests.test_russia"""
import unittest

from retro2003 import silent_check
from retro2003.fm13_db_reader import confirmed_matches, refused_matches

LOBANOV = "1005575463744355950"


class NamesakeInFM13(unittest.TestCase):
    def test_found_by_the_exact_date_of_fm2008(self):
        """The readers' own values: born on 29/11/1984 in the file and in FM 2008, on 1/3/1984 in FM13."""
        fm13 = {LOBANOV: {"Pfna": "Sergey", "Psna": "Lobanov", "dob": "1984-03-01", "file_dob": "1984-11-29", "fm13_id": 8072132}}
        fm08 = {LOBANOV: {"dob": "1984-11-29", "fm08_id": 7480460}}
        self.assertEqual(len(silent_check.fm13_namesakes(fm13, fm08)), 1)
        self.assertEqual(silent_check.fm13_namesakes(fm13, {LOBANOV: {"dob": "1984-03-01", "fm08_id": 8072132}}), [])

    def test_refused_by_hand(self):
        self.assertIn(int(LOBANOV), refused_matches("russia"))
        self.assertNotIn(int(LOBANOV), confirmed_matches("russia"))


if __name__ == "__main__":
    unittest.main()
