#!/usr/bin/env python3
"""Install both plugins with Claude Code where nobody is signed in, and look at what came.

    REF=<branch or tag> COMMIT=<the whole commit it stands at> python -B scripts/tests/install_check.py
    COMMIT=<the commit checked out> python -B scripts/tests/install_check.py --checkout

It ADDS A MARKETPLACE AND TWO PLUGINS to the Claude Code profile it runs in, and leaves them there, with a
small temporary folder. That is meant for a machine that is thrown away. Anywhere else give --home <new
folder>: everything then runs with that folder as an empty home, which has been tried on Windows only. It
calls no model and copies nothing to a clipboard.

What it asks, in this order. Each line begins with "ok" or "RED"; one RED makes the exit status 1. When it
cannot begin, because an argument, a variable or a program is missing, it is 2.

  1. Which system and which Claude Code this is, and which variables that begin with CLAUDE or ANTHROPIC
     are set (their names, never their values). The programs it starts do not get them, but for one it sets
     itself: CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1, which README.md names for those without an SSH key. How
     an install goes without it is not asked.
  2. `claude auth status` says in JSON that loggedIn is false. The JSON decides and not the exit status,
     which is 1 when nobody is signed in. Any other answer stops the run before anything is added. A
     missing file of credentials would show nothing: on macOS the login can lie in the Keychain. The same
     question is asked again at the end.
  3. The marketplace is added from GitHub at REF, and each plugin is installed from it. Straight after its
     install, and before the next call of `claude plugin`, the files in the plugin's folder are read:
     `claude plugin list` fills a folder that is missing or empty, so whoever reads the files after it
     cannot see an install that left nothing.
  4. The marketplace's own clone stands at COMMIT, and each plugin is listed once, enabled, in the version
     that COMMIT gives it.
  5. The files read in step 3 are those of COMMIT, by blob hash: none missing, none extra, none different.
  6. Control: the same comparison against an older release must find differences.
  7. The installed smoke test passes. Control: in a copy without one file it must fail on the check that
     needs that file. That of aor-kb is asked on Windows only, the one system aor-kb is released for, and
     not with --home: aor-kb refuses to start where the environment has moved the user's home.

--checkout takes the repository this file is in as the marketplace, in place of GitHub. It is for a pull
request, whose commit may lie in a fork and which no branch or tag here names. IT SHOWS LESS: with a local
folder Claude Code reads the plugin from that folder and not from its copy, and nothing is said about what
GitHub delivers. Step 4 then asks whether the checkout stands at COMMIT with no change under plugins/.

COMMIT and the tags of the older releases must be in the repository this file is in, so a checkout needs its
whole history. The Python that runs this needs the library in plugins/aor-kb/requirements.txt on Windows;
this file itself needs the standard library only, of Python 3.9 or later.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "Agents-On-Rails/skills"
MARKETPLACE = "aor"
PREFER_HTTPS = "CLAUDE_CODE_PLUGIN_PREFER_HTTPS"
# older: the control of step 6. checks: how many the smoke test has. without, fails: the file the control of
# step 7 lacks, and the check that must notice. smoke_on: the systems the smoke test is asked on. moved_home: whether
# it can pass with --home.
PLUGINS = {
    "aor-comm": {"older": "aor-comm--v0.1.4", "checks": 5, "fails": "SMOKE-2", "smoke_on": ("win32", "darwin", "linux"),
                 "moved_home": True, "without": "skills/aor-format-teams-message/capabilities.json"},
    "aor-kb": {"older": "aor-kb--v0.1.8", "checks": 7, "fails": "SMOKE-1", "smoke_on": ("win32",),
               "moved_home": False, "without": "tools/kb_query.py"},
}

red = []


class Stop(Exception):
    """What follows cannot be asked. The RED line that says why is printed already."""


def line(ok, what):
    print(("ok   " if ok else "RED  ") + what, flush=True)
    if not ok:
        red.append(what)


def need(ok, what):
    line(ok, what)
    if not ok:
        raise Stop


def last_words(done):
    return " / ".join((done.stdout + done.stderr).strip().splitlines()[-3:])[-400:] or "no output"


def blob(content):
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def files_in(folder):
    """Each file in the folder with its blob hash. A link is no file of the plugin, wherever it leads."""
    return {path.relative_to(folder).as_posix(): "a link" if path.is_symlink() else blob(path.read_bytes())
            for path in folder.rglob("*") if path.is_symlink() or not path.is_dir()}


def compare(want, got):
    """The names that are missing, those that are extra, and those whose content is another."""
    return (sorted(set(want) - set(got)), sorted(set(got) - set(want)),
            sorted(name for name in want if name in got and want[name] != got[name]))


class Check:
    def __init__(self, program, home, ref, commit, work):
        self.program, self.home, self.ref, self.commit, self.work = program, home, ref, commit, work    # no ref: --checkout
        self.dropped = sorted(k for k in os.environ if k.upper().startswith(("CLAUDE", "ANTHROPIC")))
        self.env = {k: v for k, v in os.environ.items() if k not in self.dropped}
        self.env[PREFER_HTTPS] = "1"
        if home != Path.home():
            self.env.update(home_variables(home))

    def run(self, *command):
        shown = "%s %s" % (Path(command[0]).name, " ".join(map(str, command[1:])))
        try:
            return subprocess.run([str(part) for part in command], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, encoding="utf-8", errors="replace", env=self.env,
                                  cwd=str(self.work), timeout=120)
        except (OSError, subprocess.TimeoutExpired) as exc:
            need(False, "%s did not run to its end: %s" % (shown, type(exc).__name__))

    def claude(self, *args):
        return self.run(self.program, *args)

    def git(self, *args):
        """What git prints. A git that fails is never taken for an empty answer."""
        done = self.run("git", *args)
        if done.returncode != 0:
            need(False, "git %s ended with %d: %s" % (" ".join(map(str, args)), done.returncode, last_words(done)))
        return done.stdout

    def files_at(self, revision, plugin):
        folder = "plugins/%s/" % plugin
        listed = self.git("-C", ROOT, "ls-tree", "-r", "-z", revision, folder)
        entries = [entry.split("\t", 1) for entry in listed.split("\0") if entry]
        if not entries:
            need(False, "git holds no file of %s at %s" % (plugin, revision))
        return {name[len(folder):]: about.split()[2] for about, name in entries}

    def nobody_signed_in(self, when):
        done = self.claude("auth", "status")
        try:
            said = json.loads(done.stdout)
        except ValueError:
            said = None
        # Nothing else of the answer is printed: with somebody signed in it would name them.
        if not isinstance(said, dict) or not isinstance(said.get("loggedIn"), bool):
            need(False, "2 signed in, asked %s: the answer cannot be read (exit %d, %d characters)"
                 % (when, done.returncode, len(done.stdout)))
        need(said["loggedIn"] is False, "2 signed in, asked %s: loggedIn is %s (exit %d)"
             % (when, json.dumps(said["loggedIn"]), done.returncode))

    def machine(self):
        line(True, "1 %s, %s, Python %s" % (platform.platform(), platform.machine(), platform.python_version()))
        done = self.claude("--version")
        need(done.returncode == 0, "1 claude --version, exit %d: %s" % (done.returncode, last_words(done)))
        line(True, "1 variables kept from the programs started here: %s" % (", ".join(self.dropped) or "none"))
        line(True, "1 set for them: %s=1" % PREFER_HTTPS)

    def plugin_command(self, *args):
        done = self.claude("plugin", *args)
        need(done.returncode == 0, "3 claude plugin %s, exit %d: %s" % (" ".join(args), done.returncode, last_words(done)))

    def install(self, plugin):
        """The folder the plugin was installed in and the files that lie there now. No call of `claude plugin`
        may come between the two: see step 3 above."""
        self.plugin_command("install", "%s@%s" % (plugin, MARKETPLACE))
        record = self.home / ".claude" / "plugins" / "installed_plugins.json"
        try:
            [entry] = json.loads(record.read_text(encoding="utf-8"))["plugins"]["%s@%s" % (plugin, MARKETPLACE)]
            folder = Path(entry["installPath"])
            return folder, files_in(folder)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            need(False, "3 the files of %s straight after its install cannot be read: %s" % (plugin, type(exc).__name__))

    def where_it_stands(self):
        """Step 4, the marketplace."""
        if self.ref:
            clone = self.home / ".claude" / "plugins" / "marketplaces" / MARKETPLACE
            head = self.git("--git-dir", clone / ".git", "rev-parse", "HEAD").strip()
            line(head == self.commit, "4 the marketplace's clone stands at %s, expected %s" % (head, self.commit))
        else:
            head = self.git("-C", ROOT, "rev-parse", "HEAD").strip()
            changed = self.git("-C", ROOT, "status", "--porcelain", "--", "plugins", ".claude-plugin").splitlines()
            line(head == self.commit and not changed, "4 the checkout stands at %s, expected %s; changed there: %s"
                 % (head, self.commit, changed or "nothing"))

    def listed(self, plugin):
        """Step 4, the plugin."""
        manifest = self.git("-C", ROOT, "show", "%s:plugins/%s/.claude-plugin/plugin.json" % (self.commit, plugin))
        version = json.loads(manifest)["version"]
        done = self.claude("plugin", "list", "--json")
        try:
            came = [(one["version"], one["enabled"]) for one in json.loads(done.stdout)
                    if one["id"] == "%s@%s" % (plugin, MARKETPLACE)]
        except (ValueError, TypeError, KeyError) as exc:
            need(False, "4 claude plugin list --json cannot be read (exit %d): %s" % (done.returncode, type(exc).__name__))
        line(came == [(version, True)], "4 %s is listed as (version, enabled) %s, expected once (%r, True)"
             % (plugin, came, version))

    def files(self, plugin, got):
        """Steps 5 and 6."""
        want = self.files_at(self.commit, plugin)
        missing, extra, different = compare(want, got)
        line(not (missing or extra or different),
             "5 %s, straight after the install: %d files, %d in the commit; missing %s, extra %s, different %s"
             % (plugin, len(got), len(want), missing, extra, different))
        older = PLUGINS[plugin]["older"]
        missing, extra, different = compare(self.files_at(older, plugin), got)
        line(bool(missing or extra or different), "6 control, against %s it must differ: missing %d, extra %d, different %d"
             % (older, len(missing), len(extra), len(different)))

    def smoke(self, plugin, installed):
        """Step 7."""
        about = PLUGINS[plugin]
        if sys.platform not in about["smoke_on"]:
            print("--   7 %s: its smoke test is not asked on this system" % plugin, flush=True)
            return
        if not about["moved_home"] and self.home != Path.home():
            print("--   7 %s: its smoke test is not asked with --home" % plugin, flush=True)
            return
        need((installed / "smoke-test.py").is_file(), "7 %s: the smoke test is among the installed files" % plugin)
        without = self.work / ("without-" + plugin)
        shutil.copytree(str(installed), str(without))
        (without / about["without"]).unlink(missing_ok=True)
        done = self.run(sys.executable, "-B", installed / "smoke-test.py")
        came = done.stdout.splitlines()
        passed = sum(one.startswith("PASS ") for one in came)
        failed = [one for one in came if one.startswith("FAIL ")]
        line(done.returncode == 0 and passed == about["checks"] and not failed and came[-1].startswith("GREEN"),
             "7 %s, the installed smoke test: exit %d, %d of %d passed; %s"
             % (plugin, done.returncode, passed, about["checks"], last_words(done)))
        done = self.run(sys.executable, "-B", without / "smoke-test.py")
        noticed = any(one.startswith("FAIL %s:" % about["fails"]) for one in done.stdout.splitlines())
        line(done.returncode != 0 and noticed, "7 control, %s without %s must fail on %s: exit %d, and it %s"
             % (plugin, about["without"], about["fails"], done.returncode, "failed" if noticed else "did not fail"))

    def all(self):
        self.machine()
        self.nobody_signed_in("before anything is added")
        installed = {}
        try:
            self.plugin_command("marketplace", "add", "%s@%s" % (REPOSITORY, self.ref) if self.ref else str(ROOT))
            for plugin in PLUGINS:
                try:
                    installed[plugin] = self.install(plugin)
                except Stop:
                    pass        # its line is RED; the other plugin is still asked
            self.where_it_stands()
        except Stop:
            installed = {}
        for plugin, (folder, got) in installed.items():
            try:
                self.listed(plugin)
                self.files(plugin, got)
                self.smoke(plugin, folder)
            except Stop:
                pass
        self.nobody_signed_in("again at the end")


def home_variables(home):
    """What makes a folder the home of a program on Windows, macOS or Linux."""
    local = home / "AppData" / "Local"
    temp = local / "Temp"
    return {"HOME": str(home), "USERPROFILE": str(home), "APPDATA": str(home / "AppData" / "Roaming"),
            "LOCALAPPDATA": str(local), "TEMP": str(temp), "TMP": str(temp), "TMPDIR": str(temp)}


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="install both plugins with Claude Code and look at what came")
    ap.add_argument("--home", type=Path, help="a new folder to use as an empty home (default: the real one)")
    ap.add_argument("--claude", default="claude", help="the program to start in place of claude")
    ap.add_argument("--checkout", action="store_true", help="install from this checkout and not from GitHub; it shows less")
    args = ap.parse_args()
    ref, commit = "" if args.checkout else os.environ.get("REF", ""), os.environ.get("COMMIT", "")
    if not (ref or args.checkout) or not re.fullmatch("[0-9a-f]{40}", commit):
        ap.error("COMMIT, a whole commit hash, must be set, and without --checkout also REF, a branch or a tag")
    program = shutil.which(args.claude)
    if not program:
        ap.error("%s is not found" % args.claude)
    home, temp = Path.home(), None
    if args.home:
        home = args.home.resolve()
        if home.exists():
            ap.error("--home must name a folder that does not exist yet")
        for name in ("APPDATA", "TEMP"):
            Path(home_variables(home)[name]).mkdir(parents=True)
        temp = home_variables(home)["TEMP"]
    work = Path(tempfile.mkdtemp(prefix="install-check-", dir=temp))
    if args.checkout:
        print("The source is this checkout and not GitHub, so this shows less: see --checkout in the file's description.")
    try:
        Check(os.path.abspath(program), home, ref, commit, work).all()
    except Stop:
        pass
    print("RESULT: " + ("RED, %d of the lines above" % len(red) if red else "GREEN"))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
