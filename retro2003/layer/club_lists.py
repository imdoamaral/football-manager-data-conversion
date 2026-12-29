"""
club_lists.py
The lists of a club that name persons: legends, icons, favourites and disliked.
"""
from xml.sax.saxutils import quoteattr
import collections
import json
import os
import re
import sys

from fmretro import db_profile as DB
from fmretro.record_ids import new_record_id
from retro2003.layer.persons import added_players, file_persons, fm_ids, norm, person_by_name, person_facts
from retro2003.layer.records import MULT, deleted_persons, prop_id

LEGEND_PROP = {"legend": "1131177836", "icon": "1128883052"}       # Clgl / CIcl
RETRO_YEAR = 2003
# not a legend / icon yet in 2003 when the person joined the club from 2003/04 on: one cut for legends, icons and favourites, no exception
# (user 2026-12-28; before it 2000/01, which left out Roberto Baggio, Brescia since 2000)
LEGEND_SINCE = RETRO_YEAR


def came_later(seasons, club, born):
    """True when a person the file does not have came to the club from RETRO_YEAR on, by FM24's history (fm24_club_relations.py)
    or by his birth year. None when FM24 does not tell: no season there, or only a later job there of a person whose playing career
    is not in the history (he may have played for the club: Domenghini, Pruzzo, Branco)."""
    if born and born >= RETRO_YEAR - 17:
        return True
    player, job = ({int(c): y for c, y in (seasons or {}).get(k, {}).items()} for k in ("player", "job"))
    years = [y[club] for y in (player, job) if club in y]
    if not years:
        return None
    if min(years) < RETRO_YEAR:
        return False
    return True if player else None


def fm13_later(country):
    """→ f(FM24 person id, club): he came to the club from RETRO_YEAR on by FM13's career (<country>_fm13_careers.json, written by
    fm24_club_relations): no season there before it, and one there after it or a career that began in 1995 or later (Ronaldinho,
    Atletico Mineiro: from 1998, none there until FM13's date). None = FM13 does not tell."""
    path = DB.src(f"{country}_fm13_careers.json")
    if not os.path.exists(path):
        sys.exit(f"{path} missing: run python -m retro2003.fm24_club_relations --fm13 {country}")
    careers = json.load(open(path, encoding="utf-8"))

    def later(person, club):
        c = careers.get(str(person))
        if not c:
            return None
        year = c.get(str(club))
        if year is not None:
            return year >= RETRO_YEAR
        return True if 1995 <= min(c.values()) < RETRO_YEAR else None
    return later


def drop_rewritten(out, anew, stats):
    """The records without those of the club lists written anew: the clear of the new list removes what they wrote, and
    their sets fail where FM24's rows differ (Chelsea: 4, user 2026-12-26)."""
    key = re.compile(r'"database_table_type" value="3"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    lists = {m.groups() for r in anew if (m := key.search(r[:400]))}
    res = [r for r in out if not ((m := key.search(r[:400])) and m.groups() in lists)]
    stats["club lists written anew: earlier records dropped"] += len(out) - len(res)
    return res


def new_copy(names, first, name, club):
    """The one file's person with the first and last word of the name and a spell at the club, for a person the file
    deletes and creates again under a shorter name (Eiður Smári Guðjohnsen, Chelsea). None when not exactly one."""
    w = norm(name or "").split()
    cand = {u for u, ns in names.items() if (u, club) in first
            and any(w and (x := norm(n).split()) and (x[0], x[-1]) == (w[0], w[-1]) for n in ns)}
    return next(iter(cand)) if len(cand) == 1 else None


def rebuilt_list(club, prop, rows, record):
    """A club list written anew: one clear (lsop 3), then every row that stays. The merge with the Empty Database deletes the persons
    first, and a delete / set of an old row no longer finds it (Atletico Mineiro in a game, user 2026-12-24: Hulk, Keno, Jair);
    the FM23 port rebuilds its lists the same way."""
    return [record(club, prop, [f'\t\t\t\t<unsigned id="id" value="{prop_id("nwvl")}"/>', '\t\t\t\t<integer id="lsop" value="3"/>']),
            *(r for row in rows for r in row)]


def legend_records(country, out, stats):
    """FM24's club legends / icons (fm24_club_records.py → <country>_fm24_legends.json) point at FM24 persons the
    retro world does not have ("NENHUM REGISTO": Totti, Cafu, Aldair - the game would create a second one from
    the name) or at none. A row whose name is one person of the file is linked to it (column stid); a row of a
    person who joined the club from 2003/04 on is deleted (LEGEND_SINCE). user 2026-12-28.
    A row of a person who came to the club from RETRO_YEAR on is left out too, in the file or not (Mascherano, Hulk; user
    2026-12-24), and so is one of a young player added from FM13 (Zapater, 18, icon of Zaragoza). A list with any change is written anew (rebuilt_list): the records go at the end of the file."""
    path = DB.src(f"{country}_fm24_legends.json")
    if not os.path.exists(path):
        return []
    relations = json.load(open(DB.src(f"{country}_fm24_club_relations.json"), encoding="utf-8"))
    seasons, born = relations["seasons"], {r["person"]: r["birth_year"] for r in relations["rows"]}
    names, first = file_persons(out)
    # a player added from CM 03/04 or FM13 is no legend by his name alone (Josimar, born in 1985, of Ceara) and does not make the
    # name of the real one ambiguous (Tite)
    everybody, added = names, {i * MULT for i in added_players(country)}
    names = {u: ns for u, ns in names.items() if u not in added}
    by_name = {}
    for u, ns in names.items():
        for n in ns:
            by_name.setdefault(norm(n), set()).add(u)

    paired, by_fm13 = fm_ids(country), fm13_later(country)
    young = {i * MULT for i in added_players(country, ("young_players",))}
    dele = deleted_persons(out)

    def rec(club, prop, body):
        return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                          f'\t\t\t<large id="db_unique_id" value="{club * MULT}"/>',
                          f'\t\t\t<unsigned id="property" value="{LEGEND_PROP[prop]}"/>',
                          '\t\t\t<record id="new_value">', *body, "\t\t\t</record>",
                          '\t\t\t<integer id="version" value="3569"/>',
                          f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                          '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"])

    def added(row, person):
        """The records of one row, as the editor adds it: the row, then a set per column that is not the default."""
        def lines(k, v, tab):
            q = v if k == "stage_name" else "true" if v is True else "false" if v is False else str(v)
            return f'{tab}<{ {"stage_name": "string", "stid": "large", "cnst": "boolean"}.get(k, "integer") } id="{k}" value={quoteattr(q, {chr(34): "&quot;"})}/>'
        now = {"stage_name": "", "ratio": 100, "rrea": 1, "cnst": False, "stid": -1}
        res = [rec(row["club"], row["list"], [f'\t\t\t\t<unsigned id="id" value="{prop_id("nwvl")}"/>', '\t\t\t\t<integer id="lsop" value="0"/>'])]
        for k, col in (("stid", "stid"), ("ratio", "rati"), ("stage_name", "stnm"), ("rrea", "rrea"), ("cnst", "cnst")):
            v = (person or -1) if k == "stid" else bool(row[k]) if k == "cnst" else row[k]
            if v == now[k]:
                continue
            value = ['\t\t\t\t<record id="value">', f'\t\t\t\t\t<large id="Pers" value="{v}"/>',
                     f'\t\t\t\t\t<integer id="DBID" value="{v & 0xFFFFFFFF}"/>', "\t\t\t\t</record>"] if k == "stid" else \
                [lines(k, v, "\t\t\t\t").replace(f'id="{k}"', 'id="value"')]
            res.append(rec(row["club"], row["list"], [f'\t\t\t\t<unsigned id="id" value="{prop_id(col)}"/>', *value, '\t\t\t\t<integer id="lsop" value="1"/>',
                                                     '\t\t\t\t<record id="olvl">', *(lines(c, x, "\t\t\t\t\t") for c, x in now.items()), "\t\t\t\t</record>"]))
            now[k] = v
        return res

    # careers of the persons the file has, for the same test (user 2026-12-24: Hulk, Leonardo Silva, Tardelli at Atletico Mineiro)
    path_13 = DB.src(f"{country}_fm13.json")
    career13 = ({int(k) * MULT if int(k) < 2 ** 32 else int(k): v.get("history") or []
                 for k, v in json.load(open(path_13, encoding="utf-8")).items()} if os.path.exists(path_13) else {})
    facts = person_facts(country, out)

    def later(t, row):
        """The person of the file came to the club from RETRO_YEAR on: FM24's career, else FM13's, else his birth year."""
        years = [r["year"] for r in career13.get(t, []) if r["Ttea"] == row["club"]]
        if min([first.get((t, row["club"]), 9999), *years]) < RETRO_YEAR:
            return False
        fm24 = came_later(seasons.get(str(row["person"])), row["club"], facts[t].get("born"))
        return fm24 if fm24 is not None else bool(years or by_fm13(row["person"], row["club"]))

    lists, changed, seen = collections.defaultdict(list), set(), set()
    rows = sorted(json.load(open(path, encoding="utf-8")), key=lambda r: -r["ratio"])
    for row in rows:
        own = row["person"] * MULT if row["person"] > 0 else None
        key = row["club"], row["list"]
        lists[key]
        t = own if own in everybody else paired.get(row["person"]) if paired.get(row["person"]) in names else None
        if t is None and norm(row["stage_name"]) in by_name:
            t = person_by_name(names, first, row["stage_name"], row["club"])
        if t is None and own in dele:
            t = new_copy(names, first, row["stage_name"], row["club"])
        why = None
        if t is None and own in dele:
            why = "deleted by the file, no new record found"
        elif t is None:
            late = own and came_later(seasons.get(str(row["person"])), row["club"], born.get(row["person"]))
            if late or late is None and own and by_fm13(row["person"], row["club"]):
                why = f"not in the file, came from {RETRO_YEAR} on"
        elif t in young:
            why = "young player added from FM13"
        elif later(t, row):
            why = f"in the file, came from {RETRO_YEAR} on"
        elif (key, t) in seen:                              # same person twice (Candela, Roma icons 70 and 60)
            why = "same person twice, lower ratio"
        elif LEGEND_SINCE <= first.get((t, row["club"]), 0):
            why = f"joined the club from {LEGEND_SINCE}/{LEGEND_SINCE % 100 + 1:02d} on"
        if t is None and not why and own and (key, own) in seen:
            # FM24 itself has him twice (Rainer Schütterle, Karlsruhe 95 and 80; 2026-12-28): once when the list is written anew, no reason to write it
            stats[f"club {row['list']}s: left out (same person twice in FM24, lower ratio)"] += 1
            continue
        if t is not None or own and not why:
            seen.add((key, own if t is None else t))
        if why or t is not None:
            changed.add(key)
        if why:
            stats[f"club {row['list']}s: left out ({why})"] += 1
            continue
        stats[f"club {row['list']}s: " + ("the file's person" if t is not None else "as FM24 has it")] += 1
        lists[key].append(added(row, t or own))
    stats["club legends / icons: lists written anew"] = len(changed)
    return [r for key in sorted(changed) for r in rebuilt_list(*key, lists[key], rec)]


RELATION_LISTS = {"Cfvp": False, "Cdsp": True}     # list → is_client_field (editor sample italy_fm24_favorite_person_deleted)
RIVAL_LEVEL = 50           # a weaker rivalry does not explain a disliked person (Sevilla for Barcelona: 35; user 2026-12-24)


RELATION_COLUMNS = {"Cfvp": ("leve", "pers", "perm", "rrea", "rnsp"), "Cdsp": ("leve", "pers", "perm")}
RELATION_BLANK = {"leve": 100, "pers": None, "perm": False, "rrea": 1, "rnsp": False}         # the row the editor adds


def relation_record(club, prop, body, olvl=None):
    lines = []
    for k in RELATION_COLUMNS[prop] if olvl else ():
        v = olvl[k]
        if k == "pers":
            lines += ['\t\t\t\t\t<record id="pers">', f'\t\t\t\t\t\t<large id="Pers" value="{v}"/>', "\t\t\t\t\t</record>"] if v \
                else ['\t\t\t\t\t<null id="pers"/>']
        elif isinstance(v, bool):
            lines.append(f'\t\t\t\t\t<boolean id="{k}" value="{"true" if v else "false"}"/>')
        else:
            lines.append(f'\t\t\t\t\t<integer id="{k}" value="{v}"/>')
    if olvl:
        lines = ['\t\t\t\t<record id="olvl">', *lines, "\t\t\t\t</record>"]
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                      f'\t\t\t<large id="db_unique_id" value="{club * MULT}"/>',
                      f'\t\t\t<unsigned id="property" value="{prop_id(prop)}"/>', '\t\t\t<record id="new_value">', *body,
                      *lines, "\t\t\t</record>", '\t\t\t<integer id="version" value="3569"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                      *(['\t\t\t<boolean id="is_client_field" value="true"/>'] if RELATION_LISTS[prop] else []), "\t\t</record>"])


def relation_row(row, u):
    """The records of one favourite / disliked row of person u, as the editor adds it: the row, then a set per column that is not the default."""
    new, now = [relation_record(row["club"], row["list"], [f'\t\t\t\t<unsigned id="id" value="{prop_id("nwvl")}"/>', '\t\t\t\t<integer id="lsop" value="0"/>'])], dict(RELATION_BLANK)
    for k in ("pers", *(c for c in RELATION_COLUMNS[row["list"]] if c != "pers")):
        v = u if k == "pers" else row[k]
        if v == now[k]:
            continue
        value = ['\t\t\t\t<record id="value">', f'\t\t\t\t\t<large id="Pers" value="{u}"/>',
                 f'\t\t\t\t\t<integer id="DBID" value="{u & 0xFFFFFFFF}"/>', "\t\t\t\t</record>"] if k == "pers" else \
            [f'\t\t\t\t<boolean id="value" value="{"true" if v else "false"}"/>'] if isinstance(v, bool) else \
            [f'\t\t\t\t<integer id="value" value="{v}"/>']
        new.append(relation_record(row["club"], row["list"], [f'\t\t\t\t<unsigned id="id" value="{prop_id(k)}"/>', *value, '\t\t\t\t<integer id="lsop" value="1"/>'], now))
        now[k] = v
    return new


def club_relation_records(country, out, stats):
    """Clubs' favourite / disliked persons: FM24's rows (fm24_club_relations.py → <country>_fm24_club_relations.json) against
    the persons of the file (user, 2026-12-24).
      - A row of a person the file has under another id is linked to that one (Iniesta); a namesake with another birth year
        is not.
      - A person the file does not have (user, 2026-12-24): a favourite who came to the club from RETRO_YEAR on is deleted
        (ter Stegen), and so is a disliked player who was not at a rival before (Neymar; Mourinho, once at Barcelona) and a disliked
        non-player with nothing before RETRO_YEAR; without a history in FM24 the row is left alone.
      - Favourites: deleted for a player who arrived in 2003/04 (no season at the club, others elsewhere from 2000 on) or had
        not played for the club yet; everybody else stays.
      - Neither list names a young player added from FM13: the rows are of his later career (Cala, disliked at Valencia).
      - Disliked: a player stays when he is or was at a rival of the club (level RIVAL_LEVEL or more), or at the club itself;
        non-players stay.
    A list with any change is written anew at the end of the file (rebuilt_list): before that, the rows of the file's persons were
    deleted first and added at the end; the deletes did not survive the merge."""
    path = DB.src(f"{country}_fm24_club_relations.json")
    if not os.path.exists(path):
        return out
    data = json.load(open(path, encoding="utf-8"))
    names, first = file_persons(out)
    by_name = {norm(n) for ns in names.values() for n in ns}
    paired, by_fm13 = fm_ids(country), fm13_later(country)
    facts, spells = person_facts(country, out), collections.defaultdict(dict)
    young = {i * MULT for i in added_players(country, ("young_players",))}
    dele = deleted_persons(out)
    for (u, club), year in first.items():
        spells[u][club] = year

    def target(row):
        own = row["person"] * MULT
        if own in names:
            return own
        if paired.get(row["person"]) in names:             # Marques: the save gives his row no name
            return paired[row["person"]]
        for n in (row["common"], row["name"]):
            u = person_by_name(names, first, n, row["club"]) if n and norm(n) in by_name else None
            if u:
                born = facts[u].get("born")
                if born and row["birth_year"] and abs(born - row["birth_year"]) > 1:
                    stats[f"club {row['list']}: namesake with another birth year, row left"] += 1
                    return None
                return u
        return new_copy(names, first, row["name"], row["club"]) if own in dele else None

    def rivals(club):
        return {int(c) for c, level in data["rivals"].get(str(club), {}).items() if level >= RIVAL_LEVEL}

    def absent_and_later(row):
        s = data["seasons"].get(str(row["person"]))
        if row["list"] == "Cfvp":
            late = came_later(s, row["club"], row["birth_year"])
            return by_fm13(row["person"], row["club"]) if late is None else late
        if not s:
            return bool(row["birth_year"]) and row["birth_year"] >= RETRO_YEAR - 17
        if not s["player"]:
            return min(s["job"].values()) >= RETRO_YEAR
        before = {int(c) for k in ("player", "job") for c, y in s[k].items() if y < RETRO_YEAR}
        return not before & rivals(row["club"])

    def reason_to_delete(row, u):
        if u in young:
            return "young player added from FM13"
        club, d, was = row["club"], facts[u], {c for c, y in spells[u].items() if y <= RETRO_YEAR}
        if row["list"] == "Cfvp" and spells[u].get(club, RETRO_YEAR) >= RETRO_YEAR \
                and came_later(data["seasons"].get(str(row["person"])), club, row["birth_year"]):
            return f"came from {RETRO_YEAR} on"             # Cuca, coach of Atletico Mineiro from 2011
        if not d.get("player"):
            return None
        if row["list"] == "Cdsp":
            linked = (was | {d.get("club")}) & {club, *rivals(club)}
            return None if linked else "never at a rival or at the club"
        if club in spells[u]:
            return "arrived in 2003/04" if spells[u][club] >= RETRO_YEAR else None
        if d.get("club") != club:
            return "not at the club yet"
        return "arrived in 2003/04" if any(y >= 2000 for y in spells[u].values()) else None

    lists, changed, seen = collections.defaultdict(list), set(), set()
    for row in sorted(data["rows"], key=lambda r: (r["club"], r["list"], -r["leve"])):
        u, key = target(row), (row["club"], row["list"])
        lists[key]
        if u is None:
            if row["person"] * MULT in dele:
                changed.add(key)
                stats[f"club {row['list']}: left out (deleted by the file, no new record found)"] += 1
                continue
            if absent_and_later(row):
                changed.add(key)
                stats[f"club {row['list']}: left out (not in the file, later than the retro world)"] += 1
                continue
            stats[f"club {row['list']}: as FM24 has it"] += 1
            lists[key].append(relation_row(row, row["person"] * MULT))
            continue
        changed.add(key)
        why = reason_to_delete(row, u) or ("same person twice" if (key, u) in seen else None)
        seen.add((key, u))
        if why:
            stats[f"club {row['list']}: left out ({why})"] += 1
        else:
            lists[key].append(relation_row(row, u))
            stats[f"club {row['list']}: {'same person' if u == row['person'] * MULT else 'another id of the person'}"] += 1
    stats["club favourite / disliked persons: lists written anew"] = len(changed)
    return out + [r for key in sorted(changed) for r in rebuilt_list(*key, lists[key], relation_record)]
