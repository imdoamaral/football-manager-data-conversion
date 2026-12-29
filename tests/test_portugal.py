"""Cases found while Portugal was prepared (2026-12-29)."""
import collections
import json
import re
import unittest

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from retro2003.layer.clubs import extinct_records
from retro2003.layer.duplicates import SAME_PERSON
from retro2003.layer.records import MULT, to_fm24
from retro2003.layer.port_base import known_clubs, of_known_clubs
from retro2003.layer.references import successor_refs
from retro2003.layer.fields import typed_feet
from retro2003.silent_check import achievements_of_absent_clubs, left_extinct, same_common_name
from tests import records as S

AVES, UNIAO_MADEIRA, NAVAL, PORTO = 1472, 1475, 2415, 1478
LOUROSA, LUSITANIA = 2404, 7000008


class ExtinctClubs(unittest.TestCase):
    """Aves and União da Madeira play the Segunda Liga of 2003/04, FM24 has them as extinct and the port has no record for them."""

    def test_left_extinct(self):
        clubs = {AVES, UNIAO_MADEIRA, NAVAL, PORTO}
        self.assertEqual(left_extinct([], clubs, {AVES, UNIAO_MADEIRA, NAVAL}), {AVES, UNIAO_MADEIRA, NAVAL})
        revived = extinct_records("portugal", collections.Counter())
        self.assertEqual({int(re.search(r'db_unique_id" value="(\d+)"', r)[1]) // MULT for r in revived}, {AVES, UNIAO_MADEIRA})
        self.assertEqual(left_extinct(revived, clubs, {AVES, UNIAO_MADEIRA, NAVAL}), {NAVAL})

    def test_marked_by_the_file(self):
        mark = extinct_records("portugal", collections.Counter())[0].replace('new_value" value="false"', 'new_value" value="true"')
        self.assertEqual(left_extinct([mark], {AVES, PORTO}, set()), {AVES})


class TwoLusitanias(unittest.TestCase):
    """The port gives Lusitânia de Lourosa the players of Lusitânia dos Açores."""

    def test_contracts_go_to_the_azores(self):
        contract = re.sub(r'id="Ttea" value="\d+"', f'id="Ttea" value="{LOUROSA}"', S.CONTRACT)
        new = successor_refs("portugal", [contract], collections.Counter())[0]
        self.assertIn(f'id="Ttea" value="{LUSITANIA}"', new.split('id="odvl"')[0])


class UnknownOpponent(unittest.TestCase):
    """André Cunha's debut of 2001 against the "Unknown Club" 16027118: four failed changes and an empty row in the editor."""
    PERSON, UNKNOWN, FAMALICAO, PEDRAS_RUBRAS = 30073915064375313, 16027118, 2397, 729457

    def test_row_dropped_and_found(self):
        debut = {"team": self.FAMALICAO, "comp": 55020400, "plac": 51, "year": 2001, "otea": self.UNKNOWN}
        goal = {"team": self.FAMALICAO, "comp": 55020400, "plac": 53, "year": 2002, "otea": self.PEDRAS_RUBRAS}
        title = {"team": self.FAMALICAO, "comp": 55020400, "plac": 1, "year": 2002}
        clubs = {self.FAMALICAO, self.PEDRAS_RUBRAS}
        self.assertEqual(of_known_clubs([debut, goal, title], clubs, collections.Counter()), [goal, title])
        for row, found in ((debut, {self.PERSON: {self.UNKNOWN}}), (goal, {}), (title, {})):
            b = Builder(self.PERSON)
            b.list_row("Pacl", row, last=("comp", "team"))
            self.assertEqual(achievements_of_absent_clubs([to_fm24(r) for r in b.out], clubs), found)


class ClubsWithASuccessor(unittest.TestCase):
    def test_kept(self):
        giulianova, absent = 1133, 2184         # the first becomes Real Giulianova later in the build (Antenucci's debut), the second nothing
        self.assertTrue({giulianova} <= known_clubs("italy"))
        self.assertNotIn(absent, known_clubs("italy"))


class OnePlayerTwice(unittest.TestCase):
    """Five players twice in the day-one save: the full name written in two ways, the common name and the birth date the same."""

    @staticmethod
    def person(first, surname, common, day=13):
        name = '<string id="new_value" value="{}"/>'.format
        return {"Pfna": name(first), "Psna": name(surname), "Pcna": name(common),
                "Pdob": f'<date id="new_value" day="{day}" month="10" year="1997"/>'}

    def test_common_name_and_birth_date(self):
        helder = {1: self.person("Hélder", "Sousa", "Hélder Sousa"), 2: self.person("Hélder Bruno", "Macedo Sousa", "Hélder Sousa")}
        self.assertEqual([uids for _, _, uids in same_common_name(helder)], [[1, 2]])
        # Pelé (Belenenses) and Pedrinha (Paços de Ferreira), both Pedro Monteiro, one day apart: two persons
        self.assertEqual(same_common_name({1: self.person("Pedro", "Monteiro", "Pelé", 2), 2: self.person("Pedro", "Monteiro", "Pedrinha", 3)}), [])

    def test_two_persons_of_spain(self):
        a, b = 1197569508420000962, 3708947258460774932
        self.assertEqual(same_common_name({a: self.person("Miguel Ángel", "González Álvarez", "Miguel Ángel"),
                                           b: self.person("Miguel Ángel", "Martín Tejedor", "Miguel Ángel")}), [])


class Feet(unittest.TestCase):
    def test_typing_error_only(self):
        serginho = 166635606279363892
        b = Builder(serginho)
        b.attribute("PDri", 7)
        record = re.sub(r'id="new_value" value="\d+"', 'id="new_value" value="743"', b.out[0])
        self.assertIn('id="new_value" value="20"', typed_feet([record], collections.Counter())[0])
        self.assertEqual(typed_feet([b.out[0]], collections.Counter()), [b.out[0]])


class Rosters(unittest.TestCase):
    def test_sizes_are_fm24s(self):
        with open(DB.ref("rosters", "portugal.json"), encoding="utf-8") as f:
            roster = json.load(f)
        self.assertEqual({d: len(c) for d, c in roster["target"].items()}, {d: len(c) for d, c in roster["fm24"].items()})

    def test_kept_person_is_not_dropped_too(self):
        self.assertFalse(set(SAME_PERSON) & set(SAME_PERSON.values()))


if __name__ == "__main__":
    unittest.main()
