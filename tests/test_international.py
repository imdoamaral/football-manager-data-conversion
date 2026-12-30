"""The titles and awards that belong to no country (retro2003/international.py) and FM24's award table (retro2003/fm24_awards.py).
The rows are real: FM24's installed database, the user's editor export of the World Cups (2026-12-27), the FM19 original."""
import re
import struct
import unittest

from retro2003 import fm24_awards as A
from retro2003 import fm24_club_history as H
from retro2003 import international as I
from retro2003 import international_all as J

M = 2 ** 32 + 1

# World Cup 2022 deleted by the user in the editor of FM24
WORLD_CUP_2022 = """<integer id="lsop" value="2"/><record id="olvl"><integer id="year" value="2022"/>
<record id="pla1"><large id="Ttea" value="7082401072753"/></record><record id="pla2"><large id="Ttea" value="3302829851393"/></record>
<record id="pla3"><large id="Ttea" value="3268470113017"/></record><null id="plwn"/><null id="host"/><null id="stgn"/>
<integer id="yror" value="0"/><record id="hst1"><large id="Ttea" value="566935683204"/></record><null id="hst2"/><null id="hst3"/>
<boolean id="hjtw" value="false"/><date id="dtdc" day="18" month="12" year="2022" time="0"/><integer id="chsy" value="2022"/>
<integer id="chey" value="2022"/><integer id="chtf" value="0"/><boolean id="cnod" value="false"/><boolean id="cdnt" value="false"/>
<boolean id="sing" value="false"/><boolean id="acro" value="false"/><boolean id="cdnf" value="false"/></record>"""
INSTALLED_2022 = {"year": 2022, "pla": [1649, 769, 761], "plwn": None, "yror": 0, "chtf": 0, "chsy": 2000, "chey": 2000,
                  "dtdc": [18, 12, 2022], "host": None, "hosts": [132, None, None], "known": False, "cdnf": False}

# award 106954, 2013: FM24's row, and the FM19 original's delete in the form the editor took (2026-12-27):
# no 16384 as position, and null for the two persons FM24's row does not name
AWARD_ROW = bytes.fromhex(
    "0049000000dd07ffffffffffffffff43fd00001a0014001100000000000000000000000000000000000000100000004a61636b736f6e204d617274696e657a"
    "040000004c696d6107000000436172646f7a6fc6050000c6050000cf050000cf050000cf050000cf050000ffffffffffffffffffffffff1a1d1e0000"
    "264100005753480357534803")
AWARD_DELETE = f"""<integer id="lsop" value="2"/><record id="olvl"><integer id="AHye" value="2013"/>
<null id="AH1p"/><record id="AH1t"><large id="Ttea" value="{1478 * M}"/></record><string id="AH1n" value="Jackson Martinez"/>
<unsigned id="AH1i" value="26"/><null id="AH2p"/><record id="AH2t"><large id="Ttea" value="{1487 * M}"/></record>
<string id="AH2n" value="Lima"/><unsigned id="AH2i" value="20"/><record id="AH3p"><large id="Pers" value="{8828106 * M}"/></record>
<record id="AH3t"><large id="Ttea" value="{1487 * M}"/></record><string id="AH3n" value="Cardozo"/><unsigned id="AH3i" value="17"/>
<null id="AH1c"/><null id="AH2c"/><null id="AH3c"/><null id="A1i2"/><null id="A2i2"/><null id="A3i2"/><null id="AHp1"/>
<null id="AHp2"/><null id="AHp3"/><integer id="A1ag" value="26"/><integer id="A2ag" value="29"/>
<integer id="A3ag" value="30"/><boolean id="AHnd" value="false"/><boolean id="Ahnt" value="false"/></record>"""


def body(rec):
    return re.sub(r">\s+<", "><", re.search(r'(?s)<record id="new_value">(.*)</record>\s*<integer id="version"', rec).group(1)).strip()


def flat(text):
    return re.sub(r">\s+<", "><", text)


class Titles(unittest.TestCase):
    def test_equal_to_the_editor(self):
        self.assertEqual(body(I.title_delete(1301385, INSTALLED_2022)), flat(WORLD_CUP_2022))

    def test_unknown_columns_are_left_to_the_user(self):
        for change in ({"hosts": [-1, None, None]}, {"pla": [1649, -1, None]}, {"chtf": 8}):
            self.assertIsNone(I.title_delete(1301385, {**INSTALLED_2022, **change}), change)

    def test_national_competitions(self):
        rows = {1: [{"pla": [769, 111, None]}], 2: [{"pla": [82082546, 82082543, 82086049]}], None: [{"pla": [769, None, None]}]}
        self.assertEqual(I.national_competitions(rows, {769, 761}), [1])


class Awards(unittest.TestCase):
    def setUp(self):
        self.row, end = A.parse_row(AWARD_ROW, 0, {73: 106954}, {64835: 8828106}, {})
        self.assertEqual(end, len(AWARD_ROW))

    def test_form_of_the_editor(self):
        self.assertEqual(body(I.award_delete(self.row)), flat(AWARD_DELETE))

    def test_position_is_the_installed_number(self):
        self.assertIn('<null id="AHp1"/><unsigned id="AHp2" value="64"/><null id="AHp3"/>',
                      flat(I.award_delete(self.row._replace(positions=(0, 64, 0)))))

    def test_empty_place(self):
        rec = flat(I.award_delete(self.row._replace(names=("Jackson Martinez", "Lima", ""), teams=(1478 * M, 1487 * M, None))))
        self.assertIn('<null id="AH3t"/><string id="AH3n" value=""/>', rec)

    def test_tab_in_a_name(self):
        rec = I.award_delete(self.row._replace(names=("Dar\u00edo \tCvitanich", "", "")))
        self.assertIn("Dar\u00edo &#9;Cvitanich", rec)


class IndexTable(unittest.TestCase):
    def test_none_is_not_an_id(self):
        """All ones twice after a number that looks like the next index: nations 752, 767 and 800 were lost."""
        row = lambda i, u: struct.pack("<III", i, u, u)
        x = b"\7" * 5 + row(0, 750) + b"\7" * 3 + row(1, 0xFFFFFFFF) + b"\7" * 3 + row(1, 752)
        self.assertEqual(H.index_table(x), {0: 750, 1: 752})

    def test_first_row_after_zeros(self):
        """Index 0 after zeros was read up to three bytes early: team 5 became 83886080."""
        for zeros in range(5):
            x = b"\7" * 5 + bytes(zeros) + struct.pack("<III", 0, 5, 5) + b"\7" * 3 + struct.pack("<III", 1, 6, 6)
            self.assertEqual(H.index_table(x), {0: 5, 1: 6}, zeros)



class OneFile(unittest.TestCase):
    def test_join(self):
        cup = I.title_delete(1301385, INSTALLED_2022)
        other = I.title_delete(1301385, {**INSTALLED_2022, "year": 2018})
        self.assertEqual([J.key(r) for r in J.join([cup], [other])], [J.key(cup), J.key(other)])

    def test_same_change_in_both_stops(self):
        cup = I.title_delete(1301385, INSTALLED_2022)
        with self.assertRaises(SystemExit):
            J.join([cup], [I.title_delete(1301385, INSTALLED_2022)])


if __name__ == "__main__":
    unittest.main()
