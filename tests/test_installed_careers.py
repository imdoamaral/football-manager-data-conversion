"""The careers other sources leave empty (retro2003/layer/installed_careers.py). Fernandinho's and Alex Mineiro's rows are theirs in Brazil's
file of 2026-12-27, in FM 2008 and in FM24's installed database; a test that needs another case changes one of them."""
import unittest
from unittest import mock

from fmretro.person_builder import Builder
from retro2003.layer import installed_careers as I
from retro2003.layer.careers import history_rows
from retro2003.layer.records import MULT, PLHS_ID, clear_record, to_fm24

ATLETICO_PR, AMERICA_MG, CRUZEIRO, VITORIA, UNIAO, SHAKHTAR = 107206, 107201, 321, 340, 301359, 1895
CLUBS = {ATLETICO_PR, AMERICA_MG, CRUZEIRO, VITORIA, UNIAO, SHAKHTAR}
FERNANDINHO = 8825061


def rows(*seasons):
    return [{"year": y, "Ttea": club, "apps": games, "goals": goals, "competition": -1, "flag": 0} for y, club, games, goals in seasons]


MINEIRO = [(2001, ATLETICO_PR, 25, 17), (2002, ATLETICO_PR, 16, 3)]
MINEIRO_FM08 = rows((1994, AMERICA_MG, 0, 0), (1995, AMERICA_MG, 0, 0), (1996, AMERICA_MG, 0, 0), (1997, CRUZEIRO, 14, 4), (1998, VITORIA, 19, 4),
                    (1999, UNIAO, 0, 0), (2000, CRUZEIRO, 7, 1), (2001, ATLETICO_PR, 25, 17), (2002, ATLETICO_PR, 16, 3))
FM24_CAREER = rows((2003, ATLETICO_PR, 38, 5), (2005, SHAKHTAR, 22, 1))


class FM2008(unittest.TestCase):
    def years(self, own, source=MINEIRO_FM08, clubs=CLUBS):
        return [r["year"] for r in I.fm08_seasons(own, source, clubs)]

    def test_seasons_before_the_first_one(self):
        self.assertEqual(self.years(MINEIRO), list(range(1994, 2001)))

    def test_all_of_them_without_a_career(self):
        self.assertEqual(self.years([]), list(range(1994, 2003)))

    def test_no_season_in_common(self):
        self.assertEqual(self.years([(2001, SHAKHTAR, 25, 17)]), [])

    def test_most_seasons_at_other_clubs(self):
        self.assertEqual(self.years([(2000, SHAKHTAR, 7, 1), (2001, SHAKHTAR, 25, 17), MINEIRO[1]]), [])

    def test_seasons_inside_and_after(self):
        # Rafael Scheidt: the file has Kawasaki and Celtic only
        KAWASAKI, CELTIC, GREMIO, CORINTHIANS = 1, 2, 3, 4
        own = [(1997, KAWASAKI, 0, 0), (1999, CELTIC, 3, 0), (2000, CELTIC, 0, 0)]
        source = rows((1995, GREMIO, 7, 0), (1996, GREMIO, 1, 0), (1997, KAWASAKI, 0, 0), (1998, GREMIO, 23, 2), (1999, GREMIO, 16, 1),
                      (1999, CELTIC, 3, 0), (2000, CORINTHIANS, 11, 0), (2001, CORINTHIANS, 14, 0), (2002, CORINTHIANS, 15, 1))
        found = I.fm08_seasons(own, source, {KAWASAKI, CELTIC, GREMIO, CORINTHIANS})
        self.assertEqual([(r["year"], r["Ttea"]) for r in found], [(1995, GREMIO), (1996, GREMIO), (1998, GREMIO), (1999, GREMIO),
                                                                  (2000, CORINTHIANS), (2001, CORINTHIANS), (2002, CORINTHIANS)])

    def test_season_in_the_file_under_another_year(self):
        # Alexandre, Atletico Mineiro: the file has 1993 as 1994
        own = [(1994, UNIAO, 14, 1), (1997, CRUZEIRO, 18, 4), (1998, VITORIA, 28, 11)]
        source = rows((1993, UNIAO, 14, 1), (1994, UNIAO, 23, 3), (1997, CRUZEIRO, 18, 4), (1998, VITORIA, 28, 11))
        self.assertEqual(I.fm08_seasons(own, source, CLUBS), [])

    def test_club_fm24_lacks(self):
        self.assertEqual(self.years(MINEIRO, clubs=CLUBS - {AMERICA_MG}), [1997, 1998, 1999, 2000])


class FM24Career(unittest.TestCase):
    """A base person whose career is cleared and left empty shows FM24's in the game."""

    def shown(self, person, records):
        with mock.patch.object(I, "installed_careers", lambda ids: {i: FM24_CAREER for i in ids}):
            return I.shown_instead(I.file_careers(records))

    def test_lone_clear(self):
        u = FERNANDINHO * MULT
        self.assertEqual(self.shown(u, [clear_record(u, PLHS_ID)]), {u: FM24_CAREER})

    def test_the_row_written_keeps_it_out(self):
        u, b = FERNANDINHO * MULT, Builder(FERNANDINHO * MULT)
        row = I.own_row(I.Person(True, ATLETICO_PR, True, []), FM24_CAREER, CLUBS)
        self.assertEqual([(r["year"], r["Ttea"], r["apps"]) for r in row], [(2003, ATLETICO_PR, I.UNKNOWN)])
        for r, yror in history_rows(row, 2004):
            b.history_row(r, yror, blank_unknown=True)
        records = [clear_record(u, PLHS_ID)] + [to_fm24(r) for r in b.out]
        self.assertEqual(I.file_careers(records)[u].rows, [(2003, ATLETICO_PR, None, None)])
        self.assertEqual(self.shown(u, records), {})

    def test_created_person_has_no_career_in_fm24(self):
        u = 4046432018830621831
        self.assertEqual(self.shown(u, [clear_record(u, PLHS_ID)]), {})

    def test_fm24s_seasons_before_2003_come_first(self):
        before = rows((2001, VITORIA, 3, 0))
        self.assertEqual(I.own_row(I.Person(True, ATLETICO_PR, True, []), before + FM24_CAREER, CLUBS), before)

    def test_no_row_for_who_is_no_player_or_has_no_club(self):
        for person in (I.Person(False, ATLETICO_PR, True, []), I.Person(True, None, True, [])):
            self.assertEqual(I.own_row(person, FM24_CAREER, CLUBS), [])


if __name__ == "__main__":
    unittest.main()
