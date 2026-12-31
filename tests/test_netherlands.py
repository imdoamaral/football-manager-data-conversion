"""Cases of the Netherlands (2026-12-31): a base person the port leaves without a contract, a list that names a deleted person."""
import collections
import json
import unittest
from unittest import mock

from retro2003 import silent_check
from retro2003.layer.port import lost_contracts
from retro2003.layer import favourite_clubs
from retro2003.layer.records import port_pnrs_to_fm24, prop_id
from retro2003.layer.references import lists_of_deleted
from tests import records as S
from tests.test_creation_first import creation
from tests.test_joined_type import record

VAN_GALEN, JURGEN, CHEDRIC = 10152 * S.MULT, 805074703674411342, 856032 * S.MULT
CLARENCE, ANDY = 11946 * S.MULT, 2003912 * S.MULT


def row(uid: int) -> str:
    """An empty row added to the favourite persons, as the port writes it."""
    return record(uid, prop_id("Pfvp"), 0).replace('<integer id="new_value" value="0"/>',
                                                   '<record id="new_value">\n\t\t\t\t<integer id="lsop" value="0"/>\n\t\t\t</record>')


def favourite(uid: int, person: int, before: int | None = None) -> str:
    """The row's person set, from an empty row or from the person it had."""
    old = f'<large id="Pers" value="{before}"/>' if before else '<null id="pers"/>'
    return record(uid, prop_id("Pfvp"), 0).replace(
        '<integer id="new_value" value="0"/>', f'<record id="new_value">\n\t\t\t\t<record id="value">\n\t\t\t\t\t<large id="Pers" value="{person}"/>'
        f'\n\t\t\t\t</record>\n\t\t\t\t<integer id="lsop" value="1"/>\n\t\t\t\t<record id="olvl">{old}</record>\n\t\t\t</record>')


def deleted(uid: int) -> str:
    return record(uid, prop_id("DELE"), 1)


class ContractOfABasePerson(unittest.TestCase):
    def test_written_before_his_first_record_once(self):
        ability = record(VAN_GALEN, prop_id("PCAB"), 135)
        out = lost_contracts([ability, ability], collections.Counter())
        self.assertEqual(len(out), 5)
        self.assertEqual(out[3:], [ability, ability])
        self.assertIn('<integer id="DBID" value="991"/>', out[0])
        self.assertIn('day="30" month="6" year="2024"', out[2])
        self.assertEqual(lost_contracts(out, collections.Counter()), out)


class ListNamingADeletedPerson(unittest.TestCase):
    def left(self, *rows):
        records = [creation(JURGEN), *rows, deleted(CHEDRIC)]
        return lists_of_deleted(records, collections.Counter())[1:-1]

    def test_only_the_row_of_the_deleted_one_goes(self):
        """The list of Kevin Dawson (England), with his brother Andy named by a <large>."""
        andy = [row(JURGEN), favourite(JURGEN, ANDY)]
        self.assertEqual(self.left(row(JURGEN), favourite(JURGEN, CHEDRIC), *andy), andy)

    def test_a_row_that_changes_its_person(self):
        clarence = [row(JURGEN), favourite(JURGEN, JURGEN), favourite(JURGEN, CLARENCE, JURGEN)]
        self.assertEqual(self.left(row(JURGEN), favourite(JURGEN, CHEDRIC), *clarence), clarence)

    def test_a_person_the_merge_does_not_have_goes_too(self):
        clarence = favourite(JURGEN, CLARENCE).replace(f'<large id="Pers" value="{CLARENCE}"/>', '<integer id="Pers" value="11946"/>')
        self.assertEqual(self.left(row(JURGEN), favourite(JURGEN, CHEDRIC), row(JURGEN), clarence), [])

    def test_a_list_not_followed_goes_whole(self):
        self.assertEqual(self.left(favourite(JURGEN, CLARENCE, ANDY), favourite(JURGEN, CHEDRIC)), [])

    def test_a_list_of_living_persons_stays(self):
        records = [creation(JURGEN), row(JURGEN), favourite(JURGEN, CHEDRIC)]
        self.assertEqual(lists_of_deleted(records, collections.Counter()), records)


class ReserveTeam(unittest.TestCase):
    def test_waterreus(self):
        roster = {"b_team_division": {"1028": {"team": 37044806, "fm24": "30", "target": None}}}
        at_jong_psv, at_psv = (S.changed(S.CONTRACT, 286348289124908477, old="43204872", new=c) for c in ("37044806", "1028"))
        self.assertEqual(silent_check.at_reserve_teams([at_psv, at_jong_psv], roster), {286348289124908477: 37044806})
        self.assertEqual(silent_check.at_reserve_teams([at_jong_psv, at_psv], roster), {})


class BlankSecondNation(unittest.TestCase):
    """Kofi Mensah: the port adds two second nations, sets Ghana in one and deletes the blank one."""
    MENSAH = 241315084577971668

    def operation(self, op, value=""):
        return record(self.MENSAH, prop_id("PNRs"), 0).replace(
            '<integer id="new_value" value="0"/>', f'<record id="new_value">\n{value}\t\t\t\t<integer id="lsop" value="{op}"/>\n\t\t\t\t<record id="olvl">\n'
            '\t\t\t\t\t<unsigned id="id" value="1869379180"/>\n\t\t\t\t\t<integer id="info" value="0"/>\n\t\t\t\t\t<null id="nation"/>\n\t\t\t\t</record>\n\t\t\t</record>')

    def test_the_delete_names_the_row_as_fm24_has_it(self):
        gone = port_pnrs_to_fm24(self.operation(2), collections.Counter())
        self.assertIn('<integer id="ntin" value="80"/>', gone)
        self.assertEqual(silent_check.blank_second_nation_deletes([gone]), [])
        self.assertEqual(silent_check.blank_second_nation_deletes([gone.replace('value="80"', 'value="0"')]), [self.MENSAH])


class ClubsOfTheMostRecentGame(unittest.TestCase):
    """Ibrahimović retired in 2023: FM24's database lacks him, FM23 has Milan and Malmö."""

    def test_fm23_only_for_whom_fm24_lacks(self):
        ibrahimovic, sneijder = {"clubs": [{"list": "Pfvc", "club": 1099, "leve": 80, "rrea": 2}]}, {"clubs": []}
        fm23 = {"142173": ibrahimovic, "7": ibrahimovic}
        with S.SourceFolder({"fm23_clubs.json": json.dumps(fm23)}), mock.patch.object(favourite_clubs, "games", return_value=[("FM24", {"7": sneijder})]):
            self.assertEqual(favourite_clubs.most_recent("netherlands"), {"142173": ibrahimovic, "7": sneijder})


if __name__ == "__main__":
    unittest.main()
