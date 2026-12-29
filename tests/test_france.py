"""Cases found while France was prepared (2026-12-29)."""
import collections
import json
import re
import unittest
from unittest import mock

from fmretro import db_profile as DB
from fmretro.created_ids import OWN_HIGH_HALF
from retro2003.layer import careers, checks
from retro2003.layer.clubs import extinct_records
from retro2003.layer.duplicates import SAME_PERSON
from retro2003.layer.fields import contract_ends
from retro2003.layer.records import MULT, prop_id
from retro2003.silent_check import refused_after_merge
from tests import records as S


class ClubsNotExtinct(unittest.TestCase):
    """Sète (2008) and Poissy (2041) play the 2003/04 season with squads of 26 and 20; FM24 has them as extinct and the port, whose
    FM23 did not, gives them no record."""

    def test_revived(self):
        stats = collections.Counter()
        records = extinct_records("france", stats)
        clubs = {int(re.search(r'db_unique_id" value="(\d+)"', r)[1]) // MULT for r in records}
        self.assertEqual(clubs, {2008, 2041})
        for r in records:
            self.assertIn(f'property" value="{prop_id("Cext")}"', r)
            self.assertIn('<boolean id="new_value" value="false"/>', r)
            self.assertIn('<boolean id="odvl" value="true"/>', r)

    def test_extinct_as_before(self):
        with open(DB.ref("rosters", "england.json"), encoding="utf-8") as f:
            extinct = json.load(f).get("extinct") or []
        records = extinct_records("england", collections.Counter())
        self.assertEqual(len(records), len(extinct))
        self.assertTrue(all('<boolean id="new_value" value="true"/>' in r and '<boolean id="odvl" value="false"/>' in r for r in records))


class EmptiedContract(unittest.TestCase):
    """Denis Arnaud: the port sets the end of his contract to 1 January 1900, over 30 June 2024."""

    def test_old_value_a_year_later(self):
        emptied = re.sub(r'(<date id="new_value") day="\d+" month="\d+" year="\d+"', r'\1 day="1" month="1" year="1900"', S.CONTRACT_END)
        emptied = re.sub(r'\s*<date id="odvl"[^>]*/>', "", emptied).replace(
            "\n\t\t</record>", '\n\t\t\t<date id="odvl" day="30" month="6" year="2024" time="0"/>\n\t\t</record>')
        self.assertIn('<date id="new_value" day="30" month="6" year="2025"', contract_ends([emptied], collections.Counter())[0])

    def test_others_stay(self):
        end = S.date(3028643434119817, "Pcex", 2025, 6, 30)
        self.assertEqual(contract_ends([end], collections.Counter()), [end])


class CheckedClub(unittest.TestCase):
    """Steven Mouyokolo played for Le Mée in 2003/04 (public sources); FM13 has him at Châteauroux that season, where he came in 2005."""
    MOUYOKOLO, OTHER, LE_MEE, CHATEAUROUX = 34000657, 1, 8162171, 855

    def careers(self, person):
        row = {"year": 2003, "Ttea": self.CHATEAUROUX, "competition": 17, "apps": 0, "goals": 0, "flag": 0}
        out = [S.number(person * MULT, "PCAB", 80), S.changed(S.CONTRACT, person * MULT, old='"Ttea" value="43204872"', new=f'"Ttea" value="{self.LE_MEE}"')]
        with mock.patch.object(careers, "fm13_histories", return_value={person * MULT: [row]}), \
                mock.patch.object(careers, "fm24_club_ids", return_value={self.CHATEAUROUX, self.LE_MEE}):
            return careers.empty_careers("france", out)

    def test_no_other_club_in_that_season(self):
        self.assertEqual(self.careers(self.MOUYOKOLO), [])

    def test_a_player_of_the_port_keeps_it(self):
        self.assertEqual(len(self.careers(self.OTHER)), 1)


class RefusedAfterTheMerge(unittest.TestCase):
    """The two failed changes after France's merge (2026-12-29): the Empty Database deletes both persons, so nothing is left to empty."""
    COURTOIS, STASSIN = 3501607 * MULT, 623 * MULT
    NATION = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="15039287551946279"/>
\t\t\t<unsigned id="property" value="1345482345"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="lsop" value="2"/>
\t\t\t\t<integer id="olvl" value="390"/>
\t\t\t</record>
\t\t\t<integer id="version" value="2773"/>
\t\t\t<integer id="db_random_id" value="757219953"/>
\t\t</record>"""
    EXPIRY = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="2675764626031"/>
\t\t\t<unsigned id="property" value="1348691320"/>
\t\t\t<null id="new_value"/>
\t\t\t<integer id="version" value="2773"/>
\t\t\t<integer id="db_random_id" value="75545530"/>
\t\t\t<date id="odvl" day="30" month="6" year="2022" time="0"/>
\t\t</record>"""

    def left(self, records, gone):
        with mock.patch.object(checks, "empty_db_deleted", return_value=gone):
            return checks.refused_records(records, collections.Counter())

    def test_dropped(self):
        both = [self.NATION, self.EXPIRY]
        left = self.left(both, {self.COURTOIS, self.STASSIN})
        self.assertEqual(left, [mock.ANY])                 # a clear in the place of Courtois's delete
        self.assertIn('id="lsop" value="3"', left[0])
        self.assertEqual({u for u, _ in refused_after_merge(both, {self.COURTOIS, self.STASSIN})}, {self.COURTOIS, self.STASSIN})

    def test_a_person_who_stays_keeps_them(self):
        both = [self.NATION, self.EXPIRY]
        self.assertEqual(self.left(both, set()), both)
        self.assertEqual(refused_after_merge(both, set()), [])

    def test_the_expiry_of_who_has_a_club_stays(self):
        club = S.changed(S.CONTRACT, self.STASSIN)
        self.assertEqual(self.left([club, self.EXPIRY], {self.STASSIN}), [club, self.EXPIRY])


class Rosters(unittest.TestCase):
    def setUp(self):
        with open(DB.ref("rosters", "france.json"), encoding="utf-8") as f:
            self.roster = json.load(f)

    def test_contracts_go_to_clubs_of_the_season(self):
        """Éric Allibert was left at the old ASOA Valence, extinct in FM24."""
        playing = {c for clubs in self.roster["target"].values() for c in clubs}
        for old, new in self.roster["contract_successor"].items():
            self.assertNotIn(int(old), playing)
            self.assertIn(new, playing)

    def test_no_club_in_two_divisions(self):
        clubs = [c for clubs in self.roster["target"].values() for c in clubs]
        self.assertEqual(len(clubs), len(set(clubs)))


class ChangedPersons(unittest.TestCase):
    def test_low_half_stays(self):
        """Every DBID that names Ahmed Kantari, Rodolphe Guimard or Frédéric Sebag is the low half."""
        self.assertTrue(all(old & 0xFFFFFFFF == new & 0xFFFFFFFF for old, new in OWN_HIGH_HALF.items()))
        self.assertEqual(len({new >> 32 for new in OWN_HIGH_HALF.values()}), len(OWN_HIGH_HALF))

    def test_kept_person_is_not_dropped(self):
        self.assertFalse(set(SAME_PERSON) & set(SAME_PERSON.values()))


if __name__ == "__main__":
    unittest.main()
