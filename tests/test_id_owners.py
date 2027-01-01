"""An id of CM 03/04 that FM24 gives to somebody else (Sweden, 2026-12-31): Daniel Edfalk had the favourite club of Oscar Wretling."""
import unittest
from unittest import mock

from retro2003 import silent_check
from retro2003.layer import id_owners
from retro2003.layer.records import MULT, to_fm24
from fmretro.person_builder import Builder

EDFALK = 6411027


class Owner(unittest.TestCase):
    def test_somebody_else(self):
        self.assertTrue(id_owners.is_another("Daniel Edfalk", "1979-04-10", ("Oscar", "Wretling", None, None), "1987-10-14"))
        self.assertTrue(id_owners.is_another("Daniel Edfalk", "1979-04-10", (None, None, None, None), "1987-10-14"))

    def test_the_same_person(self):
        """A birth date read or corrected otherwise, a first name in another form, a nameless record of the same year."""
        for person, birth, names, born in (("André Oliveira Lima (André)", "1981-06-01", ("André", "Oliveira de Lima", None, None), "1985-04-20"),
                                           ("Michael Williamson", "1983-11-14", ("Mike", "Williamson", None, None), "1983-11-08"),
                                           ("Andrew Hall", "1986-10-28", (None, None, None, None), "1986-01-25"),
                                           ("Giorgos Podaras", "1972-10-03", (None, None, None, None), "1972-10-03"),
                                           ("Juuso Ollikainen", "1981-12-25", (None, None, None, None), "1991-12-25")):
            self.assertFalse(id_owners.is_another(person, birth, names, born), person)


class DataLeftOut(unittest.TestCase):
    CLUBS = [{"list": "Pfvc", "club": 610653, "leve": 100, "rrea": 2}]

    def test_the_key_stays_empty(self):
        data = {str(EDFALK): self.CLUBS, "1859": self.CLUBS, str(EDFALK * MULT): self.CLUBS}
        with mock.patch.object(id_owners, "another_s", return_value=frozenset({EDFALK})):
            self.assertEqual(id_owners.without_another_s("sweden", data), {**data, str(EDFALK): []})

    def test_check(self):
        b = Builder(EDFALK * MULT)
        b.list_row("Pfvc", {"club": 610653, "leve": 100, "rrea": 2}, last=("club",))
        records, owners = [to_fm24(r) for r in b.out], {str(EDFALK): {"clubs": self.CLUBS}}
        self.assertEqual(silent_check.data_of_another(records, {EDFALK}, owners), [(EDFALK * MULT, 610653)])
        self.assertEqual(silent_check.data_of_another(records, set(), owners), [])


if __name__ == "__main__":
    unittest.main()
