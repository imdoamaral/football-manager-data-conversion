"""Champions after 2003/04 (retro2003/fm24_comp_history.py): rows of FM24's installed database."""
import re
import unittest

from fmretro import fm21_club_history as F
from retro2003 import fm24_comp_history as C
from retro2003.silent_check import edition_flags


def row(year: int, chsy: int, chey: int, date: tuple[int, int, int] = (1, 1, 1900)) -> C.Row:
    return {"year": year, "chsy": chsy, "chey": chey, "dtdc": list(date), "pla": [None, None, None], "plwn": None, "yror": 0, "chtf": 0}


def years(comp: int, rows: list[C.Row], port_deletes_first: bool = False) -> list[int]:
    return [r["year"] for r in C.later(comp, rows, port_deletes_first)]


def clear(comp: int) -> str:
    return (f'<record><large id="db_unique_id" value="{comp * C.MULT}"/><unsigned id="property" value="{F.CHST_PROP}"/>'
            '<integer id="lsop" value="3"/></record>')


class Later(unittest.TestCase):
    def test_season_of_two_years(self):
        """Serie C1/A (34): 2002/03 stays, 2003/04 goes."""
        self.assertEqual(years(34, [row(2003, 2002, 2003), row(2004, 2003, 2004)]), [2004])

    def test_row_without_season(self):
        """CFA group (914522): 2000 / 2000 stored in rows of every year; written with the year of the edition. Its 2003 is 2002/03."""
        self.assertEqual([(r["year"], r["chsy"], r["chey"]) for r in C.later(914522, [row(2003, 2000, 2000), row(2004, 2000, 2000)], False)],
                         [(2004, 2004, 2004)])

    def test_played_in_august_2003(self):
        """The Community Shield (1301428) of 10 August 2003, whom the port keeps."""
        self.assertEqual(years(1301428, [row(2002, 2002, 2003, (11, 8, 2002)), row(2003, 2003, 2004, (10, 8, 2003))]), [2003])

    def test_calendar_year(self):
        """2003 by the month of the other editions: Supercopa do Brasil (February) stays, Trophée des Champions (July, August) and a league
        without dates (Sweden's Division 2) go; the port's own delete and Svenska Cupen's known final win."""
        first = row(2003, 2003, 2003)
        self.assertEqual(years(19106793, [first, row(2022, 2022, 2022, (20, 2, 2022))]), [2022])
        self.assertEqual(years(109288, [first, row(2021, 2021, 2021, (1, 8, 2021))]), [2003, 2021])
        self.assertEqual(years(54, [first]), [2003])
        self.assertEqual(years(19106793, [first, row(2022, 2022, 2022, (20, 2, 2022))], True), [2003, 2022])
        self.assertEqual(years(1301424, [first, row(2021, 2021, 2021, (30, 5, 2021))]), [2003, 2021])


class TitleFlags(unittest.TestCase):
    """The columns of a delete, as the deletes of the port and of the 2007/08 database have them for the same rows of FM24."""
    def columns(self, chtf: int, cdnf: bool = False) -> dict[str, str]:
        record = F.chst_delete_record(120798, {**row(2020, 2019, 2020), "chtf": chtf, "cdnf": cdnf})
        self.assertEqual(edition_flags([record]), [])
        return {k: v for k, v in re.findall(r'id="(chtf|hjtw|cnod|cdnt|sing|acro|cdnf)" value="(\w+)"', record) if v not in ("false", "0")}

    def test_columns(self):
        """Challenge Cup 2020 (shared) and 2021 (not played), Ligue 1 2020 (not finished), Serie D 2020 (both), Apertura 2020 (102421)."""
        self.assertEqual(self.columns(5), {"chtf": "4", "acro": "true", "hjtw": "true"})
        self.assertEqual(self.columns(12), {"chtf": "4", "acro": "true", "cdnt": "true"})
        self.assertEqual(self.columns(4, True), {"chtf": "4", "acro": "true", "cdnf": "true"})
        self.assertEqual(self.columns(12, True), {"chtf": "4", "acro": "true", "cdnt": "true", "cdnf": "true"})
        self.assertEqual(self.columns(10), {"chtf": "2", "sing": "true", "cdnt": "true"})
        self.assertEqual(self.columns(16), {"chtf": "16"})

    def test_old_form_is_found(self):
        record = F.chst_delete_record(120798, {**row(2021, 2020, 2021), "chtf": 4}).replace('"chtf" value="4"', '"chtf" value="12"')
        self.assertEqual(edition_flags([record]), [(120798, 2021)])


class Left(unittest.TestCase):
    INSTALLED = {34: [row(2003, 2002, 2003), row(2004, 2003, 2004), row(2005, 2004, 2005)]}

    def test_untouched_competition(self):
        self.assertEqual(C.left("italy", [], self.INSTALLED), {34: [2004, 2005]})

    def test_deleted_rows(self):
        records = [F.chst_delete_record(34, r) for r in C.later(34, self.INSTALLED[34], False)]
        self.assertEqual(C.left("italy", records[:1], self.INSTALLED), {34: [2005]})
        self.assertEqual(C.left("italy", records, self.INSTALLED), {})

    def test_cleared_list(self):
        self.assertEqual(C.left("italy", [clear(34)], self.INSTALLED), {})

    def test_cleared_and_deleted_in_the_port(self):
        """National League North (5123054): the build replaces the port's clear too, so every later row is needed."""
        delete = F.chst_delete_record(5123054, row(2021, 2020, 2021))
        deleted, cleared = C.history_edits([clear(5123054), delete])
        self.assertIn(5123054, C.competitions("england", deleted, cleared))
        self.assertNotIn(5123054, C.competitions("england", {}, cleared))


if __name__ == "__main__":
    unittest.main()
