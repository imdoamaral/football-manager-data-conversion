"""What the port lost, from the FM19 database (retro2003/fm19_lost_fields.py), run whole on a few persons."""
import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

from fmretro import db_profile as DB
from retro2003 import fm19_lost_fields
from tests import records as S

PERSONS = [n * S.MULT for n in (900, 17, 5000, 101, 42, 3000, 8, 777, 64, 2500)]        # in the file in no order


def source(records):
    return '<record>\n\t<list id="db_changes">\n' + "".join(r + "\n" for r in records) + "\t</list>\n</record>\n"


class LostFields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = {"italy.xml": source(S.number(u, "Phes", 180) for u in PERSONS),
                 "fm19.xml": source(S.number(u, "Pwes", 74) for u in PERSONS),
                 "fm19_fm23_match.json": {str(u): {"fm19": str(u)} for u in PERSONS}, "fm19_save_persons.json": {}}
        with S.SourceFolder(files) as folder, mock.patch.object(DB, "VALIDATION_XML", os.path.join(folder, "fm19.xml")), \
                mock.patch.object(DB, "OUT_DIR", folder), mock.patch.object(sys, "argv", ["fm19_lost_fields", "italy"]), \
                contextlib.redirect_stdout(io.StringIO()):
            fm19_lost_fields.main()
            with open(os.path.join(folder, "italy_fm19_compare.json"), encoding="utf-8") as f:
                cls.found = json.load(f)

    def test_persons_always_in_the_same_order(self):
        """In the order of a set, two runs gave two orders, and so two builds of the same records."""
        self.assertEqual([int(u) for u in self.found], sorted(PERSONS))

    def test_weight_only_fm19_has(self):
        self.assertEqual({v["lost"].get("Pwes") for v in self.found.values()}, {"74"})


if __name__ == "__main__":
    unittest.main()
