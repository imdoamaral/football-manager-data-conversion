"""Builds that repeat (fmretro/record_ids.py) and their comparison (fmretro/compare_builds.py)."""
import contextlib
import io
import os
import re
import subprocess
import tempfile
import unittest

from fmretro import compare_builds, record_ids
from fmretro import db_profile as DB
from tests import records as S

HEADER, FOOTER = '<record>\n\t<list id="db_changes">\n', "\t</list>\n</record>\n"
FILE = [S.CREATION, S.CONTRACT, S.WEIGHT_0, S.CONTRACT_END]


class RecordIds(unittest.TestCase):
    def draw(self, name):
        record_ids.restart(name)
        return [record_ids.new_record_id() for _ in range(5)]

    def test_same_country_same_ids(self):
        self.assertEqual(self.draw("italy"), self.draw("italy"))

    def test_each_country_its_own(self):
        self.assertNotEqual(self.draw("italy"), self.draw("spain"))

    def test_no_other_source_of_ids(self):
        """Every record id comes from record_ids: one draw elsewhere and two builds differ again."""
        files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "fmretro/*.py", "retro2003/*.py",
                                "extras/*.py"], cwd=DB.BASE_DIR, capture_output=True, text=True, check=True).stdout.split()
        self.assertGreater(len(files), 30)
        wrong = []
        for name in files:
            with open(os.path.join(DB.BASE_DIR, name), encoding="utf-8") as f:
                if name != "fmretro/record_ids.py" and re.search(r"randint\(\s*1,\s*999_999_999", f.read()):
                    wrong.append(name)
        self.assertEqual(wrong, [])


class CompareBuilds(unittest.TestCase):
    def compare(self, new, footer=FOOTER, newline="\n"):
        """(same, what was printed) for FILE against the records of new."""
        with tempfile.TemporaryDirectory() as folder:
            paths = [os.path.join(folder, n) for n in ("old.xml", "new.xml")]
            for path, rows, end, line in ((paths[0], FILE, FOOTER, "\n"), (paths[1], new, footer, newline)):
                with open(path, "w", encoding="utf-8", newline=line) as f:
                    f.write(HEADER + "".join(r + "\n" for r in rows) + end)
            with contextlib.redirect_stdout(io.StringIO()) as printed:
                same = compare_builds.compare(*paths)
        return same, printed.getvalue()

    def test_random_ids_and_line_ends_do_not_count(self):
        other = [re.sub(r'(db_random_id" value=")\d+', r"\g<1>7", r) for r in FILE]
        self.assertTrue(self.compare(other, newline="\r\n")[0])

    def test_value_changed(self):
        same, printed = self.compare([*FILE[:2], S.changed(S.WEIGHT_0, value=70), FILE[3]])
        self.assertFalse(same)
        self.assertIn("table 1 Pwes: 1 removed, 1 added", printed)

    def test_record_removed(self):
        self.assertIn("1 removed, 0 added", self.compare(FILE[:-1])[1])

    def test_record_twice(self):
        self.assertIn("0 removed, 1 added", self.compare([*FILE, FILE[-1]])[1])

    def test_order_counts(self):
        same, printed = self.compare([FILE[1], FILE[0], *FILE[2:]])
        self.assertFalse(same)
        self.assertIn("another order", printed)

    def test_footer_counts(self):
        self.assertFalse(self.compare(FILE, footer=FOOTER + "\n")[0])

    def test_file_cut_short(self):
        data = (HEADER + S.CONTRACT[:200]).encode()
        with self.assertRaisesRegex(ValueError, "cut.xml.*no end"):
            compare_builds.parse(data, "cut.xml")


if __name__ == "__main__":
    unittest.main()
