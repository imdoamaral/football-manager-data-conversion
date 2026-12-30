"""One decision per player for the careers (retro2003/layer/one_career.py) against the steps it stands for: the records must be the same.
The players are those of the steps' own tests: Alex Mineiro, Alexandre, Fernandinho, with the rows they have in the sources."""
import collections
import unittest
from unittest import mock

from fmretro.person_builder import Builder
from retro2003.layer import career_trust as T
from retro2003.layer import one_career as O
from retro2003.layer.career_gaps import MULT
from retro2003.layer.careers import history_rows
from retro2003.layer.records import to_fm24
from tests.records import number
from tests.test_installed_careers import CLUBS, FERNANDINHO, FM24_CAREER, MINEIRO, MINEIRO_FM08, rows

UID = 4046432018830621831


def career(uid, *seasons):
    b = Builder(uid)
    for row, yror in history_rows(rows(*seasons), 2004):
        b.history_row(row, yror)
    return [to_fm24(r) for r in b.out]


def contract(uid, club):
    return number(uid, "Pcti", 0).replace('<integer id="new_value" value="0"/>',
                                          f'<record id="new_value"><large id="Ttea" value="{club * MULT}"/></record>')


def sources(**given):
    empty = {k: {} for k in ("fm08", "fm13", "cm0304", "cm0304_as_read")}
    return O.Sources(**{**empty, "clubs": CLUBS, "installed_clubs": CLUBS, "young": frozenset(), **given})


def decided(out, **given):
    """(records written, the seasons the career ends with)."""
    people = O.gather(out)
    with mock.patch.object(O, "sources", lambda country: sources(**given)):
        written = O.decide("brazil", out, collections.Counter())
    after = O.gather(out + written)
    return written, {u: sorted(p.seasons) for u, p in after.items()}, people


class OneCareer(unittest.TestCase):
    CLUB = MINEIRO[0][1]

    def player(self, *seasons, uid=UID):
        return [number(uid, "PCAB", 120), contract(uid, self.CLUB), *career(uid, *seasons)]

    def test_what_is_gathered(self):
        p = O.gather(self.player(*MINEIRO))[UID]
        self.assertEqual((p.player, p.club, p.listed, sorted(p.seasons)), (True, self.CLUB, True, MINEIRO))

    def test_seasons_of_fm08(self):
        written, after, _ = decided(self.player(*MINEIRO), fm08={UID: MINEIRO_FM08})
        self.assertEqual([x[0] for x in after[UID]], list(range(1994, 2003)))
        self.assertTrue(written)

    def test_the_memory_is_what_the_records_make(self):
        """What a rule sees after another one is what the replay of the file with the new records gives."""
        out = self.player((1996, 321, 14, 4), (1998, 340, 19, 4))
        s = sources(fm08={UID: rows((1996, 321, 14, 4), (1997, 321, 7, 1), (1998, 340, 19, 4))}, fm13={UID: rows((1995, 340, 255, 255),
                    (1996, 321, 15, 4), (1998, 340, 19, 4))})
        p = O.gather(out)[UID]
        for rule in (O.empty_career, O.right_years, O.earlier_seasons, O.seasons_inside, O.seasons_of_fm08):
            rule(p, s, collections.Counter())
        self.assertEqual(sorted(p.seasons, key=str), sorted(O.gather(out + p.written)[UID].seasons, key=str))
        self.assertEqual({x[0] for x in p.seasons}, {1995, 1996, 1997, 1998})
        self.assertIn((1996, 321, 15, 4), p.seasons)

    def test_fm24_career_kept_out(self):
        uid = FERNANDINHO * MULT
        with mock.patch.object(O.installed_careers, "installed_careers", lambda ids: {FERNANDINHO: FM24_CAREER} if FERNANDINHO in ids else {}):
            _, after, _ = decided(self.player(uid=uid))
        self.assertEqual(after[uid], [(2003, self.CLUB, None, None)])

    def test_nothing_to_do_writes_nothing(self):
        self.assertEqual(decided(self.player(*MINEIRO), fm08={UID: rows(*MINEIRO)})[0], [])

    def test_a_club_lost_after_the_choice(self):
        """Adauto Neto (Brazil), Ian Woan (England), 2026-12-29: at a club when his career was chosen, without one at the end."""
        fm13 = {UID: rows((2001, self.CLUB, 7, 1))}
        with mock.patch.object(O, "sources", lambda country: sources(fm13=fm13)):
            _, early = O.for_the_lists("brazil", self.player())
            later = [number(UID, "PCAB", 120)]
            written = O.decide("brazil", later, collections.Counter(), early=early)
        self.assertEqual(O.gather(later + written)[UID].seasons, [(2001, self.CLUB, 7, 1)])

    def test_the_lists_see_only_the_careers_of_who_has_none(self):
        with mock.patch.object(O, "sources", lambda country: sources(fm08={UID: MINEIRO_FM08})):
            self.assertEqual(O.for_the_lists("brazil", self.player(*MINEIRO)), ([], {}))


class Way(unittest.TestCase):
    def test_only_denmark_has_the_criterion(self):
        self.assertEqual(O.way("denmark", []), (True, True))
        self.assertEqual(O.way("greece", []), (True, True))
        self.assertEqual(O.way("scotland", []), (True, True))
        self.assertEqual(O.way("sweden", []), (False, False))
        self.assertEqual(O.way("denmark", ["--career-steps"]), (False, False))
        self.assertEqual(O.way("denmark", ["--one-career"]), (True, False))


class Trust(unittest.TestCase):
    """Players of Denmark's file, 2026-12-29, with the rows of the port and of the sources."""
    CLUBS = {428569, 526, 2142, 480, 505, 699, 1147, 542, 496, 523}

    def decide(self, own, fm13=(), fm08=(), cm0304=()):
        numbers, added = T.decide(own, rows(*fm13), rows(*fm08), rows(*cm0304), self.CLUBS)
        return numbers, sorted((r["year"], r["Ttea"], r["apps"], r["goals"]) for r in added)

    def test_the_numbers_of_the_season_before(self):
        """2769402645317321813: the port has the 18 games of 2001 in 2000, and lacks 2001 at Vejle."""
        theirs = [(2000, 2142, 17, 1), (2001, 2142, 18, 4), (2001, 526, 2, 0), (2002, 526, 17, 0)]
        numbers, added = self.decide([(2002, 526, 17, 0), (2001, 526, 2, 0), (2000, 2142, 18, 4)], theirs, theirs, theirs)
        self.assertEqual((numbers, added), ([((2000, 2142, 18, 4), (17, 1))], [(2001, 2142, 18, 4)]))

    def test_a_correction_is_not_written_beside_the_same_season(self):
        """2407215380459848725: the port has all his seasons one year early; two of them alone would be there twice."""
        theirs = [(1999, 526, 32, 22), (2000, 480, 9, 2)]
        self.assertEqual(self.decide([(1998, 526, 32, 22), (1999, 526, 8, 3), (1999, 480, 9, 2), (2000, 480, 19, 8)], (), theirs, theirs)[0], [])

    def test_two_against_two_leave_the_file(self):
        self.assertEqual(self.decide([(2001, 526, 18, 6)], [(2001, 526, 16, 6)], [(2001, 526, 16, 6)], [(2001, 526, 18, 6)]), ([], []))

    def test_no_games_in_cm0304_is_unknown(self):
        """1475704061346612307: 0 games and 17 goals."""
        self.assertEqual(self.decide([], cm0304=[(1990, 523, 0, 17), (1991, 523, 0, 0)])[1], [(1990, 523, 255, 17), (1991, 523, 255, 255)])

    def test_most_voices_choose_the_club(self):
        self.assertEqual(self.decide([], [(2001, 526, 5, 0)], [(2001, 2142, 7, 1)], [(2001, 2142, 7, 1)])[1], [(2001, 2142, 7, 1)])

    def test_a_source_that_does_not_know_the_player_is_not_heard(self):
        self.assertEqual(self.decide([(2001, 526, 18, 6), (2002, 526, 3, 0)], [(2000, 480, 9, 2), (2001, 480, 5, 0)]), ([], []))


if __name__ == "__main__":
    unittest.main()
