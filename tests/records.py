"""
records.py
Records of the 2003/04 port, copied from the split file of Italy, for the tests: the real form is what breaks a rule.
changed() gives one of them another person or value.
"""
import json
import os
import re
import tempfile
import warnings
from unittest import mock

from fmretro import db_profile as DB

MULT = 2 ** 32 + 1

CONTRACT = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="34317922574396408"/>
\t\t\t<unsigned id="property" value="1348695145"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="Ttea" value="43204872"/>
\t\t\t</record>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="341388797"/>
\t\t\t<record id="odvl">
\t\t\t\t<unsigned id="id" value="1868854892"/>
\t\t\t\t<integer id="Ttea" value="2208"/>
\t\t\t</record>
\t\t</record>"""

CONTRACT_DELETED = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="3011124262515354"/>
\t\t\t<unsigned id="property" value="1348695145"/>
\t\t\t<null id="new_value"/>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="516804050"/>
\t\t\t<record id="odvl">
\t\t\t\t<unsigned id="id" value="1868854892"/>
\t\t\t\t<integer id="Ttea" value="2199"/>
\t\t\t</record>
\t\t</record>"""

CONTRACT_END = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="3028643434119817"/>
\t\t\t<unsigned id="property" value="1348691320"/>
\t\t\t<date id="new_value" day="30" month="6" year="2023" time="0"/>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="377901118"/>
\t\t\t<date id="odvl" day="1" month="1" year="1900" time="0"/>
\t\t</record>"""

CREATION = """\t\t<record>
\t\t\t<integer id="database_table_type" value="55"/>
\t\t\t<large id="db_unique_id" value="4294967297"/>
\t\t\t<unsigned id="property" value="1094992978"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t\t<unsigned id="dcty" value="1"/>
\t\t\t\t<large id="db_unique_id" value="808494433944894468"/>
\t\t\t\t<integer id="nwui" value="1915386886"/>
\t\t\t</record>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="136399378"/>
\t\t\t<boolean id="is_client_field" value="true"/>
\t\t</record>"""

HISTORY_CLUB = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="2163955236042603530"/>
\t\t\t<unsigned id="property" value="1349281907"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1668049252"/>
\t\t\t\t<record id="value">
\t\t\t\t\t<unsigned id="id" value="1986096245"/>
\t\t\t\t\t<integer id="Ttea" value="1178"/>
\t\t\t\t</record>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<integer id="year" value="2002"/>
\t\t\t\t\t<integer id="yror" value="0"/>
\t\t\t\t\t<null id="column_id"/>
\t\t\t\t\t<boolean id="onln" value="false"/>
\t\t\t\t\t<boolean id="ytht" value="false"/>
\t\t\t\t\t<unsigned id="apps" value="4"/>
\t\t\t\t\t<unsigned id="gols" value="0"/>
\t\t\t\t\t<null id="cash"/>
\t\t\t\t\t<null id="divi"/>
\t\t\t\t\t<null id="info"/>
\t\t\t\t\t<integer id="hsfl" value="0"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="424063059"/>
\t\t</record>"""

SECOND_NATION = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="3776994877757627585"/>
\t\t\t<unsigned id="property" value="1347310195"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1851880553"/>
\t\t\t\t<record id="value">
\t\t\t\t\t<unsigned id="id" value="1986096245"/>
\t\t\t\t\t<integer id="Nnat" value="769"/>
\t\t\t\t</record>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<integer id="info" value="0"/>
\t\t\t\t\t<null id="nation"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t\t<integer id="version" value="2959"/>
\t\t\t<integer id="db_random_id" value="890994166"/>
\t\t</record>"""

SUSPENSIONS_CLEARED = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="326463500786848979"/>
\t\t\t<unsigned id="property" value="1348628076"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="lsop" value="3"/>
\t\t\t</record>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="524885515"/>
\t\t</record>"""

WEIGHT_0 = """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="44109314140190"/>
\t\t\t<unsigned id="property" value="1350002035"/>
\t\t\t<integer id="new_value" value="0"/>
\t\t\t<integer id="version" value="2636"/>
\t\t\t<integer id="db_random_id" value="813328579"/>
\t\t\t<integer id="odvl" value="0"/>
\t\t</record>"""


# Málaga B (4212268): the port marks it extinct, takes the mark back and edits its affiliation with Málaga (2096)
EXTINCT = """\t\t<record>
\t\t\t<integer id="database_table_type" value="3"/>
\t\t\t<large id="db_unique_id" value="18091553306199596"/>
\t\t\t<unsigned id="property" value="1130723444"/>
\t\t\t<boolean id="new_value" value="true"/>
\t\t\t<integer id="version" value="2768"/>
\t\t\t<integer id="db_random_id" value="311941651"/>
\t\t\t<boolean id="odvl" value="false"/>
\t\t\t<boolean id="is_client_field" value="true"/>
\t\t</record>"""
NOT_EXTINCT = """\t\t<record>
\t\t\t<integer id="database_table_type" value="3"/>
\t\t\t<large id="db_unique_id" value="18091553306199596"/>
\t\t\t<unsigned id="property" value="1130723444"/>
\t\t\t<boolean id="new_value" value="false"/>
\t\t\t<integer id="version" value="2961"/>
\t\t\t<integer id="db_random_id" value="375070557"/>
\t\t\t<boolean id="odvl" value="true"/>
\t\t\t<boolean id="is_client_field" value="true"/>
\t\t</record>"""
AFFILIATION_EDITED = """\t\t<record>
\t\t\t<integer id="database_table_type" value="3"/>
\t\t\t<large id="db_unique_id" value="18091553306199596"/>
\t\t\t<unsigned id="property" value="1130456684"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1651799154"/>
\t\t\t\t<boolean id="value" value="true"/>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<record id="affl">
\t\t\t\t\t\t<unsigned id="id" value="1634100844"/>
\t\t\t\t\t\t<integer id="Cclu" value="2096"/>
\t\t\t\t\t</record>
\t\t\t\t\t<boolean id="ismc" value="false"/>
\t\t\t\t\t<date id="start_date" day="17" month="9" year="2022" time="0"/>
\t\t\t\t\t<date id="end_date" day="1" month="1" year="1900" time="0"/>
\t\t\t\t\t<integer id="type" value="4"/>
\t\t\t\t\t<boolean id="frly" value="true"/>
\t\t\t\t\t<boolean id="golo" value="false"/>
\t\t\t\t\t<boolean id="UsSK" value="true"/>
\t\t\t\t\t<boolean id="fotb" value="false"/>
\t\t\t\t\t<boolean id="plfr" value="false"/>
\t\t\t\t\t<boolean id="smbo" value="true"/>
\t\t\t\t\t<boolean id="fnhl" value="false"/>
\t\t\t\t\t<integer id="yfee" value="-1"/>
\t\t\t\t\t<boolean id="perm" value="true"/>
\t\t\t\t\t<boolean id="yutr" value="true"/>
\t\t\t\t\t<boolean id="block_team_type_from_other_reserves" value="false"/>
\t\t\t\t\t<boolean id="hlwf" value="false"/>
\t\t\t\t\t<boolean id="mrrl" value="true"/>
\t\t\t\t\t<boolean id="scks" value="true"/>
\t\t\t\t\t<boolean id="cpsd" value="true"/>
\t\t\t\t\t<boolean id="ualf" value="true"/>
\t\t\t\t\t<boolean id="lpfs" value="false"/>
\t\t\t\t\t<boolean id="ustf" value="false"/>
\t\t\t\t\t<null id="fri%"/>
\t\t\t\t\t<null id="msls"/>
\t\t\t\t\t<boolean id="yout" value="false"/>
\t\t\t\t\t<boolean id="rsrv" value="false"/>
\t\t\t\t\t<boolean id="promotion_fate_place_ranking" value="false"/>
\t\t\t\t\t<integer id="pwgp" value="0"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t\t<integer id="version" value="2961"/>
\t\t\t<integer id="db_random_id" value="76616622"/>
\t\t</record>"""

# Filip Apelstav (Sweden, 2026-12-29): trained at the club 93082517, which FM24 lacks, then at Västra Frölunda
TRAINED_AT = ("""\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="45131516356876"/>
\t\t\t<unsigned id="property" value="1349019491"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1853322860"/>
\t\t\t\t<integer id="lsop" value="0"/>
\t\t\t</record>
\t\t\t<integer id="version" value="2773"/>
\t\t\t<integer id="db_random_id" value="660412252"/>
\t\t</record>""",
              """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="45131516356876"/>
\t\t\t<unsigned id="property" value="1349019491"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1668052322"/>
\t\t\t\t<record id="value">
\t\t\t\t\t<unsigned id="id" value="1986096245"/>
\t\t\t\t\t<integer id="Cclu" value="93082517"/>
\t\t\t\t</record>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<integer id="hgty" value="1"/>
\t\t\t\t\t<null id="club"/>
\t\t\t\t</record>
\t\t\t</record>
\t\t\t<integer id="version" value="2773"/>
\t\t\t<integer id="db_random_id" value="347559451"/>
\t\t</record>""",
              """\t\t<record>
\t\t\t<integer id="database_table_type" value="1"/>
\t\t\t<large id="db_unique_id" value="45131516356876"/>
\t\t\t<unsigned id="property" value="1349019491"/>
\t\t\t<record id="new_value">
\t\t\t\t<unsigned id="id" value="1668052322"/>
\t\t\t\t<record id="value">
\t\t\t\t\t<unsigned id="id" value="1986096245"/>
\t\t\t\t\t<integer id="Cclu" value="1840"/>
\t\t\t\t</record>
\t\t\t\t<integer id="lsop" value="1"/>
\t\t\t\t<record id="olvl">
\t\t\t\t\t<unsigned id="id" value="1869379180"/>
\t\t\t\t\t<integer id="hgty" value="1"/>
\t\t\t\t\t<record id="club">
\t\t\t\t\t\t<unsigned id="id" value="1668052322"/>
\t\t\t\t\t\t<large id="Cclu" value="399786366437446549"/>
\t\t\t\t\t</record>
\t\t\t\t</record>
\t\t\t</record>
\t\t\t<integer id="version" value="2773"/>
\t\t\t<integer id="db_random_id" value="140358732"/>
\t\t</record>""")


def fourcc(name):
    return str(int.from_bytes(name.encode("latin1"), "big"))


def changed(record, uid=None, prop=None, value=None, old=None, new=None):
    """A copy of record with another uid, property or whole-number value, or with the text old replaced by new."""
    if uid is not None:
        record = re.sub(r'(db_unique_id" value=")\d+', rf"\g<1>{uid}", record, count=1)
    if prop is not None:
        record = re.sub(r'(id="property" value=")\d+', rf"\g<1>{fourcc(prop)}", record, count=1)
    if value is not None:
        record = re.sub(r'(<integer id="new_value" value=")-?\d+', rf"\g<1>{value}", record, count=1)
    if old is not None:
        assert old in record, f"{old!r} is not in the record"
        record = record.replace(old, new, 1)
    return record


def number(uid, prop, value):
    """The record that sets a whole-number property of a person (the form of WEIGHT_0)."""
    return changed(WEIGHT_0, uid, prop, value)


def date(uid, prop, year, month, day):
    return changed(CONTRACT_END, uid, prop, old='day="30" month="6" year="2023"', new=f'day="{day}" month="{month}" year="{year}"')


def text(uid, prop, value):
    """The record that sets a text property of a person."""
    return re.sub(r'<integer id="(new_value|odvl)" value="[^"]*"/>', lambda m: f'<string id="{m[1]}" value="{value if m[1] == "new_value" else ""}"/>',
                  number(uid, prop, 0))


def new_value(record):
    m = re.search(r'id="new_value" value="([^"]*)"', record)
    return m and m[1]


class SourceFolder:
    """A temporary folder in the place of output/2003/src, with the files of a test: {name: text, or data for a json}."""

    def __init__(self, files):
        self.files = files

    def __enter__(self):
        self.folder = tempfile.TemporaryDirectory()
        for name, content in self.files.items():
            with open(os.path.join(self.folder.name, name), "w", encoding="utf-8") as f:
                f.write(content if isinstance(content, str) else json.dumps(content))
        self.patch = mock.patch.object(DB, "SRC_DIR", self.folder.name)
        self.patch.start()
        self.warnings = warnings.catch_warnings()        # the scripts leave many files to be closed by Python
        self.warnings.__enter__()
        warnings.simplefilter("ignore", ResourceWarning)
        return self.folder.name

    def __exit__(self, *error):
        self.warnings.__exit__(*error)
        self.patch.stop()
        self.folder.cleanup()
