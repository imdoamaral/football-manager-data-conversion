"""The port's stand-in for Panathinaikos, 2000230155, which FM24 lacks: Panagiotis Alexandropoulos and the rivals of PAOK (Greece's import, 2026-12-30)."""
import collections
import unittest
from xml.etree import ElementTree

from retro2003 import silent_check as Q
from retro2003.layer.checks import absent_club_persons
from retro2003.layer.records import MULT, prop_id
from retro2003.layer.references import rivals_unchanged, successor_refs
from tests import records as S

STAND_IN, PANATHINAIKOS, PAOK = 124597149286078219, 983, 982
OWN = "\t\t\t\t<large id=\"Ttea\" value=\"%d\"/>" % STAND_IN
CONTRACT = S.CONTRACT.replace('\t\t\t\t<integer id="Ttea" value="43204872"/>', OWN)


def rival(new: str, old: str) -> str:
    """The port's change of PAOK's rival, as in output/2003/src/greece.xml."""
    return f"""\t\t<record>
\t\t\t<integer id="database_table_type" value="3"/>
\t\t\t<large id="db_unique_id" value="{PAOK * MULT}"/>
\t\t\t<unsigned id="property" value="{prop_id("Crvc")}"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1668052322"/>
\t\t\t\t<record id="value">
\t\t\t\t\t<unsigned id="id" value="1986096245"/>
\t\t\t\t\t{new}
\t\t\t\t</record>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<integer id="leve" value="80"/>
\t\t\t\t\t<record id="club">
\t\t\t\t\t\t<unsigned id="id" value="1668052322"/>
\t\t\t\t\t\t{old}
\t\t\t\t\t</record>
\t\t\t\t\t<integer id="rrea" value="2"/>
\t\t\t\t\t<boolean id="rcdt" value="false"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t</record>"""


GONE = rival(f'<large id="Cclu" value="{STAND_IN}"/>', '<integer id="Cclu" value="983"/>')
BACK = rival(f'<large id="Cclu" value="{PANATHINAIKOS * MULT}"/>\n\t\t\t\t\t<integer id="DBID" value="983"/>', f'<large id="Cclu" value="{STAND_IN}"/>')
OTHER = rival(f'<large id="Cclu" value="{967 * MULT}"/>', '<integer id="Cclu" value="983"/>')


class StandInClub(unittest.TestCase):
    def test_successor(self):
        out = successor_refs("greece", [CONTRACT, GONE, BACK, OTHER], collections.Counter())
        self.assertIn(f'<large id="Ttea" value="{PANATHINAIKOS * MULT}"/>', out[0])
        for r in out:
            ElementTree.fromstring(r)                                   # the change without a DBID wrote the end of the element twice
        self.assertEqual(rivals_unchanged(out, collections.Counter()), [out[0], OTHER])

    def test_large_alone_is_read(self):
        with S.SourceFolder({"fm24_club_ids.json": [983]}):
            self.assertEqual(list(absent_club_persons([CONTRACT], "atlantis").values()), [2000230155])

    def test_check(self):
        found = Q.at_absent_clubs([CONTRACT, GONE, BACK, OTHER], {967, 983})
        self.assertEqual(found, {("Pcti", 34317922574396408): {2000230155}, ("Crvc", PAOK * MULT): {2000230155}})
        self.assertEqual(Q.at_absent_clubs([OTHER], {967, 983}), {})


if __name__ == "__main__":
    unittest.main()
