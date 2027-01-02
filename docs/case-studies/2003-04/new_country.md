# Generating a country (2003/04)

Step by step for a new country, as done for Spain and Brazil (Italy was the pilot). Run from the repository root,
PowerShell, with `$env:PYTHONIOENCODING = "utf-8"`; `FM_DB=2003` is the default. `<FM24 save>` = a new game on the
default FM24 database with every league loaded; `<FM23 save>` = the port's day-one save. Commands on the same line do
not depend on each other and can run in parallel.

## Before

| What | Where | Without it |
|---|---|---|
| Competition and nation ids, confirmed by `python -m retro2003.check_ids <country>`; in the editor only those it lists as "look" | `COMP_NATION` / `NNAT_NATION` in `fmretro/nations.py`; [ids_confirmed.md](ids_confirmed.md); candidates read from the data: [ids_to_confirm.md](ids_to_confirm.md) | the split cannot run |
| Club list per division (`fm24`, `target`, `dropped`, `names`...) | `reference/2003/rosters/<country>.json` | divisions are not reconciled and several readers stop |
| The nation's id, its reputation when it is to change | `reference/2003/nations/<country>.json` | the build stops |
| 2022/23 competition history exported from the editor | `reference/2003/comp_history/<country>_2022-23.xml` (Italy, Spain) | nothing: `retro2003.fm24_comp_history` (below) has the season too |

Rosters: the top divisions come from the saves' club lists, the ones below from the port's `Cdvi` records. A vacancy
is filled by a decision the json records in `_rule`, provisional until the user reviews it. Countries whose season is
the calendar year (Brazil) also need `"next_division": true`.

**Who plays in each division** (user, 2026-12-28; every new country). Two questions, with different sources:

1. **Who really played there in 2003/04** has a right answer: CM 03/04 first (`python -m retro2003.cm0304_divisions <country>`), the season's tables outside (rsssf.org) to confirm. These clubs go in first and win over the port.
2. **Who takes the places only FM24 has** is a choice; better data does not make one truer. The order makes it the same in every country:
   - main divisions: the clubs the FM19 original has there (its save's list: the XML names only those that moved), if they played the division below that season; then those relegated from it in the season before; then the best
     placed of the division below by the official points (a cup without a single table: the round reached, then the points of the group). The FM23 port's own choice gives way.
   - the last tracked division: the clubs the port puts there stay, played or not; the same order fills only what is left.

The other way round, **more clubs than FM24's places** (user, 2026-12-29; every country). FM24's format stays (France: 20 / 20 / 20 / 18 x 4 in the season, 18 / 20 / 18 / 14 x 4 in FM24): the lowest of the season's final table go one division down, and so on to the last
tracked one, where reserve teams give way first. The next season's promotions change nothing.
The FM19 original is no precedent: its Ligue 1 and Ligue 2 have 20 places, as the season had.

CM 03/04 does not help with question 2: below the lowest league it plays it has one group of clubs without a table, and its "last division" is not always the season before.
A division that FM24 splits in groups and the season did not: the zones the season itself used (Argentina: the relegation tables), not the squads' CA.
Countries already built stay as they are (Italy's Torino and Palermo follow the order).

**Clubs extinct in FM24** (2026-12-29; every new country): `silent_check` lists the clubs of the divisions FM24's installed database has as extinct and the file does not bring back; they go to `revived` in the rosters json. First look for the
same club under another id or name (Chievo → F.C. Clivense): it may have closed and opened again; both alive at once is the user's decision.

**A club id of CM 03/04 that is another club's in FM24** (Poland, 2026-12-31: 129564 is Stasiak Opoczno there and KSZO in the later games, whose KSZO is 1467): `cm_successor` in the rosters json, {CM id: FM24 id}. The CM 03/04 readers
translate the careers with it, each row once. Look for them when a club of `cm0304_divisions` has the name of another one in FM24.

**An old id that FM24 still has, with the past of the club** (Finland, 2027-01-01: FC Jazz, 810 in every older game, 33004788 in the season): `contract_successor`, not `cm_successor`, or the players added from CM 03/04 have their seasons at another club than their team-mates; and the pair goes to `same_clubs.json`, by which the favourites of the club are found too.

The competition history deletes read `output/2003/src/<country>_save_comp_history.json`, written by `python -m retro2003.fm24_comp_history <country>` after the split, from the installed FM24 database, for
every country (user, 2026-12-30). It takes every competition of the country in `COMP_NATION`, not only those the port edits; a competition missing there keeps its later champions.
`fmretro.fm21_club_history` writes the same file from an FM21-format save: not for a country of 2003/04.

The national team's results after 2003 are read the same way, for every country and before the layer:
`python -m retro2003.fm24_national_history <country>`.

The titles of the national teams (World Cup, Euros, youth) and the awards belong to no country: `python -m retro2003.international_all`
writes them, with the clubs' international competitions, to one file, `output/2003/fm24/international_all_fm24.xml`, imported ONCE for all
countries (a second delete of the same row fails). Its two halves: `retro2003.international`, `retro2003.international_clubs`.

## Build

`python -m retro2003.stale_data <country>` lists the steps below whose output is older than their data, in the order to run them; it only reads
dates, runs nothing and writes nothing. A date is a reason to look, not a proof: a file written again with the same content counts as new.
`--code` adds the scripts changed after their output (step 9).

0. Optional, squads completed from the [CM 03/04 database](../../formats/cm0304_database.md), once the country has been split:
   `python -m retro2003.cm0304_find <country>` proposes the players no person of the retro can be (`output/2003/fm24/<country>_cm0304_missing.csv`;
   the doubtful ones stay out; where they are many, a similar retro person who is another player of CM 03/04, by id or birth date + name, is
   proved to be someone else: Brazil, log 2026-12-24; leave out profiles with fewer than 20 attributes in all sources) → copy the rows wanted to `reference/2003/cm0304_players/<country>.csv` →
   `python -m retro2003.cm0304_reader <country>`, then from step 1 again
   (players taken off the list: delete them from `<country>_fm13.json`, `_fm08.json` and `_fm24_relations.json` too, or they come back)
   The missing young players are a step of every country, not an option: see "Extra step, every country: missing young players" below.
1. Once for all the countries: `python -m retro2003.fm19_save_reader`, then `python -m retro2003.fm24_nations` (nation of each club, nationality
   of each base person; without them a squad can go to the wrong country and players abroad to no file).
   `python -m fmretro.split_fm_xml <country>` (again whenever the rosters json, the CM 03/04 or young players or the splitter's rules change)
2. `python -m retro2003.fm19_match` (needs `fm19_save_persons.json`, step 1)
3. `python -m retro2003.fm19_lost_fields <country>` · `python -m retro2003.fm24_identity "<FM24 save>" <country>` ·
   `python -m retro2003.fm24_identity --fm23-names <country>` · `python -m retro2003.fm24_club_history <country>` ·
   `python -m retro2003.fm24_club_links <country>`, `python -m retro2003.fm24_club_records <country>`, `python -m retro2003.fm24_club_relations "<FM24 save.fm>" <country>` (in this order)
4. `python -m retro2003.fm23_save_reader <country>`
5. A new country first needs `python -m retro2003.fm24_club_relations --fm13 <country>` (the build stops without its json).
   `python -m retro2003.fm24_layer <country>` (first build: the readers below read it)
6. `python -m retro2003.fm23_history "<FM23 save>" <country>` · `python -m retro2003.fm08_names <country>` (FM 2008's name for the persons nobody names and who have no copy) · `python -m retro2003.fm13_db_reader <country>`
7. `python -m retro2003.fm24_save_relations "<FM24 save>" <country>`
   (both read the FM13 json)
   FM24 save = the one with every league loaded ('Todas as ligas', 47,226 clubs), not 'Ligas Jogaveis'
   · then `python -m retro2003.fm08_db_reader <country>` (FM 2008 install; reads the FM13 json) · `python -m retro2003.fm24_db_reader` (every country at once; after the first build) · `python -m retro2003.fm23_clubs` (every country at once: the favourite clubs of whom FM24's database lacks)
   · `python -m retro2003.fm24_club_relations --fm13 <country>` (careers of the persons in the club lists; after its first run with the save)
   · then `python -m retro2003.cm0304_history <country>` (careers of CM 03/04 for the players without a history; reads the two jsons before)
   Only with a `reference/2003/clubs/<country>.json` (stadiums, corrections): `python -m retro2003.cm0304_clubs <country>`
8. `python -m retro2003.fm24_layer <country>` (attribute repairs always; `--balance-players` adds the optional
   [player balancing](../../../extras/player_balancing/README.md))
9. When a reader (`fm13_db_reader`, `fm24_save_relations`, `fm08_db_reader`, `cm0304_history`, `fm24_db_reader`) changes, run it again for EVERY country before the next
   build: the layer reads its json and does not notice that it is old (Brazil, 2026-12-23).
10. Persons the FM13 rules leave out although FM13 has them (birth date some days or years off, two candidates): confirm each
   by full name + career (same club in the same season) and add the pair to `reference/2003/fm13_matches/<country>.csv`; then
   repeat `fm13_db_reader`, step 7 and step 8. The file's birth date stays for these persons. A row without an `fm13_id` refuses the pair: FM13
   has only another player of the same name (check "FM13 pair of another person").
11. When step 8 merges or drops persons, the FM13 data is stale and the PERSON CHECK is not 0: repeat
   `fm13_db_reader`, step 7 and step 8.

The user's own files: Italy with `--no-manual-edits --balance-players`, Spain and Brazil with `--balance-players`.

12. Pilot (Denmark, 2026-12-29): `python -m retro2003.pairs <country>` after the readers → `output/2003/fm24/<country>_pairs.md`: where one table of pairs and the readers' pairs differ. Look at the twins, the "id is another person's too"
   (port duplicates) and the ids only the table has. The build does not read it.

## Extra step, every country: retired numbers

`python -m retro2003.fm24_retired_numbers <country>` lists FM24's (reads only). Those of honorees active in 2003 or later, or retired after 2003/04, with a source →
`reference/2003/retired_numbers_<country>.json` (form of `retired_numbers_argentina.json`; clubs all of whose rows go also in `_whole_lists`), then build again.

## Extra step, every country: captains

The port empties captains for some clubs only. Research the 2003/04 captain (and vice) of the main clubs (the season articles of
Wikipedia in the country's language: squad table or infobox) → `reference/2003/captains_<country>.json` (form of
`captains_italy.json`: `_source`, then `"<club id>": {"captain": "...", "vice": "..."}`), then build again (step 8). A club
without a source stays empty (the game picks one). Done: Italy, England, Spain, Brazil, Argentina, Germany, France, Portugal, Sweden, Denmark, Greece, Scotland, Turkey, Russia, Norway, the Netherlands, Belgium, Poland, Mexico, Ukraine, Serbia, Finland, Japan, Israel (Israel 3, Hapoel Tel-Aviv, Beitar Jerusalem and Bnei Sakhnin; Japan 1, JEF United; Finland 1, HJK; Ukraine none and Poland none: no source found; Serbia 2, Partizan and Red Star; Mexico 1, Pumas; Belgium 18 clubs, the whole first division; the Netherlands 5, Norway 3, Russia 4, Turkey 4, Scotland 10, Denmark 1, Greece 3, Sweden 7, Portugal 3, Spain 8, Brazil 2, Argentina 2, Germany 10, France 10: the only ones with a source; lineups of finals also mark the captain).

## Extra step, every country: missing young players

High potentials of later versions whom no retro database has, many of them not yet professionals in 2003 (Smalling, Azpilicueta). After the
first build (step 5), before the final one:

1. `python -m retro2003.young_find <country>` (reads FM13: `python -m fmretro.readers.fm13` once) proposes them:
   - born 1981-07-02 to 1989-12-31, PA 140+ in FM13 only (user 2026-12-26: FM17 adds little); a negative PA counts as the middle of its draw;
   - CA = PA - the age's gap; club = the first one from 2003 on that FM24 has, loans not counted;
   - `output/2003/fm24/<country>_young_missing.csv` = proposed; `listed` names the country whose list has him already;
   - `<country>_young_doubtful.csv` = left out, with the person who may be him, or without attributes in FM13. Read it too: some are missing.
2. Check the club of 2003/04 in public sources, above all where `basis` gives a year after 2004; correct `club`, `club_name` and `basis`.
3. The user chooses; the rows go to `reference/2003/young_players/<country>.csv` (the first eight columns, and `nation` = his own when it is not the country's: Igor Armaș, Moldova; `young_reader` names those FM13 has under another). Nobody goes in two lists: not in
   `cm0304_players` too, nor in another country's.
4. `python -m retro2003.young_reader <country>`, then from step 1 of the build again.

Done: Italy 13, Spain 37, Brazil 97, England 15, Germany 13, France 25, Portugal 3, Sweden 1, Turkey 1, Russia 2, Norway none, Belgium 4, Poland 1, Mexico 26, Ukraine 9, Serbia 2, Finland none, Japan 1, Israel 6. The older lists also have players chosen by FM17's PA, whom the command does not propose.

## Permanent rule: errors become tests (user, 2026-12-26)

1. Every error found, by whom and in whatever way, becomes a check of `retro2003/silent_check.py` (or of the build, when the build
   can correct it), and the check runs on EVERY country's file, not only on the one where the error was seen. A rule of the code that was
   wrong also gets a small test in `tests/`, with the person of the case; `python -m unittest` runs them all.
2. No country is done before a save of the first day has been compared with the file:
   `python -m retro2003.silent_check <country> <imported file> --save "<save>"` and `python -m retro2003.merged_check "<save>" <country> <imported file>`.
   A file without failed changes in the editor is not proof: the merge and the game change values without a message.
3. The save must come from the file it is compared with: keep a copy of each file delivered for import.
4. Step 10 of the build is not optional: a country without its `fm13_matches` file has players without FM13's data (England: 187).

## Testing with the user

An import takes minutes and a merge many more: finish every check that needs no game first and collect the country's work.
Ask for all failed changes at once: Persons, Clubs, Competitions and Nations (user, 2027-01-01), each list filtered by number of failed changes ≥ 1, then each one's Changes tab.

## Check before the import

- PERSON CHECK (two lists) and CLUB CHECK: 0.
- A country built before: `python -m fmretro.compare_builds <previous build> output/2003/fm24/<country>_fm24_final.xml` lists only the
  properties of what was changed on purpose. Copy the previous build first: the build writes over it.
- Shared code changed for the new country: `python -m retro2003.baseline check` ONCE, at the end, with all the corrections together (user,
  2026-12-28), not after each one, and with no other build or reader running. It builds the finished countries aside and compares them with the
  last accepted build; when they differ and the data changed too, it tells the code's differences from the data's. Every difference of the code is
  explained or corrected; then `python -m retro2003.baseline save` makes the checked builds the new reference. Only data of the new country
  changed: no comparison. A country just finished: add it to `COUNTRIES` in `retro2003/baseline.py` and save it.
- "expected clubs per division": the sizes FM24's rules ask for.
- No person shared with another country's file; review lists in `output/2003/fm24/<country>_*.md`.

## Import

1. In the FM24 editor, import `output/2003/fm24/<country>_fm24_final.xml` over the **default** database.
2. Filter Persons, Clubs, Competitions and Nations by number of failed changes ≥ 1 (the last two too: user, 2027-01-01); causes seen so far are in [log.md](log.md).
3. Merge with the Empty Database, start a game with ONLY this country's merged database ticked (each has the Empty Database's deletes in it: a second one
   empties the base persons of the first; Denmark with Sweden's, 2026-12-29), save it on day one as `input/day_one/<country>.fm` and run
   `python -m retro2003.merged_check "<save>" <country>`.
4. Work through [ingame_checklist.md](ingame_checklist.md).

Before each delivery for import: `python -m retro2003.silent_check <country>` → `output/2003/fm24/<country>_silent_check.md`; after the
first save, the same with `--save` (the permanent rule above).
