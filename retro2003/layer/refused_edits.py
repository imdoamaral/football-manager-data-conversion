"""
refused_edits.py
Edits of the port that the FM24 editor refuses and that ask for nothing FM24 lacks (Belgium's first import, user's prints of 2026-12-31):

  - a kit edit that gives a cell the colour its own old row already has: the row is FM23's, FM24's is another (La Louvière 169, home kit, part 5).
  - the delete of a supporters' objective (CAmb): the row is FM23's. Sint-Truidense (278) had two of them, each deleted twice (objectives that
    name Japan); FM24 has three others in their place, so the delete finds nothing and they are gone already. Adding and editing rows works
    (Beveren 539089, Sutton 630: no failed change).
  - a row delete of "days in club / nation" before the list's own clear (Peeters, England; Denys Boiko, Ukraine, 2027-01-01): the only two of
    the twenty countries, both refused. The clear does it all.
  - the two changes of the balance of Metalurh Donetsk (130869, Ukraine's first import, 2027-01-01). Cause not found: two balances while the club is
    still extinct passed in Russia (130495, 130514) and Mexico (5666371). Tried for this club alone: one change, with the last value, at the end.
"""
import collections
import re
import typing

from retro2003.layer.clubs import kit_row, kit_value
from retro2003.layer.colours import KITS
from retro2003.layer.records import PROP_RE, UID_RE, fourcc, prop_id

OBJECTIVES, DAYS, BALANCE = (prop_id(k) for k in ("CAmb", "Pdcn", "Ccba"))
ONE_BALANCE = {130869}          # Metalurh Donetsk
ODVL = re.compile(r'<integer id="odvl" value="-?\d+"/>')
LSOP = re.compile(r'id="lsop" value="(\d)"')


def refused_edit(record: str) -> str | None:
    """What makes the edit a refused one, None for any other record."""
    prop = PROP_RE.search(record[:400])
    if not prop or '<record id="olvl">' not in record:
        return None
    if prop.group(1) == OBJECTIVES and 'id="lsop" value="2"' in record:
        return "delete of a supporters' objective FM24 lacks"
    if prop.group(1) not in KITS or 'id="lsop" value="1"' not in record:
        return None
    head = record.split('<record id="olvl">', 1)[0]
    column = re.search(r'<record id="new_value">\s*<unsigned id="id" value="(\d+)"', head)
    if not column or '<null id="value"/>' in head:
        return None
    name, row = fourcc(column.group(1)), kit_row(record)
    return "kit edit that changes nothing" if name in row and kit_value(name, head) == row[name] else None


def day_deletes_before_clear(records: typing.Sequence[str]) -> set[int]:
    """The positions of the row deletes of "days in club / nation" that a later clear of the person's list makes useless."""
    rows = [(n, int(UID_RE.search(r)[1]), LSOP.search(r)[1]) for n, r in enumerate(records) if f'property" value="{DAYS}"' in r[:400]]
    clear = {u: n for n, u, op in rows if op == "3"}
    return {n for n, u, op in rows if op == "2" and n < clear.get(u, -1)}


def in_an_order_the_editor_takes(out: list[str], stats: collections.Counter) -> list[str]:
    """Without the day deletes, and with the balances of ONE_BALANCE as one, behind the marks of extinct and the reputations."""
    drop, late = day_deletes_before_clear(out), []
    stats["dropped: day in club / nation deleted before the list's clear"] += len(drop)
    balances = collections.defaultdict(list)
    for n, r in enumerate(out):
        if f'property" value="{BALANCE}"' in r[:400] and int(UID_RE.search(r)[1]) & 0xFFFFFFFF in ONE_BALANCE:
            balances[int(UID_RE.search(r)[1])].append(n)
    for rows in balances.values():
        drop |= set(rows)
        late.append(ODVL.sub(ODVL.search(out[rows[0]])[0], out[rows[-1]]))
        stats["balance the editor refused: one record, at the end"] += 1
    return [r for n, r in enumerate(out) if n not in drop] + late


def without_refused(out: typing.Iterable[str], stats: collections.Counter) -> list[str]:
    """After rebuild_kits: there an edit that changes nothing still tells a row of the kit."""
    res = []
    for r in out:
        why = refused_edit(r)
        if why:
            stats[f"dropped: {why}"] += 1
        else:
            res.append(r)
    return res
