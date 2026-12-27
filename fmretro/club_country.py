"""
club_country.py
Country of a club, for the split of the source by country (split_fm_xml.py): the club decides which file its persons go to.

A row of a player's career is weak evidence: one wrong row took a whole squad to another country (Spartak Moscow to Spain by a 1988 season
in its first division, Mattersburg to Italy, Hapoel Petach-Tikva to England, 2026-12-27). The club's own record is asked first.
"""
from collections.abc import Mapping


def club_country(club: str, rosters: Mapping[str, str], own: Mapping[str, str | int], career: Mapping[str, str]) -> str | int | None:
    """The country's name (or the nation id, for a nation without a name) of the club, from the strongest source that knows it:
    the country's division lists (reference/<profile>/rosters), the club's own record (save_club_nations.json), a season of a player's
    career there (for the clubs the source creates, which have no record of their own to ask)."""
    return rosters.get(club) or own.get(club) or career.get(club)
