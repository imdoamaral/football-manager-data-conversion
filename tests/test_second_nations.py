"""Second nationalities the merge loses, and FM13's place of a relegation (2026-12-29)."""
import collections
import unittest

from retro2003.layer.declared import undeclared
from retro2003.layer.port_base import FM13_PLACES
from retro2003.layer.records import MULT, clear_record, prop_id
from retro2003.layer.second_nations import lost_second_nations, second_nation_record, second_nations
from tests import records as S

ZANETTI, HAAS, KEANE, COURTOIS, MARGIOTTA = (n * MULT for n in (7931, 2018573, 2003246, 3501607, 11274))
ITALY, ARGENTINA, AUSTRIA, VENEZUELA = 776, 1649, 755, 1658
IDENTITY = {"7931": {"Pnti": ARGENTINA, "PNRs": [{"nation": ITALY, "ntin": 80}], "empty_db_deleted": True},
            "2018573": {"Pnti": 798, "PNRs": [{"nation": AUSTRIA, "ntin": 80}], "empty_db_deleted": True},
            "2003246": {"Pnti": 789, "PNRs": [{"nation": 390, "ntin": 80}], "empty_db_deleted": True},
            "3501607": {"Pnti": 769, "PNRs": [{"nation": 917510, "ntin": 80}, {"nation": 390, "ntin": 80}], "empty_db_deleted": True},
            "11274": {"Pnti": VENEZUELA, "PNRs": [{"nation": ITALY, "ntin": 80}], "empty_db_deleted": True}}


def delete(uid, nation):
    """The port's delete of a second nation (Courtois), from the record that adds one."""
    add = second_nation_record(uid, nation)
    start, end = add.index('\t\t\t\t<record id="value">'), add.index("\t\t\t</record>\n\t\t\t<integer id=\"version\"")
    return (add[:start] + f'\t\t\t\t<integer id="olvl" value="{nation}"/>\n' + add[end:]).replace('id="lsop" value="0"', 'id="lsop" value="2"')


class SecondNations(unittest.TestCase):
    def lost(self, *records):
        with S.SourceFolder({"italy_fm24_identity.json": IDENTITY}):
            return lost_second_nations("italy", records)

    def test_written_for_who_has_records_in_the_file(self):
        self.assertEqual(self.lost(S.number(ZANETTI, "PCAB", 160)), [(ZANETTI, ITALY)])
        self.assertEqual(self.lost(), [])

    def test_once(self):
        with S.SourceFolder({"italy_fm24_identity.json": IDENTITY}):
            out = second_nations("italy", [S.number(ZANETTI, "PCAB", 160)], collections.Counter())
            self.assertEqual(len(out), 2)
            self.assertEqual(lost_second_nations("italy", out), [])
        self.assertEqual(self.lost(second_nation_record(HAAS, AUSTRIA)), [])

    def test_the_port_decides(self):
        self.assertEqual(self.lost(clear_record(KEANE, prop_id("P2ni"))), [])
        self.assertEqual(self.lost(delete(COURTOIS, 390)), [(COURTOIS, 917510)])

    def test_not_the_nation_he_has_in_the_file(self):
        nation = S.number(MARGIOTTA, "Pnti", 0).replace('<integer id="new_value" value="0"/>',
                                                        f'<record id="new_value">\n<large id="Nnat" value="{ITALY * MULT}"/>\n</record>')
        self.assertEqual(self.lost(nation), [])

    def test_two_nations_and_youth_caps_only_are_not_declared(self):
        records = [S.number(HAAS, "PCAB", 120), S.number(HAAS, "Puia", 3)]
        self.assertEqual(undeclared(records), [HAAS])
        self.assertEqual(undeclared([*records, second_nation_record(HAAS, AUSTRIA)]), [])


class Relegation(unittest.TestCase):
    def test_place(self):
        """Albert Cartier, relegated with Nancy in 1987: 6 in FM13, 50 in FM24; a third place stays."""
        self.assertEqual([FM13_PLACES.get(p, p) for p in (6, 3)], [50, 3])


if __name__ == "__main__":
    unittest.main()
