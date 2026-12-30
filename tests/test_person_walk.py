"""Which walk of a save's person table is kept (fm24_identity.person_records; Sweden, 2026-12-29)."""
import struct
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

    def test_table_of_mostly_deleted_persons(self):
        """Scotland (2026-12-30): 4 persons in a sample of 50 of 41,598 records, the rest empty; the game was refused as another country's."""
        mostly_empty = {n: (n, n + 1) for n in (*range(196, 200), *range(300, 400))}
        self.assertIs(self.kept({1: mostly_empty}, [1]), mostly_empty)

    def test_no_anchor_reads_persons_then_ancelotti(self):
        self.assertIs(self.kept({1: self.OTHER, I.ANCELOTTI: self.GOOD}, [1, 4]), self.GOOD)


class NoDate(unittest.TestCase):
    def test_a_list_read_as_a_birth_date(self):
        """928250, Ronnie Bendtsen: 00 01 48 07 later in his record, read as a birth date, gave him the names 0, 326 and 316 of the tables."""
        def person(first, surname, common, full, date):
            return struct.pack("<IBIBIB", first, 0, surname, 0, common, 0) + struct.pack("<I", len(full)) + full + struct.pack("<HH", *date)
        record = bytes(20) + person(1, 2, 0xFFFFFFFF, b"Ronnie Lars Bendtsen", (143, 2003)) + bytes(20) + person(0, 326, 316, b"", (256, 1864)) + bytes(60)
        names = {0: "Oldřich", 1: "Ronnie"}, {2: "Bendtsen", 326: "Kugen"}, {316: "Weiss"}
        self.assertEqual(I.identity(record, *names)[1:], (1, 2, 0xFFFFFFFF))


if __name__ == "__main__":
    unittest.main()
