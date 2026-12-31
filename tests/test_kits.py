"""Kits of a club (retro2003/layer/clubs.py) and the colours written as a number (retro2003/layer/colours.py)."""
import collections
import unittest

from retro2003.layer.clubs import kit_value
from retro2003.layer.colours import channels, colours_in_fm24_order, swapped
from retro2003.layer.records import MULT, prop_id
from retro2003.silent_check import refused_kit_edits

CHITA = 130504
DARK_RED = -8448490                 # 127, 22, 22 in version 2773


def edit(column: str, number: int, background: tuple[int, int, int], version: int = 2773) -> str:
    """An edit of the first part of Chita's home kit, as the port has it (the columns the code reads)."""
    red, green, blue = background
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="3"/>\n\t\t\t<large id="db_unique_id" value="{CHITA * MULT}"/>\n'
            f'\t\t\t<unsigned id="property" value="{prop_id("Tko1")}"/>\n\t\t\t<record id="new_value">\n'
            f'\t\t\t\t<unsigned id="id" value="{prop_id(column)}"/>\n\t\t\t\t<integer id="value" value="{number}"/>\n\t\t\t\t<integer id="lsop" value="1"/>\n'
            f'\t\t\t\t<record id="olvl">\n\t\t\t\t\t<integer id="kits" value="1"/>\n\t\t\t\t\t<integer id="kit_part" value="1"/>\n'
            f'\t\t\t\t\t<colour id="ksbg" red="{red}" green="{green}" blue="{blue}" alpha="255"/>\n\t\t\t\t</record>\n\t\t\t</record>\n'
            f'\t\t\t<integer id="version" value="{version}"/>\n\t\t</record>')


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


class NumericColours(unittest.TestCase):
    PORT = [edit("ksbg", DARK_RED, (0, 0, 0)), edit("ksou", DARK_RED, (127, 22, 22))]

    def test_old_editor(self):
        """The editor showed Chita's background as 22, 22, 127 (2026-12-31)."""
        self.assertEqual(channels(DARK_RED), (22, 22, 127))
        self.assertEqual(channels(swapped(DARK_RED)), (127, 22, 22))
        self.assertEqual(refused_kit_edits(self.PORT), {(CHITA, "Tko1"): 1})
        self.assertEqual(refused_kit_edits(colours_in_fm24_order(self.PORT, collections.Counter())), {})

    def test_fm23_stays(self):
        records = [edit("ksbg", DARK_RED, (0, 0, 0), 2961)]
        self.assertEqual(colours_in_fm24_order(records, collections.Counter()), records)

    def test_version_without_a_known_order(self):
        with self.assertRaises(ValueError):
            colours_in_fm24_order([edit("ksbg", DARK_RED, (0, 0, 0), 2850)], collections.Counter())

    def test_other_columns_stay(self):
        records = [edit("kits", 10, (0, 0, 0))]
        self.assertEqual(colours_in_fm24_order(records, collections.Counter()), records)


if __name__ == "__main__":
    unittest.main()
