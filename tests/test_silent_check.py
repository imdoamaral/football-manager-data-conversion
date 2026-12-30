"""The checks of a built file (retro2003/silent_check.py): a wrong file must be reported and a right one not."""
import os
import tempfile
import unittest
from unittest import mock

from fmretro import db_profile as DB
from fmretro.created_ids import OWN_HIGH_HALF
from retro2003.layer.persons import FM13_SHIFT
from retro2003 import silent_check as Q
from tests import records as S

PERSON = 101 * S.MULT


class Checks(unittest.TestCase):
    def injury(self, born, in_file, edits=()):
        records = [S.number(PERSON, "PDij", in_file), S.date(PERSON, "Pdob", born + FM13_SHIFT, 12, 17)]
        sources = {f"italy_{game}.json": {"101": {"hidden": {"PDij": x}}} for game, x in (("fm13", 14), ("fm08", 10))}
        with S.SourceFolder(sources), mock.patch.object(Q.editor_edits, "load", return_value=list(edits)):
            return Q.injury_of_birth("italy", Q.read(records)[1])

    def test_injury_proneness_of_the_other_source(self):
        self.assertEqual(self.injury(1984, 10), [(PERSON, 1984, 10, 14)])
        self.assertEqual(self.injury(1983, 14), [(PERSON, 1983, 14, 10)])

    def test_injury_proneness_right(self):
        self.assertEqual(self.injury(1984, 14) + self.injury(1983, 10), [])

    def test_injury_proneness_edited_by_the_user(self):
        self.assertEqual(self.injury(1984, 3, [{"uid": str(PERSON), "property": "PDij", "value": "3"}]), [])

    def test_history_after_2003(self):
        def season(year):
            record = S.changed(S.HISTORY_CLUB, PERSON, old='value="1668049252"', new=f'value="{S.fourcc("year")}"')
            start, end = record.index('<record id="value">'), record.index("</record>") + len("</record>")
            return record[:start] + f'<integer id="value" value="{year}"/>' + record[end:]
        self.assertEqual(Q.after_last_season([season(2004)]), {PERSON: 2004})
        self.assertEqual(Q.after_last_season([season(2003)]), {})

    def test_squad_of_a_club_of_another_country(self):
        """Spartak Moscow (1529) in Spain's file; a few Spaniards at a club abroad are right."""
        squads = {1708: 25, 1529: 26, 135410: 3, 999: 30}
        with S.SourceFolder({"save_club_nations.json": {"1708": 796, "1529": 1, "135410": 2}}):
            self.assertEqual(Q.foreign_squads("spain", squads), {1529: 26})

    def test_deleted_contract_is_no_club(self):
        persons = Q.read([S.CONTRACT_DELETED])[1]
        self.assertIsNone(Q.value(persons[3011124262515354]["Pcti"], r'id="Ttea" value="(\d+)"'))

    def test_person_in_the_file_of_another_country(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(DB, "OUT_DIR", folder):
            for country, people in (("spain", (PERSON,)), ("brazil", (PERSON, 102 * S.MULT)), ("italy", (103 * S.MULT,))):
                with open(os.path.join(folder, f"{country}_fm24_final.xml"), "w", encoding="utf-8") as f:
                    f.write("".join(S.number(u, "Phes", 180) + "\n" for u in people))
            self.assertEqual(Q.other_files(Q.built_elsewhere("spain"), [PERSON]), {PERSON: ["brazil"]})
            self.assertEqual(Q.other_files(Q.built_elsewhere("italy"), [103 * S.MULT]), {})

    def test_affiliations_of_a_club_no_longer_extinct(self):
        edits = [S.NOT_EXTINCT, S.AFFILIATION_EDITED]
        self.assertEqual(Q.affiliations_without_mark(edits), {4212268 * S.MULT: 1})
        self.assertEqual(Q.affiliations_without_mark([S.EXTINCT] + edits), {})

    def player(self, uid, first, surname, height, club):
        contract = S.changed(S.CONTRACT, uid=uid).replace('"43204872"', f'"{club}"')
        city = S.changed(S.CONTRACT, uid=uid, prop="Pcbi").replace("Ttea", "city")
        names = [S.text(uid, "Pfna", first)] + ([S.text(uid, "Psna", surname)] if surname else [])
        return [contract, city, *names, S.date(uid, "Pdob", 1997, 11, 26), S.number(uid, "PCAB", 90), S.number(uid, "Phes", height)]

    def test_one_person_at_two_clubs(self):
        def pairs(height, club):
            return Q.copies_at_two_clubs(Q.read(self.player(PERSON, "Jorge Ramón", "Fernández López", 174, 4200572)
                                                + self.player(PERSON * 2, "Jorge", "Fernández", height, club))[1])
        self.assertEqual(pairs(174, 67082860), [(PERSON, PERSON * 2)])
        self.assertEqual(pairs(182, 67082860), [])              # two persons with one name, as Miguel Ángel
        self.assertEqual(pairs(174, 4200572), [])               # one club: the check of the squads

    def test_one_person_at_two_clubs_without_a_city(self):
        """Tzorbatzakis (Irodotos) and Tzormbatzakis (Kallithea): one copy has no birth city, 2026-12-30."""
        records = self.player(PERSON, "Michalis", "Tzorbatzakis", 180, 687625) + self.player(PERSON * 2, "Michalis", "Tzormbatzakis", 180, 129661)
        records = [r for r in records if not (f'value="{PERSON * 2}"' in r and f'property" value="{int.from_bytes(b"Pcbi", "big")}"' in r)]
        self.assertEqual(Q.copies_at_two_clubs(Q.read(records)[1]), [(PERSON, PERSON * 2)])

    def test_player_without_identity(self):
        self.assertEqual(Q.without_identity(Q.read(self.player(PERSON, "Ángel", None, 183, 1775))[1]), [PERSON])
        self.assertEqual(Q.without_identity(Q.read(self.player(PERSON, "Ángel", "Amarilla", 183, 1775))[1]), [])

    def test_names_alike(self):
        self.assertTrue(Q.alike("Dmitriy Torbinskiy", "Dmitriy Torbinsky"))
        self.assertFalse(Q.alike("Paul Gallagher", "Paul Robinson"))


class SharedHighHalf(unittest.TestCase):
    def test_two_created_persons(self):
        verza, canella, clare, widdrington = 3558242564055669964, 3558242564057666261, 8615392865205984, 8615390865169319
        self.assertEqual(Q.shared_high_halves([canella, verza, clare, widdrington]), [[verza, canella]])

    def test_in_the_files_of_two_countries(self):
        """Paul Scally (England) and Danilo Larangeira (Brazil); a pair inside one file and a person in both files are other checks."""
        scally, danilo, verza, canella = 1564610717597477925, 1564610717597466168, 3558242564055669964, 3558242564057666261
        elsewhere = {"brazil": {danilo, PERSON}, "spain": {verza, canella}}
        self.assertEqual(Q.high_halves_elsewhere(elsewhere, [scally, PERSON]), [(scally, danilo, "brazil")])
        self.assertEqual(Q.high_halves_elsewhere(elsewhere, [OWN_HIGH_HALF[scally], PERSON]), [])

    def test_id_of_a_deleted_base_person(self):
        """Rodolfo (Fluminense): nobody writes 28106283 again. Clare is in the game: the file writes Widdrington (2005927)."""
        rodolfo, clare, widdrington, gone = 120715568212507962, 8615392865205984, 2005927 * S.MULT, {28106283, 2005927}
        self.assertEqual(Q.deleted_high_halves([rodolfo, clare, widdrington], gone), [rodolfo])
        self.assertEqual(Q.deleted_high_halves([rodolfo, clare], gone), [clare, rodolfo])
        self.assertEqual(Q.deleted_high_halves([OWN_HIGH_HALF[rodolfo], clare, widdrington], gone), [])

    def test_attribute_of_100_or_more(self):
        """Paul Ince, England 2026-12-28: leadership 199 was 16 in the game, bravery 54 was 20."""
        person = {p: S.number(PERSON, p, x) for p, x in (("PDld", 199), ("PDde", 54), ("PDri", 20))}
        self.assertEqual(Q.typing_errors(person), [("PDld", 199)])


if __name__ == "__main__":
    unittest.main()
