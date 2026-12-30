"""A coach of FM24 joined with the player of 2003 (retro2003/layer/duplicates.py): Kostas Frantzeskos, Greece."""
import collections
import unittest

from retro2003.layer.duplicates import move_records
from retro2003.layer.records import MULT, PTYP_ID, prop_id
from retro2003.silent_check import players_as_staff

COACH, PLAYER = 114695 * MULT, 2657651865472892084


def record(uid: int, prop: str, value: int) -> str:
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n'
            f'\t\t\t<unsigned id="property" value="{prop}"/>\n\t\t\t<integer id="new_value" value="{value}"/>\n\t\t</record>')


class JoinedType(unittest.TestCase):
    def test_player_stays_a_player(self):
        ability, language = record(PLAYER, prop_id("PCAB"), 111), prop_id("Peth")
        props = {COACH: {PTYP_ID, language}, PLAYER: {prop_id("PCAB")}}
        out = move_records([ability, record(COACH, PTYP_ID, 1), record(COACH, language, 0)], {COACH: PLAYER}, props, collections.Counter(), "test")
        self.assertEqual(out, [ability, record(PLAYER, language, 0)])

    def test_check(self):
        self.assertEqual(players_as_staff([record(PLAYER, prop_id("PCAB"), 111), record(PLAYER, PTYP_ID, 1)]), [PLAYER])
        self.assertEqual(players_as_staff([record(PLAYER, PTYP_ID, 1)]), [])


if __name__ == "__main__":
    unittest.main()
