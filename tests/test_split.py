"""The split of the source XML by country (fmretro/split_fm_xml.py), run whole on a source of a few records."""
import contextlib
import io
import os
import re
import runpy
import sys
import unittest
from unittest import mock

from fmretro import db_profile as DB
from fmretro.created_ids import OWN_HIGH_HALF
from tests import records as S

ROMA, BARCELONA = 1100, 1708                 # clubs of reference/2003/rosters/italy.json and spain.json
ITALY, SPAIN = 776, 796                      # nations (NNAT_NATION)
STAYS, LEAVES, RELEASED, DELETED, ADDED = (n * S.MULT for n in (101, 102, 103, 104, 105))
CREATED = 808494433944894468
VERZA, CANELLA = 3558242564055669964, 3558242564057666261      # one high half: the merge keeps one of them


def contract(uid, club, old):
    record = S.changed(S.CONTRACT, uid, old='value="43204872"', new=f'value="{club}"')
    return S.changed(record, old='value="2208"', new=f'value="{old}"')


def nationality(uid, nation):
    record = S.changed(contract(uid, nation, nation), prop="Pnti")
    return record.replace('id="Ttea"', 'id="Nnat"')


def deleted(uid):
    return S.changed(S.WEIGHT_0, uid, "DELE", old='<integer id="new_value" value="0"/>', new='<boolean id="new_value" value="true"/>')


SOURCE = [
    contract(STAYS, ROMA, BARCELONA), nationality(STAYS, SPAIN),                       # a Spaniard at Roma
    contract(LEAVES, BARCELONA, ROMA), nationality(LEAVES, ITALY),                     # an Italian gone from Roma to Barcelona
    S.changed(S.CONTRACT_DELETED, RELEASED, old='"2199"', new=f'"{ROMA}"'), nationality(RELEASED, SPAIN),
    S.changed(S.CONTRACT_DELETED, DELETED, old='"2199"', new=f'"{ROMA}"'), deleted(DELETED),
    S.CREATION, contract(CREATED, ROMA, BARCELONA),
    S.changed(S.CONTRACT_DELETED, ADDED, old='"2199"', new=f'"{ROMA}"'), deleted(ADDED),
    S.CREATION.replace(str(CREATED), str(VERZA)),
    contract(VERZA, BARCELONA, ROMA), contract(CANELLA, BARCELONA, ROMA),
]
# deleted by the source at his old club in Italy, and in the list of players added to Spain (Joãozinho: Spain's file and Brazil's list)
ADDED_TO_SPAIN = contract(ADDED, BARCELONA, ROMA)


def split(country):
    """The uids of the records the split writes for the country: [uid], the nested one for a creation."""
    source = '<record>\n\t<list id="db_changes">\n' + "".join(r + "\n" for r in SOURCE) + "\t</list>\n</record>\n"
    with S.SourceFolder({"source.xml": source, "spain_young.xml": ADDED_TO_SPAIN + "\n"}) as folder, mock.patch.object(DB, "MASTER", os.path.join(folder, "source.xml")), \
            mock.patch.object(sys, "argv", ["split_fm_xml", country]), contextlib.redirect_stdout(io.StringIO()):
        runpy.run_module("fmretro.split_fm_xml")
        with open(os.path.join(folder, f"{country}.xml"), encoding="utf-8") as f:
            blocks = f.read().split("\n\t\t</record>")[:-1]
    return [int(re.findall(r'db_unique_id" value="(\d+)"', b)[-1]) for b in blocks]


class Ownership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.italy, cls.spain = split("italy"), split("spain")

    def test_the_club_decides_not_the_nationality(self):
        self.assertIn(STAYS, self.italy)
        self.assertIn(LEAVES, self.spain)

    def test_the_old_club_does_not_decide(self):
        self.assertNotIn(LEAVES, self.italy)

    def test_deleted_contract_is_no_contract_at_the_old_club(self):
        """The null-Pcti pattern: the only Ttea is the old club's; the person goes by nationality."""
        self.assertNotIn(RELEASED, self.italy)
        self.assertIn(RELEASED, self.spain)

    def test_deleted_person_goes_to_the_old_club(self):
        self.assertIn(DELETED, self.italy)

    def test_creation_goes_with_the_person_and_before_him(self):
        self.assertEqual([u for u in self.italy if u == CREATED], [CREATED] * 2)

    def test_every_record_in_one_file_only(self):
        self.assertEqual(set(self.italy) & set(self.spain), set())
        self.assertEqual(len(self.italy) + len(self.spain), len(SOURCE) - 2 + 1)         # ADDED: his two records of the source, his new one

    def test_person_added_to_a_country_is_in_no_other_file(self):
        self.assertEqual((self.italy.count(ADDED), self.spain.count(ADDED)), (0, 1))

    def test_created_person_with_the_high_half_of_another(self):
        own = OWN_HIGH_HALF[VERZA]
        self.assertEqual((self.spain.count(VERZA), self.spain.count(own), self.spain.count(CANELLA)), (0, 2, 1))        # creation and contract
        for old, new in OWN_HIGH_HALF.items():
            self.assertEqual(new & 0xFFFFFFFF, old & 0xFFFFFFFF)                    # the DBIDs in the records stay right
        self.assertEqual(len({u >> 32 for u in (*OWN_HIGH_HALF, *OWN_HIGH_HALF.values())}), 2 * len(OWN_HIGH_HALF))


if __name__ == "__main__":
    unittest.main()
