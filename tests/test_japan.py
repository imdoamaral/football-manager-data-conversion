"""Cases of Japan (2027-01-01)."""
import collections
import json
import unittest
from unittest import mock

from extras.player_balancing import balance
from fmretro import db_profile as DB
from fmretro.created_ids import OWN_HIGH_HALF
from fmretro.nations import COMP_NATION
from retro2003 import attributes, cm0304_history, silent_check
from retro2003.layer import port
from retro2003.layer.fields import missing_ability
from tests import records as S

AKITA, MYOJIN, MATSUDA, YOSHIDA = 2490388444349103236, 1791626690110848135, 249157102070299773, 249157102070310487


def ability(uid: int, prop: str, value: int) -> str:
    """A CA / PA record in the port's form (Myojin's)."""
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n'
            f'\t\t\t<unsigned id="property" value="{S.fourcc(prop)}"/>\n\t\t\t<integer id="new_value" value="{value}"/>\n'
            '\t\t\t<integer id="version" value="2773"/>\n\t\t\t<integer id="db_random_id" value="965139417"/>\n'
            '\t\t\t<integer id="odvl" value="0"/>\n\t\t</record>')


class Divisions(unittest.TestCase):
    """FM24 has more places than the season: 18 / 22 / 20 against 16 / 12 and no J3."""
    def setUp(self):
        with open(DB.ref("rosters", "japan.json"), encoding="utf-8") as f:
            self.roster = json.load(f)
        self.target = {int(d): set(clubs) for d, clubs in self.roster["target"].items()}

    def test_places_of_fm24(self):
        self.assertEqual({d: len(c) for d, c in self.target.items()}, {102428: 18, 115424: 22, 791180: 20})
        self.assertEqual(len(set.union(*self.target.values())), 60)
        self.assertFalse(set.union(*self.target.values()) & set(self.roster["dropped"]))

    def test_relegated_of_2002_complete_the_first(self):
        """Sanfrecce Hiroshima (1193) and Consadole Sapporo (107285)."""
        self.assertLessEqual({1193, 107285}, self.target[102428])

    def test_two_clubs_before_the_merger(self):
        """YKK and ALO's Hokuriku became Kataller Toyama (107342) in 2008: each plays 2003 under its own id."""
        self.assertIn(776285, self.target[115424])
        self.assertIn(775185, self.target[791180])
        self.assertIn(107342, self.roster["dropped"])

    def test_old_ids_lead_to_a_club_of_the_divisions(self):
        for old, new in self.roster["contract_successor"].items():
            self.assertTrue(any(new in clubs for clubs in self.target.values()), (old, new))

    def test_calendar_year(self):
        self.assertTrue(self.roster["next_division"])
        self.assertEqual({COMP_NATION[d] for d in self.target}, {"japan"})


class MissingAbility(unittest.TestCase):
    def test_only_what_the_port_lacks(self):
        """Myojin has a CA (150) and no PA, Akita a PA (143) and no CA; the game would draw the other."""
        out, stats = missing_ability([ability(MYOJIN, "PCAB", 150), ability(AKITA, "PPAB", 143)], collections.Counter()), collections.Counter()
        self.assertEqual(out[2:] and sorted((r.split('db_unique_id" value="')[1].split('"')[0], r.split('new_value" value="')[1].split('"')[0]) for r in out[2:]),
                         [(str(MYOJIN), "150"), (str(AKITA), "132")])
        self.assertEqual(missing_ability(out, stats), out)

    def test_other_files_untouched(self):
        self.assertEqual(len(missing_ability([ability(MATSUDA, "PCAB", 69)], collections.Counter())), 1)


class Matsuda(unittest.TestCase):
    def test_the_rule_does_not_follow_a_typing_error(self):
        """The port gives Daisuke Matsuda CA 69 and PA 187 (CM 03/04: 69 / 96); the rule of young players made the CA 162."""
        self.assertEqual(balance.DECIDED[MATSUDA][:2], (69, 96))

    def test_myojin(self):
        """The port has his PA of 150 as the CA; CM 03/04: 130 / 150."""
        self.assertEqual(balance.DECIDED[MYOJIN][:2], (130, 150))

    def test_own_high_half(self):
        """The port made Maya Yoshida from a copy of Matsuda: with one high half the merge keeps one of them."""
        self.assertEqual(MATSUDA >> 32, YOSHIDA >> 32)
        self.assertNotEqual(OWN_HIGH_HALF[YOSHIDA] >> 32, MATSUDA >> 32)
        self.assertEqual(OWN_HIGH_HALF[YOSHIDA] & 0xFFFFFFFF, YOSHIDA & 0xFFFFFFFF)


class NamesWrittenInTwoWays(unittest.TestCase):
    def test_confirmed(self):
        """Homma / Honma, Okubo / Ohkubo: same birth date and club in CM 03/04."""
        self.assertEqual([cm0304_history.CONFIRMED[u] for u in (13064055479238205, 2061214859498519725)], [775134, 776462])

    def test_same_man_born_in_another_year(self):
        """Emerson of Urawa (1981 in CM 03/04, 1978 here), Keita Isozaki (1980 / 1976) and Tatsuya Tsuruta: same name, club and CA."""
        self.assertEqual([cm0304_history.CONFIRMED[u] for u in (144794765486620100, 2257745806979923672, 292320075991121310)], [3300986, 7100050, 776448])


class DroppedPlayers(unittest.TestCase):
    """Choi Yong-Soo and Hiroaki Morishima: in the port without a creation record, so the build drops them."""
    CHOI, OTHER = 517759254340992134, 4049604840105876736

    @staticmethod
    def person(day: str, club: int, first: str = "", last: str = "") -> dict[str, str]:
        return {"Pdob": f'<date id="new_value" {day} time="0"/>', "PCAB": '<integer id="new_value" value="140"/>',
                "Pcti": f'<record id="new_value"><integer id="Ttea" value="{club}"/></record>',
                "Pfna": f'<string id="new_value" value="{first}"/>', "Psna": f'<string id="new_value" value="{last}"/>'}

    def test_nobody_can_be_him(self):
        source = {self.CHOI: self.person('day="10" month="9" year="1993"', 1187)}
        there = {self.OTHER: self.person('day="13" month="9" year="1994"', 107303, "Edi Carlos", "Dias Marcal")}
        self.assertEqual(silent_check.dropped_players(source, there), [(self.CHOI, "", "1187", "140")])

    def test_the_copy_of_honda_is_not_read(self):
        """With its records the added Morishima (2010128) was merged into it and dropped with it."""
        self.assertIn(2170559469814709369, port.REPLACED_COPIES)

    def test_the_refused_properties_are_not_read(self):
        """Names, skin and pictures of Morishima in the copies made from him: 64 refused changes in the first import."""
        record = '<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="2073424626887326842"/>\n\t\t\t<unsigned id="property" value="%s"/>'
        with mock.patch.object(port, "with_operations", lambda rows: rows), mock.patch.object(port, "unnamed_history_operations", lambda path: ()), \
                mock.patch.object(port.H, "records", lambda path: [record % port.prop_id(k) for k in ("PAfn", "PAna", "Pske", "port", "Pfna")]):
            left = list(port.port_file("japan.xml"))
        self.assertEqual(left, [record % port.prop_id("Pfna")])

    def test_a_loan_the_port_ends_a_year_early(self):
        """Tulio at Mito: to January 2003 in the port (2022 there), to January 2004 in the file; Shingo Suzuki's, without a source, stays."""
        for uid, year in ((3677862582895148853, 2023), (163606421595389515, 2022)):
            record = (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n\t\t\t<unsigned id="property" '
                      f'value="{port.prop_id("PLed")}"/>\n\t\t\t<date id="new_value" day="11" month="1" year="2022" time="0"/>\n\t\t\t<date id="odvl" day="31" month="5" year="2021" time="0"/>')
            self.assertIn(f'day="11" month="1" year="{year}"', port.loan_of_the_season(record))
            self.assertIn('day="31" month="5" year="2021"', port.loan_of_the_season(record))

    def test_a_loan_ended_before_the_game(self):
        loan = {"PLcl": '<record id="new_value"><integer id="Ttea" value="107289"/>', "PLed": '<date id="new_value" day="11" month="1" year="2023" time="0"/>'}
        self.assertEqual(silent_check.ended_loan(loan), (107289, "11/1/2023"))
        self.assertIsNone(silent_check.ended_loan({**loan, "PLed": loan["PLed"].replace("2023", "2024")}))

    def test_a_player_among_those_of_another_club(self):
        """Inamoto is on loan at Fulham (654): no error. One of Urawa's alone in the team of Kashima's: one."""
        file = {1: (1186, 654), 2: (1189, None), 3: (1189, None), 4: (1196, None)}
        self.assertEqual(silent_check.clubs_of_the_game(file, {1: 472, 2: 9, 3: 9, 4: 9}), {4: (9, 1189)})

    def test_he_is_there_under_another_id(self):
        source = {self.CHOI: self.person('day="10" month="9" year="1993"', 1187)}
        there = {106839 * (2 ** 32 + 1): self.person('day="10" month="9" year="1993"', 1187, "Yong-Soo", "Choi")}
        self.assertEqual(silent_check.dropped_players(source, there), [])


class FewAttributes(unittest.TestCase):
    def test_only_the_countries_asked_for(self):
        """Completed by CM 03/04 in Japan (user, 2027-01-01) and Israel (2027-01-02) only."""
        self.assertEqual(set(attributes.FROM_CM0304), {"japan", "israel"})


if __name__ == "__main__":
    unittest.main()
