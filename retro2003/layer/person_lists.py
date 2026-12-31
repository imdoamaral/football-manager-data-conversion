"""
person_lists.py
The lists of a person in the port's records: order, type first, clears before rows, operations that cannot apply.
"""
import collections
import json
import re
import typing

from fmretro import db_profile as DB
from fmretro.person_builder import Builder
from retro2003.layer.lists import _list_effect, replay_history
from retro2003.layer.persons import save_type
from retro2003.layer.records import (ADDR_ID, DELE_ID, MULT, PACL_ID, PCTI_ID, PLHS_ID, PROP_RE, PTYP_ID, UID_RE, clear_record, fourcc,
                                     from_template, prop_id, to_fm24)

PLAYER_PROPS = {"PCAB", "PPAB"}       # + every PD* attribute

# fields FM24 refuses on a NON-player (Davide Cei, editor 2002044091, Italy import 2026-12-07: 56 "Não", all of
# them these; names, personality, height, club, job, N* staff fields, PP* job preferences, caps were accepted)
NONPLAYER_REFUSED = {"PCAB", "PPAB", "PCRP", "PHRP", "PWRP", "Pamr", "Pmrs", "Paml", "Pmls", "Pace", "Pamc",
                     "Pdfn", "Pwbr"}  # Pwbr: Lennie Lawrence (England 2026-12-26)
# Pdfn "Criado": Nao on non-players Comotto (2026-12-07), Costanzi 703901 (12-08)
PNPH_ID = "1349415016"
PTAJ_ID = prop_id("Ptaj")
CLEAR_INSTEAD = {PNPH_ID, prop_id("Phgc"), prop_id("Phgn")}


def history_records(uid, rows, stats):
    """Final Plhs rows → records written the way the FM19 rows are (person_builder), or None if a row has a
    column that writer does not set."""
    b = Builder(uid)
    for x in rows:
        clid, divi = x["clid"], x["divi"]
        if (clid is None or int(clid) % MULT or (divi and int(divi) % MULT) or x["trib"] != "false"
                or x["hsfl"] != "0" or x["join"][0] != 1900 or x["leav"][0] != 1900 or x["cash"] is not None):
            return None
        # games / goals the port leaves empty (a row of Argentina's file, 2026-12-28) stay empty: 255 = unknown for history_row
        empty = x["apps"] is None or x["gols"] is None
        apps, goals = (255 if x[k] is None else int(x[k]) for k in ("apps", "gols"))
        b.history_row({"year": int(x["year"]), "Ttea": int(clid) // MULT,
                       "competition": int(divi) // MULT if divi else -1, "apps": apps,
                       "goals": goals, "flag": (x["onln"] == "true") | (x["ytht"] == "true") << 1,
                       "cash": -1}, int(x["yror"]), blank_unknown=empty)
    return [to_fm24(r) for r in b.out]


def clears_before_adds(records, stats):
    """A CLEAR_INSTEAD list the port both adds rows to and deletes rows of: the clear that replaces the deletes
    came after the adds and wiped them (Alex Lopes 4225110659868294850: his home-grown club, user's Brazil import
    2026-12-22). Now the clear goes before the person's first record of the list (persons under an FM24 id only: a
    created person's list is empty), a delete of a row the file added stays, one of a base row is dropped. Sets of
    base rows in a list that gets a clear are dropped too (Levir Culpi 302361, Pnph)."""
    lists = collections.defaultdict(list)
    for n, r in enumerate(records):
        if '<integer id="database_table_type" value="1"/>' not in r[:120] or 'id="lsop"' not in r:
            continue
        mp, mu = PROP_RE.search(r), UID_RE.search(r)
        if mp and mu and mp.group(1) in CLEAR_INSTEAD:
            lists[int(mu.group(1)), mp.group(1)].append(n)
    drop, before = set(), {}
    keep = set()
    for (u, prop), idx in lists.items():
        ops = [re.search(r'id="lsop" value="(\d)"', records[n]).group(1) for n in idx]
        if "2" not in ops or not ({"0", "1"} & set(ops)) or "3" in ops or "4" in ops:
            continue
        rows = []
        for n, op in zip(idx, ops):
            if _list_effect(rows, records[n]):
                if op == "2":
                    keep.add(n)
            else:
                drop.add(n)
                stats[f"{fourcc(prop)}: edit / delete of a base row dropped (the list is cleared)"] += 1
        if u % MULT == 0:
            before[idx[0]] = clear_record(u, prop)
            stats[f"{fourcc(prop)}: clear written before the port's own rows"] += 1
    out, kept = [], set()
    for n, r in enumerate(records):
        if n in before:
            out.append(before[n])
        if n not in drop:
            if n in keep:
                kept.add(id(r))
            out.append(r)
    return out, kept


def trained_at_known_clubs(out: list[str], clubs: typing.Container[int], stats: collections.Counter) -> list[str]:
    """The trained-at-club rows (Phgc) whose club FM24 has. The editor says yes to the change that names an absent club and stores none, so
    the change from it to the next club fails (Filip Apelstav 10508: 93082517, then Västra Frölunda; Sweden's import, 2026-12-29). That
    change now starts from the empty row; a row with an absent club alone goes whole."""
    phgc, lists = prop_id("Phgc"), collections.defaultdict(list)
    for n, r in enumerate(out):
        if '"database_table_type" value="1"' in r[:120] and f'<unsigned id="property" value="{phgc}"/>' in r[:400]:
            lists[UID_RE.search(r).group(1)].append(n)
    drop, anew = set(), {}
    for idx in lists.values():
        for at, n in enumerate(idx):
            new, _, old = out[n].partition('<record id="olvl">')
            club = re.search(r'id="Cclu" value="(\d+)"', new)
            if not club or int(club[1]) & 0xFFFFFFFF in clubs or 'id="lsop" value="1"' not in new or 'id="Cclu"' in old:
                continue
            following = out[idx[at + 1]] if at + 1 < len(idx) else ""
            drop.add(n)
            if f'<large id="Cclu" value="{(int(club[1]) & 0xFFFFFFFF) * MULT}"/>' in following.partition('<record id="olvl">')[2]:
                anew[idx[at + 1]] = re.sub(r'<record id="club">.*?</record>', '<null id="club"/>', following, count=1, flags=re.S)
                stats["trained at a club FM24 lacks: only the next club of the row written"] += 1
            elif at and 'id="lsop" value="0"' in out[idx[at - 1]]:
                drop.add(idx[at - 1])
                stats["trained at a club FM24 lacks: row dropped"] += 1
    return [anew.get(n, r) for n, r in enumerate(out) if n not in drop]


def repeated_history_sets(out, stats):
    """Player history of the created persons: the same set written again for a row that no longer has the old value
    fails (Allan Delon, Tiba: three club sets for one row - user's Brazil import 2026-12-22): dropped. Only for
    persons whose other records all find their row, so a list the simulation does not follow is left alone."""
    plhs = prop_id("Plhs")
    rows, seen = collections.defaultdict(list), collections.defaultdict(set)
    drop, unsure = collections.defaultdict(set), set()
    for n, r in enumerate(out):
        m = re.search(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                      r'<unsigned id="property" value="(\d+)"', r[:400])
        if not m or m.group(2) != plhs or int(m.group(1)) % MULT == 0 or 'id="lsop"' not in r:
            continue
        u = m.group(1)
        k = re.sub(r'id="db_random_id" value="\d+"', "", r)
        if 'id="lsop" value="3"' in r:
            rows[u], seen[u] = [], set()
            continue
        if not _list_effect(rows[u], r, {"clid": "column_id"}):
            if 'id="lsop" value="1"' in r and k in seen[u]:
                drop[u].add(n)
            else:
                unsure.add(u)
        seen[u].add(k)
    gone = {n for u, ns in drop.items() if u not in unsure for n in ns}
    stats["created persons' history: repeated set without a row dropped"] += len(gone)
    return [r for n, r in enumerate(out) if n not in gone]


# career-plan (Pcpl) row deletes FM24 has no row for (user's Brazil import 2026-12-22): Rogerio Ceni
CAREER_PLAN_DELETES_DROPPED = {3300977, 11964, 7931, 2014384, 601710}      # 11964 Guti: the same row twice; 7931 Javier Zanetti (user 2026-12-25); 2014384 Rory Delap; 601710 Michael Laudrup, 2 (Denmark, 2026-12-29)


def career_plan_deletes(out, stats):
    pcpl, res = prop_id("Pcpl"), []
    for r in out:
        if f'<unsigned id="property" value="{pcpl}"/>' in r[:400] and 'id="lsop" value="2"' in r and \
                int(UID_RE.search(r).group(1)) in {k * MULT for k in CAREER_PLAN_DELETES_DROPPED}:
            stats["career-plan row deletes dropped"] += 1
            continue
        res.append(r)
    return res


def provisional_flag_taken(record: str, m: re.Match, gone: set[int]) -> bool:
    """m = (uid, property) of the record; gone = the base ids the Empty Database deletes."""
    u = int(m.group(1))
    return m.group(2) == prop_id("Pirc") and '<boolean id="new_value" value="false"/>' in record and u % MULT == 0 and u // MULT in gone


def ops_that_cannot_apply(out, stats):
    """Port changes FM24 refused in England's import (user, 2026-12-26):
    - a career plan (Pcpl) added and then filled column by column: the sets fail and leave an empty plan (Gascoigne);
    - a wage (Pcwg) for a person whose club the port empties (Gascoigne);
    - "Com contrato provisorio" (Pirc) Sim > Nao of a person the Empty Database deletes: Reeves, Clough, then Nugent, Bromby and Murphy,
      then McPake and Campbell (Scotland, 2026-12-30). The box ends unticked without it, and the merge creates the person again unticked;
    - the delete of a title with a year, no date and no job (Paul Lambert, Scotland; Tamer Tuna 106670, no title in FM13 to replace the list
      with, Turkey, 2026-12-30): the merge empties the list anyway;
    - a retirement (PErt) row delete after the list's own clear (Royle, Ferguson);
    - a favourite person (Pfvp) edit with no row added before it, for a person the Empty Database deletes (Reeves, Talbot):
      it edits an FM23 row."""
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    pert, pfvp, pcpl, pcwg, pcti = (prop_id(k) for k in ("PErt", "Pfvp", "Pcpl", "Pcwg", "Pcti"))
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    planned, no_club = set(), set()
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) == pcpl and 'lsop" value="1"' in r:
            planned.add(m.group(1))
        elif m and m.group(2) == pcti and '<null id="new_value"/>' in r:
            no_club.add(m.group(1))
    cleared, added, res = set(), set(), []
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) == pcpl and m.group(1) in planned and re.search(r'lsop" value="[01]"', r):
            stats["career plans added and filled: dropped"] += 1
            continue
        if m and provisional_flag_taken(r, m, gone):
            stats["provisional contract flag: dropped"] += 1
            continue
        if m and m.group(2) == pcwg and m.group(1) in no_club:
            stats["wage of a person without club: dropped"] += 1
            continue
        if m and m.group(2) in (pert, pfvp):
            u, k = int(m.group(1)), m.groups()
            if 'lsop" value="3"' in r:
                cleared.add(k)
            elif 'lsop" value="0"' in r:
                added.add(k)
            elif m.group(2) == pert and 'lsop" value="2"' in r and k in cleared:
                stats["retirement deletes after the list's clear: dropped"] += 1
                continue
            elif m.group(2) == pfvp and 'lsop" value="1"' in r and k not in added and u % MULT == 0 and u // MULT in gone:
                stats["favourite person edits with no row: dropped"] += 1
                continue
        res.append(r)
    return res


def port_person_refs(out, stats):
    """A person named by a port list set carries only <integer Pers> (the FM19-FM23 form): FM24 takes the set and
    leaves the person blank, and the next set of the row fails (Bruno Cheyrou's brother, England 2026-12-26) →
    <large> + DBID, as every other reference. Not for a person the Empty Database deletes whom no earlier record of
    the file creates again: that name stays as it was (a blank row)."""
    gone = {int(x) * MULT for x in json.load(open(DB.src("empty_db_deleted.json")))}
    pat = re.compile(r'(<record id="value">\s*<unsigned id="id" value="\d+"/>\n)(\t*)<integer id="Pers" value="(\d+)"/>')

    def full(m):
        v = int(m.group(3))
        if v * MULT in gone and v * MULT not in made:
            stats["port person references to a missing person: left"] += 1
            return m.group(0)
        stats["port person references written in full"] += 1
        written.add(v)
        return (f'{m.group(1)}{m.group(2)}<large id="Pers" value="{v * MULT}"/>\n'
                f'{m.group(2)}<integer id="DBID" value="{v}"/>')
    def stage(m):                            # legends / icons: the next sets of the row name the person by "stid"
        v = int(m.group(1))
        return f'<large id="stid" value="{v * MULT if v in written else v}"/>'
    made, written, res = set(), set(), []
    for r in out:
        r = pat.sub(full, r) if 'id="Pers"' in r else r
        res.append(re.sub(r'<large id="stid" value="(\d{1,10})"/>', stage, r) if 'id="stid"' in r else r)
        uids = UID_RE.findall(r)
        if uids:
            made.add(int(uids[-1]))          # the person of the record; for an ADDR, the person it creates
    return res


# persons whose port deletes name a row wrongly, rebuilt like the matched ones: clear + FM19's rows + the rows FM19
# lacks. Juninho (the port deletes an FA Cup 2004, FM24's row is Middlesbrough's League Cup): the 2002 World Cup as
# his FM19 team-mates have it
ACHIEVEMENTS_REBUILT = {100013: [{"team": 1651, "comp": 1301385, "plac": 1, "year": 2002}],
                        # Albert Cartier (France's import, 2026-12-29): a delete without a competition fails and two later titles stay. FM19 has
                        # no rows of his: FM13's five up to 1999, the same FM24 has (50 = relegated, 6 in FM13)
                        400115: [{"team": 827, "comp": 16, "plac": 50, "year": 1987}, {"team": 844, "comp": 1301407, "plac": 1, "year": 1988},
                                 {"team": 844, "comp": 16, "plac": 2, "year": 1997}, {"team": 844, "comp": 1301408, "plac": 2, "year": 1999},
                                 {"team": 844, "comp": 1301398, "plac": 2, "year": 1999}]}


def achievement_delete(record: str) -> bool:
    """A title taken from the list. Not written for a person the Empty Database deletes: the merge empties his list, and FM24 refuses the delete where
    its row differs. Those without a competition: Cartier (France), Thorup, Lønstrup and Thomasberg (Denmark, 2026-12-29); with a year, no date
    and no job: Paul Lambert (Scotland), Tamer Tuna (Turkey); all of them since Mustafa
    Keçeli and İsmet Taşdemir (Turkey, 2026-12-30; one failed change each, not opened in the print; title deletes are the likely ones: only 32 persons of the file
    have any)."""
    return f'"property" value="{prop_id("Pacl")}"' in record[:400] and 'id="lsop" value="2"' in record


def fixed_achievement_deletes(out, stats):
    """The port's translated common name is refused with or without the old value (Juninho; the common name itself
    passes): dropped. Achievement changes before a clear of the same list are dropped (Hasselbaink)."""
    pacl, acn = prop_id("Pacl"), prop_id("PAcn")
    last_clear = {int(UID_RE.search(r).group(1)): i for i, r in enumerate(out)
                  if f'"property" value="{pacl}"' in r[:400] and 'lsop" value="3"' in r}
    deleted = set(json.load(open(DB.src("empty_db_deleted.json"))))
    res = []
    for i, r in enumerate(out):
        if f'"property" value="{acn}"' in r[:400]:
            stats["translated common name dropped"] += 1
            continue
        if achievement_delete(r) and int(UID_RE.search(r).group(1)) // MULT in deleted:
            stats["achievement deletes of persons the merge writes again: dropped"] += 1
            continue
        if f'"property" value="{pacl}"' in r[:400] and i < last_clear.get(int(UID_RE.search(r).group(1)), -1):
            stats["achievement changes before the list's clear: dropped"] += 1
            continue
        res.append(r)
    return res


def fix_person_lists(records, stats):
    """Changes FM24 refuses, found in the full Italy import (2026-12-07, 80 persons with failed changes):
    - player fields of persons whose last person type is 1 (non-player): dropped (NONPLAYER_REFUSED, PD*,
      PM*). The FM21 port creates a slot as a player, turns it into a coach and leaves the player data (Cei).
    - non-player history row deletes (Pnph lsop 2, FM21 port, 33 persons): "Entrada apagada" Não, FM24's rows
      differ (Pellegrino 705882, Sannino 3803733: 16 of 16). The port clears this list for 1,358 other persons
      and never adds a row: the deletes of a person become one clear (unless one precedes them).
    - player history of created persons with row duplicates (Plhs lsop 4): the sets after the duplicates
      failed (Caccavale, editor 2002042625: 11 "Entrada editada" Não). The list starts empty, so the
      operations are replayed here and the final rows written the way the FM19 rows are, with no duplicates."""
    records, own_deletes = clears_before_adds(records, stats)
    info, final_type, plhs, dup = [], {}, collections.defaultdict(list), set()
    first, scalar = {}, collections.defaultdict(list)
    for n, r in enumerate(records):
        uids = UID_RE.findall(r)
        mp = PROP_RE.search(r)
        if not uids or not mp or '<integer id="database_table_type" value="1"/>' not in r[:120]:
            info.append(None)
            continue
        u, prop = int(uids[-1]), mp.group(1)
        info.append((u, prop))
        if prop == PTYP_ID:
            m = re.search(r'<integer id="new_value" value="(\d+)"', r)
            final_type[u] = m.group(1) if m else None
        elif prop == PLHS_ID and u % MULT:
            plhs[u].append(n)
            if 'lsop" value="4"' in r:
                dup.add(u)
        if prop != DELE_ID:
            first.setdefault(u, n)
        if prop not in (PTYP_ID, DELE_ID) and 'id="lsop"' not in r:
            scalar[(u, prop)].append(n)
    # scalars: the last record of each property wins anyway, the earlier ones only fail where FM24 refuses the
    # value at that point (salary / contract end before the person has a club - Zahalka 3802675, Milanese
    # 10277) and a boolean switched on and back off is no change at all (Godeas 705375, provisional contract:
    # both Nao) - Italy import 2026-12-08
    drop, club_first = set(), {}
    for (u, prop), ns in scalar.items():
        drop.update(ns[:-1])
        if len(ns) > 1:
            m_new = re.search(r'<boolean id="new_value" value="(\w+)"', records[ns[-1]])
            m_old = re.search(r'<boolean id="odvl" value="(\w+)"', records[ns[0]])
            if m_new and m_old and m_new.group(1) == m_old.group(1):
                drop.add(ns[-1])
                stats["switched-back booleans dropped"] += 1
        if prop == PCTI_ID and '<null id="new_value"/>' not in records[ns[-1]] and ns[-1] not in drop:
            club_first[first[u]] = ns[-1]
    stats["repeated scalar values dropped (last kept)"] = sum(len(ns) - 1 for ns in scalar.values())
    nonplayer = {u for u, t in final_type.items() if t == "1"}
    replaced = {}
    short = set()           # created persons whose port deletes leave fewer rows than the sets name (Whitley)
    for u, ns in plhs.items():
        recs = [records[n] for n in ns]
        if u not in dup and any('lsop" value="2"' in r for r in recs) and any('lsop" value="0"' in r for r in recs):
            skipped = []
            if replay_history(recs, skipped) is not None and skipped:
                short.add(u)
    for u in sorted(dup | short):
        rows = replay_history([records[n] for n in plhs[u]], new_on_blank=u in short)
        new = history_records(u, rows, stats) if rows is not None else None
        if new is None:
            stats["created persons' history with duplicates: kept (not replayed)"] += 1
            continue
        replaced[u] = new
        stats["created persons' history with duplicates: replayed"] += 1
        stats["created persons' history with duplicates: rows"] += len(rows)
    out, cleared = [], set()
    for n, r in enumerate(records):
        i = info[n]
        if i is None:
            out.append(r)
            continue
        u, prop = i
        name = fourcc(prop)
        if n in club_first:
            # the club before the contract, job and dates of the person (Costanzi 703901: job, contract end
            # and signing date set before his club - Nao)
            out.append(records[club_first[n]])
            stats["club written first"] += 1
        if n in drop or n in club_first.values():
            continue
        if prop == PTAJ_ID and '<large id="Ttea" value="-1"/>' in r:
            # FM19 layer, team -1: the FM24 editor shows it as Clube ">" - the club is removed and the job /
            # contract changes after it fail (Baggi 3800847, Toma 7990062, Frara 3804605 - 2026-12-08)
            stats["Ptaj team -1 dropped"] += 1
            continue
        if u in nonplayer and (name in NONPLAYER_REFUSED or name.startswith("PD") or name.startswith("PM")):
            stats["player fields of non-players dropped"] += 1
            continue
        if prop in CLEAR_INSTEAD:
            # row deletes FM24 refuses (its rows differ): one clear per person and list - Ranocchia 7988517:
            # trained-in-club rows, 2 "Entrada apagada" Nao
            if 'lsop" value="3"' in r:
                cleared.add((u, prop))
            elif 'lsop" value="2"' in r and id(r) not in own_deletes:
                stats[f"{name} row deletes dropped"] += 1
                if (u, prop) not in cleared:
                    cleared.add((u, prop))
                    out.append(clear_record(u, prop))
                    stats[f"{name} row deletes → clear"] += 1
                continue
        if u in replaced and prop == PLHS_ID:
            if n == plhs[u][0]:
                out.extend(replaced[u])
            continue
        out.append(r)
    return out


def ptyp_first(country, records, ptyp_template, stats):
    """Person type before every other change of the person (Comotto 829632 / Burzigotti 1408522, uids test
    2026-12-07: NON-players in the FM24 base, so every player field of the file failed - Burzigotti's Ptyp 2 was
    his last change, Comotto had none). Per person the last Ptyp record moves right before his first record
    (after his creation record, ADDR, for created persons); FM23-base persons with player data and no Ptyp get
    a Ptyp 2 (a no-op where FM24 already has a player). Records = port records, in file order."""
    info = []
    first, last_ptyp, player, nonplayer, has_addr = {}, {}, set(), set(), set()
    for n, r in enumerate(records):
        uids = UID_RE.findall(r)
        if not uids:
            info.append(None)
            continue
        u = int(uids[-1])
        mp = PROP_RE.search(r)
        prop = mp.group(1) if mp else None
        is_addr = prop == ADDR_ID
        if not is_addr and '<integer id="database_table_type" value="1"/>' not in r[:120]:
            info.append(None)
            continue
        info.append((u, prop))
        first.setdefault(u, n)
        if is_addr:
            has_addr.add(u)
        elif prop == PTYP_ID:
            last_ptyp[u] = r
        elif prop:
            name = fourcc(prop)
            if name in PLAYER_PROPS or name.startswith("PD"):
                player.add(u)
            elif name.startswith("ND") or name in NONPLAYER_PROPS:
                nonplayer.add(u)
    # also the Empty Database's deletes the file only changes a contract or a name for (Ballardini, Cellino:
    # coaches / presidents of 2003 - the person check's list): their type in the port's game (FM23 save, else FM19
    # save) - 1 non-player, 2 player; deleted / stub there (16, 5) = left out, the merge drops them as the port did
    gone = {int(x) * MULT for x in json.load(open(DB.src("empty_db_deleted.json")))}
    for u in first:
        if u in gone and u not in player and u not in last_ptyp:
            t = save_type(country, u // MULT)
            if t == 1:
                nonplayer.add(u)
            elif t == 2:
                player.add(u)
    for u in player - set(last_ptyp):
        if u % MULT == 0 and ptyp_template:
            last_ptyp[u] = from_template(ptyp_template, u, 2)
            stats["Ptyp 2 added (base person with player data, no person type)"] += 1
    # non-players the Empty Database deletes are not re-created by the merge without a person type (user's merged
    # editor 2026-12-15: Ancelotti 20178, Galliani 703420 absent; Baldini / Battisti came back with a Ptyp first)
    for u in nonplayer - player - set(last_ptyp):
        if u % MULT == 0 and ptyp_template:
            last_ptyp[u] = from_template(ptyp_template, u, 1)
            stats["Ptyp 1 added (base person with non-player data, no person type)"] += 1
    out, moved = [], 0
    for n, r in enumerate(records):
        i = info[n]
        if i and first.get(i[0]) == n and i[0] in last_ptyp:
            # the person's first record (it can be a Ptyp itself: Accardi 828431 - an earlier version skipped
            # it before this check and lost the type of 229 persons, Italy import 2026-12-07)
            ptyp = last_ptyp[i[0]]
            if i[1] == ADDR_ID:
                out.extend([r, ptyp])
            elif i[1] == PTYP_ID:
                out.append(ptyp)
            else:
                out.extend([ptyp, r])
            moved += 1
            continue
        if i and i[1] == PTYP_ID:
            continue                                 # written at the person's first record
        out.append(r)
    stats["person type written first"] = moved
    return out


def fm19_history_block(pid, deleted_rows, hb):
    """(FM19 history block index, how) of an FM19 person (same id as the FM23-base person), or (None, why).
    - "same id": the block fm19_save_reader aligned to him (club anchors; Musacco 826261: Cosenza 1999-2000,
      Thiene 2001, Frosinone 2002 = the FM24 rows)
    - "port anchor": a free block between the blocks of the nearest aligned flagged persons (block order = person
      order), with the person's port deletes as anchor - at least two (year, team) rows in common (the FM19
      base block still holds rows the FM21 layer deletes), or continuity (last row before 2003 at the club of the
      first deleted season, the season after); first season 10-30 years after the birth year; unique best."""
    flagged, blocks = hb["flagged"], hb["blocks"]
    if "_pos" not in hb:
        hb["_pos"] = {p: i for i, p in enumerate(flagged)}
        hb["_assigned"] = {int(k): v for k, v in hb["assigned"].items()}
        hb["_idx"] = sorted((hb["_pos"][p], j) for p, j in hb["_assigned"].items())
        hb["_used"] = set(hb["_assigned"].values())
    if pid in hb["_assigned"]:
        return hb["_assigned"][pid], "same id"
    if pid not in hb["_pos"]:
        return None, "not flagged in the FM19 save"
    i, idx = hb["_pos"][pid], hb["_idx"]
    k = next((n for n, (a, _) in enumerate(idx) if a > i), len(idx))
    lo = idx[k - 1][1] if k else -1
    hi = idx[k][1] if k < len(idx) else len(blocks)
    by = hb["birth"].get(str(pid))
    first = min((y for y, _ in deleted_rows if y), default=None)
    scored = []
    for j in range(lo + 1, hi):
        rows = blocks[j]
        if j in hb["_used"] or not rows or (by is not None and not 10 <= rows[0]["year"] - by <= 30):
            continue
        overlap = len({(r["year"], r["Ttea"]) for r in rows} & deleted_rows)
        early = [r for r in rows if r["year"] < 2003]
        last = max(early, key=lambda r: r["year"]) if early else None
        cont = int(bool(last and first and last["year"] >= first - 1 and (first, last["Ttea"]) in deleted_rows))
        if overlap >= 2 or cont:
            scored.append((overlap >= 2, overlap, cont, j))
    if not scored:
        return None, "no anchor" if hi - lo > 1 else "no free block"
    scored.sort(reverse=True)
    if len(scored) > 1 and scored[0][:3] == scored[1][:3]:
        return None, "tie"
    hb["_used"].add(scored[0][3])
    return scored[0][3], "port anchor"


NONPLAYER_PROPS = {"PCJO", "Ncra", "Ncrr", "Nhmr", "Npta", "Nwrr"}   # non-player job / reputations (with ND* staff attributes)


def existing_created_clears(out, stats):
    """Persons the port creates (ADDR) under a base id FM24 already holds (retired in FM23's base, alive in
    FM24's: the Empty Database deletes them - empty_db_deleted.json; Italy 277, Obafemi Martins 831776). The
    creation does nothing: FM24's player history (to 2020), non-player history and achievements stay under the
    port's rows (user 2026-12-20). Their three lists are cleared right after the ADDR, as for the other persons
    FM24 holds; the port's own clears / row deletes of those lists are dropped (the clear already emptied them)."""
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    lists = (PLHS_ID, PNPH_ID, PACL_ID)
    who = set()
    for r in out:
        if f'value="{ADDR_ID}"' in r[:400]:
            u = int(UID_RE.findall(r)[-1])
            if u % MULT == 0 and u // MULT in gone:
                who.add(u)
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    # the clears go right after the person's type (Ptyp), which must stay his first change (person_check: the
    # merge drops a person the Empty Database deletes whose first change is not his type); after the ADDR when
    # he has no type record
    has_type = set()
    for r in out:
        m = key.search(r[:400])
        if m and m.group(2) == PTYP_ID:
            has_type.add(int(m.group(1)))
    res, done = [], set()
    for r in out:
        m = key.search(r[:400])
        if m and int(m.group(1)) in who and m.group(2) in lists and re.search(r'lsop" value="[23]"', r):
            stats["port-created persons FM24 holds: port clears / deletes dropped"] += 1
            continue
        res.append(r)
        is_addr = f'value="{ADDR_ID}"' in r[:400]
        u = int(UID_RE.findall(r)[-1]) if is_addr else (int(m.group(1)) if m else None)
        if u in who and u not in done and ((m and m.group(2) == PTYP_ID) or (is_addr and u not in has_type)):
            done.add(u)
            res.extend(clear_record(u, p) for p in lists)
            stats["port-created persons FM24 holds: lists cleared"] += 1
    return res
