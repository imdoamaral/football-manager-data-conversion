"""A player created again needs his nation; names of the FM23 save against FM24's (retro2003/silent_check.py; Denmark, 2026-12-29)."""
import unittest

from retro2003 import silent_check as S

CREATION = """
\t\t\t<integer id="database_table_type" value="55"/>
\t\t\t<large id="db_unique_id" value="4294967297"/>
\t\t\t<unsigned id="property" value="1094992978"/>
\t\t\t<record id="new_value">
\t\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t\t<unsigned id="dcty" value="2"/>
\t\t\t\t<large id="db_unique_id" value="{}"/>
\t\t\t</record>"""
QUESNEL, PAVEY = 3158982806681876, 264137797674892650         # a base id (735508) and one of the port


class Nationality(unittest.TestCase):
    def found(self, uid, **fields):
        return S.without_nationality([CREATION.format(uid)], {uid: fields})

    def test_base_player_created_again(self):
        self.assertEqual(self.found(QUESNEL, PCAB="121"), [QUESNEL])
        self.assertEqual(self.found(QUESNEL, PCAB="121", Pnti="769"), [])

    def test_nation_of_another(self):
        sanon = 3951004841019755
        record = '<record id="new_value"><large id="Nnat" value="{}"/></record><null id="odvl"/>'
        known = {str(sanon): 9}
        self.assertEqual(S.other_nationality({sanon: {"Pnti": record.format(5 * S.MULT)}}, known), [(sanon, 5, 9)])
        self.assertEqual(S.other_nationality({sanon: {"Pnti": record.format(9 * S.MULT)}}, known), [])
        self.assertEqual(S.other_nationality({sanon: {}}, known), [])

    def test_person_of_the_port(self):
        self.assertEqual(self.found(PAVEY, PCAB="115"), [])

    def test_name_read_wrong(self):
        fm24 = {"926037": {"Pfna": "Michael", "Psna": "Silberbauer", "Pcna": None}}
        self.assertEqual(len(S.names_misread({"926037": ["Oldřich", "Kugen", "Lili"]}, fm24)), 1)
        self.assertEqual(S.names_misread({"926037": ["Michael", "Silberbauer", None]}, fm24), [])


if __name__ == "__main__":
    unittest.main()
