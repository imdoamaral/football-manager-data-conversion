"""Seasons one year off (retro2003/layer/shifted_years.py). Alexandre's rows (Atlético Mineiro, 1973117611309434683) are his in the port, in
FM 2008 and in CM 03/04; a test that needs another case changes one of them."""
import collections
import unittest
from unittest import mock

from fmretro.person_builder import Builder
from retro2003.layer import shifted_years as S
from retro2003.layer.careers import history_rows
from retro2003.layer.installed_careers import file_careers
from retro2003.layer.records import to_fm24

ALEXANDRE = 1973117611309434683
UNIAO, SAO_PAULO, KYOTO, SANTOS, PORTUGUESA = 336, 337, 1192, 335, 333
PORT = [(1994, UNIAO, 14, 1), (1995, UNIAO, 23, 3), (1996, SAO_PAULO, 12, 2), (1997, SANTOS, 18, 4), (1998, PORTUGUESA, 28, 11)]
RIGHT = {(1993, UNIAO, 14, 1), (1994, UNIAO, 23, 3), (1995, SAO_PAULO, 12, 2), (1996, KYOTO, 0, 0), (1997, SANTOS, 18, 4), (1998, PORTUGUESA, 28, 11)}


def rows(seasons):
    return [{"year": y, "Ttea": c, "apps": a, "goals": g, "competition": -1, "flag": 0} for y, c, a, g in sorted(seasons)]


class YearMoves(unittest.TestCase):
    def test_two_sources_agree(self):
        self.assertEqual(S.year_moves(PORT, RIGHT, [set(), RIGHT]), {0: 1993, 1: 1994, 2: 1995})

    def test_fm08_alone(self):
        self.assertEqual(S.year_moves(PORT, RIGHT, [set(), set()]), {})

    def test_the_other_source_has_the_files_year(self):
        self.assertEqual(S.year_moves(PORT, RIGHT, [set(PORT)]), {})

    def test_few_games_are_no_proof_alone(self):
        self.assertEqual(S.year_moves([(1994, UNIAO, 1, 0)], {(1993, UNIAO, 1, 0)}, [{(1993, UNIAO, 1, 0)}]), {})

    def test_a_season_that_stays_keeps_the_others(self):
        # 1994 has other numbers than the sources' 1993: it stays, so 1995 would be a second União in 1994 and
        # stays too, and São Paulo would then be in one year with it, which no source has
        self.assertEqual(S.year_moves([(1994, UNIAO, 13, 1)] + PORT[1:], RIGHT, [RIGHT]), {})


class Records(unittest.TestCase):
    def test_the_career_in_the_file(self):
        b, uid = Builder(ALEXANDRE), ALEXANDRE
        for row, yror in history_rows(rows(PORT), 2004):
            b.history_row(row, yror)
        out, stats = [to_fm24(r) for r in b.out], collections.Counter()
        with mock.patch.object(S, "fm08_histories", return_value={uid: rows(RIGHT)}), \
                mock.patch.object(S, "fm13_histories", return_value={}), \
                mock.patch.object(S, "cm0304_histories", return_value={uid: rows(RIGHT)}):
            new = S.right_years("brazil", out, stats)
            self.assertEqual(sorted(file_careers(out + new)[uid].rows), sorted(RIGHT - {(1996, KYOTO, 0, 0)}))
            self.assertEqual(S.shifted_seasons("brazil", out + new), {})
        self.assertEqual(stats["seasons one year off: seasons"], 3)


if __name__ == "__main__":
    unittest.main()
