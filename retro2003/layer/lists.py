"""
lists.py
The list operations of a file (lsop 0 add, 1 set, 2 delete, 3 clear, 4 duplicate) applied in memory: what the editor and the merge make of a
person's history, of the lists of a club and of the lists that name persons.
"""
import collections
import re

from fmretro.record_ids import new_record_id
from retro2003.layer.records import MULT, fourcc, olvl_block, prop_id

HIST_COLS = {"year": "year", "yror": "yror", "column_id": "clid", "onln": "onln", "trib": "trib", "ytht": "ytht",
             "apps": "apps", "gols": "gols", "cash": "cash", "divi": "divi", "hsfl": "hsfl", "join": "join",
             "leaving": "leav"}
VALUE_RE = re.compile(r'<(integer|unsigned|boolean) id="value" value="([^"]+)"/>|<date id="value" day="(\d+)" '
                      r'month="(\d+)" year="(\d+)"|<large id="(?:Ttea|competition)" value="(\d+)"')


def history_state(olvl):
    """A Plhs olvl (FM24 form) → {column: value}."""
    row = {}
    for name, key in HIST_COLS.items():
        m = re.search(r'<(integer|unsigned|boolean) id="' + name + r'" value="([^"]+)"/>', olvl)
        if m:
            row[key] = m.group(2)
            continue
        m = re.search(r'<date id="' + name + r'" day="(\d+)" month="(\d+)" year="(\d+)"', olvl)
        if m:
            row[key] = (int(m.group(3)), int(m.group(2)), int(m.group(1)))
            continue
        m = re.search(r'<record id="' + name + r'">\s*<large id="\w+" value="(\d+)"', olvl)
        row[key] = m.group(1) if m else None
    return row


def replay_history(recs, skipped=None, new_on_blank=False):
    """Plhs records of a created person (empty list in FM24) → the final rows; operations that name no
    row are skipped (as the editor does), their indexes go to skipped; None if a value is not understood."""
    rows = []
    for n, r in enumerate(recs):
        op = int(re.search(r'lsop" value="(\d)"', r).group(1))
        if op == 0:
            rows.append(None)                    # blank row: its form is read from the next set's olvl
            continue
        if op == 3:
            rows = []
            continue
        olvl = history_state(olvl_block(r))
        idx = next((i for i, x in enumerate(rows) if x == olvl), None)
        if idx is None:
            idx = next((i for i, x in enumerate(rows) if x is None), None)
            if idx is None and new_on_blank and op == 1 and olvl["year"] == "1900" and olvl["clid"] is None:
                idx = len(rows)                  # a set on a blank row the port's deletes removed: the row is meant
                rows.append(olvl)
            elif idx is None:
                if skipped is not None:
                    skipped.append(n)
                # the operation names no row: the editor skips it too (Marchegiani 784962509993573680: the port
                # sets more rows than its duplicates made - 4 "Entrada editada" Não, Italy import 2026-12-08)
                continue
        if idx is not None:
            rows[idx] = olvl if rows[idx] is None else rows[idx]
        if op == 2:
            rows.pop(idx)
        elif op == 4:
            rows.append(dict(rows[idx]))
        elif op == 1:
            col = fourcc(re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', r).group(1))
            m = VALUE_RE.search(r.split('<record id="new_value">', 1)[1].split('<record id="olvl">', 1)[0])
            if not m and '<null id="value"/>' in r:
                rows[idx] = dict(rows[idx], **{col: None})
                continue
            if not m:
                return None
            v = m.group(2) if m.group(2) else ((int(m.group(5)), int(m.group(4)), int(m.group(3))) if m.group(3)
                                              else m.group(6))
            rows[idx] = dict(rows[idx], **{col: v})
    return [x for x in rows if x is not None]


def _row_fields(text):
    """The cells of a list row (an olvl, or the value of a set) as {field: plain value}."""
    d = {}
    for m in re.finditer(r'<record id="(\w+)">(.*?)</record>|<(\w+) id="(\w+)"([^>]*?)/>', text, re.S):
        if m.group(1):
            v = re.findall(r'<(\w+) id="(?!id"|DBID")\w+" value="(-?\d+)"', m.group(2))
            v = int(v[0][1]) if v else None
            d[m.group(1)] = v // MULT if v and v % MULT == 0 else v
        elif m.group(4) != "id":
            a = m.group(5).strip()
            d[m.group(4)] = None if m.group(3) == "null" else a
    return d


def _set_cell(rec):
    """(column fourcc, new value) of a list set (lsop 1), the value in _row_fields' form."""
    head = rec.split('<record id="olvl">')[0]
    col = fourcc(re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', head).group(1))
    body = head.split('<record id="new_value">', 1)[1]
    m = re.search(r'<record id="value">.*?</record>|<\w+ id="value"[^>]*/>', body, re.S)
    return col, _row_fields(m.group(0)).get("value") if m else None


def _list_effect(rows, rec, column=None):
    """Applies one list record to rows (the rows the file itself added); False when it names no such row."""
    lsop = re.search(r'id="lsop" value="(\d)"', rec).group(1)
    if lsop == "0":
        rows.append(None)                               # blank row: its form is the first set's / delete's olvl
        return True
    if '<record id="olvl">' not in rec:
        return False
    old = _row_fields(rec.split('<record id="olvl">', 1)[1].rsplit("</record>", 3)[0])
    i = next((k for k, x in enumerate(rows) if x == old), None)
    if i is None and old.get("year") in (None, 'value="1900"'):       # a history row still without its season
        i = next((k for k, x in enumerate(rows) if x is None), None)
    if i is None:
        return False
    if lsop == "2":
        rows.pop(i)
        return True
    if lsop == "4":                                     # duplicate row
        rows.append(rows[i])
        return True
    col, val = _set_cell(rec)
    field = (column or {}).get(col) or next((f for f in old if f[:4] == col), col)
    rows[i] = {**old, field: val}
    return True


NAMING_LISTS = {prop_id(k): k for k in ("Cfvp", "Cdsp", "Clgl", "CIcl", "Pfvp")}      # rows that name a person
ROW_FIELD = {"stnm": "stage_name", "rati": "ratio"}                                     # column of a set → its name in "olvl"
ROW_BLANK = {"leve": "100", "perm": "false", "rrea": "1", "rnsp": "false", "stage_name": "", "ratio": "100", "cnst": "false"}


def list_operation(r):
    """(key, lsop, column, new value, old row) of a record of NAMING_LISTS, else None. Persons as uids, the rest as text."""
    m = re.search(r'"database_table_type" value="(\d+)"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                  r'<unsigned id="property" value="(\d+)"', r[:400])
    op = m and m.group(3) in NAMING_LISTS and re.search(r'id="lsop" value="(\d)"', r)
    if not op:
        return None
    key, op = (m.group(2), NAMING_LISTS[m.group(3)]), int(op.group(1))
    if op != 1:
        return key, op, None, None, None
    new, old = r.split('<record id="olvl">')
    uid = lambda t: (lambda q: q and (int(q) * MULT if int(q) < 2 ** 32 else int(q)))(
        (re.search(r'id="(?:Pers|stid)" value="(\d+)"', t) or [None, None])[1])
    column = int(re.search(r'<unsigned id="id" value="(\d+)"', new).group(1)).to_bytes(4, "big").decode("latin1")
    column = "person" if column in ("pers", "stid") else ROW_FIELD.get(column, column)
    value = uid(new) if column == "person" else re.search(r'id="value" value="([^"]*)"', new).group(1)
    row = {k: v for k, v in re.findall(r'<\w+ id="(\w+)" value="([^"]*)"', old) if k in ROW_BLANK}
    return key, op, column, value, {**row, "person": uid(old)}


def merged_lists(records, merge=True):
    """What the merge with the Empty Database makes of the lists: {key: rows}, [(key, column, value) of the sets that find no row].
    A person under his FM24 id counts as nobody when the merge looks for the row of the next set: the sets after him fail and
    the next row is written over his. merge=False: the lists as the editor shows them after the import. The game's save of England
    has exactly these rows (favourites and disliked, 2026-12-26: Henry)."""
    lists, failed = collections.defaultdict(list), []
    for r in records:
        o = 'id="lsop"' in r and list_operation(r)
        if not o:
            continue
        key, op, column, value, old = o
        if op == 3:
            lists[key] = []
        elif op == 0:
            lists[key].append({**ROW_BLANK, "person": None})
        elif op == 1:
            for row in lists[key]:
                if all((None if k == "person" and merge and row[k] and row[k] % MULT == 0 else row[k]) == v for k, v in old.items()):
                    row[column] = value
                    break
            else:
                failed.append((key, column, value))
    return lists, failed


def persons_last(out, stats):
    """The rows of NAMING_LISTS that name a person under his FM24 id: the person goes last, after a level no other such row of the
    list has (favourites) or the name (legends, icons), because of what the merge does with them (merged_lists). Levels
    move by a point or more only where they are equal; the order of the list stays."""
    rows, open_row = collections.defaultdict(list), {}
    for i, r in enumerate(out):
        o = 'id="lsop"' in r and list_operation(r)
        if o:
            key, op, column, value, _ = o
            if op == 0:
                open_row[key] = {"i": i, "sets": []}
                rows[key].append(open_row[key])
            elif op == 1 and key in open_row:
                open_row[key]["sets"].append((i, column, value))
            elif op != 1:
                open_row.pop(key, None)
    new, drop = {}, set()
    for key, group in rows.items():
        used = set()
        for row in group:
            sets = {c: (i, v) for i, c, v in row["sets"]}
            if not sets.get("person") or sets["person"][1] % MULT or len(sets) != len(row["sets"]):
                continue
            first, person = out[row["sets"][0][0]], out[sets["person"][0]]
            blank = first[first.index('<record id="olvl">'):]              # the row before any set
            if list_operation(first)[4]["person"] or list_operation(first)[4] != {**{k: ROW_BLANK[k] for k in list_operation(first)[4] if k != "person"}, "person": None}:
                stats["person lists: row not in the usual form, left"] += 1
                continue
            todo = {c: v for c, (_, v) in sets.items() if c != "person"}
            if key[1] in ("Clgl", "CIcl"):
                if not todo.get("stage_name"):
                    stats["legend / icon of an FM24 person without a name: left"] += 1
                    continue
                order = ["stage_name", *(c for c in todo if c != "stage_name")]
            else:
                level = min(int(todo.get("leve", 100)), 99)
                while level in used:
                    level -= 1
                used.add(level)
                if level != min(int(todo.get("leve", 100)), 99):
                    stats["person lists: equal level lowered to tell the rows apart"] += 1
                todo["leve"] = str(level)
                order = ["leve", *(c for c in todo if c != "leve")]
            records, now = [], blank
            for c in order:
                if c in sets:
                    r = out[sets[c][0]]
                    r = r[:r.index('<record id="olvl">')]
                else:
                    r = person[:person.index('<record id="olvl">')]
                    r = re.sub(r'<record id="value">.*?</record>', '<integer id="value" value="0"/>', r, flags=re.S)
                    r = re.sub(r'(<record id="new_value">\s*<unsigned id="id" value=")\d+', rf'\g<1>{prop_id(c)}', r)
                if c == "leve":
                    r = re.sub(r'(<integer id="value" value=")\d+', rf'\g<1>{todo[c]}', r)
                records.append(r + now)
                now = re.sub(rf'(id="{c}" value=")[^"]*', lambda m, v=todo[c]: m.group(1) + v, now, count=1)
            records.append(person[:person.index('<record id="olvl">')] + now)
            new[row["i"]] = [re.sub(r'(id="db_random_id" value=")\d+', lambda m: f"{m.group(1)}{new_record_id()}", r) for r in records]
            drop.update(i for i, _, _ in row["sets"])
            stats[f"person lists: FM24 person written last ({key[1]})"] += 1
    res = []
    for i, r in enumerate(out):
        if i not in drop:
            res.append(r)
        res += new.get(i, [])
    return res
