"""The split of the source XML by country (fmretro/split_fm_xml.py), run whole on a source of a few records."""
import contextlib
import io
import json
import os
import re
import runpy
import sys
import unittest
from unittest import mock

from fmretro import db_profile as DB
from fmretro.club_country import club_country
from fmretro.created_ids import OWN_HIGH_HALF
from fmretro.nations import CM0304_COUNTRIES, NNAT_NATION, REGIONS
from tests import records as S

ROMA, BARCELONA = 1100, 1708                 # clubs of reference/2003/rosters/italy.json and spain.json
ITALY, SPAIN = 776, 796                      # nations (NNAT_NATION)
STAYS, LEAVES, RELEASED, DELETED, ADDED = (n * S.MULT for n in (101, 102, 103, 104, 105))
CREATED = 808494433944894468
ABROAD, NO_NATION, DATE_ONLY, REMOVED, FOREIGNER, WITNESS = (n * S.MULT for n in (1120, 106, 107, 108, 109, 110))
QATAR, RUSSIA = 9_000_001, 9_000_002         # stand-ins: no nation has these ids, so none has a file
AL_AHLI, SPARTAK, SERIE_A = 135410, 1529, 32
SUTJESKA, MONTENEGRO, SERBIAN_LEAGUE, MONTENEGRIN_LEAGUE = 401748, 62002127, 132321, 5745020
VERZA, CANELLA = 3558242564055669964, 3558242564057666261      # one high half: the merge keeps one of them


def contract(uid, club, old):
    record = S.changed(S.CONTRACT, uid, old='value="43204872"', new=f'value="{club}"')
    return S.changed(record, old='value="2208"', new=f'value="{old}"')


def nationality(uid, nation):
    record = S.changed(contract(uid, nation, nation), prop="Pnti")
    return record.replace('id="Ttea"', 'id="Nnat"')


def deleted(uid):
    return S.changed(S.WEIGHT_0, uid, "DELE", old='<integer id="new_value" value="0"/>', new='<boolean id="new_value" value="true"/>')


def ability(uid):
    return S.changed(S.WEIGHT_0, uid, "PCAB", old='value="0"', new='value="135"')


def favourite_person(uid, person):
    return S.changed(contract(uid, ROMA, ROMA), prop="Pfvp").replace(f'<integer id="Ttea" value="{ROMA}"/>', f'<large id="Pers" value="{person}"/>', 1)


def person_type(uid, value):
    return S.changed(S.WEIGHT_0, uid, "Ptyp", old='<integer id="new_value" value="0"/>', new=f'<integer id="new_value" value="{value}"/>')


def season(uid, club, competition):
    """A row of the player's career, as far as the split reads it."""
    record = S.changed(contract(uid, club, club), prop="Plhs")
    return record.replace(f'<integer id="Ttea" value="{club}"/>',
                          f'<integer id="Ttea" value="{club}"/>\n\t\t\t\t<integer id="competition" value="{competition}"/>', 1)


def division(club, competition, old):
    """A club's division record, in the form of Sutjeska's in the port."""
    record = S.changed(contract(club * S.MULT, competition, old), prop="Cdvi", old='table_type" value="1"', new='table_type" value="3"')
    return record.replace('id="Ttea"', 'id="competition"')


SOURCE = [
    contract(STAYS, ROMA, BARCELONA), nationality(STAYS, SPAIN),                       # a Spaniard at Roma
    contract(LEAVES, BARCELONA, ROMA), nationality(LEAVES, ITALY),                     # an Italian gone from Roma to Barcelona
    S.changed(S.CONTRACT_DELETED, RELEASED, old='"2199"', new=f'"{ROMA}"'), nationality(RELEASED, SPAIN),
    S.changed(S.CONTRACT_DELETED, DELETED, old='"2199"', new=f'"{ROMA}"'), deleted(DELETED),
    S.CREATION, contract(CREATED, ROMA, BARCELONA),
    S.changed(S.CONTRACT_DELETED, ADDED, old='"2199"', new=f'"{ROMA}"'), deleted(ADDED),
    contract(ABROAD, AL_AHLI, AL_AHLI), ability(ABROAD),                               # a base person, no nationality in the source: Guardiola
    contract(NO_NATION, AL_AHLI, AL_AHLI), nationality(NO_NATION, SPAIN),              # Marques: at a club of a country without a file
    S.changed(S.WEIGHT_0, DATE_ONLY),                                                  # nothing of the season: a modern person
    contract(REMOVED, AL_AHLI, AL_AHLI), ability(REMOVED), person_type(REMOVED, 5),
    season(WITNESS, SPARTAK, SERIE_A), nationality(WITNESS, SPAIN),                    # one wrong row of a career...
    contract(FOREIGNER, SPARTAK, SPARTAK), nationality(FOREIGNER, RUSSIA),             # ... does not take Spartak's players to Italy
    S.CREATION.replace(str(CREATED), str(VERZA)),
    contract(VERZA, BARCELONA, ROMA), contract(CANELLA, BARCELONA, ROMA),
    favourite_person(LEAVES, STAYS),                                                   # Clarence Seedorf (Italy), whose brother is in the Dutch file
    division(SUTJESKA, SERBIAN_LEAGUE, MONTENEGRIN_LEAGUE),                            # one league in 2003/04, two nations in FM24
]
CLUB_NATIONS = {AL_AHLI: QATAR, SPARTAK: RUSSIA, SUTJESKA: MONTENEGRO}
NATIONALITIES = {u: SPAIN for u in (ABROAD, DATE_ONLY, REMOVED)}
IN_NO_FILE = {DATE_ONLY: 1, REMOVED: 3, FOREIGNER: 2, SUTJESKA * S.MULT: 1}
# deleted by the source at his old club in Italy, and in the list of players added to Spain (Joãozinho: Spain's file and Brazil's list)
ADDED_TO_SPAIN = contract(ADDED, BARCELONA, ROMA)


def split(country):
    """The uids of the records the split writes for the country: [uid], the nested one for a creation."""
    source = '<record>\n\t<list id="db_changes">\n' + "".join(r + "\n" for r in SOURCE) + "\t</list>\n</record>\n"
    with S.SourceFolder({"source.xml": source, "spain_young.xml": ADDED_TO_SPAIN + "\n",
                         "save_club_nations.json": json.dumps(CLUB_NATIONS), "save_nationality.json": json.dumps(NATIONALITIES)}) as folder, mock.patch.object(DB, "MASTER", os.path.join(folder, "source.xml")), \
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

    def test_a_list_naming_a_person_of_another_file_stays_with_its_owner(self):
        self.assertEqual((self.italy.count(LEAVES), self.spain.count(LEAVES)), (0, 3))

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
        self.assertEqual(len(self.italy) + len(self.spain), len(SOURCE) - 2 + 1 - sum(IN_NO_FILE.values()))
        # ADDED: his two records of the source, his new one

    def test_person_added_to_a_country_is_in_no_other_file(self):
        self.assertEqual((self.italy.count(ADDED), self.spain.count(ADDED)), (0, 1))

    def test_base_person_abroad_goes_by_the_nationality_of_fm24(self):
        """Guardiola: at a club of a country without a file, no nationality in the source; he was in no file."""
        self.assertEqual((self.italy.count(ABROAD), self.spain.count(ABROAD)), (0, 2))

    def test_player_at_a_club_of_a_country_without_a_file_goes_by_nationality(self):
        self.assertEqual((self.italy.count(NO_NATION), self.spain.count(NO_NATION)), (0, 2))

    def test_person_without_data_of_the_season_is_not_brought_back(self):
        for uid in (DATE_ONLY, REMOVED):
            self.assertNotIn(uid, self.italy + self.spain)

    def test_one_wrong_career_row_does_not_move_a_club(self):
        """Spartak Moscow was in Spain's file by one 1988 season in the Spanish first division."""
        self.assertNotIn(FOREIGNER, self.italy + self.spain)

    def test_club_in_the_division_of_another_country_stays_with_its_own(self):
        """The port has Sutjeska and six more clubs of Montenegro in Serbia's divisions (2027-01-01)."""
        self.assertNotIn(SUTJESKA * S.MULT, split("serbia"))

    def test_created_person_with_the_high_half_of_another(self):
        own = OWN_HIGH_HALF[VERZA]
        self.assertEqual((self.spain.count(VERZA), self.spain.count(own), self.spain.count(CANELLA)), (0, 2, 1))        # creation and contract
        for old, new in OWN_HIGH_HALF.items():
            self.assertEqual(new & 0xFFFFFFFF, old & 0xFFFFFFFF)                    # the DBIDs in the records stay right
        self.assertEqual(len({u >> 32 for u in (*OWN_HIGH_HALF, *OWN_HIGH_HALF.values())}), 2 * len(OWN_HIGH_HALF))


class Nations(unittest.TestCase):
    def test_every_country_of_cm0304_can_have_a_file(self):
        """The aim is a file for each (user, 2026-12-27): a region or a missing nation id would keep one out."""
        in_a_region = {n for names in REGIONS.values() for n in names}
        self.assertEqual(len(set(CM0304_COUNTRIES)), 43)
        self.assertEqual(set(CM0304_COUNTRIES) & in_a_region, set())
        self.assertEqual(set(CM0304_COUNTRIES) - set(NNAT_NATION.values()), set())


class ClubCountry(unittest.TestCase):
    def test_order_of_the_sources(self):
        career = {"1": "italy", "2": "italy", "3": "italy"}
        own = {"1": "spain", "2": QATAR}
        self.assertEqual([club_country(c, {"1": "england"}, own, career) for c in "1234"], ["england", QATAR, "italy", None])


if __name__ == "__main__":
    unittest.main()
