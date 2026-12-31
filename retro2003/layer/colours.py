"""
colours.py
A colour written as a number. The FM24 editor reads the number as blue, green, red. The records of the older editors (versions 2636 to 2773)
have red, green, blue; those of FM23 (2959, 2961) blue, green, red like FM24's. An old number taken as it is swaps red and blue: Lokomotiv
Chita's 127, 22, 22 came out as 22, 22, 127 (user's print, 2026-12-31), and the next edit of the same kit row fails, because its old value is not
the stored one any more. That was the cause of the refused kits of Gretna, Ankaraspor, Uralan and Chita. The proof of the order: the old value of
the next edit of a row has the colour in full (235 edits red first up to 2773, 16 blue first in 2961), and the known colours of clubs
(Flamengo in 2636; Sao Paulo and Cruzeiro in 2959).
"""
import collections
import re

from retro2003.layer.records import PROP_RE, fourcc, prop_id

KIT_COLOURS = ("ksfg", "ksbg", "ksou", "nmcl", "nmoc")
KITS = {prop_id("Tko1"), prop_id("Tko2")}
PLAIN = {prop_id(p) for p in ("tbcl", "ttcl", "Sscl", "cbcl")}      # club background and text, seats of a stadium, competition background
RED_FIRST_UNTIL, BLUE_FIRST_FROM = 2773, 2959                       # no version between the two in any source


def swapped(number: int) -> int:
    """The signed 32-bit colour with red and blue exchanged."""
    n = number & 0xFFFFFFFF
    n = n & 0xFF00FF00 | (n & 0xFF) << 16 | n >> 16 & 0xFF
    return n - 2 ** 32 if n >= 2 ** 31 else n


def channels(number: int) -> tuple[int, int, int]:
    """(red, green, blue) of a number in the order of the FM24 editor."""
    return number & 255, number >> 8 & 255, number >> 16 & 255


def numeric_colour(record: str) -> re.Match | None:
    """The number of a record that sets a colour with one."""
    prop = PROP_RE.search(record[:400])
    if not prop:
        return None
    if prop.group(1) in PLAIN:
        return re.search(r'<integer id="new_value" value="(-?\d+)"', record)
    if prop.group(1) in KITS:
        head = record.split('<record id="olvl">', 1)[0]
        column = re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', head)
        if column and fourcc(column.group(1)) in KIT_COLOURS:
            return re.search(r'<integer id="value" value="(-?\d+)"', head)
    return None


def colours_in_fm24_order(out: list[str], stats: collections.Counter) -> list[str]:
    """Once in a build: the version of a record stays, so a second pass would swap the colour back."""
    res = []
    for r in out:
        n = numeric_colour(r)
        if n:
            version = int(re.search(r'<integer id="version" value="(\d+)"', r).group(1))
            if RED_FIRST_UNTIL < version < BLUE_FIRST_FROM:
                raise ValueError(f"colour of version {version}: expected up to {RED_FIRST_UNTIL} (red first) or from {BLUE_FIRST_FROM} on: {r[:400]}")
            if version <= RED_FIRST_UNTIL:
                r = r[:n.start(1)] + str(swapped(int(n.group(1)))) + r[n.end(1):]
                stats["colours of an old editor: red and blue in FM24's order"] += 1
        res.append(r)
    return res
