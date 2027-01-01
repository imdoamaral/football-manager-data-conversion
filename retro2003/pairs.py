"""
pairs.py
One table of pairs per country: each person of the file with his id in the other games, the proof and how sure it is (pilot of Denmark; user,
2026-12-29). Meant to take the place of the rules of each reader (FM13, FM 2008, CM 03/04); for now it is only compared with their pairs and
nothing else reads it.

    python -m retro2003.pairs <country>        after the readers; reads the BUILT file for who is in it, the split file for the port's careers
    → output/2003/src/<country>_pairs.json     {uid: {"ids": {game: id}, "level", "proof", "fm19": uid}}
      output/2003/fm24/<country>_pairs.md      where the table and the present pairs differ, and what it leaves undecided

The three games come from one database and keep a person's id, so an id is judged with the evidence of all of them, not pair by pair. Some
persons were made anew with another id in a later game (Anders Jensen: 936380 in CM 03/04 and FM 2008, 27072375 in FM13): a second id is his
only when no game has both, which would be two persons. The clubs and seasons that prove a pair are only the port's own: the built file also has the seasons a pair brought in, which
would prove the pair that brought them.

Levels, the first that holds:
  1  the file's own id (a base person), the names or the birth date agree
  2  both names and the birth date agree, and two games or a season / club in common say so
  3  both names and the birth date agree in one game
  4  both names agree and the birth date is near: day and month in another year (coaches), or one of them, or the two swapped, with the year at
     most one off or a club in common (Kim Larsen, July 1979 and July 1985, are two); or it differs with SEASONS seasons in common
  5  the birth date and one name agree, with a club in common
Two candidates of the same level: the one with more seasons in common with the port, else with a club in common, else undecided. One id for two persons: the better proof has it; equal, nobody (perhaps one person the port has twice).
"""
import collections
import csv
import json
import os
import re
import sys
import typing

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from fmretro.readers import cm0304, fm08, fm13
from retro2003 import cm0304_find as F
from retro2003 import fm13_db_reader as X

MULT = X.MULT
GAMES = ("fm13", "fm08", "cm0304")
SEASONS = 2
SECOND_ID = 3                      # the last level a second id is taken from
Names = tuple[str | None, str | None, str | None]              # first name, surname, common name


class Entry(typing.NamedTuple):
    """A person as one game has him."""
    names: Names
    born: str | None
    seasons: frozenset[tuple[int, int]]                        # (year, club), up to the retro season


class Pair(typing.NamedTuple):
    id: int
    level: int
    proof: str
    seasons: int = 0                                           # in common with the port
    club: bool = False

    @property
    def rank(self) -> tuple[int, int, bool]:
        return self.level, -self.seasons, not self.club


def _named(persons: dict[int, dict], careers: typing.Callable[[int], list[dict]]) -> dict[int, Entry]:
    seasons = lambda i: frozenset((r["year"], r["Ttea"]) for r in careers(i) if 1900 < r["year"] < DB.SEASON_END_YEAR)
    return {i: Entry((v["Pfna"], v["Psna"], v["Pcna"]), v["dob"], seasons(i)) for i, v in persons.items()}


def _read_fm13() -> dict[int, Entry]:
    rows = fm13.player_history(fm13.DEFAULT_DB)
    return _named(fm13.persons(fm13.DEFAULT_DB), lambda i: rows.get(i, []))


def _read_fm08() -> dict[int, Entry]:
    rows = fm08.history(fm08.DEFAULT_DB)
    return _named(fm08.both(fm08.DEFAULT_DB), lambda i: rows.get(i, []))


def _read_cm0304() -> dict[int, Entry]:
    career = cm0304.careers()
    return _named({i: {"Pfna": v["names"][0], "Psna": v["names"][1], "Pcna": v["names"][2], "dob": v["birth"]}
                   for i, v in F.cached("cm_players.pkl", F.cm_players).items()}, career)


def games() -> dict[str, dict[int, Entry]]:
    """The databases never change: each is read once and kept (plain tuples, so that the copy does not depend on this module's classes)."""
    out = {}
    for name, read in (("fm13", _read_fm13), ("fm08", _read_fm08), ("cm0304", _read_cm0304)):
        rows = F.cached(f"pairs_{name}.pkl", lambda read=read: {i: tuple(e) for i, e in read().items()})
        out[name] = {i: Entry(*e) for i, e in rows.items()}
    return out


def port_seasons(country: str) -> dict[int, tuple[set[tuple[int, int]], set[int]]]:
    """{uid: (his seasons (year, club), his clubs)} in the port's own records: the split file."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    career, contracts = (str(int.from_bytes(x, "big")) for x in (b"Plhs", b"Pcti"))
    loan = str(int.from_bytes(b"Plci", "big"))
    out = collections.defaultdict(lambda: (set(), set()))
    for r in H.records(DB.src(f"{country}.xml")):
        m = key.search(r[:400])
        if not m or m.group(2) not in (career, contracts, loan) or '"lsop" value="2"' in r:
            continue
        team = re.search(r'"Ttea" value="(\d+)"', re.split(r'id="odvl"', r)[0])
        if not team:
            continue
        club, (seasons, clubs) = int(team[1]) & 0xFFFFFFFF, out[int(m.group(1))]
        clubs.add(club)
        year = re.search(r'id="year" value="(\d+)"', r)
        if m.group(2) == career and year and 1900 < int(year[1]) < DB.SEASON_END_YEAR:
            seasons.add((int(year[1]), club))
    return out


class Index:
    """Who may be a person: by birth date, and by full name for those whose date differs."""

    def __init__(self, databases: dict[str, dict[int, Entry]]):
        self.databases = databases
        self.by_day, self.by_name = collections.defaultdict(set), collections.defaultdict(set)
        for persons in databases.values():
            for i, e in persons.items():
                if e.born:
                    self.by_day[e.born].add(i)
                if e.names[1]:
                    self.by_name[X.norm(e.names[0]), X.norm(e.names[1])].add(i)

    def candidates(self, uid: int, names: Names, born: str | None) -> set[int]:
        out = {uid // MULT} if uid % MULT == 0 else set()
        out |= self.by_day.get(born, set())
        if X.norm(names[0]) and X.norm(names[1]):
            out |= self.by_name.get((X.norm(names[0]), X.norm(names[1])), set())
        return out


def judge(uid: int, names: Names, born: str | None, seasons: set, clubs: set, found: dict[str, Entry], person: int) -> Pair | None:
    """How sure it is that `person`, as the games `found` have him, is the file's. None: he is not, or nothing says so."""
    agree = {g for g, e in found.items() if X.names_agree(names, e.names)}
    same_day = {g for g, e in found.items() if born and e.born == born}
    full = agree & same_day
    in_common = max((len(seasons & e.seasons) for e in found.values()), default=0)
    theirs = set().union(*({c for _, c in e.seasons} for e in found.values())) if found else set()
    club = bool(clubs & theirs)
    pair = lambda level, proof: Pair(person, level, proof + (f"; {in_common} seasons in common" if in_common else "; a club in common" if club
                                                             else ""), in_common, club)
    if uid == person * MULT and (agree or same_day):
        return pair(1, "own id, " + " and ".join(x for x, y in (("names", agree), ("birth date", same_day)) if y))
    if full:
        return pair(2 if len(full) > 1 or in_common or club else 3, f"names and birth date in {', '.join(sorted(full))}")
    near = {g for g in agree if born and found[g].born and X.same_person(names, found[g].names, born, found[g].born)
            and (club or born[5:] == found[g].born[5:] or abs(int(born[:4]) - int(found[g].born[:4])) <= 1)}
    if near or agree and in_common >= SEASONS:
        return pair(4, f"names; birth date {'near' if near else 'differs'}: {min(found[g].born or '?' for g in near or agree)}")
    one_name = {g for g in same_day if X.words(*names) & X.words(*found[g].names)
                or X.whole_names(*names) & X.whole_names(*found[g].names)}
    if one_name and club:
        return pair(5, f"birth date and one name in {', '.join(sorted(one_name))}")
    return None


def decide(judged: dict[int, list[Pair]], games_of: typing.Callable[[int], set[str]]) \
        -> tuple[dict[int, list[Pair]], dict[int, tuple[str, list[Pair]]]]:
    """({uid: his pairs, the best first, no two in one game}, {uid: (why not, candidates)})."""
    best, left = {}, {}
    for u, pairs in judged.items():
        kept = []
        for p in sorted(pairs, key=lambda p: p.rank):
            rivals = [q for q in pairs if q is not p and q.rank == p.rank and games_of(q.id) & games_of(p.id)]
            if any(games_of(k.id) & games_of(p.id) for k in kept) or kept and p.level > SECOND_ID:
                continue
            if rivals:
                left[u] = "several candidates", sorted([p, *rivals])
                break
            kept.append(p)
        if kept:
            best[u] = kept
    claims = collections.defaultdict(list)
    for u, pairs in best.items():
        for p in pairs:
            claims[p.id].append((p.rank, u))
    for i, users in claims.items():
        top = min(users)[0]
        winners = [u for rank, u in users if rank == top]
        for _, u in users:
            if len(users) > 1 and (len(winners) > 1 or u not in winners):
                left[u] = "the id is another person's too", [p for p in best[u] if p.id == i]
                best[u] = [p for p in best[u] if p.id != i]
    return {u: pairs for u, pairs in best.items() if pairs}, left


def confirmed(country: str) -> dict[int, int]:
    """The pairs read by hand (reference/2003/fm13_matches/<country>.csv)."""
    path = DB.ref("fm13_matches", f"{country}.csv")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {X.file_uid(r["uid"]): int(r["fm13_id"]) for r in csv.DictReader(f) if r["fm13_id"]}


def table(country: str) -> tuple[dict[int, dict], dict[int, tuple[str, list[Pair]]], dict[int, tuple]]:
    """(the table, who has no pair and why, the persons of the file)."""
    persons, databases, port = X.file_persons(country), games(), port_seasons(country)
    index, by_hand, judged = Index(databases), confirmed(country), {}
    for u, (first, sur, common, dob) in persons.items():
        born, (seasons, clubs) = dob.isoformat() if dob else None, port.get(u, (set(), set()))
        names, pairs = (first, sur, common), []
        if u in by_hand:
            judged[u] = [Pair(by_hand[u], 1, "confirmed by hand")]
            continue
        for i in index.candidates(u, names, born) if sur or common else ():
            pair = judge(u, names, born, seasons, clubs, {g: d[i] for g, d in databases.items() if i in d}, i)
            if pair:
                pairs.append(pair)
        judged[u] = pairs
    best, left = decide(judged, lambda i: {g for g, d in databases.items() if i in d})
    with open(DB.src("fm19_fm23_match.json"), encoding="utf-8") as f:
        fm19 = json.load(f)
    rows = {u: {"ids": {g: p.id for p in pairs for g in GAMES if p.id in databases[g]}, "level": pairs[0].level,
                "proof": " | ".join(p.proof for p in pairs), "cm_career": any(databases["cm0304"][p.id].seasons for p in pairs
                                                                              if p.id in databases["cm0304"]),
                "fm19": (fm19.get(str(u)) or {}).get("fm19")} for u, pairs in best.items()}
    return rows, left, persons


def present_pairs(country: str) -> dict[str, dict[int, int]]:
    """{game: {uid: id}} as the readers have them now. CM 03/04's has only the persons the file creates who have a career there."""
    out = {}
    for game, name, field in (("fm13", "fm13", "fm13_id"), ("fm08", "fm08", "fm08_id"), ("cm0304", "cm0304_history", "cm_id")):
        with open(DB.src(f"{country}_{name}.json"), encoding="utf-8") as f:
            out[game] = {int(k) * MULT if int(k) < 2 ** 32 else int(k): v[field] for k, v in json.load(f).items() if v.get(field)}
    return out


def differences(rows: dict[int, dict], present: dict[str, dict[int, int]]) -> dict[str, dict[str, list[int]]]:
    """{game: {"same" / "another id" / "only now" / "only in the table": uids}}. CM 03/04: only the persons its reader looks at (present_pairs)."""
    out = {}
    for game, pairs in present.items():
        mine = {u: r["ids"][game] for u, r in rows.items() if game in r["ids"] and (game != "cm0304" or u % MULT and r["cm_career"])}
        kinds = collections.defaultdict(list)
        for u in sorted(pairs.keys() | mine.keys()):
            kinds["only in the table" if u not in pairs else "only now" if u not in mine else
                  "same" if pairs[u] == mine[u] else "another id"].append(u)
        out[game] = dict(kinds)
    return out


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    rows, left, persons = table(country)
    present = present_pairs(country)
    found = differences(rows, present)
    with open(DB.src(f"{country}_pairs.json"), "w", encoding="utf-8") as f:
        json.dump({str(u): r for u, r in rows.items()}, f, ensure_ascii=False, indent=0)
    who = lambda u: (" ".join(x for x in persons[u][:2] if x) or persons[u][2] or "?") + f" ({u}), {persons[u][3]}" if u in persons else str(u)
    lines = [f"# {country.title()}: the table of pairs against the present pairs", "",
             f"{len(persons)} persons, {len(rows)} with a pair, {len(left)} undecided. Levels: "
             + ", ".join(f"{k}: {n}" for k, n in sorted(collections.Counter(r["level"] for r in rows.values()).items())), ""]
    for game, kinds in found.items():
        print(f"{game}: " + ", ".join(f"{k} {len(v)}" for k, v in sorted(kinds.items())))
        for kind in ("another id", "only now", "only in the table"):
            if kinds.get(kind):
                lines += [f"## {game}: {kind} ({len(kinds[kind])})", ""]
                lines += [f"- {who(u)}: now {present[game].get(u, '-')}, table "
                          + (f"{rows[u]['ids'].get(game, '-')} (level {rows[u]['level']}, {rows[u]['proof']})" if u in rows else
                             f"- ({left[u][0]}: {', '.join(str(p.id) for p in left[u][1])})" if u in left else "-") for u in kinds[kind]] + [""]
    lines += [f"## Undecided ({len(left)})", ""] + [f"- {who(u)}: {why}: " + "; ".join(f"{p.id} (level {p.level}, {p.proof})" for p in pairs)
                                                    for u, (why, pairs) in sorted(left.items())]
    path = DB.out(f"{country}_pairs.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{country}: {len(persons)} persons, {len(rows)} with a pair, {len(left)} undecided → {path}")


if __name__ == "__main__":
    main()
