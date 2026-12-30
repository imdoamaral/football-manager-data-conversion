"""A created player the port leaves without a contract (retro2003/layer/port.py): Sotiris Kyrgiakos, Panathinaikos, Greece."""
import collections
import re
import unittest

from retro2003 import silent_check as Q
from retro2003.layer.port import lost_contracts
from retro2003.layer.records import prop_id
from tests.test_creation_first import creation
from tests.test_joined_type import record

KYRGIAKOS, OTHER = 1588095203721657864, 2743841839031565942


def text(uid: int, prop: str, value: str) -> str:
    return re.sub(r'<integer id="new_value" value="\d+"/>', f'<string id="new_value" value="{value}"/>', record(uid, prop_id(prop), 0))


def born(uid: int) -> str:
    return re.sub(r'<integer id="new_value" value="\d+"/>', '<date id="new_value" day="23" month="7" year="1999" time="0"/>', record(uid, prop_id("Pdob"), 0))


class LostContracts(unittest.TestCase):
    port = [creation(KYRGIAKOS), text(KYRGIAKOS, "Pfna", "Sotiris"), text(KYRGIAKOS, "Psna", "Kyrgiakos"), born(KYRGIAKOS),
            record(KYRGIAKOS, prop_id("PCAB"), 130), creation(OTHER)]

    def test_written_after_the_creation(self):
        out = lost_contracts(self.port, collections.Counter())
        self.assertEqual(len(out), len(self.port) + 3)
        self.assertEqual(out[0], self.port[0])
        self.assertIn('<integer id="DBID" value="983"/>', out[1])
        self.assertIn('day="30" month="6" year="2025"', out[3])
        self.assertEqual(lost_contracts(out, collections.Counter()), out)            # he has one now

    def test_check(self):
        cm = {"675787": {"Pfna": "Sotiris", "Psna": "Kyrgiakos", "Pcna": None, "dob": "1979-07-23", "club": 983, "type": 2}}
        self.assertEqual(Q.lost_contracts(self.port, Q.read(self.port)[1], cm), {KYRGIAKOS: 983})
        cm["675787"]["club"] = None                                                 # no club there either: he had none
        self.assertEqual(Q.lost_contracts(self.port, Q.read(self.port)[1], cm), {})
        out = lost_contracts(self.port, collections.Counter())
        self.assertEqual(Q.lost_contracts(out, Q.read(out)[1], cm), {})


if __name__ == "__main__":
    unittest.main()
