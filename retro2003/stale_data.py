"""
stale_data.py
Which files of a country are older than the data they were made from (the layer reads a json and does not notice that it is old: Brazil,
2026-12-23). Reads the dates of the files only: runs nothing, writes nothing.

Usage: python -m retro2003.stale_data [<country> ...] [--code]        (default: every country with a rosters json)
    → per country, in the order to run them, the scripts to repeat and why:
        RUN      an input is newer than the script's oldest output
        MISSING  an output or an input does not exist
        THEN     its inputs are older, but one of them comes from a script above
    --code: also the scripts whose code changed after their output (rule 9 of new_country.md: a change of a rule asks for a new run, a
      refactoring does not; only the script's own files are looked at, not the shared modules it imports)
    exit code 1 when there is something to run

What a date cannot tell:
  - a file written again with the same content counts as new
  - the readers of the BUILT file (fm13_db_reader, fm08_db_reader, cm0304_history...) are always older than it, as the build reads their
    json: that circle is left out ("unjudged" below). When a build merges or drops persons, step 11 of new_country.md applies
  - files outside the project (the games' folders) and the FM24 save given by hand
  - pairs the user rejects in the review lists (<country>_fm13_loose_matches.md, <country>_fm08_matches.md, fm19_loose_matches.md): the reader
    writes the same file again

STEPS is the order of docs/case-studies/2003-04/new_country.md with the files each script opens, traced on Brazil (2026-12-27);
tests/test_stale_data.py fails when a script names a file that is not here (it does not see names put together from a variable, nor files
opened through another module: those come from the trace).
"""
import glob
import os
import subprocess
import sys
import time
import typing

from fmretro import db_profile as DB

FM24_SAVE, FM23_SAVE = '"<FM24 save>"', '"<FM23 save>"'
SOURCES = {"MASTER": DB.MASTER, "VALIDATION_XML": DB.VALIDATION_XML, "SAVE": DB.SAVE, "VALIDATION_SAVE": DB.P["validation_save"]}


class Step(typing.NamedTuple):
    """A script and its files: src/, out/ and ref/ are the folders of db_profile, {c} the country, a name of SOURCES a source file.
    `reads` the script cannot do without end the check as MISSING; the ones in `optional` are compared only where they exist."""
    module: str
    args: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    optional: tuple[str, ...] = ()
    unjudged: tuple[str, ...] = ()        # read too, but a newer date says nothing
    only_with: str = ""                   # the step exists only for countries with this file
    code: tuple[str, ...] = ()            # more files of its code than the module

    @property
    def shared(self) -> bool:
        """One run for every country."""
        return "{c}" not in self.args

    @property
    def command(self) -> str:
        return f"python -m {self.module} {self.args}".rstrip()


XML, FINAL = "src/{c}.xml", "out/{c}_fm24_final.xml"
IDENTITY, FM23, CREATED = "src/{c}_fm24_identity.json", "src/{c}_fm23_persons.json", "src/{c}_fm23_created_persons.json"
FM13, FM08, FM19 = "src/{c}_fm13.json", "src/{c}_fm08.json", "src/fm19_save_persons.json"
NAMES08 = "src/{c}_fm08_names.json"
RELATIONS, LEGENDS = "src/{c}_fm24_club_relations.json", "src/{c}_fm24_legends.json"
ROSTER, NATION, CLUBS = "ref/rosters/{c}.json", "ref/nations/{c}.json", "ref/clubs/{c}.json"
CM_PLAYERS, YOUNG = "ref/cm0304_players/{c}.csv", "ref/young_players/{c}.csv"
EDITOR_HISTORY = "ref/comp_history/{c}_2022-23.xml"
SAME_CLUBS, CAREER_YEARS = "ref/same_clubs.json", "ref/career_years_{c}.json"
# written by every country's fm24_save_relations from the same save: the same ids, a new date
CLUB_IDS = "src/fm24_club_ids.json"
CLUB_NATIONS, NATIONALITIES = "src/save_club_nations.json", "src/save_nationality.json"
DOB = "src/{c}_original_dob.json"         # written by the build for the readers of the built file

STEPS = (
    Step("retro2003.cm0304_reader", "{c}", (CM_PLAYERS, NATION, ROSTER), ("src/{c}_cm0304.xml",), only_with=CM_PLAYERS),
    Step("retro2003.young_reader", "{c}", (YOUNG, NATION), ("src/{c}_young.xml",), unjudged=(CLUB_IDS,), only_with=YOUNG),
    Step("retro2003.fm19_save_reader", "", ("VALIDATION_SAVE", "VALIDATION_XML"), (FM19, "src/fm19_history_blocks.json")),
    Step("retro2003.fm24_nations", "", (FM19,), (CLUB_NATIONS, NATIONALITIES)),
    Step("fmretro.split_fm_xml", "{c}", ("MASTER", ROSTER, CLUB_NATIONS, NATIONALITIES), (XML,), optional=("ref/rosters/*.json", "src/*_cm0304.xml", "src/*_young.xml")),
    Step("retro2003.fm19_match", "", (FM19, "VALIDATION_XML", "MASTER", "SAVE"), ("src/fm19_fm23_match.json",), unjudged=(XML, FINAL)),
    Step("retro2003.fm19_lost_fields", "{c}", (XML, FM19, "src/fm19_fm23_match.json", "VALIDATION_XML"), ("src/{c}_fm19_compare.json",)),
    Step("retro2003.fm24_identity", FM24_SAVE + " {c}", (XML,), (IDENTITY,), optional=("src/empty_db_deleted.json",)),
    Step("retro2003.fm24_identity", "--fm23-names {c}", (XML, "SAVE"), ("src/{c}_fm23_names.json",)),
    Step("retro2003.fm24_club_history", "{c}", (XML, ROSTER), ("src/{c}_fm24_club_history.json",)),
    Step("retro2003.fm24_club_links", "{c}", (ROSTER,), ("src/{c}_fm24_club_links.json",)),
    Step("retro2003.fm24_club_records", "{c}", (ROSTER,), ("src/{c}_fm24_club_records.json", LEGENDS)),
    Step("retro2003.fm24_club_relations", FM24_SAVE + " {c}", (ROSTER, LEGENDS), (RELATIONS,)),
    Step("retro2003.fm24_comp_history", "{c}", (XML,), ("src/{c}_save_comp_history.json",)),
    # belongs to no country: made and imported once
    Step("retro2003.international", "", ("MASTER",), ("out/international_fm24.xml",),
         unjudged=("src/{c}_save_comp_history.json",)),
    Step("retro2003.fm24_national_history", "{c}", (NATION,), ("src/{c}_national_history.json",)),
    Step("retro2003.fm23_save_reader", "{c}", (XML, "SAVE", IDENTITY, FM19, ROSTER), (CREATED, FM23, "src/{c}_fm23_squad_check.json")),
    Step("retro2003.fm23_history", FM23_SAVE + " {c}", (XML, "SAVE", FM19, "src/fm19_history_blocks.json"),
         ("src/{c}_fm23_history.json", "src/{c}_fm19_check.json", "src/{c}_orphans.json"), unjudged=("src/{c}_history_missing.json",)),
    Step("retro2003.fm08_names", "{c}", (XML, "MASTER", FM19, IDENTITY, "src/{c}_fm23_names.json", "src/{c}_orphans.json"), (NAMES08,)),
    Step("retro2003.fm13_db_reader", "{c}", (IDENTITY, FM23), (FM13,), optional=("ref/fm13_matches/{c}.csv",), unjudged=(FINAL, DOB)),
    Step("retro2003.fm24_save_relations", FM24_SAVE + " {c}", (FM13, IDENTITY, ROSTER),
         ("src/{c}_fm24_relations.json", "src/{c}_fm24_jobs.json"), unjudged=(CLUB_IDS,)),
    Step("retro2003.fm08_db_reader", "{c}", (FM13, IDENTITY, FM23), (FM08,), unjudged=(FINAL, DOB)),
    # opens the FM23 persons too, for the names, but keeps only the ids
    Step("retro2003.fm24_db_reader", "", ("src/*_fm24_identity.json", "src/*_fm13.json", "src/*_fm08.json"), ("src/fm24_db_persons.json",), unjudged=(FINAL, FM23, DOB)),
    Step("retro2003.fm23_clubs", "", ("SAVE", "src/*_fm13.json", "src/*_fm08.json", "src/*_fm24_identity.json"), ("src/fm23_clubs.json",),
         optional=("ref/cm0304_players/*.csv", "ref/young_players/*.csv")),
    Step("retro2003.fm24_club_relations", "--fm13 {c}", (RELATIONS, LEGENDS), ("src/{c}_fm13_careers.json",)),
    Step("retro2003.cm0304_history", "{c}", (FM13, FM08, IDENTITY, FM23, NAMES08, ROSTER), ("src/{c}_cm0304_history.json",), unjudged=(FINAL, DOB, CLUB_IDS)),
    Step("retro2003.cm0304_clubs", "{c}", (CLUBS, ROSTER), ("src/{c}_cm0304_clubs.json",), only_with=CLUBS),
    # compared with the present pairs only (pilot of Denmark, 2026-12-29); the build does not read it. Also the dumps of the games in src/save_cache/
    Step("retro2003.pairs", "{c}", (XML, FM13, FM08, "src/{c}_cm0304_history.json", "src/fm19_fm23_match.json"),
         ("src/{c}_pairs.json", "out/{c}_pairs.md"), optional=("ref/fm13_matches/{c}.csv",), unjudged=(FINAL,), only_with="src/{c}_pairs.json"),
    Step("retro2003.fm24_layer", "{c}",
         (XML, "VALIDATION_XML", FM19, "src/fm19_history_blocks.json", "src/fm19_fm23_match.json", "src/{c}_fm19_compare.json", IDENTITY,
          "src/{c}_fm23_names.json", "src/{c}_fm24_club_history.json", "src/{c}_fm24_club_links.json", "src/{c}_fm24_club_records.json",
          LEGENDS, RELATIONS,
          "src/{c}_save_comp_history.json", "src/{c}_national_history.json", CREATED, FM23, "src/{c}_fm23_squad_check.json",
          "src/{c}_fm23_history.json", "src/{c}_fm19_check.json", "src/{c}_orphans.json", NAMES08, FM13, "src/{c}_fm24_relations.json",
          "src/{c}_fm24_jobs.json", FM08, "src/fm24_db_persons.json", "src/fm23_clubs.json", "src/{c}_fm13_careers.json", "src/{c}_cm0304_history.json",
          ROSTER, NATION, NATIONALITIES),
         (FINAL,),
         optional=("src/{c}_cm0304_clubs.json", CLUBS, CM_PLAYERS, YOUNG, "src/empty_db_deleted.json", "ref/captains_{c}.json",
                   "ref/retired_numbers_{c}.json", "ref/manual_edits/{c}.csv", EDITOR_HISTORY, "ref/comp_history/{c}_save_rows.json",
                   "src/*_fm23_persons.json", "src/*_fm23_created_persons.json",     # the repairs look at the persons of every country
                   CAREER_YEARS),
         # the nation tables are a cache of the FM19 file, for one nation id; the other two the build writes itself;
         # SAME_CLUBS: only a country of one_career.PILOT reads it
         unjudged=(SAME_CLUBS, CLUB_IDS, "src/{c}_fm19_nation_tables.json", "src/{c}_history_missing.json", DOB, "src/{c}_positions_2003.json",
                   "src/{c}_pairs.json"),        # the table of pairs is made from a build: only for a value no anchor has
         code=("retro2003/layer/*.py", "retro2003/attributes.py", "retro2003/cm0304_clubs.py")),
    Step("retro2003.silent_check", "{c}", (NATIONALITIES, IDENTITY, "src/{c}_fm23_names.json", FINAL, ROSTER, NATION, CLUB_NATIONS, FM13, FM08,
                                           "src/{c}_positions_2003.json", "src/{c}_fm24_club_links.json", XML,
                                           "src/{c}_cm0304_history.json", "src/{c}_fm24_jobs.json", "src/{c}_fm24_club_relations.json",
                                           NAMES08, FM19, FM23, "src/empty_db_deleted.json", "src/fm24_db_persons.json", "src/fm23_clubs.json",
                                           "src/{c}_fm19_compare.json"), ("out/{c}_silent_check.md",),
         optional=("src/{c}_fm24_club_history.json", CLUBS, SAME_CLUBS, CAREER_YEARS), unjudged=(CLUB_IDS,)),
)


class Finding(typing.NamedTuple):
    step: Step
    country: str
    kind: str                             # RUN, MISSING or THEN
    reasons: list[str]                    # what the files are, then the files; none for THEN


def paths(pattern: str, country: str) -> list[str]:
    """The files of a name of STEPS; one path even when the file does not exist, except for a pattern with *."""
    if pattern in SOURCES:
        return [SOURCES[pattern]]
    folder, name = pattern.replace("{c}", country).split("/", 1)
    path = {"src": DB.src, "out": DB.out, "ref": DB.ref}[folder](*name.split("/"))
    return sorted(glob.glob(path)) if "*" in name else [path]


def exists(pattern: str, country: str) -> bool:
    return any(os.path.exists(p) for p in paths(pattern, country))


def date(moment: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(moment))


def applies(step: Step, country: str) -> bool:
    return not step.only_with or exists(step.only_with, country)


def outputs(step: Step, country: str) -> list[str]:
    return [p for w in step.writes for p in paths(w, country)]


def judge(step: Step, country: str, redone: set[str]) -> Finding | None:
    """What the dates say of one step; `redone` = the files the steps before it have to write again."""
    inputs = list(dict.fromkeys(p for r in step.reads + step.optional for p in paths(r, country)))
    needed = {p for r in step.reads for p in paths(r, country)}
    written = outputs(step, country)
    missing = [p for p in written if not os.path.exists(p)] + [p for p in inputs if p in needed - redone and not os.path.exists(p)]
    if missing:
        return Finding(step, country, "MISSING", ["not found:"] + [os.path.basename(p) for p in missing])
    oldest = min(os.path.getmtime(p) for p in written)
    newer = [p for p in inputs if os.path.exists(p) and os.path.getmtime(p) > oldest]
    if newer:
        return Finding(step, country, "RUN", [f"output of {date(oldest)}, older than"]
                       + [f"{os.path.basename(os.path.dirname(p))}/{os.path.basename(p)} ({date(os.path.getmtime(p))})" for p in newer])
    return Finding(step, country, "THEN", []) if redone & set(inputs) else None


def findings(countries: list[str]) -> list[Finding]:
    """Every step to repeat, in the order of STEPS; every country is needed, as some steps read the files of all."""
    found, redone = [], set()
    for step in STEPS:
        new = []
        for country in [""] if step.shared else [c for c in countries if applies(step, c)]:
            finding = judge(step, country, redone)
            if finding:
                found.append(finding)
                new += outputs(step, country)
        redone.update(new)
    return found


def code_date(path: str) -> float:
    """Of the last commit, as a change of branch gives a file a new date; of the file when it has a change without a commit."""
    git = ["git", "-C", DB.BASE_DIR]
    try:
        if not subprocess.run([*git, "status", "--porcelain", "--", path], capture_output=True, text=True, check=True).stdout.strip():
            return float(subprocess.run([*git, "log", "-1", "--format=%ct", "--", path], capture_output=True, text=True, check=True).stdout)
    except (OSError, subprocess.CalledProcessError, ValueError):
        pass
    return os.path.getmtime(path)


def changed_code(countries: list[str]) -> list[tuple[Step, list[str], str, float]]:
    """(step, countries whose output is older than the code, newest file of the code, its date)."""
    found, dates = [], {}
    for step in STEPS:
        files = [step.module.replace(".", "/") + ".py", *step.code]
        files = [p for f in files for p in glob.glob(os.path.join(DB.BASE_DIR, *f.split("/")))]
        for f in files:
            if f not in dates:
                dates[f] = code_date(f)
        last = max(files, key=dates.get)
        old = []
        for country in [""] if step.shared else [c for c in countries if applies(step, c)]:
            written = [p for p in outputs(step, country) if os.path.exists(p)]
            if written and min(os.path.getmtime(p) for p in written) < dates[last]:
                old.append(country)
        if old:
            found.append((step, old, os.path.relpath(last, DB.BASE_DIR), dates[last]))
    return found


def report(found: list[Finding], country: str) -> list[str]:
    mine = [f for f in found if f.country in (country, "")]
    if not mine:
        return [f"{country}: nothing older than its data"]
    lines = [f"{country}: {len(mine)} to run, in this order"]
    for n, f in enumerate(mine, 1):
        lines.append(f"  {n:>2}. {f.kind:<8}{f.step.command.replace('{c}', country)}{'   (once for every country)' if f.step.shared else ''}")
        if f.reasons:
            lines.append(f"        {f.reasons[0]} {', '.join(f.reasons[1:])}")
    return lines


def main() -> int:
    known = sorted(os.path.basename(p)[:-5] for p in glob.glob(DB.ref("rosters", "*.json")))
    asked = [a.lower() for a in sys.argv[1:] if a != "--code"] or known
    wrong = [a for a in asked if a not in known]
    if wrong:
        sys.exit(f"{', '.join(wrong)}: no rosters json in {DB.ref('rosters')} (expected one of: {', '.join(known)})")
    found = findings(known)
    for country in asked:
        print("\n".join(report(found, country)) + "\n")
    if "--code" in sys.argv:
        code = changed_code(asked)
        print("code changed after the output (run again if a rule changed, not after a refactoring):")
        for step, old, path, when in code:
            print(f"  {step.command.replace('{c}', '<country>')}: {', '.join(old) or 'every country'}   ({path}, {date(when)})")
    return int(any(f.country in asked or f.step.shared for f in found))


if __name__ == "__main__":
    sys.exit(main())
