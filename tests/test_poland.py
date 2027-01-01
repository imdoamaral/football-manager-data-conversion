"""Cases of Poland (2026-12-31): club ids of CM 03/04 that are another club's in the later games."""
import unittest

from retro2003 import cm0304_reader, fm13_db_reader, silent_check

STASIAK, KSZO, KSZO_CM = 54003065, 129564, 1467


class ClubIdsOfCM0304(unittest.TestCase):
    """129564 is Stasiak Opoczno in CM 03/04 and KSZO Ostrowiec in FM 2008, FM13 and FM24."""

    def test_each_row_once(self):
        ids = cm0304_reader.fm24_club_ids("poland")
        rows = [{"year": 2002, "Ttea": club, "apps": 20} for club in (KSZO, KSZO_CM, 1456)]
        self.assertEqual([r["Ttea"] for r in cm0304_reader.in_fm24_ids(rows, ids)], [STASIAK, KSZO, 1456])

    def test_country_without_them(self):
        self.assertEqual(cm0304_reader.fm24_club_ids("belgium"), {})



class NamesAndPairs(unittest.TestCase):
    """The Polish l has no accent to take off: it went out of the name and the other games' Kryszalowicz was nobody in the file."""

    def test_l_with_stroke(self):
        self.assertEqual(fm13_db_reader.norm("Kryszałowicz"), fm13_db_reader.norm("Kryszalowicz"))
        self.assertEqual(fm13_db_reader.norm("Łukasz"), "lukasz")

    def test_plain_id_in_the_table_of_pairs(self):
        """Żewłakow (Belgium's table) was written with the plain id and the reader left him out."""
        self.assertEqual(fm13_db_reader.confirmed_matches("belgium").get(3202046 * (2 ** 32 + 1)), 3202046)
        self.assertTrue(all(u > 2 ** 32 for u in fm13_db_reader.confirmed_matches("poland")))


class AddedByAnotherCountry(unittest.TestCase):
    """Olisadebe: in Greece's list (710487) and, without a contract, in the source's records of Poland."""

    def test_same_name_and_birth_date(self):
        name = '<string id="new_value" value="{}"/>'.format
        person = {"Pfna": name("Emmanuel"), "Psna": name("Olisadebe"), "Pdob": '<date id="new_value" day="22" month="12" year="1998"/>'}
        lists = silent_check.added_by_lists()
        self.assertEqual(silent_check.added_under_another_id({3014401426940402928: person}, lists), [(3014401426940402928, "greece", 710487)])
        self.assertEqual(silent_check.added_under_another_id({710487 * silent_check.MULT: person}, lists), [])


if __name__ == "__main__":
    unittest.main()
