"""Kits of a club (retro2003/layer/clubs.py): the port's two forms of a colour."""
import unittest

from retro2003.layer.clubs import kit_value


class KitValue(unittest.TestCase):
    def test_colour_element(self):
        """Club 557078733257385 of Greece's file, foreground of the first part."""
        self.assertEqual(kit_value("ksfg", '<colour id="value" red="56" green="142" blue="60" alpha="255"/>'), (56, 142, 60))

    def test_integer(self):
        self.assertEqual(kit_value("ksfg", '<integer id="value" value="-1"/>'), (255, 255, 255))
        self.assertEqual(kit_value("kits", '<integer id="value" value="3"/>'), "3")

    def test_neither(self):
        with self.assertRaises(ValueError):
            kit_value("ksfg", '<null id="value"/>')


if __name__ == "__main__":
    unittest.main()
