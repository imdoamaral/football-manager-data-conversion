"""
staff_jobs.py
Jobs of the base non-players that stand only half in the port (Ukraine's first import, user's prints of 2027-01-01).

The port writes what it changed in FM23's database, and the merge gives a base person only what the file says:
  - a manager FM23 already had as one changes club without a record of his job (Kvartsyanyi, Volyn; Ryabokon, Borysfen). In the day-one saves
    such a person is an assistant (job 20 or 2: Trejo, Mexico; Janssen, Belgium; Sandstø, Norway) and everyone with PCJO 5 is a manager (16).
    The port's own game says who is a manager (fm23_save_reader, `contract.job`) -> PCJO 5;
  - a job without a club: FM23 had him at the club or the port forgot it (Oleksiy Mykhaylychenko, manager of Dynamo Kyiv). The editor refuses the
    job and the signing date (Klug and Edwards, England, too) -> the club CM 03/04 has him at; without one, neither record is written.
"""
import collections
import difflib
import functools
import json
import os
import re
import typing

from fmretro import db_profile as DB
from fmretro import person_builder as PB
from retro2003.layer.careers import installed_clubs
from retro2003.layer.persons import norm
from retro2003.layer.records import MULT, prop_id, to_fm24

MANAGER, PRESIDENT = 5, 1
# no job in the port; the editor refuses his signing date and release clause, as those of a president (checks.BOARD_JOBS)
JOBS = {5312484: PRESIDENT}          # Oleksandr Slobodian, Obolon: president of the club from 1998 on (Wikipedia (en), 2027-01-01)

KEY = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
PROPS = {prop_id(k): k for k in ("Ptyp", "Pcti", "PCJO", "Pcsd", "Pcjd", "Pfna", "Psna", "DELE")}


@functools.cache
def _cm_staff() -> dict[int, dict]:
    with open(os.path.join(DB.BASE_DIR, "output", "extract", "cm0304", "persons.json"), encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items() if v.get("type") in (1, 3) and v.get("club")}


def half_jobs(records: typing.Iterable[str]) -> tuple[dict[int, int], dict[int, str]]:
    """({person: club} with a club and no job, {person: surname} with a job and no club) of the base non-players."""
    persons: dict[int, dict[str, str]] = collections.defaultdict(dict)
    for r in records:
        m = KEY.search(r[:400])
        if m and m[2] in PROPS and int(m[1]) % MULT == 0:
            new = r.split('id="odvl"')[0]
            v = re.search(r'id="(?:new_value|Ttea)" value="([^"]*)"', new)
            persons[int(m[1])][PROPS[m[2]]] = v[1] if v else ""
    staff = {u: p for u, p in persons.items() if p.get("Ptyp") == "1" and "DELE" not in p}
    return ({u: int(p["Pcti"]) & 0xFFFFFFFF for u, p in staff.items() if p.get("Pcti") and "PCJO" not in p},
            {u: p.get("Psna", "") for u, p in staff.items() if p.get("PCJO", "0") not in ("", "0") and not p.get("Pcti")})


def club_in_cm(uid: int, surname: str, cm: typing.Mapping[int, dict], clubs: typing.Container[int]) -> int | None:
    """CM 03/04's club of the person with the same id, when the surname is his and FM24 has the club."""
    v = cm.get(uid // MULT)
    same = v and difflib.SequenceMatcher(None, norm(surname), norm(v.get("Psna") or "")).ratio() >= 0.75
    return v["club"] if same and v["club"] in clubs else None


def port_managers(country: str) -> set[int]:
    """The base persons the port's game has as managers."""
    with open(DB.src(f"{country}_fm23_persons.json"), encoding="utf-8") as f:
        return {int(k) * MULT for k, v in json.load(f).items() if (v.get("contract") or {}).get("job") == MANAGER}


def contract_record(uid: int, prop: str, value: int) -> str:
    b = PB.Builder(uid)
    if prop == "Pcti":
        b.ref("Pcti", "Ttea", value)
    else:
        b.integer(prop, value)
    return to_fm24(b.out[0])


def complete_jobs(country: str, out: list[str], stats: collections.Counter) -> list[str]:
    """Before contract_leftovers and refused_records, which look at the club and the job."""
    no_job, no_club = half_jobs(out)
    managers = port_managers(country) if no_job else set()
    clubs = {u: club_in_cm(u, name, _cm_staff(), installed_clubs()) for u, name in no_club.items()} if no_club else {}
    res = []
    for r in out:
        m = KEY.search(r[:400])
        u, k = (int(m[1]), PROPS.get(m[2])) if m else (None, None)
        # "no club" stays when CM 03/04 has none either (Sabatini, Italy): it takes him out of FM24's
        if u in clubs and (k in ("Pcsd", "PCJO") or k == "Pcti" and clubs[u]):
            if k != "PCJO" or not clubs[u]:
                stats["staff: record of a contract without a club dropped"] += 1
                continue
            res.append(contract_record(u, "Pcti", clubs[u]))               # the club first: the job belongs to it
            stats["staff: job without a club, CM 03/04's club written"] += 1
        res.append(r)
        if k == "Pcti" and u in no_job:
            job = JOBS.get(u // MULT) or (MANAGER if u in managers else None)
            if job:
                res.append(contract_record(u, "PCJO", job))
                stats["staff: club without a job, job written"] += 1
    return res
