"""Transfer values and weekly wages of a nation: the forms FM24's installed database has (2027-01-01)."""
import unittest

from retro2003.layer.references import _bands

ITALY = (214, 428, 857, 2572, 4287, 12861, 25723, 42873, 85746, 171492, 257239, 643098, 2143661, 4716055, 10289575, 21436616,
         42873232, 55735200, 64309844, 85746464)
BELGIUM = (857, 1071, 2143, 4287, 8574, 17149, 25723, 34298, 42873, 85746, 428732, 857464, 2143661, 8574646, 17149292, 25723938,
           0, 0, 0, 0)
MEXICO = (22, 45, 91, 137, 182, 228, 914, 2285, 6856, 22853, 9141, 400213, 1200641, 3201710, 5602994, 8004277, 12006416, 20010692,
          32017108, 48025664)


class Bands(unittest.TestCase):
    def test_rising(self):
        self.assertTrue(_bands(ITALY))

    def test_highest_bands_empty(self):
        """Belgium, Scotland: left out of the builds until 2027-01-01."""
        self.assertTrue(_bands(BELGIUM))

    def test_one_lower_amount(self):
        self.assertTrue(_bands(MEXICO))

    def test_other_numbers(self):
        self.assertFalse(_bands(ITALY[::-1]))
        self.assertFalse(_bands(MEXICO[10:] + MEXICO[:10][::-1]))


if __name__ == "__main__":
    unittest.main()
