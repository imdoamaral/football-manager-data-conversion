"""Seasons missing inside a career (retro2003/layer/career_gaps.py). The rows of Paolo Maldini and David Seaman are theirs in the
files built on 2026-12-27 and in FM13; a test that needs another case changes one of them."""
import unittest

from fmretro.person_builder import Builder
from retro2003.layer.career_gaps import missing_seasons
from retro2003.layer.careers import history_rows
from retro2003.layer.lists import replay_history
from retro2003.layer.records import to_fm24

MILAN, ARSENAL, QPR = 1099, 602, 701
CLUBS = {MILAN, ARSENAL, QPR}


def rows(*seasons):
    return [{"year": y, "Ttea": club, "apps": games, "goals": goals, "competition": 32, "flag": 0} for y, club, games, goals in seasons]


# Paolo Maldini: the source lacks 1984/85 and 1985/86
MALDINI = [(1983, MILAN, 0, 0), (1986, MILAN, 29, 1), (1987, MILAN, 26, 2)]
MALDINI_FM13 = rows((1983, MILAN, 0, 0), (1984, MILAN, 1, 0), (1985, MILAN, 27, 0), (1986, MILAN, 29, 1), (1987, MILAN, 26, 2))


def years(found):
    return [r["year"] for r in found]


class MissingSeasons(unittest.TestCase):
    def test_found(self):
        self.assertEqual(years(missing_seasons(MALDINI, [MALDINI_FM13], CLUBS)), [1984, 1985])

    def test_only_between_the_first_and_the_last_season(self):
        self.assertEqual(missing_seasons(MALDINI[1:], [MALDINI_FM13], CLUBS), [])

    def test_unknown_or_no_games_are_no_season(self):
        source = rows((1983, MILAN, 0, 0), (1984, MILAN, 255, 255), (1985, MILAN, 0, 0), (1986, MILAN, 29, 1))
        self.assertEqual(missing_seasons(MALDINI, [source], CLUBS), [])

    def test_first_source_wins_and_the_second_completes(self):
        first = [r for r in MALDINI_FM13 if r["year"] != 1985]
        second = rows((1983, MILAN, 0, 0), (1984, MILAN, 9, 9), (1985, MILAN, 27, 0), (1986, MILAN, 29, 1))
        found = missing_seasons(MALDINI, [first, second], CLUBS)
        self.assertEqual([(r["year"], r["apps"]) for r in found], [(1984, 1), (1985, 27)])


class LeftOut(unittest.TestCase):
    """Groups B, C and D of the list the user checked (2026-12-27)."""

    def test_another_club_in_a_season_in_common(self):
        source = MALDINI_FM13[:-1] + rows((1987, QPR, 26, 2))
        self.assertEqual(missing_seasons(MALDINI, [source], CLUBS), [])

    def test_one_season_in_common(self):
        source = [r for r in MALDINI_FM13 if r["year"] not in (1983, 1987)]
        self.assertEqual(missing_seasons(MALDINI, [source], CLUBS), [])

    def test_club_fm24_lacks(self):
        self.assertEqual(missing_seasons(MALDINI, [MALDINI_FM13], CLUBS - {MILAN}), [])

    def test_season_in_the_file_under_another_year(self):
        """David Seaman: his seasons up to 1996/97 are in the file one year early, so 1996/97 looks missing."""
        own = [(1993, ARSENAL, 31, 0), (1994, ARSENAL, 38, 0), (1995, ARSENAL, 22, 0), (1997, ARSENAL, 31, 0)]
        source = rows((1993, ARSENAL, 39, 0), (1994, ARSENAL, 31, 0), (1995, ARSENAL, 38, 0), (1996, ARSENAL, 22, 0), (1997, ARSENAL, 31, 0))
        self.assertEqual(missing_seasons(own, [source], CLUBS), [])


class Written(unittest.TestCase):
    def test_rows_in_the_file(self):
        b = Builder(193273528365)
        for row, yror in history_rows(missing_seasons(MALDINI, [MALDINI_FM13], CLUBS), 2004):
            b.history_row(row, yror, blank_unknown=True)
        skipped = []
        got = replay_history([to_fm24(r) for r in b.out], skipped)
        self.assertEqual([(r["year"], r["apps"] or "0") for r in got], [("1984", "1"), ("1985", "27")])
        self.assertEqual(skipped, [])


if __name__ == "__main__":
    unittest.main()
