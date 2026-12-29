"""Rules of the FM24 layer (retro2003/fm24_layer.py). Each one comes from a case seen in the editor or in the game."""
import collections
import json
import re
import unittest
from unittest import mock

from fmretro import db_profile as DB
from retro2003.layer.affiliations import lost_links, reserve_team_links
from retro2003.layer.base_lists import retired_number_deletes
from retro2003.layer.club_lists import club_relation_records
from retro2003.layer.clubs import drop_extinct_roster_clubs
from retro2003.layer.fields import contract_ends, pa_below_ca
from retro2003.layer.overlay import birth_dates, coach_group, fm08_fill, future_coaches, of_the_file
from retro2003.layer.persons import FM13_SHIFT
from retro2003.layer.port import port_record
from retro2003.layer.careers import history_rows
from retro2003.layer.positions import editor_positions, positions_of_2003
from retro2003.layer.lists import merged_lists, replay_history
from retro2003.layer.records import port_history_to_fm24, shift_new_value_date, to_fm24
from retro2003.silent_check import relations_against_the_rule, retired_numbers_that_stay
from tests import records as S

PERSON = 34317922574396408


def new_side(record):
    return record.split('<record id="olvl">')[0].split('<record id="odvl">')[0]


class ReserveTeams(unittest.TestCase):
    """Barcelona (1708) lost Barcelona B (1668) with the clear of its affiliations (user, 2026-12-27)."""
    LINKS = [{"club": 1708, "team": 1668, "type": 4, "start": None, "options": ["frly", "perm"]},
             {"club": 1708, "team": 67051280, "type": 5, "start": 2009, "options": []}]

    def setUp(self):
        clear = S.changed(S.SUSPENSIONS_CLEARED, 1708 * S.MULT, "Cafl", old='table_type" value="1"', new='table_type" value="3"')
        self.source_clear = clear
        self.our_clear = re.sub(r'id="version" value="\d+"', 'id="version" value="3569"', clear)

    def run_on(self, function, *args):
        with S.SourceFolder({"spain_fm24_club_links.json": self.LINKS}):
            return function("spain", *args)

    def test_linked_again_after_our_clear(self):
        out = self.run_on(reserve_team_links, [self.our_clear], collections.Counter())
        self.assertEqual(len(out), 1 + 5)                               # empty row, club, two options, type; the link of 2009 stays out
        self.assertIn(f'<large id="Cclu" value="{1668 * S.MULT}"/>', new_side(out[2]))
        self.assertIn('<null id="affl"/>', out[2])
        self.assertIn('<integer id="value" value="4"/>', new_side(out[-1]))
        self.assertIn('<boolean id="frly" value="true"/>', out[-1])
        self.assertEqual(self.run_on(lost_links, out), [])

    def test_clear_of_the_source_stays(self):
        self.assertEqual(self.run_on(reserve_team_links, [self.source_clear], collections.Counter()), [self.source_clear])

    def test_check_reports_the_lost_link(self):
        self.assertEqual(self.run_on(lost_links, [self.our_clear]), self.LINKS[:1])
        self.assertEqual(self.run_on(lost_links, []), [])


class ExtinctClubs(unittest.TestCase):
    """Clubs of Spain's divisions (reference/2003/rosters/spain.json) the port marks extinct."""

    def test_mark_dropped(self):
        self.assertEqual(drop_extinct_roster_clubs("spain", [S.EXTINCT], collections.Counter()), [])

    def test_mark_the_port_takes_back_stays(self):
        records = [S.EXTINCT, S.NOT_EXTINCT, S.AFFILIATION_EDITED]
        self.assertEqual(drop_extinct_roster_clubs("spain", records, collections.Counter()), records)


class RetiredNumbers(unittest.TestCase):
    """The merge deletes FM24's honoree first (Maldini 3 and Javier Zanetti 4 were blocked in Italy's game, 2026-12-28)."""
    MALDINI, INTER, MILAN = 45, 1135, 1099

    def rows(self):
        with S.SourceFolder({"empty_db_deleted.json": [self.MALDINI, 811, 703963, 7931]}):
            out = retired_number_deletes("italy", collections.Counter())
        return {club: [r for r in out if f'"db_unique_id" value="{club * S.MULT}"' in r] for club in (self.INTER, self.MILAN, 1111)}

    def test_every_number_goes(self):
        inter = self.rows()[self.INTER]
        self.assertEqual(len(inter), 1)
        self.assertIn('<integer id="lsop" value="3"/>', inter[0])

    def test_a_number_stays(self):
        """Baresi's 6 stays, so the rows of Milan are deleted one by one, as the merge leaves them."""
        rows = self.rows()
        self.assertEqual([re.search(r'rsnn" value="(\d+)"', r)[1] for r in rows[self.MILAN]], ["3", "9", "21"])
        for r in rows[self.MILAN] + rows[1111]:                                 # Bologna's 10 never named anybody
            self.assertIn('<integer id="lsop" value="2"/>', r)
            self.assertIn('<null id="rsnp"/>', r)

    def test_check_finds_the_old_form(self):
        new = self.rows()[self.MILAN][0]
        old = new.replace('<null id="rsnp"/>', f'<record id="rsnp"><large id="Pers" value="{self.MALDINI * S.MULT}"/></record>')
        self.assertEqual(retired_numbers_that_stay([new, old], {self.MALDINI}), [(self.MILAN, 3)])


class FutureCoaches(unittest.TestCase):
    """Players of 2003/04 who coach later. Luis Enrique (1123): no job in FM13, manager in FM24, 29 staff attributes in FM13."""
    MANAGER, SCOUT = 16, 14
    LUIS_ENRIQUE = {"dob": "1970-05-08", "staff": {"NDat": 18, "NDmn": 15, "Ncra": 140, "Npta": 165}}

    def group(self, job24, **changes):
        return coach_group({**self.LUIS_ENRIQUE, **changes}, job24)[0]

    def test_job_of_fm24(self):
        self.assertEqual(self.group(self.MANAGER), "A")
        self.assertEqual(self.group(self.MANAGER, dob="1974-01-01"), "B")
        self.assertEqual(self.group(self.MANAGER, staff={"NDat": 18}), "B")
        self.assertEqual(self.group(self.SCOUT), "C")
        self.assertIsNone(self.group(None))

    def test_job_of_fm13_first(self):
        self.assertEqual(self.group(self.SCOUT, job=self.MANAGER), "A")
        self.assertEqual(self.group(self.MANAGER, job=self.SCOUT), "C")
        self.assertEqual(self.group(self.MANAGER, job=1), "A")            # 1 = player: no job yet

    def test_records(self):
        sources = {"spain_fm13.json": {"1123": self.LUIS_ENRIQUE}, "spain_fm24_jobs.json": {"1123": {"job": self.MANAGER}}}
        with S.SourceFolder(sources), mock.patch("retro2003.layer.overlay.save_type", return_value=2):
            records = future_coaches("spain", [], collections.Counter())
        got = {int(re.search(r'id="property" value="(\d+)"', r)[1]).to_bytes(4, "big").decode(): S.new_value(r) for r in records}
        self.assertEqual(got, {"Ptyp": "3", "NDat": "18", "NDmn": "15", "Ncra": "140", "Npta": "165", "PPmn": "20"})


class ClubRelations(unittest.TestCase):
    """Favourite / disliked persons of the clubs. Diego Simeone (707720), at Atletico (1687) in 2003/04, coach later: FM24 has him disliked at
    Athletic (1664), where he never played, nor at a rival."""
    SIMEONE, ATLETICO, ATHLETIC = 707720 * S.MULT, 1687, 1664
    ROW = {"person": 707720, "leve": 75, "perm": False, "rrea": 0, "rnsp": False, "name": "Diego Simeone", "common": None, "birth_year": 1970}
    SOURCES = {"spain_fm13_careers.json": {}, "spain_fm24_club_relations.json": {
        "rows": [{**ROW, "club": ATHLETIC, "list": "Cdsp"}, {**ROW, "club": ATLETICO, "list": "Cfvp", "leve": 100}],
        "rivals": {"1664": {"1688": 75, "1685": 85}, "1687": {"1736": 100}}, "seasons": {}}}

    def person(self, ptyp):
        return [S.number(self.SIMEONE, "Ptyp", ptyp), S.text(self.SIMEONE, "Pfna", "Diego"), S.text(self.SIMEONE, "Psna", "Simeone"),
                S.changed(S.CONTRACT, self.SIMEONE, old='value="43204872"', new=f'value="{self.ATLETICO}"')]

    def named(self, ptyp):
        """The lists that name him after the rule: {(club, list)}."""
        with S.SourceFolder(self.SOURCES):
            lists, _ = merged_lists(club_relation_records("spain", self.person(ptyp), collections.Counter()))
        return {(int(club) // S.MULT, prop) for (club, prop), rows in lists.items() for r in rows if r["person"] == self.SIMEONE}

    def test_player_and_coach_is_a_player(self):
        favourite, disliked = (self.ATLETICO, "Cfvp"), (self.ATHLETIC, "Cdsp")
        self.assertEqual(self.named(2), {favourite})
        self.assertEqual(self.named(3), {favourite})
        self.assertEqual(self.named(1), {favourite, disliked})             # a coach keeps the row

    def test_found_in_a_finished_file(self):
        with S.SourceFolder(self.SOURCES):
            finished = club_relation_records("spain", self.person(1), collections.Counter())
            self.assertEqual(relations_against_the_rule("spain", finished), [])
            finished[0] = S.number(self.SIMEONE, "Ptyp", 3)
            found = relations_against_the_rule("spain", finished)
        self.assertEqual([(int(club) // S.MULT, prop, u) for club, prop, u in found], [(self.ATHLETIC, "Cdsp", self.SIMEONE)])


class Fm24Form(unittest.TestCase):
    """docs/formats/editor_xml.md, "FM24 record rules" of CLAUDE.md."""

    def test_reference_is_uid_and_dbid(self):
        new = new_side(to_fm24(S.CONTRACT))
        self.assertIn(f'<large id="Ttea" value="{43204872 * S.MULT}"/>', new)
        self.assertIn('<integer id="DBID" value="43204872"/>', new)

    def test_old_value_has_no_dbid(self):
        old = to_fm24(S.CONTRACT).split('<record id="odvl">')[1]
        self.assertIn(f'<large id="Ttea" value="{2208 * S.MULT}"/>', old)
        self.assertNotIn("DBID", old)

    def test_version(self):
        self.assertIn('<integer id="version" value="3569"/>', to_fm24(S.CONTRACT))

    def test_history_row_has_the_columns_of_fm24(self):
        """Emerson: without trib, join and leaving the old value names no row and the set fails."""
        old = port_history_to_fm24(S.HISTORY_CLUB).split('<record id="olvl">')[1]
        self.assertRegex(old, r'id="onln" value="false"/>\s*<boolean id="trib" value="false"/>')
        for column in ("join", "leaving"):
            self.assertIn(f'<date id="{column}" day="1" month="1" year="1900" time="0"/>', old)

    def test_history_keeps_its_year(self):
        self.assertIn('<integer id="year" value="2002"/>', port_history_to_fm24(S.HISTORY_CLUB))


class Dates(unittest.TestCase):
    def test_new_value_only(self):
        record = shift_new_value_date(S.CONTRACT_END, 1)
        self.assertIn('<date id="new_value" day="30" month="6" year="2024"', record)
        self.assertIn('<date id="odvl" day="1" month="1" year="1900"', record)

    def test_1900_is_no_date(self):
        empty = S.date(PERSON, "Pcex", 1900, 1, 1)
        self.assertEqual(shift_new_value_date(empty, 1), empty)

    def test_contract_that_ends_before_the_game_starts(self):
        """Paul Groves, Grimsby: without a club on the first day."""
        out = contract_ends([S.date(PERSON, "Pcex", 2023, 5, 31), S.date(PERSON, "Pcex", 2023, 7, 1)], collections.Counter())
        self.assertIn('day="31" month="5" year="2024"', out[0])
        self.assertIn('day="1" month="7" year="2023"', out[1])


class PortRecords(unittest.TestCase):
    def port(self, record, **more):
        self.stats = collections.Counter()
        return port_record(record, {}, set(), self.stats, **more)

    def test_dropped(self):
        """A weight of 0 (Kallon, Martins) and the clear of an empty suspension list (Comotto)."""
        self.assertIsNone(self.port(S.WEIGHT_0))
        self.assertIsNone(self.port(S.SUSPENSIONS_CLEARED))

    def test_real_weight_stays(self):
        self.assertEqual(S.new_value(self.port(S.changed(S.WEIGHT_0, value=74))), "74")

    def test_changes_of_a_deleted_person(self):
        self.assertIsNone(self.port(S.CONTRACT, deleted={PERSON}))
        self.assertIsNotNone(self.port(S.CONTRACT, deleted={PERSON + 1}))

    def test_creation_of_a_deleted_person(self):
        self.assertIsNone(self.port(S.CREATION, deleted={808494433944894468}))

    def test_club_of_the_same_id_stays(self):
        """Persons and clubs share the uid formula: the table decides."""
        club = S.changed(S.CONTRACT, old='database_table_type" value="1"', new='database_table_type" value="3"')
        self.assertIsNotNone(self.port(club, deleted={PERSON}))

    def test_second_nation(self):
        """Lassissi: a blank row starts at ntin 80, so a set 80 → 0 goes before the port's; "info" is "ntin"."""
        rows = self.port(S.SECOND_NATION).split("</record>\n\t\t<record>")
        self.assertEqual(len(rows), 2)
        self.assertIn('<integer id="ntin" value="80"/>', rows[0])
        self.assertIn('<integer id="ntin" value="0"/>', rows[1])
        self.assertIn('<integer id="Nnat" value="769"/>', rows[1])
        self.assertNotIn('id="info"', "".join(rows))


class Values(unittest.TestCase):
    def pa(self, ca, pa):
        out = pa_below_ca([S.number(PERSON, "PCAB", ca), S.number(PERSON, "PPAB", pa)], collections.Counter())
        return S.new_value(out[1])

    def test_pa_below_ca(self):
        """John Filan: CA 128 and PA 127, the game drew 154."""
        self.assertEqual(self.pa(128, 127), "128")
        self.assertEqual(self.pa(128, 140), "140")

    def test_drawn_pa_stays(self):
        self.assertEqual(self.pa(100, -9), "-9")

    def test_birth_date_by_hand(self):
        davies = 21874309008622156
        out = birth_dates([S.date(davies, "Pdob", 1999, 12, 17), S.date(PERSON, "Pdob", 1999, 12, 17)], collections.Counter())
        self.assertIn(f'day="17" month="12" year="{1984 + FM13_SHIFT}"', out[0])
        self.assertIn('year="1999"', out[1])


class InjuryProneness(unittest.TestCase):
    """FM13's for those born in 1984 or later, FM 2008's for the others (user 2026-12-23), by the corrected birth date."""

    def value(self, key, born, fm13, fm08, match=None, confirmed=None):
        data = {key: {"dob": born, "match": match, "hidden": {"PDij": fm13, "PDcy": 10}}}
        other = {key: {"dob": confirmed, "dob_confirmed": bool(confirmed), "hidden": {"PDij": fm08}}}
        with S.SourceFolder({"italy_fm08.json": other, "italy.xml": ""}):
            return fm08_fill("italy", data, collections.Counter(), [])[key]["hidden"]["PDij"]

    def test_veteran(self):
        self.assertEqual(self.value("1", "1978-01-28", 17, 10), 10)                      # Buffon

    def test_young(self):
        self.assertEqual(self.value("2", "1987-06-24", 5, 14), 5)                        # Messi

    def test_birth_date_corrected_by_hand(self):
        self.assertEqual(self.value("21874309008622156", "1979-12-17", 14, 10, "confirmed"), 14)               # Andrew Davies

    def test_birth_date_two_databases_agree_on(self):
        self.assertEqual(self.value("2247830093377740071", "1983-09-08", 6, 2, "confirmed", "1984-08-09"), 6)  # Paul Gallagher


class ReadersPersons(unittest.TestCase):
    def test_person_who_left_the_country_gets_no_records(self):
        """Belozorov (Spartak Moscow) was in FM13's data of Spain, read from the file built before (2026-12-27)."""
        stats = collections.Counter()
        data = {"1187134528807402873": {"fm13_id": 478741}, str(PERSON): {"fm13_id": 1}, "101": {"fm13_id": 2}}
        out = [S.changed(S.WEIGHT_0, PERSON), S.changed(S.WEIGHT_0, 101 * S.MULT)]
        self.assertEqual(set(of_the_file(data, out, stats)), {str(PERSON), "101"})
        self.assertEqual(sum(stats.values()), 1)


class Positions(unittest.TestCase):
    def positions(self, *rows):
        return {f: v for f, v in editor_positions(rows).items() if v > 1}

    def test_created_player_is_a_centre_back(self):
        self.assertEqual(self.positions(), {"Pdce": 20})

    def test_natural_position_takes_it_away(self):
        self.assertEqual(self.positions(("Pace", 20)), {"Pace": 20})

    def test_centre_back_lowered_too_early(self):
        """Without another natural position the editor does not take the lower value."""
        self.assertEqual(self.positions(("Pdce", 1)), {"Pdce": 20})

    def test_goalkeeper(self):
        self.assertEqual(self.positions(("Pgoa", 20)), {"Pgoa": 20})

    def test_2003_when_fm2008_supports_it(self):
        own, fm13 = {"Pmce": 20, "Pamc": 16, "Pdce": 15}, {"Pace": 20, "Pamc": 15}
        got = positions_of_2003(own, fm13, {"Pmce": 18, "Pamc": 15})
        self.assertEqual({f: v for f, v in got.items() if v}, {"Pmce": 20, "Pamc": 16, "Pdce": 14})

    def test_fm13_stays_without_support(self):
        self.assertIsNone(positions_of_2003({"Pmce": 20}, {"Pace": 20}, {"Pace": 20}))
        self.assertIsNone(positions_of_2003({"Pmce": 20}, {"Pmce": 20}, {"Pmce": 20}))


class History(unittest.TestCase):
    def rows(self, *years):
        row = {"Ttea": 1100, "competition": 32, "apps": 10, "goals": 1, "flag": 0}
        return history_rows([{**row, "year": y} for y in years], DB.SEASON_END_YEAR)

    def test_order_within_a_year(self):
        self.assertEqual([(r["year"], n) for r, n in self.rows(2001, 2002, 2002)], [(2001, 0), (2002, 1), (2002, 2)])

    def test_nothing_after_the_retro_season(self):
        self.assertEqual([r["year"] for r, _ in self.rows(2003, 2004, 2010)], [2003])

    def replay(self, *records):
        return replay_history([port_history_to_fm24(r) for r in records])

    def test_replay(self):
        add = S.changed(S.SUSPENSIONS_CLEARED, prop="Plhs", old='id="lsop" value="3"', new='id="lsop" value="0"')
        got = self.replay(add, S.HISTORY_CLUB)
        self.assertEqual([(r["year"], r["clid"]) for r in got], [("2002", str(1178 * S.MULT))])
        self.assertEqual(self.replay(add, S.HISTORY_CLUB, S.HISTORY_CLUB), got)       # the second one names no row: nothing happens


class Reference(unittest.TestCase):
    """reference/2003/: errors in the data the build would not report."""
    COUNTRIES = ("italy", "spain", "brazil", "england", "argentina", "germany", "france", "portugal")

    def load(self, country):
        with open(DB.ref("rosters", f"{country}.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_club_in_one_division_and_one_country(self):
        clubs = collections.Counter(int(c) for country in self.COUNTRIES for d in self.load(country)["target"].values() for c in d)
        self.assertGreater(len(clubs), 400)
        self.assertEqual([c for c, n in clubs.items() if n > 1], [])

    def test_confirmed_pairs_name_each_person_once(self):
        from retro2003.fm13_db_reader import confirmed_matches
        for country in self.COUNTRIES:
            pairs = confirmed_matches(country)
            twice = [p for p, n in collections.Counter(pairs.values()).items() if n > 1]
            self.assertEqual(twice, [], country)


if __name__ == "__main__":
    unittest.main()
