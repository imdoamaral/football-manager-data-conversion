"""
baseline.py
The last accepted build of each finished country, kept as the reference that a change of shared code is compared with (user, 2026-12-28).
Without it every comparison builds the country twice, with the old code and with the new one.

    python -m retro2003.baseline check [<country> ...]     builds with the present code and compares with the reference
    python -m retro2003.baseline save [<country> ...]      the present build becomes the reference: the one of the last check when neither
                                                           code nor data changed since, else a new one
    no country = every one of COUNTRIES; exit code of check: 0 nothing differs, 1 something does, 2 a build stopped

A reference = output/2003/baseline/<country>/: build.xml, code/ (the code that made it) and manifest.json (the files the build read and
their digests). Equal to the reference: done, one build. Different, and a file the build reads changed or is new: check says which and builds
the reference's code again on the present data, so that only what the code changed is listed. A new country does change data of the others:
the scales of the attributes come from the persons of every country (EVERY_COUNTRY).
Nothing in output/2003/fm24/ or src/ is changed: the lists a build writes there (original_dob, positions_2003, weights) are put back as they were.
"""
import concurrent.futures
import contextlib
import glob
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.join(HERE, "output", "2003")
CODE = ("fmretro", "retro2003", "extras")
# as the user's own files are built (new_country.md)
COUNTRIES = {c: ["--balance-players"] for c in ("italy", "spain", "brazil", "england", "argentina", "germany", "france", "portugal", "sweden", "denmark", "greece", "scotland", "turkey", "russia", "norway", "netherlands", "belgium", "poland", "mexico", "ukraine", "serbia", "finland", "japan", "israel")}
COUNTRIES["italy"] = ["--no-manual-edits", "--balance-players"]
# read of every country by each build (attributes.py, player_balancing/balance.py): a new country adds one
EVERY_COUNTRY = ("_fm23_persons.json", "_fm23_created_persons.json")
FM08 = "FM 2008 - Original database (8.0.0 and 8.0.2)"         # of fm08.SOURCE
JOBS = 2                         # a build of England takes some GB of memory


def remove(folder: str) -> None:
    """The project's folders are marked read-only, and so are their copies: Windows refuses to delete them until the mark is taken off."""
    def writable(function, path, _error):
        os.chmod(path, stat.S_IWRITE)
        function(path)
    if os.path.exists(folder):
        shutil.rmtree(folder, onexc=writable)


def files_under(folder: str) -> list[str]:
    return sorted(p for p in glob.glob(os.path.join(folder, "**", "*"), recursive=True) if os.path.isfile(p) and "__pycache__" not in p)


def digest(path: str) -> str:
    """Of the content; size and date for the sources in input/, which nobody writes and which have gigabytes."""
    if os.path.relpath(path, HERE).startswith("input" + os.sep):
        s = os.stat(path)
        return f"{s.st_size} {s.st_mtime_ns}"
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "blake2b").hexdigest()


def digest_of_code(root: str) -> str:
    h = hashlib.blake2b()
    for package in CODE:
        for p in files_under(os.path.join(root, package)):
            h.update(os.path.relpath(p, root).replace(os.sep, "/").encode())
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def files_of_the_country(country: str) -> list[str]:
    """The data files with the country's name, and those read of every country: a new one changes a build that did not find it before and so did not read it."""
    found = [*files_under(os.path.join(HERE, "reference", "2003")), *glob.glob(os.path.join(HERE, "output", "2003", "src", "*"))]
    return sorted(os.path.relpath(p, HERE) for p in found if (country in os.path.basename(p) or p.endswith(EVERY_COUNTRY)) and os.path.isfile(p))


def changed_data(manifest: dict, country: str) -> list[str]:
    """What is not as it was when the reference was built."""
    res = []
    for name, old in manifest["read"].items():
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            res.append(f"{name}: gone")
        elif digest(path) != old:
            res.append(f"{name}: changed")
    return res + [f"{name}: new" for name in files_of_the_country(country) if name not in manifest["files"]]


def build(root: str, folder: str, country: str) -> str:
    """The country built by the code in root, on the project's data, into folder/build.xml with its manifest. The path of the file."""
    remove(folder)
    os.makedirs(folder)
    if root == HERE:
        # built from the copy: the sources can be edited while it runs
        root = os.path.join(folder, "code")
        for package in CODE:
            shutil.copytree(os.path.join(HERE, package), os.path.join(root, package), ignore=shutil.ignore_patterns("__pycache__"))
    done = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--child", root, folder, country, *COUNTRIES[country]],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HERE,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "FM_DB": "2003"})
    with open(os.path.join(folder, "build.log"), "w", encoding="utf-8") as f:
        f.write(done.stdout + done.stderr)
    path = os.path.join(folder, "build.xml")
    if done.returncode or not os.path.exists(path):
        raise RuntimeError(f"{country}: the build stopped, see {os.path.join(folder, 'build.log')}\n{done.stderr.strip()[-600:]}")
    return path


def child(root: str, folder: str, country: str, args: list[str]) -> None:
    """In a process of its own: the build of root's code, with every data file it opens written down."""
    import runpy
    read, before, start = set(), {}, time.time()

    def opened(event, values):
        if event != "open" or not isinstance(values[0], str):
            return
        path = os.path.abspath(values[0])
        if values[1] is None or "r" in values[1]:
            read.add(path)
        elif path.startswith(OUTPUT + os.sep) and not path.startswith(folder + os.sep) and path not in before:       # the event comes before the file is emptied
            before[path] = None
            if os.path.exists(path):
                with open(path, "rb") as f:
                    before[path] = f.read(), os.stat(path)
    sys.path[0] = root
    from fmretro import db_profile as DB
    DB.BASE_DIR, DB.OUT_DIR = HERE, folder
    DB.SRC_DIR, DB.REF_DIR = os.path.join(HERE, "output", "2003", "src"), os.path.join(HERE, "reference", "2003")
    DB.SAVE_CACHE = os.path.join(DB.SRC_DIR, "save_cache")
    # also for a reference whose code still has the sources in one folder, anexos-claude/ (until 2026-12-29)
    for name, kind in (("MASTER", "databases"), ("VALIDATION_XML", "databases"), ("SAVE", "saves")):
        setattr(DB, name, os.path.join(HERE, "input", kind, os.path.basename(getattr(DB, name))))
    # the copy of FM 2008, also for a reference whose code still looks for the installation (uninstalled on 2026-12-29)
    from fmretro.readers import fm08
    for name, version in (("DEFAULT_DB", "802"), ("RELEASE_DB", "800")):
        setattr(fm08, name, os.path.join(HERE, "input", "databases", FM08, version))
    # CM 03/04's too: attributes.py reads it in the build of Japan (2027-01-01)
    from fmretro.readers import cm0304
    cm0304.SOURCE = os.path.join(HERE, os.path.relpath(cm0304.SOURCE, root))
    files = files_of_the_country(country)
    sys.addaudithook(opened)
    sys.argv = ["fm24_layer", country, *args]
    try:
        runpy.run_module("retro2003.fm24_layer", run_name="__main__")
    finally:
        for path, old in list(before.items()):
            if old is None:
                os.remove(path)
                continue
            with open(path, "wb") as f:
                f.write(old[0])
            os.utime(path, ns=(old[1].st_atime_ns, old[1].st_mtime_ns))
    data = sorted(p for p in read if p.startswith(HERE + os.sep) and not p.startswith((folder + os.sep, root + os.sep)) and os.path.isfile(p)
                  and p not in before and not p.endswith((".py", ".pyc")))
    late = [p for p in data if os.stat(p).st_mtime > start]
    if late:
        raise SystemExit(f"data written while the country was built, run it again: {', '.join(os.path.relpath(p, HERE) for p in late)}")
    manifest = {"args": args, "code": digest_of_code(root), "files": files, "read": {os.path.relpath(p, HERE): digest(p) for p in data}}
    with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    os.replace(os.path.join(folder, f"{country}_fm24_final.xml"), os.path.join(folder, "build.xml"))


def folder_of(country: str, kind: str = "") -> str:
    return os.path.join(HERE, "output", "2003", "baseline", country + kind)


def manifest_of(folder: str) -> dict | None:
    path = os.path.join(folder, "manifest.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def is_current(folder: str, country: str) -> bool:
    """The build in folder is what the present code and data give."""
    m = manifest_of(folder)
    return bool(m) and m["args"] == COUNTRIES[country] and m["code"] == digest_of_code(HERE) and not changed_data(m, country)


def save(country: str) -> tuple[int, str]:
    kept, new = folder_of(country), folder_of(country, ".new")
    if is_current(kept, country):
        return 0, f"== {country}: the reference is already the present build"
    how = "the build of the last check"
    if not is_current(new, country):
        build(HERE, new, country)
        how = "a new build"
    remove(kept)
    os.replace(new, kept)
    return 0, f"== {country}: reference saved, {how}"


def check(country: str) -> tuple[int, str]:
    kept, new, again = (folder_of(country, kind) for kind in ("", ".new", ".old_code"))
    manifest = manifest_of(kept)
    if manifest is None:
        return 2, f"== {country}: no reference, run python -m retro2003.baseline save {country}"
    path = build(HERE, new, country)
    changed = changed_data(manifest, country)
    same, text = compared(os.path.join(kept, "build.xml"), path)
    lines = [f"== {country}"]
    if not same and changed:
        lines += [f"  data changed since the reference ({len(changed)}): its code built again on the present data", *(f"    {x}" for x in changed[:8])]
        same, text = compared(build(os.path.join(kept, "code"), again, country), path)
        remove(again)
        lines += ["  the code changes nothing: every difference from the reference comes from the data"] * same
    return int(not same), "\n".join([*lines, text])


def compared(old: str, new: str) -> tuple[bool, str]:
    from fmretro import compare_builds
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        same = compare_builds.compare(old, new)
    return same, text.getvalue().rstrip()


def main() -> None:
    if sys.argv[1:2] == ["--child"]:
        return child(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "save"):
        sys.exit(__doc__)
    countries = [c.lower() for c in sys.argv[2:]] or list(COUNTRIES)
    if unknown := [c for c in countries if c not in COUNTRIES]:
        sys.exit(f"{', '.join(unknown)}: not in COUNTRIES of {__file__}, expected one of {', '.join(COUNTRIES)}")
    step, worst = {"check": check, "save": save}[sys.argv[1]], 0

    def run(country):
        try:
            return step(country)
        except (OSError, RuntimeError, ValueError) as error:
            return 2, f"== {country}: {error}"
    # check redirects the output of the comparison, which is one for the whole process: each country is a process of its own
    if step is check and len(countries) > 1:
        def run(country):
            done = subprocess.run([sys.executable, "-m", "retro2003.baseline", "check", country], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", cwd=HERE, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            return done.returncode, (done.stdout + done.stderr).rstrip()
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        for code, text in pool.map(run, countries):
            print(text, flush=True)
            worst = max(worst, code)
    sys.exit(worst)


if __name__ == "__main__":
    main()
