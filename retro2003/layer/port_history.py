"""
port_history.py
The careers of the persons the port creates: a career given as one value turned into operations, the operations that never named a row,
not even in its author's editor, and the check that no season is lost.
"""
import collections
import functools
import re
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from retro2003.layer.lists import replay_history
from retro2003.layer.records import MULT, PLHS_ID, RID_RE, UID_RE, fourcc, new_random, port_history_to_fm24, prop_id

TEXT_CELL = '<string id="hsfl"'
WHOLE_LIST = '\t\t\t<list id="new_value">\n'
WHOLE_ROW_RE = re.compile(r"(?ms)^\t{4}<record>\n(.*?)^\t{4}</record>\n")
CELL_RE = re.compile(r'(?ms)^\t{5}(?:<record id="(\w+)">\n.*?^\t{5}</record>|<\w+ id="(\w+)"[^\n]*/>)\n')
# the columns a set can name and their cell in the blank row of the port's layers (2637, 2640)
BLANK_ROW = {"year": '<integer id="year" value="1900"/>', "yror": '<integer id="yror" value="0"/>', "column_id": '<null id="column_id"/>',
             "onln": '<boolean id="onln" value="false"/>', "ytht": '<boolean id="ytht" value="false"/>', "apps": '<unsigned id="apps" value="0"/>',
             "gols": '<unsigned id="gols" value="0"/>', "cash": '<null id="cash"/>', "divi": '<null id="divi"/>'}


@functools.lru_cache(maxsize=None)
def whole_list_operations(rec: str) -> tuple[str, ...]:
    """A career given as one value, the list with all its rows, as the operations that make the same rows: for each one an add, then a set
    for each cell that is not the blank row's. The person's later operations name these rows (3378886671015249793, Ankaragücü 1998 to 2002;
    32 persons of Turkey, 2026-12-30). Cached, so that every reading of the file gives the same records."""
    head, rest = rec.split(WHOLE_LIST, 1)
    body, tail = rest.split("\t\t\t</list>\n", 1)

    def operation(lines: str) -> str:
        return new_random(f'{head}\t\t\t<record id="new_value">\n{lines}\t\t\t</record>\n{tail}')

    def ident(name: str) -> str:
        return f'<unsigned id="id" value="{prop_id(name)}"/>\n'

    out = []
    for row in WHOLE_ROW_RE.findall(body):
        cells = {m[1] or m[2]: m[0] for m in CELL_RE.finditer(row)}
        now = {name: f"\t\t\t\t\t{BLANK_ROW[name]}\n" if name in BLANK_ROW else cell for name, cell in cells.items()}
        out.append(operation(f'\t\t\t\t{ident("nwvl")}\t\t\t\t<integer id="lsop" value="0"/>\n'))
        for name, cell in cells.items():
            if cell == now[name]:
                continue
            column = "clid" if name == "column_id" else name
            value = re.sub(r"(?m)^\t", "", cell).replace(f'id="{name}"', 'id="value"', 1).replace(ident(column), ident("valu"))
            out.append(operation(f'\t\t\t\t{ident(column)}{value}\t\t\t\t<integer id="lsop" value="1"/>\n'
                                 f'\t\t\t\t<record id="olvl">\n\t\t\t\t\t{ident("olvl")}{"".join(now.values())}\t\t\t\t</record>\n'))
            now[name] = cell
    return tuple(out)


def with_operations(records: typing.Iterable[str]) -> typing.Iterator[str]:
    """The records of a file, the careers given as one value as operations. Such a value takes the place of the list the person had."""
    started = set()
    for r in records:
        if PLHS_ID not in r[:400] or '<integer id="database_table_type" value="1"/>' not in r[:120]:
            yield r
            continue
        u = int(UID_RE.search(r).group(1))
        if WHOLE_LIST in r:
            if u in started or u % MULT == 0:
                yield clear_list(r)
            yield from whole_list_operations(r)
        else:
            yield r
        started.add(u)


@functools.lru_cache(maxsize=None)
def clear_list(rec: str) -> str:
    """The clear (lsop 3) of the list that `rec` gives a whole value to."""
    head, tail = rec.split(WHOLE_LIST, 1)[0], rec.split("\t\t\t</list>\n", 1)[1]
    return new_random(f'{head}\t\t\t<record id="new_value">\n\t\t\t\t<unsigned id="id" value="{prop_id("nwvl")}"/>\n'
                      f'\t\t\t\t<integer id="lsop" value="3"/>\n\t\t\t</record>\n{tail}')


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
    return frozenset((u, RID_RE.search(records[n]).group(1)) for u, records in created_careers(with_operations(H.records(path))).items()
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


def moved(records: list[str], built: list[dict], season: tuple[int, int]) -> bool:
    """The port's season stands in the built file in another year with the same games and goals: layer.shifted_years moved it by one, or
    layer.career_years by up to three (Hust 2787005835067950164, AB 1998 to 2000). It is not lost."""
    number = lambda v: int(v or 0)
    numbers = {(number(x["apps"]), number(x["gols"])) for x in replay_history([port_history_to_fm24(r) for r in records], new_on_blank=True) or []
               if x["year"] and x["clid"] and (int(x["year"]), int(x["clid"]) % 2 ** 32) == season}
    return any(int(x["clid"]) % 2 ** 32 == season[1] and 0 < abs(int(x["year"]) - season[0]) <= (3 if number(x["apps"]) else 1)
               and (number(x["apps"]), number(x["gols"])) in numbers
               for x in built if x["year"] and x["clid"])


def lost_seasons(source: typing.Iterable[str], built: typing.Iterable[str]) -> dict[int, list[tuple[int, int]]]:
    """{person: (year, club) of the seasons the port writes and the built file has no row of that year for}."""
    source, built, res = created_careers(source), created_careers(built), {}
    for u in source.keys() & built.keys():
        rows = replay_history(built[u], new_on_blank=True) or []
        years = {int(x["year"]) for x in rows if x["year"]}
        lost = sorted(s for s in written_seasons(source[u]) if s[0] not in years and not moved(source[u], rows, s))
        if lost:
            res[u] = lost
    return res


def lost_seasons_of(country: str, built: typing.Iterable[str]) -> dict[int, list[tuple[int, int]]]:
    return lost_seasons(with_operations(H.records(DB.src(f"{country}.xml"))), built)
