"""Cases of Mexico (2027-01-01): affiliations the port writes as a whole list."""
import collections
import unittest

from retro2003.layer import affiliations as A
from retro2003.layer import career_years

MULT = 2 ** 32 + 1
TAPATIO, MONTERREY = 5661013, 1257


def whole_list(year: int) -> str:
    """The port's record of Tapatío, without the options of the row."""
    return f'''\t\t<record>
\t\t\t<integer id="database_table_type" value="3"/>
\t\t\t<large id="db_unique_id" value="{TAPATIO * MULT}"/>
\t\t\t<unsigned id="property" value="{A.CAFL}"/>
\t\t\t<list id="new_value">
\t\t\t\t<record>
\t\t\t\t\t<record id="affl">
\t\t\t\t\t\t<large id="Cclu" value="{MONTERREY * MULT}"/>
\t\t\t\t\t</record>
\t\t\t\t\t<boolean id="ismc" value="false"/>
\t\t\t\t\t<date id="start_date" day="1" month="6" year="{year}" time="0"/>
\t\t\t\t\t<date id="end_date" day="1" month="1" year="1900" time="0"/>
\t\t\t\t\t<integer id="type" value="4"/>
\t\t\t\t</record>
\t\t\t</list>
\t\t\t<integer id="version" value="3507"/>
\t\t\t<integer id="db_random_id" value="38530339"/>
\t\t</record>'''


class WholeListOfAffiliations(unittest.TestCase):
    """Tapatío, Guadalajara's, is a reserve team of Monterrey from 2021 on in the port."""

    def test_later_than_the_season(self):
        stats = collections.Counter()
        self.assertEqual(A.drop_later_lists([whole_list(2021)], stats), [])
        self.assertEqual(sum(stats.values()), 1)

    def test_sets_on_its_rows(self):
        """Tapatío: Monterrey (2021) → Guadalajara goes with the list; América Coapa's set on its row without a date stays."""
        def column(year: int) -> str:
            return whole_list(year).replace('<list id="new_value">', '<integer id="lsop" value="1"/><record id="olvl">').replace("</list>", "</record>")
        stats = collections.Counter()
        self.assertEqual(A.drop_later_lists([whole_list(2021), column(2021), column(1900)], stats), [column(1900)])
        self.assertEqual(A.drop_later_lists([column(2021)], stats), [column(2021)])

    def test_of_the_season_or_without_a_date_stays(self):
        for year in (1900, 2003):
            self.assertEqual(len(A.drop_later_lists([whole_list(year)], collections.Counter())), 1)

    def test_no_operation_is_no_clear(self):
        self.assertIsNone(A._operation(whole_list(2021)))


class YearsOfBlanco(unittest.TestCase):
    """FM13 has the file's years of Cuauhtémoc Blanco; FM 2008 and CM 03/04 have two of his first seasons a year later (América, 1253)."""
    OWN = [(1992, 1253, 12, 0), (1993, 1253, 14, 0), (1994, 1253, 28, 6), (1995, 1253, 32, 0), (1996, 1253, 27, 9)]
    LATER = {(1993, 1253, 12, 0), (1994, 1253, 4, 0), (1995, 1253, 28, 6), (1996, 1253, 29, 5)}

    def test_no_second_row_beside_one_a_source_has(self):
        self.assertEqual(career_years.right_years(self.OWN, [set(self.OWN), self.LATER, self.LATER]), {})

    def test_without_that_source_they_move(self):
        self.assertEqual(career_years.right_years(self.OWN, [set(), self.LATER, self.LATER])[2], 1995)


if __name__ == "__main__":
    unittest.main()
