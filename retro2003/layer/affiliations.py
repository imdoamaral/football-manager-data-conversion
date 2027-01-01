"""The links between a club and its reserve teams: rows of the club's affiliations (Cafl) that a clear of the list removes."""
import json
import re

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.records import FM24_VERSION, MULT, prop_id

SEASON = 2003
CAFL = prop_id("Cafl")
RECORD = re.compile(r'database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="' + CAFL + '"')
OPERATION = re.compile(r'<integer id="lsop" value="(\d)"')
WHOLE_LIST = '<list id="new_value">'
START_YEAR = re.compile(r'<date id="start_date"[^>]*? year="(\d+)"')
OUR_CLEAR = f'<integer id="version" value="{FM24_VERSION}"/>'
# the row the editor adds, in its order (the port's own adds: Chelsea 630, 2961)
OPTIONS_1 = ("frly", "golo", "UsSK", "fotb", "plfr", "smbo", "fnhl")
OPTIONS_2 = ("perm", "yutr", "block_team_type_from_other_reserves", "hlwf", "mrrl", "scks", "cpsd", "ualf", "lpfs", "ustf")
NEW_KIND = 1


def links_of_2003(country: str) -> list[dict]:
    """FM24's reserve teams of the country's clubs (retro2003.fm24_club_links), without those linked after the season."""
    path = DB.src(f"{country}_fm24_club_links.json")
    try:
        with open(path, encoding="utf-8") as f:
            return [r for r in json.load(f) if not r["start"] or r["start"] <= SEASON]
    except FileNotFoundError:
        raise SystemExit(f"{path} is missing: run python -m retro2003.fm24_club_links {country}") from None


def _record(club: int, body: list[str]) -> str:
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                      f'\t\t\t<large id="db_unique_id" value="{club * MULT}"/>', f'\t\t\t<unsigned id="property" value="{CAFL}"/>',
                      '\t\t\t<record id="new_value">', *("\t\t\t\t" + x for x in body), "\t\t\t</record>",
                      f'\t\t\t<integer id="version" value="{FM24_VERSION}"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def _row(team: int | None, kind: int, options: set[str]) -> list[str]:
    """The olvl: the row as it stands before a set."""
    def flag(name):
        return f'\t<boolean id="{name}" value="{"true" if name in options else "false"}"/>'
    affiliate = ['\t<null id="affl"/>'] if team is None else [
        '\t<record id="affl">', '\t\t<unsigned id="id" value="1634100844"/>', f'\t\t<large id="Cclu" value="{team * MULT}"/>', "\t</record>"]
    return ['<record id="olvl">', '\t<unsigned id="id" value="1869379180"/>', *affiliate, '\t<boolean id="ismc" value="true"/>',
            *(f'\t<date id="{d}" day="1" month="1" year="1900" time="0"/>' for d in ("start_date", "end_date")),
            f'\t<integer id="type" value="{kind}"/>', *map(flag, OPTIONS_1), '\t<integer id="yfee" value="0"/>', *map(flag, OPTIONS_2),
            '\t<null id="fri%"/>', '\t<null id="msls"/>', *map(flag, ("yout", "rsrv", "promotion_fate_place_ranking")),
            '\t<null id="pwgp"/>', "</record>"]


def link_records(link: dict) -> list[str]:
    """One link as the port adds a row: an empty row, then one set per column. The type is the last one: the editor may tie options to it."""
    def column(name, value, before):
        return _record(link["club"], [f'<unsigned id="id" value="{prop_id(name)}"/>', *value, '<integer id="lsop" value="1"/>', *before])
    team, options = link["team"], set()
    out = [_record(link["club"], ['<unsigned id="id" value="1853322860"/>', '<integer id="lsop" value="0"/>']),
           column("affl", ['<record id="value">', '\t<unsigned id="id" value="1986096245"/>', f'\t<large id="Cclu" value="{team * MULT}"/>',
                           f'\t<integer id="DBID" value="{team}"/>', "</record>"], _row(None, NEW_KIND, options))]
    for name in link["options"]:
        out.append(column(name, ['<boolean id="value" value="true"/>'], _row(team, NEW_KIND, options)))
        options.add(name)
    out.append(column("type", [f'<integer id="value" value="{link["type"]}"/>'], _row(team, NEW_KIND, options)))
    return out


def _operation(record: str) -> str | None:
    """The operation of a record of the list, None for one that writes the whole list (Tapatío, Mexico, 2027-01-01)."""
    m = OPERATION.search(record)
    return m[1] if m else None


def drop_later_lists(out: list[str], stats: dict[str, int]) -> list[str]:
    """Without the affiliations written as a whole list whose rows all start after the season: the port has Tapatío (5661013, Guadalajara's) and
    América Coapa (5666508, América's) as reserve teams of Monterrey from 2021 on, Raya2's own row (Mexico, 2027-01-01). FM24's links stay.
    The sets on a later row of such a club go too: its row is the dropped list's (Monterrey → Guadalajara, which FM24 already has)."""
    res, dropped = [], set()
    for r in out:
        m = RECORD.search(r[:400])
        if m and WHOLE_LIST in r and _operation(r) is None:
            years = [int(y) for y in START_YEAR.findall(r)]
            if years and min(years) > SEASON:
                stats["affiliations written whole, all later than the season: dropped"] += 1
                dropped.add(m[1])
                continue
        elif m and m[1] in dropped and _operation(r) == "1":
            before = START_YEAR.search(r.split('<record id="olvl">')[-1])
            if before and int(before[1]) > SEASON:
                stats["affiliations: sets on a row of a dropped list"] += 1
                continue
        res.append(r)
    return res


def reserve_team_links(country: str, out: list[str], stats: dict[str, int]) -> list[str]:
    """After a clear of ours of a club's affiliations (base_lists.deletes_only_lists_to_clear), FM24's links to its reserve teams again:
    the source deletes old partners, not the B team (Barcelona B without Barcelona in the user's game, 2026-12-27). A list the source
    clears itself (Eibar) stays empty."""
    links = links_of_2003(country)
    res = []
    for r in out:
        res.append(r)
        m = RECORD.search(r[:400])
        if m and _operation(r) == "3" and OUR_CLEAR in r:
            for link in links:
                if link["club"] * MULT == int(m[1]):
                    res += link_records(link)
                    stats["reserve teams linked again after the clear of the affiliations"] += 1
    return res


def lost_links(country: str, records: list[str]) -> list[dict]:
    """The B teams (type 4) whose club has its affiliations cleared in the file and no row that names them afterwards."""
    cleared, named = set(), set()
    for r in records:
        m = RECORD.search(r[:400])
        if not m:
            continue
        club = int(m[1]) // MULT
        if _operation(r) == "3":
            cleared.add(club)
            named = {k for k in named if k[0] != club}
        else:
            new = r.split('<record id="olvl">')[0]
            named |= {(club, int(c) // MULT if int(c) >= MULT else int(c)) for c in re.findall(r'id="Cclu" value="(\d+)"', new)}
    return [k for k in links_of_2003(country) if k["type"] == 4 and k["club"] in cleared and (k["club"], k["team"]) not in named]
