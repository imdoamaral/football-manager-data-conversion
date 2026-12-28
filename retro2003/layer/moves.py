"""
moves.py
Preferred moves of the FM19 original that the port lost (user, 2026-12-28; Mascherano dives into tackles). They join those of the port and
of FM13 / FM 2008. One that hardly ever goes with a move he already has stays out: the later games win.
"""
import collections
import json
import typing

from fmretro import db_profile as DB
from fmretro import person_builder as PB
from fmretro.fm21_save_reader import PREFERRED_MOVES
from retro2003.layer.records import KEY, prop_id, to_fm24

# Pairs that go together at most a fifth as often as chance gives (5 cases or more expected), over the 28,582 persons of FM13 with
# moves (2026-12-28): opposites (dives into tackles / does not) and moves of other positions (a striker's with a centre back's).
RARELY_TOGETHER = {
    "PM12": "PMmt PMsb",
    "PMBM": "PMmt PMss",
    "PMML": "PMmt PMrr PMsb",
    "PMb2": "PMmt",
    "PMbg": "PMcd PMdi PMdt PMgf PMkb PMlr PMmt PMpw PMrl PMro PMrp PMrr PMsb",
    "PMcb": "PMmt PMsb",
    "PMci": "PMhl PMmt",
    "PMdi": "PMhl PMot PMpo PMrk PMrl PMrr",
    "PMdt": "PMnd",
    "PMft": "PMlp PMmt",
    "PMgf": "PMsb",
    "PMhl": "PMps",
    "PMkb": "PMmt PMnt PMsb",
    "PMlk": "PMmt PMsb",
    "PMlr": "PMmc",
    "PMmc": "PMmt PMpw PMrp PMsb",
    "PMmt": "PMok PMot PMps PMrk PMrl PMro PMtt",
    "PMnt": "PMot",
    "PMoa": "PMsb",
    "PMof": "PMss",
    "PMot": "PMpw PMrp PMsb",
    "PMpo": "PMsb PMst",
    "PMps": "PMsb PMsp",
    "PMrc": "PMsb",
    "PMrl": "PMsb PMss",
    "PMro": "PMsb PMss",
    "PMrp": "PMss",
    "PMrr": "PMsb",
    "PMsb": "PMsl",
    "PMss": "PMtt",
}
OPPOSED = {frozenset((a, b)) for a, others in RARELY_TOGETHER.items() for b in others.split()}
IDS = {str(prop_id(m)): m for m in PREFERRED_MOVES if m}


def lost_in_the_port(country: str) -> dict[int, set[str]]:
    """{person: moves} the FM19 original gives and the port does not name (fm19_lost_fields)."""
    with open(DB.src(f"{country}_fm19_compare.json"), encoding="utf-8") as f:
        found = {int(u): {m for m in p["lost"] if m in PREFERRED_MOVES} for u, p in json.load(f).items()}
    return {u: m for u, m in found.items() if m}


def missing_moves(records: typing.Iterable[str], lost: dict[int, set[str]]) -> dict[int, list[str]]:
    """{player of the file: moves to add}. Players only: the editor refuses a move on a non-player (Davide Cei)."""
    has, player, gone, named = collections.defaultdict(set), set(), set(), collections.defaultdict(set)
    ability, deleted = str(prop_id("PCAB")), str(prop_id("DELE"))
    for r in records:
        m = KEY.search(r[:400])
        if not m or int(m[1]) not in lost:
            continue
        u = int(m[1])
        if m[2] == ability:
            player.add(u)
        elif m[2] == deleted:
            gone.add(u)
        elif m[2] in IDS:
            named[u].add(IDS[m[2]])                      # a move the file sets to false was taken away on purpose
            if '<boolean id="new_value" value="true"' in r:
                has[u].add(IDS[m[2]])
    res = {}
    for u in sorted(player - gone):
        add = [m for m in sorted(lost[u] - named[u]) if not any(frozenset((m, own)) in OPPOSED for own in has[u])]
        if add:
            res[u] = add
    return res


def fm19_moves(out: list[str], stats: collections.Counter, lost: dict[int, set[str]]) -> list[str]:
    """The records of the missing moves, after those of the port and of FM13 / FM 2008."""
    new = []
    for u, moves in missing_moves(out, lost).items():
        w = PB.Builder(u)
        for m in moves:
            w.boolean(m)
        new += [to_fm24(r) for r in w.out]
        stats["preferred moves of FM19 the port lost: players"] += 1
        stats["preferred moves of FM19 the port lost: moves"] += len(moves)
    return out + new
