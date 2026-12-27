"""International competitions (retro2003/international_clubs.py): rows of FM24's installed database, and the user's editor export."""
import collections
import unittest

from fmretro import db_profile as DB
from retro2003 import international_clubs as I

# UEFA Champions League 2003/04 (Porto): the columns of retro2003.fm24_comp_history, places 2 and 3 left out
PORTO = {"year": 2004, "pla": [1478, None, None], "plwn": None, "yror": 0, "chtf": 4, "chsy": 2003, "chey": 2004,
         "dtdc": [26, 5, 2004], "host": None, "known": True, "cnod": False}


class InternationalClubs(unittest.TestCase):
    def test_edition_delete(self):
        rec = I.edition_delete(1301394, PORTO)
        self.assertEqual(I.deleted_editions([rec]), {(1301394, 2004): 1})
        self.assertIn('<integer id="lsop" value="2"/>', rec)
        self.assertIn(f'<large id="Ttea" value="{1478 * I.MULT}"/>', rec)
        self.assertIn('<boolean id="acro" value="true"/>', rec)

    def test_unknown_column_stops(self):
        with self.assertRaises(SystemExit):
            I.edition_delete(1301394, {**PORTO, "known": False})

    def test_problems(self):
        deleted = collections.Counter({(1301385, 2006): 2, (1301385, 2010): 1})
        self.assertEqual(I.edition_problems({(1301385, 2006), (1301385, 2022)}, deleted),
                         ["competition 1301385, 2022: stays in FM24", "competition 1301385, 2006: deleted 2 times"])

    def test_world_cup_records(self):
        clears = I.world_cup_record_clears(DB.ref("comp_history", I.WORLD_CUP_EDITOR))
        self.assertEqual([I.fourcc(I.number("property", r)) for r in clears],
                         ["CWRc", "CWRg", "CWRs", "CWRe", "COPp", "COPn", "COPc", "COPo", "COPd", "COPm"])


if __name__ == "__main__":
    unittest.main()
