"""Legends and icons the file creates (retro2003/layer/created_legends.py): with the favourite row they would show twice."""
import collections
import unittest

from retro2003.layer.created_legends import created_as_favourites, lost, twice
from retro2003.layer.lists import merged_lists
from tests import records as S

CLUB, BASE, CREATED = 1736, 51320564231853, 1144996673470519720          # Real Madrid: Hierro, under FM24's id; Raúl, created
OLVL = ('\t\t\t\t<record id="olvl">\n\t\t\t\t\t<string id="stage_name" value=""/>\n\t\t\t\t\t<integer id="ratio" value="{}"/>\n\t\t\t\t\t<integer id="rrea" value="1"/>\n'
        '\t\t\t\t\t<boolean id="cnst" value="false"/>\n\t\t\t\t\t<large id="stid" value="{}"/>\n\t\t\t\t</record>\n')


def operation(prop, lsop, body="", olvl=""):
    return (f'\t\t<record>\n\t\t\t<integer id="database_table_type" value="3"/>\n\t\t\t<large id="db_unique_id" value="{CLUB * S.MULT}"/>\n'
            f'\t\t\t<unsigned id="property" value="{S.fourcc(prop)}"/>\n\t\t\t<record id="new_value">\n{body}\t\t\t\t<integer id="lsop" value="{lsop}"/>\n'
            f'{olvl}\t\t\t</record>\n\t\t</record>')


def row(prop, person):
    """A row as Spain's file has it: added, then the person, then the level."""
    column = "pers" if prop == "Cfvp" else "stid"
    who = f'\t\t\t\t<unsigned id="id" value="{S.fourcc(column)}"/>\n\t\t\t\t<record id="value">\n\t\t\t\t\t<large id="Pers" value="{person}"/>\n\t\t\t\t</record>\n'
    level = f'\t\t\t\t<unsigned id="id" value="{S.fourcc("rati")}"/>\n\t\t\t\t<integer id="value" value="85"/>\n'
    if prop == "Cfvp":
        blank = '\t\t\t\t<record id="olvl">\n\t\t\t\t\t<integer id="leve" value="100"/>\n\t\t\t\t\t<null id="pers"/>\n\t\t\t\t</record>\n'
        return [operation(prop, 0), operation(prop, 1, who, blank)]
    return [operation(prop, 0), operation(prop, 1, who, OLVL.format(100, -1)), operation(prop, 1, level, OLVL.format(100, person))]


class CreatedLegends(unittest.TestCase):
    def kept(self, records):
        out = created_as_favourites(records, collections.Counter())
        after = merged_lists(out, merge=False)[0]
        self.assertEqual((twice(after), lost(after)), (set(), {}))
        return {(prop, r["person"], r["leve"] if prop == "Cfvp" else r["ratio"]) for (_, prop), rows in after.items() for r in rows}, len(out)

    def test_created_legend_and_favourite(self):
        for prop in ("Clgl", "CIcl"):
            kept, n = self.kept(row(prop, CREATED) + row(prop, BASE) + row("Cfvp", CREATED) + row("Cfvp", BASE))
            self.assertEqual(kept, {(prop, BASE, "85"), ("Cfvp", CREATED, "100"), ("Cfvp", BASE, "100")})
            self.assertEqual(n, 7)                                     # the three records of the row left out

    def test_created_legend_only_stays(self):
        self.assertEqual(self.kept(row("Clgl", CREATED) + row("Cfvp", BASE))[0], {("Clgl", CREATED, "85"), ("Cfvp", BASE, "100")})

    def test_created_legend_with_a_number_of_the_merge(self):
        mauro = 4287718501307957174                                 # number 2002042806, another person's in Spain's game
        self.assertEqual(self.kept(row("Clgl", mauro) + row("Cfvp", BASE))[0], {("Cfvp", BASE, "100"), ("Cfvp", mauro, "85")})
        self.assertEqual(self.kept(row("Clgl", mauro) + row("CIcl", mauro))[0], {("Cfvp", mauro, "85")})

    def test_list_of_the_game(self):
        """perm true = shown among the legends / icons (Clgl), false = among the favoured personnel (CIcl); Mauro Silva, 2026-12-27"""
        mauro = 4287718501307957174
        for props, perm in ((("Clgl",), "true"), (("CIcl",), "false"), (("CIcl", "Clgl"), "true")):
            out = created_as_favourites([r for p in props for r in row(p, mauro)], collections.Counter())
            rows = [r for (_, prop), v in merged_lists(out, merge=False)[0].items() if prop == "Cfvp" for r in v]
            self.assertEqual([(r["person"], r["perm"]) for r in rows], [(mauro, perm)])


if __name__ == "__main__":
    unittest.main()
