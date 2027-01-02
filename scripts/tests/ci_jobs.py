#!/usr/bin/env python3
"""Which jobs of the plugin checks a run starts, and what it means when that run is red.

    python scripts/tests/ci_jobs.py plan --file plugin-checks.yml --sha <commit> --runs runs.json --jobs <folder>
    python scripts/tests/ci_jobs.py plan --file plugin-checks.yml --all
    python scripts/tests/ci_jobs.py red  --plan-result success --planned '<list>' --last-red '<list>' --run-jobs jobs.json
    python scripts/tests/ci_jobs.py seen --left-out '<list>' --run-jobs jobs.json

scripts/tests/jobs.json lists the jobs: the workflow file each belongs to, its machine and its Python.

plan  prints the jobs of one workflow file that still have to run for one commit. A job is left out when
      its newest result that came from a machine, over all runs of that file for that commit, is
      `success`; each job left out is named with the run that has it. Runs that a pull request started do
      not count, because they tested the merge and not the commit. --all leaves out nothing.
      Beside the jobs to run and those left out it hands on a third list, last_red: each job to run whose
      newest result from a machine, over the same runs, was not green, with the run that has it. With --all
      this list is empty unless the runs are given too.
      With --output the three lists are also written there as `jobs=...`, `left_out=...` and `last_red=...`.
red   asks whether a red run means a red test. It is red when the plan did not end well, when a planned job
      is missing or has not ended, and when a test job that had a machine did not end in success. It stays
      green for a job without a machine, unless that job stands in last_red: then its newest result from a
      machine is still a red one, and the line names the run. A job that had a machine in this run is judged
      by this run alone.
seen  asks whether macOS 15 and macOS 26 were each seen green on an Apple chip, in this run or in a run that
      the plan named.

last_red and left_out are what plan knew when it ran, and "Re-run failed jobs" does not run plan again. So for
a commit with several runs the newest run is the one to read.

This program never asks the network. It reads what GitHub answered to
`gh api --paginate --slurp ".../actions/workflows/<file>/runs?head_sha=<commit>&per_page=100"` and to
`gh api --paginate --slurp ".../actions/runs/<run>/jobs?filter=all&per_page=100"`; for plan the second kind
lies in one folder, one <run>.json for each run. filter=all brings the jobs of every attempt.

A job without a machine is `cancelled`, with no name of a runner and no step: GitHub ended it after a wait. One
that was still waiting when a person cancelled the run would probably look the same; nobody has tried it. Any
other mixture counts as red.

Exit statuses. plan: 0 when it handed the lists on. red: 0 when no job is red, 1 when one is or the plan did
not end well. seen: 0 when both were seen green, 1 when one was not. Each of the three: 3 when something could
not be read, which is never taken for "all green". Standard library only, for Python 3.9 and later.
"""
import argparse
import json
import re
import sys
from pathlib import Path

GREEN = 0
RED = 1
UNREADABLE = 3

SEEN = ("macos-15", "macos-26")     # by exactly these names: the Intel machines have others


class Unreadable(Exception):
    pass


def parsed(raw, what):
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise Unreadable("%s is not JSON (%s)" % (what, exc))


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Unreadable("%s cannot be read (%s)" % (path, type(exc).__name__))


def list_of(value, keys, what):
    """The value, when it is a list of objects that hold these keys and no other, each a string or a number."""
    if not isinstance(value, list) or not all(
            isinstance(one, dict) and sorted(one) == sorted(keys)
            and all(isinstance(v, (str, int)) and v != "" for v in one.values()) for one in value):
        raise Unreadable("%s is not a list of objects with the keys %s" % (what, ", ".join(keys)))
    return value


def name_of(job):
    """The name the workflow gives a test job, and by which GitHub's answer is searched."""
    return "%s py%s" % (job["os"], job["python"])


def jobs_of(path, file):
    jobs = list_of(parsed(read(path), path), ("file", "os", "python"), path)
    names = [(job["file"], name_of(job)) for job in jobs]
    twice = sorted({"%s: %s" % name for name in names if names.count(name) > 1})
    if twice:
        raise Unreadable("%s holds a job twice: %s" % (path, ", ".join(twice)))
    mine = [job for job in jobs if job["file"] == file]
    if not mine:
        raise Unreadable("%s holds no job of %s" % (path, file))
    return mine


def pages(path, key, needed):
    """What GitHub's pages hold under this key, all of it, each item with the fields that are asked later."""
    found = parsed(read(path), path)
    if not isinstance(found, list) or not found or not all(
            isinstance(page, dict) and isinstance(page.get(key), list) and isinstance(page.get("total_count"), int)
            for page in found):
        raise Unreadable("%s does not hold pages of '%s'" % (path, key))
    items = [item for page in found for item in page[key]]
    if len(items) < found[-1]["total_count"]:
        raise Unreadable("%s holds %d of %d %s" % (path, len(items), found[-1]["total_count"], key))
    for item in items:
        lacks = [field for field in needed if not isinstance(item, dict) or field not in item]
        if lacks:
            raise Unreadable("%s: one of the %s has no '%s'" % (path, key, lacks[0]))
    return items


def test_jobs(path):
    """The test jobs in one of GitHub's answers, by name; the other jobs of the workflow are passed over."""
    by_name = {}
    for job in pages(path, "jobs", ("id", "name", "status", "conclusion", "runner_name", "completed_at", "run_attempt")):
        if re.fullmatch(r"\S+ py[0-9.]+", str(job["name"])):
            by_name.setdefault(job["name"], []).append(job)
    return by_name


def kind(job):
    if job["status"] != "completed":
        return "not ended"
    steps = job.get("steps")        # may be left out for a job that has not begun
    if job["conclusion"] == "cancelled" and not job["runner_name"] and not steps:
        return "no machine"
    if job["conclusion"] == "success" and job["runner_name"] and steps:
        return "green"
    return "red"


def newest(jobs):
    """The newest ended result with a machine, or None."""
    ended = [job for job in jobs if kind(job) in ("green", "red")]
    for job in ended:
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(job["completed_at"])):
            raise Unreadable("the job '%s' has ended at no time that can be read" % job["name"])
    return max(ended, key=lambda job: (job["completed_at"], job["run_attempt"], job["id"]), default=None)


def plan(args):
    jobs = jobs_of(args.list, args.file)
    results = {}
    if args.runs or args.jobs or not args.all:
        if not (args.sha and args.runs and args.jobs):
            raise Unreadable("plan needs --sha, --runs and --jobs together, or --all without --runs and --jobs")
        for run in pages(args.runs, "workflow_runs", ("id", "event", "head_sha")):
            if run["head_sha"] != args.sha:
                print("not counted: run %s, of another commit" % run["id"])
            elif run["event"] == "pull_request":
                print("not counted: run %s, which a pull request started" % run["id"])
            else:
                for name, found in test_jobs(Path(args.jobs) / ("%s.json" % run["id"])).items():
                    results.setdefault(name, []).extend(dict(job, run=run["id"]) for job in found)
    to_run, left_out, last_red = [], [], []
    for job in jobs:
        last = newest(results.get(name_of(job), []))
        if last and kind(last) == "green" and not args.all:
            left_out.append({"os": job["os"], "python": job["python"], "run": last["run"]})
            print("left out: %s, green in run %s" % (name_of(job), last["run"]))
        else:
            to_run.append({"os": job["os"], "python": job["python"]})
            if last and kind(last) != "green":
                last_red.append({"os": job["os"], "python": job["python"], "run": last["run"]})
            print("to run:   %s%s" % (name_of(job), ", %s in run %s" % (last["conclusion"], last["run"]) if last else ""))
    print("%d to run, %d left out, %d in all" % (len(to_run), len(left_out), len(jobs)))
    lines = "jobs=%s\nleft_out=%s\nlast_red=%s\n" % tuple(json.dumps(one) for one in (to_run, left_out, last_red))
    print(lines, end="")
    if args.output:
        with open(args.output, "a", encoding="utf-8", newline="\n") as out:
            out.write(lines)
    return GREEN


def red(args):
    if args.plan_result != "success":
        print("RED: the job that plans ended with '%s', so nothing says which tests had to run" % args.plan_result)
        return RED
    planned = [name_of(job) for job in list_of(parsed(args.planned, "--planned"), ("os", "python"), "--planned")]
    last_red = list_of(parsed(args.last_red, "--last-red"), ("os", "python", "run"), "--last-red")
    red_in = {name_of(job): job["run"] for job in last_red}
    came = test_jobs(args.run_jobs)
    bad = 0
    for name in planned + sorted(set(came) - set(planned)):
        kinds = [kind(job) for job in came.get(name, [])]
        last = newest(came.get(name, []))
        if not kinds:
            says = "RED: planned, and not in this run"
        elif "not ended" in kinds:
            says = "RED: has not ended"
        elif last:
            says = "ok: green" if kind(last) == "green" else "RED: had a machine, or half of one, and ended with '%s'" % last["conclusion"]
        elif name in red_in:
            says = "RED: it had no machine here, and when it last had one, in run %s, it was not green" % red_in[name]
        else:
            says = "ok: no test is red here, because it had no machine: GitHub ended the wait, or perhaps a person cancelled the run"
        bad += says.startswith("RED")
        print("%-28s %s" % (name, says))
    print("RED: %d of these jobs" % bad if bad else "no test is red; %d jobs planned" % len(planned))
    return RED if bad else GREEN


def seen(args):
    left_out = list_of(parsed(args.left_out, "--left-out"), ("os", "python", "run"), "--left-out")
    green = [(name.split(" ")[0], name, "this run") for name, jobs in sorted(test_jobs(args.run_jobs).items())
             if kind(newest(jobs) or {"status": "none"}) == "green"]
    green += [(job["os"], name_of(job), "run %s" % job["run"]) for job in left_out]
    missing = 0
    for machine in SEEN:
        where = ["%s in %s" % (name, run) for system, name, run in green if system == machine]
        missing += not where
        print("%s: %s" % (machine, "green: " + ", ".join(where) if where else "RED: no green job, here or in a run the plan named"))
    return RED if missing else GREEN


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="which jobs of the plugin checks run, and what red means")
    ap.add_argument("--list", default=str(Path(__file__).resolve().parent / "jobs.json"), help="the list of all jobs")
    subs = ap.add_subparsers(dest="what", required=True)
    one = subs.add_parser("plan", help="the jobs that still have to run for a commit")
    one.add_argument("--file", required=True, help="the workflow file, by its name alone")
    one.add_argument("--sha", help="the commit")
    one.add_argument("--runs", help="GitHub's answer: the runs of that file for that commit")
    one.add_argument("--jobs", help="a folder with GitHub's answer for each of those runs, <run>.json")
    one.add_argument("--all", action="store_true", help="leave out nothing; with the answers it still names what was red")
    one.add_argument("--output", help="a file to add the three lists to, as GITHUB_OUTPUT wants them")
    one = subs.add_parser("red", help="exit 1 when a job is red, or the plan broke or was not carried out")
    one.add_argument("--plan-result", required=True, help="how the job that plans ended")
    one.add_argument("--planned", required=True, help="the list `jobs` that plan gave")
    one.add_argument("--last-red", required=True, help="the list `last_red` that plan gave")
    one.add_argument("--run-jobs", required=True, help="GitHub's answer: the jobs of this run")
    one = subs.add_parser("seen", help="exit 1 unless macOS 15 and 26 each have a green job")
    one.add_argument("--left-out", required=True, help="the list `left_out` that plan gave")
    one.add_argument("--run-jobs", required=True, help="GitHub's answer: the jobs of this run")
    args = ap.parse_args()
    try:
        return {"plan": plan, "red": red, "seen": seen}[args.what](args)
    except Unreadable as exc:
        print("ci_jobs: STOP, cannot be read: %s" % exc)
        return UNREADABLE


if __name__ == "__main__":
    sys.exit(main())
