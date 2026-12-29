"""The optional player balancing (extras/player_balancing/balance.py): values the user agreed on."""
import contextlib
import io
import unittest

from extras.player_balancing import balance as B


class Thirds(unittest.TestCase):
    def test_values_agreed_with_the_user(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = B.self_test()
        self.assertTrue(ok, out.getvalue())

    def test_fm08_does_not_lower_natural_fitness(self):
        """Ronaldo: 5 in the 2003/04 database, 3 in FM 2008, was written 4 (user, 2026-12-27)."""
        self.assertEqual(B.thirds("PDnf", 5, 3, 1976, "FM 2008"), 5)
        self.assertEqual(B.thirds("PDnf", 14, 9, 1985, "FM 2008"), 14)

    def test_fm08_still_raises_natural_fitness(self):
        self.assertEqual(B.thirds("PDnf", 9, 14, 1976, "FM 2008"), 14)

    def test_fm13_still_lowers_natural_fitness(self):
        self.assertEqual(B.thirds("PDnf", 14, 11, 1978, "FM13"), 12)              # Riquelme


class SignatureSetPieces(unittest.TestCase):
    """Free kicks, corners, penalties of 18 or more that FM 2008 confirms stay (user, 2026-12-29)."""

    def test_confirmed_stays(self):
        self.assertEqual(B.thirds("PDfk", 20, 17, 1975, "FM13", 20), 20)          # Beckham
        self.assertEqual(B.thirds("PDfk", 20, 16, 1975, "FM13", 20), 20)          # Juninho Pernambucano
        self.assertEqual(B.thirds("PDfk", 18, 15, 1976, "FM13", 20), 18)          # Recoba: not raised to FM 2008's
        self.assertEqual(B.thirds("PDfk", 20, 18, 1971, "FM 2008", 18), 20)       # Marcelinho Carioca, not in FM13

    def test_not_confirmed_falls(self):
        self.assertEqual(B.thirds("PDfk", 19, 9, 1979, "FM13", 10), 12)           # Emerton
        self.assertEqual(B.thirds("PDfk", 20, 17, 1973, "FM 2008", 17), 18)       # Roberto Carlos
        self.assertEqual(B.thirds("PDfk", 20, 17, 1975, "FM13"), 18)              # not in FM 2008

    def test_limit_of_five_points(self):
        self.assertEqual(B.thirds("PDcr", 19, 14, 1978, "FM13", 19), 19)          # Riquelme, 5 below
        self.assertEqual(B.thirds("PDcr", 19, 13, 1974, "FM13", 19), 16)          # Coudet, 6 below
        self.assertEqual(B.thirds("PDcr", 19, 10, 1982, "FM13", 19), 13)          # Palacio

    def test_other_attributes_as_before(self):
        self.assertEqual(B.thirds("PDcr", 16, 12, 1975, "FM13", 16), 13)          # Juninho's corners, below 18
        self.assertEqual(B.thirds("PDtc", 18, 15, 1975, "FM13", 18), 16)          # technique


class Decided(unittest.TestCase):
    """Values the user set for one player (2026-12-29)."""

    def test_vieri_only_the_ca(self):
        self.assertEqual(B.DECIDED[1643805958957481944][:2], (160, 195))
        self.assertNotIn(1643805958957481944, B.DECIDED_ATTRIBUTES)

    def test_shevchenko_only_the_attributes(self):
        self.assertEqual(B.DECIDED_ATTRIBUTES[455206403939842], {"PDac": 17, "PDpc": 17, "PDfn": 18})
        self.assertNotIn(455206403939842, B.DECIDED)


if __name__ == "__main__":
    unittest.main()
