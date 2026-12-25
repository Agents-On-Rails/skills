#!/usr/bin/env python3
"""Run the smoke test in a plugin's own folder and hold what came against the set expected for this job.

    python scripts/tests/run_smoke.py <plugin> <machine>
    python scripts/tests/run_smoke.py aor-kb ubuntu-26.04

<machine> is the name the workflow gives in runs-on; the Python is the one that runs this file. The
expected sets are in scripts/tests/<plugin>/expected.ini, one section for each machine and Python.
The smoke test is run as it stands in the tree that is checked, unchanged, with
`python plugins/<plugin>/smoke-test.py` from the repository root.

Exit 0 means that four things are equal to the set: which checks failed, which passed, which never
ran, and how the smoke test ended (its exit status and its GREEN or RED line). It does not mean that
the plugin works on this machine: off Windows the smoke test of aor-comm is expected to fail, and where
that of aor-kb is expected to pass there, that says what its set says and not that aor-kb is released
for that system. On Windows both are expected to pass.

Standard library only, for Python 3.9 and later. It installs nothing and writes nothing.
"""
import argparse
import configparser
import os
import re
import subprocess
import sys
from pathlib import Path

# The exit statuses. 1 and 2 are left out because Python and argparse use them themselves.
EQUAL = 0
DIFFERENT = 10          # the run and the set disagree
NO_SET = 11             # no set for this machine and Python
DOES_NOT_ADD_UP = 12    # a set does not place each of the plugin's checks once
UNKNOWN_CHECK = 13      # the output holds a check the plugin's list does not name
CHECK_TWICE = 14        # the output holds a check twice
NO_CHECK_LINE = 15      # the output holds no check at all
NOT_FOUND = 16          # the smoke test, or a program it runs, is not there
WRONG_SYSTEM = 17       # the machine's name does not fit the system this runs on
LIBRARY_MISSING = 18    # a library the plugin needs cannot be imported
SETS_UNREADABLE = 19    # expected.ini is missing or is not written as it must be

SYSTEMS = {"windows": "win32", "ubuntu": "linux", "macos": "darwin"}
PARTS = ("failed", "passed", "not run")
KEYS = PARTS + ("exit status", "summary line", "image", "source")
SUMMARIES = ("GREEN", "RED", "none")


class Stop(Exception):
    """The run cannot be compared with a set; the status says why."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def names(value):
    return [] if value == "none" else value.split()


def read_sets(root, plugin):
    """The plugin's own section and its sets, all of them checked, not only the one for this job."""
    shown = "scripts/tests/%s/expected.ini" % plugin
    ini = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    try:
        ini.read_string((root / shown).read_text(encoding="utf-8"), shown)
        about = {key: ini["plugin"][key] for key in ("checks", "programs", "imports")}
    except (OSError, UnicodeDecodeError, configparser.Error, KeyError) as exc:
        raise Stop(SETS_UNREADABLE, "%s cannot be read (%s: %s)" % (shown, type(exc).__name__, exc))
    checks = names(about["checks"])
    if not checks or len(set(checks)) != len(checks):
        raise Stop(SETS_UNREADABLE, "%s: 'checks' must name each check of the smoke test once" % shown)
    for key in ("programs", "imports"):
        if not about[key].strip():
            raise Stop(SETS_UNREADABLE, "%s: '%s' is empty; write 'none' where there is none" % (shown, key))
    sets = {name: dict(ini[name]) for name in ini.sections() if name != "plugin"}
    for name, one in sets.items():
        where = "%s [%s]" % (shown, name)
        if sorted(one) != sorted(KEYS):
            raise Stop(SETS_UNREADABLE, "%s must hold these lines and no other: %s" % (where, ", ".join(KEYS)))
        if not all(one.values()):
            raise Stop(SETS_UNREADABLE, "%s has an empty line; write 'none' for an empty part" % where)
        if not re.fullmatch(r"-?[0-9]+", one["exit status"]) or one["summary line"] not in SUMMARIES:
            raise Stop(SETS_UNREADABLE, "%s: 'exit status' is a number and 'summary line' one of %s"
                       % (where, ", ".join(SUMMARIES)))
        if one["source"].split()[0].rstrip(":") not in ("measured", "predicted"):
            raise Stop(SETS_UNREADABLE, "%s: 'source' begins with 'measured' or 'predicted'" % where)
        placed = [check for part in PARTS for check in names(one[part])]
        wrong = (["%s is in no part" % c for c in checks if c not in placed]
                 + ["%s is there more than once" % c for c in checks if placed.count(c) > 1]
                 + ["%s is not one of the plugin's checks" % c for c in placed if c not in checks])
        if wrong:
            raise Stop(DOES_NOT_ADD_UP, "%s does not add up to the plugin's full list: %s" % (where, "; ".join(wrong)))
    return about, sets


def environment():
    """This process's environment without the two variables that would let the shell that started the
    runner choose the encoding of the smoke test's output."""
    return {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}


def text(raw):
    """The smoke tests write UTF-8 on standard output only. A traceback comes in the machine's own
    encoding, so a byte that is not UTF-8 is shown as an escape and never stops the run."""
    return raw.decode("utf-8", errors="backslashreplace").replace("\r\n", "\n")


def look_first(root, plugin, about):
    """Stop where red checks would be about a broken setup and not about the plugin."""
    for path in ["smoke-test.py"] + names(about["programs"]):
        if not (root / "plugins" / plugin / path).is_file():
            raise Stop(NOT_FOUND, "plugins/%s/%s is not there" % (plugin, path))
    for library in names(about["imports"]):
        tried = subprocess.run([sys.executable, "-c", "import " + library], cwd=str(root), env=environment(),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if tried.returncode != 0:
            raise Stop(LIBRARY_MISSING, "this Python cannot import %s, which %s needs: %s"
                       % (library, plugin, (text(tried.stderr).strip().splitlines() or ["no message"])[-1]))


def read_output(output, checks):
    """What came, in the same terms as a set (without the exit status)."""
    came = {"failed": [], "passed": [], "summary line": "none"}
    for line in output.split("\n"):
        check = re.match(r"(PASS|FAIL) +([^\s:]+)", line)
        summary = re.match(r"(GREEN|RED) -- ", line)
        if check:
            name = check.group(2)
            if name not in checks:
                raise Stop(UNKNOWN_CHECK, "the smoke test printed a check that the plugin's list does not name: %s" % name)
            if name in came["failed"] + came["passed"]:
                raise Stop(CHECK_TWICE, "the smoke test printed a check twice: %s" % name)
            came["passed" if check.group(1) == "PASS" else "failed"].append(name)
        elif summary:
            came["summary line"] = summary.group(1)
    if not came["failed"] + came["passed"]:
        raise Stop(NO_CHECK_LINE, "the smoke test printed no check line at all")
    came["not run"] = [c for c in checks if c not in came["failed"] + came["passed"]]
    return came


def differences(checks, expected, came):
    """One line for each check that moved, and for each half of the ending that is another."""
    def part_of(check, one):
        return [part for part in PARTS if check in one[part]][0]

    found = ["%s: expected %s, came %s" % (c, part_of(c, expected), part_of(c, came))
             for c in checks if part_of(c, expected) != part_of(c, came)]
    return found + ["%s: expected %s, came %s" % (key, expected[key], came[key])
                    for key in ("exit status", "summary line") if expected[key] != came[key]]


def run(root, plugin, machine):
    about, sets = read_sets(root, plugin)
    checks = names(about["checks"])
    system = SYSTEMS.get(machine.split("-")[0])
    if system != sys.platform:
        raise Stop(WRONG_SYSTEM, "the machine is named %s, and this is %s" % (machine, sys.platform))
    job = "%s %d.%d" % ((machine,) + sys.version_info[:2])
    if job not in sets:
        raise Stop(NO_SET, "scripts/tests/%s/expected.ini has no set for this job, [%s]" % (plugin, job))
    look_first(root, plugin, about)

    print("run_smoke: %s on [%s], Python %s, image %s %s" % (
        plugin, job, sys.version.split()[0], os.environ.get("ImageOS", "unknown"), os.environ.get("ImageVersion", "")))
    done = subprocess.run([sys.executable, "plugins/%s/smoke-test.py" % plugin], cwd=str(root), env=environment(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    output = text(done.stdout)
    print(output + text(done.stderr))

    came = read_output(output, checks)
    came["exit status"] = str(done.returncode)
    print("run_smoke: what came")
    for key in PARTS + ("exit status", "summary line"):
        print("  %-12s  %s" % (key, came[key] if isinstance(came[key], str) else " ".join(came[key]) or "none"))
    expected = dict(sets[job], **{part: names(sets[job][part]) for part in PARTS})
    source = expected["source"].split()[0].rstrip(":")
    found = differences(checks, expected, came)
    if found:
        print("run_smoke: DIFFERENT from the %s set [%s] of %s:" % (source, job, plugin))
        for line in found:
            print("  " + line)
        return DIFFERENT
    print("run_smoke: EQUAL to the %s set [%s] of %s. This says that nothing moved, not that the plugin works here."
          % (source, job, plugin))
    return EQUAL


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="hold a plugin's smoke test against its expected set")
    ap.add_argument("plugin", help="the folder's name under plugins/")
    ap.add_argument("machine", help="the machine as the workflow names it, for example ubuntu-26.04")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                    help="the repository to look in (default: the one this file is in)")
    args = ap.parse_args()
    try:
        return run(args.root, args.plugin, args.machine)
    except Stop as stop:
        print("run_smoke: STOP, exit status %d: %s" % (stop.status, stop))
        return stop.status


if __name__ == "__main__":
    sys.exit(main())
