"""
check.py
Tests of the readers' output: every error found becomes a check here. Run after a change in a reader, with the games
extracted (output/extract/<game>/).

    python -m fmretro.readers.check [fm13] [fm08] [cm0304]      (default: every game extracted)
    -> one line per check; exit code 1 when one fails
"""
import json
import os
import sys
import tempfile
import zlib

from fmretro.readers import cm0304, fm08, fm13

DIRS = {"fm13": fm13.OUT_DIR, "fm08": fm08.OUT_DIR, "cm0304": cm0304.OUT_DIR}
LEAST = {"fm13": (409_000, 44_930, 237), "fm08": (326_000, 23_300, 223), "cm0304": (237_200, 16_060, 218)}
# clubs once lost or named after a person of theirs (FM13, 2026-12-26), found in the other games under the same id
CLUBS = {75: "Primeiro de Agosto", 183: "Vis\u00e9", 1688: "Alav\u00e9s", 1689: "Alcoyano", 727: "Torquay",
         425: "Medell\u00edn", 1100: "Roma", 1139: "Juventus"}
NATIONS = {5: "Algeria", 6: "Angola", 129505: "Mongolia", 142527: "Dominican Republic", 776: "Italy", 1651: "Brazil"}
UNREAD = {"fm08": {5, 6}}                                   # known gaps (docs/case-studies/2003-04/status.md)
SCALE = ("personality", "feet", "hidden", "attributes", "positions")
failed = []


def check(name, ok, detail=""):
    print("ok  " if ok else "FAIL", name, detail)
    if not ok:
        failed.append(name)


def odd(name):
    return bool(name) and fm13.odd(name)


def cache():
    """Two databases never share a cached file."""
    with tempfile.TemporaryDirectory() as root:
        keep, fm13.CACHE = fm13.CACHE, os.path.join(root, "cache")
        got = []
        for n in ("one", "two"):
            os.makedirs(os.path.join(root, n))
            with open(os.path.join(root, n, "x.dat"), "wb") as f:
                f.write(b"\2\1tad." + bytes(3) + zlib.compress(n.encode()))
            os.utime(os.path.join(root, n, "x.dat"), (10 ** 9, 10 ** 9))
            got.append(fm13.load(os.path.join(root, n), "x.dat"))
        fm13.CACHE = keep
    check("fm13 cache kept apart by database", got == [b"one", b"two"], str(got))


def game(g, persons, clubs, nations):
    size = len(persons), len(clubs), len(nations)
    check(f"{g} persons, clubs, nations", all(a >= b for a, b in zip(size, LEAST[g])), str(size))
    for kind, table, known in (("clubs", clubs, CLUBS), ("nations", nations, NATIONS)):
        wrong = [(i, n, (table.get(str(i)) or {}).get("name")) for i, n in known.items()
                 if n not in str((table.get(str(i)) or {}).get("name")) and i not in UNREAD.get(g, ())
                 and (kind == "nations" or str(i) in table or g == "fm13")]
        check(f"{g} known {kind}", not wrong, str(wrong or ""))
    v = persons["12230"]
    row = next((r for r in v["history"] if r["year"] == 2002), {})
    check(f"{g} Totti", (v["dob"], v["nation"], v["club"], row.get("Ttea"), row.get("apps"), row.get("goals"))
          == ("1976-09-27", 776, 1100, 1100, 24, 14))
    bad = [i for i, v in persons.items() if odd(v["Pfna"]) or odd(v["Psna"]) or odd(v["Pcna"])]
    check(f"{g} names of strange characters", len(bad) <= 5, str(len(bad)))
    bad = [i for i, v in persons.items() for k in SCALE for x in (v.get(k) or {}).values() if not 0 <= x <= 20]
    check(f"{g} values from 0 to 20", not bad, str(bad[:5] or ""))
    bad = [i for i, v in persons.items() if not -2 <= v.get("Pcab", 0) <= 200 or not -200 <= v.get("Ppab", 0) <= 200]
    check(f"{g} CA and PA in range", not bad, str(bad[:5] or ""))
    bad = [i for i, v in persons.items() if "club" in v and str(v["club"]) not in clubs
           or "nation" in v and str(v["nation"]) not in nations]
    check(f"{g} clubs and nations of the persons are listed", not bad, str(bad[:5] or ""))


def against(a, b, data):
    """Same id and birth date in two games = same person: surname, nation; same id = same nation name."""
    (pa, _, na), (pb, _, nb) = data[a], data[b]
    same = [i for i in pa if i in pb and pa[i]["dob"] and pa[i]["dob"] == pb[i]["dob"]]
    name = sum((pa[i]["Psna"] or "").lower() == (pb[i]["Psna"] or "").lower() for i in same) / len(same)
    both = [i for i in same if "nation" in pa[i] and "nation" in pb[i]]
    nation = sum(pa[i]["nation"] == pb[i]["nation"] for i in both) / len(both)
    check(f"{a} / {b} same persons", name > .88 and nation > .97, f"{len(same):,}: surname {name:.1%}, nation {nation:.1%}")
    ids = {v["name"]: i for i, v in na.items()}
    wrong = [(v["name"], i, ids[v["name"]]) for i, v in nb.items() if ids.get(v["name"], i) != i]
    check(f"{a} / {b} nation ids by name", not wrong, str(wrong or ""))


def main():
    cache()
    data = {}
    for g in sys.argv[1:] or [g for g in DIRS if os.path.exists(os.path.join(DIRS[g], "persons.json"))]:
        data[g] = [json.load(open(os.path.join(DIRS[g], f"{f}.json"), encoding="utf-8")) for f in ("persons", "clubs", "nations")]
        game(g, *data[g])
    done = list(data)
    for n, a in enumerate(done):
        for b in done[n + 1:]:
            against(a, b, data)
    print(f"{len(failed)} failed" if failed else "every check passed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
