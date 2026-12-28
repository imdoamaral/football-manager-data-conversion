"""The personality comes whole from the most recent game that has the person (user, 2026-12-28)."""
import collections
import re
import unittest

from retro2003.layer.personality import FIELDS, by_file_id, chosen, in_file, not_from_one_game, one_game_personality
from tests import records as S

TEVEZ, BASE = 121556394046701235, 1157 * S.MULT


def eight(**some):
    return {"personality": {**dict.fromkeys(FIELDS, 10), **some}}


class Choice(unittest.TestCase):
    def test_most_recent_first(self):
        sources = [("FM24", {str(TEVEZ): eight(Ppro=13)}), ("FM13", {str(TEVEZ): eight(Ppro=2)}), ("FM 2008", {str(TEVEZ): eight(Ppro=11)})]
        for n, (game, value) in enumerate((("FM24", 13), ("FM13", 2), ("FM 2008", 11))):
            name, values = chosen(TEVEZ, sources[n:])
            self.assertEqual((name, values["Ppro"]), (game, value))

    def test_never_field_by_field(self):
        name, values = chosen(TEVEZ, [("FM24", {str(TEVEZ): {"personality": {"Ppro": 13}}}), ("FM13", {str(TEVEZ): eight()})])
        self.assertEqual((name, values["Ppro"], values["Pamb"]), ("FM24", 13, 0))      # 0: the game draws it

    def test_a_game_without_a_personality_is_passed_over(self):
        empty = {str(TEVEZ): {"personality": dict.fromkeys(FIELDS, 0)}}
        self.assertEqual(chosen(TEVEZ, [("FM24", {str(TEVEZ): {}}), ("FM13", empty), ("FM 2008", {str(TEVEZ): eight()})])[0], "FM 2008")
        self.assertIsNone(chosen(TEVEZ, [("FM24", {}), ("FM13", empty)]))

    def test_base_persons_by_their_short_id(self):
        self.assertEqual(chosen(BASE, [("FM24", {"1157": eight()})])[0], "FM24")


    def test_whom_the_port_created_again(self):
        pair = {str(TEVEZ): {"fm13_id": 950298, "dob": "1984-02-05", **eight(Ppro=2)}}
        real = {"950298": {"dob": "1984-02-05", **eight(Ppro=13)}}
        self.assertEqual(chosen(TEVEZ, [("FM24", by_file_id(real, [pair])), ("FM13", pair)])[1]["Ppro"], 13)
        real["950298"]["dob"] = "1990-01-13"                                          # the number went to somebody else
        self.assertEqual(chosen(TEVEZ, [("FM24", by_file_id(real, [pair])), ("FM13", pair)])[0], "FM13")


class File(unittest.TestCase):
    def test_replaces_the_eight(self):
        records = [S.number(TEVEZ, "PCAB", 163), S.number(TEVEZ, "Ppro", 2), S.number(BASE, "Ppro", 7)]
        sources = [("FM13", {str(TEVEZ): eight(Ppro=13)})]
        self.assertEqual(not_from_one_game(records, sources), [(TEVEZ, "FM13")])
        out = one_game_personality(records, collections.Counter(), sources)
        self.assertEqual(in_file(out), {TEVEZ: eight(Ppro=13)["personality"], BASE: {"Ppro": 7}})        # nobody has him: the original
        self.assertEqual(len(out), 2 + len(FIELDS))
        self.assertEqual(not_from_one_game(out, sources), [])
        self.assertTrue(all(re.search(r'id="version" value="\d+"', r) for r in out[2:]))

    def test_one_the_file_does_not_name(self):
        self.assertEqual(one_game_personality([], collections.Counter(), [("FM24", {"1157": eight()})]), [])


if __name__ == "__main__":
    unittest.main()
