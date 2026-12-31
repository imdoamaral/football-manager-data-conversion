"""Cases of Turkey (2026-12-30): careers given as a whole list, the Turkish i without a dot, names with the surname first, the numbers every game
gives again."""
import collections
import datetime
import re
import unittest

from retro2003 import cm0304_history, cm0304_reader, fm08_db_reader, fm13_db_reader, fm19_match, silent_check
from retro2003.fm24_db_reader import NUMBERED_AGAIN
from retro2003.layer import persons
from retro2003.layer.clubs import rebuild_kits
from retro2003.layer.lists import replay_history
from retro2003.layer.person_lists import achievement_delete
from retro2003.layer.port import lost_contracts
from retro2003.layer.port_history import whole_list_operations, with_operations
from retro2003.layer.records import MULT, port_history_to_fm24
from tests import records as S
from tests.test_creation_first import creation
from tests.test_scotland import record

ROW = """\t\t\t\t<record>
\t\t\t\t\t<integer id="year" value="{}"/>
\t\t\t\t\t<integer id="yror" value="0"/>
\t\t\t\t\t<null id="column_id"/>
\t\t\t\t\t<boolean id="onln" value="false"/>
\t\t\t\t\t<boolean id="ytht" value="false"/>
\t\t\t\t\t<unsigned id="apps" value="0"/>
\t\t\t\t\t<unsigned id="gols" value="0"/>
\t\t\t\t\t<null id="cash"/>
\t\t\t\t\t<null id="divi"/>
\t\t\t\t\t<null id="info"/>
\t\t\t\t\t<integer id="hsfl" value="0"/>
\t\t\t\t</record>
"""
# Claude Bakadal, the shortest of the 32
WHOLE = f"""\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="593591265638647708"/>
\t\t\t<unsigned id="property" value="1349281907"/>
\t\t\t<list id="new_value">
{"".join(ROW.format(y) for y in (1999, 2000, 2001, 2002))}\t\t\t</list>
\t\t\t<integer id="version" value="2640"/>
\t\t\t<integer id="db_random_id" value="828508754"/>
\t\t</record>"""
# Tamer Tuna's, as the build writes it
TITLE_DELETE = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="458144161570990"/>
\t\t\t<unsigned id="property" value="1348559724"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="lsop" value="2"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<record id="team">
\t\t\t\t\t\t<large id="Ttea" value="5588834785155844"/>
\t\t\t\t\t</record>
\t\t\t\t\t<integer id="plac" value="5"/>
\t\t\t\t\t<null id="date"/>
\t\t\t\t\t<integer id="year" value="2008"/>
\t\t\t\t\t<null id="ajob"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t</record>"""


class WholeCareers(unittest.TestCase):
    def test_an_add_and_a_set_per_row(self):
        ops = whole_list_operations(WHOLE)
        self.assertEqual([re.search(r'id="lsop" value="(\d)"', r)[1] for r in ops], ["0", "1"] * 4)

    def test_the_rows_come_back(self):
        skipped = []
        rows = replay_history([port_history_to_fm24(r) for r in whole_list_operations(WHOLE)], skipped)
        years = [int(re.search(r'id="year" value="(\d+)"', str(r))[1]) if 'id="year"' in str(r) else r for r in rows]
        self.assertEqual((len(rows), skipped), (4, []), years)

    def test_the_same_records_at_every_reading(self):
        self.assertEqual(list(with_operations([WHOLE])), list(with_operations([WHOLE])))


class Names(unittest.TestCase):
    def test_the_i_without_a_dot(self):
        for norm in (fm13_db_reader.norm, fm19_match.norm, persons.norm):
            self.assertEqual(norm("Yıldırım"), "yildirim")

    def test_surname_first_in_cm0304(self):
        dob = datetime.date(1973, 5, 3)
        cm = {454828: {"names": ("Çolak", "Bayram", None), "birth": "1973-05-03"}, 1: {"names": ("Çolak", "Bayram", None), "birth": "1974-05-03"}}
        hit = cm0304_history.pairs({3444072746962959784: ("Bayram", "Çolak", None, dob)}, cm, collections.defaultdict(list))
        self.assertEqual(hit[3444072746962959784][0], 454828)

    def test_a_player_of_cm0304_gets_his_names_in_order(self):
        cm = ("Kocabey", "Mustafa", None)
        self.assertEqual(cm0304_reader.names_of("Mustafa Kocabey", cm), ("Mustafa", "Kocabey", None))
        self.assertEqual(cm0304_reader.names_of("Kocabey Mustafa", cm), cm)
        self.assertIsNone(cm0304_reader.names_of("Mustafa Kaya", cm))

    def test_the_pairs_read_by_hand_are_one_to_one(self):
        ids = list(fm08_db_reader.CONFIRMED.values())
        self.assertEqual(len(ids), len(set(ids)))


class NumbersGivenAgain(unittest.TestCase):
    def person(self, uid, full):
        text = '<string id="new_value" value="{}"/>'
        return {uid: {"Pfna": text.format("Hakan"), "Psna": text.format("Şükür"), "Pfln": text.format(full)}}

    def test_full_name_of_the_other_owner(self):
        u = 2000067135 * S.MULT
        self.assertGreaterEqual(2000067135, NUMBERED_AGAIN)
        self.assertEqual(len(silent_check.full_name_of_another(self.person(u, "Liam Hjaltason Johannesen"))), 1)
        self.assertEqual(silent_check.full_name_of_another(self.person(u, "Hakan Şükür")), [])


class ContractAtAnAbsentClub(unittest.TestCase):
    def test_the_club_of_cm0304_instead(self):
        u = 444910080735223190
        port = [creation(u), S.changed(S.CONTRACT, u).replace('value="43204872"', 'value="72001785"')]
        out = lost_contracts(port, collections.Counter())
        self.assertEqual([i for i in (72001785, 130364) if f'value="{i}"' in "".join(out)], [130364])
        self.assertEqual(lost_contracts(out, collections.Counter()), out)


class TitleDeletes(unittest.TestCase):
    def test_of_a_person_the_merge_writes_again(self):
        """Tamer Tuna's, Keçeli's and Taşdemir's: the merge empties the list."""
        self.assertTrue(achievement_delete(TITLE_DELETE))
        self.assertTrue(achievement_delete(TITLE_DELETE.replace('<null id="ajob"/>', '<unsigned id="ajob" value="1"/>')))


class Kits(unittest.TestCase):
    def test_list_cleared_by_the_port_first(self):
        """Ankaraspor's home kit: a clear, then the rows one by one."""
        prop = str(int.from_bytes(b"Tko1", "big"))

        def op(body: str) -> str:
            return record(130355 * MULT, prop, f'<record id="new_value">\n{body}</record>').replace('table_type" value="1"', 'table_type" value="3"')
        old = '<record id="olvl"><integer id="kits" value="1"/><integer id="kit_part" value="1"/></record>'
        kits = int.from_bytes(b"kits", "big")
        out = rebuild_kits("turkey", [op('<integer id="lsop" value="3"/>'), op('<integer id="lsop" value="0"/>'),
                                      op(f'<unsigned id="id" value="{kits}"/><integer id="value" value="27"/><integer id="lsop" value="1"/>{old}')],
                           collections.Counter())
        self.assertEqual(len(out), 2)
        self.assertIn('id="lsop" value="3"', out[0])
        self.assertIn('id="kits" value="27"', out[1])


if __name__ == "__main__":
    unittest.main()
