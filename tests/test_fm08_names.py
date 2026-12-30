"""Persons no source names (retro2003/fm08_names.py): in the file with FM 2008's name, unless the port has them under another id."""
import collections
import datetime
import unittest

from retro2003 import cm0304_history
from retro2003 import fm08_names as Q
from retro2003.layer import identity, persons
from tests import records as S

EMERSON, THOMAS, WATTS = 308073, 108294, 2005865
P08 = {EMERSON: {"Pfna": "Emerson", "Psna": "Pereira da Silva", "Pcna": "Emerson Pereira", "dob": "1973-08-21"},
       THOMAS: {"Pfna": "Stephen", "Psna": "Thomas", "Pcna": None, "dob": "1979-06-23"},
       WATTS: {"Pfna": "Julian", "Psna": "Watts", "Pcna": None, "dob": "1971-03-17"}}
STEVE_THOMAS, OTHER_WATTS = 2198323873669496231, 1819751463196606486          # their copies in the port
PLAYER, PERSON = 2, 34317922574396408


def named(uid, first, surname, *born):
    return [S.text(uid, "Pfna", first), S.text(uid, "Psna", surname), S.date(uid, "Pdob", *born)]


class Names(unittest.TestCase):
    SOURCE = [S.date(EMERSON * S.MULT, "Pdob", 1992, 8, 21), S.date(THOMAS * S.MULT, "Pdob", 1998, 6, 23),
              S.date(WATTS * S.MULT, "Pdob", 1990, 3, 17)]
    COPIES = named(STEVE_THOMAS, "Steve", "Thomas", 1998, 6, 23) + named(OTHER_WATTS, "Julian", "Watts", 1990, 3, 17) + \
        named(2216755356366437832, "Robert", "Malm", 1992, 8, 21)               # Emerson's birth date, another person

    def found(self, port, source=None, saved=()):
        return set(Q.names_for(set(P08), Q.persons(source or self.SOURCE), Q.persons(port), P08, set(saved)))

    def test_the_three_cases(self):
        self.assertEqual(self.found(self.COPIES), {EMERSON})

    def test_copy_the_port_deletes_or_empties(self):
        gone = self.COPIES + [S.number(STEVE_THOMAS, "DELE", 0), S.number(OTHER_WATTS, "Ptyp", 5)]
        self.assertEqual(self.found(gone), {EMERSON, THOMAS, WATTS})

    def test_same_full_name_a_year_apart(self):
        """Bertrand Cozic (5119291): 18 May 1978, his copy 15 May 1979."""
        self.assertEqual(self.found(self.COPIES + named(PERSON, "Emerson", "Pereira da Silva", 1993, 1, 2)), set())
        self.assertEqual(self.found(self.COPIES + named(PERSON, "Emerson", "Pereira da Silva", 1995, 1, 2)), {EMERSON})

    def test_another_birth_date_or_a_name_elsewhere(self):
        self.assertEqual(self.found(self.COPIES, [S.date(EMERSON * S.MULT, "Pdob", 1993, 8, 21)]), set())
        self.assertEqual(self.found(self.COPIES, self.SOURCE + [S.text(EMERSON * S.MULT, "Psna", "Pereira")]), set())
        self.assertEqual(self.found(self.COPIES, saved=[EMERSON]), set())


class Career(unittest.TestCase):
    """CM 03/04 has Emerson under the same id: his career is taken, though he is a base person."""

    def test_base_person_the_build_creates(self):
        uid, name = EMERSON * S.MULT, ("Emerson", "Pereira da Silva", "Emerson Pereira")
        file, cm = {uid: (*name, datetime.date(1973, 8, 21))}, {EMERSON: {"birth": "1973-08-21", "names": name}}
        known = {uid: [EMERSON]}
        self.assertEqual(cm0304_history.pairs(file, cm, known), {})
        self.assertEqual(cm0304_history.pairs(file, cm, known, {uid}), {uid: (EMERSON, "id of the FM 2008 / FM13 pair")})


class Build(unittest.TestCase):
    """layer.identity.create_absent_persons: Emerson is created with name and nation, a nameless one with a copy is dropped."""

    def setUp(self):
        for state in (persons.ORPHAN_ABSENT, identity.ABSENT_CREATED, identity.SQUAD_MISSING):
            before = state.copy()
            self.addCleanup(lambda s=state, b=before: (s.clear(), s.update(b)))
            state.clear()
        persons.ORPHAN_ABSENT.update({EMERSON, WATTS})

    def build(self, names):
        file = [S.number(u * S.MULT, p, v) for u in (EMERSON, WATTS) for p, v in (("Ptyp", PLAYER), ("PCAB", 133))]
        files = {"fm19_save_persons.json": {}, "empty_db_deleted.json": [], "save_nationality.json": {}}
        if names is not None:
            files["brazil_fm08_names.json"] = names
        with S.SourceFolder(files):
            return identity.create_absent_persons("brazil", file, collections.Counter())

    def test_created_with_the_name_of_fm08(self):
        out = self.build({str(EMERSON): {**{k: P08[EMERSON][k] for k in ("Pfna", "Psna", "Pcna")}, "Pnti": 1651}})
        self.assertFalse([r for r in out if str(WATTS * S.MULT) in r])
        self.assertIn(f'value="{S.fourcc("ADDR")}"', out[0])
        self.assertIn('<unsigned id="dcty" value="2"/>', out[0])
        texts = {k: S.new_value(r) for r in out for k in ("Pfna", "Psna", "Pcna") if f'"property" value="{S.fourcc(k)}"' in r}
        self.assertEqual(texts, {k: P08[EMERSON][k] for k in ("Pfna", "Psna", "Pcna")})
        nation = [r for r in out if f'"property" value="{S.fourcc("Pnti")}"' in r]
        self.assertEqual(len(nation), 1)
        self.assertIn(f'<large id="Nnat" value="{1651 * S.MULT}"/>', nation[0])

    def test_nobody_without_the_names(self):
        self.assertEqual(self.build(None), [])


if __name__ == "__main__":
    unittest.main()
