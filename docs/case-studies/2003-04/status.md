# Status: 2003/04

Current state and open items of the 2003/04 work. Dated findings and decisions go to the end of [log.md](log.md).
Keep this page short: update the state, move finished items to the log. Steps of a country: [new_country.md](new_country.md).

**Countries built:** Italy (pilot), Spain, Brazil, England, Argentina, Germany, France, Portugal, Sweden, Denmark, Greece, Scotland, Turkey, Russia, Norway, the Netherlands, Belgium, Poland, Mexico, Ukraine, Serbia, Finland, Japan, Israel (below). `python -m retro2003.fm24_layer <country>` →
`output/2003/fm24/<country>_fm24_final.xml`.

**Italy: imported, merged, day-one save compared with the file (user, 2026-12-26; only Serie A and B loaded).** Kept as
`output/2003/fm24/italy_fm24_imported_2026-12-26.xml`. Corrected after it, for a next import (file removed 2026-12-28, replaced by `italy_fm24_delivered_2026-12-27.xml`; it had 447,229
records; when: the user's choice): three players who are not in the game (no birth date), 97 career rows without a club, Gaetano Calvaresi's
career and contracts. Not seen yet: a print of the Persons tab.

**Spain, Brazil: ready, not imported yet** (files of 2026-12-26, removed 2026-12-28; the last ones: `spain_fm24_delivered_2026-12-27_v4.xml`, `brazil_fm24_delivered_2026-12-27.xml`; 386,664 and 226,607 records); person and club checks 0, no list
row lost, no position the editor would change, no person in two files. Italy is built with `--no-manual-edits --balance-players`, the others with
`--balance-players`. Known leftovers: clubs without a goalkeeper (Italy 22, Spain 14, Brazil 5; the larger squads: Paternò, Ituano, Santo André,
Granada), high PA with few attributes (Italy 7, Spain 18, Brazil 63), Álex Monserrat at two clubs (Calahorra, Villajoyosa; no source for the
right one), a favourite person of Elpys José Espinal (Italy) whom the file deletes. Diego / Diogo Barcelos and the Flaño brothers are two persons each.

**Careers corrected after every delivered file (2026-12-29; `layer/installed_careers.py`, end of the log):** FM24's own career no longer shows for players
left without one (Fernandinho), and FM 2008 completes short careers (Alex Mineiro). In effect from the next build of each country; the row that keeps FM24's
career out is still to be seen in the game.

**Denmark: closed; a new XML is PENDING (user, 2026-12-29).** Imported and merged with `denmark_fm24_delivered_2026-12-29.xml` (147,168 records), day-one save compared: 0 differences in positions, fields, nationalities and lists. Corrected after it, in the build but in no file for the
user yet: the careers of 72 players (seasons in a wrong year, seasons at two ids of one club, seasons that were lost; log, end) and the five refused changes. When the user asks: build, `silent_check`, import, merge, day-one save. OPEN: 9 players whose years only one source
contradicts (list: `silent_check`, "by one source, to look at"); Tengbjerg's failed change (926082).

**OPEN, careers of the finished countries:** the new checks find seasons in another year by two sources for 102 players (433 seasons; England 30, Italy 20, Brazil 17, Spain 12) and 48 with one season at two clubs (England 22). Nothing changed there: they keep the old steps until the user decides
whether they take the criterion of trust, each with its next import.

**OPEN, one person twice by a country's list, 2027-01-02:** Christian Landu Tubi, Belgium, club 250: the added 539168 and the port's 2870524669594336705, CA 95 both, born 13 days apart. Sasa Antic, Serbia (132608 / 2424602829794885583), same CA, are two persons: two ids in CM 03/04, FM 2008 and FM13 (132608, 132568), another foot, height and career. Found by the check of namesakes (`silent_check.added_namesakes`); the other pairs it names in Brazil, Italy, Spain, Sweden and Serbia are two persons each, by name or age.

**OPEN, players with a CA and no PA (or the reverse), 2027-01-01:** 130 created players in fifteen finished countries (Italy 60, England 23, Scotland 12, Germany 11; log, end); the game draws the other value. `silent_check` lists them; `fields.MISSING_ABILITY` corrects one by one, as for Japan.

**OPEN, loans that end before the game starts, 2027-01-01** (`silent_check`): Sweden 4 (Mattiasson, Wallinder, Redo, Vilahamn), Serbia 1 (Marko Jovanović), Mexico 1 (Juan Pablo Santiago). FM13 has Mattiasson, Vilahamn, Jovanović and Santiago at the loan's club in 2003. To correct (`port.LOANS_A_YEAR_LATER`) if the user wants, in each country's next build.

**OPEN, players the port has without a creation record, 2027-01-01:** the build drops them (`identity.persons_without_creation`). Most are second copies, but 78 in eighteen finished countries have nobody of the same name, or birth date and club, in the file, as Choi and Morishima in Japan: Italy 17, England 8, Greece 7 (`silent_check`, "player of the source dropped"; log, end). To be read one by one.

**LATER, a batch of two countries (user, 2026-12-29):** two small countries in ONE XML, so one import, one merge and one day-one save for both. Only after two countries in a row are clean: no new kind of error and no change of shared code, up to
their day-one saves. Denmark does not count. Not tried yet; also a rehearsal for the single file of the end of the project.

**OPEN, several countries in one game:** the merged databases cannot be used together (each repeats the Empty Database's deletes). The countries have to be joined BEFORE one single merge; for the single file of the end of the project.
Known leftovers: Peter Sørensen (PA 140, 16 attributes), David Sall's left foot of 322 (the port's; not repaired, as Ince's), two clubs called FC Nordjylland (the port brings the extinct one back).

**Corrected in the code (2026-12-30), in each country's next build: nationality of players in the files of Portugal (20), Argentina (36), England (2) and France (1)**, all imported already: created again without their nation, and the merge gives another (Quesnel is Portuguese). Cause corrected in the readers
(log, 2026-12-29); each country needs its readers and its build again, then a new import. Portugal and England wait for a new split anyway.

**Careers by one criterion of trust: adopted for Denmark (user, 2026-12-29) and Greece, Scotland and Turkey (user, 2026-12-30), Russia, Norway, the Netherlands, Belgium and Poland (user, 2026-12-31), Mexico, Ukraine, Serbia, Finland and Japan (user, 2027-01-01), Israel (user, 2027-01-02); the other countries stay as they are.** `layer/career_trust.py`, chosen by `one_career.PILOT`; the rule in [merge_rules.md](merge_rules.md), the numbers at the end of
the log. The version with the years corrected is right in Greece's day-one save (1,017 careers of 1,017); Denmark's import is pending.
**Table of pairs** (`retro2003/pairs.py`): built for Denmark and only compared; the build takes the readers' pairs, with the 15 of the table it lacked confirmed in `fm13_matches/denmark.csv`. OPEN: whether it takes their place.

**England: confirmed in the game (user, 2026-12-26).** Imported file: 638,331 records, no failed change in the editor, merged, day-one save
compared with the file (log, end). Kept as `output/2003/fm24/england_fm24_imported_2026-12-26.xml`. Corrected after it, for a next import
only (file removed 2026-12-28, replaced by `england_fm24_delivered_2026-12-28.xml`; it had 659,164 records; when: the user's choice): Mário Jardel, twice at Bolton; the positions of 194
players and Robert Pirès; the empty careers of 354 players; the careers that start late. Known leftovers: Doung Thach (PA 140, 3 attributes), Hereford (82070144) with 17 players,
Worthing without a goalkeeper, one favourite person who may be blank, Tom Williamson's PA (61 in the file, 129 in the game,
cause not found), Benoît Cheyrou (no club there; France's file has him at Lille). The null and void 2020/21 seasons: written in the wrong column (`cnod`, now `cdnf`), right in the next build (2026-12-30).

**Argentina: done by the permanent rule (day-one save against the file, 2026-12-28; log, end)** (`argentina_fm24_delivered_2026-12-28.xml`, 244,759 records; `_final` is the same file; person and club
checks 0): declaration, personality, FM19's moves, history of 6 clubs. Failures, exactly the expected ones: Gimnasia 3, Lanús 2, Tigre 1 (retired numbers), 3 persons.
First import (user, 2026-12-28), not merged: kept as `argentina_fm24_imported_2026-12-28.xml` (244,272 records), with the 19 young players and 27 of CM 03/04. Failed changes: 17 clubs (history or retired numbers), 3 persons, none serious (log, end). Left there: one later season in the history of 6 clubs. 28 / 19 + 18 / 17 / 36 clubs; every club of the first two divisions has a squad, the 53 clubs with fewer
than 18 players are all of the third level. Captains: Boca and Independiente only. Next import: FM24's favourite / disliked clubs (below).

**Germany: done by the permanent rule (imported, merged, day-one save against the file; user, 2026-12-28; log, end).** Imported file kept as `germany_fm24_imported_2026-12-28.xml` (260,359 records). For a next import only:
`germany_fm24_delivered_2026-12-28.xml` (260,349 records), without the failed changes of four persons. Divisions accepted by the user. Known leftovers: 83 clubs with fewer than 18 players, all of the
Regionalliga level, 18 of them without a goalkeeper; 64 players with a high PA and few attributes.

**France: done by the permanent rule (imported, merged, day-one save against the file; user, 2026-12-29; log, end)** (imported file: `france_fm24_delivered_2026-12-29.xml`, 366,835 records; `_final`, 367,024, has the corrections for a next import). Divisions accepted by the user (18 / 20 / 18 / 14 x 4; the season had 20 / 20 / 20 / 18 x 4, so Le Mans
and Montpellier start in the Ligue 2, eight clubs in all one division down). With the 25 young players and 17 of CM 03/04 the user chose. Known leftovers: 28 clubs of the
National 2 with fewer than 18 players, Saint-Priest without a goalkeeper, three players with a high PA and few attributes (Cyprien, Loko, Sorin), Rudy Carlier's PA of 185, the port's.

**Portugal: imported, merged, day-one save against the file (user, 2026-12-29; log, end)** (imported file: `portugal_fm24_delivered_2026-12-29.xml`, 214,692 records; the corrections and 85 players more are in the code and the reference data. Build it again before the next import: `_final` and `_next_2026-12-29` are older than the career rules of 1a3a1e4).
The next import is still to be confirmed in the game. Divisions accepted by the user (18 / 18 / 10 + 10 / 14 x 4; rule in the rosters json). The six ids of the Liga 3 and the Campeonato de Portugal are confirmed (user, 2026-12-29). Known leftovers: 54 of the 56
clubs of the Campeonato de Portugal with fewer than 18 players, many without a goalkeeper (the port has squads for the Liga 3 upwards only); Kleyr and Vlademir Giordani, high PA with 14 attributes; retired numbers without a source left as FM24
has them (Porto 2, Benfica 10, Sporting 9, Salgueiros 12, Alverca 99); captains of three clubs only.

**Sweden: imported, merged, day-one save against the file (user, 2026-12-29; log, end)** (imported file: `sweden_fm24_delivered_2026-12-29.xml`; one correction more, Apelstav's, is in the code and in the next build).
Divisions approved by the user (`rosters/sweden.json`, 16 / 16 / 16 + 16 / 14 x 6). Known leftovers: 82 clubs of the Division 2 with fewer than 18 players (30 with none), 42 without a goalkeeper; Danijel Milovanovic without a club history.
23 persons at Swedish clubs are still in files split before (Spain 10, Brazil 9, England 3, Portugal 1): split those countries again before their next import, or they are in two files.

**Greece: imported, merged, day-one save against the file (user, 2026-12-30; log, end); Denmark's new XML stays pending.** Imported file: `greece_fm24_career_trust_2026-12-30.xml`; `_final` has one correction more (Panathinaikos as
rival of AEK, Olympiacos and PAOK; Alexandropoulos' club). Leftovers: 70 clubs of the C Division have fewer than 18 players, 24 clubs no goalkeeper. England's next build gives Bury two players back (Barrass, Kazim-Richards).

**Champions after 2003/04 out in every country (user, 2026-12-30), in the code and the data, in Greece's XML only:** about 600 rows more in the ten built files, each in its next build (log, end). Greece's import had no failed change in the competitions, and its day-one save has none of those champions.

**Order of countries** (user, 2026-12-25): by persons at a club of the country's divisions, descending (France, Germany,
Argentina, Portugal...). No size cutoff: every country with an active league in the 2003/04 database gets its own file; the
others go to "rest of the world" (user, 2026-12-25).
**Scotland: imported, merged, day-one save against the file (user, 2026-12-30; log, end).** Imported file: `scotland_fm24_delivered_2026-12-30.xml` (160,658 records); `_final` (160,744) has the corrections of the refused changes, for a next
import only: the titles of Lambert, Dodds, Larsson and Bollan, Gretna's away kit, the Challenge Cup of 2020 and 2021. Leftovers: Raith Rovers with 16 players, Linlithgow Rose and Bonnyrigg Rose without a goalkeeper, practically no squads in the Lowland and
Highland Leagues, Scott Booth (PA 140, 9 attributes).

**Turkey: built, imported, day-one save compared (2026-12-30; log, end).** Imported: `turkey_fm24_delivered_2026-12-30_v2.xml` (151,073 records; 150 players of CM 03/04, Cenk Gönen and the criterion of trust added, user, 2026-12-30). The next import, `turkey_fm24_next_import_2026-12-30.xml` (150,930),
repairs Ankaraspor's kits and leaves out title deletes the merge makes needless; no need to import again for them. Open: one failed change of Yozgatspor (130372), cause not found. Provisional until the user's review: the divisions (`rosters/turkey.json`; Erzurumspor and Gümüşhanespor, in the 1. League without a squad). Leftovers: 98 clubs with fewer than 18 players (the port has squads for 38 only),
42 clubs with some players and no goalkeeper, three players with a high PA and few attributes (Róbson da Silva Ourique 160 / 5, Stephen Baidoo 140 / 11, Tamer Tuna 150 / 7), captains of 4 clubs.

**Russia: imported, day-one save compared (user, 2026-12-31; log, end).** Imported: `russia_fm24_delivered_2026-12-31_v2.xml` (138,356 records, `--balance-players`; 14 players of CM 03/04, Parshivlyuk, Bezotosnyi and the criterion of trust added, user, 2026-12-31; the first file, 130,808, is kept), person and club checks 0. The next import, `russia_fm24_next_import_2026-12-31.xml`, has the colours of Uralan and Lokomotiv Chita right; no need to import again for them.
Open: Andrey Alenichev (2014648, Pskov, CA 70), added from CM 03/04, is not in the game, cause not found; the balance of Sibir (58001661), refused, a defunct club of no division. Provisional until the user's review: the divisions (`rosters/russia.json`, 16 / 18 / 10 + 10 / 14 + 18 + 18 + 9; the
season had 16 / 22 / 91). Five young players left out, their club of 2003/04 not confirmed (Makeev, Dyadyun, Pomazan, Pesjakov, Yusupov). Leftovers: 75 clubs with fewer than 18 players, all of the third and fourth levels (the port has squads for 38 only), 13 with some players and no
goalkeeper; 6 players with a high PA and few attributes (Terekhin 140 / 0, Sonin 140 / 6, Smetanin 140 / 8, Carlos Castro 144 / 16, Levytskyi 140 / 16, Maxymov 160 / 19); 6 without a contract, whom CM 03/04 has at a club (no end of contract in any source: left free); captains of 4 clubs.
36 persons at Russian clubs are still in files split before (Brazil 23, Argentina 5, Spain 4, Italy 2, Turkey 1): split those countries again before their next import, or they are in two files.

**Norway: imported, day-one save compared (user, 2026-12-31; log, end).** Imported: `norway_fm24_delivered_2026-12-31.xml` (127,362 records, `--balance-players`), person and club checks 0. One failed change, Semb's (national coach), corrected in `norway_fm24_next_import_2026-12-31.xml`; no need to import again for it.
**Waiting for a build (user, 2026-12-31: 'aplique as duas mas nao gere agora'):** 53 players of CM 03/04 (`cm0304_players/norway.csv`) and the criterion of trust (`one_career.PILOT`) are in the code and the data, in no XML yet; `norway_fm24_next_import_2026-12-31.xml` has neither.
Before the import: every step `python -m retro2003.stale_data norway` lists (the split and the readers too, for the new players), `silent_check`, `merged_check` after it; until then `baseline check` shows Norway's careers as a difference. Provisional until the user's review: the divisions (`rosters/norway.json`, 16 / 16 / 14 + 14 / 14 x 6; the season had 14 / 16 / 14 x 4 and 24 groups). Leftovers: 112 clubs with fewer than 18 players, most of the third and
fourth levels, 32 with some players and no goalkeeper; Peter Sørensen (PA 140, 16 attributes), Ørjan Berg (155 / 5), Øyvind Bolthof (145 / 17); Kai Birger Myrvold without a contract; captains of 3 clubs.
45 persons at Norwegian clubs are still in files split before (Sweden 30, Denmark 5, Scotland 3, Spain 3, Brazil, England, France and Germany 1 each): split those countries again before their next import, or they are in two files.

**The Netherlands: imported, day-one save compared (user, 2026-12-31; log, end).** Imported: `netherlands_fm24_delivered_2026-12-31_v2.xml` (139,257 records, `--balance-players`; 27 players of CM 03/04 and the criterion of trust), person and club checks 0. One failed change, Kofi Mensah's (a blank second nation),
corrected with Ibrahimović's favourite clubs (Milan, Malmö) in `netherlands_fm24_next_import_2026-12-31.xml` (139,265). Not in the game: Davy Zafarin (CA 100+, club 130835), Dennis van Wijk, Danny Muller, Pavel Mikhalevitch, all at a club outside the divisions or nearly alone at theirs.
Divisions approved by the user (2026-12-31; `rosters/netherlands.json`, 18 / 20 / 18 / 18 + 18; the season had 18 / 19 / 14 x 6). The user's choice, in no file yet: 6 young players (clubs of 2003/04 not checked).
Leftovers: 56 clubs with fewer than 18 players, 54 of them amateur (Almere 10, Helmond Sport 16); 17 players with a high PA and few attributes (Petrović 170 / 8, Reneerkens 165 / 6, Thijssen 160 / 0); Yurtcan Kayis (FC Emmen) with the end of his contract
emptied by the port; a club history row after 2003 of Collinet (2009) and Smeekes (2020); careers that two sources contradict (`silent_check`); captains of 5 clubs. No person at a Dutch club in the files split before.

**Belgium: imported, day-one save compared (user, 2026-12-31; log, end).** Imported: `belgium_fm24_delivered_2026-12-31_v2.xml` (141,377 records, `--balance-players`; 236 players of CM 03/04, Chadli, Wuytens, Lamah, Brüls and the criterion of trust, user, 2026-12-31; the first file, 111,453, is kept), person and club checks 0. Five failed changes (Sint-Truidense 4, La Louvière 1),
out of `belgium_fm24_next_import_2026-12-31.xml`; no need to import again for them: they changed nothing. Not in the game: Regi Van Acker (200476), coach at an Austrian club.
Divisions approved by the user (2026-12-31; `rosters/belgium.json`, 16 / 16 / 18 / 18 x 3; the season had 18 / 18 / 16 + 16 / 16 x 4): Heusden-Zolder and Antwerp, last in the season, start in the second level; Beveren is 539089 and Germinal Beerschot 298, as in the port.
Leftovers: 70 clubs with fewer than 18 players, one of them in the second level (Heusden-Zolder 17), the others below (the port has squads for about 36 clubs); 42 with some players and no goalkeeper, all below the second level; Godwin Okpara (PA 145, 12 attributes); Kurt Van De Paar without a contract;
four players of CM 03/04 whose nationality is another in FM24 (Mateso, Houzé, Öcak, Malki: CM 03/04's kept); careers that sources contradict (`silent_check`); Antwerp's U23 without its main club (the port's).
82 persons at Belgian clubs are still in files split before (France 39, Brazil 10, Spain 7, Norway 6, the Netherlands 5, Denmark 3, Argentina, Germany, Italy, Sweden and Turkey 2 each, Greece and Russia 1): split those countries again before their next import, or they are in two files.

**Poland: imported, day-one save compared (user, 2027-01-01; log, end).** Imported: `poland_fm24_delivered_2026-12-31_v2.xml` (138,681 records, `--balance-players`; 86 players of CM 03/04, Maciej Rybus and the criterion of trust, user, 2026-12-31; the first file, 128,870, is kept), person and club checks 0.
Divisions approved by the user (2026-12-31; `rosters/poland.json`, 18 / 18 / 18 / 18 x 4; the season had 14 / 18 / four groups): KSZO, Szczakowianka, Ruch and Zagłębie Lubin fill the Ekstraklasa; Pogoń Szczecin, Korona and Zagłębie Sosnowiec, one level up in the port, go back to where they played.
Leftovers: 91 clubs with fewer than 18 players, three of them in the second level (Stal Stalowa Wola 1, Hetman Zamość 4, Ruch Radzionków 13); 42 with some players and no goalkeeper; careers that sources contradict (`silent_check`); no captain (no source found); Rybus' club of 2003/04 without a source (Pelikan, his first, from 2004).
Three failed changes, the expected ones (retired numbers of Pogoń and Piast). Not in the game: Maciej Nalepa (Karpaty Lviv, league not loaded) and Rafał Skórski (Hutnik Kraków, fourth level). No correction waits for a next import.
Left out: 16 more missing players of CM 03/04 with 20 attributes only in FM 2008 or FM13.
17 persons at Polish clubs are still in files split before (Brazil 13, Argentina 2, Germany and Russia 1 each): split those countries again before their next import, or they are in two files.

**Mexico: imported, day-one save compared (user, 2027-01-01; log, end).** Imported: `mexico_fm24_delivered_2027-01-01_v2.xml` (97,342 records, `--balance-players`; 13 players of CM 03/04, 26 young ones and the criterion of trust; the first file, 93,007, is kept), person and club checks 0.
Two failed changes, the expected ones (retired numbers 26 and 28 of Monterrey). Nobody missing in the game. Waiting for the next import: the transfer values and weekly wages of the nation (`references._bands`; log, end).
Divisions approved by the user (2027-01-01; `rosters/mexico.json`, 18 / 15 / 18 + 18; the season had 20 / 20 and zones). Leftovers: 33 clubs with fewer than 18 players, 31 of them in the third level; in the second Tigrillos Coapa 0 and Cruz Azul Oaxaca 13, no goalkeeper; 22 players with a high PA and few attributes; careers that sources contradict (`silent_check`); captain of Pumas only; the club of 2003/04 of 22 young players without a source for the year.
Left out: 390 missing players of CM 03/04 without attributes in any source.
116 persons at Mexican clubs are still in files split before (Argentina 68, Brazil 37, Spain 9, the Netherlands 2): split those countries again before their next import, or they are in two files.

**Ukraine: second file imported and its day-one save compared, eight failed changes; corrected file not tested in the game, by the user's choice (user, 2027-01-01; log, end).** `ukraine_fm24_delivered_2027-01-01_v4.xml` (`--balance-players`; 10 players of CM 03/04, 9 young ones and the criterion of trust; the files before are kept), person and club checks 0.
Expected with it: one failed change, Shakhtar's retired number 33. To look at: the balance of Metalurh Donetsk (130869), whose cause is not proven; in the day-one save, the managers of Dynamo, Volyn and Borysfen, the president of Obolon, and the whole squad of Metalurh Zaporizhzhia (1890), which was probably in no division.
Divisions approved by the user (2027-01-01; `rosters/ukraine.json`, 16 / 10 + 10 / 15; the season had 16 / 18 / 16 x 3).
Leftovers: 21 clubs with one player or none (the whole third level; in the second Borex-Borysfen, Desna, Stal Dniprodzerzhynsk and the reserve teams of Dynamo, Shakhtar and Karpaty) and Zirka with 17; Alexandr Sonin, PA 140 with 6 attributes; careers that sources contradict (`silent_check`); Denys Khomutov and Volodymyr Anikeev without a club; no captain (no source found); three of the young players at their first club, in 2003/04 in youth teams.
Left out: 124 missing players of CM 03/04 with fewer than 20 attributes in every source.
39 persons are still in files split before (Russia 16, Brazil 13, Poland 5, Spain 2, Germany, Argentina and the Netherlands 1 each): split those countries again before their next import, or they are in two files. Spain's file deletes Volodymyr Chesnakov (71000260).

**Israel: imported, day-one save compared; corrected file not imported (user, 2027-01-02; log, end).** Imported: `israel_fm24_delivered_2027-01-02_v2.xml` (`--balance-players`, 87,212 records, 807 persons), person and club checks 0. Nobody missing, no field and no club differs; two empty records (Oren Rotem, one Ehud Cahila). Failed changes: two of Asher Alon (signing date, release clause) and three retired numbers (Hapoel Be'er-Sheva 1, Maccabi Tel-Aviv 2; expected).
Corrected in `israel_fm24_delivered_2027-01-02_v3.xml` (87,042 records): Jan Talesnikov and Ehud Cahila, who are twice in the game with v2, the two changes of Alon, and Rotem at Beitar Tel-Aviv instead of its later id.
Approved by the user (2027-01-02): the divisions (`rosters/israel.json`, 14 / 16 / 16 + 16; the season had 12 / 12 / 12 and the Liga Alef), with Maccabi Ironi Kiryat-Ata in the second though it has no squad; the criterion of trust; the players of CM 03/04 (20 of the 22 shown: two were in the port already), six young players, and CM 03/04's attributes for seven players the port gives fewer than 20 (`attributes.FROM_CM0304`).
Leftovers: 32 clubs with fewer than 18 players, 28 of them empty: Kiryat-Ata and 27 of the third level; four clubs of the third level with one to three players and no goalkeeper; careers that sources contradict (`silent_check`); a player of Maccabi Kfar Kana without a name in the port (759360703950011744, CA 88), dropped; captains of three clubs only.
28 persons are still in files split before (`israel_silent_check.md`): split those countries again before their next import, or they are in two files.

**Japan: imported, day-one save compared; corrected file not imported (user, 2027-01-01; log, end).** Imported: `japan_fm24_delivered_2027-01-01_v2.xml` (`--balance-players`, 96,576 records; the criterion of trust, 250 players of CM 03/04, Hiroshi Kiyotake), person and club checks 0. Nobody missing, no player at another club's but for the loans. Failed changes: four of each of 16 players (names, skin and pictures of Hiroaki Morishima, which ask for nothing) and Thespa's retired number 31 (expected).
Corrected in `japan_fm24_delivered_2027-01-01_v3.xml` (96,512 records): the 64 refused changes left out, and six loans the port ends a year early (Tulio, Kitajima, Hayuma Tanaka, Mochizuki, Nishibe, Kentaro Suzuki), who are at their own clubs in the game with v2. Open: the loans of Shingo Suzuki (Kyoto) and Tatsuya Tsuruta (Kofu), without a source for 2003.
Approved by the user (2027-01-01): the divisions (`rosters/japan.json`, 18 / 22 / 20; the season had 16 / 12 and the JFL of 16), the criterion of trust, the players, CM 03/04's CA and PA of Daisuke Matsuda and Tomokazu Myojin, and CM 03/04's attributes for the 27 players the port gives fewer than 20 (`attributes.FROM_CM0304`).
Leftovers: 27 clubs with fewer than 18 players, 7 of them empty, 12 with players but no goalkeeper, all outside the 28 of the season; most added players without attributes, which the game draws from the CA; Yuhei Tokunaga (PA 140, 9 attributes); Shinji Fujiyoshi without a club (CM 03/04: 130805); Dirk Lehmann with an empty second row in 1997; one season in two years for four added players, as CM 03/04 has it; captain of JEF United only; names the port misspells (Ichikawa for Ishikawa, Murai for Muroi, Myahara for Miyahara).
Left out: 124 missing players of CM 03/04, at the 28 clubs, with fewer than 20 attributes.
To look at in the game: whether J3 and the amateur clubs can be played; Choi Yong-Soo and Hiroaki Morishima, whom the port has without a creation record.
64 persons are still in files split before (`japan_silent_check.md`; nearly all Brazil): split those countries again before their next import, or they are in two files.

**Finland: imported, day-one save compared (user, 2027-01-01; log, end).** No failed changes. Imported: `finland_fm24_delivered_2027-01-01_v2.xml` (`--balance-players`, the criterion of trust, 102 players of CM 03/04), person and club checks 0.
Approved by the user: the divisions (`rosters/finland.json`, 12 / 12 / 12 x 3; the season had 14 / 14 / 12 + 12 + 12 + 11), the criterion of trust and the players of CM 03/04 with 20 attributes or more. No correction waits for a next import. In the game the two first divisions are complete; the third level cannot be played in FM24 (user's print) and 92 of its 246 persons were trimmed, 73 of the 102 added players among them.
Leftovers: squads only in the two first divisions, as in the port: 32 clubs of the third level with fewer than 18 players, 17 clubs with players but no goalkeeper; Jaakko Pasanen's 112 in one attribute, which no source corrects; one favourite person of Matti Santahuhta lost in the merge; captain of HJK only.
47 persons are still in files split before (`finland_silent_check.md`): split those countries again before their next import, or they are in two files.

**Serbia: imported, day-one save compared (user, 2027-01-01; log, end).** Imported: `serbia_fm24_delivered_2027-01-01.xml` (`--balance-players`, 196,764 records; 687 players of CM 03/04, 2 young ones, the criterion of trust), person and club checks 0.
Divisions approved by the user (2027-01-01; `rosters/serbia.json`, 16 / 16 / 16 x 4); Serbian clubs only, the seven Montenegrin ones stay in the rest of the world.
To look at in the game: the FM22 and FM23 pages say Serbia had no fixtures in the first season ([leagues.md](leagues.md)). Five failed changes: Partizan's retired number 22 (expected), Red Star 2, OFK Beograd 1, Saša Kocić 1; the last four, and the club of Iliev and Grubješić (Partizan, without a club in the game), corrected in the code only, for Serbia's next build: no new XML for now, by the user's choice (2027-01-01). Competitions and Nations: failed changes not told of.
Leftovers: 63 clubs with fewer than 18 players, 32 without a goalkeeper, nearly all of the third level; the attributes of most added players are FM13's, of about 2012; Vidić as captain of Red Star is deduced, no page names the year;
Dejan Lekić at Sloga Kraljevo, outside the divisions (then at Popovići, which FM24 lacks); three Montenegrins for FM24 are Serbian in the file (Madžar, Šćepanović, Tatalović); careers that sources contradict (`silent_check`).
Left out: 1,058 missing players of CM 03/04, without 20 attributes or without proof that FM13's person is the same man.
8 persons are still in files split before (Brazil 3, Germany 2, France, Poland and Spain 1 each): split those countries again before their next import. Denmark's next split drops FC Rapid (57171586, Romania), whose division record names a Danish competition as the old one.

**Players without a club, corrected in the code (`layer/lost_clubs.py`, 2027-01-01; log, end), in each country's next build:** Brazil 2, Argentina 2, Mexico 2, Portugal 1, Ukraine 4, Norway 1, Serbia 2.

**Jobs of staff, corrected in the code (`layer/staff_jobs.py`, 2027-01-01; log, end), in each country's next build:** managers the port leaves without a job are assistants in the game (Sandstø, Norway, seen in the day-one save; Campbell, Scotland, 104218), and a job without a club is refused (Klug and Edwards, England). OPEN: Trejo (5660022, Mexico) and Janssen (6600605, Belgium) are assistants too and stay so: the port's game has no job for them, and no source read says they were managers.

**Readings of the port's game older than their sources:** `<country>_fm23_persons.json` / `_created_persons.json` of Argentina, France, Spain, Germany, Portugal and Denmark differ from what `fm23_save_reader` gives now (more created persons; 17 persons read from a false place, born "1864", whose values are in no build). Only the job was added to them on 2027-01-01: run the reader again with each country's next build.

**OPEN, nationality of players added by the lists of young players:** `young_reader` wrote every one with the file's nation; 11 of France (7), Germany (3) and Russia (1, Dmytro Bezotosnyi, Ukrainian) have another in FM13. The list now has a column `nation`, and the reader names them; not corrected, the user's choice.

**OPEN, pairs with FM19 lost:** `fm19_match` was not run again after the split of Belgium, the Netherlands and Poland: 106 pairs (66 / 37 / 3) are not in `fm19_fm23_match.json`. Running it changes these countries' builds: with their next import.

**Żewłakow (3202046, Belgium), pair with FM13 lost:** his row of `fm13_matches/belgium.csv` has the plain id, which the reader left out without a word until 2026-12-31. Corrected in the code; his FM13 data enter when Belgium's readers run again.

**Transfer values and weekly wages of Belgium (12), Scotland (3) and Mexico (17), corrected in the code (2027-01-01; log, end), in each country's next build:** Mexico's file waiting for the import does not have them.

**Club colours with red and blue exchanged, corrected in the code (2026-12-31; log, end), in each country's next build:** Brazil (62 records, Flamengo among them), Scotland, Sweden, Turkey, Denmark, France; the seats of two or three stadiums and a cup's colour in England, Italy and Spain.

**Ids of CM 03/04 that are somebody else's in FM24, corrected in the code (2026-12-31; log, end), in Sweden's next build:** Daniel Edfalk (6411027) loses the favourite club, the birth city and the personality of Oscar Wretling. The only case of the fifteen countries with FM24 data.

**OPEN, FM13 data of a namesake in finished files:** the check of Russia ("FM13 pair of another person") would find persons of England (Steve Thomas), Spain (Eduardo López Balaguer, Alberto Martínez) and Sweden (Mattias Johansson, Martin Jönsson, Teberio, Månsson; the last two are probably the right
person under two FM13 ids). Look at each before the next build of these countries; a wrong one: a row without `fm13_id` in `fm13_matches/<country>.csv`, then the readers again.

**Rules in force**
- A change of a rule updates code, pages and checks, tested on the last file; the XML is built when the user is about to evaluate a country (user 2026-12-26).
  Waiting for a build: Spain and England, the favourite / disliked clubs of 17 clubs FM13's reader had under a wrong id (Alavés, Torquay; about 55 and
  33 records expected; `<country>_fm13.json` already read again). All five: players with caps declared for their country (`layer/declared.py`; about
  335 Italy, 270 Spain, 109 Brazil, 603 England, 86 Argentina).
- Next import of every country, France too: the second nationalities the merge loses (817 rows; `layer/second_nations.py`), relegations of FM13 with FM24's place 50, 71 players with youth caps and two nations no longer declared (user, 2026-12-29).
- Next import of the five countries: personality whole from one game, FM24 → FM13 → FM 2008 → original (`layer/personality.py`, user 2026-12-28; about 3,300 persons change) and FM19's preferred moves that the port lost (`layer/moves.py`, 321 players). Speed towards FM 2008: not adopted. Why: [reference versions](../../approach/reference-versions.md).
- Next import of every country, Argentina too: FM24's favourite / disliked clubs of the players the port created again (1,039) and of who keeps the id but is not in the save's reading, or only in part (207 + 22) (`layer/favourite_clubs.py`, user 2026-12-28).
- Persons at a club the FM24 database lacks become free agents (`free_absent_club_persons`); CLUB CHECK must be 0
  (user 2026-12-16).
- Manual editor edits are captured by `python -m retro2003.editor_edits` into
  `reference/2003/manual_edits/<country>.csv` and applied last; `--no-manual-edits` leaves them out.

**Waiting for the user**
- Spain and Brazil: import, prints of any failed change (Persons, Clubs), merge, new game with the country's
  leagues, save on the first day. In Brazil also: the Serie D (73 clubs in the file, 64 in FM24) and clubs with a new stadium.
- All three: the national team's history (nothing after 2003;
  least certain: Spain's World Cup of 2022).

**Checks still open**
- Future coaches of group A: Aloisi.
- FM13 achievements, including 37 rows that differ from an FM19 row by one year.
- Mass check of the merged save (`python -m retro2003.merged_check`): person type, club / contract, squads, club lists,
  duplicates = 0.

**Open items**

| Item | Priority |
|---|---|
| Current rules on young / top players (Messi, Xavi, Iniesta): are they enough for their main attributes? (user 2026-12-22) | user |
| Players with a CA and fewer than 16 of the 36 outfield attributes, no source has them (Carboni, Sonny Anderson: none); the game draws the rest: Italy 265, Spain 879, Brazil 475 (goalkeepers partly counted) | low |
| Mancini's FM19 history errors and similar checks | low |
| Vitiello rep / weight 0, disliked list (Cdsp), language / career-plan deletes (Igli Tare) | low |
| Port typos in names FM13 has right (Abruzzesse, Cacciagla, Gentillini) | low |
| Fields FM13 lacks (preferred number, second nationality, career plans): none from FM17 (user) | closed |
| FM 2008 ([format](../../formats/fm08_database.md)): check values against its editor (Totti, Delvecchio, Marcelinho Carioca) and the rows 'not used' in `output/2003/fm24/<country>_fm08_matches.md` | open |
| Next countries: the same pipeline after Italy is validated | next |
| "Rest of the world" file of 2003/04, persons only, for those at clubs of countries without a file (user 2026-12-23). Today they are in no file: 4,508 base persons without an owner (`output/2003/src/unassigned_persons.txt`: Guardiola, Hierro, Batistuta, Blanco, Leboeuf...), and the Empty Database deletes at least Guardiola (1120). Part of them get an owner when their club's country is built. Needs first: the club → nation table of the 2003/04 save (`save_club_nations.json` is written by `fmretro.save_club_nations`, so far only run for 2001/02). fm24_layer never ran for `rest_of_world` | after the main countries |

**Readers (`fmretro/readers/`), left for later** (user, 2026-12-25):
- Competition names: not decoded in any of the three (FM13's `lang_db.dat` is not read).
- Not read: Algeria, Angola, Guinea, Guinea-Bissau, Côte d'Ivoire and Kenya in FM 2008; the club of a reserve team.

## Project goals beyond this case (user, 2026-12-25)

| Goal | Kind |
|---|---|
| Extend what can be read: the other FM versions, then the CM ones (each may have its own format; some files are encrypted) | main goal |
| Focus (user): open a version's database and extract its data, and convert it. Using another FM to correct, update or balance values is secondary and optional | direction |
| Tools on top of the readers (compare a player across versions, find missing young players) and perhaps an app over the user's own installed files | optional, future |

## After the 2003/04 database is finished (user, 2026-12-29)

**One command per country**, `python -m retro2003.make_country <country>` (does not exist yet): runs what `STEPS` of `retro2003/stale_data.py` says is missing or old, in order, up to the XML and `silent_check`.
- To solve: the paths of the FM23 and FM24 saves filled in by itself; the two builds of a new country (some readers read the first XML, a circle `stale_data` leaves out); stop at the first error.
- Stays a decision of a person: ids confirmed in the editor, clubs of the divisions, captains, retired numbers, added players, doubtful pairs. One that is missing: the command stops and names the file of `reference/2003/` to fill in.
- Test: a finished country gives the same records as its reference in `retro2003.baseline`.
