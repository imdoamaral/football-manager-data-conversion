"""The reference builds (retro2003/baseline.py): when the kept one may answer for the code and when it may not."""
import os
import stat
import tempfile
import unittest
from unittest import mock

from retro2003 import baseline as B


class Data(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.write("reference/2003/rosters/italy.json", "{}")
        self.write("output/2003/src/italy_fm13.json", "{}")
        self.write("output/2003/src/fm24_club_ids.json", "[1]")
        for package in B.CODE:
            self.write(f"{package}/a.py", "x = 1")
        patch = mock.patch.object(B, "HERE", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        read = [os.path.join("output", "2003", "src", n) for n in ("italy_fm13.json", "fm24_club_ids.json")]
        self.manifest = {"args": B.COUNTRIES["italy"], "code": B.digest_of_code(self.root), "files": B.files_of_the_country("italy"),
                         "read": {n: B.digest(os.path.join(self.root, n)) for n in read}}

    def write(self, name, text):
        path = os.path.join(self.root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def changed(self):
        return [x.replace(os.sep, "/").rsplit("/", 1)[-1] for x in B.changed_data(self.manifest, "italy")]

    def test_same_content_written_again(self):
        self.write("output/2003/src/italy_fm13.json", "{}")
        self.assertEqual(self.changed(), [])

    def test_shared_file_changed(self):
        self.write("output/2003/src/fm24_club_ids.json", "[1, 2]")
        self.assertEqual(self.changed(), ["fm24_club_ids.json: changed"])

    def test_new_and_missing_files(self):
        self.write("reference/2003/captains_italy.json", "{}")
        self.write("reference/2003/captains_spain.json", "{}")
        os.remove(os.path.join(self.root, "output", "2003", "src", "italy_fm13.json"))
        self.assertEqual(self.changed(), ["italy_fm13.json: gone", "captains_italy.json: new"])

    def test_a_new_country(self):
        """The scales of the attributes come from the persons of every country: Germany's file is new data for Italy."""
        self.write("output/2003/src/germany_fm23_persons.json", "{}")
        self.assertEqual(self.changed(), ["germany_fm23_persons.json: new"])

    def check(self, *results):
        """check() with the results of its comparisons: (exit code, number of builds)."""
        with mock.patch.object(B, "manifest_of", return_value=self.manifest), mock.patch.object(B, "build", return_value="x") as build, \
                mock.patch.object(B, "compared", side_effect=[(same, "") for same in results]):
            return B.check("italy")[0], build.call_count

    def test_old_code_only_when_data_and_build_differ(self):
        self.assertEqual(self.check(False), (1, 1))
        self.write("output/2003/src/fm24_club_ids.json", "[1, 2]")
        self.assertEqual(self.check(True), (0, 1))
        self.assertEqual(self.check(False, True), (0, 2))
        self.assertEqual(self.check(False, False), (1, 2))

    def test_copy_of_a_read_only_folder_goes(self):
        folder = os.path.join(self.root, "fmretro")
        os.chmod(folder, stat.S_IREAD)
        B.remove(folder)
        self.assertFalse(os.path.exists(folder))

    def test_code_changed_since_the_check(self):
        with mock.patch.object(B, "manifest_of", return_value=self.manifest):
            self.assertTrue(B.is_current("italy.new", "italy"))
            self.write("retro2003/a.py", "x = 2")
            self.assertFalse(B.is_current("italy.new", "italy"))


if __name__ == "__main__":
    unittest.main()
