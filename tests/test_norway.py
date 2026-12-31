"""Cases of Norway (2026-12-31): a contract the port empties whose old end is in the year before, a birth year typed wrong."""
import collections
import re
import unittest
from unittest import mock

from retro2003 import silent_check
from retro2003.cm0304_find import later_owner
from retro2003.layer import checks
from retro2003.layer.fields import contract_ends
from tests import records as S

ROVDE, STEEN, SEMB = 262186532048435523, 3379385621660990587, 115929 * (2 ** 32 + 1)


def emptied(day: int, month: int, year: int) -> str:
    """The end of Marius Røvde's contract as the port writes it: 1 January 1900 over the old date."""
    record = re.sub(r'\s*<date id="odvl"[^>]*/>', "", S.date(ROVDE, "Pcex", 1900, 1, 1))
    return record.replace("\n\t\t</record>", f'\n\t\t\t<date id="odvl" day="{day}" month="{month}" year="{year}" time="0"/>\n\t\t</record>')


class EmptiedContract(unittest.TestCase):
    def test_old_end_still_valid_a_year_later(self):
        self.assertIn('<date id="new_value" day="31" month="12" year="2023"', contract_ends([emptied(31, 12, 2022)], collections.Counter())[0])

    def test_old_end_too_early_stays(self):
        self.assertEqual(contract_ends([emptied(30, 6, 2022)], collections.Counter()), [emptied(30, 6, 2022)])


class ImpossibleBirth(unittest.TestCase):
    def test_steen(self):
        self.assertEqual(silent_check.impossible_birth({"Pdob": S.date(STEEN, "Pdob", 1900, 1, 2)}), 1900)
        self.assertIsNone(silent_check.impossible_birth({"Pdob": S.date(STEEN, "Pdob", 1997, 7, 2)}))
        self.assertIsNone(silent_check.impossible_birth({}))


class NationalTeamDate(unittest.TestCase):
    """Nils Johan Semb, coach of Norway: FM24's id, deleted by the Empty Database and created again by the file; the change failed in the editor."""
    EMPTIED = re.sub(r'<date id="new_value"[^>]*/>', '<null id="new_value"/>', S.date(SEMB, "Pnjd", 2022, 7, 1))

    def left(self, gone):
        with mock.patch.object(checks, "empty_db_deleted", return_value=gone):
            return checks.refused_records([self.EMPTIED], collections.Counter())

    def test_dropped(self):
        self.assertEqual(self.left({SEMB}), [])
        self.assertEqual(silent_check.refused_after_merge([self.EMPTIED], {SEMB}), [(SEMB, "national-team signing date")])

    def test_a_person_who_stays_keeps_it(self):
        self.assertEqual(self.left(set()), [self.EMPTIED])


class IdOfAnotherInALaterGame(unittest.TestCase):
    """13781 is Pål-Erik Ytreeide in CM 03/04 and Mats Solheim from FM 2008 on: FM24's data of Solheim would come to him."""
    SOLHEIM = {"Pfna": "Mats", "Psna": "Solheim", "Pcna": None, "dob": "1987-12-03"}
    BREKKE = {"Pfna": "Leif Arne", "Psna": "Brekke", "Pcna": None, "dob": "1977-03-12"}

    def test_somebody_else(self):
        found = later_owner(13781, {"names": ("Pål-Erik", "Ytreeide", None), "birth": "1974-01-30"}, {"fm08": {"13781": self.SOLHEIM}})
        self.assertEqual((found[0], found[2][2][:2]), (False, ("Mats", "Solheim")))

    def test_the_same_person(self):
        brekke = {"names": ("Leif Arne", "Brekke", None), "birth": "1977-03-12"}
        self.assertIsNone(later_owner(484, brekke, {"fm08": {"484": self.BREKKE}, "fm13": {}}))


if __name__ == "__main__":
    unittest.main()
