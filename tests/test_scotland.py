"""Persons of Scotland's first build (2026-12-30): copies of the port, a typing error, a nation nobody else of the file has."""
import collections
import json
import os
import re
import tempfile
import unittest
from unittest import mock

from fmretro import db_profile as DB
from retro2003.layer.clubs import rebuild_kits
from retro2003.layer.duplicates import merge_port_duplicates
from retro2003.layer.fields import typed_feet
from retro2003.layer.identity import IDENT_PROPS, identity_fm19
from retro2003.layer.person_lists import ops_that_cannot_apply
from retro2003.layer.records import MULT, prop_id
from retro2003.silent_check import refused_after_merge

RAE, RAE_KEPT = 176327324452160442, 2516064398879399445


def record(uid: int, prop: str, value: str) -> str:
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="1"/>\n\t\t\t<large id="db_unique_id" value="{uid}"/>\n'
            f'\t\t\t<unsigned id="property" value="{prop}"/>\n\t\t\t{value}\n\t\t</record>')


def rae(uid: int) -> list[str]:
    return [record(uid, prop_id("Pfna"), '<string id="new_value" value="Gavin"/>'), record(uid, prop_id("Psna"), '<string id="new_value" value="Rae"/>'),
            record(uid, prop_id("Pdob"), '<date id="new_value" day="28" month="11" year="1997"/>')]


def title_deleted(job: str) -> str:
    """Paul Lambert's League Cup of 2006 with Celtic, a delete of the port."""
    return record(3513 * MULT, prop_id("Pacl"), '<record id="new_value"><integer id="lsop" value="2"/><record id="olvl"><integer id="plac" value="1"/>'
                  f'<null id="date"/><integer id="year" value="2006"/>{job}</record></record>')


class FirstImport(unittest.TestCase):
    """What the editor refused (user's prints, 2026-12-30)."""
    MCPAKE, CREATED = 5207943 * MULT, 176327324452160442

    def test_provisional_contract(self):
        flag = lambda uid, v: record(uid, prop_id("Pirc"), f'<boolean id="new_value" value="{v}"/>')
        kept = [flag(self.MCPAKE, "true"), flag(self.CREATED, "false")]
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(DB, "src", lambda name: os.path.join(folder, name)):
            with open(DB.src("empty_db_deleted.json"), "w") as f:
                json.dump([5207943], f)
            self.assertEqual(ops_that_cannot_apply([flag(self.MCPAKE, "false"), *kept], collections.Counter()), kept)
        self.assertEqual(refused_after_merge([flag(self.MCPAKE, "false"), *kept], {self.MCPAKE}), [(self.MCPAKE, "provisional contract")])

    def test_title_delete(self):
        records = [title_deleted('<null id="ajob"/>'), title_deleted('<unsigned id="ajob" value="16"/>')]
        self.assertEqual(refused_after_merge(records, {3513 * MULT}), [(3513 * MULT, "title")] * 2)

    def test_created_kit(self):
        """Gretna's away kit: a row added, coloured, copied to another part."""
        prop = str(int.from_bytes(b"Tko2", "big"))

        def op(lsop: int, change: str = "", part: int = 1, blue: int = 0) -> str:
            old = "" if lsop == 0 else (f'<record id="olvl"><integer id="kits" value="2"/><integer id="kit_part" value="{part}"/>'
                                        f'<colour id="ksbg" red="0" green="0" blue="{blue}" alpha="255"/></record>')
            return record(5100045 * MULT, prop, f'<record id="new_value">\n<unsigned id="id" value="{change or 1853322860}"/>'
                          f'<integer id="value" value="{-16777216 + 246 if change == KSBG else 3}"/><integer id="lsop" value="{lsop}"/>{old}</record>'
                          ).replace('table_type" value="1"', 'table_type" value="3"')
        KSBG, KTPR = (str(int.from_bytes(x, "big")) for x in (b"ksbg", b"ktpr"))
        clear, rows = rebuild_kits("scotland", [op(0), op(1, KSBG), op(4, blue=246), op(1, KTPR, blue=246)], collections.Counter())
        self.assertIn('id="lsop" value="3"', clear)
        self.assertEqual(re.findall(r'"kit_part" value="(\d)"', rows), ["1", "3"])
        self.assertEqual(re.findall(r'blue="(\d+)"', rows), ["246", "246"])


class Scotland(unittest.TestCase):
    def test_chosen_copy_stays(self):
        """Rae: the copy with more records goes, as the game would not have it; what only it has moves."""
        out = rae(RAE) + [record(RAE, prop_id("Pwes"), '<integer id="new_value" value="70"/>')] + rae(RAE_KEPT)
        out = merge_port_duplicates(out, collections.Counter())
        self.assertFalse([r for r in out if str(RAE) in r])
        self.assertEqual(sum(str(RAE_KEPT) in r for r in out), 4)

    def test_teamwork(self):
        out = typed_feet([record(2016119 * MULT, prop_id("PDtm"), '<integer id="new_value" value="143"/>')], collections.Counter())
        self.assertIn('id="new_value" value="20"', out[0])

    def test_rare_nation(self):
        fetai = 929686
        with tempfile.TemporaryDirectory() as folder:
            for name, data in (("fm19_save_persons.json", {str(fetai): {"Pfna": "Bajram", "Psna": "Fetai", "Pnti_index": 155}}),
                               ("save_nationality.json", {str(fetai * MULT): 781})):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    json.dump(data, f)
            with mock.patch.object(DB, "src", lambda *p: os.path.join(folder, *p)):
                new = identity_fm19({}, set(), {fetai * MULT}, set(), collections.Counter())
        nation = [r for r in new if f'"property" value="{IDENT_PROPS["Pnti"]}"' in r]
        self.assertEqual(len(nation), 1)
        self.assertIn("781", nation[0])


if __name__ == "__main__":
    unittest.main()
