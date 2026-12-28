"""Players declared for their country (user, 2026-12-28)."""
import collections
import unittest

from retro2003.layer.declared import declare_players, undeclared, wants_declaration
from tests import records as S

TEVEZ, RIISE, LASSISSI = 121556394046701235, 2002042547, 3776994877757627585


class Rule(unittest.TestCase):
    def test_caps(self):
        self.assertTrue(wants_declaration(25, 0, False))          # Riise
        self.assertTrue(wants_declaration(1, 0, True))            # Coloccini, also Italian
        self.assertTrue(wants_declaration(0, 11, False))          # Tevez
        self.assertFalse(wants_declaration(0, 11, True))
        self.assertFalse(wants_declaration(0, 0, False))


class File(unittest.TestCase):
    def test_declares_once(self):
        records = [S.number(TEVEZ, "PCAB", 163), S.number(TEVEZ, "Puia", 11), S.number(RIISE, "PCAB", 161), S.number(RIISE, "PnrI", 0),
                   S.number(RIISE, "Piap", 25)]
        out = declare_players(records, collections.Counter())
        self.assertEqual(undeclared(records), [TEVEZ, RIISE])
        self.assertEqual(undeclared(out), [])
        self.assertEqual(sum('property" value="1349415497"' in r for r in out), 2)     # the 0 of the port is gone

    def test_youth_with_a_second_nation(self):
        records = [S.number(LASSISSI, "PCAB", 120), S.number(LASSISSI, "Puia", 3), S.SECOND_NATION]
        self.assertEqual(undeclared(records), [])
        self.assertEqual(undeclared(records[:2]), [LASSISSI])
        self.assertEqual(undeclared(records[:2], {LASSISSI}), [])                      # FM24's own second nation, not in the file

    def test_two_records_in_one_element(self):
        blank = S.SECOND_NATION.replace('<integer id="Nnat" value="769"/>', "")        # Zabaleta: the first one names no nation
        self.assertEqual(undeclared([S.number(LASSISSI, "PCAB", 120), S.number(LASSISSI, "Puia", 3), blank + "\n" + S.SECOND_NATION]), [])

    def test_not_a_player(self):
        self.assertEqual(undeclared([S.number(TEVEZ, "Piap", 50)]), [])


if __name__ == "__main__":
    unittest.main()
