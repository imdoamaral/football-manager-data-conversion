"""The club table of CM 03/04 (fmretro/readers/cm0304.py), on the game's own file (2026-12-29)."""
import collections
import unittest

from fmretro.readers import cm0304 as R


class ClubTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            data = R.load("server_db.dat")
        except OSError as error:
            raise unittest.SkipTest(f"CM 03/04 not here: {error}")
        cls.chain = R.club_chain(data)
        cls.names = R.club_names(data, cls.chain)

    def test_an_end_read_one_byte_off(self):
        """Position 256 had HIK's id: 43 players of Santa Fé were proposed for the Danish club."""
        at = {pos: uid for pos, uid, _, _ in self.chain}
        self.assertEqual([at[p] for p in (97, 110, 140, 256, 332)], [211, 224, 256, 423, 512])
        self.assertEqual(self.names[423][0], "Independiente Santa Fé")

    def test_one_id_each(self):
        self.assertEqual([u for u, n in collections.Counter(u for _, u, _, _ in self.chain).items() if n > 1], [])


if __name__ == "__main__":
    unittest.main()
