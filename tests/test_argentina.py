"""Cases found while Argentina was prepared (2026-12-28)."""
import collections
import tempfile
import unittest
from unittest import mock

from fmretro import db_profile as DB
from fmretro.fm21_club_history import chst_delete_record, delete_record
from retro2003 import attributes
from fmretro.readers.cm0304 import club_divisions
from retro2003.cm0304_clubs import season_tables
from retro2003.cm0304_divisions import compare
from retro2003.fm24_retired_numbers import club_starts, number_lists
from retro2003.layer import clubs
from retro2003.layer.careers import fm13_histories
from retro2003.layer.person_lists import history_records
from retro2003.silent_check import refused_history_deletes
from tests import records as S

MULT = 2 ** 32 + 1
# Clausura 2004 of FM24's database: River, Boca, Talleres (Córdoba)
CLAUSURA = {"year": 2004, "pla": [94, 82, 102489], "plwn": None, "yror": 2, "chtf": 4, "chsy": 2003, "chey": 2004, "dtdc": [27, 6, 2004],
            "host": None, "cdnf": False}


class TitleRows(unittest.TestCase):
    def test_stage_name(self):
        self.assertIn('<integer id="stgn" value="98"/>', chst_delete_record(102421, {**CLAUSURA, "stgn": 98}))
        self.assertNotIn('<null id="stgn"/>', chst_delete_record(102421, {**CLAUSURA, "stgn": 98}))

    def test_without_stage(self):
        self.assertIn('<null id="stgn"/>', chst_delete_record(102421, CLAUSURA))


class EmptyGames(unittest.TestCase):
    """A row of the port with games or goals empty stopped the first build."""
    ROW = {"year": "1994", "yror": "0", "clid": str(1254 * MULT), "divi": str(135973 * MULT), "trib": "false", "onln": "false", "ytht": "false",
           "hsfl": "0", "join": (1900, 1, 1), "leav": (1900, 1, 1), "cash": None, "apps": "7", "gols": "2"}

    def test_stay_empty(self):
        out = history_records(5, [{**self.ROW, "apps": None, "gols": None}], {})
        self.assertEqual(sum('<null id="value"/>' in r for r in out), 2)

    def test_known_values_as_before(self):
        self.assertFalse(any('<null id="value"/>' in r for r in history_records(5, [self.ROW], {})))


class TwoTournaments(unittest.TestCase):
    """FM24's table of 2002/03: River 3rd in the Apertura and 1st in the Clausura; Aldosivi's position is 255, unknown."""
    ROWS = [{"team_index": 1, "comp_index": 1, "year": 2003, "posi": 3}, {"team_index": 1, "comp_index": 1, "year": 2003, "posi": 1},
            {"team_index": 1, "comp_index": 1, "year": 2004, "posi": 8}, {"team_index": 2, "comp_index": 2, "year": 2003, "posi": 255}]
    TEAMS, COMPS = {1: 94, 2: 108510}, {1: 102421, 2: 108509}

    def test_the_last_one_played(self):
        self.assertEqual(season_tables(self.ROWS, self.TEAMS, self.COMPS, {}, True), {94: (102421, 1)})

    def test_one_table_a_season(self):
        self.assertEqual(season_tables(self.ROWS, self.TEAMS, self.COMPS, {}), {94: (102421, 3)})


class RetiredNumbers(unittest.TestCase):
    ENTRY = b"\xff\0\0\0\xff\0\0\0\0\0"

    def test_rows(self):                                    # Godoy Cruz 18 (nobody named, reason 1), Racing 22 Diego Milito
        self.assertEqual(number_lists(self.ENTRY + b"\x01\x12\xff\xff\xff\xff\x01", {})[0][1], [(18, None, 1)])
        self.assertEqual(number_lists(self.ENTRY + b"\x01\x16\x05\0\0\0\x04", {5: 950089})[0][1], [(22, 950089, 4)])

    def test_a_person_that_does_not_exist(self):
        self.assertEqual(number_lists(self.ENTRY + b"\x01\x16\x05\0\0\0\x04", {}), [])

    def test_no_start(self):
        self.assertEqual(club_starts(b"\0" * 40, {}), {})


class Cm0304Divisions(unittest.TestCase):
    """Argentina in CM 03/04 (2026-12-28): 71 first division, 72 second; Olimpo 108542 and Huracán 88, relegated in 2003."""
    FIELDS = bytes.fromhex("0a14" "8813" "48000000" "47000000" "ffffffff" "10000000")          # Huracán's: 20th, 5000, 72, before 71

    def test_the_record_is_closed_by_the_club(self):
        data = self.FIELDS + b"\x01" * 30 + (88).to_bytes(4, "little") + self.FIELDS
        self.assertEqual(club_divisions(data, {88}), {88: (72, 71, 20, 5000)})
        self.assertEqual(club_divisions(data, {95}), {})

    def test_a_false_start_inside_a_record(self):                    # Grovfjord 1319: reputation 36,864
        inside = bytes.fromhex("0a0000904700000000000000ffffffff00000000")
        data = self.FIELDS + inside + b"\x01" * 15 + (1319).to_bytes(4, "little") + self.FIELDS
        self.assertEqual(club_divisions(data, {1319}), {1319: (72, 71, 20, 5000)})

    def test_compare(self):
        read = {95: (71, 71, 4, 5500), 82: (71, 71, 2, 8000), 108542: (71, 72, 0, 0), 88: (72, 71, 20, 5000), 1100: (22, 22, 8, 9000)}
        target = {95: "102421", 82: "102421", 108542: "102422", 88: "102421"}
        self.assertEqual(compare(target, read), [(71, "102421", [108542], [82, 95, 108542]), (72, "102421", [], [88])])


class HistoryDeletes(unittest.TestCase):
    """User's import of 2026-12-28: Rafaela's 2013 has orde 1 in the port and 2 in FM24; Luján de Cuyo's 160th place of 2017."""
    RAFAELA = {"year": 2013, "posi": 11, "teams": 20, "play": 19, "wins": 5, "draw": 8, "lost": 6, "gfor": 21, "gaga": 23, "poin": 23,
               "orde": 2, "competition": 102421}
    LUJAN = {"year": 2017, "posi": 160, "teams": 127, "play": 255, "wins": 255, "draw": 255, "lost": 255, "gfor": 65535, "gaga": 65535,
             "poin": 65535, "orde": None, "competition": 14037261}

    def built(self, club, row, clear=False):
        port = clubs.port_history_to_fm24(delete_record(club, row)).replace('<null id="orde"/>', '<integer id="orde" value="1"/>')
        with S.SourceFolder({"argentina_fm24_club_history.json": {str(club): {"delete": [row], **({"clear": True} if clear else {})}}}):
            kept, new = clubs.club_history_records("argentina", [port], collections.Counter())
            return (kept + new, refused_history_deletes("argentina", [port]), refused_history_deletes("argentina", kept + new))

    def test_the_orde_is_fm24s(self):
        records, before, now = self.built(102472, self.RAFAELA)
        self.assertEqual((len(records), before, now), (1, {102472 * S.MULT: [2013]}, {}))
        self.assertIn('<integer id="orde" value="2"/>', records[0])

    def test_position_over_127(self):
        records, before, now = self.built(951342, self.LUJAN, clear=True)
        self.assertEqual((len(records), before, now), (1, {951342 * S.MULT: [2017]}, {}))
        self.assertIn('<integer id="lsop" value="3"/>', records[0])
        self.assertIn('database_table_type" value="3"', records[0])


class FirstBuild(unittest.TestCase):
    """A new country has no FM13 data yet: the FM13 reader reads the built file."""
    def test_without_fm13(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(DB, "SRC_DIR", folder), mock.patch("builtins.print"):
            self.assertEqual(fm13_histories("argentina"), {})
            attributes.anchors.cache_clear()
            attributes.fm08_values.cache_clear()
            attributes.anchors("argentina")
            attributes.anchors.cache_clear()
            attributes.fm08_values.cache_clear()


if __name__ == "__main__":
    unittest.main()
