"""Creation records the port writes after other records of the person (retro2003/layer/port.py)."""
import collections
import unittest

from retro2003.layer.port import creation_first

ANGELOPOULOS, OTHER = 1375550990281506061, 1457418654695718238       # GS Kallithea; Eleftheriadis, of the same file


def record(uid: int, prop: int) -> str:
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n'
            f'\t\t\t<unsigned id="property" value="{prop}"/>\n\t\t</record>')


def creation(uid: int) -> str:
    return ('\t\t<record>\n\t\t\t<integer id="database_table_type" value="55"/>\n\t\t\t<large id="db_unique_id" value="4294967297"/>\n'
            '\t\t\t<unsigned id="property" value="1094992978"/>\n\t\t\t<record id="new_value">\n'
            f'\t\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t\t<large id="db_unique_id" value="{uid}"/>\n\t\t\t</record>\n\t\t</record>')


class CreationFirst(unittest.TestCase):
    def test_moved_before_the_first_record(self):
        peth, name = record(ANGELOPOULOS, 1348826216), record(ANGELOPOULOS, 1348890209)
        other, stats = record(OTHER, 1348826216), collections.Counter()
        self.assertEqual(creation_first([other, peth, creation(ANGELOPOULOS), name], stats), [other, creation(ANGELOPOULOS), peth, name])
        self.assertEqual(sum(stats.values()), 1)

    def test_right_order_untouched(self):
        records = [creation(OTHER), record(OTHER, 1348826216)]
        self.assertIs(creation_first(records, collections.Counter()), records)


if __name__ == "__main__":
    unittest.main()
