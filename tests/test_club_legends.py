"""The cut of the clubs' legends and icons (LEGEND_SINCE, retro2003/layer/club_lists.py)."""
import collections
import unittest

from retro2003.layer import club_lists as C
from tests import records as S

BRESCIA, BAGGIO = 1113, 1270587255283826674


def season(uid, club, year):
    """A row of the career, with what file_persons reads of it: the club and the year."""
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n'
            f'\t\t\t<unsigned id="property" value="{S.fourcc("Plhs")}"/>\n\t\t\t<record id="new_value">\n\t\t\t\t<record id="olvl">\n'
            f'\t\t\t\t\t<large id="Ttea" value="{club * S.MULT}"/>\n\t\t\t\t\t<integer id="year" value="{year}"/>\n'
            '\t\t\t\t</record>\n\t\t\t</record>\n\t\t</record>')


class LegendCut(unittest.TestCase):
    def linked(self, kind, year):
        """Is Roberto Baggio in Brescia's list when his first season there is year?"""
        sources = {"italy_fm24_legends.json": [{"club": BRESCIA, "person": 51, "stage_name": "Roberto Baggio", "ratio": 100,
                                                "list": kind, "rrea": 1, "cnst": 0}],
                   "italy_fm24_club_relations.json": {"rows": [], "rivals": {}, "seasons": {}},
                   "italy_fm13_careers.json": {}, "italy_fm13.json": {str(BAGGIO): {"fm13_id": 51}}}
        file = [S.text(BAGGIO, "Pfna", "Roberto"), S.text(BAGGIO, "Psna", "Baggio"), season(BAGGIO, BRESCIA, year)]
        with S.SourceFolder(sources):
            self.assertEqual(C.file_persons(file)[1], {(BAGGIO, BRESCIA): year})
            return any(f'"Pers" value="{BAGGIO}"' in r for r in C.legend_records("italy", file, collections.Counter()))

    def test_cut_is_2003_04(self):
        """Baggio, at Brescia since 2000/01, was in no list of the club (user, 2026-12-28)."""
        for kind in ("legend", "icon"):
            self.assertEqual([self.linked(kind, y) for y in (2000, 2002, 2003)], [True, True, False], kind)
