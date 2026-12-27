"""Careers of the persons the port creates (retro2003/layer/port_history.py): three real ones that lost seasons, found in the game by
the user (Carboni, Valencia, 2026-12-27)."""
import unittest

from retro2003.layer.lists import replay_history
from retro2003.layer.port_history import lost_seasons, unnamed_operations, written_seasons
from retro2003.layer.records import MULT, port_history_to_fm24
from tests.port_careers import PERSONS, career

ROMA = 1100


def seasons(records):
    """{(year, club): games} of the career the records make."""
    rows = replay_history([port_history_to_fm24(r) for r in records])
    return {(int(r["year"]), int(r["clid"]) // MULT): int(r["apps"]) for r in rows}


def without_unnamed(records):
    left_out = unnamed_operations(records)
    return [r for n, r in enumerate(records) if n not in left_out]


class UnnamedOperations(unittest.TestCase):
    def test_found(self):
        self.assertEqual({name: unnamed_operations(career(name)) for name in PERSONS},
                         {"carboni": [31], "fernando": [40, 41], "marchegiani": [16, 17]})

    def test_carboni_keeps_roma(self):
        got = seasons(without_unnamed(career("carboni")))
        self.assertEqual([got.get((year, ROMA)) for year in range(1990, 1997)], [30, 33, 9, 32, 30, 29, 23])
        self.assertEqual(len(got), 19)

    def test_every_other_operation_finds_its_row(self):
        for name in PERSONS:
            skipped = []
            replay_history([port_history_to_fm24(r) for r in without_unnamed(career(name))], skipped)
            self.assertEqual(skipped, [], name)

    def test_kept_when_nothing_else_fails(self):
        """The text cell alone proves nothing: the last edit of 305929607581432956 (Italy, five games) has it."""
        records = career("carboni")[:3]
        records[-1] = records[-1].replace('<integer id="hsfl" value="0"/>', '<string id="hsfl" value=""/>')
        self.assertEqual(unnamed_operations(records), [])


class LostSeasons(unittest.TestCase):
    def test_written_seasons(self):
        for name in PERSONS:
            records = career(name)
            self.assertLessEqual(written_seasons(records), seasons(without_unnamed(records)).keys(), name)

    def test_lost(self):
        records = career("carboni")
        built = [port_history_to_fm24(r) for r in records]
        self.assertEqual(lost_seasons(records, built), {PERSONS["carboni"]: [(year, ROMA) for year in range(1990, 1997)]})

    def test_not_lost(self):
        for name in PERSONS:
            records = career(name)
            self.assertEqual(lost_seasons(records, [port_history_to_fm24(r) for r in without_unnamed(records)]), {}, name)


if __name__ == "__main__":
    unittest.main()
