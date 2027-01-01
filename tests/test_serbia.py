"""Cases of Serbia (2027-01-01). The clubs of Montenegro in its divisions: tests/test_split.py."""
import collections
import unittest
from unittest import mock

from retro2003 import silent_check
from retro2003.layer import lost_clubs, refused_edits
from retro2003.layer.base_lists import deletes_only_lists_to_clear
from retro2003.layer.records import MULT, prop_id
from tests import records as S


def record(table: int, entity: int, prop: str, body: str) -> str:
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="{table}"/>\n\t\t\t<large id="db_unique_id" value="{entity * MULT}"/>\n'
            f'\t\t\t<unsigned id="property" value="{prop_id(prop)}"/>\n\t\t\t{body}\n\t\t</record>')


def operation(table: int, entity: int, prop: str, op: int, old: str = "") -> str:
    return record(table, entity, prop, f'<record id="new_value"><integer id="lsop" value="{op}"/></record>' + (f'<record id="olvl">{old}</record>' if old else ""))


class PlayerAddedTwice(unittest.TestCase):
    """Marko Boskovic: in the file born in 1982, in CM 03/04 in 1985. cm0304_find proposed him as missing, and his id was already the pair of the
    file's person."""
    BOSKOVIC, IN_THE_FILE, KIZIC = 5743151, 1190876824093376526, 132454

    def test_id_of_another_person(self):
        pairs = {"fm13": {self.IN_THE_FILE: self.BOSKOVIC, self.KIZIC * MULT: self.KIZIC}}
        self.assertEqual(silent_check.added_twice({self.BOSKOVIC, self.KIZIC}, pairs), [(self.BOSKOVIC, self.IN_THE_FILE, "fm13")])

    def test_own_pair_is_right(self):
        self.assertEqual(silent_check.added_twice({self.KIZIC}, {"cm0304_history": {self.KIZIC * MULT: self.KIZIC}}), [])


class EditsBeforeTheClear(unittest.TestCase):
    """Refused in the first import: Saša Kocić (132795), career as a non-player, and OFK Beograd (1951), debts."""

    def test_old_rows(self):
        for table, entity, prop, op in ((1, 132795, "Pnph", 1), (3, 1951, "Cdbt", 2)):
            edit, clear, add = (operation(table, entity, prop, x) for x in (op, 3, 0))
            own = operation(table, entity, prop, 1)
            self.assertEqual(refused_edits.edits_before_clear([edit, clear, add, own]), {0})
            self.assertEqual(refused_edits.edits_before_clear([add, own, clear]), set())          # the file's own row
            self.assertEqual(refused_edits.edits_before_clear([edit, add]), set())

    def test_same_id_in_another_table(self):
        self.assertEqual(refused_edits.edits_before_clear([operation(1, 1951, "Cdbt", 2), operation(3, 1951, "Cdbt", 3)]), set())


class LinkWithGraficar(unittest.TestCase):
    """Red Star (1955): the port edits FM23's link with Grafičar (5743879) and deletes it; FM24 has it as type 1."""
    RED_STAR, GRAFICAR, OTHER = 1955, 5743879, 5743000

    def link(self, op, team, kind):
        return operation(3, self.RED_STAR, "Cafl", op, f'<large id="Cclu" value="{team * MULT}"/><integer id="type" value="{kind}"/>')

    def test_cleared(self):
        edit, delete, add = self.link(1, self.GRAFICAR, 4), self.link(2, self.GRAFICAR, 3), operation(3, self.RED_STAR, "Cafl", 0)
        out = deletes_only_lists_to_clear([edit, delete, add], collections.Counter())
        self.assertEqual(len(out), 2)
        self.assertIn('id="lsop" value="3"', out[0])
        self.assertEqual(out[1], add)

    def test_edited_row_that_stays(self):
        kept = [self.link(1, self.OTHER, 4), self.link(2, self.GRAFICAR, 3), operation(3, self.RED_STAR, "Cafl", 0)]
        self.assertEqual(deletes_only_lists_to_clear(kept, collections.Counter()), kept)

    def test_check(self):
        links = {(self.RED_STAR, self.GRAFICAR): {1}}
        edit = self.link(1, self.GRAFICAR, 4)
        self.assertEqual(silent_check.other_affiliations([edit], links), [(self.RED_STAR, self.GRAFICAR, 4)])
        self.assertEqual(silent_check.other_affiliations([self.link(1, self.GRAFICAR, 1)], links), [])
        self.assertEqual(silent_check.other_affiliations([operation(3, self.RED_STAR, "Cafl", 3), edit], links), [])


class PlayerWithoutHisClub(unittest.TestCase):
    """Without a club in the day-one save: Iliev (CM 03/04 has him at Partizan), Grubješić (the port's game too), Mirković (rightly)."""
    ILIEV, GRUBJESIC, MIRKOVIC, PARTIZAN = 120752, 5749691, 824, 1952

    def player(self, uid, surname):
        return [record(1, uid, "Ptyp", '<integer id="new_value" value="2"/>'), record(1, uid, "PCAB", '<integer id="new_value" value="100"/>'),
                record(1, uid, "Psna", f'<string id="new_value" value="{surname}"/>')]

    def test_club_written(self):
        out = [*self.player(self.ILIEV, "Iliev"), *self.player(self.GRUBJESIC, "Grubješić"), *self.player(self.MIRKOVIC, "Mirković"),
               record(1, self.MIRKOVIC, "Pcti", '<null id="new_value"/>'), *self.player(4793, "Komljenovic")]
        port = {str(self.GRUBJESIC): {"contract": {"job": 11, "Ttea": self.PARTIZAN}}}
        cm = {self.ILIEV: {"Psna": "Iliev", "club": self.PARTIZAN}, self.MIRKOVIC: {"Psna": "Mirkovic", "club": self.PARTIZAN}}
        with S.SourceFolder({"serbia_fm23_persons.json": port}), mock.patch.object(lost_clubs, "cm_players", lambda: cm), \
                mock.patch.object(lost_clubs, "installed_clubs", lambda: frozenset({self.PARTIZAN})):
            new = lost_clubs.players_at_their_club("serbia", out, collections.Counter())
        self.assertEqual(new[:len(out)], out)
        self.assertEqual([(int(r.split('db_unique_id" value="')[1].split('"')[0]) // MULT, f'value="{self.PARTIZAN}"' in r) for r in new[len(out):]],
                         [(self.ILIEV, True), (self.GRUBJESIC, True)])


if __name__ == "__main__":
    unittest.main()
