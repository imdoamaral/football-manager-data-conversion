"""
positions.py
The positions of a player: what the editor makes of the records, their order, and when 2003's stay over FM13's.
"""
import collections
import re

from retro2003.layer.records import prop_id

POSITIONS = ("Pgoa", "Pdls", "Pdce", "Pdrs", "Pwbl", "Pwbr", "Pdmc", "Pmls", "Pmce", "Pmrs", "Paml", "Pamc", "Pamr",
             "Pace")


def editor_positions(rows):
    """What the editor makes of position changes applied in this order: {position: value}. rows = [(position, value)].
    A created person starts as a natural centre back. That 20 goes when another natural position (not a wing back) is set; a
    lower centre back value is not taken while nobody else is natural. Goalkeeper 2 or more makes him a goalkeeper (20, the
    others 1 at most), an outfield value of 2 or more after that makes him an outfield player again, a centre back at 20 if the
    value is not 20 itself. Tested on England's save (1,791 players, 1 exception) and in the editor: Rooney, Tate, Turley, all
    14 values (2026-12-26)."""
    p, default, wanted = {**dict.fromkeys(POSITIONS, 0), "Pdce": 20}, True, 0
    for f, v in rows:
        if f == "Pgoa":
            if v >= 2:
                p, default = {**{k: min(x, 1) for k, x in p.items()}, "Pgoa": 20}, False
            elif p["Pgoa"] < 2:
                p["Pgoa"] = v
        elif p["Pgoa"] >= 2 and v >= 2:
            p.update({"Pgoa": 1, "Pdce": 20, f: v} if v != 20 else {"Pgoa": 1, f: v})
        elif f == "Pdce" and v < 20 and not any(x == 20 for k, x in p.items() if k != "Pdce"):
            best = max((k for k in p if k not in ("Pdce", "Pgoa")), key=p.get)
            if default or p[best] < 2:
                default, wanted = True, v
            else:                                            # no longer the default: the best other position becomes natural
                p.update({best: 20, "Pdce": v})
        else:
            p[f] = v
            if v == 20 and default and f not in ("Pdce", "Pwbl", "Pwbr"):
                p["Pdce"], default = wanted, False
    return p


def positions_of_non_players(records: list[str]) -> list[int]:
    """The indexes of the position records of persons whose type (the last Ptyp) is non-player: the editor refuses them. Gerhard Glogowski (5),
    Frank Kapp (2) and Frank Rohde (1), old players and managers in the port: as many failed changes, before and after the merge (user, 2026-12-28)."""
    pid, ptyp = {prop_id(f) for f in POSITIONS}, prop_id("Ptyp")
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
    kind, positions = {}, []
    for i, r in enumerate(records):
        m = key.search(r[:400])
        if m and m[2] == ptyp:
            v = re.search(r'<integer id="new_value" value="(\d+)"/>', r)
            kind[m[1]] = v and v[1]
        elif m and m[2] in pid:
            positions.append((i, m[1]))
    return [i for i, u in positions if kind.get(u) == "1"]


def without_positions_of_non_players(records: list[str], stats: collections.Counter) -> list[str]:
    drop = set(positions_of_non_players(records))
    if drop:
        stats["positions of non-players dropped"] += len(drop)
    return [r for i, r in enumerate(records) if i not in drop]


def natural_position_first(out, stats):
    """The position records of a player in the order natural position (20) → the others by value → centre back when it is
    not natural, because of what the editor does with them (editor_positions). A player with no 20 gets it in his best
    position; an outfield player has goalkeeper 0 and a goalkeeper no outfield position (Rooney, goalkeeper 5 in FM13, came
    out as a centre back or as a goalkeeper). The last record of a position counts, the earlier ones go."""
    pid = {prop_id(f): f for f in POSITIONS}
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    val = re.compile(r'<integer id="new_value" value="(\d+)"/>')
    slots, last, seq = collections.defaultdict(list), collections.defaultdict(dict), collections.defaultdict(dict)
    for i, r in enumerate(out):
        m = key.search(r[:400])
        if m and m.group(2) in pid and val.search(r):
            slots[int(m.group(1))].append(i)
            last[int(m.group(1))][pid[m.group(2)]], seq[int(m.group(1))][pid[m.group(2)]] = r, i
    drop, res = set(), list(out)
    for u, recs in last.items():
        v = {f: int(val.search(r).group(1)) for f, r in recs.items()}
        best = max(v, key=v.get)
        tied = [f for f in v if v[f] == v[best] > 1]
        if "Pgoa" in tied:           # goalkeeper and outfield alike: the last written (Christian Schwend, over Patrick Milchraum's profile; 2026-12-28)
            best = max(tied, key=seq[u].get)
        if 1 < v[best] < 20:
            stats[f"no natural position: best one raised to 20 ({'15 or more' if v[best] >= 15 else 'under 15'})"] += 1
            recs[best], v[best] = val.sub('<integer id="new_value" value="20"/>', recs[best], count=1), 20
        for f in recs:                                   # goalkeeper or outfield player, not both
            if v[f] and (f == "Pgoa") != (best == "Pgoa"):
                if v[f] >= 2:
                    stats["goalkeeper value of an outfield player → 0" if f == "Pgoa" else "outfield value of a goalkeeper → 0"] += 1
                    if v[f] >= 10:
                        print(f"  goalkeeper and outfield player: {u} {v}")
                recs[f], v[f] = val.sub('<integer id="new_value" value="0"/>', recs[f], count=1), 0
        order = sorted(recs, key=lambda f: (-v[f] if v[f] == 20 else 0, f == "Pdce", -v[f]))
        new = [recs[f] for f in order]
        if new != [out[i] for i in slots[u]]:
            stats["position records put in order: players"] += 1
        for i, r in zip(slots[u], new):
            res[i] = r
        drop.update(slots[u][len(new):])
    if drop:
        stats["position records written twice: earlier one dropped"] += len(drop)
    return [r for i, r in enumerate(res) if i not in drop]


def main_positions(d):
    return {f for f, x in d.items() if (x or 0) >= 18}


def positions_of_2003(own, fm13, fm08):
    """The 14 positions of a player whose main ones (18 or more) of FM13 are none of 2003's, when FM 2008 has one of 2003's
    (user 2026-12-26); None when the rule does not reach him. 2003's alone, never a union with FM13's. A player with more
    positions at 15+ than FM13 gives him costs more CA in the game: the secondary ones (15-17) go to 14, the lowest first,
    until the count is FM13's. Of equal values, those FM 2008 does not have at 15+ go first, then the order of POSITIONS."""
    mine = main_positions(own)
    if not mine or not main_positions(fm13) or mine & main_positions(fm13) or not mine & main_positions(fm08):
        return None
    res = {f: own.get(f) or 0 for f in POSITIONS}
    order = list(POSITIONS)
    secondary = sorted((f for f in res if 15 <= res[f] < 18), key=lambda f: (res[f], (fm08.get(f) or 0) >= 15, order.index(f)))
    extra = sum(x >= 15 for x in res.values()) - sum((x or 0) >= 15 for x in fm13.values())
    for f in secondary[:max(0, extra)]:
        res[f] = 14
    return res
