"""Cases of Ukraine (2027-01-01): a club of the Crimea, which is a nation of its own in FM24."""
import collections
import json
import unittest
from unittest import mock

from fmretro import db_profile as DB
from retro2003 import silent_check, young_reader
from retro2003.layer import refused_edits, staff_jobs
from tests import records as S

TAVRIYA, SPARTAK, SHAKHTAR, CRIMEA = 1896, 1529, 1895, 215446


class ClubOfTheCrimea(unittest.TestCase):
    """Tavriya Simferopol plays in the country's first division of 2003/04; FM24 has it in another nation (215446)."""

    def test_own_club_is_not_foreign(self):
        squads = {TAVRIYA: 26, SPARTAK: 26, SHAKHTAR: 26}
        nations = {str(TAVRIYA): CRIMEA, str(SPARTAK): 791, str(SHAKHTAR): 800}
        with S.SourceFolder({"save_club_nations.json": nations}):
            self.assertEqual(silent_check.foreign_squads("ukraine", squads), {SPARTAK: 26})
            self.assertEqual(silent_check.foreign_squads("russia", {TAVRIYA: 26}), {TAVRIYA: 26})


class NationOfAYoungPlayer(unittest.TestCase):
    """Igor Armaș, Moldovan (783), at Zimbru: every player of a list was written with the nation of the file."""

    def test_the_list_decides(self):
        self.assertEqual(young_reader.nation_of({"nation": "783"}, {"nation": 783}, 800), (783, False))
        self.assertEqual(young_reader.nation_of({"nation": ""}, {"nation": 800}, 800), (800, False))

    def test_another_nation_is_told(self):
        self.assertEqual(young_reader.nation_of({}, {"nation": 783}, 800), (800, True))


def record(table: int, uid: int, prop: str, lines: str) -> str:
    """One record of the port's form."""
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="{table}"/>\n\t\t\t<large id="db_unique_id" value="{uid * S.MULT}"/>\n'
            f'\t\t\t<unsigned id="property" value="{S.fourcc(prop)}"/>\n\t\t\t{lines}\n\t\t</record>')


class JobsOfStaff(unittest.TestCase):
    """The port leaves out the job of a manager FM23 already had as one, and the club of Dynamo's Mykhaylychenko."""
    KVARTSYANYI, MYKHAYLYCHENKO, SLOBODIAN, VOLYN, DYNAMO = 5312300, 2018833, 5312484, 1901, 1885

    def person(self, uid, surname, *more):
        return [record(1, uid, "Ptyp", '<integer id="new_value" value="1"/>'), record(1, uid, "Psna", f'<string id="new_value" value="{surname}"/>'), *more]

    def complete(self, out, cm=None):
        cm = cm or {self.MYKHAYLYCHENKO: {"Psna": "Mikhailichenko", "club": self.DYNAMO}}
        port = {str(self.KVARTSYANYI): {"contract": {"job": 5}}, str(self.SLOBODIAN): {"contract": {"job": 0}}}
        with S.SourceFolder({"ukraine_fm23_persons.json": port}), mock.patch.object(staff_jobs, "_cm_staff", lambda: cm), \
                mock.patch.object(staff_jobs, "installed_clubs", lambda: {self.DYNAMO, self.VOLYN}):
            return staff_jobs.complete_jobs("ukraine", out, collections.Counter())

    def contract(self, uid, club):
        return record(1, uid, "Pcti", f'<record id="new_value">\n\t\t\t\t<integer id="Ttea" value="{club}"/>\n\t\t\t</record>')

    def test_manager_and_president(self):
        for uid, job in ((self.KVARTSYANYI, 5), (self.SLOBODIAN, 1)):
            out = self.complete(self.person(uid, "x", self.contract(uid, self.VOLYN)))
            self.assertEqual(len(out), 4)
            self.assertIn(f'property" value="{S.fourcc("PCJO")}"', out[3])
            self.assertIn(f'id="new_value" value="{job}"', out[3])

    def test_job_without_a_club(self):
        job = record(1, self.MYKHAYLYCHENKO, "PCJO", '<integer id="new_value" value="5"/>')
        signed = record(1, self.MYKHAYLYCHENKO, "Pcsd", '<null id="new_value"/>')
        out = self.complete(self.person(self.MYKHAYLYCHENKO, "Mikhailichenko", job, signed))
        self.assertEqual(staff_jobs.half_jobs(out), ({}, {}))
        self.assertIn(f'value="{S.fourcc("Pcti")}"', out[2])
        self.assertEqual(out[3], job)
        self.assertEqual(len(out), 4)
        nobody = self.complete(self.person(self.MYKHAYLYCHENKO, "Mikhailichenko", job, signed), {1: {}})
        self.assertEqual(len(nobody), 2)
        free = record(1, self.MYKHAYLYCHENKO, "Pcti", '<null id="new_value"/>')
        self.assertIn(free, self.complete(self.person(self.MYKHAYLYCHENKO, "x", free, job), {1: {}}))


class ChangesOutOfOrder(unittest.TestCase):
    def test_days_before_the_clear(self):
        """Denys Boiko: a row delete, then the clear."""
        delete, clear = (record(1, 5328341, "Pdcn", f'<record id="new_value"><integer id="lsop" value="{op}"/></record>') for op in (2, 3))
        self.assertEqual(refused_edits.in_an_order_the_editor_takes([delete, clear], collections.Counter()), [clear])
        self.assertEqual(refused_edits.in_an_order_the_editor_takes([clear, delete], collections.Counter()), [clear, delete])

    def test_one_balance(self):
        """Metalurh Donetsk (130869), refused; 130495 of Russia, two balances too, passed and stays."""
        def balance(club, new, old):
            return record(3, club, "Ccba", f'<integer id="new_value" value="{new}"/><integer id="odvl" value="{old}"/>')

        def back(club):
            return record(3, club, "Cext", '<boolean id="new_value" value="false"/>')
        club = [balance(130869, 15541706, 7770853), balance(130869, 34968839, 15541706), back(130869)]
        self.assertEqual(refused_edits.in_an_order_the_editor_takes(club, collections.Counter()), [back(130869), balance(130869, 34968839, 7770853)])
        passed = [balance(130495, 100000, -3142000), balance(130495, 800000, 100000), back(130495)]
        self.assertEqual(refused_edits.in_an_order_the_editor_takes(passed, collections.Counter()), passed)


class ExtinctAfterDivision(unittest.TestCase):
    def test_metalurh_zaporizhzhia(self):
        """Back, in the division, extinct, back again: the division has to come after the mark."""
        back, mark = (record(3, 1890, "Cext", f'<boolean id="new_value" value="{v}"/>') for v in ("false", "true"))
        division = record(3, 1890, "Cdvi", '<record id="new_value"><integer id="competition" value="5314301"/></record>')
        self.assertEqual(silent_check.marked_after_division([back, division, mark, back], {1890}), [1890])
        self.assertEqual(silent_check.marked_after_division([mark, back, division], {1890}), [])
        self.assertEqual(silent_check.marked_after_division([back, division, mark], {1895}), [])


class Divisions(unittest.TestCase):
    def test_no_club_twice(self):
        with open(DB.ref("rosters", "ukraine.json"), encoding="utf-8") as f:
            divisions = json.load(f)["target"]
        clubs = [c for division in divisions.values() for c in division]
        self.assertEqual(len(clubs), len(set(clubs)))
        self.assertEqual([len(d) for d in divisions.values()], [16, 10, 10, 15])


if __name__ == "__main__":
    unittest.main()
