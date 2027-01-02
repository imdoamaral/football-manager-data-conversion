"""
fm24_layer.py
The FM24 layer of the 2003/04 retro database: what the "port 5" adds on top of the FM23 editor file opened in
the FM24 editor (the base: its records load unchanged, 2026-12-06). One XML per country, loaded AFTER the base
file (last record wins).

Usage: python -m retro2003.fm24_layer <country> [--club <team id> | --uids <id or uid,...>] [--no-manual-edits]
                                        [--balance-players]  (FM_DB=2003)
    --no-manual-edits: the user's edits made in the FM24 editor are not applied (user 2026-12-22: original database
    values); rows of the csv that did not come from an editor XML (weights checked by hand) still are.
    --balance-players: with the OPTIONAL balancing of extras/player_balancing (rule of thirds, CA / PA of young
    players); without it the players keep the retro database's values
    --career-trust / --one-career / --career-steps: the careers decided once per player by one criterion of trust (layer/career_trust.py; default of
    one_career.PILOT, adopted for Denmark, Greece, Scotland, Turkey, Russia, Norway, the Netherlands, Belgium, Poland, Mexico and Ukraine by the user, 2026-12-29 to 2027-01-01), once per player by the steps' rules, or by the steps (every other country)
    --club: a small TEST file instead (e.g. 1100 Roma): the country file's records of the persons whose
    current club (last Pcti) is that team, their creation (ADDR) records, then their layer records - one XML
    to open over the default FM24 database (the layer alone fails there: the port's created persons do not
    exist without the port's records, user 2026-12-06), small enough to read the "Sucesso" column
    reads  output/2003/src/<country>.xml (split), <country>_fm19_compare.json (fm19_lost_fields.py),
           fm19_save_persons.json (fm19_save_reader.py), the FM19 XML
    writes output/2003/fm24/<country>_fm24_final.xml: the country file's port records (history in the FM24
           row form) + the layer, one XML to open over the default FM24 database; --layer-only: the layer alone

Contents (user, 2026-12-06):
  1. dates +1 year: FM23 starts in 2022, FM24 in 2023; every person date the port sets (last record of each
     date property, not 1900) is written again one year later - the record itself is copied, only the year
     changes, so the format is one FM24 already reads. History join / leaving dates are real dates: untouched.
  2. fields the port lost, from the FM19 database (MadScientistFM), only where the FM23 port has no value
     (docs/case-studies/2003-04/merge_rules.md; report fm19_lost_fields.py): career history up to 2002/03, weight, contract
     end, squad / preferred number, caps (senior, U21), hidden attributes (consistency, dirtiness, important
     matches, injury proneness, versatility), wage; personality only for persons the port created (no FM24
     person behind them), and only where no game has him (layer/personality.py).
     - value set in the FM19 XML → the MadScientist's record copied (uid → the FM23 person, dates + 5 years:
       FM19 starts in 2018); FM24 reads FM19-version records (the FM19 file opens in the FM24 editor)
     - value only in the FM19 save → a record of the same property from the FM23 file used as the template
     - history: rows of the FM19 save (person_builder rows, converted with the FM24 rules verified in the
       2001/02 imports); FM23-base persons get a clear first (their FM24 base history runs to 2023); persons
       without an FM19 block: the FM23 day-one save's block (fm23_history.py → <country>_fm23_history.json)
  3. achievements up to the season before the retro season from the FM19 save (see main: FM23-base persons
     whose achievements the port edits are cleared and rebuilt; port-created persons get rows added)
  4. divisions: Cdvi records to the 2003/04 rosters of reference/2003/rosters/<country>.json (division_records)
  5. records of base persons absent from the FM23 base that the port re-created are dropped (fm23_history.py →
     <country>_orphans.json; they revived FM24's base person next to the re-creation: duplicates)
  7. identity of the FM24-base persons (names, nationality, birth city) the merge would lose (fm24_identity.py)
  6. club league history: FM24's rows of seasons >= 2003/04 deleted (fm24_club_history.py → <country>_fm24_club_history.json)
Not yet: deletes of FM24-only persons (competition history: comp_history_records).
"""

import collections
import json
import os
import re
import sys

from fmretro import db_profile as DB
from fmretro import record_ids
from fmretro.record_ids import new_record_id
from retro2003 import attributes
from retro2003 import cm0304_clubs
from retro2003.layer.port_base import (Port, achievements, careers_the_port_deletes, dates_one_year_later, fm13_history, fm19_careers,
                                       fm19_wages, lost_fields, persons_of_type_5, read_port)
from retro2003.layer.records import ADDR_ID, FOOTER, HEADER, MULT, PLHS_ID, UID_RE, from_template, prop_id
from retro2003.layer.lists import persons_last
from retro2003.layer.created_legends import created_as_favourites
from retro2003.layer import one_career
from retro2003.layer.positions import natural_position_first, without_positions_of_non_players
from retro2003.layer.declared import declare_players, fm24_second_nations
from retro2003.layer.favourite_clubs import fm24_clubs, most_recent
from retro2003.layer.moves import fm19_moves, lost_in_the_port
from retro2003.layer.personality import games, one_game_personality
from retro2003.layer.career_gaps import fill_career_gaps
from retro2003.layer.installed_careers import complete_careers
from retro2003.layer.shifted_years import right_years
from retro2003.layer.careers import cm0304_careers, fm13_careers_of_empty, fm13_careers_of_late, installed_clubs
from retro2003.layer.port import creation_first, lost_contracts, port_file, port_record
from retro2003.layer.persons import ORPHAN_ABSENT
from retro2003.layer.identity import create_absent_persons, fix_person_refs, fix_surnames, identity_records, persons_without_creation
from retro2003.layer.duplicates import merge_orphan_duplicates, merge_port_duplicates
from retro2003.layer.overlay import birth_dates, fm13_records, future_coaches, missing_birth_dates
from retro2003.layer.club_lists import club_relation_records, drop_rewritten, legend_records
from retro2003.layer.clubs import (clear_finance_lists, club_history_records, club_nulls, club_record_nulls, comp_history_records,
                                   division_records, drop_extinct_roster_clubs, extinct_records, rebuild_kits)
from retro2003.layer.colours import colours_in_fm24_order
from retro2003.layer.refused_edits import in_an_order_the_editor_takes, without_refused
from retro2003.layer.staff_jobs import complete_jobs
from retro2003.layer.lost_clubs import players_at_their_club
from retro2003.layer.person_lists import (career_plan_deletes, existing_created_clears, fix_person_lists, fixed_achievement_deletes,
                                          ops_that_cannot_apply, port_person_refs, ptyp_first, repeated_history_sets, trained_at_known_clubs)
from retro2003.layer.affiliations import drop_later_lists, reserve_team_links
from retro2003.layer.base_lists import (days_in_nation_clears, deletes_only_lists_to_clear, drop_low_reputations, drop_ops_on_empty_lists,
                                        favourite_club_duplicates, fm24_list_clears, language_ops_after_clear, retired_number_deletes)
from retro2003.layer.references import (csrs_fm19_base_ops, drop_foreign_refs, late_person_refs_last, lists_of_deleted, nation_records,
                                        national_history_deletes, olvl_large_refs, rivals_unchanged, successor_refs)
from retro2003.layer.fields import (attribute_reset, contract_ends, contract_expiry_odvl, contract_leftovers, drop_impossible_body,
                                    fill_lost_fields, missing_ability, pa_below_ca, positions_complete, save_attributes, unit_weights,
                                    typed_feet)
from retro2003.layer.second_nations import second_nations, without_repeated_blank_sets
from retro2003.layer.checks import club_check, free_absent_club_persons, mancini_venezia, manual_edits, person_check, refused_records

CHST_ID = str(int.from_bytes(b"chst", "big"))
NRCJ_ID = str(int.from_bytes(b"NRCJ", "big"))


def single_file(country: str, country_xml: str, port: Port, out: list, olvl19: dict, layer_cleared: set, ach_cleared: set,
                stats: collections.Counter) -> list:
    templates, deleted = port.templates, port.deleted
    # the single file (user 2026-12-06: XMLs are opened over the default FM24 database, no .fmf first):
    # the country file's port records, history in the FM24 row form, then the layer (last record wins)
    base = [port_record(r, olvl19, layer_cleared, stats, ach_cleared, deleted) for r in port_file(country_xml)]
    base = lost_contracts(creation_first([r for r in base if r], stats), stats)
    chst, chst_comps, chst_manual = comp_history_records(country, stats)
    n = len(base)
    base = [r for r in base if not (f'<unsigned id="property" value="{CHST_ID}"/>' in r
                                    and int(UID_RE.search(r).group(1)) in chst_comps)]
    stats["competition history: port deletes replaced"] = n - len(base)
    base, clhs = club_history_records(country, base, stats)
    stats["port records"] = len(base)
    stats["port history records → FM24 form"] = sum(1 for r in base if PLHS_ID in r[:300])
    out = ptyp_first(country, fix_person_lists(base + out, stats), templates.get("Ptyp", (0, None))[1], stats)
    divs, sizes = division_records(country, country_xml, stats)
    out += divs + chst + clhs
    for c, r in chst_manual:
        print(f"competition history, delete by hand: competition {c} {r['chsy']}/{r['chey']} "
              f"(FM24 row not fully known: places {r['pla']})")
    print("expected clubs per division (B teams counted where FM24 has them):",
          ", ".join(f"{k} {n}" for k, n in sizes.items()))
    return out


def test_file(country: str, country_xml: str, port: Port, out: list, olvl19: dict, layer_cleared: set, ach_cleared: set,
              stats: collections.Counter) -> tuple[list, str]:
    """--club / --uids: the records of a few persons only → the records, the path of the file."""
    last, templates, deleted = port.last, port.templates, port.deleted
    club = int(sys.argv[sys.argv.index("--club") + 1]) if "--club" in sys.argv else None
    squad = set()
    if "--uids" in sys.argv:          # person ids or uids (id x MULT for base persons)
        for x in sys.argv[sys.argv.index("--uids") + 1].split(","):
            squad.add(int(x) * MULT if int(x) < 2 ** 32 else int(x))
    for (u, prop), r in last.items():
        if club is not None and prop == "Pcti" and u not in deleted:
            m = re.search(r'<record id="new_value">.*?<(integer|large) id="Ttea" value="(\d+)"', r, re.S)
            if m and (int(m.group(2)) if m.group(1) == "integer" else int(m.group(2)) // MULT) == club:
                squad.add(u)
    base = []
    for r in port_file(country_xml):
        uids = [int(x) for x in re.findall(r'<large id="db_unique_id" value="(\d+)"', r)]
        if uids and uids[-1] in squad and ('<integer id="database_table_type" value="1"/>' in r[:120]
                                            or 'value="1094992978"' in r):
            r = port_record(r, olvl19, layer_cleared, stats, ach_cleared, deleted)
            if r:
                base.append(r)
    layer = [r for r in out if int(re.search(r'db_unique_id" value="(\d+)"', r).group(1)) in squad]
    out = ptyp_first(country, fix_person_lists(base + layer, stats), templates.get("Ptyp", (0, None))[1], stats)
    path = DB.out(f"{country}_{club}_test_fm24.xml" if club is not None else f"{country}_uids_test_fm24.xml")
    print(f"test file: {len(squad)} persons ({'club ' + str(club) if club is not None else '--uids'}), {len(base):,} port records + "
          f"{len(layer):,} layer records")
    return out, path


def rules(country: str, out: list, wage19: dict, stats: collections.Counter) -> list:
    """Every rule of the layer over the records, in the order that decides which one wins."""
    # base persons absent from the FM23 base that the port re-created (fm23_history.py → <country>_orphans.json):
    # their records revived FM24's base person next to the port's re-creation (duplicates: Roque Junior,
    # Pelizzoli - user 2026-12-10) → every record of theirs dropped
    po = DB.src(f"{country}_orphans.json")
    if os.path.exists(po):
        gone = {int(k) * MULT for k in json.load(open(po, encoding="utf-8"))["replaced"]}
        n = len(out)
        # person records only: entity ids are shared across tables (orphan person 1157 = club Perugia 1157,
        # whose Serie A Cdvi was dropped - Serie A 19 / Serie C Girone B 21, user's merge 2026-12-14)
        out = [r for r in out if not (int(UID_RE.search(r).group(1)) in gone
                                      and '<integer id="database_table_type" value="1"/>' in r[:120])]
        stats["records of base persons the port re-created (orphans) dropped"] = n - len(out)
    po_ = DB.src(f"{country}_orphans.json")
    if os.path.exists(po_):
        ORPHAN_ABSENT.update(int(k) for k in json.load(open(po_, encoding="utf-8")).get("absent", {}))
    out = [contract_expiry_odvl(r, stats) for r in out]
    # recommended-CA job (NRCJ) on port-created persons: rejected by FM24 in the editor's own form (Lippi,
    # Sonzogni; same record works on Zanetti, sample above) - an editor helper field, the value stays: dropped
    n = len(out)
    out = [r for r in out if not (f'property" value="{NRCJ_ID}"' in r[:400]
                                  and int(UID_RE.search(r).group(1)) % MULT)]
    stats["recommended-CA job of created persons dropped"] = n - len(out)
    out += identity_records(country, out, stats)
    out = fix_surnames(out, stats)
    out = merge_orphan_duplicates(country, out, stats)          # after the names: base targets get theirs there
    out = merge_port_duplicates(out, stats)
    out = create_absent_persons(country, out, stats)
    out = persons_without_creation(country, out, stats)
    out = drop_ops_on_empty_lists(out, stats)
    out += nation_records(country, stats)
    out += national_history_deletes(country, stats)
    out = rivals_unchanged(successor_refs(country, out, stats), stats)
    out = olvl_large_refs(out, stats)
    out = csrs_fm19_base_ops(out, stats)
    out += extinct_records(country, stats)
    out = fix_person_refs(out, stats)
    out = drop_foreign_refs(out, stats)
    out = deletes_only_lists_to_clear(out, stats)
    out = reserve_team_links(country, drop_later_lists(out, stats), stats)
    # clear_emptied_lists (port deletes of Cafl / Coin / CSrs → one clear): REVERTED, user 2026-12-12 - row
    # deletes as the port writes them (the port never clears; failures of rows FM24 differs on stay)
    out += clear_finance_lists(country, out, stats)
    out += club_nulls(country, out, stats)
    out += club_record_nulls(country, out, stats)
    pilot, trust = one_career.way(country, sys.argv)
    seen, early = one_career.for_the_lists(country, out) if pilot else ([], None)      # careers the lists of the clubs see, not written yet
    if not pilot:
        out += cm0304_careers(country, out, stats)
        out += fm13_careers_of_empty(country, out, stats)
    legends = legend_records(country, out + seen, stats)       # written at the end
    out += attribute_reset(country, out, stats)
    out += save_attributes(country, out, stats)
    out = drop_impossible_body(out, stats)
    out = typed_feet(out, stats)
    out = drop_extinct_roster_clubs(country, out, stats)
    out = fm13_records(country, out, stats)
    out = fm19_moves(out, stats, lost_in_the_port(country))
    out += future_coaches(country, out, stats)
    out = positions_complete(country, out, stats)
    out = favourite_club_duplicates(country, out, stats)
    out += days_in_nation_clears(country, out, stats)
    out = existing_created_clears(out, stats)
    out = fm24_list_clears(country, out, stats)
    out = language_ops_after_clear(out, stats)
    out = ops_that_cannot_apply(out, stats)
    out = trained_at_known_clubs(out, installed_clubs(), stats)         # after successor_refs, which gives some a club FM24 has
    out = fixed_achievement_deletes(port_person_refs(out, stats), stats)
    out = free_absent_club_persons(country, out, stats)
    out = unit_weights(country, out, stats)
    out = mancini_venezia(out, stats)
    out = missing_birth_dates(out, stats)               # before the balancing, which needs the age
    out = repeated_history_sets(out, stats)
    out = career_plan_deletes(out, stats)
    out = rebuild_kits(country, colours_in_fm24_order(out, stats), stats)
    out = in_an_order_the_editor_takes(without_refused(out, stats), stats)
    out = cm0304_clubs.complete(country, out, stats)
    out = fill_lost_fields(country, out, stats)
    out = fm24_clubs(out, stats, most_recent(country))
    out = one_game_personality(out, stats, games(country))              # over the original's, which fill_lost_fields completes
    out = missing_ability(out, stats)                                   # before the balancing, which reads both
    out = attributes.repair(country, out, stats, prop_id, from_template, ADDR_ID)
    if "--balance-players" in sys.argv:                 # optional extra, off by default
        from extras.player_balancing.balance import balance
        out = balance(country, out, stats, prop_id, from_template, ADDR_ID)
    out = drop_low_reputations(country, out, stats)
    out = players_at_their_club(country, complete_jobs(country, out, stats), stats)
    out = contract_leftovers(out, wage19, stats)
    out = without_repeated_blank_sets(second_nations(country, out, stats), stats)
    out = refused_records(out, stats)
    out = birth_dates(out, stats)
    out = contract_ends(out, stats)
    out = pa_below_ca(out, stats)
    out = declare_players(out, stats, fm24_second_nations(country))                  # after every rule that writes caps or a second nation
    out = manual_edits(country, out, stats)            # last: the user's editor values win
    out = natural_position_first(without_positions_of_non_players(out, stats), stats)
    out = late_person_refs_last(lists_of_deleted(out, stats), stats)
    anew = club_relation_records(country, out + seen, stats)[len(out) + len(seen):] + legends
    anew = created_as_favourites(anew, stats)
    out = drop_rewritten(out, anew, stats) + anew                         # last: they name the persons of the file
    # after the clubs' lists: youth rows without a game would make a legend of who came later as a player (Iniesta, 1996)
    if pilot:
        out += one_career.decide(country, out, stats, trust, early)
    else:
        out += right_years(country, out, stats)                           # before the sources' seasons, compared year by year
        out += fm13_careers_of_late(country, out, stats)
        out += fill_career_gaps(country, out, stats)
        out += complete_careers(country, out, stats)
    out = persons_last(out, stats)
    out = retired_number_deletes(country, stats) + out                   # first: before any person record
    return out


def main():
    if len(sys.argv) < 2 or DB.NAME != "2003":
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    record_ids.restart(country)                # the same code and data give the same file
    country_xml = DB.src(f"{country}.xml")
    compare = json.load(open(DB.src(f"{country}_fm19_compare.json"), encoding="utf-8"))
    save19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))

    port = read_port(country_xml)
    last, deleted = port.last, port.deleted
    out, stats = [], collections.Counter()
    persons_of_type_5(last, save19, deleted, out, stats)
    dates_one_year_later(last, deleted, out, stats)
    olvl19, wage19 = lost_fields(compare, port, out, stats)
    fm19_wages(compare, last, deleted, wage19, out, stats)
    fm13_hist = fm13_history(country)
    layer_cleared = fm19_careers(country, compare, save19, deleted, fm13_hist, out, stats)
    careers_the_port_deletes(country, port, layer_cleared, fm13_hist, out, stats)
    ach_cleared = achievements(country, compare, save19, port, out, stats)

    path = DB.out(f"{country}_fm24_final.xml")
    if "--layer-only" in sys.argv:
        path = DB.out(f"{country}_layer_fm24.xml")
    elif "--club" not in sys.argv and "--uids" not in sys.argv:
        out = single_file(country, country_xml, port, out, olvl19, layer_cleared, ach_cleared, stats)
    if "--club" in sys.argv or "--uids" in sys.argv:
        out, path = test_file(country, country_xml, port, out, olvl19, layer_cleared, ach_cleared, stats)
    out = rules(country, out, wage19, stats)
    person_check(country, out)
    club_check(country, out)
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEADER)
        for r in out:
            f.write(r + "\n")
        f.write(FOOTER)
    for k, n in sorted(stats.items()):
        print(f"  {k}: {n:,}")
    print(f"{len(out):,} records → {path}")


if __name__ == "__main__":
    main()
