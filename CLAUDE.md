# Football Manager data conversion — Project Context

## Purpose
A public model of **how to approach data conversion between Football Manager versions** (editor XML, saves, database files).
The approach comes first; the converted databases are its examples. Write public pages (README, `docs/approach/`,
`docs/formats/`) so that they hold for other versions, databases and tasks; details of one database go to its case study.

- **2003/04 (current work):** FM23 port + FM19 original + FM13 / FM 2008 overlays → FM24, one XML per country (`retro2003/`; Italy,
  Spain, Brazil, England, Argentina, Germany, France, Portugal, Sweden, Denmark, Greece, Scotland, Turkey, Russia, Norway, the Netherlands, Belgium, Poland, Mexico, Ukraine, Serbia, Finland, Japan, Israel built). Profile `FM_DB=2003` (default).
- **2001/02 (finished / paused):** lessons in `docs/approach/6-learning-from-failures.md`. Its code, reference data, rules (old
  CLAUDE.md) and logs are in the Git tag `retro2001-final`; its local outputs stay in `output/2001/`.

## Project structure
- Code runs from the repo root as modules, `python -m <package>.<script>`, with `PYTHONIOENCODING=utf-8`:
  `fmretro/` shared library (db_profile, split_fm_xml, nations = the ids and which countries get a file, save readers, person_builder), `retro2003/`.
  `fmretro/readers/` = readers of a game's own files, no country and no case (FM13, FM 2008, CM 03/04; output `output/extract/`).
  The main goal is to extract and to convert; correcting or balancing from another FM is optional (user, 2026-12-25). Usage in each script's
  docstring. Outputs in `output/2003/{src,fm24}`, code paths only through `db_profile`.
- `retro2003/fm24_layer.py` — the build: its steps and the order of the rules (`rules`). The rules themselves are in `retro2003/layer/`, by subject:
  - the form: `records` (a record), `lists` (list operations and their replay), `port` (the port's records), `references` (and nations)
  - the persons: `persons` (who one is), `identity` (names, creation), `id_owners` (ids of CM 03/04 that are somebody else's in FM24), `duplicates`, `fields`, `personality` (whole from one game), `moves` (of FM19, lost in the port), `favourite_clubs` (FM24's, for whom the port created again), `declared` (declared for his country), `staff_jobs` (manager without a job, job without a club), `lost_clubs` (base player without a contract in the port), `second_nations` (FM24's, lost in the merge), `positions`, `careers`, `career_gaps`, `installed_careers` (FM 2008's seasons; FM24's own career kept out), `shifted_years` (seasons one year off), `career_doubts` (what looks wrong, only shown), `one_career` (all of these in one decision per player) with `career_trust` (its criterion), `career_years` (seasons in a wrong year) and `same_clubs` (ids of one club, to compare only): Denmark only, `port_history`, `person_lists`
  - the sources: `port_base` (the port and FM19: first half of the build), `overlay` (FM13 / FM 2008)
  - the clubs: `clubs`, `colours` (numbers of the old editors: red and blue in FM24's order), `refused_edits` (edits FM24 refuses that ask for nothing), `affiliations` (reserve teams), `club_lists` (legends, favourites), `created_legends` (a created legend as a favourite); `base_lists` (lists FM24 already fills); `checks` (edits by hand, end of the build)

  `retro2003/international.py` is no part of a country's build: titles of the national teams and awards, one file imported once

  They never import `fm24_layer`; who needs one of their functions imports it from its module
- `docs/approach/` — the method, step by step; `adapting.md` for a new version, database or task
- `docs/formats/` — one page per file format; `README.md` is the index
- `docs/case-studies/2003-04/`:
  - `status.md` — CURRENT state and open items: read it when resuming work or before a new step; keep it short and current.
    Dated findings / user decisions go to the end of `log.md`.
  - `new_country.md` — order of the scripts, reference data and checks of a country; `python -m retro2003.stale_data [<country>]` says which of
    them have to run again (dates only, runs nothing). A script that opens a new file: add it to `STEPS` there
  - `merge_rules.md` — overlay sources: which fields REPLACE, which ADD, conflicts, order; attribute repairs
  - `ids_confirmed.md` — ids confirmed in the editor + minimum id standard — READ before generating a country
  - `ingame_checklist.md` — in-game minimum check after an import
- `tests/` — one command, before every commit: `python -m unittest` (20 s with the games extracted, most of it `fmretro.readers.check`; one
  module alone, e.g. `python -m unittest tests.test_layer`: under 1 s). Records copied from the port (`tests/records.py`), no invented forms
- `reference/2003/` — data the code reads: `rosters/<country>.json` (club lists per division), `nations/`, `clubs/`, `cm0304_players/`, `young_players/`, competition history
  exports, manual edits, captains
- `extras/player_balancing/` — OPTIONAL, off by default (`--balance-players`): rule of thirds, CA / PA of young players. Not part of the
  conversion (user 2026-12-23): only repairs of wrong or missing data (`retro2003/attributes.py`) belong to the core
- `input/` (gitignored) — `databases/` (retro XMLs and .fmf, Empty Database, CM 03/04, FM 2008), `saves/`, `day_one/<country>.fm` (the save a finished country was compared with)

## Critical rules
- **NEVER guess IDs for competitions, nations, clubs, or any FM entity.** IDs come from the data (source XML, saves) or
  the editor — never from memory or a pattern alone.
- **NEVER modify the source files** in `input/` (the retro databases' XMLs, the games' own files, the saves).
- Competition IDs and nation IDs share the same integer namespace (e.g. 34 = Serie C1/A and Morocco). Competitions are
  captured via `rtype=25`, nations via `rtype=9` — never add a shared ID to both sets. Persons, clubs and competitions share the uid
  formula too: always select by `database_table_type` as well.
- Never put the user's name, e-mail or save names that contain them in committed files.
- After a refactoring, build every country and compare with the last accepted build: `python -m retro2003.baseline check` (two files by hand:
  `python -m fmretro.compare_builds <old.xml> <new.xml>`) must end in "same records, same order". While a new country is prepared, changes of shared code are collected and the finished countries
  compared ONCE, at the end, before the delivery (user, 2026-12-28); no shared code changed = no comparison. Differences explained: `python -m retro2003.baseline save`. `db_random_id` comes only from `fmretro/record_ids.py`, never from `random`.

## Code standards
- New code: one subject per module, about 500 lines at most; look again at functions over 60 lines. Old code: only when it is touched.
- Type hints on new and shared functions.
- XML records are built by the shared functions, not by hand once more.
- An error names the file, the value found and what was expected.
- Comments say WHY, with the person / id and the date of the case; a refactoring keeps them.
- Tests use small real samples (`tests/records.py`), not an invented form.
- A refactoring and a change of a rule go in separate commits; a refactoring changes no record.

## Splitting (split_fm_xml.py)
`python -m fmretro.split_fm_xml <country>` → `output/2003/src/<country>.xml`. Two streaming passes (never loads everything into RAM).

**CRITICAL — null-Pcti pattern**: some Pcti records have `<null id="new_value"/>` (contract deleted) and only ONE Ttea
in the blob (the `odvl` one). `NEWVAL_TTEA_RE` and `ODVL_TTEA_RE` parse them separately so the odvl Ttea is not taken
as the new club. Never use `TTEA_RE.findall(blob)` length to distinguish these cases.

**Person ownership (user, 2026-12-05):** every person belongs to exactly ONE file — a country with its own file (configured
competition, not in REGIONS) or `rest_of_world`. Owner = nation of the club in the retro season (the club's own record, not a career row); no club, or a club of a country without a file → nationality;
deleted persons without a new club → their old club, only clubs of the configured competitions.
Players added by a country's list (`cm0304_players`, `young_players`) belong to that country: the source's records of them are in no file.

## FM24 record rules (evidence: `docs/formats/editor_xml.md`)
| What | Rule |
|---|---|
| Header / footer | Copied from editor-saved FM24 files (old header caused the "base de dados antiga" warning) |
| Entity references | `<large … value="N×MULT"/>` + `<integer id="DBID" value="N"/>` in new_value; inside `olvl`/`odvl` only the `<large>`, no DBID. MULT = 2^32+1; created entities keep their uid, DBID = low 32 bits |
| Entity ids | `db_unique_id` = hi x 2^32 + entity_id; base entities have hi == entity_id, created ones a random hi (the editor renumbers them) |
| ADDR (creation) | outer type 55, outer uid 4294967297, property 1094992978, nested type 1 (person), `dcty` 2 player / 1 non-player; before any record of the person and before a list that names him |
| `is_client_field` | kept on ADDR, DELE and legend / icon records; elsewhere `<boolean id="odvl" value="false"/>`, or dropped when the record already has an `odvl` |
| Plhs `olvl` | `<boolean id="trib" value="false"/>` after `onln`; history years are real, never shifted; the club set goes last |
| Dates | person dates shifted to FM24's 2023 start (from the FM23 port: +1); not odvl, not 1900 |
| `lsop` | 0 add row, 1 set column, 2 delete row (olvl must match the stored row EXACTLY), 3 clear list, 4 duplicate row |
| Merge | the Empty Database deletes the base persons and the merge re-creates them with only the file's records: identity and lists must be written explicitly |

## Workflow of a country
`docs/case-studies/2003-04/new_country.md`. The user imports the XML over the default FM24 database, checks the failed changes in the
Persons / Clubs / Competitions / Nations tabs (standard step, user 2026-12-12 and 2027-01-01), merges and starts a game. A full import / merge / game cycle is
expensive for the user: run every check that does not need the game before it.
**Permanent rule (user, 2026-12-26):** every error found becomes a check (`retro2003/silent_check.py`) run on every country, and no country is
done before a day-one save has been compared with its file (`silent_check --save`, `merged_check`).

## Relevant database_table_types
| Type | Meaning |
|---|---|
| 0 | Award history |
| 1 | Persons (players, managers, staff) |
| 3 | Clubs and competitions |
| 9 | Nations (NTRv / NWGv, Tchl, Nrep...); 10 in every record FM24 itself writes |
| 21 | Boolean flags |
| 25 | Competition entity / history records |
| 55 | Entity creation container (ADDR) |
