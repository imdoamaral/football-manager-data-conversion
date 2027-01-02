# Leagues of each version of the 2003/04 database, and of Championship Manager 03/04

**Goal (user, 2026-12-27):** the FM24 version should have every country and league of the original Championship Manager 03/04,
one file per country. Ids still to confirm: [ids_to_confirm.md](ids_to_confirm.md).

Three things that are not the same:
- **playable league**: the author gives it rules, so a game can be started in it. Columns FM19 to FM23: number of divisions, from the authors' pages.
- **squads**: clubs with 16 players or more in the XML ("Squads"), counted 2026-12-27 by the last club the file gives each player. Clubs can have
  squads without a playable league (Slovakia, Chile, Belarus).
- **port**: the database converted to the next game by another author, who also added leagues. MadScientistFM made the FM19 original;
  shmevon / casualdevon made the versions for FM20 to FM23. "Most players from" is the version of the record that gives the player his last club.

Whether a league can be played in FM24 depends on FM24's own rules or on a rules file: not checked here for any country without a built file.

## The 35 countries of CM 03/04 that the FM23 port has playable

| Country | FM19 | FM20 | FM22 | FM23 | Squads FM19 | Squads FM23 | Most players from | File |
|---|---|---|---|---|---|---|---|---|
| Austria | – | – | 1 | 1 | 0 | 12 | FM21 |  |
| Belgium | – | 1 | 2 | 2 | 2 | 35 | FM20 | built |
| Croatia | – | 1 | 1 | 1 | 0 | 11 | FM20 |  |
| Czech Republic | – | – | 1 | 1 | 0 | 16 | FM21 |  |
| Denmark | 1 | 1 | 2 | 2 | 14 | 48 | FM23 | built |
| England | 2 | 4 | 6 | 6 | 44 | 185 | FM21 | built |
| Finland | – | – | 1 | 1 | 0 | 28 | FM21 | built |
| France | 2 | 3 | 3 | 3 | 38 | 87 | FM23 | built |
| Germany | 1 | 2 | 2 | 2 | 18 | 63 | FM22 | built |
| Greece | – | 1 | 1 | 1 | 1 | 40 | FM23 | built |
| Holland | – | 2 | 2 | 2 | 9 | 37 | FM20 | built |
| Hungary | – | – | 1 | 1 | 0 | 12 | FM21 |  |
| Israel | – | – | 1 | 1 | 0 | 30 | FM23 | built |
| Italy | 2 | 2 | 3 | 3 | 40 | 100 | FM19 | built |
| Norway | – | 1 | 2 | 2 | 0 | 33 | FM20 | built |
| Poland | – | – | 1 | 1 | 0 | 35 | FM21 | built |
| Portugal | – | 1 | 2 | 2 | 3 | 57 | FM23 | built |
| Republic of Ireland | – | – | 1 | 1 | 0 | 10 | FM21 |  |
| Russia | – | 1 | 1 | 1 | 2 | 38 | FM22 | built |
| Scotland | 1 | 2 | 3 | 3 | 12 | 42 | FM19 | built |
| Serbia | – | 1 | 1 | 1 | 0 | 27 | FM23 | built |
| Spain | 1 | 2 | 3 | 3 | 20 | 122 | FM21 | built |
| Sweden | – | 1 | 2 | 2 | 0 | 66 | FM23 | built |
| Switzerland | – | 1 | 1 | 1 | 2 | 10 | FM20 |  |
| Turkey | – | 1 | 1 | 1 | 3 | 38 | FM19 | built |
| Ukraine | – | 1 | 1 | 1 | 2 | 29 | FM23 | built |
| Argentina | 1 | 1 | 2 | 2 | 24 | 65 | FM21 | built |
| Australia | – | – | 1 | 1 | 0 | 13 | FM21 |  |
| Brazil | – | 2 | 2 | 2 | 7 | 48 | FM20 | built |
| China PR | – | 1 | 1 | 1 | 0 | 18 | FM20 |  |
| Colombia | – | – | 1 | 1 | 0 | 20 | FM21 |  |
| Japan | – | 2 | 2 | 2 | 0 | 28 | FM20 | built |
| Mexico | – | 1 | 1 | 2 | 0 | 36 | FM22 | built |
| South Africa | – | – | 1 | 1 | 0 | 16 | FM21 |  |
| South Korea | – | 1 | 1 | 1 | 0 | 11 | FM20 |  |

FM23: 63 leagues in all, FM22: 62 (Mexico had one), FM20: 38 (the USA counted), as their authors state. FM19: 8 countries, 11 leagues.
FM19 has squads below its playable divisions too (Italy's Serie C, England's lower divisions).

## The 8 countries of CM 03/04 the port does not have playable

| Country | Squads in the FM23 port | Squads in the CM 03/04 database |
|---|---|---|
| Northern Ireland | 16 | 54 |
| Slovakia | 12 | 30 |
| Hong Kong (China PR) | 0 | 34 |
| India | 0 | 23 |
| Indonesia | 0 | 31 |
| Malaysia | 0 | 19 |
| Singapore | 0 | 13 |
| Thailand | 0 | 13 |

CM 03/04's own database (`fmretro/readers/cm0304.py`) has players for all of them, under the club ids later games use. The count takes
every club of the country, whatever its division.

## Playable in a port, not in CM 03/04

| Country | FM19 | FM20 | FM22 | FM23 | Squads FM19 | Squads FM23 | Most players from | File |
|---|---|---|---|---|---|---|---|---|
| Bulgaria | – | – | 1 | 1 | 0 | 16 | FM21 |  |
| Egypt | – | – | 1 | 1 | 0 | 14 | FM20 |  |
| Romania | – | – | 1 | 1 | 0 | 16 | FM21 |  |
| United States | – | 1 | – | – | 0 | 35 | FM21 |  |
| Uruguay | – | – | 1 | 1 | 0 | 18 | FM21 |  |

## Known problems, from the authors' pages
- USA: the leagues do not work and the newer clubs have no players (FM22, FM23). CM 03/04 did not have MLS either (GameSpot: licensing).
- Australia, Egypt and Japan need a companion rules file (FM22, FM23). Japan: the port has no division record for any Japanese club, its rules file placed them; FM24 offers J1, J2 and J3 by itself (user's print, 2027-01-01) and the file writes the divisions.
- Argentina (FM23), Serbia and Poland (FM22, FM23): no fixtures in the first season, right from the second one on.

## Sources (read 2026-12-27) and what is missing
- FM19: [FM Scout](https://www.fmscout.com/a-season-2003-04-relive-history-fm19.html)
- FM20 1.2: [Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=1984059162)
- FM22: [Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=2685239902), [FM Scout](https://www.fmscout.com/a-championship-manager-2003-2004-database-fm22.html)
- FM23: [Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=2901881498)
- FM21: **list not confirmed**, [its page](https://steamcommunity.com/sharedfiles/filedetails/?id=2445570653) refused the reading. Search summaries only: 39 leagues of 27 nations
  first; the April 2021 update added Austria, Italy's Serie C, England's Conference National, Australia and Poland, and lists Egypt, Israel and Finland.
- CM 03/04: 43 countries ([Wikipedia](https://en.wikipedia.org/wiki/Championship_Manager:_Season_03/04), [GameSpot](https://www.gamespot.com/reviews/championship-manager-season-03-04-review/1900-6090044/)); the names come from
  [Fandom](https://football.fandom.com/wiki/Championship_Manager:_Season_03/04), seen in a search summary only (the page refused the reading), which says 42 leagues in one place and
  lists 43. The number of divisions per country was not found (92 to "over 100" in all): to be read in the game.
