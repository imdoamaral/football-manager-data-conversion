"""Cases found while Sweden was prepared (2026-12-29)."""
import collections
import os
import re
import struct
import unittest

from fmretro.readers import cm0304
from retro2003 import silent_check as Q
from retro2003.cm0304_find import Finder
from retro2003.fm24_club_links import linked_clubs
from retro2003.layer.duplicates import SAME_PERSON, merge_port_duplicates
from retro2003.layer.person_lists import trained_at_known_clubs
from retro2003.layer.records import port_pnrs_to_fm24
from retro2003.layer.second_nations import without_repeated_blank_sets
from tests import records as S
from tests.records import MULT, number


class PlayersThePortHasTwice(unittest.TestCase):
    BASE, COPY = 107 * MULT, 294766420730101138         # Alexander Östlund, Hammarby

    def test_the_named_copy_stays(self):
        """The base id has no name: only what the copy lacks moves to him, his CA (138 against 131) does not."""
        out = merge_port_duplicates([
            number(self.BASE, "PCAB", 138),
            number(self.BASE, "PWRP", 5),
            number(self.COPY, "PPAB", 137),
            number(self.COPY, "PCAB", 131)], collections.Counter())
        self.assertEqual({int(re.search(r'db_unique_id" value="(\d+)"', r)[1]) for r in out}, {self.COPY})
        self.assertEqual(len(out), 3)
        self.assertFalse(any('value="138"' in r for r in out))

    def test_the_base_id_stays_where_fm24_has_the_person(self):
        self.assertEqual(SAME_PERSON[797543323988705247], 614787)      # Robert Karlsson, today Vilahamn

    def test_nobody_kept_is_dropped(self):
        self.assertFalse(set(SAME_PERSON) & set(SAME_PERSON.values()))


class TrainedAtAClubFm24Lacks(unittest.TestCase):
    ABSENT, FROLUNDA = 93082517, 1840

    def test_the_next_club_starts_from_the_empty_row(self):
        """Filip Apelstav: the change to Västra Frölunda failed in the import, as the club before it is not in FM24."""
        add, absent, known = S.TRAINED_AT
        out = trained_at_known_clubs([add, absent, known], {self.FROLUNDA}, collections.Counter())
        self.assertEqual(out[0], add)
        self.assertEqual(len(out), 2)
        self.assertIn('<null id="club"/>', out[1])
        self.assertIn(f'value="{self.FROLUNDA}"', out[1])
        self.assertNotIn(str(self.ABSENT * MULT), out[1])

    def test_a_row_with_the_absent_club_alone_goes(self):
        self.assertEqual(trained_at_known_clubs(list(S.TRAINED_AT[:2]), {self.FROLUNDA}, collections.Counter()), [])

    def test_known_clubs_stay(self):
        rows = list(S.TRAINED_AT)
        self.assertEqual(trained_at_known_clubs(rows, {self.ABSENT, self.FROLUNDA}, collections.Counter()), rows)

    def test_the_check_names_the_club(self):
        self.assertEqual(Q.trained_at_absent_clubs(S.TRAINED_AT, {self.FROLUNDA}), {10508 * MULT: {self.ABSENT}})


class PersonsTheMergeRenumbered(unittest.TestCase):
    def test_found_by_the_high_half(self):
        """Kim Källström, 4300331 in the file, has another low half in the merged game; a half two persons share says nothing."""
        kallstrom, wendt, two = 4300331 * MULT, 8105594 * MULT, 5 * MULT
        saved = {(4300331 << 32) + 2002042001: (0, 1), wendt: (1, 2), (5 << 32) + 7: (2, 3), (5 << 32) + 8: (3, 4)}
        found = Q.under_file_ids(saved, {kallstrom, wendt, two})
        self.assertEqual({u: found.get(u) for u in (kallstrom, wendt, two)}, {kallstrom: (0, 1), wendt: (1, 2), two: None})


class SecondNationChangedOnTheSameRow(unittest.TestCase):
    ALLYN = 2780361134198660178

    def test_blank_row_is_set_once(self):
        """Michael Allyn: one row, Estonia, emptied, then another nation. The set after an added row stays."""
        nation = S.changed(S.SECOND_NATION, self.ALLYN)
        add = S.re.sub(r'\t{4}<record id="(value|olvl)">.*?\n\t{4}</record>\n', "", nation, flags=S.re.S).replace('lsop" value="1"', 'lsop" value="0"')
        stats = collections.Counter()
        first, second = port_pnrs_to_fm24(nation, stats), port_pnrs_to_fm24(nation, stats)      # each holds two records
        self.assertEqual(without_repeated_blank_sets([add, first, second], stats), [add, first, second.split("\n\t\t<record>", 1)[1].join(["\t\t<record>", ""])])
        self.assertEqual(without_repeated_blank_sets([add, first, add, second], stats), [add, first, add, second])
        self.assertEqual(without_repeated_blank_sets([first, second], stats), [first, second])

    def test_nation_on_a_row_the_port_writes_with_80(self):
        """653773013196783537: the port sets "no nation" on the row of 80, then his nation, still with 80. The nation stays."""
        nation = S.changed(S.SECOND_NATION, self.ALLYN)
        add = S.re.sub(r'\t{4}<record id="(value|olvl)">.*?\n\t{4}</record>\n', "", nation, flags=S.re.S).replace('lsop" value="1"', 'lsop" value="0"')
        blank = port_pnrs_to_fm24(nation, collections.Counter()).split("\n\t\t<record>")[0]
        with_80 = nation.replace('"info" value="0"', '"ntin" value="80"')
        self.assertIn("Nnat", with_80)
        self.assertEqual(without_repeated_blank_sets([add, blank, with_80], collections.Counter()), [add, blank, with_80])


class ClubNoLongerExtinct(unittest.TestCase):
    def test_no_alarm_where_fm24_has_no_link(self):
        edits = [S.NOT_EXTINCT, S.AFFILIATION_EDITED]
        self.assertEqual(Q.affiliations_without_mark(edits, {4212268}), {})
        self.assertEqual(Q.affiliations_without_mark(edits, {2533}), {4212268 * MULT: 1})

    def test_both_sides_of_a_link(self):
        table = b"\0" * 12 + struct.pack("<IBII", 7, 1, 0, 9).ljust(47, b"\0")
        self.assertEqual(linked_clubs(table, {7: 1780, 9: 620906, 11: 2533}), {1780, 620906})


class IdThePortGaveToSomebodyElse(unittest.TestCase):
    def test_the_player_is_not_proposed(self):
        """1100322 is Ghassan Heamed in CM 03/04 and Ken Fagerberg in the port: adding the first would delete the second."""
        fagerberg = ("sweden", 1100322 * MULT, ("Ken", "Fagerberg", None), {"1989-01-09"}, {1843})
        heamed = {"names": ("Ghassan", "Heamed", None), "birth": "1971-12-18"}
        self.assertEqual([(sure, person[1]) for sure, _, person in Finder([fagerberg]).same(1100322, heamed, 2150)], [(False, 1100322 * MULT)])


@unittest.skipUnless(os.path.exists(os.path.join(cm0304.SOURCE, "people_db.dat")), "CM 03/04 is not here")
class PersonByIdInCm0304(unittest.TestCase):
    def test_an_id_that_is_also_a_value(self):
        """10000 is Jonas Lindstrand; the same bytes stand inside Sandy Martens' record (0)."""
        p, names = cm0304.load("people_db.dat"), cm0304.name_tables(cm0304.load("server_db.dat"))
        at = cm0304.persons_at(p, names)
        self.assertEqual(cm0304.decode(p, *at[10000], names, cm0304.TABLES)["names"][:2], ("Jonas", "Lindstrand"))


if __name__ == "__main__":
    unittest.main()
