"""
refused_edits.py
Edits of the port that the FM24 editor refuses and that ask for nothing FM24 lacks (Belgium's first import, user's prints of 2026-12-31):

  - a kit edit that gives a cell the colour its own old row already has: the row is FM23's, FM24's is another (La Louvière 169, home kit, part 5).
  - the delete of a supporters' objective (CAmb): the row is FM23's. Sint-Truidense (278) had two of them, each deleted twice (objectives that
    name Japan); FM24 has three others in their place, so the delete finds nothing and they are gone already. Adding and editing rows works
    (Beveren 539089, Sutton 630: no failed change).
"""
import collections
import re
import typing

from retro2003.layer.clubs import kit_row, kit_value
from retro2003.layer.colours import KITS
from retro2003.layer.records import PROP_RE, fourcc, prop_id

OBJECTIVES = prop_id("CAmb")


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
