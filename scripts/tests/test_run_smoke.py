#!/usr/bin/env python3
"""Tests of run_smoke.py, the program that holds a plugin's smoke test against its expected set.

    python scripts/tests/test_run_smoke.py

Standard library only, no network. The tests of TheCommittedSets read the two committed expected.ini
files with the runner's own reader, and the committed jobs.json. Every other test builds a made-up repository in a temporary folder:
a made-up plugin with a made-up smoke test, and a made-up expected.ini. It then starts the runner beside
this file as a CI job does and reads its exit status and its output. No shipped plugin is run here.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RUNNER = Path(__file__).resolve().parent / "run_smoke.py"

# The exit statuses the runner promises, written down here a second time on purpose.
EQUAL = 0
DIFFERENT = 10
NO_SET = 11
DOES_NOT_ADD_UP = 12
UNKNOWN_CHECK = 13
CHECK_TWICE = 14
NO_CHECK_LINE = 15
NOT_FOUND = 16
WRONG_SYSTEM = 17
LIBRARY_MISSING = 18
SETS_UNREADABLE = 19

PYTHON = "%d.%d" % sys.version_info[:2]
HERE = {"win32": "windows-0", "linux": "ubuntu-0", "darwin": "macos-0"}[sys.platform]
ELSEWHERE = {"win32": "ubuntu-0", "linux": "macos-0", "darwin": "windows-0"}[sys.platform]
ALL = "SMOKE-1 SMOKE-2 SMOKE-3 SMOKE-4"
GREEN = "GREEN -- 4 of 4. Made up."
RED = "RED -- some of 4 checks failed. Made up."


def smoke(*lines, status=0, crash=False, extra=""):
    """The source of a made-up smoke test: it prints the lines, then ends or crashes."""
    source = ["import os, sys", "sys.stdout.reconfigure(encoding='utf-8', errors='replace')"]
    source += ["print(%r)" % line for line in lines]
    source.append(extra)
    source.append("raise TypeError('a made-up crash')" if crash else "sys.exit(%d)" % status)
    return "\n".join(source) + "\n"


def passes(*numbers):
    return ["PASS SMOKE-%d: made up" % n for n in numbers]


def fails(*numbers):
    return ["FAIL SMOKE-%d: made up" % n for n in numbers]


def a_set(failed="none", passed="none", not_run="none", status=0, summary="GREEN",
          job=HERE + " " + PYTHON, source="measured 2000-01-01"):
    return ("\n[%s]\nfailed = %s\npassed = %s\nnot run = %s\nexit status = %s\nsummary line = %s\n"
            "image = made up\nsource = %s\n" % (job, failed, passed, not_run, status, summary, source))


ALL_PASS = a_set(passed=ALL)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.plugin = self.root / "plugins" / "made-up"
        self.ini = self.root / "scripts" / "tests" / "made-up" / "expected.ini"
        self.write(self.plugin / "tools" / "tool.py", "")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def sets(self, *sets, checks=ALL, programs="tools/tool.py", imports="none"):
        self.write(self.ini,
                   "[plugin]\nchecks = %s\nprograms = %s\nimports = %s\n" % (checks, programs, imports)
                   + "".join(sets))

    def smoke(self, *lines, **ending):
        self.write(self.plugin / "smoke-test.py", smoke(*lines, **ending))

    def start(self, machine=HERE, plugin="made-up", env=None):
        """Run the runner on the made-up repository; keep its exit status and its output."""
        done = subprocess.run([sys.executable, "-B", str(RUNNER), plugin, machine, "--root", str(self.root)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
                              env=dict(os.environ, **(env or {})))
        self.status = done.returncode
        self.output = done.stdout.decode("utf-8").replace("\r\n", "\n")

    def expect(self, status, *texts):
        self.assertEqual(status, self.status, self.output)
        for text in texts:
            self.assertIn(text, self.output)

    def expect_came(self, failed, passed, not_run, status, summary):
        """The runner says how it read the output: the three parts and the ending."""
        for name, value in (("failed", failed), ("passed", passed), ("not run", not_run),
                            ("exit status", status), ("summary line", summary)):
            self.assertRegex(self.output, r"(?m)^  %s +%s$" % (name, re.escape(str(value))))

    def moved(self):
        """The checks the runner names as moved, with the direction."""
        return re.findall(r"(?m)^  (\S+): expected (failed|passed|not run), came (failed|passed|not run)$",
                          self.output)


class WhatIsEqual(RunnerTest):
    def test_every_check_passes_as_expected(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start()
        self.expect(EQUAL)

    def test_expected_failures_are_equal_too(self):
        self.sets(a_set(failed="SMOKE-1 SMOKE-3", passed="SMOKE-2 SMOKE-4", status=1, summary="RED"))
        self.smoke(*fails(1), *passes(2), *fails(3), *passes(4), RED, status=1)
        self.start()
        self.expect(EQUAL)

    def test_an_expected_crash_after_the_second_check_is_equal(self):
        self.sets(a_set(failed="SMOKE-2", passed="SMOKE-1", not_run="SMOKE-3 SMOKE-4", status=1, summary="none"))
        self.smoke(*passes(1), *fails(2), crash=True)
        self.start()
        self.expect(EQUAL)

    def test_a_predicted_set_is_equal_too(self):
        self.sets(a_set(passed=ALL, source="predicted: made up, with a reason"))
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start()
        self.expect(EQUAL, "EQUAL to the predicted set [%s %s] of made-up" % (HERE, PYTHON))

    def test_the_set_of_another_job_may_end_on_a_negative_status(self):
        self.sets(ALL_PASS, a_set(passed="SMOKE-1", not_run="SMOKE-2 SMOKE-3 SMOKE-4", status=-9, summary="none",
                                  job="macos-1 3.9"))
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start()
        self.expect(EQUAL, "EQUAL to the measured set [%s %s] of made-up" % (HERE, PYTHON))


class HowTheOutputIsRead(RunnerTest):
    def test_the_whole_output_of_the_smoke_test_is_printed(self):
        self.sets(a_set(failed="SMOKE-2", passed="SMOKE-1", not_run="SMOKE-3 SMOKE-4", status=1, summary="none"))
        self.smoke("a first line", *passes(1), *fails(2), "       a line of advice", crash=True)
        self.start()
        self.expect(EQUAL, "a first line\n", "PASS SMOKE-1: made up\n", "FAIL SMOKE-2: made up\n",
                    "       a line of advice\n", "TypeError: a made-up crash")

    def test_three_parts_and_an_ending_with_a_summary(self):
        self.sets(a_set(failed="SMOKE-1 SMOKE-3", passed="SMOKE-2 SMOKE-4", status=1, summary="RED"))
        self.smoke(*fails(1), *passes(2), *fails(3), *passes(4), "", RED, status=1)
        self.start()
        self.expect(EQUAL)
        self.expect_came("SMOKE-1 SMOKE-3", "SMOKE-2 SMOKE-4", "none", 1, "RED")

    def test_three_parts_and_an_ending_after_a_crash(self):
        self.sets(a_set(failed="SMOKE-2", passed="SMOKE-1", not_run="SMOKE-3 SMOKE-4", status=1, summary="none"))
        self.smoke(*passes(1), *fails(2), crash=True)
        self.start()
        self.expect(EQUAL)
        self.expect_came("SMOKE-2", "SMOKE-1", "SMOKE-3 SMOKE-4", 1, "none")

    def test_a_line_that_only_mentions_a_check_is_no_check_line(self):
        self.sets(a_set(passed="SMOKE-1", not_run="SMOKE-2 SMOKE-3 SMOKE-4"))
        self.smoke(*passes(1), "  PASS SMOKE-2: indented", "see FAIL SMOKE-3: quoted", "PASSED SMOKE-4", GREEN)
        self.start()
        self.expect(EQUAL)
        self.expect_came("none", "SMOKE-1", "SMOKE-2 SMOKE-3 SMOKE-4", 0, "GREEN")

    def test_a_line_that_only_mentions_a_summary_is_no_summary_line(self):
        self.sets(a_set(passed=ALL, status=1, summary="none"))
        for line in ("see GREEN -- quoted", "  RED -- indented"):
            with self.subTest(line):
                self.smoke(*passes(1, 2, 3, 4), line, crash=True)
                self.start()
                self.expect(EQUAL)
                self.expect_came("none", ALL, "none", 1, "none")

    def test_the_smoke_test_runs_by_the_same_python_from_the_root(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3, 4), GREEN,
                   extra="print('RAN', sys.executable, '|', sys.argv[0], '|', os.path.samefile(os.getcwd(), %r))"
                         % str(self.root))
        self.start()
        self.expect(EQUAL, "RAN %s | plugins/made-up/smoke-test.py | True" % sys.executable)

    def test_bytes_that_cannot_be_decoded(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3), GREEN,
                   extra="sys.stdout.flush()\n"
                         "sys.stdout.buffer.write(b'PASS SMOKE-4: a broken byte \\xff here\\n')\n"
                         "sys.stdout.flush()\n"
                         "sys.stderr.buffer.write(b'in the encoding of the machine: \\xe6\\xf8\\xe5\\n')")
        self.start()
        self.expect(EQUAL, "a broken byte \\xff here", "in the encoding of the machine: \\xe6\\xf8\\xe5")
        self.expect_came("none", ALL, "none", 0, "GREEN")

    def test_the_shell_that_starts_the_runner_changes_nothing(self):
        self.sets(ALL_PASS)
        self.smoke("PASS SMOKE-1: \u00e6 \u2014 \u4e2d", *passes(2, 3, 4), GREEN,
                   extra="print('CHILD SEES', os.environ.get('PYTHONIOENCODING'), os.environ.get('PYTHONUTF8'))")
        for env in ({"PYTHONIOENCODING": "utf-8"}, {"PYTHONIOENCODING": "ascii"}, {"PYTHONIOENCODING": "cp1252"},
                    {"PYTHONUTF8": "1"}, {"PYTHONUTF8": "0"}):
            with self.subTest(env=env):
                self.start(env=env)
                self.expect(EQUAL, "PASS SMOKE-1: \u00e6 \u2014 \u4e2d", "CHILD SEES None None")
                self.expect_came("none", ALL, "none", 0, "GREEN")


class WhatIsDifferent(RunnerTest):
    def test_an_expected_failure_that_passes(self):
        self.sets(a_set(failed="SMOKE-2 SMOKE-3", passed="SMOKE-1 SMOKE-4", status=1, summary="RED"))
        self.smoke(*passes(1, 2), *fails(3), *passes(4), RED, status=1)
        self.start()
        self.expect(DIFFERENT)
        self.assertEqual([("SMOKE-2", "failed", "passed")], self.moved())

    def test_an_expected_pass_that_fails(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3), *fails(4), RED, status=1)
        self.start()
        self.expect(DIFFERENT, "exit status: expected 0, came 1", "summary line: expected GREEN, came RED")
        self.assertEqual([("SMOKE-4", "passed", "failed")], self.moved())

    def test_a_crash_after_the_second_check(self):
        self.sets(a_set(failed="SMOKE-4", passed="SMOKE-1 SMOKE-2 SMOKE-3", status=1, summary="RED"))
        self.smoke(*passes(1, 2), crash=True)
        self.start()
        self.expect(DIFFERENT, "summary line: expected RED, came none")
        self.assertEqual([("SMOKE-3", "passed", "not run"), ("SMOKE-4", "failed", "not run")], self.moved())

    def test_an_expected_check_that_never_ran(self):
        self.sets(a_set(failed="SMOKE-2 SMOKE-3", passed="SMOKE-1", not_run="SMOKE-4", status=1, summary="none"))
        self.smoke(*passes(1), *fails(2), crash=True)
        self.start()
        self.expect(DIFFERENT)
        self.assertEqual([("SMOKE-3", "failed", "not run")], self.moved())

    def test_a_check_that_was_not_expected_to_run(self):
        self.sets(a_set(passed="SMOKE-1 SMOKE-2", not_run="SMOKE-3 SMOKE-4", status=1, summary="none"))
        self.smoke(*passes(1, 2, 3), *fails(4), crash=True)
        self.start()
        self.expect(DIFFERENT)
        self.assertEqual([("SMOKE-3", "not run", "passed"), ("SMOKE-4", "not run", "failed")], self.moved())

    def test_a_crash_after_the_last_check_with_every_line_a_pass(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3, 4), crash=True)
        self.start()
        self.expect(DIFFERENT, "exit status: expected 0, came 1", "summary line: expected GREEN, came none")
        self.assertEqual([], self.moved())

    def test_only_the_exit_status_differs(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3, 4), GREEN, status=1)
        self.start()
        self.expect(DIFFERENT, "exit status: expected 0, came 1")
        self.assertNotIn("summary line: expected", self.output)

    def test_only_the_summary_line_differs(self):
        self.sets(a_set(failed="SMOKE-4", passed="SMOKE-1 SMOKE-2 SMOKE-3", status=1, summary="RED"))
        self.smoke(*passes(1, 2, 3), *fails(4), status=1)
        self.start()
        self.expect(DIFFERENT, "summary line: expected RED, came none")
        self.assertNotIn("exit status: expected", self.output)


class WhatStopsTheRunner(RunnerTest):
    def test_no_set_for_this_job(self):
        self.sets(a_set(passed=ALL, job=HERE + " 2.7"))
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start()
        self.expect(NO_SET, "[%s %s]" % (HERE, PYTHON))

    def test_no_set_for_a_machine_that_is_only_nearly_named(self):
        self.sets(ALL_PASS)
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start(machine=HERE + "0")
        self.expect(NO_SET)

    def test_parts_that_do_not_add_up(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        for name, bad, texts in (
                ("a check forgotten", a_set(passed="SMOKE-1 SMOKE-2 SMOKE-4"), ["SMOKE-3"]),
                ("a check in two parts", a_set(passed=ALL, failed="SMOKE-3"), ["SMOKE-3"]),
                ("a check twice in one part", a_set(passed=ALL + " SMOKE-3"), ["SMOKE-3"]),
                ("a check nobody listed", a_set(passed=ALL + " SMOKE-5"), ["SMOKE-5"]),
                ("the set of another job", ALL_PASS + a_set(passed="SMOKE-1", job="macos-1 3.9"),
                 ["[macos-1 3.9]", "SMOKE-2"])):
            with self.subTest(name):
                self.sets(bad)
                self.start()
                self.expect(DOES_NOT_ADD_UP, *texts)

    def test_a_check_the_list_does_not_name(self):
        self.sets(ALL_PASS)
        for line in ("PASS SMOKE-5: a new check", "FAIL SMOKE-10: not SMOKE-1", "PASS something else"):
            with self.subTest(line):
                self.smoke(*passes(1, 2, 3, 4), line, GREEN)
                self.start()
                self.expect(UNKNOWN_CHECK, line.split()[1].rstrip(":"))

    def test_a_check_printed_twice(self):
        self.sets(ALL_PASS)
        for again in passes(2) + fails(2):
            with self.subTest(again):
                self.smoke(*passes(1, 2, 3, 4), again, GREEN)
                self.start()
                self.expect(CHECK_TWICE, "SMOKE-2")

    def test_output_without_a_check_line(self):
        self.sets(a_set(not_run=ALL, status=1, summary="none"))
        for name, lines, crash in (("nothing at all", [], False), ("only text", ["hello", GREEN], False),
                                   ("a crash before the first check", [], True)):
            with self.subTest(name):
                self.smoke(*lines, status=1, crash=crash)
                self.start()
                self.expect(NO_CHECK_LINE)

    def test_the_smoke_test_is_not_there(self):
        self.sets(ALL_PASS)
        self.start()
        self.expect(NOT_FOUND, "plugins/made-up/smoke-test.py")

    def test_a_tool_the_smoke_test_calls_is_not_there(self):
        self.sets(a_set(failed=ALL, status=1, summary="RED"), programs="tools/tool.py tools/gone.py")
        self.smoke(*fails(1, 2, 3, 4), RED, status=1)
        self.start()
        self.expect(NOT_FOUND, "plugins/made-up/tools/gone.py")
        self.assertNotIn("FAIL SMOKE-1", self.output)

    def test_the_name_of_a_machine_of_another_system(self):
        self.sets(ALL_PASS, a_set(passed=ALL, job=ELSEWHERE + " " + PYTHON))
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start(machine=ELSEWHERE)
        self.expect(WRONG_SYSTEM, ELSEWHERE)

    def test_the_name_of_no_known_machine(self):
        self.sets(a_set(passed=ALL, job="toaster-1 " + PYTHON))
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start(machine="toaster-1")
        self.expect(WRONG_SYSTEM, "toaster-1")

    def test_a_library_that_cannot_be_imported(self):
        self.write(self.root / "library" / "library_that_works.py", "")
        self.write(self.root / "library" / "library_that_breaks.py", "raise RuntimeError('made up')\n")
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        for name, status in (("library_that_is_not_there", LIBRARY_MISSING),
                             ("library_that_breaks", LIBRARY_MISSING), ("library_that_works", EQUAL)):
            with self.subTest(name):
                self.sets(ALL_PASS, imports=name)
                self.start(env={"PYTHONPATH": str(self.root / "library")})
                self.expect(status, *([name] if status else []))

    def test_a_file_of_sets_that_cannot_be_read(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        for name, bad in (("a set twice", ALL_PASS + ALL_PASS),
                          ("a line missing", ALL_PASS.replace("exit status = 0\n", "")),
                          ("a line misspelt", ALL_PASS.replace("not run", "not-run")),
                          ("a line too many", ALL_PASS + "note = made up\n"),
                          ("an empty part", ALL_PASS.replace("failed = none", "failed =")),
                          ("an ending nobody prints", ALL_PASS.replace("GREEN", "GREN")),
                          ("a status that is no number", ALL_PASS.replace("exit status = 0", "exit status = ok")),
                          ("neither measured nor predicted", a_set(passed=ALL, source="somebody said so")),
                          ("a line without an equals sign", "\nnot a set\n")):
            with self.subTest(name):
                self.sets(bad)
                self.start()
                self.expect(SETS_UNREADABLE, "expected.ini")

    def test_a_file_of_sets_that_is_not_utf_8(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.sets(a_set(passed=ALL, source="measured 2000-01-01, \u00e6"))
        written = self.ini.read_bytes().decode("utf-8")
        for encoding, status in (("cp1252", SETS_UNREADABLE), ("utf-8", EQUAL)):
            with self.subTest(encoding):
                self.ini.write_bytes(written.encode(encoding))
                self.start()
                self.expect(status, *(["expected.ini"] if status else []))

    def test_a_plugin_section_that_lacks_a_line(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.sets(ALL_PASS)
        written = self.ini.read_bytes().decode("utf-8")
        for key in ("checks", "programs", "imports"):
            with self.subTest(key):
                self.ini.write_bytes(re.sub(r"(?m)^%s = .*\n" % key, "", written).encode("utf-8"))
                self.start()
                self.expect(SETS_UNREADABLE, "expected.ini", key)

    def test_programs_or_imports_left_empty(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        for key in ("programs", "imports"):
            for value, status in (("", SETS_UNREADABLE), ("none", EQUAL)):
                with self.subTest(key=key, value=value):
                    self.sets(ALL_PASS, **{key: value})
                    self.start()
                    self.expect(status, *(["expected.ini", "'%s'" % key] if status else []))

    def test_a_list_of_checks_that_is_empty_or_names_one_twice(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        for checks in ("none", ALL + " SMOKE-2"):
            with self.subTest(checks):
                self.sets(ALL_PASS, checks=checks)
                self.start()
                self.expect(SETS_UNREADABLE, "expected.ini", "'checks'")

    def test_a_plugin_without_a_file_of_sets(self):
        self.smoke(*passes(1, 2, 3, 4), GREEN)
        self.start()
        self.expect(SETS_UNREADABLE, "scripts/tests/made-up/expected.ini")


class TheCommittedSets(unittest.TestCase):
    """The two files the CI jobs are held against, read as the runner reads them."""

    ROOT = RUNNER.parents[2]
    PLUGINS = ("aor-kb", "aor-comm")
    # The system of each machine the workflows use, written down here a second time on purpose.
    MACHINES = {"windows-2025-vs2026": "win32", "ubuntu-24.04": "linux", "ubuntu-26.04": "linux",
                "macos-15": "darwin", "macos-26": "darwin", "macos-15-intel": "darwin",
                "macos-26-intel": "darwin", "xcode-27": "darwin"}

    def setUp(self):
        # Loaded here and not at the top, so that a runner that ends the process fails a test. No bytecode
        # is left behind, because a .pyc holds the path of its source.
        self.addCleanup(setattr, sys, "dont_write_bytecode", sys.dont_write_bytecode)
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("run_smoke", RUNNER)
        self.runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.runner)

    def test_every_set_can_be_read(self):
        for plugin in self.PLUGINS:
            with self.subTest(plugin):
                sets = self.runner.read_sets(self.ROOT, plugin)[1]
                self.assertTrue(sets, "no set at all")

    def test_aor_kb_names_the_library_it_needs(self):
        about = self.runner.read_sets(self.ROOT, "aor-kb")[0]
        self.assertIn("strictyaml", self.runner.names(about["imports"]))

    def test_every_program_named_is_there(self):
        for plugin in self.PLUGINS:
            with self.subTest(plugin):
                programs = self.runner.names(self.runner.read_sets(self.ROOT, plugin)[0]["programs"])
                self.assertTrue(programs, "no program at all")
                folder = self.ROOT / "plugins" / plugin
                self.assertEqual([], [path for path in programs if not (folder / path).is_file()])

    def jobs(self):
        return json.loads((RUNNER.parent / "jobs.json").read_text(encoding="utf-8"))

    def test_each_job_has_a_set_for_each_plugin_and_each_set_has_a_job(self):
        jobs = sorted("%s %s" % (job["os"], job["python"]) for job in self.jobs())
        self.assertTrue(jobs, "no job at all")
        for plugin in self.PLUGINS:
            with self.subTest(plugin):
                self.assertEqual(jobs, sorted(self.runner.read_sets(self.ROOT, plugin)[1]))

    def test_the_runner_knows_the_system_of_each_machine(self):
        # Asked of the table and not of a run: an unknown machine and one of another system end alike.
        known = {job["os"]: self.runner.SYSTEMS.get(job["os"].split("-")[0]) for job in self.jobs()}
        self.assertEqual(self.MACHINES, known)


if __name__ == "__main__":
    unittest.main()
