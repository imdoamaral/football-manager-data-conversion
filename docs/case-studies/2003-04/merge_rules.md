# Merge rules: how an overlay source combines with the retro values

One place for the user's decisions on what an overlay source (FM17 in the 2001/02 work; FM19 / FM24 / FM17 in the
2003/04 work) does to a person's values. Gathered 2026-12-06 from the working notes and the code
(person_builder.py, the 2001/02 converter). Decided with FM17 as the source (user, 2026-12-05); for the 2003/04
work the same mechanics apply to every source, the ORDER of sources per field is set separately (below).

## Two kinds of fields
**REPLACE** — the source's value wins outright; the retro value for that property is dropped (the 2001/02 converter
`F17_REPLACED`: the mod's own records of the property are not written).
| Field | Props | Notes |
|---|---|---|
| Personality | Pada, Pamb, Pcvy, Ploy, Ppre, Ppro, Pspo, Ptem | whole from the most recent game that has the person: FM24 → FM13 → FM 2008 → original; an empty field = 0, drawn by the game (user 2026-12-28, `layer/personality.py`; it replaces what the lines below say of the personality) |
| Positions | Pdls … Pwbr, Pgoa | stored 1 = empty → editor 0 (2001/02 work); FM13 pass writes 0 as 0 (user 2026-12-15: 1 showed as 1 in FM24) - personality 0 too (the game draws it at start); written in the order natural (20) → others → centre back, at least one is 20, goalkeeper 0 for an outfield player and no outfield position for a goalkeeper (2026-12-26, `natural_position_first`) |
| Feet | PDlf, PDri | |
| Preferred number | Ppsq | |
| Birth date | Pdob | only on a surname + name + birth-year match where the day differs (Pelizzoli, E. Mancini) |
| Staff attributes / staff CA-PA | ND* | only persons who are non-players in the retro season; ambition kept for retired too (Maldini 20→8 accepted) |

**ADD (accumulate)** — the source's rows/flags join the retro ones; nothing the retro data has is removed.
| Field | Props | Conflict rule |
|---|---|---|
| Preferred moves | PM* (u64 bits) | union of the port, FM13 (else FM 2008) and, since 2026-12-28, the FM19 original's that the port lost (`layer/moves.py`; not one that hardly ever goes with a move he has); bit 49 is a hidden flag, never written as a move (bicycle kick = PMok, bit 23) |
| Favourite / disliked persons | Pfvp, Pdsp | target already present → the SOURCE row wins (level, reason, permanent): a set on the existing row (user: "always the most recent FM", Cassano / Inter 100 → 75). Person targets only when the target is one of our persons |
| Favourite / disliked clubs | Pfvc, Pdsc | same; a disliked club that is the person's retro club is left out — for every person, retro rows too (Cassano / Roma, Vieri / Inter). For persons the Empty Database deletes, FM24's own clubs are written into the file too (the merge loses them; Ronaldo, Messi, user 2026-12-23); whom FM24's database no longer has gets FM23's (`retro2003.fm23_clubs`; Ibrahimović, retired in 2023; user 2026-12-31), before FM13 / FM 2008 |
| Achievements ("Feitos") | Pacl | added, seasons up to the retro season only |
| Career plans | Pcpl | added; only the "wants to be / player / club" layout decoded; low priority (rarely filled) |
| Second nationality | PNRs | only pertinent cases (naturalised and capped: Camoranesi). FM24's own, which the merge loses, are written as `P2ni`, less those the port deletes (`layer/second_nations.py`, user 2026-12-29) |
| Job and club of staff | PCJO, Pcti | the port's; a manager FM23 already had as one gets PCJO 5 from the port's game, a job without a club gets CM 03/04's club, without one neither is written (`layer/staff_jobs.py`, 2027-01-01) |
| Club of a base player the port writes no contract for | Pcti | the port's game, else CM 03/04's (same id and surname, a club of the divisions); a contract the port empties stays empty (`layer/lost_clubs.py`, 2027-01-01) |
| Job preference | PP* | value 20 for the source's job (future coaches, groups A/B/C/S); other preferences left as FM24 has them ; 2003/04: FM13 job (2012) first, else FM24 job (2023); group A cut born <= 1973 with FM13 staff attributes + CA/PA (user 2026-12-15) |

**NOT taken from an overlay**: career history (stays as the retro data; user 2026-12-05), hair length (Phln, dropped
for everyone), wage unless the retro data sets it, values the game generates at start (job preferences read from a
save, PbvE).

## Order of sources (2003/04 work) — confirmed by the user 2026-12-06
FM17 is left out of the first flow (user, 2026-12-06): a separate pass at the end, adjusted then.
FM13 replaces FM17 in that late pass (user, 2026-12-13: wider 2003/04 coverage), with every field of the tables above.
FM13 decisions (user, 2026-12-13): (a) FM13 REPLACES in every REPLACE field above (positions, feet, preferred number, birth-date fix, staff attributes; personality until 2026-12-28) - as planned for FM17; ADD fields as above. Hidden attributes (PDcy, PDdt, PDim, PDij, PDvs): FM13 value REPLACES the FM19 / FM23 one - those come from the original 2003/04 mod, taken from CM 03/04, where many values are inflated for FM. Persons absent from FM13 keep the current values. (b) FM13 favourite / disliked PERSONS are NOT taken (user, 2026-12-15): FM13 describes 2012 and its person relations clash with 2003/04 (Totti dislikes Cassano and Capello - his team-mate and coach in 2002/03; Spalletti, Chivu favourites come later). Person relations stay as FM24 / FM19 have them. FM13 favourite / disliked CLUBS are taken with the rule above (a club FM24 already holds → level set on FM24's row, read from an FM24 save by fm24_save_relations.py; own 2003/04 club never disliked). FM17 person relations also left out (user, 2026-12-15: shown on Totti / Cassano - FM17 is 2016/17 and clashes too: Capello disliked, Sampdoria block for Cassano). Person relations stay as FM24 / FM19 have them.
| Kind of field | Order |
|---|---|
| Retro (attributes, CA/PA, club, contract, wage, value, reputation) | FM19 patch (MadScientist) ↔ FM23 port, validation decides per category |
| Lost in the ports (history to 2003, weight, shirt number…) | FM19 patch / FM19 save |
| Achievements up to 2002/03 (user 2026-12-06, option 2) | FM19 save REPLACES (clear + rebuild) for FM23-base persons the port edits; ADDED for port-created persons; FM24-only pre-2003 rows lost. No FM19 rows and the port edits the list: FM13's replace it (Lambert, 2026-12-30) |
| Player (preferred moves, feet, positions, hidden attributes) | FM19 → FM24 (FM17 later pass) |
| Real world (relations, favourite clubs) | FM24 → FM19 (user 2026-12-06) |
| Personality | FM24 → FM13 → FM 2008 → original, never field by field (user 2026-12-28) |
| Future career (job preference, future coach) | FM13's job (2012), else FM24's (2023). A player of 2003/04 born up to 1973 with a coaching job in either: player and non-player, with FM13's staff attributes and staff CA / PA when FM13 has the CA / PA (`layer.overlay.future_coaches`; the FM24 job counts since 2026-12-27, Luis Enrique). Others: the job preference only |
Base persons the layer does not touch keep FM24's values automatically.
The user's manual edits in the FM24 editor (reference/2003/manual_edits/<country>.csv, retro2003.editor_edits) are applied
LAST and win over every source (user 2026-12-16).
FM17 pass, fields required (user, 2026-12-10, seen on the Totti pilot): hidden attributes consistency (PDcy),
dirtiness (PDdt), important matches (PDim), injury proneness (PDij) and versatility (PDvs, user 2026-12-10) come from FM17. Replace vs fill-only-if-missing:
decided when the pass is done. fm17_save_reader.py does not decode them yet (2001/02 FM17 work skipped hidden
attributes).

## FM19 original vs FM23 port — approved by the user 2026-12-12
Principle (user): faithful to the original mod (FM19, the author's research) while using the port's compatibility
with FM24. The port copies many FM19 records unchanged (versions 2636-2959) without redoing them for the FM23
base, so their deletes / edits name rows that FM23 / FM24 do not hold.
| Kind of data | Wins | Why |
|---|---|---|
| What exists in 2003 (lists the author empties, other income, transfer / wage values, histories, captains) | FM19 | the author's research; the port's copies do not work on the new base (71 club lists, 2026-12-12) |
| Person data (attributes, positions, personality, height) | FM23 | the port copies them well, already on FM23's ability scale |

Roma (user 2026-12-16): every attribute of its players is written explicitly (`layer.fields.attribute_reset`, FM23 save values, port-created persons matched by surname + birth date), before the FM13 pass - edits saved in the user's editor database would otherwise survive the import.
| Ids, structure (divisions, B teams), fields FM19 lacks (reserve teams to create) | FM23 | FM24 compatibility |
| What FM19 has and the port lacks | FM19 | port gap (nation NTRv / NWGv tables, 2026-12-12) |
| A port-own record (version above FM19's) contradicting FM19 | FM19 for facts, FM23 for game mechanics | case by case |
Standard steps per country: audit what the FM19 file has and the port lacks; reinterpret the intent of FM19
records aimed at FM19-base rows (deletes-only list → clear; edited base row kept → add of the edited row).

**Positions (user, 2026-12-24):** FM 2008's are not taken when none of its main positions (18 or more) is a main one of 2003: 189 players keep
2003's, the 34 the 2007/08 XML had changed before (Helguera, Kily González, Gilberto...) included.

**2003 over FM13 (user, 2026-12-26; `layer.positions.positions_of_2003`):** when no main position of FM13 is a main one of 2003 and at least one of
FM 2008 is, the player takes 2003's positions alone, never a union (414 players: England 194, Italy 100, Spain 86, Brazil 34). 2003's = the
country file in `output/2003/src`, not values the build takes from saves. Without FM 2008's support FM13's stay. Limit: with more positions at
15 or more than FM13 gives, the secondary ones (15-17) go to 14, the lowest first, until the count is the same; main ones are never lowered. Of equal
values, those FM 2008 does not have at 15 or more go first (our choice, the user set no order). One player decided by hand: Robert Pirès
(`POSITIONS_DECIDED`).

**Empty careers (user, 2026-12-26; `layer.careers.empty_careers`):** a player at a club without a career row after the CM 03/04 step takes FM13's seasons
before 2003/04. When FM13 has none, its rows of 2003 (= 2003/04) at other clubs, only if all have 0 games (Cesc Fàbregas, Barcelona). A career the
file has is never changed. Unknown games and goals (255 in FM13) stay empty, never 255 and never a number. Rows at a club FM24 lacks are left out.

**Careers that start late (user, 2026-12-26; `layer.careers.late_careers`):** a player with a career takes FM13's seasons before his first one, those with 0
or unknown games too (they count for the days in the nation and at the club), when both have a season in common (year and club, before
2003/04) with known games. Where the games or goals of a season in common differ, FM13, the later game, is right; an unknown number never replaces a known one, nor does a 0 replace 5 games or more (user),
and two rows of one season and club are left alone. Written after the clubs' lists, which do not use them (a youth row without a game would make Iniesta
a legend). Not covered: players without a comparable season (100).

**Seasons one year off (Alexandre, user 2026-12-29; `layer.shifted_years`):** a season moves by one year when FM 2008 and FM13 or CM 03/04 have the same club, games and goals in that year and
none of them in the file's. One of fewer than 3 games only with another that moves the same way. It stays when a season that does not move would share the new year with it without FM 2008 having both.
Before every step that compares seasons by year: those of FM13 had corrected numbers with the wrong season's.

**Careers from FM 2008 (Alex Mineiro, Rafael Scheidt, user 2026-12-29; `layer.installed_careers.fm08_careers`):** after the sources above, a player at a club takes the
seasons before 2003/04 that FM 2008 has and the file lacks; all of them when he has no career. With a career: a season in common (year and club) with known games, and most seasons
in common at the same club. From the file's first season on, only rows with games, in a year without a row, with one of FM 2008's clubs, or with rows of 0 games only (Scheidt, Celtic
2000: lent to Corinthians). Nothing for who has a season to add under another year in the file (Alexandre, Atlético Mineiro: 1993 as 1994). No number of the file is changed.

**No career may stay empty where FM24 has one (Fernandinho, user 2026-12-29; `layer.installed_careers.shown_instead`):** the game shows FM24's whole career, to 2022, for a base
person without a career row in the file; a clear alone does not remove it. He takes FM24's own seasons before 2003/04; without one, a single row: 2003/04 at his
club, games and goals empty. It is written for players at a club only.

**Seasons missing inside a career (user, 2026-12-27; `layer.career_gaps`):** the seasons between the file's first and last one that the file lacks and FM13,
else CM 03/04, has with known games (not 0). Only when it is sure: at least two seasons in common, all of them with the same club, and the missing season at
a club FM24 has. Left out, person by person: another club in some season in common; a club FM24 lacks; a season the file has under another year, with the same
club, games and goals (Seaman, Marchegiani: it would be there twice). Written last, like the careers that start late.

**One criterion of trust (Denmark, Greece, Scotland, Turkey, Russia, Norway, the Netherlands, Belgium, Poland, Mexico, Ukraine, Serbia, Finland, Japan and Israel; user, 2026-12-29 to 2027-01-02; `layer.career_trust`):** in place of the four rules above (empty, start late, FM 2008, missing inside); FM24's own career is still kept out.
The port, FM13, FM 2008 and CM 03/04 are set side by side, player by player:
- a source is heard when the port has no career, or with a season with games in common and the same club in most of the years both have;
- a year the port lacks: the club with most voices; equal voices: FM13, FM 2008, CM 03/04. A year it has: another club only with two voices, or from a source that has the port's club there too;
- games and goals of the port change only when FM13 and another source agree against them, or two sources do and the port has the numbers of the season next to it;
- 0 games in CM 03/04 are unknown and stay empty, unless another source has the number. No season of the port is removed.
- **years first** (`layer.career_years`; user, 2026-12-29): a season moves to the one other year, up to three away, in which two of the three sources have its club, games and goals and not in the port's year (Lundberg, Hust). Next to a run that moves, a season goes along
  when one source has it there. What one source alone says is only shown, unless an outside page confirms the player (`reference/2003/career_years_<country>.json`: Lykke, Vestergaard, Westh);
- **the ids of one club count as one**, only to compare (`layer.same_clubs`, `reference/2003/same_clubs.json`; a pair needs evidence). A row added takes the source's id when FM24 has it, else the id the career has;
- a season is not added when the port has its games and goals at another club in that year, or one source alone has it and the port has it in another year.

**Order of the steps (user, 2026-12-24):** 1. FM13, then FM 2008; 2. base persons, fields still empty (`fill_lost_fields`: the merge loses them):
the FM19 and FM23 saves when they agree - one alone may hold a number the game drew -, then FM24's own database; 3. attribute repairs;
4. balancing (it reads the feet, so step 2 comes first). Reputations, caps and feet: the saves only. Visible and hidden attributes no
source has stay empty: the saves mostly hold drawn numbers (Spain: 66 of 333 equal in both).

FM 2008 overlay (user 2026-12-16; since 2026-12-24 `retro2003.fm08_db_reader`, `layer.overlay.fm08_fill`): source = the game's own database, patch 8.0.2, completed by the release database for players the patch retired. It replaced a 2007/08 retro XML built on it (90 % of the attributes and 91 % of the staff attributes equal, the XML 0.04 higher on average). It fills, per person, only the groups FM13 gives no value for: positions, feet, hidden attributes (taken as FM 2008 has them, aged 4 years - Maldini's injury proneness 17), preferred moves, staff attributes / CA / PA (non-players in 2003/04). Fields FM 2008 does not name are not touched. Players, coaches and directors. Order (user 2026-12-16): FM23 port / FM19 → FM13 → FM 2008 (only the groups FM13 left empty; FM 2008 never replaces an FM13 value).

Positions (user 2026-12-18): a player the file gives positions gets all 14; a position no source names is 0 (`layer.fields.positions_complete`). History of FM19 base stubs revived by the MadScientist: the FM19 XML's rows, not the FM19 save block (`fm19_lost_fields.stub_history`).

2026-12-20 (user): height / weight - for persons the file creates and writes no value for (FM19 / FM23 empty), FM 2008's value, else FM13's (2012); FM19 / FM23 / FM24 values never replaced. Exception to the order above: FM 2008 first here (2007/08 is closer to 2003/04 - more realism).

2026-12-18 (user): injury proneness from FM 2008 over FM13 (the other hidden attributes stay FM13's), only for persons born up to 1983 since 2026-12-23 (user: born 1984 or later → FM13; Messi 14 in FM 2008, 5 in FM13 and the retro DB), by the corrected birth date (`layer.overlay.BIRTH_DATES`, or the one FM 2008 and CM 03/04 agree on), not the file's; persons in `POSITIONS_FROM_PORT` keep the port's positions (Mancini, Roma); a favourite / disliked club FM24 already holds for the person is not added again by the file.

2026-12-24 (user), three additions:
- Favourite / disliked clubs of FM 2008 for a person FM13 gives none; a club FM24 lacks is left out.
- Favourite / disliked clubs of FM24 for a player the port created again (user, 2026-12-28; Mascherano without Barcelona): found by his FM13 / FM 2008 id and the same birth
  date, read from the installed database. They join the ones he has; a club in either of his lists stays as it is (`layer/favourite_clubs.py`). The same for who keeps FM24's id but is not in the save the clubs are read from (retired), or has only some of them there.
- Birth date wrong in the retro database and in no other one: `layer.overlay.BIRTH_DATES`, one by one, with the source.
- Birth date: where FM 2008 and CM 03/04 have the same date for the same id and full name, it replaces the file's (Marques). FM13's
  date, when the pair has one, comes first.
- Career of CM 03/04 (`cm0304_history`, seasons before 2003, no competition) for a person the file creates whose history is empty. An existing
  history is not completed here (missing seasons: `layer.career_gaps`, above). Pair proved by the id shared with FM 2008 / FM13, or by full name and birth date.
  With a career, the rule of the club legends (joined from 2003/04 on = deleted; until 2026-12-28 from 2000/01) reaches more persons; namesakes are told apart by the id.
- Alternative stadiums (`Calt`) cleared where the file changes the club's stadium. Affiliations (`Cafl`) only where the original clears them; after our clear FM24's reserve teams are linked again (`layer/affiliations.py`).
- Club legends / icons: deleted when the person came to the club from 2003 on by FM24's career, else FM13's, whether or not he is in the file.
- Two created persons with the same high half of the uid: the merge keeps one, so one of them gets a high half of his own in the split (`fmretro/created_ids.py`;
  Verza, 2026-12-27). `silent_check` finds new pairs.
- A created person who is a legend or icon and a favourite of the same club keeps the favourite row only: with both the game shows him twice
  (test in the game, 2026-12-27; `layer/created_legends.py`). A person under FM24's own id keeps both.
- A created legend or icon, no favourite, whose number in the file is 2002042189 or higher becomes a favourite with the same level and role: the merge gives
  those numbers to other persons, and his row does not show (Mauro Silva; user, 2026-12-27). The favourite's `perm` is true for a row of
  `Clgl` (shown among the legends / icons), false for one of `CIcl` (shown among the favoured personnel).
- The club lists of persons (legends, icons, favourites, disliked) are written anew when any row changes: one clear, then the rows that stay,
  the persons found by id first, then by name. Coaches follow the same date rule (Cuca, 2011). A legend's namesake stays linked (user).
- In these lists a player who is a non-player too (type 3, the future coaches) counts as a player (user, 2026-12-27; `persons.person_facts`).
- A club list written anew drops the earlier records of the same list, and no row names a person the file deletes (2026-12-26).
- Favourite / disliked clubs of a person the Empty Database deletes: the port's deletes are applied by club, not by row; favourite
  persons the port only deletes are one clear (2026-12-26). Exceptions that stay: `layer.base_lists.KEEP_CLUBS` (user 2026-12-26:
  Cristiano Ronaldo, Real Madrid), one by one, never a general rule (it would bring back ties made after 2003).
- Reputations left out for players of the national divisions with CA 110+, reputation below 80 and no wage.

## Attribute repairs (always on, `retro2003/attributes.py`)
They correct wrong or missing data and never change a possible value of the retro database. Anchor: FM13, else FM 2008.

| Case | Result |
|---|---|
| Attribute missing or 0 | the anchor's value (left alone, the game draws one: Piqué, Busquets) |
| 100 or more ('131', '1113') | typing error of the port → the anchor's value |
| 21 to 99 | 20, as the game reads it |
| PA missing, base person | the PA of the port's day-one save (Messi); a created person's stays empty |
| No anchor | unchanged; 100 or more → CM 03/04's value (Hezi Shirazi, aggression 145; Israel, 2027-01-02); Japan and Israel (user, 2027-01-01 and -02, `FROM_CM0304`): under 20 attributes in the file and 20 or more in CM 03/04 → the missing ones from CM 03/04 |

Changing possible values is a matter of taste, so it is not a merge rule: see the optional
[player balancing](../../../extras/player_balancing/README.md) (rule of thirds, CA / PA of young players).
