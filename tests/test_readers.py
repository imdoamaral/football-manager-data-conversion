"""The readers of a game's own files (fmretro/readers/)."""
import os
import subprocess
import sys
import unittest

from fmretro import db_profile as DB
from fmretro.readers import check, common


class CommonFormat(unittest.TestCase):
    PERSON = {"Pfna": "Francesco", "Psna": "Totti", "Pcna": None, "dob": "1976-09-27"}

    def test_key_outside_the_format(self):
        with self.assertRaisesRegex(ValueError, "shoe_size"):
            common.person({**self.PERSON, "shoe_size": 43})

    def test_0_is_no_value(self):
        self.assertEqual(common.person({**self.PERSON, "hidden": {"PDij": 0, "PDcy": 12}})["hidden"], {"PDcy": 12})

    def test_goalkeeper_position_of_1_stays(self):
        got = common.person({**self.PERSON, "positions": {"Pgoa": 1, "Pace": 1, "Pamc": 20}})["positions"]
        self.assertEqual(got, {"Pgoa": 1, "Pace": 0, "Pamc": 20})

    def test_names_stay_when_empty(self):
        self.assertIn("Pcna", common.person(self.PERSON))


class ExtractedGames(unittest.TestCase):
    """fmretro.readers.check on the games extracted on this computer (output/extract/)."""

    def test_check(self):
        games = [g for g, folder in check.DIRS.items() if os.path.exists(os.path.join(folder, "persons.json"))]
        if not games:
            self.skipTest("no game extracted in output/extract/")
        run = subprocess.run([sys.executable, "-m", "fmretro.readers.check", *games], cwd=DB.BASE_DIR, capture_output=True,
                             text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(run.returncode, 0, "\n".join(x for x in run.stdout.splitlines() if not x.startswith("ok")) + run.stderr)


if __name__ == "__main__":
    unittest.main()
