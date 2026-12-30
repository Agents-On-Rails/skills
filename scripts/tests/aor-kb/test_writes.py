#!/usr/bin/env python3
"""Tests of the five calls with which `init`, `--as-of` and the smoke test of aor-kb write their files.

    python scripts/tests/aor-kb/test_writes.py [--root <copy of the repository>] [<name of a test> ...]

One call is in `kb_capture.py init` (three files), one in `kb_query.py --as-of`, and three are in the
plugin's smoke test. Each must run on Python 3.9, where Path.write_text knows no `newline`, and must write
the same bytes on every Python: UTF-8, with the line endings the text has. Leaving `newline` out is no way
to get there: on Windows the files then hold carriage returns, and no check of the smoke test sees it.

These are not all the calls with which the plugin writes a file. No test here looks at what the others
write, except at the copy of .kb-lint.yml that `--as-of` makes.

The tools are started as the plugin's skills start them, with `python -E -B` and an absolute path, and once
more without the two flags, as the smoke test starts them. No test reads or writes the user's settings
folder: `init` is always given a --root, and no test uses --instance. Every file is written in a temporary
folder that is removed again. Every test here can run on every system, so a skipped test fails the run
wherever it is run. A run in which no test ran fails too.

Standard library only, no network, and nothing has to be installed; one of the tools needs git.
"""
import argparse
import ast
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]      # main() changes it when --root is given

CLAIM = ('---\ntype: concept\nevidence:\n  profile: okf-e/0.1\n  review: 2099-01-01\n---\n\n# Made up\n\n'
         '- [fact] %s {id: c-mdup, v: ran-tool 2020-01-01, conf: high, src: "made up"}\n')
COMMITTED = "The text as committed, \u00e6 \u2014 \u4e2d."
CHANGED = "The text as changed after the commit."
COMMIT_DATE = "2020-01-01T12:00:00+00:00"
AS_OF = "2021-01-01"        # a year after the commit, so that no time of day can matter

# Calls the function behind --as-of with a folder of the caller's own, because the tool removes its own
# folder before it ends.
SNAPSHOT = """
import sys
from pathlib import Path
tools, as_of, into = sys.argv[1:]
sys.path.insert(0, tools)
import kb_lint, kb_query
config = Path.cwd() / ".kb-lint.yml"
kb_query.snapshot(kb_lint.load_config(config), config, as_of, into)
"""

# Runs a script unchanged, except that the temporary folder it makes is one the caller names and keeps.
KEEP_ITS_FOLDER = """
import contextlib, runpy, sys, tempfile
folder, sys.argv = sys.argv[1], sys.argv[2:]
tempfile.TemporaryDirectory = lambda *args, **kw: contextlib.nullcontext(folder)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def environment(folder):
    """This process's environment, less what could change the outcome from outside: the encoding variables
    of the shell, and every git variable and git setting of the machine and the user."""
    kept = {k: v for k, v in os.environ.items()
            if k not in ("PYTHONIOENCODING", "PYTHONUTF8") and not k.startswith("GIT_")}
    nothing = folder / "no-git-settings"
    nothing.touch()
    return dict(kept, PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(nothing),
                GIT_AUTHOR_DATE=COMMIT_DATE, GIT_COMMITTER_DATE=COMMIT_DATE)


def start(folder, cwd, *command):
    """Run a command in cwd; return its exit status and everything it printed."""
    done = subprocess.run([str(part) for part in command], cwd=str(cwd), env=environment(folder),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    return done.returncode, done.stdout.decode("utf-8", errors="backslashreplace").replace("\r\n", "\n")


def files(folder):
    """Every file under the folder, by its path from there, with its bytes."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def with_carriage_returns(written):
    return ["%s holds %d" % (name, raw.count(b"\r")) for name, raw in sorted(written.items()) if b"\r" in raw]


class TheTools:
    """The tests of the two tools. The two classes below run each of them, one for each way of calling."""

    FLAGS = ()

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.tools = ROOT / "plugins" / "aor-kb" / "tools"

    def python(self, cwd, *args):
        return start(self.folder, cwd, sys.executable, *self.FLAGS, *args)

    def knowledge_base(self):
        """A knowledge base under git, with one claim that was changed after the commit. Returns its folder
        and the bytes of the committed files."""
        base = self.folder / "knowledge-base"
        committed = {".kb-lint.yml": (ROOT / "plugins" / "aor-kb" / ".kb-lint.yml").read_bytes(),
                     "kb/index.md": b'---\nokf_version: "0.1"\n---\n\n# Made up\n\n- topic/claim.md\n',
                     "kb/topic/claim.md": (CLAIM % COMMITTED).encode("utf-8")}
        (base / "kb" / "topic").mkdir(parents=True)
        for name, raw in committed.items():
            (base / name).write_bytes(raw)
        for command in (["init", "-q", "-b", "main"], ["add", "."],
                        ["-c", "user.name=Made Up", "-c", "user.email=made.up@example.invalid",
                         "commit", "-q", "-m", "made up"]):
            status, output = start(self.folder, base, "git", *command)
            self.assertEqual(0, status, "git %s: %s" % (" ".join(command), output))
        (base / "kb" / "topic" / "claim.md").write_bytes((CLAIM % CHANGED).encode("utf-8"))
        return base, committed

    def test_init_writes_its_three_files(self):
        root = self.folder / "config-root"
        status, output = self.python(self.folder, self.tools / "kb_capture.py", "init", "--root", root)
        self.assertEqual(0, status, output)
        written = files(root)
        self.assertEqual([], with_carriage_returns(written))
        self.assertEqual({"instances.yml": (ROOT / "plugins" / "aor-kb" / "instances.yml.example").read_bytes(),
                          "workspaces.jsonl": b"", "work-paths.txt": b""}, written)

    def test_as_of_serves_the_claim_as_committed(self):
        base, _ = self.knowledge_base()
        status, output = self.python(base, self.tools / "kb_query.py", "--as-of", AS_OF)
        self.assertEqual(0, status, output)
        self.assertEqual(["[fact|ran-tool 2020-01-01|high|c-mdup] %s (src: made up)" % COMMITTED],
                         [line for line in output.splitlines() if line.startswith("[")], output)

    def test_as_of_writes_the_bytes_that_were_committed(self):
        base, committed = self.knowledge_base()
        into = self.folder / "snapshot"
        into.mkdir()
        status, output = self.python(base, "-c", SNAPSHOT, self.tools, AS_OF, into)
        self.assertEqual(0, status, output)
        written = files(into)
        self.assertEqual([], with_carriage_returns(written))
        self.assertEqual(committed, written)


class AsTheSkillsStartThem(TheTools, unittest.TestCase):
    FLAGS = ("-E", "-B")


class AsTheSmokeTestStartsThem(TheTools, unittest.TestCase):
    FLAGS = ()


class TheSmokeTest(unittest.TestCase):
    """What the smoke test writes into the temporary folder it makes. It is run once for all the tests here,
    unchanged, and its folder is kept."""

    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.kept = Path(folder.name).resolve() / "kept"
        cls.kept.mkdir()
        cls.output = start(cls.kept.parent, cls.kept.parent, sys.executable, "-c", KEEP_ITS_FOLDER, cls.kept,
                           ROOT / "plugins" / "aor-kb" / "smoke-test.py")[1]

    def written(self, name):
        """The text of a file the smoke test wrote, which must be UTF-8 without a carriage return."""
        path = self.kept / "instance" / name
        self.assertTrue(path.is_file(), "%s was not written. The smoke test printed:\n%s" % (name, self.output))
        raw = path.read_bytes()
        self.assertEqual([], with_carriage_returns({name: raw}))
        return raw.decode("utf-8")

    def test_it_gets_to_its_summary_line(self):
        self.assertTrue(re.search(r"(?m)^(GREEN|RED) -- ", self.output), self.output)

    def test_it_says_that_the_tools_use_the_copies_inside_the_plugin(self):
        self.assertIn("PASS SMOKE-8", self.output)

    def test_the_lint_profile_it_writes(self):
        shipped = (ROOT / "plugins" / "aor-kb" / ".kb-lint.yml").read_bytes().decode("utf-8")
        self.assertEqual(shipped, self.written(".kb-lint.yml"))

    def test_the_index_it_writes(self):
        self.assertEqual('---\nokf_version: "0.1"\n---\n\n# smoke\n\n'
                         "- smoke/only.md \u2014 the single claim\n", self.written("kb/index.md"))

    def test_the_claim_it_writes(self):
        self.assertEqual("---\ntype: concept\nevidence:\n  profile: okf-e/0.1\n  review: 2099-01-01\n---\n\n"
                         "# The one claim\n\n"
                         "- [fact] This installation can serve a claim. "
                         '{id: c-smk1, v: ran-tool 2026-01-01, conf: high, src: "smoke-test.py"}\n',
                         self.written("kb/smoke/only.md"))


def write_text_with_newline(source):
    """The lines on which a call of write_text begins that is given `newline`, by name or as the fourth value.
    The built-in open() takes `newline` on every Python and is not looked at."""
    return sorted(node.lineno for node in ast.walk(ast.parse(source))
                  if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "write_text"
                  and (len(node.args) > 3 or any(given.arg == "newline" for given in node.keywords)))


class TheSource(unittest.TestCase):
    def test_no_write_text_is_given_newline(self):
        plugin = ROOT / "plugins" / "aor-kb"
        sources = {path.relative_to(plugin).as_posix(): path.read_bytes() for path in plugin.rglob("*.py")}
        for name in ("smoke-test.py", "tools/kb_capture.py", "tools/kb_query.py"):
            self.assertIn(name, sources)
        found = ["%s:%d" % (name, line) for name, source in sorted(sources.items())
                 for line in write_text_with_newline(source)]
        self.assertFalse(found, "write_text is given newline at " + ", ".join(found))

    def test_the_search_finds_such_a_call_and_no_other(self):
        self.assertEqual([2, 5, 6], write_text_with_newline(
            'path.write_text(text, encoding="utf-8")\n'
            '(folder / "name").write_text(\n'
            '    text,\n'
            '    encoding="utf-8", newline="\\n")\n'
            'path.write_text(text, "utf-8", None, "\\n")\n'
            'path.write_text(text, newline="")\n'
            'open(path, "w", newline="\\n").write(text)\n'))


def exit_status(result, platform):
    """0 when at least one test ran and every test passed. A skipped test is a failure too, because every test
    here can run on every system. `platform` changes nothing, and the tests ask for each system by name to
    hold that."""
    if not result.testsRun:
        return 1
    return 0 if result.wasSuccessful() and not result.skipped else 1


class TheExitStatus(unittest.TestCase):
    def test_a_skip_fails_the_run_on_every_system(self):
        nothing_wrong, skipped, passed_and_skipped, failed = results = [unittest.TestResult() for _ in range(4)]
        for result in results:
            result.startTest(self)      # a run of no tests fails for a reason of its own
        skipped.addSkip(self, "made up")
        passed_and_skipped.startTest(self)
        passed_and_skipped.addSkip(self, "made up")
        failed.failures.append((self, "made up"))
        for platform in ("win32", "linux", "darwin"):
            with self.subTest(platform):
                self.assertEqual([0, 1, 1, 1], [exit_status(one, platform) for one in results])

    def test_a_run_of_no_tests_fails_on_every_system(self):
        for platform in ("win32", "linux", "darwin"):
            with self.subTest(platform):
                self.assertEqual(1, exit_status(unittest.TestResult(), platform))


def main():
    global ROOT
    ap = argparse.ArgumentParser(description="test the files that init, --as-of and the smoke test of aor-kb write")
    ap.add_argument("--root", type=Path, default=ROOT,
                    help="the repository to look in (default: the one this file is in)")
    args, tests = ap.parse_known_args()
    ROOT = args.root.resolve()
    result = unittest.main(argv=sys.argv[:1] + tests, verbosity=2, exit=False).result
    status = exit_status(result, sys.platform)
    if not result.testsRun:
        print("test_writes: no test ran", file=sys.stderr)
    elif status and result.wasSuccessful():
        print("test_writes: a test was skipped, and every test here can run on every system", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
