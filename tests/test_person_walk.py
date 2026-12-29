"""Which walk of a save's person table is kept (fm24_identity.person_records; Sweden, 2026-12-29)."""
import unittest
from unittest import mock

from retro2003 import fm24_identity as I


class PersonWalk(unittest.TestCase):
    GOOD, SHORT = {n: (n, n + 1) for n in range(100, 200)}, {n: (n, n + 1) for n in range(100, 160)}
    OTHER = {n: (n, n + 1) for n in range(300, 900)}          # a longer table whose records are no persons

    def kept(self, walks, anchors):
        def walk(_, anchor):
            if anchor not in walks:
                raise SystemExit("anchor person not found")
            return walks[anchor]
        # a record decodes as a person when it starts below 200
        with mock.patch.object(I.R, "walk_person_records", walk), \
                mock.patch.object(I, "identity", lambda r, *_: r[0] < 200):
            return I.person_records(bytes(n % 256 if n < 200 else 255 for n in range(1000)), ({}, {}, {}), anchors)

    def test_a_longer_walk_of_another_table_is_not_kept(self):
        self.assertIs(self.kept({1: self.OTHER, 2: self.SHORT, 3: self.GOOD}, [1, 2, 3, 4]), self.GOOD)

    def test_no_anchor_reads_persons_then_ancelotti(self):
        self.assertIs(self.kept({1: self.OTHER, I.ANCELOTTI: self.GOOD}, [1, 4]), self.GOOD)


if __name__ == "__main__":
    unittest.main()
