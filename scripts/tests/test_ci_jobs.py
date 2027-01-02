#!/usr/bin/env python3
"""Tests of ci_jobs.py, which says which jobs of the plugin checks run and what a red run means.

    python scripts/tests/test_ci_jobs.py

Standard library only, no network. TheCommittedList reads the committed jobs.json and the workflow
files it names. Every other test writes made-up answers of GitHub into a temporary folder, starts the
program beside this file as a workflow does, and reads its exit status and what it printed.
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

PROGRAM = Path(__file__).resolve().parent / "ci_jobs.py"
ROOT = PROGRAM.parents[2]

# The exit statuses the program promises, written down here a second time on purpose.
YES = 0
NO = 1
UNREADABLE = 3

SHA = "a" * 40
OTHER = "b" * 40
FILE = "made-up.yml"
A = {"os": "macos-15", "python": "3.9"}
B = {"os": "macos-26", "python": "3.9"}


def job(name, conclusion="success", machine=True, at="10:00", attempt=1, status="completed", **other):
    """One job as GitHub describes it. A job without a machine has no name of a runner and no step."""
    return dict({"id": 1, "name": name, "status": status, "conclusion": conclusion,
                 "runner_name": "made up 1" if machine else "", "steps": [{"name": "made up"}] if machine else [],
                 "completed_at": "2000-01-01T%s:00Z" % at if status == "completed" else None,
                 "run_attempt": attempt}, **other)


def without_machine(name, **other):
    return job(name, conclusion="cancelled", machine=False, **other)


def pages(key, items):
    return [{"total_count": len(items), key: items}]


class CiJobsTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.runs = {}
        self.write("jobs.json", [dict(A, file=FILE), dict(B, file=FILE), dict(A, file="another.yml")])

    def write(self, name, value):
        (self.root / name).write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def start(self, *arguments):
        done = subprocess.run([sys.executable, "-B", str(PROGRAM), "--list", str(self.root / "jobs.json"), *arguments],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.said = done.stdout.decode("utf-8") + done.stderr.decode("utf-8")
        self.status = done.returncode

    def expect(self, status, *words):
        self.assertEqual(status, self.status, self.said)
        for word in words:
            self.assertIn(word, self.said)

    def run_of(self, number, *jobs, event="push", sha=SHA):
        self.runs[number] = {"id": number, "event": event, "head_sha": sha}
        self.write("%d.json" % number, pages("jobs", list(jobs)))

    def plan(self, *more, output="output.txt"):
        self.write("runs.json", pages("workflow_runs", list(self.runs.values())))
        self.start("plan", "--file", FILE, "--sha", SHA, "--runs", str(self.root / "runs.json"),
                   "--jobs", str(self.root), "--output", str(self.root / output), *more)


class Plan(CiJobsTest):
    def planned(self, jobs, left_out, last_red=()):
        """What was handed on, read as a workflow reads it."""
        self.expect(YES)
        lines = (self.root / "output.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(["jobs=" + json.dumps(jobs), "left_out=" + json.dumps(left_out),
                          "last_red=" + json.dumps(list(last_red))], lines, self.said)

    def test_no_run_before_this_one(self):
        self.plan()
        self.planned([A, B], [])

    def test_a_green_job_is_left_out_and_its_run_is_named(self):
        self.run_of(7, job("macos-15 py3.9"), job("plan"))
        self.plan()
        self.planned([B], [dict(A, run=7)])
        self.expect(YES, "left out: macos-15 py3.9, green in run 7", "1 to run, 1 left out, 2 in all")

    def test_everything_green_leaves_an_empty_list(self):
        self.run_of(7, job("macos-15 py3.9"), job("macos-26 py3.9"))
        self.plan()
        self.planned([], [dict(A, run=7), dict(B, run=7)])

    def test_all_leaves_out_nothing(self):
        self.run_of(7, job("macos-15 py3.9"), job("macos-26 py3.9"))
        self.plan("--all")
        self.planned([A, B], [])

    def test_all_still_names_what_was_red(self):
        self.run_of(7, job("macos-15 py3.9", "failure"), job("macos-26 py3.9"))
        self.run_of(8, without_machine("macos-15 py3.9", at="11:00"))
        self.plan("--all")
        self.planned([A, B], [], [dict(A, run=7)])

    def test_all_without_the_answers(self):
        self.start("plan", "--file", FILE, "--all", "--output", str(self.root / "output.txt"))
        self.planned([A, B], [])

    def test_all_with_half_of_the_answers_or_with_one_that_cannot_be_read(self):
        self.write("runs.json", "{")
        runs, jobs = ("--runs", str(self.root / "runs.json")), ("--jobs", str(self.root))
        for name, answers in (("no --jobs", ("--sha", SHA, *runs)), ("no --runs", ("--sha", SHA, *jobs)),
                              ("no --sha", (*runs, *jobs)), ("runs that are no JSON", ("--sha", SHA, *runs, *jobs))):
            with self.subTest(name):
                self.start("plan", "--file", FILE, "--all", *answers, "--output", str(self.root / "output.txt"))
                self.expect(UNREADABLE, "cannot be read")
                self.assertFalse((self.root / "output.txt").exists(), "something was handed on")

    def test_a_red_job_that_then_got_no_machine_is_handed_on_as_red(self):
        self.run_of(7, job("macos-15 py3.9", "failure", at="10:00"), job("macos-26 py3.9", at="10:00"))
        self.run_of(8, without_machine("macos-15 py3.9", at="11:00"))
        self.plan()
        self.planned([A], [dict(B, run=7)], [dict(A, run=7)])

    def test_a_red_job_that_was_green_later_is_not_handed_on_as_red(self):
        self.run_of(7, job("macos-15 py3.9", "failure", at="10:00"))
        self.run_of(8, job("macos-15 py3.9", at="11:00"))
        self.plan()
        self.planned([B], [dict(A, run=8)])

    def test_a_job_that_is_not_green_runs_again(self):
        for name, one in (("a red test", job("macos-15 py3.9", "failure")),
                          ("stopped while it ran", job("macos-15 py3.9", "cancelled")),
                          ("no machine", without_machine("macos-15 py3.9")),
                          ("not ended", job("macos-15 py3.9", None, status="in_progress")),
                          ("green without a runner", job("macos-15 py3.9", runner_name="")),
                          ("green without a step", job("macos-15 py3.9", steps=[]))):
            with self.subTest(name):
                self.run_of(7, one)
                self.plan()
                self.expect(YES, "to run:   macos-15 py3.9")

    def test_the_newest_result_counts_whatever_the_order_in_the_answer(self):
        green, red = job("macos-15 py3.9", at="10:00"), job("macos-15 py3.9", "failure", at="11:00")
        for name, first, second, says in (("green, then red", green, red, "to run:   macos-15 py3.9, failure in run"),
                                          ("red, then green", dict(red, completed_at=green["completed_at"]),
                                           dict(green, completed_at=red["completed_at"]), "left out: macos-15 py3.9")):
            for numbers in ((7, 8), (8, 7)):
                with self.subTest(name, numbers=numbers):
                    self.runs = {}
                    self.run_of(numbers[0], first)
                    self.run_of(numbers[1], second)
                    self.plan()
                    self.expect(YES, says)

    def test_a_later_attempt_of_one_run_counts(self):
        self.run_of(7, job("macos-15 py3.9", "failure", at="10:00"), job("macos-15 py3.9", at="11:00", attempt=2))
        self.plan()
        self.planned([B], [dict(A, run=7)])

    def test_no_machine_after_a_green_one_changes_nothing(self):
        self.run_of(7, job("macos-15 py3.9", at="10:00"))
        self.run_of(8, without_machine("macos-15 py3.9", at="11:00"))
        self.plan()
        self.planned([B], [dict(A, run=7)])

    def test_runs_that_do_not_count(self):
        for name, about in (("another commit", {"sha": OTHER}), ("a pull request", {"event": "pull_request"})):
            with self.subTest(name):
                self.run_of(7, job("macos-15 py3.9"), **about)
                (self.root / "output.txt").unlink(missing_ok=True)
                self.plan()
                self.planned([A, B], [])
                self.expect(YES, "not counted: run 7")

    def test_a_machine_whose_name_only_begins_alike(self):
        self.run_of(7, job("macos-15-intel py3.9"), job("macos-15 py3.90"))
        self.plan()
        self.planned([A, B], [])

    def test_what_cannot_be_read_is_never_all_green(self):
        green = [job("macos-15 py3.9"), job("macos-26 py3.9")]
        good = pages("workflow_runs", [{"id": 7, "event": "push", "head_sha": SHA}])
        for name, runs, jobs in (
                ("runs that are no JSON", "{", pages("jobs", green)),
                ("runs that are empty", "", pages("jobs", green)),
                ("runs without a page", [], pages("jobs", green)),
                ("GitHub's error in place of runs", {"message": "made up"}, pages("jobs", green)),
                ("fewer runs than GitHub counts", [dict(good[0], total_count=2)], pages("jobs", green)),
                ("a run without its commit", pages("workflow_runs", [{"id": 7, "event": "push"}]), pages("jobs", green)),
                ("jobs that are no JSON", good, "[{"),
                ("jobs without a page", good, []),
                ("fewer jobs than GitHub counts", good, [{"total_count": 3, "jobs": green}]),
                ("a job without its end", good, pages("jobs", [dict(green[0], completed_at=None)])),
                ("a job without its result", good, pages("jobs", [{"id": 1, "name": "macos-15 py3.9"}])),
                ("no jobs for a run", good, None)):
            with self.subTest(name):
                for left in self.root.glob("[7r]*.json"):
                    left.unlink()
                self.write("runs.json", runs)
                if jobs is not None:
                    self.write("7.json", jobs)
                self.start("plan", "--file", FILE, "--sha", SHA, "--runs", str(self.root / "runs.json"),
                           "--jobs", str(self.root), "--output", str(self.root / "output.txt"))
                self.expect(UNREADABLE, "cannot be read")
                self.assertFalse((self.root / "output.txt").exists(), "something was handed on")

    def test_a_list_of_jobs_that_cannot_be_used(self):
        for name, value in (("no JSON", "["), ("no list", {}), ("a key too few", [dict(A)]),
                            ("a key too many", [dict(A, file=FILE, note="made up")]),
                            ("a Python as a number", [dict(A, file=FILE, python=3.9)]),
                            ("a job twice", [dict(A, file=FILE), dict(A, file=FILE)]),
                            ("no job of this file", [dict(A, file="another.yml")])):
            with self.subTest(name):
                self.write("jobs.json", value)
                self.plan("--all")
                self.expect(UNREADABLE, "jobs.json")

    def test_without_the_answers_it_plans_nothing(self):
        self.start("plan", "--file", FILE)
        self.expect(UNREADABLE, "--all")


class Red(CiJobsTest):
    def red(self, *jobs, planned=(A, B), last_red=(), result="success"):
        self.write("run.json", pages("jobs", list(jobs)))
        self.start("red", "--plan-result", result, "--planned", planned if isinstance(planned, str) else json.dumps(planned),
                   "--last-red", last_red if isinstance(last_red, str) else json.dumps(last_red),
                   "--run-jobs", str(self.root / "run.json"))

    def test_both_green(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9"), job("plan"))
        self.expect(YES, "no test is red; 2 jobs planned")

    def test_a_job_without_a_machine_is_not_red(self):
        self.red(job("macos-15 py3.9"), without_machine("macos-26 py3.9"))
        self.expect(YES, "macos-26 py3.9", "it had no machine")

    def test_a_red_test_of_an_earlier_run_is_not_forgotten_when_this_run_gets_no_machine(self):
        """From the answers to the earlier run, through what plan hands on, to what red says."""
        self.run_of(7, job("macos-15 py3.9"), job("macos-26 py3.9", "failure"))
        self.plan()
        self.expect(YES)
        lines = (self.root / "output.txt").read_text(encoding="utf-8").splitlines()
        handed = dict(line.split("=", 1) for line in lines)
        self.assertIn("last_red", handed, self.said)
        self.red(without_machine("macos-26 py3.9"), planned=handed["jobs"], last_red=handed["last_red"])
        self.expect(NO, "in run 7", "RED: 1 of these jobs")

    def test_a_job_that_had_a_machine_is_judged_by_this_run_alone(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9"), last_red=[dict(B, run=7)])
        self.expect(YES, "no test is red")
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9", "timed_out"), last_red=[dict(B, run=7)])
        self.expect(NO, "ended with 'timed_out'")
        self.assertNotIn("run 7", self.said)

    def test_the_last_red_result_of_one_job_says_nothing_of_another(self):
        self.red(job("macos-15 py3.9"), without_machine("macos-26 py3.9"), last_red=[dict(A, run=7)])
        self.expect(YES, "no test is red")

    def test_an_empty_plan_is_green(self):
        self.red(job("plan"), planned=[])
        self.expect(YES, "0 jobs planned")

    def test_a_job_with_a_machine_that_did_not_end_in_success(self):
        for name, one in (("a red test", job("macos-26 py3.9", "failure")),
                          ("stopped, as when its time is up", job("macos-26 py3.9", "cancelled")),
                          ("timed out", job("macos-26 py3.9", "timed_out")),
                          ("cancelled with a runner and no step", job("macos-26 py3.9", "cancelled", steps=[])),
                          ("cancelled with a step and no runner", job("macos-26 py3.9", "cancelled", runner_name=None)),
                          ("failed without a machine", job("macos-26 py3.9", "failure", machine=False)),
                          ("green without a machine", job("macos-26 py3.9", machine=False)),
                          ("skipped", job("macos-26 py3.9", "skipped", machine=False))):
            with self.subTest(name):
                self.red(job("macos-15 py3.9"), one)
                self.expect(NO, "macos-26 py3.9", "RED: 1 of these jobs")

    def test_a_red_test_is_not_forgotten_when_the_next_attempt_gets_no_machine(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9", "failure", at="10:00"),
                 without_machine("macos-26 py3.9", at="11:00", attempt=2))
        self.expect(NO, "ended with 'failure'")

    def test_a_red_test_that_a_later_attempt_made_green(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9", "failure", at="10:00"),
                 job("macos-26 py3.9", at="11:00", attempt=2))
        self.expect(YES)

    def test_a_red_job_that_was_not_planned(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9", "failure"), planned=[A])
        self.expect(NO, "RED: 1 of these jobs")

    def test_a_planned_job_that_is_not_there(self):
        self.red(job("macos-15 py3.9"))
        self.expect(NO, "RED: planned, and not in this run")

    def test_a_planned_job_that_has_not_ended(self):
        self.red(job("macos-15 py3.9"), job("macos-26 py3.9", None, status="queued", machine=False))
        self.expect(NO, "RED: has not ended")

    def test_a_plan_that_did_not_end_well(self):
        for result in ("failure", "cancelled", "skipped", ""):
            with self.subTest(result):
                self.red(job("plan", "failure"), planned="", result=result)
                self.expect(NO, "RED: the job that plans ended with '%s'" % result)

    def test_what_cannot_be_read(self):
        for planned in ("", "[", "{}", '[{"os": "macos-15"}]'):
            with self.subTest(planned):
                self.red(job("macos-15 py3.9"), planned=planned)
                self.expect(UNREADABLE, "--planned")
        for last_red in ("", "[", "{}", json.dumps([A])):
            with self.subTest(last_red=last_red):
                self.red(job("macos-15 py3.9"), planned=[A], last_red=last_red)
                self.expect(UNREADABLE, "--last-red")
        self.write("run.json", "")
        self.start("red", "--plan-result", "success", "--planned", "[]", "--last-red", "[]",
                   "--run-jobs", str(self.root / "run.json"))
        self.expect(UNREADABLE, "run.json")

    def test_it_does_not_start_without_the_list_of_what_was_red(self):
        self.write("run.json", pages("jobs", []))
        self.start("red", "--plan-result", "success", "--planned", "[]", "--run-jobs", str(self.root / "run.json"))
        self.assertNotIn(self.status, (YES, NO), self.said)
        self.assertIn("--last-red", self.said)


class Seen(CiJobsTest):
    def seen(self, *jobs, left_out=()):
        self.write("run.json", pages("jobs", list(jobs)))
        self.start("seen", "--left-out", left_out if isinstance(left_out, str) else json.dumps(left_out),
                   "--run-jobs", str(self.root / "run.json"))

    def test_both_in_this_run(self):
        self.seen(job("macos-15 py3.9"), job("macos-26 py3.12"), without_machine("macos-26 py3.9"))
        self.expect(YES, "macos-15 py3.9 in this run", "macos-26 py3.12 in this run")

    def test_one_of_them_in_a_run_the_plan_named(self):
        self.seen(job("macos-15 py3.9"), left_out=[dict(B, run=7)])
        self.expect(YES, "macos-26 py3.9 in run 7")

    def test_one_of_them_not_green(self):
        for name, one in (("not there", job("plan")), ("no machine", without_machine("macos-26 py3.9")),
                          ("red", job("macos-26 py3.9", "failure"))):
            with self.subTest(name):
                self.seen(job("macos-15 py3.9"), one)
                self.expect(NO, "macos-26: RED")

    def test_green_and_then_red_does_not_count(self):
        self.seen(job("macos-15 py3.9"), job("macos-26 py3.9", at="10:00"),
                  job("macos-26 py3.9", "failure", at="11:00", attempt=2))
        self.expect(NO, "macos-26: RED")

    def test_the_intel_machines_do_not_count(self):
        self.seen(job("macos-15-intel py3.9"), job("macos-26-intel py3.9"),
                  left_out=[{"os": "macos-15-intel", "python": "3.15", "run": 7}])
        self.expect(NO, "macos-15: RED", "macos-26: RED")

    def test_a_plan_that_handed_nothing_on(self):
        self.seen(job("macos-15 py3.9"), job("macos-26 py3.9"), left_out="")
        self.expect(UNREADABLE, "--left-out")


class TheCommittedList(unittest.TestCase):
    """scripts/tests/jobs.json, read as the program reads it."""

    def test_the_program_can_plan_from_it(self):
        jobs = json.loads((PROGRAM.parent / "jobs.json").read_text(encoding="utf-8"))
        files = sorted({one["file"] for one in jobs})
        self.assertTrue(files, "no job at all")
        for file in files:
            with self.subTest(file):
                self.assertTrue((ROOT / ".github" / "workflows" / file).is_file(), "no such workflow file")
                done = subprocess.run([sys.executable, "-B", str(PROGRAM), "plan", "--file", file, "--all"],
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                said = done.stdout.decode("utf-8")
                self.assertEqual(YES, done.returncode, said)
                self.assertIn("jobs=" + json.dumps([{"os": one["os"], "python": one["python"]}
                                                    for one in jobs if one["file"] == file]), said.splitlines())

    def test_each_workflow_file_asks_for_its_own_jobs_and_names_them_as_the_program_does(self):
        jobs = json.loads((PROGRAM.parent / "jobs.json").read_text(encoding="utf-8"))
        for file in sorted({one["file"] for one in jobs}):
            text = (ROOT / ".github" / "workflows" / file).read_text(encoding="utf-8")
            for asked in (r"/actions/workflows/([^/]+)/runs\?", r"ci_jobs\.py\"? plan \$all --file (\S+)"):
                with self.subTest(file, asked=asked):
                    self.assertEqual([file], re.findall(asked, text))
            with self.subTest(file, asked="the name of a test job"):
                self.assertEqual(1, text.count("\n    name: ${{ matrix.os }} py${{ matrix.python }}\n"))


if __name__ == "__main__":
    unittest.main()
