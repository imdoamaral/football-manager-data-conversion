"""Cases found while Germany was prepared (2026-12-28)."""
import collections
import os
import tempfile
import unittest

from fmretro import fm21_save_reader as R
from retro2003 import silent_check as Q
from retro2003.layer import club_lists as C
from retro2003.layer.checks import absent_club_persons, roster_clubs
from retro2003.layer.port import possible_old_date, port_record
from retro2003.layer.positions import natural_position_first, positions_of_non_players, without_positions_of_non_players
from retro2003.layer.records import port_pnrs_to_fm24
from tests import records as S

SCHNITZLER = 1174314412292751535
SACHSEN_LEIPZIG, KARLSRUHE = 35105532, 931


def wrong_birth_date():
    """As in the port: the first record sets day 177, the next one corrects it and names it as the old value."""
    wrong = S.date(SCHNITZLER, "Pdob", 1900, 12, 177)
    right = S.date(SCHNITZLER, "Pdob", 2004, 4, 14)
    old = R.re.search(r'<date id="odvl"[^>]*/>', right)
    return wrong, right.replace(old[0], '<date id="odvl" day="177" month="12" year="1900" time="0"/>')


class ImpossibleDate(unittest.TestCase):
    """René Schnitzler, Leverkusen II: day 177 of month 12 of 1900 stopped the reader of the FM23 save."""

    def test_reader_keeps_the_corrected_one(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "germany.xml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(wrong_birth_date()) + "\n")
            self.assertEqual(R.read_patch_persons(path)[0][SCHNITZLER]["Pdob"], "2004-04-14")

    def test_old_value_of_the_file(self):
        right = wrong_birth_date()[1]
        self.assertEqual(Q.impossible_dates([right]), [(SCHNITZLER, "177/12/1900")])
        written = possible_old_date(right)
        self.assertEqual(Q.impossible_dates([written]), [])
        self.assertIn('<date id="new_value" day="14" month="4" year="2004"', written)
        self.assertIn('<date id="odvl" day="1" month="1" year="1900"', written)
        self.assertEqual(possible_old_date(S.CONTRACT_END), S.CONTRACT_END)


class SameRandomId(unittest.TestCase):
    """801327086: an achievement of Bayern's cup of 2006 and the birth city of somebody else. The old value of one went to the other."""

    def test_only_the_record_it_came_from(self):
        rid = S.re.search(r'db_random_id" value="(\d+)"', S.HISTORY_CLUB)[1]
        uid = S.re.search(r'db_unique_id" value="(\d+)"', S.HISTORY_CLUB)[1]
        old = '<record id="olvl">original</record>'
        for owner, prop, restored in ((uid, S.fourcc("Plhs"), 1), (uid, S.fourcc("Pcbi"), 0), ("5", S.fourcc("Plhs"), 0)):
            stats = collections.Counter()
            port_record(S.HISTORY_CLUB, {(rid, owner, prop): old}, frozenset(), stats)
            self.assertEqual(stats["port olvl dates restored from FM19"], restored, (owner, prop))


class ClubOutOfTheSave(unittest.TestCase):
    """LFV Sachsen Leipzig is in FM24's database and not in the save: its 24 players became free agents."""

    def test_players_stay(self):
        self.assertIn(SACHSEN_LEIPZIG, roster_clubs("germany"))
        contract = S.CONTRACT.replace('id="Ttea" value="43204872"', f'id="Ttea" value="{SACHSEN_LEIPZIG}"')
        gone = S.CONTRACT.replace('id="Ttea" value="43204872"', f'id="Ttea" value="121187"')
        with S.SourceFolder({"fm24_club_ids.json": [931]}):
            self.assertEqual(absent_club_persons([contract], "germany"), {})
            self.assertEqual(list(absent_club_persons([gone], "germany").values()), [121187])

    def test_country_without_a_list(self):
        self.assertEqual(roster_clubs("atlantis"), set())


class GoalkeeperOverAnotherProfile(unittest.TestCase):
    """The port made Christian Schwend, goalkeeper of Unterhaching, out of Patrick Milchraum's record: wing back 20, then goalkeeper 20."""

    def last_values(self, *rows):
        out = natural_position_first([S.number(2202398663762034370, f, v) for f, v in rows], collections.Counter())
        return {int(S.re.search(r'property" value="(\d+)"', r)[1]).to_bytes(4, "big").decode(): int(S.re.search(r'"new_value" value="(\d+)"', r)[1])
                for r in out}

    def test_the_position_written_last(self):
        self.assertEqual(self.last_values(("Pwbl", 20), ("Pmls", 20), ("Pgoa", 20)), {"Pgoa": 20, "Pwbl": 0, "Pmls": 0})

    def test_outfield_player_written_last(self):
        self.assertEqual(self.last_values(("Pgoa", 20), ("Pwbl", 20)), {"Pgoa": 0, "Pwbl": 20})


class FailedChanges(unittest.TestCase):
    """The six persons with failed changes of the first import (user, 2026-12-28); two of them passed after the merge."""

    def test_position_of_a_non_player(self):
        """Frank Rohde, manager of Chemnitz; a player keeps his."""
        rohde, player = 3945209805938146717, 5
        file = [S.number(rohde, "Ptyp", 1), S.number(rohde, "Pdce", 20), S.number(player, "Ptyp", 1), S.number(player, "Ptyp", 3), S.number(player, "Pdce", 20)]
        self.assertEqual(positions_of_non_players(file), [1])
        self.assertEqual(without_positions_of_non_players(file, collections.Counter()), [file[0], *file[2:]])

    def test_empty_second_nation(self):
        """Martin Przondziono: the port sets no nation, then Poland, on the same blank row."""
        poland = S.changed(S.SECOND_NATION, 1531992395281121106)
        empty = S.re.sub(r'<record id="value">.*?</record>', '<null id="value"/>', poland, count=1, flags=S.re.S)
        self.assertNotEqual(empty, poland)
        stats = collections.Counter()
        self.assertIsNone(port_pnrs_to_fm24(empty, stats))
        written = port_pnrs_to_fm24(poland, stats).split("\n\t\t<record>")
        written = [written[0]] + ["\t\t<record>" + r for r in written[1:]]
        self.assertEqual(Q.second_nation_set_twice(written), [])
        self.assertEqual(Q.second_nation_set_twice([written[0], *written]), [1531992395281121106])


class LegendTwiceInFm24(unittest.TestCase):
    """Rainer Schütterle, not in the file, is in Karlsruhe's legends with 95 and with 80. One stays when the list is written anew."""

    def rows(self, *names):
        legend = {"club": KARLSRUHE, "list": "legend", "rrea": 1, "cnst": 0}
        ids = {"Rainer Schütterle": 3600912, "Oliver Kahn": 51}
        sources = {"germany_fm24_legends.json": [{**legend, "person": ids[n], "stage_name": n, "ratio": r} for n, r in names],
                   "germany_fm24_club_relations.json": {"rows": [], "rivals": {}, "seasons": {}},
                   "germany_fm13_careers.json": {}, "germany_fm13.json": {"1270587255283826674": {"fm13_id": 51}}}
        file = [S.text(1270587255283826674, "Pfna", "Oliver"), S.text(1270587255283826674, "Psna", "Kahn")]
        with S.SourceFolder(sources):
            return C.legend_records("germany", file, collections.Counter())

    def test_once(self):
        res = self.rows(("Rainer Schütterle", 95), ("Rainer Schütterle", 80), ("Oliver Kahn", 70))
        self.assertEqual(sum(f'"Pers" value="{3600912 * S.MULT}"' in r for r in res), 1)
        self.assertFalse(any('<integer id="value" value="80"/>' in r for r in res))

    def test_no_reason_to_write_the_list(self):
        self.assertEqual(self.rows(("Rainer Schütterle", 95), ("Rainer Schütterle", 80)), [])


if __name__ == "__main__":
    unittest.main()
