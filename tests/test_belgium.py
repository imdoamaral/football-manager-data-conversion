"""Cases of Belgium (2026-12-31): Gilbert Bodart (1742), coach of Oostende, whom no save names; the refused changes of the first import."""
import collections
import unittest

from retro2003 import fm08_names, silent_check
from retro2003.layer.records import prop_id
from retro2003.layer.refused_edits import without_refused
from tests import records as S
from tests.test_kits import edit

BODART, OOSTENDE = 1742, 233


class CoachWithoutAName(unittest.TestCase):
    def at_oostende(self, uid):
        return {"Pcti": S.changed(S.CONTRACT, uid, old="43204872", new=str(OOSTENDE))}

    def test_seen_by_the_check(self):
        coach, player = BODART * S.MULT, 34317922574396408
        persons = {coach: self.at_oostende(coach), player: {**self.at_oostende(player), "PCAB": S.number(player, "PCAB", 120)}}
        self.assertEqual(silent_check.nameless_staff(persons, {}), [coach])
        self.assertEqual(silent_check.nameless_staff(persons, {coach}), [])

    def test_base_persons_of_the_file_only(self):
        self.assertEqual(fm08_names.base_ids({BODART * S.MULT: {}, 2198323873669496231: {}}), {BODART})


class RefusedEdits(unittest.TestCase):
    """The five changes the editor refused: La Louvière's kit and Sint-Truidense's objectives."""
    GREEN, NUMBER = (0, 128, 48), -13598720
    OBJECTIVE = (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="3"/>\n\t\t\t<large id="db_unique_id" value="1194000908566"/>\n'
                 f'\t\t\t<unsigned id="property" value="{prop_id("CAmb")}"/>\n\t\t\t<record id="new_value">\n\t\t\t\t<unsigned id="id" value="1853322860"/>\n'
                 '\t\t\t\t<integer id="lsop" value="2"/>\n\t\t\t\t<record id="olvl">\n\t\t\t\t\t<unsigned id="type" value="101"/>\n'
                 '\t\t\t\t\t<integer id="level" value="8"/>\n\t\t\t\t</record>\n\t\t\t</record>\n\t\t</record>')

    def left(self, *records):
        return without_refused(records, collections.Counter())

    def test_kit(self):
        change = edit("ksbg", self.NUMBER, (0, 0, 0))
        self.assertEqual(self.left(edit("ksbg", self.NUMBER, self.GREEN), change), [change])

    def test_objectives(self):
        new = self.OBJECTIVE.replace('"lsop" value="2"', '"lsop" value="1"')            # as Beveren's, which the editor takes
        self.assertEqual(self.left(self.OBJECTIVE, new, self.OBJECTIVE), [new])


if __name__ == "__main__":
    unittest.main()
