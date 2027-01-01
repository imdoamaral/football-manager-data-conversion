"""
lost_clubs.py
The club of the base players whose contract the port never writes (Ivica Iliev, 120752; Serbia's day-one save, 2027-01-01).

The port names only what it changed in FM23's database. A player of 2003/04 who is on the staff of the same club today (Iliev and Nikola
Grubješić, Partizan; Juan Carlos Medina, América) is made a player again with no record of his club; the Empty Database deletes him, the merge
gives back what the file says, and he starts the game without a club. The contract is written from, in this order:
  - the port's own game (fm23_save_reader, `contract`): the club it has him at as a player;
  - CM 03/04, same id and surname, at a club of the country's divisions.
An emptied contract (`<null id="new_value"/>`) stays: the port left him without a club on purpose (Zoran Mirković, 824, who stopped from
summer 2003 to January 2004, Wikipedia (en)). Whoever no source has at a club stays without one (Slobodan Komljenović).
"""
import collections
import functools
import json
import os
import re
import typing

from fmretro import db_profile as DB
from retro2003.layer.careers import installed_clubs
from retro2003.layer.records import MULT, prop_id
from retro2003.layer.staff_jobs import KEY, club_in_cm, contract_record

PLAYER_JOB = 11                 # fm23_save_reader's job of a player
PROPS = {prop_id(k): k for k in ("Ptyp", "Pcti", "PCAB", "Psna", "DELE")}


@functools.cache
def cm_players() -> dict[int, dict]:
    with open(os.path.join(DB.BASE_DIR, "output", "extract", "cm0304", "persons.json"), encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items() if v.get("type") in (2, 3) and v.get("club")}


def without_contract(records: typing.Iterable[str]) -> dict[int, str]:
    """{base person the file makes a player, with no record of a contract: surname}."""
    persons: dict[int, dict[str, str]] = collections.defaultdict(dict)
    for r in records:
        m = KEY.search(r[:400])
        if m and m[2] in PROPS and int(m[1]) % MULT == 0:
            v = re.search(r'id="new_value" value="([^"]*)"', r)
            persons[int(m[1])][PROPS[m[2]]] = v[1] if v else ""
    return {u: p.get("Psna", "") for u, p in persons.items() if p.get("Ptyp") == "2" and "PCAB" in p and not p.keys() & {"Pcti", "DELE"}}


def clubs_of_2003(country: str, players: typing.Mapping[int, str]) -> dict[int, int]:
    """{player: club} of those a source has at a club FM24 has."""
    if not players:
        return {}
    with open(DB.src(f"{country}_fm23_persons.json"), encoding="utf-8") as f:
        port = json.load(f)
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        divisions = {int(c) for clubs in json.load(f)["target"].values() for c in clubs}
    res = {}
    for u, surname in players.items():
        contract = (port.get(str(u // MULT)) or {}).get("contract") or {}
        club = contract.get("Ttea") if contract.get("job") == PLAYER_JOB else None
        if club not in installed_clubs():
            club = club_in_cm(u, surname, cm_players(), divisions & installed_clubs())
        if club:
            res[u] = club
    return res


def players_at_their_club(country: str, out: list[str], stats: collections.Counter) -> list[str]:
    """Before contract_leftovers, which empties the rest of FM24's contract."""
    clubs = clubs_of_2003(country, without_contract(out))
    stats["player without a contract in the port: his club written"] += len(clubs)
    return out + [contract_record(u, "Pcti", club) for u, club in sorted(clubs.items())]
