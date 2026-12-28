"""Preferred moves of the FM19 original that the port lost (user, 2026-12-28)."""
import collections
import unittest

from fmretro import person_builder as PB
from retro2003.layer.moves import OPPOSED, fm19_moves, missing_moves
from tests import records as S

MASCHERANO = 875097514090864000
ABILITY = S.number(MASCHERANO, "PCAB", 139)


def move(name):
    w = PB.Builder(MASCHERANO)
    w.boolean(name)
    return w.out[0]


class Moves(unittest.TestCase):
    def test_joins_what_he_has(self):
        records, lost = [ABILITY, move("PMss")], {MASCHERANO: {"PMss", "PMdt"}}
        self.assertEqual(missing_moves(records, lost), {MASCHERANO: ["PMdt"]})
        out = fm19_moves(records, collections.Counter(), lost)
        self.assertEqual(len(out), 3)
        self.assertEqual(missing_moves(out, lost), {})

    def test_the_later_game_wins_over_the_opposite(self):
        self.assertIn(frozenset(("PMdt", "PMnd")), OPPOSED)
        self.assertEqual(missing_moves([ABILITY, move("PMnd")], {MASCHERANO: {"PMdt"}}), {})

    def test_one_the_file_takes_away(self):
        self.assertEqual(missing_moves([ABILITY, move("PMdt").replace('value="true"', 'value="false"')], {MASCHERANO: {"PMdt"}}), {})

    def test_not_for_a_non_player(self):
        self.assertEqual(missing_moves([S.number(MASCHERANO, "Ptyp", 1)], {MASCHERANO: {"PMdt"}}), {})


if __name__ == "__main__":
    unittest.main()
