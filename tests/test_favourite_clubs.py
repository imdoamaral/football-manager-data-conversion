"""FM24's favourite clubs of whom the port created again (user, 2026-12-28)."""
import collections
import struct
import unittest

from fmretro import person_builder as PB
from retro2003.fm24_db_reader import club_rows
from retro2003.layer.favourite_clubs import completed, deleted_clubs, fm24_clubs, missing_clubs
from tests import records as S

MASCHERANO, RIVER, BOCA, LIVERPOOL, BARCELONA, REAL_MADRID = 875097514090864000, 94, 82, 676, 1708, 1736
ABBONDANZIERI, ACADEMY = 3100177, 2000119831


def club(lst, number, level, reason=0):
    return {"list": lst, "club": number, "leve": level, "rrea": reason}


def in_file(lst, number, level):
    b = PB.Builder(MASCHERANO)
    b.list_row(lst, {"club": number, "leve": level}, last=("club",))
    return b.out


FM24 = {str(MASCHERANO): {"clubs": [club("Pfvc", RIVER, 100, 1), club("Pfvc", BARCELONA, 70, 2), club("Pdsc", REAL_MADRID, 75)]}}


class Clubs(unittest.TestCase):
    def test_joins_what_he_has(self):
        records = in_file("Pfvc", RIVER, 100) + in_file("Pfvc", LIVERPOOL, 75)
        self.assertEqual([x["club"] for x in missing_clubs(records, FM24)[MASCHERANO]], [BARCELONA, REAL_MADRID])
        out = fm24_clubs(records, collections.Counter(), FM24)
        self.assertEqual(out[:len(records)], records)
        self.assertEqual(missing_clubs(out, FM24), {})

    def test_the_file_wins_over_the_other_list(self):
        left = missing_clubs(in_file("Pdsc", BARCELONA, 50), FM24)[MASCHERANO]
        self.assertNotIn(BARCELONA, [x["club"] for x in left])

    def test_never_dislikes_his_own_club(self):
        b = PB.Builder(MASCHERANO)
        b.ref("Pcti", "Ttea", BOCA)
        self.assertEqual(missing_clubs(b.out, {str(MASCHERANO): {"clubs": [club("Pdsc", BOCA, 100)]}}), {})

    def test_whoever_keeps_the_id_is_left_to_the_other_rule(self):
        self.assertEqual(missing_clubs([S.number(1157 * S.MULT, "PCAB", 100)], {"1157": FM24[str(MASCHERANO)]}), {})

    def test_retired_who_keeps_the_id(self):
        """Abbondanzieri (retired, in no save), Boca Juniors in the file and one more club in FM24's database."""
        b = PB.Builder(ABBONDANZIERI * S.MULT)
        b.list_row("Pfvc", {"club": BOCA, "leve": 100}, last=("club",))
        fm24 = {str(ABBONDANZIERI): {"clubs": [club("Pfvc", BOCA, 90), club("Pfvc", ACADEMY, 100)]}}
        kept = {ABBONDANZIERI * S.MULT}
        self.assertEqual(missing_clubs(b.out, fm24, kept), {ABBONDANZIERI * S.MULT: [club("Pfvc", ACADEMY, 100)]})
        self.assertEqual(missing_clubs(b.out, fm24, kept, {(ABBONDANZIERI * S.MULT, "Pfvc"): {ACADEMY}}), {})

    def test_the_saves_rows_stay_and_are_completed(self):
        """Walter Samuel: the save's reading has no River and no Boca."""
        roma, boca, river = club("Pfvc", 1100, 80), club("Pfvc", BOCA, 75), club("Pdsc", RIVER, 60)
        read = {"9": [roma], "10": [roma]}
        self.assertEqual(completed(read, {9 * S.MULT: [roma, boca, river], 10 * S.MULT: [roma], 11 * S.MULT: [boca]}, {}),
                         {"9": [roma, boca, river], "10": [roma], "11": [boca]})

    def test_a_club_the_database_does_not_give_goes(self):
        wrong, right = club("Pfvc", 131, 75), club("Pfvc", 263, 75)
        self.assertEqual(completed({"201052": [wrong]}, {201052 * S.MULT: [right]}, {"201052": {"clubs": [right]}}), {"201052": [right]})

    def test_a_list_the_port_clears_stays_empty(self):
        clear = in_file("Pfvc", RIVER, 100)[0].replace('id="lsop" value="0"', 'id="lsop" value="3"')
        left = missing_clubs([clear], FM24, (), deleted_clubs([clear]))[MASCHERANO]
        self.assertEqual([x["list"] for x in left], ["Pdsc"])

    def test_the_ports_deletes(self):
        row = in_file("Pfvc", RIVER, 100)[-1]
        delete = row.replace('id="lsop" value="1"', 'id="lsop" value="2"')
        self.assertEqual(deleted_clubs([row]), {})
        self.assertEqual(deleted_clubs([delete]), {(MASCHERANO, "Pfvc"): {RIVER}})


class Reader(unittest.TestCase):
    def test_rows(self):
        """Mascherano's rows in FM24's database: a team-mate, Barcelona, and one that is no row of the database."""
        rows = [(462122, 8, 3, 1, 80, 79), (1282, 2, 1, 3, 70, 79), (1282, 0, 1, 3, 100, 255)]
        r = bytes(33) + bytes((1, len(rows))) + b"".join(struct.pack("<IIHBBBBBB", i, 0, why, t, k, lv, x, 0, 255) for i, why, t, k, lv, x in rows)
        self.assertEqual(club_rows(r, 0, {1282: BARCELONA}), [club("Pfvc", BARCELONA, 70, 2)])


if __name__ == "__main__":
    unittest.main()
