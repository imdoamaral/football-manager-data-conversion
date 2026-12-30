"""A save started with two countries' databases, and the achievement deletes FM24 refuses (Denmark's first import, 2026-12-29)."""
import unittest

from retro2003 import silent_check as S
from retro2003.layer.person_lists import achievement_delete_without_competition
from retro2003.layer.records import prop_id

DELETE = """
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="738734375084"/>
\t\t\t<unsigned id="property" value="{}"/>
\t\t\t<record id="new_value">
\t\t\t\t<integer id="lsop" value="2"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<record id="team"><large id="Ttea" value="3995221529342370"/></record>
\t\t\t\t\t{}
\t\t\t\t\t<integer id="plac" value="1"/>
\t\t\t\t</record>
\t\t\t</record>"""


class Databases(unittest.TestCase):
    def test_two_databases_are_refused(self):
        with self.assertRaises(SystemExit) as error:
            S.one_database("game.fm", ["denmark", "sweden"])
        self.assertIn("denmark, sweden", str(error.exception))
        S.one_database("game.fm", ["denmark"])


class Achievements(unittest.TestCase):
    def test_delete_without_a_competition(self):
        pacl = prop_id("Pacl")
        self.assertTrue(achievement_delete_without_competition(DELETE.format(pacl, '<null id="competition"/>')))
        self.assertFalse(achievement_delete_without_competition(DELETE.format(pacl, '<record id="competition"/>')))
        self.assertFalse(achievement_delete_without_competition(DELETE.format(prop_id("Plhs"), '<null id="competition"/>')))


if __name__ == "__main__":
    unittest.main()
