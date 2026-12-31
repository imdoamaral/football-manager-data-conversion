"""Files older than the data they were made from (retro2003/stale_data.py)."""
import contextlib
import glob
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

from fmretro import db_profile as DB
from retro2003 import stale_data as Q

COUNTRY, OTHER = "italy", "spain"
OLD, NEW = 1_700_000_000, 1_700_009_000


class Files(unittest.TestCase):
    """The files of two countries in a temporary folder, all of the same date: nothing is old."""

    def setUp(self):
        self.root = self.enterContext(tempfile.TemporaryDirectory(prefix="stale"))
        for name in ("SRC_DIR", "OUT_DIR", "REF_DIR"):
            self.enterContext(mock.patch.object(DB, name, os.path.join(self.root, name)))
        self.enterContext(mock.patch.dict(Q.SOURCES, {k: os.path.join(self.root, k) for k in Q.SOURCES}))
        for step in Q.STEPS:
            for pattern in step.reads + step.optional + step.writes:
                for country in (COUNTRY, OTHER):
                    if "*" not in pattern:
                        self.write(pattern, country, OLD)

    def write(self, pattern, country, when):
        path = Q.paths(pattern, country)[0]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8"):
            pass
        os.utime(path, (when, when))
        return path

    def found(self, country=COUNTRY):
        return {f.step.command.replace("{c}", country).split(" ", 2)[2]: f.kind for f in Q.findings([COUNTRY, OTHER])
                if f.country in (country, "")}

    def test_nothing_old(self):
        self.assertEqual(self.found(), {})

    def test_reader_older_than_its_input(self):
        """FM13 read again, the readers of its json and the build not (Spain and England, 2026-12-26)."""
        self.write(Q.FM13, COUNTRY, NEW)
        found = self.found()
        self.assertEqual({k for k, v in found.items() if v == "RUN"},
                         {'retro2003.fm24_save_relations "<FM24 save>" italy', "retro2003.fm08_db_reader italy", "retro2003.cm0304_history italy",
                          "retro2003.fm24_db_reader", "retro2003.fm23_clubs", "retro2003.pairs italy", "retro2003.fm24_layer italy", "retro2003.silent_check italy"})
        # one file for every country: the ids of the FM13 pairs say whom to read in FM24 (2026-12-28) and in FM23 (2026-12-31)
        self.assertEqual({k for k, v in self.found(OTHER).items() if v == "RUN"}, {"retro2003.fm24_db_reader", "retro2003.fm23_clubs"})

    def test_steps_after_one_that_has_to_run(self):
        self.write(Q.CM_PLAYERS, COUNTRY, NEW)
        found = self.found()
        self.assertEqual(found["retro2003.cm0304_reader italy"], "RUN")
        self.assertEqual(found["fmretro.split_fm_xml italy"], "THEN")
        self.assertEqual(found["retro2003.fm13_db_reader italy"], "THEN")

    def test_built_file_newer_than_its_readers_is_no_warning(self):
        """The build reads their json, so the built file is always newer: a circle, not old data."""
        self.write(Q.FINAL, COUNTRY, NEW)
        self.assertEqual(self.found(), {"retro2003.silent_check italy": "RUN"})

    def test_missing_file(self):
        os.remove(Q.paths(Q.FM08, COUNTRY)[0])
        found = self.found()
        self.assertEqual((found["retro2003.fm08_db_reader italy"], found["retro2003.fm24_layer italy"]), ("MISSING", "THEN"))

    def test_shared_step_reads_every_country(self):
        self.write(Q.IDENTITY, OTHER, NEW)
        self.assertEqual(self.found()["retro2003.fm24_db_reader"], "RUN")

    def test_step_only_for_countries_with_its_file(self):
        os.remove(Q.paths(Q.YOUNG, COUNTRY)[0])
        os.remove(Q.paths("src/{c}_young.xml", COUNTRY)[0])
        self.assertEqual(self.found(), {})

    def test_runs_and_writes_nothing(self):
        self.write(Q.FM13, COUNTRY, NEW)
        state = lambda: {p: (os.path.getmtime(p), os.path.getsize(p)) for p in glob.glob(self.root + "/**", recursive=True)}
        before, text = state(), io.StringIO()
        with mock.patch.object(sys, "argv", ["stale_data", COUNTRY]), contextlib.redirect_stdout(text):
            self.assertEqual(Q.main(), 1)
        self.assertEqual(state(), before)
        self.assertIn("SRC_DIR/italy_fm13.json", text.getvalue())


class Table(unittest.TestCase):
    """STEPS against the code: a script that opens a new file has to be in the table, or its warning never comes."""
    CALL = re.compile(r'(?:DB\.(src|out|ref)|os\.path\.join\(DB\.(REF)_DIR,|\b(load))\s*\(?\s*((?:f?"[^"]*"(?:,\s*)?)+)\)')
    KNOWN = {"out/{c}_layer_fm24.xml", "out/{c}_attribute_repairs.csv"}         # a test output and a report, which no script reads

    def files(self, code):
        for m in self.CALL.finditer(code):
            parts = re.findall(r'f?"([^"]*)"', m[4])
            name = re.sub(r"\{(country|COUNTRY|TARGET)\}|\*", "{c}", "/".join(parts))         # * = of every country
            if name.endswith((".json", ".csv", ".xml")) and "{" not in name.replace("{c}", ""):
                yield f"{m[1] or (m[2] or 'src').lower()}/{name}"

    def test_every_file_of_a_script_is_in_the_table(self):
        checked = 0
        for module in {s.module for s in Q.STEPS}:
            steps = [s for s in Q.STEPS if s.module == module]
            listed = {p.replace("*", "{c}") for s in steps for p in s.reads + s.writes + s.optional + s.unjudged} | self.KNOWN
            for pattern in {module.replace(".", "/") + ".py", *(c for s in steps for c in s.code)}:
                for path in glob.glob(os.path.join(DB.BASE_DIR, pattern)):
                    with open(path, encoding="utf-8") as f:
                        for name in self.files(f.read()):
                            checked += 1
                            with self.subTest(script=os.path.basename(path), file=name):
                                self.assertIn(name, listed)
        self.assertGreater(checked, 90)


if __name__ == "__main__":
    unittest.main()
