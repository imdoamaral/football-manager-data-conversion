"""
silent_check.py
Errors the editor does not report as failed changes, looked for in a built file before the user imports it. Each check comes from
a case found in the game or in the editor in an earlier import; a new case of this kind adds a check here.

  lists that name persons (legends, icons, favourites, disliked), as the merge leaves them (layer.lists.merged_lists)
    - a row lost: a set of the row finds no row in the merge (Henry, favourite of Arsenal in the editor and not in the game; the
      legend / icon rows of Zola and John Askey)
    - a row with no name and no person, or a person the file deletes: blank in the game
    - the same person twice in one list
    - a legend / icon who joined the club from LEGEND_SINCE on (De Rossi)
  persons
    - two persons with the same name and birth date (Fernando Couto, Nedved)
    - one common name and birth date, the full names written in two ways (Hélder Sousa, Braga and Gondomar; Portugal's save, 2026-12-29)
    - two persons at one club with the same name, day and month, up to three years apart (Souness, twice at Blackburn), or with the
      same birth date and two names in common or one letter of difference (Jardel, twice at Bolton with his names split differently)
    - fewer than MIN_ATTRIBUTES attributes and a high PA (Levi: an empty profile blown up)
    - a PA below the CA: the game draws another (John Filan, Tom Williamson)
    - a player of the source with a CA and a club who is not in the file, and nobody of his birth date at the same club or of his name: dropped for the
      lack of a creation record (Hiroaki Morishima, Choi Yong-Soo; Japan, before its first import, 2027-01-01)
    - a created player with only one of CA and PA: the game draws the other (Myojin, Akita; Japan, before its first import, 2027-01-01)
    - CA HIGH_CA or more and no club history at all (Pirès: no career, and so kept as an icon)
    - a player at a club without a career row, a lone clear included, whom FM13 can fill (Fàbregas; layer.careers.empty_careers)
    - a player at a club with no name, or whose contract ends before the game starts
    - an attribute of 100 or more: a typing error the game does not cut to 20 but reads as another number (Paul Ince, leadership 199 -> 16)
    - a position of a person who is no player (Gerhard Glogowski), a change of a second nation written twice (Martin Przondziono): they fail in the editor
    - a person written as staff who has a CA: a player joined with FM24's coach (Frantzeskos, Greece, 2026-12-30)
    - an achievement at or against a club FM24 lacks: the row stays empty and its later changes fail (André Cunha, 2026-12-29)
    - trained at a club FM24 lacks: the same (Filip Apelstav, Sweden, 2026-12-29)
    - a contract or a rival at a club FM24 lacks: a stand-in of the port (Alexandropoulos and Panathinaikos' rivals, Greece, 2026-12-30)
    - an edition deleted with a shared title or "not played" in the number of the title flags (Challenge Cup 2020 and 2021, Scotland, 2026-12-30)
    - an added player whose name the file has at his club or with his CA (Jan Talesnikov, Ehud Cahila; Israel, 2027-01-02)
    - an added player with the clubs of the person who has his id in FM24 (Daniel Edfalk / Oscar Wretling, Sweden, 2026-12-31)
    - the delete of a blank second nation by a value FM24's blank row does not have (Kofi Mensah; the Netherlands, 2026-12-31)
    - a contract at a reserve team without a division of its own (Ronald Waterreus, first goalkeeper of PSV, at Jong PSV; the Netherlands, 2026-12-31)
    - a player at a club with a birth year no player has (Christian Steen, Aalesund: 1880; Norway, 2026-12-31)
    - a date that does not exist (René Schnitzler, day 177 of month 12 of 1900)
    - a person without a copy whom only FM 2008 names (retro2003.fm08_names) and who is not in the file (Emerson Pereira, CA 133)
    - a height or weight no player has (Kanu 120 kg, Jimmy Davis 73 cm)
    - a career that starts later than FM13's, with a season in common (César, Lazio; layer.careers.late_careers)
    - seasons one year off, by FM 2008 and FM13 or CM 03/04 (Alexandre, Atlético Mineiro; layer.shifted_years)
    - to look at, no rule corrects them: one season and club twice, the same numbers in two years in a row, a season at another club than
      two sources (layer.career_doubts)
    - seasons of FM 2008 the file lacks (Alex Mineiro, from 1994; Rafael Scheidt, Corinthians; layer.installed_careers.fm08_careers)
    - a base person without a career row, in whose place the game shows FM24's career after 2003 (Fernandinho, Shakhtar and
      Manchester City; layer.installed_careers.shown_instead)
    - a season the port writes for a person it creates and the file does not have (Carboni, Roma 1990-1996; layer.port_history)
    - a season missing inside a career that FM13 or CM 03/04 give for sure (Paolo Maldini 1984/85; layer.career_gaps)
    - a person in a club's favourites / disliked whom the rule leaves out (Simeone, player and coach, disliked at Athletic)
    - a player of 2003/04 who coaches later without FM13's staff attributes (Luis Enrique; layer.overlay.players_who_coach)
    - a favourite / disliked club of FM24 missing on a person the port created again (Mascherano, Barcelona)
      or whom the save they are read from lacks, or gives only some of his clubs (Abbondanzieri, Walter Samuel; layer.favourite_clubs)
    - a preferred move the FM19 original has and the port lost (Mascherano; layer.moves)
    - a personality that is not the one of the most recent game that has the person (Tevez; layer.personality)
    - positions the editor would change because of their order or values: a false natural centre back or goalkeeper (Rooney)
    - a club history row of a season after 2003 (Napoli's and Sora's later rows)
    - a champion after 2003/04 in a competition of the country whose history the file neither deletes nor clears (Serie C1 until 2014 in
      Italy's day-one save, 2026-12-30)
    - a delete of a club's season the editor refuses: another orde than FM24's row, or a position over 127 (Atlético de Rafaela 2013)
    - a created player without any contract record whom CM 03/04 has at a club: at no club in the game (Sotiris Kyrgiakos, 2026-12-30)
    - a loan that ends before the game starts (Tulio at Mito; Japan's day-one save, 2027-01-01)
    - a property of the port the editor refuses in any person (Japan's first import, 2027-01-01)
    - a base player without any contract record whom CM 03/04 has at a club (Ivica Iliev, Partizan; Serbia's day-one save, 2027-01-01)
    - a manager of the port whose job the file does not write, a job without a club (Kvartsyanyi, Mykhaylychenko; Ukraine's first import,
      2027-01-01)
    - an edit of an old row before the list's own clear (Boiko, Ukraine; Kocić and OFK Beograd, Serbia), an edit of an affiliation FM24 has as
      another type (Red Star and Grafičar; Serbia's first import, 2027-01-01)
    - a club of the divisions marked extinct after the record of its division (Metalurh Zaporizhzhia, Ukraine's day-one save, 2027-01-01)
    - a created player without a birth date: the game leaves him out (Morris Molinari and two others of Italy)
    - career rows at a club FM24 lacks whose name is that of a club of the rosters json: a row without a club in the game (Fermana)
    - an injury proneness other than the source of his birth date gives: FM13's for those born in 1984 or later, FM 2008's for the
      others (Andrew Davies: the rule had used the wrong birth date, corrected later in the build)
    - the port's "duplicate person" operation, which the editor runs (the second Luis Enrique)
    - a person whom the list of a country adds under another id: two in the game (Emmanuel Olisadebe, Poland and Greece, 2026-12-31)
    - a player added by the country's list whose id is another person's pair in a game: two in the game (Marko Boskovic, Serbia, 2027-01-01)
    - a person with records in the built file of another country too: the last import wins (Joãozinho, whom Spain's file deleted and
      Brazil's completes)
    - two created persons with one high half of the id, in this file (Verza) or in the files of two countries (Paul Scally)
    - a created person whose high half is the id of a base person the merge deletes and the file does not write again (Rodolfo, Fluminense)
  in the game (only with a save of a game started with the file)
    - a position natural or good (15+) in the game that the file gives less than 10, and a natural one (18+) lost
    - a player in a team of another club's players, his loan counted (Japan, 2027-01-01)
    - a player without career rows in the save whose FM24 career goes on after 2003: the game shows that one
    - a favourite / disliked person under his FM24 id who is missing from the club's list
    - a player's CA, PA, reputations, height, weight, feet, hidden attributes, personality, skin and hair other than the file's (a PA of 12)
    - a player who keeps 2003's positions (layer.positions.positions_of_2003) and whose CA-weighted attributes the game lowered by more
      than MAX_DROP on average: more positions cost more CA
    - players of one nation who have another one in the game than the others of that nation
    - a player of a division the game loaded who is not there (Bury, whose players were at a club FM24 lacks)
    (without a save: such a player whose positions in the file are not those the rule gave him, FM13's left over)
  clubs
    - FOREIGN_SQUAD players or more at a club of another country: a whole squad in the wrong file (Spartak Moscow in Spain's)
    - a captain or vice-captain who is not at the club, or not in the file
    - a club of the rosters json with fewer than MIN_SQUAD players (Bury: the roster named a club none of them is at)
    - a B team whose club has its affiliations cleared and not linked again: no main club in the game (Barcelona B)
    - a club of the season's divisions extinct in FM24 without the record that takes the mark back (Aves and União da Madeira, 2026-12-29)
    - a club no longer extinct whose affiliations are edited, without the record that marks it extinct first: the edits fail (Málaga B)
    - a created person who is a legend or icon and a favourite of one club: shows twice in the game (Raúl, Xavi)
    - a created legend or icon, no favourite, whose number the merge gives to another person: does not show (Mauro Silva)
    - a retired number deleted with the name of an honoree the merge deletes: the number stays blocked (Maldini 17 instead of 3)
    - a club of the rosters json without a goalkeeper, or a player at the extinct club of the same name (Rushden)

Usage:
    python -m retro2003.silent_check <country> [file.xml] [--save game.fm]   (default: the country's final file)
        writes output/2003/fm24/<country>_silent_check.md
"""
import collections
import csv
import datetime
import glob
import json
import os
import pathlib
import re
import struct
import sys
import typing

from extras.player_balancing import balance as B
from fmretro import db_profile as DB
from fmretro import fm21_club_history as C24F
from fmretro import fm21_save_reader as R
from retro2003 import editor_edits, fm13_db_reader, fm24_identity
from retro2003 import attributes
from retro2003.layer.affiliations import lost_links
from retro2003.layer.fields import HEIGHTS, WEIGHTS
from retro2003.layer.identity import fm08_names
from retro2003.layer.declared import DECLARED, fm24_second_nations, undeclared
from retro2003.layer.favourite_clubs import base_persons, deleted_clubs, missing_clubs, most_recent
from retro2003.layer.moves import lost_in_the_port, missing_moves
from retro2003.layer.personality import games, not_from_one_game
from retro2003.layer.checks import empty_db_deleted
from retro2003.layer.second_nations import NATION, P2NI, lost_second_nations, nation_of
from retro2003.layer.club_lists import LEGEND_SINCE, club_relation_records, legend_records
from retro2003.layer.persons import FM13_SHIFT, added_players, file_persons, norm
from retro2003.layer import one_career
from retro2003.layer.career_gaps import career_gaps
from retro2003.layer.careers import _cell_number, empty_careers, fm24_club_ids, installed_clubs, late_careers
from retro2003.layer.shifted_years import shifted_seasons
from retro2003.layer.career_doubts import doubts
from retro2003.layer.id_owners import another_s
from retro2003.layer.installed_careers import file_careers, fm08_careers, installed_careers, own_row, shown_instead
from retro2003.layer.overlay import players_who_coach
from retro2003.layer.port_history import lost_seasons_of
from retro2003.layer.positions import POSITIONS, editor_positions, positions_of_non_players
from retro2003.layer.lists import merged_lists
from retro2003.layer.created_legends import created_as_favourites, lost as lost_legends, twice
from retro2003.layer.clubs import kit_row, kit_value
from retro2003.layer.refused_edits import edits_before_clear, refused_edit
from retro2003.layer.staff_jobs import JOBS, club_in_cm, half_jobs, port_managers
from retro2003.layer import lost_clubs, port
from retro2003.layer.colours import KIT_COLOURS, KITS
from retro2003.layer.records import PACL_ID, PROP_RE, UID_RE, deleted_persons, fourcc, prop_id
from retro2003 import fm24_club_history as C24
from retro2003 import fm24_club_relations as FR
from retro2003 import fm24_comp_history as CH
from retro2003.fm24_club_links import link_types, linked_clubs
from retro2003.fm24_club_relations import ROW
from retro2003.fm24_db_reader import NUMBERED_AGAIN

RETIRED = f'"property" value="{prop_id("Cren")}"'
MULT, HIGH_PA, HIGH_CA = 2 ** 32 + 1, 140, 130
ADDR = 1094992978                 # creation of an entity
FILE_YEARS = 20                   # from a real date to the file's
MIN_SQUAD = 18
FOREIGN_SQUAD = 11       # the country's own players abroad are fewer at one club: 4 at most in the four files
GAME_START = (2023, 7, 1)
BIRTH_YEARS = (1960, 2012)       # of a player at a club, in the file's years (real + 20): 63 to 11 years old
LAST_SEASON = 2003
MAX_DROP = 0.5
CM_PERSONS = "output/extract/cm0304/persons.json"          # fmretro/readers/cm0304.py
EXTRACT_CLUBS = "output/extract/fm13/clubs.json"          # names of clubs FM24 no longer has (fmretro/readers/fm13.py)
COMMON_WORDS = {"calcio", "club", "nuova", "aquila", "sporting", "football", "united", "city", "town", "clube", "esporte", "deportivo", "real", "atletico"}
CLUB_RECORD = re.compile(r'database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
PERSON_UID = re.compile(rb'database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"')
GAME_TEAM = 22          # the place of a player's team (on loan: the team he is at) in his record of an FM24 save
FM24_SHIFT = 4          # a player record of an FM24 save: the FM19 / FM21 offsets + 4
NONE32 = 0xFFFFFFFF
# fields of a player record of an FM24 save whose place was proved with England's save (3,678 players, 2026-12-26):
RECORD_FIELDS = {"PHRP": (1, 50), "PCRP": (3, 50), "PWRP": (5, 50), "PCAB": (7, 1), "PPAB": (9, 1),
                 "Pwes": (127, 1), "Phes": (129, 1)}                               # u16 from the start, file value x n
SMALL_FIELDS = ("PDlf", "PDri", "PDdt", "PDcy", "PDim", "PDij", "PDvt", "PDde")    # u8, 5 x value, 20 at most
BIRTH_FIELDS = {"Peth": 5, "Phcl": 6, "Phln": 7, "Pskt": 8,                        # u8 from the birth date
                "Pada": 17, "Pamb": 18, "Ploy": 19, "Ppre": 20, "Ppro": 21, "Pspo": 22, "Ptem": 23, "Pcvy": 24}
DECLARATION = 122                                                             # u8 from the start: 83 = declared for his country
BIRTH_NATION = 9                                                                  # u32: the nation's place in the game's table
LISTS = {"Clgl": "legends", "CIcl": "icons", "Cfvp": "favourites", "Cdsp": "disliked", "Pfvp": "favourite persons"}
LIST_KIND = {"Cfvp": 1, "Cdsp": 2}          # the list a row of a club's record in the save belongs to


def code(n):
    return int(n).to_bytes(4, "big").decode("latin1")


def read(records):
    """(captains {(club, field): person}, person values {uid: {property: record}})"""
    captains, persons = {}, collections.defaultdict(dict)
    for r in records:
        m = re.search(r'database_table_type" value="(\d+)"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if not m:
            continue
        table, uid, prop = int(m[1]), int(m[2]), code(m[3])
        body = re.split('id="o[ld]vl"', r)[0]                  # what it was before is no value: a deleted contract or captain
        if table == 1:
            persons[uid][prop] = body
        elif table == 3 and prop in ("Tcap", "Tvcp"):
            v = re.search(r'id="Pers" value="(\d+)"', body)
            person = int(v[1]) if v else None
            captains[uid, prop] = person * MULT if person and person <= NONE32 else person         # the port writes FM ids
    return captains, persons


def value(record, pattern=r'id="new_value" value="([^"]*)"'):
    m = re.search(pattern, record or "")
    return m[1] if m else None


def alike(a, b):
    """Two full names with two words in common, or that differ by one letter (Torbinskiy / Torbinsky)."""
    a, b = (norm(x) for x in (a, b))
    if len({w for w in a.split() if len(w) > 3} & {w for w in b.split() if len(w) > 3}) >= 2:
        return True
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a[n + 1:] == b[n + 1:] or a[n + 1:] == b[n:] or a[n:] == b[n + 1:]


def copies_at_two_clubs(persons: dict[int, dict[str, str]]) -> list[tuple[int, int]]:
    """Pairs of players of two clubs with the same birth date, alike names and no different height: one person written twice by the port
    (Jorge Fernandez, Calahorra / Corralejo, 2026-12-27). Miguel Angel, 1.86 and 1.82, are two persons. The birth city is not asked: the
    copies of Michalis Kapsis have two, one of Tzorbatzakis has none (Greece, 2026-12-30); the ten files of before gave no pair more."""
    born = collections.defaultdict(list)
    for u, p in persons.items():
        day = re.search(r'id="new_value" (day="\d+" month="\d+" year="\d+")', p.get("Pdob") or "")
        club = value(p.get("Pcti"), r'id="Ttea" value="(\d+)"')
        if day and club and "PCAB" in p and "DELE" not in p:
            name = " ".join(value(p.get(k)) or "" for k in ("Pfna", "Psna")).strip()
            born[day[1]].append((u, name, int(club) & NONE32, value(p.get("Phes"))))
    return [(u, v) for people in born.values() for i, (u, name, club, height) in enumerate(people)
            for v, other, club2, height2 in people[i + 1:]
            if club != club2 and alike(name, other) and (not height or not height2 or height == height2)]


def without_identity(persons: dict[int, dict[str, str]]) -> list[int]:
    """Players with a club and neither surname, common name nor nation: the id is not in FM24 and nothing gave him the names
    (Angel 6704094, Valencia, a copy of Angel Amarilla, 2026-12-27)."""
    return [u for u, p in persons.items() if "PCAB" in p and "DELE" not in p and value(p.get("Pcti"), r'id="Ttea" value="(\d+)"')
            and value(p.get("Pfna")) and not any(value(p.get(k)) for k in ("Psna", "Pcna")) and "Pnti" not in p]


def renamed_clubs(records, roster):
    """{(old id, its name, id in the rosters json, its name): career rows} of the clubs FM24 lacks and the file has under another id."""
    with open(EXTRACT_CLUBS, encoding="utf-8") as f:
        names = {int(k): v.get("name") or "" for k, v in json.load(f).items()}

    def words(name):
        return {w for w in re.findall(r"\w{4,}", name.lower())} - COMMON_WORDS

    clubs, prop, rows = fm24_club_ids(), int.from_bytes(b"Plhs", "big"), collections.Counter()
    for r in records:
        if f'"property" value="{prop}"' in r[:400]:
            rows.update({int(c) & NONE32 for c in re.findall(r'id="Ttea" value="(\d+)"', r.partition('id="olvl"')[0])} - clubs)
    res = {}
    for old, n in rows.items():
        name = words(names.get(old, ""))
        for c in {int(c) for division in roster["target"].values() for c in division}:
            now = words(roster["names"].get(str(c)) or "")
            if old != c and name and now and (name <= now or now <= name):      # the save leaves out an extinct club of the divisions (Sun Miyazaki)
                res[old, names[old], c, roster["names"][str(c)]] = n
    return res


def after_last_season(records):
    """{uid: year} of the persons and clubs with a club history row dated after LAST_SEASON."""
    res, history = {}, {f'property" value="{int.from_bytes(p, "big")}"' for p in (b"Plhs", b"Clhs")}
    column = f'<unsigned id="id" value="{int.from_bytes(b"year", "big")}"/>'
    for r in records:
        if column in r and any(h in r[:500] for h in history):
            year = re.search(r'<integer id="value" value="(\d+)"', r)
            if year and LAST_SEASON < int(year[1]) < 2100:          # 2100: a row parked while the rows are renamed
                res[int(re.search(r'db_unique_id" value="(\d+)"', r)[1])] = int(year[1])
    return res


def refused_history_deletes(country: str, records: list[str]) -> dict[int, list[int]]:
    """{club uid: seasons} of the club history deletes the editor refuses, so that the season stays: another orde than FM24's row of that
    season, or a position over 127. A club whose list is cleared too loses nothing (Argentina, user's import 2026-12-28)."""
    path = DB.src(f"{country}_fm24_club_history.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        stored = {int(c) * MULT: e["delete"] for c, e in json.load(f).items() if "delete" in e}
    clhs, cleared, res = f'property" value="{int.from_bytes(b"Clhs", "big")}"', set(), collections.defaultdict(list)
    for r in records:
        if clhs not in r[:500]:
            continue
        u = int(re.search(r'db_unique_id" value="(\d+)"', r)[1])
        if 'lsop" value="3"' in r:
            cleared.add(u)
        elif 'lsop" value="2"' in r:
            row = {k: int(v) for k, v in re.findall(r'id="(\w+)" value="(-?\d+)"', r[r.index('id="olvl"'):])}
            rows = [s for s in stored.get(u, []) if s["year"] == row.get("year") and (s["posi"], s["play"]) == (row.get("posi", 255), row.get("play", 255))]
            if 127 < row.get("posi", 0) < 255 or rows and all((s.get("orde") or None) != row.get("orde") for s in rows):
                res[u].append(row["year"])
    return {u: years for u, years in res.items() if u not in cleared}


def position_order(records):
    """[(uid, position, value in the file, value the editor gives)] of the players the editor would change."""
    seq = collections.defaultdict(list)
    for r in records:
        m = re.search(r'database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and code(m[2]) in POSITIONS and value(r):
            seq[int(m[1])].append((code(m[2]), int(value(r))))
    res = []
    for u, rows in seq.items():
        if max(v for _, v in rows) > 1:                         # a non-player otherwise
            file, editor = dict(rows), editor_positions(rows)
            res += [(u, f, v, editor[f]) for f, v in file.items() if max(v, 1) != max(editor[f], 1)]
    return res


def injury_of_birth(country, persons):
    """[(uid, birth year in the file, value in the file, value of the rule)] of the persons FM13 and FM 2008 both give an injury
    proneness (layer.overlay.fm08_fill). A manual edit of the user counts as right."""
    sources = []
    for game in ("fm13", "fm08"):
        with open(DB.src(f"{country}_{game}.json"), encoding="utf-8") as f:
            sources.append(json.load(f))
    edited = {(int(e["uid"]), e["value"]) for e in editor_edits.load(country) if e["property"] == "PDij"}
    res = []
    for k in sources[0].keys() & sources[1].keys():
        u = int(k) * MULT if int(k) <= NONE32 else int(k)
        fm13, fm08 = ((s[k].get("hidden") or {}).get("PDij") for s in sources)
        year, in_file = value(persons.get(u, {}).get("Pdob"), r'id="new_value"[^>]*year="(\d+)"'), value(persons.get(u, {}).get("PDij"))
        if not (fm13 and fm08 and year and in_file) or (u, in_file) in edited:
            continue
        born = int(year) - FM13_SHIFT
        rule = fm13 if born >= 1984 else fm08
        if int(in_file) != rule:
            res.append((u, born, int(in_file), rule))
    return res


def identity(r, F, SU, C):
    """(first name, surname, birth date) of a person record of a save. fm24_identity.identity takes the first place from the end that
    fits, and other bytes after the birth date can fit too, with name ids 0 (Rooney) or the year 1864 (Ledley King): left out here."""
    for p in range(len(r) - 40, 18, -1):
        day, year = struct.unpack_from("<HH", r, p)
        if not (1 <= day <= 366 and 1920 <= year <= 2015):
            continue
        for n in range(0, min(160, p - 18)):
            q = p - n
            if struct.unpack_from("<I", r, q - 4)[0] != n:
                continue
            f, s, c = (struct.unpack_from("<I", r, q - o)[0] for o in (19, 14, 9))
            if f and s and (f in F or f == NONE32) and s in SU and (c in C or c == NONE32):
                return F.get(f), SU[s], str(R.to_date(day, year))
    return None


def save_databases(path: str) -> list[str]:
    """The names of the editor databases a game was started with, as its rules file has them (rgman.dat: [name]["CBDN"])."""
    files, data = R.read_container(path)
    return [n.decode("latin1") for n in re.findall(rb"([A-Za-z0-9_ -]+)CBDN", R.extract(data, files["rgman/rgman.dat"]))]


def one_database(path: str, names: list[str]) -> None:
    """Each country's database has the Empty Database's deletes in it: with two of them the second deletes the first one's base persons again.
    Denmark's first game had Sweden's too, and 124 players were empty records, Wieghorst and Silberbauer among them (2026-12-29)."""
    if len(names) > 1:
        sys.exit(f"{path}: started with the databases {', '.join(names)}, expected only one: start a new game with that country's alone")


def load_save(path, persons):
    """(data, {uid: (start, end)} of the persons of the save). The walk starts at a person of the file kept under his FM24 id."""
    one_database(path, save_databases(path))
    b = R.load_game_db(path)
    base = [u for u in sorted(persons) if u % MULT == 0 and "PCAB" in persons[u] and b.find(struct.pack("<Q", u)) >= 0]
    saved = under_file_ids(fm24_identity.person_records(b, R.find_name_tables(b), base[::max(1, len(base) // 6)][:6]), persons)
    if len(persons.keys() & saved.keys()) <= len(persons) / 2:
        sys.exit(f"{path}: {len(persons.keys() & saved.keys())} of the file's {len(persons)} persons found, more than half expected: "
                 "is it a game of this file?")
    return b, saved


def under_file_ids(saved: dict[int, tuple[int, int]], persons: typing.Collection[int]) -> dict[int, tuple[int, int]]:
    """The records of the save under the file's ids: the merge gives a created person a new uid that keeps the file's high half (188 of the
    288 players of Sweden the file has under an FM24 id, Källström among them; 2026-12-29). A high half two persons share is left alone."""
    halves, in_file = collections.Counter(u >> 32 for u in saved), collections.Counter(u >> 32 for u in persons)
    file = {u >> 32: u for u in persons if in_file[u >> 32] == 1}
    return {file[u >> 32] if halves[u >> 32] == 1 and u not in persons and u >> 32 in file else u: at for u, at in saved.items()}


def game_positions(b, saved, persons):
    """[(uid, position, file value, game value)] where the game differs from the file in a way a player sees.
    The person is found by uid, or by first name + surname + birth date (created persons are re-keyed)."""
    names = R.find_name_tables(b)
    found, by_name = {}, collections.defaultdict(list)
    for u, (s, e) in saved.items():
        r = b[s:e]
        x = r[0] in (2, 3) and len(r) > 140 and identity(r, *names)
        if x:
            found[u] = {k: r[o + FM24_SHIFT] for k, o in R.POSITIONS.items()}
            by_name[x].append(u)
    res, missing, players = [], [], 0
    for u, p in persons.items():
        file = {k: int(value(p[k])) for k in R.POSITIONS if value(p.get(k)) is not None}
        if not file or max(file.values()) < 15:
            continue
        players += 1
        game = found.get(u)
        day = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', p.get("Pdob") or "")
        if not game and day:
            born = f"{int(day[3]):04d}-{int(day[2]):02d}-{int(day[1]):02d}"
            same = by_name.get((value(p.get("Pfna")), value(p.get("Psna")), born), [])
            game = found[same[0]] if len(same) == 1 else None
        if not game or max(game.values()) > 20:
            missing.append(u)
            continue
        res += [(u, k, file.get(k, 0), game[k]) for k in R.POSITIONS
                if (game[k] >= 15 and file.get(k, 0) < 10) or (file.get(k, 0) >= 18 and game[k] < 15)]
    print(f"  positions: {players} players, {len(missing)} not found in the save")
    return res, missing


def game_fields(b, saved, persons):
    """[(uid, field, file value, game value)] of the fields of RECORD_FIELDS, SMALL_FIELDS and BIRTH_FIELDS that differ, and of the
    nation: its place in the game's table is the one most players of the nation have. The players found by name and birth date."""
    names, by_name = R.find_name_tables(b), collections.defaultdict(list)
    for u, p in persons.items():
        day = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', p.get("Pdob") or "")
        if day and "PCAB" in p:
            by_name[value(p.get("Pfna")), value(p.get("Psna")), f"{int(day[3]):04d}-{int(day[2]):02d}-{int(day[1]):02d}"].append(u)
    res, nations, compared = [], collections.defaultdict(list), 0
    for s, e in saved.values():
        r = b[s:e]
        x = r[0] in (2, 3) and len(r) > 140 and identity(r, *names)
        same = by_name.get(x, []) if x else []
        if len(same) != 1:
            continue
        u, p, year = same[0], persons[same[0]], int(x[2][:4])
        born = max(r.rfind(struct.pack("<HH", d, year)) for d in {n for n in range(1, 367) if str(R.to_date(n, year)) == x[2]})
        compared += 1
        for field, (at, times) in RECORD_FIELDS.items():
            v = value(p.get(field))
            if v and int(v) > 0 and (g := struct.unpack_from("<H", r, at)[0]) != int(v) * times:
                res.append((u, field, v, g / times))
        for field in SMALL_FIELDS:
            v, offset = value(p.get(field)), R.NON_CA[field] + FM24_SHIFT
            if field in ("PDlf", "PDri") and r[offset] == 100 and int(v or 0) == max(int(value(p.get(f)) or 0) for f in ("PDlf", "PDri")):
                continue                                        # the game takes the stronger foot to 20
            if v and int(v) > 0 and abs(r[offset] / 5 - min(int(v), 20)) >= 2:          # the game moves a 19 to 20
                res.append((u, field, v, r[offset] / 5))
        if value(p.get("PnrI")) == str(DECLARED) and r[DECLARATION] != DECLARED:
            res.append((u, "PnrI", DECLARED, r[DECLARATION]))
        for field, at in BIRTH_FIELDS.items():
            v = value(p.get(field))
            if v and int(v) > 0 and r[born + at] != int(v):               # 0: not known, the game picks one
                res.append((u, field, v, r[born + at]))
        nation = value((p.get("Pnti") or "").partition("new_value")[2], r'id="Nnat" value="(\d+)"')
        if nation:
            nations[int(nation) & NONE32].append((u, struct.unpack_from("<I", r, born + BIRTH_NATION)[0]))
    for nation, people in nations.items():
        usual = collections.Counter(g for _, g in people).most_common(1)[0][0]
        res += [(u, "Pnti", nation, f"entry {g}, the others of the nation {usual}") for u, g in people if g != usual]
    print(f"  fields: {compared} players compared")
    return res


def game_drops(b, saved, persons, wanted):
    """{uid: (mean drop, attributes compared)} from the file to the game, of the CA-weighted attributes the file gives."""
    names, by_name = R.find_name_tables(b), collections.defaultdict(list)
    for u in wanted:
        p = persons.get(u, {})
        day = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', p.get("Pdob") or "")
        if day:
            by_name[value(p.get("Pfna")), value(p.get("Psna")), f"{int(day[3]):04d}-{int(day[2]):02d}-{int(day[1]):02d}"].append(u)
    res = {}
    for s, e in saved.values():
        r = b[s:e]
        x = r[0] in (2, 3) and len(r) > 140 and identity(r, *names)
        same = by_name.get(x, []) if x else []
        if len(same) != 1:
            continue
        p = persons[same[0]]
        keeper = int(value(p.get("Pgoa")) or 0) >= 15
        rows = [int(v) - r[at + FM24_SHIFT] / 5 for a, at in R.SHIFTED.items()
                if (keeper or a not in attributes.FM13_GK_BYTES) and (v := value(p.get(a))) and int(v) > 0]
        if rows:
            res[same[0]] = (sum(rows) / len(rows), len(rows))
    return res


def ended_loan(person: typing.Mapping[str, str]) -> tuple[int, str] | None:
    """(club, end) of a loan that ends before the game starts (Tulio at Mito, Japan, 2027-01-01: the port ends it a year early)."""
    club = value((person.get("PLcl") or "").partition("new_value")[2], r'id="Ttea" value="(\d+)"')
    end = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', person.get("PLed") or "")
    if not club or not end or (int(end[3]), int(end[2]), int(end[1])) >= GAME_START:
        return None
    return int(club) & NONE32, f"{end[1]}/{end[2]}/{end[3]}"


def value_club(persons: typing.Mapping[int, dict], u: int, prop: str) -> int | None:
    """The club (or, for a loan, the club he is at) a person's record gives: its new value, not the old one."""
    club = value((persons[u].get(prop) or "").partition("new_value")[2].partition('id="odvl"')[0], r'id="Ttea" value="(\d+)"')
    return int(club) & NONE32 if club else None


def clubs_of_the_game(file: typing.Mapping[int, tuple[int | None, int | None]], teams: typing.Mapping[int, int]) -> dict[int, tuple[int, int]]:
    """{uid: (place, place of his club-mates)} of the players the game has with another club's: file = {uid: (club, club on loan)}, teams =
    {uid: place of his team in the game's table}. A club has more than one team (first, reserves, youth) and a team one club."""
    votes = collections.defaultdict(collections.Counter)
    for u, team in teams.items():
        votes[team][file[u][1] or file[u][0]] += 1
    return {u: (team, votes[team].most_common(1)[0][0]) for u, team in teams.items() if votes[team].most_common(1)[0][0] != (file[u][1] or file[u][0])}


def game_clubs(b: bytes, saved: dict[int, tuple[int, int]], persons: dict[int, dict]) -> dict[int, tuple[int, int]]:
    """The players who share a team with another club's in the game; the place of the team is 22 bytes into a player's record (Japan's save,
    2027-01-01, when the user saw "players of other clubs": none, but for the loans)."""
    file = {u: (value_club(persons, u, "Pcti"), value_club(persons, u, "PLcl")) for u in persons if "PCAB" in persons[u]}
    teams = {u: struct.unpack_from("<I", b, saved[u][0] + GAME_TEAM)[0] for u, (club, loan) in file.items()
             if (club or loan) and u in saved and b[saved[u][0]] in (2, 3)}
    print(f"  clubs: {len(teams)} players compared")
    return clubs_of_the_game(file, {u: t for u, t in teams.items() if t != NONE32})


def game_second_nations(b, saved, records) -> list[tuple[int, int]]:
    """[(uid, nation)] of the second nations the file adds to persons under an FM24 id and the save does not have (Javier Zanetti, 2026-12-29)."""
    names, nations = R.find_name_tables(b), R.walk_index_table(b, b.find(struct.pack("<III", 150, 776, 776)))
    wanted = collections.defaultdict(set)
    for r in records:
        if f'"property" value="{P2NI}"' in r[:400]:
            u = int(re.search(r'db_unique_id" value="(\d+)"', r)[1])
            if 'id="lsop" value="3"' in r:
                wanted[u].clear()
            elif NATION.search(r):
                wanted[u].add(nation_of(r))
    res, compared = [], 0
    for u in (u for u, n in wanted.items() if n and u % MULT == 0 and u in saved):
        s, e = saved[u]
        x = fm24_identity.identity(b[s:e], *names)
        if x:
            compared += 1
            there = {row["nation"] for row in fm24_identity.other_nations(b[s:s + x[0] + 40 + 16 * 64], x[0], nations)}
            res += [(u, n) for n in sorted(wanted[u] - there)]
    print(f"  second nations: {compared} persons compared")
    return res


def game_lists(b, saved, lists):
    """[(club, list, person)] of the persons under an FM24 id whom the file puts in a club's list and the save does not have there."""
    index = {struct.unpack_from("<I", b, e)[0]: u for u, (_, e) in saved.items()}
    wanted = [(int(club) & NONE32, prop, [r["person"] for r in rows if r["person"] and r["person"] % MULT == 0 and r["person"] in saved])
              for (club, prop), rows in lists.items() if prop in LIST_KIND]
    wanted = [w for w in wanted if w[2]]
    clubs, table, end = {c for c, _, _ in wanted}, {}, min(s for s, _ in saved.values())
    near = [(m.start(), *struct.unpack("<II", m[1] + m[2])) for m in re.finditer(rb"(?s)(?=(.{4})(.{4})\2)", b[:min(end, 8_000_000)])]
    near = [x for x in near if x[2] and x[1] < 100_000]
    # the clubs, [index][id][id] after each record: the chain through a wanted club that has most of them (cities have such ids too)
    for at in [n for n, x in enumerate(near) if x[2] in set(sorted(clubs)[:8])]:
        chain = [near[at]]
        for rows, step in ((near[at + 1:], 1), (reversed(near[:at]), -1)):
            last = near[at]
            for x in rows:
                if 0 < (x[1] - last[1]) * step < 4 and abs(x[0] - last[0]) < 100_000:
                    chain.append(x)
                    last = x
        chain.sort()
        this = {u: (o0, o) for (o0, _, _), (o, _, u) in zip(chain, chain[1:])}
        table = max(table, this, key=lambda t: len(clubs & t.keys()))
    known = [w for w in wanted if w[0] in table]
    print(f"  favourites / disliked: {len(known)} of {len(wanted)} lists compared")
    res = []
    for club, prop, people in known:
        s, e = table[club]
        there = {index.get(struct.unpack("<I", m[1])[0]) for m in ROW.finditer(b, s, e) if m[3][0] == LIST_KIND[prop]}
        res += [(club, prop, u) for u in people if u not in there]
    return res


def game_shows_fm24_career(b: bytes, saved: dict[int, tuple[int, int]], persons: typing.Container[int]) -> list[int]:
    """The players of the file without career rows in the save (bit 3 of the byte 6 before the trailer) whose career in the installed database
    goes on after 2003: the game shows that one (Fernandinho, Brazil's save of 2026-12-28)."""
    without = {u // MULT for u, (s, e) in saved.items() if u % MULT == 0 and u in persons and b[s] in (2, 3) and not b[e - 6] >> 3 & 1}
    return sorted(i * MULT for i, rows in installed_careers(without).items() if any(r["year"] >= DB.SEASON_END_YEAR - 1 for r in rows))


def foreign_squads(country: str, squad: typing.Mapping[int, int]) -> dict[int, int]:
    """{club: players} of the clubs of another nation (retro2003.fm24_nations) with FOREIGN_SQUAD players or more in the file."""
    with open(DB.ref("nations", f"{country}.json"), encoding="utf-8") as f:
        nation = json.load(f)["nation"]
    try:
        with open(DB.src("save_club_nations.json"), encoding="utf-8") as f:
            nations = json.load(f)
    except FileNotFoundError:
        print("  not checked, squads of another country: save_club_nations.json missing (python -m retro2003.fm24_nations)")
        return {}
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        own = {int(c) for clubs in json.load(f)["target"].values() for c in clubs}      # Tavriya (1896): Crimea is a nation of its own in FM24
    return {club: n for club, n in squad.items() if n >= FOREIGN_SQUAD and club not in own and nations.get(str(club), nation) != nation}


def built_elsewhere(country: str) -> dict[str, set[int]]:
    """{other country: the persons its built file has records of}."""
    res = {}
    for path in sorted(glob.glob(DB.ref("rosters", "*.json"))):
        other = os.path.basename(path)[:-5]
        built = DB.out(f"{other}_fm24_final.xml")
        if other != country and os.path.exists(built):
            with open(built, "rb") as f:
                res[other] = set(map(int, PERSON_UID.findall(f.read())))
    return res


def other_files(elsewhere: dict[str, set[int]], uids: typing.Iterable[int]) -> dict[int, list[str]]:
    """{person: the other countries whose built file has records of his}."""
    uids, res = set(uids), collections.defaultdict(list)
    for other, persons in elsewhere.items():
        for u in uids & persons:
            res[u].append(other)
    return res


def high_halves_elsewhere(elsewhere: dict[str, set[int]], uids: typing.Iterable[int]) -> list[tuple[int, int, str]]:
    """(person, person of another country's file, country) of the created persons with one high half: with both countries in one merge one of
    them is lost (Paul Scally, England, whom the port made from a copy of Brazil's Danilo Larangeira; 2026-12-27)."""
    uids = set(uids)
    return [(u, v, other) for other, persons in elsewhere.items()
            for group in shared_high_halves(uids | persons) for u in group if u in uids for v in group if v in persons and v != u]


def affiliations_without_mark(records: list[str], unlinked: typing.Container[int] = ()) -> dict[int, int]:
    """{club: affiliation edits after its record "not extinct", with no "extinct" before it}. The mark removes the club's
    affiliations and the port writes them again; if they were not removed, the edits find no row or a club already there. unlinked: clubs FM24 has as
    extinct and without any link (extinct_without_links): nothing to remove, the edits write a new row (Café Opera 2533, false alarm, 2026-12-29)."""
    marked, revived, res = set(), set(), collections.Counter()
    for r in records:
        m = CLUB_RECORD.search(r[:400])
        if not m:
            continue
        club, prop = int(m[1]), code(m[2])
        if prop == "Cext":
            if 'id="new_value" value="true"' in r:
                marked.add(club)
            elif club not in marked and club & NONE32 not in unlinked:
                revived.add(club)
        elif prop == "Cafl" and revived and re.search(r'id="lsop" value="1"', r):
            res.update(revived & ({club} | {int(c) if int(c) > NONE32 else int(c) * MULT for c in re.findall(r'id="Cclu" value="(\d+)"', r)}))
    return dict(res)


def fm24_extinct_clubs() -> set[int]:
    """The clubs FM24's installed database has as extinct: no nation in the first field of the club's record (table_3.dat, byte 1). True for the
    clubs the port brings back (Naval, Odivelas) and France's Sète and Poissy; none of the 1,100 clubs FM24 has in the divisions of the
    first eight countries, but for reserve teams, which have no nation of their own either."""
    clubs = FR.club_records(C24.server_tables(C24.FM24_DB, ["table_3.dat"])["table_3.dat"])[1]
    return {club for club, record in clubs.items() if record[1:5] == b"\xff" * 4}


def extinct_without_links() -> set[int]:
    """The clubs FM24's installed database has as extinct and in no row of club_links.dat, on either side."""
    t = C24.server_tables(C24.FM24_DB, ["table_3.dat", "club_links.dat"])
    return fm24_extinct_clubs() - linked_clubs(t["club_links.dat"], C24.index_table(t["table_3.dat"]))


def installed_links() -> dict[tuple[int, int], set[int]]:
    t = C24.server_tables(C24.FM24_DB, ["table_3.dat", "club_links.dat"])
    return link_types(t["club_links.dat"], C24.index_table(t["table_3.dat"]))


def other_affiliations(records: typing.Iterable[str], links: dict[tuple[int, int], set[int]]) -> list[tuple[int, int, int]]:
    """(club, affiliate, type) of the edits and deletes of FM24's own affiliations (before the list's first add or clear) that name a type
    FM24 does not have them by: refused, the link stays (Red Star and Grafičar, Serbia's first import, 2027-01-01). links: link_types."""
    cafl, own, res = f'"property" value="{prop_id("Cafl")}"', set(), []
    for r in records:
        op = re.search(r'id="lsop" value="(\d)"', r) if cafl in r[:400] else None
        if not op:
            continue
        club = int(UID_RE.search(r)[1]) & NONE32
        if op[1] not in "12":
            own.add(club)
        elif club not in own:
            old = r.split('<record id="olvl">')[-1]
            team, kind = re.search(r'id="Cclu" value="(\d+)"', old), re.search(r'id="type" value="(\d+)"', old)
            kinds = links.get((club, int(team[1]) & NONE32)) if team and kind else None
            if kinds and int(kind[1]) not in kinds:
                res.append((club, int(team[1]) & NONE32, int(kind[1])))
    return res


def achievements_of_absent_clubs(records: typing.Iterable[str], clubs: typing.Container[int]) -> dict[int, set[int]]:
    """{person: the clubs FM24 lacks} of the achievement changes (Pacl) that set one, as the team or as the opponent."""
    res = collections.defaultdict(set)
    for r in records:
        m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and m[2] == PACL_ID and 'database_table_type" value="1"' in r[:200]:
            club = re.search(r'<large id="Ttea" value="(\d+)"', r.split('<record id="olvl">')[0])
            if club and int(club[1]) & NONE32 not in clubs:
                res[int(m[1])].add(int(club[1]) & NONE32)
    return dict(res)


def trained_at_absent_clubs(records: typing.Iterable[str], clubs: typing.Container[int]) -> dict[int, set[int]]:
    """{person: the clubs FM24 lacks} of the trained-at-club changes (Phgc) that set one (Apelstav, Sweden, 2026-12-29)."""
    phgc, res = prop_id("Phgc"), collections.defaultdict(set)
    for r in records:
        m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and m[2] == phgc and 'database_table_type" value="1"' in r[:200]:
            club = re.search(r'id="Cclu" value="(\d+)"', r.split('<record id="olvl">')[0])
            if club and int(club[1]) & NONE32 not in clubs:
                res[int(m[1])].add(int(club[1]) & NONE32)
    return dict(res)


def at_absent_clubs(records: typing.Iterable[str], clubs: typing.Container[int]) -> dict[tuple[str, int], set[int]]:
    """{(property, person or club): the clubs FM24 lacks} of the contracts (Pcti) and rivals (Crvc) that set one, or start from one."""
    props, res = {prop_id("Pcti"): "Pcti", prop_id("Crvc"): "Crvc"}, collections.defaultdict(set)
    for r in records:
        m = re.search(r'db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if m and m[2] in props:
            named = r if props[m[2]] == "Crvc" else r.split('id="odvl"')[0]         # the old club of a contract is not compared by the editor
            res[props[m[2]], int(m[1])] |= {int(c) & NONE32 for c in re.findall(r'id="(?:Ttea|Cclu)" value="(\d+)"', named) if int(c) & NONE32 not in clubs}
    return {k: v for k, v in res.items() if v}


# one common name and birth date, two persons: Miguel Ángel González Álvarez and Miguel Ángel Martín Tejedor (Spain)
TWO_PERSONS = {frozenset((1197569508420000962, 3708947258460774932))}


def without_nationality(records: list[str], persons: dict[int, dict[str, str]]) -> list[int]:
    """Players FM24 had whom the file creates again with no nation. The merge gives them another: Yannick Quesnel, French, is Portuguese in the
    day-one save (Portugal 20, Argentina 38 persons, 2026-12-29). A person of the port without one is English in the game (Kenny Pavey)."""
    again = {int(re.findall(r'id="db_unique_id" value="(\d+)"', r)[-1]) for r in records if f'"property" value="{ADDR}"' in r[:400]}
    return [u for u in sorted(again) if u % MULT == 0 and "PCAB" in persons.get(u, {}) and "Pnti" not in persons[u]]


def other_nationality(persons: dict[int, dict[str, str]], known: dict[str, int]) -> list[tuple[int, int, int]]:
    """[(uid, nation of the file, FM24's)] of the persons whose nation is not the installed one. A few are right (the player changed it after
    2003); Firmin Sanon of Burkina Faso, 9, was Algerian, 5, and Titi Buengo had an id that is no nation (France, 2026-12-30)."""
    found = []
    for u, p in persons.items():
        nation = re.search(r'id="Nnat" value="(\d+)"', re.split(r'<\w+ id="odvl"', p.get("Pnti") or "")[0])
        own = known.get(str(u))
        if nation and own and not (u % MULT == 0 and u // MULT >= NUMBERED_AGAIN):
            n = int(nation[1])
            n = n // MULT if n >= MULT else n
            if n != own:
                found.append((u, n, own))
    return found


def impossible_birth(person: dict[str, str]) -> int | None:
    """The birth year (in the file) of a player when it is outside BIRTH_YEARS: a typing error of the port the game keeps as his age."""
    year = value(person.get("Pdob"), r'id="new_value" day="\d+" month="\d+" year="(\d+)"')
    return int(year) if year and not BIRTH_YEARS[0] <= int(year) <= BIRTH_YEARS[1] else None


def without_contract(records: typing.Iterable[str], persons: dict[int, dict[str, str]]) -> list[int]:
    """Created players without any contract record: at no club in the game (Sotiris Kyrgiakos and Pantelis Konstantinidis, Panathinaikos, 2026-12-30)."""
    created = {int(re.findall(r'id="db_unique_id" value="(\d+)"', r)[-1]) for r in records if f'"property" value="{ADDR}"' in r[:400]}
    return [u for u, p in persons.items() if u in created and "PCAB" in p and "DELE" not in p and "Pcti" not in p]


def lost_contracts(records: typing.Iterable[str], persons: dict[int, dict[str, str]], cm: dict[str, dict]) -> dict[int, int]:
    """{created player without a contract: his club in CM 03/04}, the same person by names and birth date. A player without a club there too had none
    in 2003 (Luis Islas)."""
    players, res = without_contract(records, persons), {}
    if not players:
        return res
    clubs = collections.defaultdict(set)
    for v in cm.values():
        if v.get("club") and v.get("dob") and v.get("type") in (2, 3):
            clubs[v["dob"]].add((" ".join(v[k] or "" for k in ("Pfna", "Psna", "Pcna")), v["club"]))
    for u in players:
        day = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', persons[u].get("Pdob") or "")
        if day:
            name = " ".join(value(persons[u].get(k)) or "" for k in ("Pfna", "Psna", "Pcna"))
            born = f"{int(day[3]) - FILE_YEARS}-{int(day[2]):02d}-{int(day[1]):02d}"
            found = {club for other, club in clubs[born] if alike(name, other)}
            if len(found) == 1:
                res[u] = found.pop()
    return res


def at_reserve_teams(records: typing.Iterable[str], roster: dict[str, typing.Any]) -> dict[int, int]:
    """{person: reserve team} of the last contract, for the teams the rosters json takes out of the divisions."""
    teams = {b["team"] for b in (roster.get("b_team_division") or {}).values() if b.get("target") is None}
    last = {}
    for r in records:
        if f'"property" value="{prop_id("Pcti")}"' in r[:400]:
            club = re.search(r'id="(?:DBID|Ttea)" value="(\d+)"/>\s*</record>', r.partition('id="odvl"')[0])
            last[int(re.search(r'db_unique_id" value="(\d+)"', r)[1])] = int(club[1]) if club else None
    return {u: club for u, club in last.items() if club in teams}


def players_as_staff(records: typing.Iterable[str]) -> list[int]:
    """Persons whose last type (Ptyp) is 1, no player, and who have a CA of a player."""
    kinds, able = {}, set()
    for r in records:
        for prop in ("Ptyp", "PCAB"):
            if f'"property" value="{prop_id(prop)}"' in r[:400]:
                u, new = int(re.search(r'db_unique_id" value="(\d+)"', r)[1]), re.search(r'id="new_value" value="(\d+)"', r)
                if new and prop == "Ptyp":
                    kinds[u] = new[1]
                elif new and int(new[1]):
                    able.add(u)
    return [u for u, kind in kinds.items() if kind == "1" and u in able]


def full_name_of_another(persons: dict[int, dict[str, str]]) -> list[tuple[int, str, str]]:
    """[(uid, name, full name)] of the base persons numbered again in every game whose full name shares no word with their name: Hakan Şükür
    was Liam Hjaltason Johannesen, FM24's owner of his number (Turkey, 2026-12-30)."""
    res = []
    for u, p in persons.items():
        full = value(p.get("Pfln"), r'id="new_value" value="([^"]*)"')
        name = " ".join(filter(None, (value(p.get(k), r'id="new_value" value="([^"]*)"') for k in ("Pfna", "Psna", "Pcna"))))
        if u % MULT == 0 and u // MULT >= NUMBERED_AGAIN and full and name and not set(norm(full).split()) & set(norm(name).split()):
            res.append((u, name, full))
    return res


def refused_kit_edits(records: typing.Iterable[str]) -> dict[tuple[int, str], int]:
    """{(club, kit list): edits whose old row has another colour than the edit before gave it}: the editor reads a number as blue, green, red, so
    a colour of an old editor is stored with red and blue exchanged and the next edit of the row finds nothing (Uralan 9, Chita 1, Gretna 3,
    Ankaraspor 3: user's prints, 2026-12-30 and 31; layer.colours)."""
    given, res = {}, collections.Counter()
    for r in records:
        prop = PROP_RE.search(r[:400])
        if not prop or prop.group(1) not in KITS or '<record id="olvl">' not in r:
            continue
        club, name, row = int(UID_RE.search(r).group(1)) // MULT, fourcc(prop.group(1)), kit_row(r)
        head = r.split('<record id="olvl">', 1)[0]
        column = re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', head)
        key = club, name, row.get("kit_part")
        if 'id="lsop" value="4"' in head:                       # a copy: a new row, with the colours of its old value
            given.pop(key, None)
        if 'id="lsop" value="1"' not in head or not column:
            continue
        column = fourcc(column.group(1))
        stored = given.get(key, {})
        res[club, name] += any(row.get(c) != v and row.get(c) == v[::-1] for c, v in stored.items())
        if column in KIT_COLOURS:
            given[key] = {**stored, column: kit_value(column, head)}
    return {k: n for k, n in res.items() if n}


def fm13_namesakes(fm13: dict[str, dict], fm08: dict[str, dict]) -> list[str]:
    """Persons paired in FM13 by the birth year alone, whom FM 2008 has under another id with the file's exact birth date: the FM13 one is
    probably another player of the same name (Lobanov, Fernando Martinez: Russia, 2026-12-31). Wrong: a row without fm13_id in fm13_matches."""
    return [f"{v.get('Pfna') or ''} {v.get('Psna') or ''} ({u}), born {v['file_dob']}: FM13 {v['fm13_id']}, {v['dob']}; FM 2008 {fm08[u]['fm08_id']}"
            for u, v in fm13.items() if v.get("file_dob") and u in fm08 and fm08[u].get("fm08_id") not in (None, v["fm13_id"])
            and fm08[u].get("dob") == v["file_dob"]]


def names_misread(saved: dict[str, list], known: dict[str, dict]) -> list[str]:
    """Persons whose name in the FM23 save is not FM24's: seven Danes were read as "Oldřich Kugen", two of them reached the file (2026-12-29).
    The numbers every game gives again belong to two persons (Arif Erdem 2000067150, Francesco La Corte in FM24)."""
    return [f"{i}: {' '.join(n for n in name if n)} / FM24 {known[i].get('Pfna') or ''} {known[i].get('Psna') or ''}" for i, name in saved.items()
            if i in known and int(i) < NUMBERED_AGAIN and not fm13_db_reader.names_agree(name, [known[i].get(k) for k in ("Pfna", "Psna", "Pcna")])]


def same_common_name(persons: dict[int, dict[str, str]]) -> list[tuple[str, str, list[int]]]:
    """(name, birth date, persons) of those with one birth date whose common name is another's common or full name: the port has one player
    twice, his full name written in two ways (Hélder Sousa and Hélder Bruno Macedo Sousa)."""
    groups = collections.defaultdict(set)
    for u, p in persons.items():
        day = value(p.get("Pdob"), r'id="new_value" (day="\d+" month="\d+" year="\d+")')
        names = [norm(value(p.get(k)) or "") for k in ("Pfna", "Psna", "Pcna")]
        if day:
            for name in {names[2], f"{names[0]} {names[1]}".strip()} - {""}:
                groups[name, " ".join(re.findall(r"\d+", day))].add((u, tuple(names[:2])))
    return [(name, day, sorted(u for u, _ in who)) for (name, day), who in sorted(groups.items())
            if len({full for _, full in who}) > 1 and frozenset(u for u, _ in who) not in TWO_PERSONS]


def added_by_lists() -> dict[tuple[str, str], list[tuple[str, int]]]:
    """{(name, real birth date): [(country, id)]} of the players the countries' lists add (cm0304_players, young_players)."""
    out = collections.defaultdict(list)
    for folder in ("cm0304_players", "young_players"):
        for path in sorted(glob.glob(DB.ref(folder, "*.csv"))):
            with open(path, encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    out[norm(row["person"]), row["birth"]].append((os.path.basename(path)[:-4], int(next(iter(row.values())))))
    return out


def pairs_of(country: str) -> dict[str, dict[int, int]]:
    """{source: {uid of the file: id of the game}} of the FM13, FM 2008 and CM 03/04 readers, those that have run."""
    res = {}
    for source, field in (("fm13", "fm13_id"), ("fm08", "fm08_id"), ("cm0304_history", "cm_id")):
        path = DB.src(f"{country}_{source}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                res[source] = {int(k) * MULT if int(k) < 2 ** 32 else int(k): v[field] for k, v in json.load(f).items() if v.get(field)}
    return res


def added_twice(added: typing.Collection[int], pairs: dict[str, dict[int, int]]) -> list[tuple[int, int, str]]:
    """(id, uid of the other person, source) of a player added by the country's lists whose id is the pair of another person of the file: he would
    be in the game twice. Marko Boskovic (5743151, Serbia, 2027-01-01): born in 1985 in CM 03/04 and in 1982 in the file."""
    return sorted({(i, u, source) for source, of in pairs.items() for u, i in of.items() if i in added and u != i * MULT})


def added_namesakes(persons: dict[int, dict[str, str]], added: typing.Collection[int], successor: dict[int, int]) -> list[tuple[int, int]]:
    """(id, uid of the other person) of a player added by the country's lists while the file has another with his name at his club, or with his name
    and CA: Jan Talesnikov / Telesnikov, Ashdod, born in February and in December of 1972, and Ehud Cahila, at the later id of Beitar Tel-Aviv.
    Both were in the game twice; neither the birth date nor the pairs showed them (Israel, 2027-01-02)."""
    def seen(p):
        club = int(value(p.get("Pcti"), r'id="Ttea" value="(\d+)"') or 0) & NONE32
        return " ".join(filter(None, (value(p.get("Pfna")), value(p.get("Psna"))))), successor.get(club, club), value(p.get("PCAB"))
    others = {u: seen(p) for u, p in persons.items() if "PCAB" in p and "DELE" not in p}
    res = []
    for i in added:
        if i * MULT in others:
            name, club, ca = others[i * MULT]
            res += [(i, u) for u, (other, club2, ca2) in others.items() if u != i * MULT
                    and (club and club == club2 and alike(name, other) or norm(name) == norm(other) and ca == ca2)]
    return sorted(res)


def added_under_another_id(persons: dict[int, dict[str, str]], lists: dict[tuple[str, str], list[tuple[str, int]]]) -> list[tuple[int, str, int]]:
    """(person, country, id) of those a country's list adds under another id: Emmanuel Olisadebe was in Poland's file without a contract, by
    his nationality, and in Greece's at Panathinaikos (710487; Poland, 2026-12-31). He goes to split_fm_xml.ADDED_UNDER_ANOTHER_ID."""
    res = []
    for u, p in persons.items():
        day = re.findall(r"\d+", value(p.get("Pdob"), r'id="new_value" (day="\d+" month="\d+" year="\d+")') or "")
        if day:
            name = norm(" ".join(filter(None, (value(p.get("Pfna")), value(p.get("Psna"))))))
            real = f"{int(day[2]) - FILE_YEARS}-{int(day[1]):02d}-{int(day[0]):02d}"
            res += [(u, country, i) for country, i in lists.get((name, real), ()) if u != i * MULT]
    return res


def left_extinct(records: list[str], clubs: set[int], extinct: set[int]) -> set[int]:
    """The clubs of the divisions that FM24 has as extinct and whose last record does not say otherwise."""
    last = {}
    for r in records:
        m = CLUB_RECORD.search(r[:400])
        if m and code(m[2]) == "Cext":
            last[int(m[1]) // MULT] = 'id="new_value" value="true"' in r
    return {c for c in clubs if last.get(c, c in extinct)}


def coaches_without_staff(country: str, persons: dict[int, dict[str, str]]) -> dict[int, list[str]]:
    """{person: what the file lacks} of the players who coach later: type 3 (player and non-player) and FM13's staff values."""
    res = {}
    for u, staff in players_who_coach(country).items():
        if u in persons:
            lacks = [k for k in staff if value(persons[u].get(k)) is None] + ["type 3"] * (value(persons[u].get("Ptyp")) != "3")
            if lacks:
                res[u] = lacks
    return res


def shared_high_halves(uids: typing.Iterable[int]) -> list[list[int]]:
    """The created persons whose uids have the same high half. The merge gives new low halves and keeps one person of each group: Verza (with
    Roberto Canella) was not in Spain's game, Chris Smith and Daryl Allen not in England's (2026-12-27). A base person is not
    touched by a created one with his id as the high half (Widdrington, Clare)."""
    groups = collections.defaultdict(list)
    for u in sorted(set(uids)):
        if u % MULT:
            groups[u >> 32].append(u)
    return [group for group in groups.values() if len(group) > 1]


def deleted_high_halves(uids: typing.Iterable[int], gone: typing.Container[int]) -> list[int]:
    """The created persons whose high half is the id of a base person in `gone` (deleted by the Empty Database) without records in the file:
    Rodolfo (Fluminense) was an empty record in Brazil's game (2026-12-28). With the base person written again both are there (Clare and
    Widdrington, England). `uids`: the persons the file writes and does not delete."""
    uids = set(uids)
    return sorted(u for u in uids if u % MULT and u >> 32 in gone and (u >> 32) * MULT not in uids)


def typing_errors(person: typing.Mapping[str, str]) -> list[tuple[str, int]]:
    """(attribute, value) of 100 or more. The game cuts 21 to 99 to 20 (England and Italy, 2026-12-28), but from 100 on most come out
    as another number: Ryan King's right foot 144 -> 8."""
    fields = [*attributes.ATTRIBUTES, *SMALL_FIELDS]
    return [(a, int(x)) for a in dict.fromkeys(fields) if (x := value(person.get(a))) and int(x) >= 100]


def impossible_dates(records: typing.Iterable[str]) -> list[tuple[int, str]]:
    """(owner, day/month/year) of the dates no calendar has: René Schnitzler's birth, day 177 of month 12 of 1900 (Germany, 2026-12-28)."""
    res = []
    for r in records:
        for day, month, year in re.findall(r'<date id="[^"]*" day="(-?\d+)" month="(-?\d+)" year="(-?\d+)"', r):
            try:
                datetime.date(int(year), int(month), int(day))
            except ValueError:
                owner = re.search(r'db_unique_id" value="(\d+)"', r)
                res.append((int(owner[1]) if owner else 0, f"{day}/{month}/{year}"))
    return res


def second_nation_set_twice(records: typing.Iterable[str]) -> list[int]:
    """Persons with the same set of a second nation's column on a blank row twice before the next row: the second one names no row and fails (Martin Przondziono)."""
    last: dict[int, set[str]] = collections.defaultdict(set)
    res = []
    for r in records:
        if f'"property" value="{prop_id("PNRs")}"' not in r[:400]:
            continue
        u = int(re.search(r'db_unique_id" value="(\d+)"', r)[1])
        if 'id="lsop" value="1"' not in r:
            last[u].clear()
            continue
        change = r.partition('<record id="new_value">')[2].partition('id="version"')[0]
        if change in last[u] and u not in res:
            res.append(u)
        last[u].add(change)
    return res


def blank_second_nation_deletes(records: typing.Iterable[str]) -> list[int]:
    """Persons with a delete of an added second nation that names a blank row by ntin 0: FM24's blank row has 80, so the delete fails and the row
    stays, unless a set made it 0 (Kofi Mensah, ADO Den Haag; the Netherlands, 2026-12-31)."""
    zeros: dict[int, int] = collections.defaultdict(int)
    res = []
    for r in records:
        if f'"property" value="{prop_id("PNRs")}"' not in r[:400] or 'id="olvl"' not in r:
            continue
        u = int(re.search(r'db_unique_id" value="(\d+)"', r)[1])
        new, _, old = r.partition('id="olvl"')
        blank = '<integer id="ntin" value="0"/>' in old and '<null id="nation"/>' in old
        if 'id="lsop" value="2"' in new and blank and not zeros[u]:
            res.append(u)
        elif 'id="ntin" value="80"' in old and '<integer id="value" value="0"/>' in new:
            zeros[u] += 1
        elif 'id="lsop" value="1"' in new and blank:
            zeros[u] -= 1
    return res


def data_of_another(records: typing.Iterable[str], others: typing.Container[int], owners: dict[str, dict]) -> list[tuple[int, int]]:
    """(uid, club) of the favourite / disliked clubs an added player has from today's owner of his id in FM24 (Edfalk: Wretling's; Sweden,
    2026-12-31). others: layer.id_owners.another_s; owners: fm24_db_persons.json."""
    res = []
    for r in records:
        m = re.search(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if not m or int(m[1]) % MULT or int(m[1]) // MULT not in others or m[2] not in (str(prop_id("Pfvc")), str(prop_id("Pdsc"))):
            continue
        clubs = {x["club"] for x in (owners.get(str(int(m[1]) // MULT)) or {}).get("clubs") or []}
        res += [(int(m[1]), int(c) & NONE32) for c in re.findall(r'id="Cclu" value="(\d+)"', r) if int(c) & NONE32 in clubs]
    return list(dict.fromkeys(res))


def refused_after_merge(records: typing.Iterable[str], gone: typing.Container[int]) -> list[tuple[int, str]]:
    """Changes of base persons the Empty Database deletes whose value the merge has emptied already (France, 2026-12-29): a contract
    expiry emptied without a club (Stassin), a second nation deleted (Courtois), the signing date of a national-team
    contract emptied (Semb, Norway, 2026-12-31). A provisional contract unticked is refused at the import
    already (McPake and Campbell, Scotland, 2026-12-30), and so are deletes of
    titles (Paul Lambert, five of five; Keçeli and Taşdemir, Turkey, 2026-12-30): the merge empties the list, none is written. gone: uids."""
    club: dict[int, bool] = {}
    emptied, res = [], []
    for r in records:
        m = re.search(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"', r[:400])
        if not m or int(m[1]) not in gone:
            continue
        u, prop = int(m[1]), m[2]
        if prop == str(prop_id("Pcti")):
            club[u] = 'id="Ttea"' in r.split('id="odvl"')[0]
        elif prop == str(prop_id("Pcex")) and '<null id="new_value"' in r:
            emptied.append(u)
        elif prop == str(prop_id("P2ni")) and 'id="lsop" value="2"' in r:
            res.append((u, "second nation"))
        elif prop == str(prop_id("Pnjd")) and '<null id="new_value"' in r:
            res.append((u, "national-team signing date"))
        elif prop == str(prop_id("Pirc")) and '<boolean id="new_value" value="false"/>' in r:
            res.append((u, "provisional contract"))
        elif prop == PACL_ID and 'id="lsop" value="2"' in r:
            res.append((u, "title"))
    return res + [(u, "contract expiry") for u in emptied if not club.get(u)]


def edition_flags(records: typing.Iterable[str]) -> list[tuple[int, int]]:
    """(competition, year) of the deletes of editions whose title flags the editor refuses: a shared title (1) or an edition not played (8)
    left in the number, whose place is a column of its own (Challenge Cup 2020 and 2021, Scotland, 2026-12-30)."""
    res = []
    for r in records:
        if f'"property" value="{C24F.CHST_PROP}"' in r[:400] and 'id="lsop" value="2"' in r:
            flags = value(r, r'id="chtf" value="(\d+)"')
            if flags and int(flags) & 9:
                res.append((int(value(r, r'id="db_unique_id" value="(\d+)"')) // MULT, int(value(r, r'id="year" value="(\d+)"'))))
    return res


def retired_numbers_that_stay(records: typing.Iterable[str], gone: typing.Container[int]) -> list[tuple[int, int]]:
    """(club, number) of the deletes of retired numbers that name a base person in `gone` (deleted by the Empty Database): after the merge
    the row has no name, the delete finds nothing and nobody can wear the number (Maldini, Javier Zanetti, 2026-12-28)."""
    res = []
    for r in records:
        if RETIRED in r[:400] and 'id="lsop" value="2"' in r:
            honoree = value(r, r'id="Pers" value="(\d+)"')
            if honoree and int(honoree) // MULT in gone:
                res.append((int(value(r, r'id="db_unique_id" value="(\d+)"')) // MULT, int(value(r, r'id="rsnn" value="(\d+)"'))))
    return res


def relations_against_the_rule(country: str, records: list[str]) -> list[tuple[int, str, int]]:
    """(club, list, person) of the favourites / disliked in the file whom the rule of the lists, applied to the finished file, leaves out or
    shows in another list of the game (perm: Mauro Silva, 2026-12-27)."""
    def rows(lists):
        return {(uid, prop, row["person"], row["perm"]) for (uid, prop), group in lists.items() if prop in ("Cfvp", "Cdsp") for row in group if row["person"]}
    stats = collections.Counter()
    again = club_relation_records(country, records, stats)[len(records):]
    if again:                                               # created legends written as favourites are right too
        again = created_as_favourites(again + legend_records(country, records, stats), stats)
    anew, _ = merged_lists(again, merge=False)              # as the editor shows them: persons_last has not run on the lists written again
    now, _ = merged_lists(records, merge=False)
    return sorted({key[:3] for key in rows({k: v for k, v in now.items() if k in anew}) - rows(anew)})


def nameless_staff(persons: dict[int, dict[str, str]], names: typing.Container[int]) -> list[int]:
    """Who is at a club, is no player and has no name in the file (Gilbert Bodart, 1742, coach of Oostende: a base person no save names; Belgium,
    2026-12-31)."""
    return [u for u, p in persons.items() if value(p.get("Pcti"), r'id="Ttea" value="(\d+)"') and not p.get("PCAB")
            and u not in names and not any(value(p.get(k)) for k in ("Pfna", "Psna", "Pcna"))]


def marked_after_division(records: typing.Iterable[str], clubs: typing.Container[int]) -> list[int]:
    """The clubs of the divisions that a record marks extinct after the last one of their division: taken back later or not, the division is not
    written again (Metalurh Zaporizhzhia 1890, whose weakest players were missing in the day-one save of Ukraine's second file, 2027-01-01)."""
    division, mark = {}, {}
    for n, r in enumerate(records):
        head = r[:400]
        for prop, last in (("Cdvi", division), ("Cext", mark)):
            if f'property" value="{prop_id(prop)}"' in head and (prop == "Cdvi" or '<boolean id="new_value" value="true"/>' in r):
                last[int(UID_RE.search(r)[1]) & NONE32] = n
    return [c for c, n in mark.items() if c in clubs and division.get(c, n) < n]


def dropped_players(source: dict[int, dict[str, str]], persons: dict[int, dict[str, str]]) -> list[tuple[int, str, str, str]]:
    """(uid, name, club, CA) of the created players of the source that the file lacks and no other person of it can be: the same birth date at the
    same club, or the same name. The source's years are one behind the file's, and a birth year may be one off (Choi 1974 / 1973)."""
    def day(p: dict[str, str], ahead: int) -> tuple[int, int, int] | None:
        m = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', p.get("Pdob") or "")
        return (int(m[1]), int(m[2]), int(m[3]) + ahead) if m else None

    def club(p: dict[str, str]) -> int:
        return int(value(p.get("Pcti"), r'id="(?:Ttea|DBID)" value="(\d+)"') or 0) & NONE32

    def name(p: dict[str, str]) -> str:
        return norm(" ".join(value(p.get(k)) or "" for k in ("Pfna", "Psna"))).strip()
    there = {(day(p, 0), club(p)) for p in persons.values()}
    names = {name(p) for p in persons.values()} - {""}
    return [(u, name(p), str(club(p)), value(p.get("PCAB")) or "-") for u, p in source.items()
            if u % MULT and u not in persons and "PCAB" in p and club(p) and name(p) not in names and
            not any((day(p, ahead), club(p)) in there for ahead in (0, 1, 2))]


def main():
    args = sys.argv[1:]
    save = args.pop(args.index("--save") + 1) if "--save" in args else None
    args = [a for a in args if a != "--save"]
    if not args:
        sys.exit(__doc__)
    country = args[0].lower()
    path = args[1] if len(args) > 1 else DB.out(f"{country}_fm24_final.xml")
    with open(path, encoding="utf-8") as f:
        records = f.read().split("\n\t\t</record>")
    captains, persons = read(records)
    lists, lost = merged_lists(records)
    intended, _ = merged_lists(records, merge=False)      # the lists as the editor shows them, before the merge
    names, first = file_persons(records)
    deleted = deleted_persons(records)
    found = collections.defaultdict(list)

    def who(uid, row_name=""):
        return row_name or next(iter(sorted(names.get(uid, []), key=len, reverse=True)), f"person {uid}")

    for (owner, prop), n in collections.Counter(key for key, _, _ in lost).items():
        kept = {row["person"] for row in lists[owner, prop]}
        gone = [who(row["person"], row["stage_name"]) for row in intended[owner, prop] if row["person"] and row["person"] not in kept]
        found["list with rows lost in the merge"].append(f"{int(owner) & NONE32} {LISTS[prop]}: {', '.join(gone) or 'nobody'} ({n} sets fail)")
    for (owner, prop), rows in intended.items():
        c, seen = int(owner) & NONE32, set()
        for row in rows:
            u, name = row["person"], row["stage_name"]
            if not name and (u is None or u in deleted):
                found["list row that can be blank (no name, and no person or a deleted one)"].append(f"{c} {LISTS[prop]}: {who(u)}")
            if u is None:
                continue
            if u in seen:
                found["same person twice in a list"].append(f"{c} {LISTS[prop]}: {who(u, name)}")
            seen.add(u)
            if prop in ("Clgl", "CIcl") and first.get((u, c), 0) >= LEGEND_SINCE:
                found["legend / icon who came later"].append(f"club {c}: {who(u, name)}, from {first[u, c]}")
    born, squad, keepers = collections.defaultdict(list), collections.Counter(), collections.Counter()
    same_day, squad_day = collections.defaultdict(list), collections.defaultdict(list)
    with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
        roster = json.load(f)
    playing = {int(c) for clubs in roster["target"].values() for c in clubs}
    try:
        with open(DB.ref("clubs", f"{country}.json"), encoding="utf-8") as f:
            extinct = {int(old): int(c) for c, old in (json.load(f).get("cm_id") or {}).items() if str(old).isdigit() and int(old) not in playing}
    except FileNotFoundError:
        extinct = {}
    for u in undeclared(records, fm24_second_nations(country)):
        found["player with caps not declared for his country"].append(who(u))
    with open(DB.src(f"{country}.xml"), encoding="utf-8") as f:
        source = f.read().split("\n\t\t</record>")
    taken = deleted_clubs(source)
    found["player of the source dropped, nobody in the file can be him"] += [
        f"{full or 'no name'} ({u}): club {club}, CA {ca}" for u, full, club, ca in dropped_players(read(source)[1], persons)]
    del source
    for u, rows in missing_clubs(records, most_recent(country), base_persons(), taken).items():
        found["FM24's favourite / disliked club that the file lacks"].append(f"{who(u)}: {', '.join(str(x['club']) for x in rows)}")
    for u, moves in missing_moves(records, lost_in_the_port(country)).items():
        found["preferred move of FM19 that the file lacks"].append(f"{who(u)}: {', '.join(moves)}")
    for u, game in not_from_one_game(records, games(country)):
        found["personality other than that of the most recent game"].append(f"{who(u)}: {game}")
    for u in nameless_staff(persons, names):
        found["staff at a club without a name"].append(str(u // MULT if u % MULT == 0 else u))
    for u, p in persons.items():
        club = value(p.get("Pcti"), r'id="Ttea" value="(\d+)"')
        if club and p.get("PCAB"):
            squad[int(club) & NONE32] += 1
            keepers[int(club) & NONE32] += int(value(p.get("Pgoa")) or 0) >= 15
            if int(club) & NONE32 in extinct:
                found["player at an extinct club"].append(f"{who(u)}: {int(club) & NONE32}, the season is played by {extinct[int(club) & NONE32]}")
            if u not in names and not any(value(p.get(k)) for k in ("Pfna", "Psna", "Pcna")):
                found["player at a club without a name"].append(str(u))
            if year := impossible_birth(p):
                found["player with an impossible birth year"].append(f"{who(u)}: {year}")
            end = re.search(r'id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', p.get("Pcex") or "")
            if end and (int(end[3]), int(end[2]), int(end[1])) < GAME_START:
                found["contract ends before the game starts"].append(f"{who(u)}: {end[1]}/{end[2]}/{end[3]}")
            if loan := ended_loan(p):
                found["loan ended before the game starts: he is back at his club"].append(f"{who(u)} ({u}): club {int(club) & NONE32}, loan at {loan[0]} to {loan[1]}")
        for a, x in typing_errors(p):
            found["attribute of 100 or more: another number in the game"].append(f"{who(u)}: {a} {x}")
        for prop, (low, high), unit in (("Phes", HEIGHTS, "cm"), ("Pwes", WEIGHTS, "kg")):
            x = value(p.get(prop))
            if x is not None and not low <= int(x) <= high:
                found["height or weight out of range"].append(f"{who(u)}: {x} {unit}")
        day = value(p.get("Pdob"), r'id="new_value" (day="\d+" month="\d+" year="\d+")')
        full = (value(p.get("Pfna")), value(p.get("Psna")))
        if day and any(full):
            born[full, day].append(u)
            d, m, y = map(int, re.findall(r"\d+", day))
            if all(full):
                same_day[full, d, m].append((int(club or 0) & NONE32, y, u))
            if club:
                squad_day[int(club) & NONE32, day].append((" ".join(value(p.get(k)) or "" for k in ("Pfna", "Psna")), full, u))
        pa = int(value(p.get("PPAB")) or 0)
        ca = int(value(p.get("PCAB")) or 0)
        if 0 < pa < ca:
            found["PA below the CA"].append(f"{who(u)}: CA {ca}, PA {pa}")
        if u % MULT and bool(p.get("PCAB")) != bool(p.get("PPAB")):
            found["created player with a CA and no PA, or a PA and no CA"].append(f"{who(u)}: CA {ca or '-'}, PA {pa or '-'}")
        attributes = sum(int(value(p.get(k)) or 0) > 0 for k in B.PROFILE)
        if pa >= HIGH_PA and p.get("PCAB") and attributes < B.MIN_ATTRIBUTES:
            found[f"PA {HIGH_PA}+ with fewer than {B.MIN_ATTRIBUTES} attributes"].append(f"{who(u)}: PA {pa}, {attributes} attributes")
        if int(value(p.get("PCAB")) or 0) >= HIGH_CA and "Plhs" not in p:
            found[f"CA {HIGH_CA}+ without club history"].append(who(u))
    for full, people in same_day.items():
        for i, (club, year, u) in enumerate(people):
            for c, y, v in people[i + 1:]:
                if c == club and club and 0 < abs(y - year) <= 3:
                    found["probable duplicate at one club"].append(f"{' '.join(full[0])}, club {club}: {u}, {v}")
                elif 0 < abs(y - year) <= 3:          # Morten Olsen, 14/08/1947 and 14/08/1949, neither with a club (Denmark, 2026-12-29)
                    found["same name, day and month, birth year up to 3 apart"].append(f"{' '.join(full[0])}: {u} ({year}, club {club}), {v} ({y}, club {c})")
    for (club, _), people in squad_day.items():
        for i, (name, full, u) in enumerate(people):
            for other, full2, v in people[i + 1:]:
                if full != full2 and alike(name, other):
                    found["probable duplicate at one club"].append(f"{name} / {other}, club {club}: {u}, {v}")
    if all(map(os.path.exists, (DB.src(f"{country}_fm23_names.json"), DB.src(f"{country}_fm24_identity.json")))):
        saved, known = (json.load(open(DB.src(f"{country}_{n}.json"), encoding="utf-8")) for n in ("fm23_names", "fm24_identity"))
        found["name of the FM23 save is not FM24's: read wrong?"] += names_misread(saved, known)
    if all(map(os.path.exists, (DB.src(f"{country}_fm13.json"), DB.src(f"{country}_fm08.json")))):
        found["FM13 pair of another person, to look at"] += fm13_namesakes(
            *(json.loads(pathlib.Path(DB.src(f"{country}_{g}.json")).read_text(encoding="utf-8")) for g in ("fm13", "fm08")))
    found["property FM24's editor refuses"] += [f"{who(int(UID_RE.search(r)[1]))}: {fourcc(PROP_RE.search(r)[1])}" for r in records
                                                if '"database_table_type" value="1"' in r[:120] and PROP_RE.search(r)
                                                and fourcc(PROP_RE.search(r)[1]) in port.REFUSED_PROPERTIES]
    found["edit the editor refuses, FM23's row"] += [f"{int(UID_RE.search(r).group(1)) & NONE32}: {why}" for r in records if (why := refused_edit(r))]
    found["kit edits the editor refuses, red and blue exchanged"] += [f"{c} {k}: {n}" for (c, k), n in refused_kit_edits(records).items()]
    found["full name of another person"] += [f"{name} ({u // MULT}): {full}" for u, name, full in full_name_of_another(persons)]
    found["base player created again without a nationality"] += [f"{who(u)} ({u // MULT})" for u in without_nationality(records, persons)]
    with open(DB.src("save_nationality.json"), encoding="utf-8") as f:
        found["nationality is not FM24's, to look at"] += [f"{who(u)} ({u}): {n}, FM24 {own}" for u, n, own in other_nationality(persons, json.load(f))]
    found["added by a country's list under another id"] += [f"{who(u)} ({u}): {c} {i}" for u, c, i in added_under_another_id(persons, added_by_lists())]
    found["added by the country's list, and another person of the file has his id"] += [
        f"{who(u)} ({u}): {i} in {source}" for i, u, source in added_twice(added_players(country), pairs_of(country))]
    found["added by the country's list, and the file has his name at his club or with his CA, to look at"] += [
        f"{who(i * MULT)} ({i}): {who(u)} ({u})" for i, u in added_namesakes(persons, added_players(country), {
            int(a): int(b) for a, b in (roster.get("contract_successor") or {}).items()})]
    for name, day, uids in same_common_name(persons):
        found["same common name and birth date"].append(f"{name}, {day}: {', '.join(map(str, uids))}")
    for (full, _), uids in born.items():
        if len(uids) > 1:
            found["same name and birth date"].append(f"{' '.join(n for n in full if n)}: {', '.join(map(str, uids))}")

    for u, v in copies_at_two_clubs(persons):
        found["probably one person at two clubs"].append(f"{who(u)} ({u}) / {who(v)} ({v})")
    for u in without_identity(persons):
        found["player without surname and nation"].append(f"{who(u)} ({u})")
    for u, p in persons.items():
        if "COPY" in p:
            found["duplicate person operation"].append(who(u))
    elsewhere = built_elsewhere(country)
    for u, others in other_files(elsewhere, persons).items():
        found["person in the file of another country too"].append(f"{who(u)} ({u}): {', '.join(others)}")
    changed = collections.defaultdict(list)
    for u, position, in_file, in_editor in position_order(records):
        changed[u].append(f"{position} {in_file} → {in_editor}")
    for u, rows in changed.items():
        found["position the editor would change"].append(f"{who(u)}: {', '.join(rows)}")
    try:
        with open(DB.src(f"{country}_positions_2003.json"), encoding="utf-8") as f:
            own = {int(k) * MULT if int(k) < 2 ** 32 else int(k): v for k, v in json.load(f).items()}
    except FileNotFoundError:
        own = {}
    for u, positions in own.items():
        other = [f"{k} {value(persons.get(u, {}).get(k))}, rule {x}" for k, x in positions.items()
                 if max(int(value(persons.get(u, {}).get(k)) or 0), 1) != max(x, 1)]
        if other and u in persons:
            found["positions other than the 2003 rule's"].append(f"{who(u)}: {'; '.join(other)}")
    for u, born, in_file, rule in injury_of_birth(country, persons):
        found["injury proneness other than the birth date's rule"].append(f"{who(u)}, born {born}: {in_file}, rule {rule}")
    for u, career in empty_careers(country, records):
        found["empty club history FM13 can fill"].append(f"{who(u)}: {len(career)} rows from {career[0]['year']}")
    # these are the steps' rules: where the criterion of trust decides, it left these seasons out on purpose (Denmark, 2026-12-29)
    left = ": left out by the criterion of trust, to look at" if country in one_career.PILOT else ""
    for u, career, _ in late_careers(country, [r + "\n\t\t</record>" for r in records]):
        found["career FM13 starts earlier" + left].append(f"{who(u)}: {len(career)} rows from {min(r['year'] for r in career)}")
    with_careers = file_careers(r + "\n\t\t</record>" for r in records)
    for kind, u, what in doubts(country, with_careers):
        found[kind].append(f"{who(u)} ({u}): {', '.join(str(x) if isinstance(x, int) else f'{x[0]} (club {x[1]})' for x in what)}")
    for u, moves in shifted_seasons(country, (r + "\n\t\t</record>" for r in records)).items():
        found["seasons one year off"].append(f"{who(u)} ({u}): {', '.join(f'{_cell_number(x["year"])} is {y}' for x, y in moves)}")
    for u, rows in fm08_careers(country, with_careers).items():
        found["seasons of FM 2008 the file lacks" + left].append(f"{who(u)}: {', '.join(str(y) for y in sorted({r['year'] for r in rows}))}")
    for u, installed in shown_instead(with_careers).items():
        if own_row(with_careers[u], installed, installed_clubs()):
            found["no career row: the game shows FM24's career"].append(f"{who(u)} ({u // MULT}): to {max(r['year'] for r in installed)}")
    for u, p in persons.items():
        if u % MULT and "PCAB" in p and "Pdob" not in p:
            found["created player without a birth date (the game leaves him out)"].append(who(u))
    for (old, name, new, now), n in renamed_clubs(records, roster).items():
        found["career rows at a club FM24 has under another id"].append(f"{name} ({old}) = {now} ({new})? {n} rows")
    for u, rows in career_gaps(country, [r + "\n\t\t</record>" for r in records]).items():
        found["season missing inside a career" + left].append(f"{who(u)} ({u}): {', '.join(str(y) for y in sorted({r['year'] for r in rows}))}")
    for i in positions_of_non_players(records):
        u = int(re.search(r'db_unique_id" value="(\d+)"', records[i])[1])
        found["position of a person who is no player: the editor refuses it"].append(who(u))
    for u in second_nation_set_twice(records):
        found["second nation: the same change twice, the second one fails"].append(who(u))
    for u in blank_second_nation_deletes(records):
        found["second nation: the delete of a blank row fails"].append(who(u))
    for u, nation in lost_second_nations(country, [r + "\n\t\t</record>" for r in records]):
        found["second nation of FM24 the merge loses: not in the file"].append(f"{who(u)}: {nation}")
    for c, year in edition_flags(records):
        found["competition history: title flags the editor refuses"].append(f"{c}: {year}")
    for u, what in refused_after_merge(records, empty_db_deleted()):
        found["change refused after the merge, whose value the Empty Database has emptied"].append(f"{who(u)}: {what}")
    for u, absent in achievements_of_absent_clubs(records, installed_clubs()).items():
        found["achievement of a club FM24 lacks: its row fails"].append(f"{who(u)}: club {', '.join(map(str, sorted(absent)))}")
    for u, absent in trained_at_absent_clubs(records, installed_clubs()).items():
        found["trained at a club FM24 lacks: the row stays empty"].append(f"{who(u)}: club {', '.join(map(str, sorted(absent)))}")
    for (prop, u), absent in at_absent_clubs(records, installed_clubs()).items():
        owner = who(u) if prop == "Pcti" else f"rivals of club {u & NONE32}"
        found["contract or rival at a club FM24 lacks: later changes fail"].append(f"{owner}: club {', '.join(map(str, sorted(absent)))}")
    for u, day in impossible_dates(records):
        found["date that does not exist"].append(f"{who(u)}: {day}")
    for club, prop, u in relations_against_the_rule(country, [r + "\n\t\t</record>" for r in records]):
        found["favourite / disliked person the rule leaves out"].append(f"club {int(club) & NONE32} {LISTS[prop]}: {who(u)}")
    for u, lacks in coaches_without_staff(country, persons).items():
        found["future coach without FM13's staff attributes"].append(f"{who(u)} ({u}): {len(lacks)} lacking")
    for u, seasons in lost_seasons_of(country, (r + "\n\t\t</record>" for r in records)).items():
        found["season of the port lost"].append(f"{who(u)} ({u}): {', '.join(f'{year} (club {club})' for year, club in seasons)}")
    for u, year in after_last_season(records).items():
        found[f"club history row after {LAST_SEASON}"].append(f"{who(u)}: {year}")
    with open(CM_PERSONS, encoding="utf-8") as f:
        for u, club in lost_contracts(records, persons, json.load(f)).items():
            found["created player without a contract, at a club in CM 03/04"].append(f"{who(u)}: club {club}")
    with open(DB.src("fm24_db_persons.json"), encoding="utf-8") as f:
        for u, club in data_of_another(records, another_s(country), json.load(f)):
            found["club of another person, today's owner of the id in FM24"].append(f"{who(u)}: {club}")
    for u, team in at_reserve_teams(records, roster).items():
        found["contract at a reserve team without a division"].append(f"{who(u)}: {team}")
    found["club marked extinct after its division: out of the league"] += [
        f"club {c}" for c in marked_after_division(records, {int(c) for clubs in roster["target"].values() for c in clubs})]
    no_job, no_club = half_jobs(records)
    managers = port_managers(country) if no_job else set()
    found["manager or president without a job: an assistant in the game"] += [f"{who(u)}: club {c}" for u, c in no_job.items()
                                                                              if u in managers or u // MULT in JOBS]
    found["job without a club: the editor refuses it"] += [who(u) for u in no_club]
    for n in sorted(edits_before_clear(records)):
        u, table = int(UID_RE.search(records[n])[1]), re.search(r'table_type" value="(\d+)"', records[n])[1]
        found["edit of an old row before the list's clear"].append(f"{who(u) if table == '1' else f'table {table}, {u & NONE32}'}: {fourcc(PROP_RE.search(records[n])[1])}")
    found["edit of an affiliation FM24 has as another type"] += [f"club {c}: {team}, type {kind}" for c, team, kind in other_affiliations(records, installed_links())]
    for u, name in lost_clubs.without_contract(records).items():
        if club := club_in_cm(u, name, lost_clubs.cm_players(), installed_clubs()):
            found["player without a contract, at a club in CM 03/04"].append(f"{who(u)} ({u // MULT}): club {club}")
    for u in players_as_staff(records):
        found["player written as staff"].append(who(u))
    for c, years in CH.left(country, records, CH.installed_rows()).items():
        found["competition history: edition decided after the game starts"].append(f"{c}: {', '.join(map(str, years))}")
    for u, years in refused_history_deletes(country, records).items():
        found["club history delete the editor refuses: the season stays"].append(f"{who(u)}: {', '.join(map(str, years))}")
    if save:
        b, saved = load_save(save, persons)
        differ, missing = game_positions(b, saved, persons)
        for u, position, in_file, in_game in differ:
            found["position differs in the game"].append(f"{who(u)}: {position} file {in_file}, game {in_game}")
        for u, field, in_file, in_game in game_fields(b, saved, persons):
            found["value differs in the game"].append(f"{who(u)}: {field} file {in_file}, game {in_game}")
        drops = game_drops(b, saved, persons, [u for u, p in persons.items() if "PCAB" in p])
        for title, group in (("2003 positions", [d for u, (d, _) in drops.items() if u in own]),
                             ("the other players", [d for u, (d, _) in drops.items() if u not in own])):     # many drop without the rule too
            print(f"  attributes lowered by the game, {title}: {len(group)} players compared, mean {sum(group) / max(1, len(group)):.2f}, "
                  f"more than {MAX_DROP}: {sum(d > MAX_DROP for d in group)}")
        for u, (drop, n) in drops.items():
            if u in own and drop > MAX_DROP:
                found[f"2003 positions: attributes lowered by more than {MAX_DROP} in the game"].append(f"{who(u)}: {drop:.2f} on average ({n} attributes)")
        division = {int(c): d for d, clubs in roster["target"].items() for c in clubs}
        at = {u: division.get(int(value(p.get("Pcti"), r'id="Ttea" value="(\d+)"') or 0) & NONE32) for u, p in persons.items() if "PCAB" in p}
        absent, size = collections.Counter(at.get(u) for u in missing), collections.Counter(at.values())
        for u in missing:
            if at.get(u) and absent[at[u]] < size[at[u]] / 10:
                found["player of a loaded division not found in the save"].append(f"{who(u)} ({u}), {at[u]}")
        for u in missing:                        # the others: mostly clubs of leagues the game did not load
            if int(value(persons[u].get("PCAB")) or 0) >= 100:
                found["player of CA 100+ not found in the save"].append(f"{who(u)} ({u})")
        for u, (team, club) in game_clubs(b, saved, persons).items():
            found["player in a team of another club in the game"].append(f"{who(u)} ({u}): file {value_club(persons, u, 'PLcl') or value_club(persons, u, 'Pcti')}, game {club}")
        for u, nation in game_second_nations(b, saved, records):
            found["second nation missing in the game"].append(f"{who(u)}: {nation}")
        for u in game_shows_fm24_career(b, saved, persons):
            found["FM24's career shown in the game"].append(f"{who(u)} ({u // MULT})")
        for club, prop, u in game_lists(b, saved, intended):
            found["person missing from a club list in the game"].append(f"club {club} {LISTS[prop]}: {who(u)}")

    for link in lost_links(country, records):
        club, team = (roster["names"].get(str(link[k])) or link[k] for k in ("club", "team"))
        found["B team without its main club (affiliations cleared)"].append(f"{team} ({link['team']}): {club} ({link['club']})")
    for group in shared_high_halves(u for u in persons if u not in deleted):
        found["created persons with the same high half of the id: the merge keeps one"].append(" / ".join(f"{who(u)} ({u})" for u in group))
    for u, v, other in high_halves_elsewhere(elsewhere, (u for u in persons if u not in deleted)):
        found["created person with the high half of one in another country's file: one is lost with both in one merge"].append(f"{who(u)} ({u}) / {v}, {other}")
    with open(DB.src("empty_db_deleted.json"), encoding="utf-8") as f:
        gone = {int(x) for x in json.load(f)}
    for u in deleted_high_halves((u for u in persons if u not in deleted), gone):
        found["created person with the id of a deleted base person as the high half: not in the game"].append(f"{who(u)} ({u}) / {u >> 32}")
    for pid, v in fm08_names(country).items():
        if int(pid) * MULT not in names:
            found["person without a copy whom FM 2008 names: not in the file"].append(f"{v['Pfna']} {v['Psna']} ({pid})")
    for club, number in retired_numbers_that_stay(records, gone):
        found["retired number that stays after the merge: blocked in the game"].append(f"club {club}: {number}")
    for club, prop, u in sorted(twice(intended)):
        found["created person among the club's legends / icons and favourites: shows twice"].append(f"club {int(club) // MULT} {prop}: {who(u)}")
    for club, prop, u in sorted(lost_legends(intended)):
        found["created legend / icon whose number the merge gives to another person: does not show"].append(f"club {int(club) // MULT} {prop}: {who(u)}")
    for club, n in affiliations_without_mark(records, extinct_without_links()).items():
        found["affiliations edited without the extinct mark (the edits fail)"].append(f"club {club & NONE32}: {n} edits")
    for c in sorted(left_extinct(records, playing, fm24_extinct_clubs())):
        found["club of the divisions that stays extinct"].append(f"{roster['names'].get(str(c), c)} ({c})")
    for division, clubs in roster["target"].items():
        for c in map(int, clubs):
            if squad[c] and not keepers[c]:
                found["club without a goalkeeper"].append(f"{roster['names'].get(str(c), c)} ({division})")
            if squad[c] < MIN_SQUAD:
                found[f"club with fewer than {MIN_SQUAD} players"].append(f"{roster['names'].get(str(c), c)} ({division}): {squad[c]}")

    for c, n in foreign_squads(country, squad).items():
        found["squad of a club of another country"].append(f"club {c}: {n} players")
    for (club, prop), u in captains.items():
        at = value(persons.get(u, {}).get("Pcti"), r'id="Ttea" value="(\d+)"')
        if u and (not at or int(at) & NONE32 != club & NONE32):
            found["captain who is not at the club"].append(f"club {club & NONE32} {prop}: {who(u)}{'' if at else ' (no club in the file)'}")

    with open(DB.out(f"{country}_silent_check.md"), "w", encoding="utf-8") as f:
        f.write(f"# Silent errors: {country}\n")
        for title, rows in sorted(found.items()):
            f.write(f"\n## {title} ({len(rows)})\n\n" + "".join(f"- {r}\n" for r in sorted(rows)))
    for title, rows in sorted(found.items()):
        print(f"  {title}: {len(rows)}")
    print("  no silent errors found" if not found else f"  → {DB.out(f'{country}_silent_check.md')}")


if __name__ == "__main__":
    main()
