"""
cm0304_history.py
Careers of the Championship Manager 03/04 original database for the players the port created: most have no history row there
(user, 2026-12-24: Marques, seen in a game of Brazil). layer.careers.cm0304_careers writes them only for the players whose history
is empty; a history that exists is never touched. The base persons the build creates with FM 2008's name (fm08_names.py) count as created
(Emerson Pereira 308073, 2026-12-28).

The pair player - CM 03/04 person needs a proof, one candidate on each side:
    - the id of his FM 2008 / FM13 pair (the ids are the same in the three databases) and names or birth date that agree
    - else the same full name and the same birth date
    - else the same first name and surname, and the same day or month in the same year or the next (fm13_db_reader.same_person)

Usage: python -m retro2003.cm0304_history <country>      (after fm08_db_reader; reads the BUILT file)
    → output/2003/src/<country>_cm0304_history.json  {uid: {cm_id, how, rows}} of every pair with a career
"""
import collections
import json
import os
import sys

from fmretro import db_profile as DB
from retro2003 import attributes as A
from retro2003 import cm0304_find as F
from retro2003 import cm0304_reader as P
from retro2003 import fm13_db_reader as X
from retro2003.layer.identity import fm08_names

MULT = 2 ** 32 + 1
# pairs read by hand, the full name written in another way than in CM 03/04 (Portugal, 2026-12-29): birth date, common name and club agree
CONFIRMED = {828471263228116788: 4101059,          # Hugo Filipe Ferreira dos Santos = Hugo Santos, Olivais e Moscavide
             1570236231488683360: 3503397,         # Carlos Paulo Cardoso Gomes = Carlos Paulo Gomes, Lousada
             # Poland (2026-12-31): name, day and month and club agree, the year or a letter does not
             192048184740453611: 711117,           # Grzegorz Mielcarski, Amica
             356073071674039433: 712359,           # Dondu Avaa, Wisła Płock
             527840715197431681: 710589,           # Andrzej Dziuba, Radomsko: born in 1984 there, with a career from 2000 on
             1611293477433556864: 710587,          # Rafal Dopierala, Radomsko
             1821957779306627066: 711145,          # Dawid Skrzypek, Zagłębie Sosnowiec
             1885665600436870209: 3601550,         # Aaran Lines, Ruch
             1906558851100351696: 711327,          # Waldemar Grzanska = Grzanka, Pogoń
             2722225461902351726: 711463,          # Sebastian Gorzad, Górnik Polkowice
             2858037967095906224: 714177,          # Miroslaw Stasiak, Stasiak Opoczno
             3857705465097395504: 710402,          # Piotr Soczewka, Górnik Łęczna
             # Mexico (2027-01-01): the id he has in FM 2008 and FM13 too; the birth date or a second given name differs here
             781840206208335580: 3300852,          # Váldson, Querétaro
             956443292735946384: 5664781,          # Jorge (Luis) Pérez, Coatzacoalcos
             2051222497825293983: 116927,          # Manuel Sol, Guadalajara: five seasons in common
             2672477263736651215: 116914,          # Omar Gómez, Dorados: five seasons at Monterrey
             4133627959629364739: 5666477}         # Roberto Nurse, Zacatepec


def pairs(persons, cm, known, base=frozenset()):
    """{uid: (CM 03/04 id, rule)}. persons: {uid: (first, surname, common, birth date)}, known: {uid: ids of other databases},
    base: the base persons (uids) the build creates."""
    by_name, by_words = collections.defaultdict(list), collections.defaultdict(list)
    for i, v in cm.items():
        if v["birth"]:
            name = X.norm(" ".join(n for n in v["names"][:2] if n))
            by_name[name].append(i)
            by_words[tuple(sorted(name.split()))].append(i)
    hit = {}
    for u, (f, s, c, dob) in persons.items():
        if u % MULT == 0 and u not in base or not dob:
            continue
        day = dob.isoformat()
        for i in known.get(u, ()):
            v = cm.get(i)
            if v and v["birth"] and (CONFIRMED.get(u) == i or X.names_agree((f, s, c), v["names"]) and abs(int(v["birth"][:4]) - dob.year) <= 1
                                     or v["birth"] == day and X.words(f, s, c) & X.words(*v["names"])):
                hit[u] = i, "id of the FM 2008 / FM13 pair"
                break
        if u in hit:
            continue
        name = X.norm(" ".join(n for n in (f, s) if n))
        same, turned = by_name.get(name, []), by_words[tuple(sorted(name.split()))]      # Turks: the surname first in CM 03/04 (2026-12-30)
        for rule, cand in (("full name and birth date", [i for i in same if cm[i]["birth"] == day]),
                           ("full name, birth date near", [i for i in same if abs(int(cm[i]["birth"][:4]) - dob.year) <= 1
                                                           and X.same_person((f, s, c), cm[i]["names"], day, cm[i]["birth"])]),
                           ("full name in another order and birth date", [i for i in turned if " " in name and cm[i]["birth"] == day])):
            if len(cand) == 1:
                hit[u] = cand[0], rule
            if cand:
                break
    claimed = collections.Counter(i for i, _ in hit.values())
    return {u: (i, how) for u, (i, how) in hit.items() if claimed[i] == 1 and (i * MULT not in persons or i * MULT == u)}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    persons, known = X.file_persons(country), collections.defaultdict(list)
    for name, field in (("fm08", "fm08_id"), ("fm13", "fm13_id")):
        path = DB.src(f"{country}_{name}.json")
        for k, v in (json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}).items():
            if v.get(field):
                known[int(k) * MULT if int(k) < 2 ** 32 else int(k)].append(v[field])
    for u, i in CONFIRMED.items():
        known[u].insert(0, i)
    base = {int(k) * MULT for k in fm08_names(country)}
    hit, career = pairs(persons, F.cm_players(), known, base), P.careers()
    clubs = set(json.load(open(DB.src("fm24_club_ids.json"), encoding="utf-8")))
    clubs, ids = {int(c) for c in clubs}, P.fm24_club_ids(country)
    out, stats, absent = {}, collections.Counter(), collections.Counter()
    for u, (i, how) in hit.items():
        rows = P.in_fm24_ids(career(i), ids)
        for r in rows:
            absent[r["Ttea"]] += r["Ttea"] not in clubs
        rows = [r for r in rows if r["Ttea"] in clubs]         # a club FM24 lacks: the editor refuses the row
        stats[how] += 1
        stats["with a career"] += bool(rows)
        if rows:
            out[str(u)] = {"cm_id": i, "how": how, "rows": rows}
    with open(DB.src(f"{country}_cm0304_history.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=0)
    print(country, dict(stats), "| rows left out, club not in FM24:", sum(absent.values()), "of", sum(1 for c in absent if absent[c]), "clubs")


if __name__ == "__main__":
    main()
