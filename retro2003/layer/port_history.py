"""
port_history.py
The careers of the persons the port creates: the operations that never named a row, not even in its author's editor, and the check
that no season is lost.
"""
import collections
import functools
import re
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from retro2003.layer.lists import replay_history
from retro2003.layer.records import MULT, PLHS_ID, RID_RE, UID_RE, fourcc, port_history_to_fm24

TEXT_CELL = '<string id="hsfl"'


def unnamed_operations(records: list[str]) -> list[int]:
    """The operations (indexes) of a created person's career, in the port's form, that named no row for its author. Their old row has
    the cell hsfl as text and the rows of the list have it as a number; the author did the edit again right after, and the FM24 form,
    equal for both, makes the first one count: Carboni 413271882669391539 lost Roma 1990-1996 (seven deletes for six copies),
    Marchegiani and Fernando the seasons whose row such an edit took (2026-12-27).
    The form alone is no proof: they are left out only when more of the other operations then find their row."""
    text = [n for n, r in enumerate(records) if TEXT_CELL in r]
    if not text:
        return []
    fm24 = [port_history_to_fm24(r) for r in records]
    applied, left_out = [], []
    if replay_history(fm24, applied) is None or replay_history([r for n, r in enumerate(fm24) if n not in text], left_out) is None:
        return []
    return text if len(left_out) < len(set(applied) - set(text)) else []


def created_careers(records: typing.Iterable[str]) -> dict[int, list[str]]:
    """{created person: his career records}. A base person's deletes name FM24's rows, which the file does not hold."""
    careers = collections.defaultdict(list)
    for r in records:
        if PLHS_ID in r[:400] and '<integer id="database_table_type" value="1"/>' in r[:120]:
            u = int(UID_RE.search(r).group(1))
            if u % MULT:
                careers[u].append(r)
    return careers


@functools.lru_cache(maxsize=None)
def unnamed_history_operations(path: str) -> frozenset[tuple[int, str]]:
    """{(person, db_random_id)} of these operations in the port's country file."""
    return frozenset((u, RID_RE.search(records[n]).group(1)) for u, records in created_careers(H.records(path)).items()
                     for n in unnamed_operations(records))


def written_seasons(records: list[str]) -> set[tuple[int, int]]:
    """(year, club) of the rows a career writes games or goals in and neither deletes nor changes the year or club of afterwards. Read
    from the old rows only, without the replay: it must also find an error of the replay."""
    seen = set()
    for r in records:
        op = re.search(r'lsop" value="(\d)"', r).group(1)
        if op == "3":
            seen = set()
        if op not in "12" or '<record id="olvl">' not in r:
            continue
        new, old = r.split('<record id="olvl">')
        club = re.search(r'id="Ttea" value="(\d+)"', old)
        row = (int(re.search(r'id="year" value="(\d+)"', old).group(1)), int(club.group(1)) % 2 ** 32 if club else 0)
        column = op == "1" and fourcc(re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', new).group(1))
        if op == "2" or column in ("year", "clid"):
            seen.discard(row)
        elif column in ("apps", "gols") and row[0] > 1900 and row[1]:
            seen.add(row)
    return seen


def lost_seasons(source: typing.Iterable[str], built: typing.Iterable[str]) -> dict[int, list[tuple[int, int]]]:
    """{person: (year, club) of the seasons the port writes and the built file has no row of that year for}."""
    source, built, res = created_careers(source), created_careers(built), {}
    for u in source.keys() & built.keys():
        years = {int(x["year"]) for x in replay_history(built[u], new_on_blank=True) or [] if x["year"]}
        lost = sorted(s for s in written_seasons(source[u]) if s[0] not in years)
        if lost:
            res[u] = lost
    return res


def lost_seasons_of(country: str, built: typing.Iterable[str]) -> dict[int, list[tuple[int, int]]]:
    return lost_seasons(H.records(DB.src(f"{country}.xml")), built)
