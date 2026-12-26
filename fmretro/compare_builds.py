"""
compare_builds.py
Two builds of a file compared record by record, counted by table and property. The values of db_random_id and the line
ends are ignored; everything else counts, the order too (the last record wins, a person is created before a list names
him).

    python -m fmretro.compare_builds <old.xml> <new.xml> [--examples N]     (default: 3 records shown per property)
    -> exit code 0: same records in the same order; 1: something differs; 2: a file cannot be compared

After a refactoring the result must be 0. After a change of a rule only the properties of that rule may be listed.
"""
import collections
import hashlib
import re
import sys

START, END = b"\t\t<record>\n", b"\n\t\t</record>\n"
RANDOM_ID = re.compile(rb'(id="db_random_id" value=")-?\d+')
TABLE = re.compile(rb'id="database_table_type" value="(\d+)"')
UID = re.compile(rb'id="db_unique_id" value="(\d+)"')
PROPERTY = re.compile(rb'id="property" value="(\d+)"')
ADDR = int.from_bytes(b"ADDR", "big")

# digest: of the record without its random id; group: (table, property); entity: (table, uid); at: (start, end) in the file
Record = collections.namedtuple("Record", "digest group entity at")


def load(path):
    with open(path, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def describe(text, at):
    table, uid, prop = (p.search(text) for p in (TABLE, UID, PROPERTY))
    table, prop = int(table[1]) if table else None, int(prop[1]) if prop else None
    if prop == ADDR:                                    # the outer uid is the same in every creation: the nested one
        uid = collections.deque(UID.finditer(text), 1)[-1]
    digest = hashlib.blake2b(RANDOM_ID.sub(rb"\1", text), digest_size=16).digest()
    return Record(digest, (table, prop), (table, int(uid[1]) if uid else None), at)


def parse(data, path):
    """(records, digest of the text outside them: header and footer)."""
    records, outside, i = [], hashlib.blake2b(), 0
    while (s := data.find(START, i)) >= 0:
        e = data.find(END, s)
        if e < 0:
            raise ValueError(f"{path}: the record at byte {s} has no end, expected {END!r}")
        outside.update(data[i:s])
        i = e + len(END)
        records.append(describe(data[s:i], (s, i)))
    if not records:
        raise ValueError(f"{path}: no record found, expected lines {START!r}")
    outside.update(data[i:])
    return records, outside.digest()


def split_common(records, other):
    """(records the other file has too, records it lacks), repeated records counted."""
    left = collections.Counter(r.digest for r in other)
    common, only = [], []
    for r in records:
        (common if left[r.digest] > 0 else only).append(r)
        left[r.digest] -= 1
    return common, only


def moved_entities(old, new):
    """Entities whose own records come in another order."""
    orders = []
    for records in (old, new):
        order = collections.defaultdict(list)
        for r in records:
            order[r.entity].append(r.digest)
        orders.append(order)
    return [e for e, digests in orders[0].items() if digests != orders[1][e]]


def label(group):
    table, prop = group
    name = "?" if prop is None else prop.to_bytes(4, "big").decode("latin1")
    return f"table {table} {name if name.isprintable() else prop}"


def show(sign, data, records, limit):
    for r in records[:limit]:
        text = RANDOM_ID.sub(rb"\1", data[slice(*r.at)]).decode("utf-8")
        lines = [x.strip() for x in text.splitlines()[1:-1] if "db_random_id" not in x]
        print(f"    {sign} " + " ".join(lines))


def compare(old_path, new_path, examples=3):
    """Print the differences; True when there is none."""
    old_data, new_data = load(old_path), load(new_path)
    (old, old_outside), (new, new_outside) = parse(old_data, old_path), parse(new_data, new_path)
    print(f"{len(old):,} records -> {len(new):,}" + (", the files are identical" if old_data == new_data else ""))
    old_common, removed = split_common(old, new)
    new_common, added = split_common(new, old)
    by_group = collections.defaultdict(lambda: ([], []))
    for side, records in enumerate((removed, added)):
        for r in records:
            by_group[r.group][side].append(r)
    for group in sorted(by_group, key=label):
        gone, came = by_group[group]
        print(f"  {label(group)}: {len(gone):,} removed, {len(came):,} added")
        show("-", old_data, gone, examples)
        show("+", new_data, came, examples)
    same_order = [r.digest for r in old_common] == [r.digest for r in new_common]
    if not same_order:
        moved = moved_entities(old_common, new_common)
        print(f"  the records in both files come in another order; {len(moved):,} entities have their own records in another "
              f"order {moved[:examples]}")
    if old_outside != new_outside:
        print("  the header or the footer differs")
    same = not removed and not added and same_order and old_outside == new_outside
    print("same records, same order" if same else f"{len(removed):,} removed, {len(added):,} added")
    return same


def main():
    args, examples = sys.argv[1:], 3
    if "--examples" in args:
        i = args.index("--examples")
        examples = int(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    try:
        same = compare(*args, examples)
    except (OSError, ValueError) as error:
        print(error)
        sys.exit(2)
    sys.exit(not same)


if __name__ == "__main__":
    main()
