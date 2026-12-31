#!/usr/bin/env python3
"""Tests of ten things aor-kb must get right, most of them about places on the disk.

    python scripts/tests/aor-kb/test_safeguards.py [--root <copy of the repository>] [<name of a test> ...]

1. `--config` works in kb_query.py and kb_lint.py however its path is written: relative, or through a
   linked folder, also when a path is given beside it. These tests run on every system.
2. A line that begins with `~` in the list of work folders blocks the folder it names under the user's home
   folder. The home folder is asked of the system and never taken from the environment: on Windows it is
   read from the process token, on macOS and Linux from the system's list of accounts. A line that cannot
   be followed stops the tool. A byte order mark in front of the first line changes none of this,
   nor does the prefix Windows allows in front of a full path, on the folder or on the line. A folder that
   a command adds to that list, or to the registry of workspaces, gets a line of its own, also when the last
   line had no line end.
   These tests run on every system, but for the one of that prefix and the one of a backslash after the
   `~`, which are for Windows. A folder is blocked too when the list names it in another spelling than the
   disk has; that is tested on a Mac, with one control on Linux and one on every system. A line that is no
   full path stops the tool, tested with lines of its own on Windows and with others on macOS and Linux,
   where one that begins with `~` and a backslash stops it too. The message writes out a character that does
   not show. A line that holds a NUL stops the tool too, and so do on Windows one that names a server and no
   share, one with a character that no folder's name can have there, and one onto which a second folder with
   a drive letter has run. A list that is not UTF-8 stops it as well, and stays as it is. So does a line that
   holds U+FFFD, which a program writes for a letter it could not read, and the message has the way out for a
   folder that is really called so; in a comment it stops nothing. A letter that became another character (`?` off
   Windows, another letter, none at all) cannot be told from a name, nor can a character that was added and does
   not show, so no test asks for that. A folder whose name
   ends in a blank is blocked once a command has added it: a no-break space on every system, an ordinary
   space on macOS and Linux only, since Windows drops it.
   Blanks that a hand left behind a line hide no folder, and a comment line with a folder on its end stays one.
   The command that adds a folder refuses one that a line cannot hold, also when only a folder above it has
   U+FFFD in its name, and then says first to type the name again; it writes nothing when a line of the
   list stops the tool, and does not call a folder protected that the list does not block afterwards.
3. A file that a link takes out of the knowledge base is not served, not listed and not changed, and the
   tool says that it was not read. No test here holds that for --as-of, where such a file is still read.
   With --changed --hook, as a commit hook calls it, the same holds, and "check" and "fix" refuse a commit
   that holds such a file, say how to leave it out, and write nothing. One that was committed earlier does
   not refuse a commit by itself. When the tool cannot find out where a file leads, "kb_lint.py check" does
   not pass. A linked folder inside the claims folder is tested on Windows only: elsewhere the tools' walk
   of the claims folder does not go into one, so nothing there would find the file behind it. A link to a
   single file is tested on macOS and Linux only. There, what a commit hook does with a staged file that a
   link takes out is tested for a link to a single file, and not for one to a folder.
   The way out that the refusal prints is followed to the letter, up to a commit that goes through, and the commit is
   looked at: for an ordinary commit, also with a file that was moved to behind the link, and at the end of a merge, a
   cherry-pick, a revert and a rebase; for a merge besides with a file that was moved, with one that was in conflict
   itself, and with a text that is staged and nowhere else. That is tested on Windows, through a linked folder; on macOS
   and Linux with a link to a single file that the other side of a merge holds. Where a rebase stopped to edit a commit,
   the way out is that of an ordinary commit. Where it cannot be told whether the commit at which it stopped is made, also
   where a later pick looks like the open conflict, or more than one thing is being ended, or a merge of more than two,
   or a `git am`, or git cannot be asked, no line is printed; for all but the first, what git keeps then is put there by
   hand, and for the first in part. What to do where a rebase of the older kind stopped because a file that git does
   not know lies in the way is said for that kind alone, and followed: on Windows. Followed to the letter too is the way
   that takes a file out of git which was committed earlier and lies behind a link that leads nowhere, while a newer text
   of it is staged: on Windows through a linked folder, and on every system where it is played that the system does not
   say where the file leads. That other staged work can stay out of that commit is tested behind a linked folder on
   Windows. That an own file can take the place of a link which git holds and the disk does not is
   tested on every system, in a repository told to write links as ordinary files. Each line that is printed with the name
   of a file or a folder acts on that very name, whatever signs it holds: tested in bash, which on Windows is Git's own,
   and in PowerShell, for the lines of a fix on every system that has the shell, and for those of a merge on Windows.
4. The user's settings folder is asked of the system and no variable moves it. Where it cannot be found,
   or the system names a home folder that is empty or no full path, the tool stops in one line, and on a
   system it does not know it stops with a status of its own. On macOS and Linux, what the tool makes for
   the settings is for its owner alone, and `init` stops in one line where one of its names is taken by
   something that is no file. On Windows the tool passes no mode for the folder, and `init` does not ask
   that its files be new.
5. A link is not registered in the place of the folder it leads to: not as a work folder, on any system,
   and not as a workspace on Windows, where a tool can be started in a link. A registered folder is known
   again when it is reached in another spelling, and one that lies in another is refused in any spelling.
   That is tested on a Mac, and on Windows, where the comparison of names a Mac has is played; two controls
   run on Linux, and four run on every system, three of which play a disk that gives its folders no numbers.
   Where a folder is refused, or the registry stops the tool, because one folder stands there under two
   names, the message names the registry file and the way out: tested on a Mac and on Windows in the same
   way, and on every system that a folder inside a registered one is refused in other words, that a
   registered folder which is not there is named with the file, and that a byte order mark in front of the
   registry changes nothing. On every system too, the registry stops the tool with the name of the file when
   it holds a folder inside another one, and then with the choice of each, when a choice is none of the three,
   and when it is not UTF-8. A work folder that holds the root of an instance is refused, on every system, and
   in any spelling, which is tested on a Mac and on Windows as above; one of the controls on Linux is for this, and
   one with the disk that gives no numbers. In the same way it is tested that "kb_capture.py verify-boundary" names
   a knowledge base typed in other capitals as the disk does, and blocks one of another owner in either spelling.
   Off Windows a root that is no full path is left out of that: tested on macOS and Linux with the shipped
   template, and played on Windows, where one more test holds that such a root is compared there as before. A command
   that is told to use such an instance quotes the root as it was written; that is tested in the same two ways.
6. A file of a knowledge base is the same file however its name was typed, and under --hook no file is passed over
   in silence because of its name. A path typed in other capitals than the disk has is tested on a Mac, and on
   Windows, where what resolve() gives on a Mac is played; no such play says anything about Linux. Topic names that
   differ in capitals, or in how an accent is written, are one topic: tested on every system for a topic that is
   there once, on Linux for two that differ in capitals, and on Windows and Linux for two that differ in an accent.
   That two names with "ss" and a sharp s stay two is tested on Windows and Linux; a Mac's disk commonly takes them
   as one, and that the line which asks for a merge names no such pair is tested on every system, in git's index alone.
   Where git holds an id under two names for which the disk has one file, the message gives no claim a new id and prints
   no line, and every claim lies in one of the places that the README names: tested for names that differ in capitals on
   Windows and a Mac, in a clone and in a merge, also where the disk lists the file by a third name or git holds three, for
   "ss" and a sharp s on every system, played off a Mac, and for a short name on Windows. The line that asks for a merge
   asks for copies first: tested on Windows and a Mac in a clone that shows one of two texts, and on Windows and Linux where
   the disk has both. That the advice stays for two files is tested on every system, for a linked folder on Windows. On a
   disk that takes "ss" and a sharp s as one, what is typed by the one name is the entry that has the other: the topic of
   a capture, the folder of a new topic, a file given to "check" and the claims folder in the config. That is tested on a Mac, and on Windows and
   Linux, where such a disk is played; on every system, none is picked where the file has two listed names, or
   where the system does not say which file one of them is, or gives no numbers; a link is not taken for what it
   leads to, and a capture does not go into a reserved file in this way. Where git holds the claims folder under
   the typed name alone, the folder goes by that name; where git has the listed one, or neither, by the listed one;
   and where git has both, a commit hook judges both, and of one file that stands there twice it says so and leaves
   its claim the id it has, also where git holds several texts of it. That is tested in the same way, and on Windows with
   a real short name besides. A commit
   hook judges the text git's index holds, for each name the index has: tested through a real commit too, for names
   that some disks cannot hold side by side, which stand in the index alone, for a text that goes through one of
   git's filters, for that of a link, which goes through none and need not be UTF-8, and for a file whose changes
   git was told not to look for. Where a link has the name .gitattributes, the text goes by the attributes in the
   index; that is tested on macOS and Linux with a real link, and played on Windows. A staged file that is gone from
   the disk is brought back before anything is staged, also in a sparse checkout: on every system. The ending .MD, the
   one order of files, and names that are not UTF-8 are tested on every system, but for a file that git has checked
   out under such a name, which is tested on Windows and Linux. The way out for such a name is followed on every system, that
   for a fix which must write such a file on Windows and Linux, and that for a file which git was told not to look at
   on every system. The line that gives a topic file a name which the index can hold is asked for by its words on
   every system, and followed on Linux; the lines for git beside it are followed on every system. What the tool does
   with a link to a single file of the same knowledge base is tested on macOS and Linux only; that such a link and the
   file it leads to are judged once is played on every system besides.
7. Where the system refuses kb_capture.py, or "kb_lint.py fix", access to a file, it says so in one line, with what is on
   the disk and what is not. A file made read-only stands in for one that an agent may not write, which is no bar to a
   user who may write everything; for `init`, for the manifest and for a file that is read again after the write, the
   refusal is made up. Every other fault ends in a traceback. These tests run on every system. The other commands of
   kb_lint.py and kb_query.py are not asked. The command that the capture page gives for such a claim is taken from that
   page and called: it writes into no other file but the one that a link of the claim leads to.
8. The marketplace, the plugin and its three skills say the same of the systems, and the skills say alike which Python
   to take. No text asks for a package to be installed, and no skill for a fix over the whole claims folder.
9. The packages that lie in the plugin are what their wheels hold, byte for byte, with their licences and the page that
   says where they come from.
10. The tools read YAML with these copies and no others, whatever else is installed or loaded before them, and write
   nothing into the plugin. Where the copies cannot be loaded, or this Python is too old, they say why and exit with 3.
   That a folder may not be read is played on every system, and a path that is too long is tested on Windows.
   The user's own packages are made up and lie in an environment that is made in the test's folder. A Python that is
   too old, or newer than those that were tried, is played: its version alone is another one.
   These tests, but for that of the long path, those of 8 and those of 9 run on every system.

The tools are started as the plugin's skills start them, with `python -E -B` and an absolute path, from a
folder that is not the repository. No test reads or writes the user's settings folder: every program
started here is told, by three variables, to use files in the test's own temporary folder, and that is
checked before each start. Nothing is written outside that folder, which is removed again, but for the
temporary folders the tools make themselves. A test that needs
a folder under the user's home folder uses the temporary folder when it lies there, and otherwise a name
that does not exist or the home folder itself; it writes into neither.

The links are folder junctions on Windows, which need no special rights there, and symbolic links elsewhere. On
Windows a link to a single file does need them, so such a link is tested on the other systems only. A test that
cannot run on every system names its systems itself (only_on), with the reason; elsewhere it is skipped, and the
run keeps its name. The tests of a short name (8.3) ask the disk for one, and declare themselves skipped where
it gives none, and those of the lines for a shell where the system has no such shell. A run ends with exit 0 only when
no test failed, at least one test ran and was not skipped, and every skipped test was declared in that way. So a skip
that nobody declared fails the run on every system, and so does a run in which every test was skipped, or none started.

Standard library only, no network, and nothing has to be installed; the tests of staged files, eight of the
sixteen of the registry, most of those of names and most of those of a refused write need git. Those that follow
the way out of a merge need git 2.38 or later, those of a cherry-pick, a revert and a rebase 2.40, and that of a rebase
with `-X` 2.43: with an older one they are red, and the tool is not at fault. That of a sparse checkout needs git 2.35.
"""
import argparse
import ast
import base64
import csv
import functools
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]      # main() changes it when --root is given

# The systems a test can be for, as this_system() names them.
SYSTEMS = ("win32", "darwin", "linux")

# The names of the tests that only_on has skipped in this run, because this system is not one of theirs.
DECLARED = []

# Why a test of a linked folder inside the claims folder, kb/joined, is for Windows only.
LINKED_FOLDER = ("the tools walk the claims folder with Python's rglob, which goes into a junction and not into a "
                 "symbolic link to a folder; off Windows nothing would find the file behind the link, with the "
                 "rule that leaves it out or without it")
STAGED_THROUGH_A_LINK = ("a part of this test stages a file through the linked folder kb/joined, which is a "
                         "junction on Windows and a symbolic link elsewhere; with --changed the files come from "
                         "git's index and not from a walk, and no test here asks git to stage a file "
                         "behind a symbolic link to a folder")
FILE_LINK = "Windows does not make a link to a single file without special rights"
CHECKED_OUT = ("it needs a disk onto which git can put a file whose name is not UTF-8; a Mac's is expected to refuse "
               "such a name")


def this_system():
    """win32, darwin or linux, or whatever else Python calls the system."""
    return "linux" if sys.platform.startswith("linux") else sys.platform


def only_on(systems, reason):
    """For a single test: it runs on the systems named, one name or several of SYSTEMS. Elsewhere it is
    skipped with the reason, and its name is written into DECLARED. A skip that did not come through here is
    one nobody declared, and exit_status fails the run for it. A name that is none of SYSTEMS is refused
    when this file is loaded: such a test would be skipped on every system and count as declared."""
    systems = (systems,) if isinstance(systems, str) else tuple(systems)
    for name in systems:
        if name not in SYSTEMS:
            raise ValueError("only_on does not know the system %r, only %s" % (name, ", ".join(SYSTEMS)))

    def declare(test):
        @functools.wraps(test)
        def run(self, *args, **kwargs):
            if this_system() not in systems:
                DECLARED.append(self.id())
                self.skipTest(reason)
            return test(self, *args, **kwargs)
        return run
    return declare

# The variables that tell kb_boundary.py which files to use in place of the user's own.
SETTINGS = {"KB_MANIFEST": "instances.yml", "KB_WORKSPACES": "workspaces.jsonl", "KB_WORKPATHS": "work-paths.txt"}

CLAIM = ('---\ntype: concept\nevidence:\n  profile: okf-e/0.1\n  review: 2099-01-01\n---\n\n# Made up\n\n'
         '- [fact] %s {%sv: ran-tool 2020-01-01, conf: high, src: "made up"}\n')
OWN = CLAIM % ("The knowledge base's own claim.", "id: c-ownn, ")
OWN_WITHOUT_ID = CLAIM % ("A second claim of its own.", "")
FOREIGN = CLAIM % ("A claim from somewhere else.", "id: c-forn, ")
FOREIGN_WITHOUT_ID = CLAIM % ("A claim from somewhere else.", "")
SECOND = CLAIM % ("A second claim of its own.", "id: c-secd, ")
SUPERSEDING = CLAIM % ("A claim that follows another.", "id: c-ownn, supersedes: c-forn, ")
THIRD = CLAIM % ("A third claim of its own.", "id: c-thrd, ")
NEAR = CLAIM % ("A claim from beside the claims folder.", "id: c-near, ")

# The start of every script below that imports kb_boundary.
IMPORT_BOUNDARY = """
import os, sys
from pathlib import Path
tools, mine, how, *places = sys.argv[1:]
sys.path.insert(0, tools)
import kb_boundary
for used in (kb_boundary.manifest_path(), kb_boundary.registry_path(), kb_boundary.workpaths_path()):
    assert used.resolve().is_relative_to(Path(mine)), "this would use the user's own settings"
"""

# Prints the settings folder the tools would use. What `how` asks for is done after the library is imported
# and before kb_boundary is: on a Mac a changed sys.platform breaks an import inside the library.
SETTINGS_FOLDER = """
import os, sys
sys.path.insert(0, sys.argv[1])
import kb_library
if sys.argv[3] == "another system":
    sys.platform = "sunos5"
elif sys.argv[3] == "no entry in the list of accounts":
    import pwd
    def no_entry(uid):
        raise KeyError("made up: no such user id")
    pwd.getpwuid = no_entry
    if sys.argv[4:]:
        os.environ["HOME"] = sys.argv[4]
elif sys.argv[3] == "an entry that names":      # sys.argv[4], as the home folder of this user
    import types
    if sys.platform == "win32":                 # there is no list of accounts there, so this one is made up whole
        sys.modules["pwd"], os.getuid, sys.platform = types.ModuleType("pwd"), lambda: 1000, "linux"
    import pwd
    pwd.getpwuid = lambda uid: types.SimpleNamespace(pw_dir=sys.argv[4])
elif sys.argv[3]:               # a folder: HOME, XDG_CONFIG_HOME, XDG_DATA_HOME, USER and LOGNAME now name this one
    for name in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "USER", "LOGNAME"):
        os.environ[name] = sys.argv[3]
""" + IMPORT_BOUNDARY + """
print(kb_boundary.CONFIG_ROOT)
"""

# Says for each place whether the list of work folders blocks it. "No answer from the system" is played at
# the place where the system itself is asked: on Windows the call that reads the process token, elsewhere the
# list of accounts, so that what the tool makes of a missing entry is part of what is tested. "Names alone" is
# for a line that names a server: Windows would look for that server on the network, and offer it this user's
# login. So no path is looked up on a disk there: each stays as it is written, and none is there.
ASK = IMPORT_BOUNDARY + """
if how == "no answer from the system" and sys.platform == "win32":
    def refuse():
        raise OSError("made up: the system does not say")
    kb_boundary._token_profile_dir = refuse
elif how == "no answer from the system":
    import pwd
    def no_entry(uid):
        raise KeyError("made up: no such user id")
    pwd.getpwuid = no_entry
elif how == "the rules off Windows":
    sys.platform = "linux"
elif how == "names alone":
    type(Path()).resolve = lambda self, strict=False: self
    os.path.exists = lambda path: False
elif how:                       # a folder: USERPROFILE, HOME, and HOMEDRIVE with HOMEPATH now name this one
    drive, rest = os.path.splitdrive(how)
    os.environ.update(USERPROFILE=how, HOME=how, HOMEDRIVE=drive, HOMEPATH=rest)
for place in places:
    print("blocked" if kb_boundary.work_path_match(Path(place)) else "not blocked")
"""

# Asks whether a personal note may be saved from the place.
ENFORCE = IMPORT_BOUNDARY + """
kb_boundary.enforce_workspace_policy("personal", Path(places[0]), confirm_personal=True)
print("allowed")
"""

# Says for each place which choice the registry of workspaces holds for it.
CHOICES = IMPORT_BOUNDARY + """
records = kb_boundary.load_registry()
for place in places:
    found = kb_boundary.match_workspace(Path(place), records)
    print(found["choice"] if found else "not registered")
"""

# Declares the place a work folder, in this process, so that a part of it can be played. "A list that takes no
# line": the call that writes the line writes nothing.
REGISTER_A_WORK_FOLDER = IMPORT_BOUNDARY + """
import kb_capture
if how == "the rules off Windows":
    sys.platform = "linux"
elif how == "a list that takes no line":
    kb_boundary.append_workpath = lambda folder: None
sys.argv = ["kb_capture.py", "register-work-path", "--path", places[0], "--operator-confirm"]
sys.exit(kb_capture.main())
"""

REFRESH_THE_INDEX = """
import sys
from pathlib import Path
tools, config = sys.argv[1:]
sys.path.insert(0, tools)
import kb_lint
kb_lint.refresh_index(kb_lint.load_config(Path(config)))
"""


def environment(folder, **more):
    """This process's environment, less what could change the outcome from outside: the encoding variables
    of the shell, and every git variable and git setting of the machine and the user. The plugin's settings
    are files in the test's folder; a test may name other files there for them, and start() checks that
    each of the three still lies in the test's folder."""
    kept = {k: v for k, v in os.environ.items()
            if k not in ("PYTHONIOENCODING", "PYTHONUTF8", "KB_OVERRIDE_ACK") and not k.startswith("GIT_")}
    nothing = folder / "no-git-settings"
    nothing.touch()
    settings = {name: str(folder / "settings" / file) for name, file in SETTINGS.items()}
    return dict(kept, PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(nothing),
                **dict(settings, **more))


def names(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*"))


def in_one_line(said):
    """What a tool said, without the name in front of each line and the line ends, so that words can be looked for
    wherever the lines are broken."""
    return " ".join(" ".join(re.sub(r"^kb-lint: ", "", line).split()) for line in said.splitlines())


def lines_of_git(said):
    """The lines of git's that a tool printed to be called, as they stand there: behind four blanks, or behind eight
    under a finding."""
    return [line[line.index("git "):] for line in said.splitlines() if re.match(r"(kb-lint: {5}| {4}| {8})git ", line)]


def lines_for(shell, said):
    """What a tool printed to be called in this shell, `bash` or `PowerShell`, as it stands there: git's lines, those that
    take a link away, and, where the tool prints no line for a name, its commands with the name as that shell needs it."""
    found, commands = [], []
    away, form = (("Remove-Item ", "PowerShell") if shell == "PowerShell" else ("rm ", "(?:Git Bash|a POSIX shell)"))
    for line in re.sub("(?m)^kb-lint: ", "", said).splitlines():
        if line.startswith(("    git ", "    " + away)):
            found.append(line.strip())
        elif "No line is printed for" in line:
            commands = [line]
        elif commands and re.match("    in %s: " % form, line):
            found += ["%s -- %s" % (one, line.split(": ", 1)[1]) for one in re.findall("`(git [^`]+)`", " ".join(commands))]
        elif commands and not line.startswith("    "):
            commands.append(line)
    return found


def calls_of_the_check(said):
    """The lines that a tool printed to call the check with, by the shell that each is for. It is one line for both where the
    interpreter's path needs no quotes: PowerShell calls a path between quotes only with a `&` in front of it."""
    found = [line.strip() for line in re.sub("(?m)^kb-lint: ", "", said).splitlines()
             if line.startswith("    ") and " -E -B " in line]
    powershell = [line for line in found if line.startswith("& ")]
    return {"bash": [line for line in found if line not in powershell], "PowerShell": powershell or found}


def served(output):
    """The ids of the claims in the output of kb_query.py."""
    return [line.split("]")[0].split("|")[3] for line in output.splitlines() if line.startswith("[")]


class InAFolderOfItsOwn(unittest.TestCase):
    """What every test here uses. It holds no test itself."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.tools = ROOT / "plugins" / "aor-kb" / "tools"
        (self.folder / "settings").mkdir()
        self.setting("KB_MANIFEST", "".join(
            "%s:\n  root: %s\n  remote_owner: made-up\n  identity: made.up@example.invalid\n"
            % (name, (self.folder / name).as_posix()) for name in ("work", "personal")))

    def setting(self, name, text):
        (self.folder / "settings" / SETTINGS[name]).write_bytes(text.encode("utf-8"))

    def start(self, cwd, *command, **variables):
        """Run a command in cwd; return its exit status, its standard output and its standard error."""
        env = environment(self.folder, **variables)
        for name in SETTINGS:
            self.assertTrue(Path(env[name]).is_relative_to(self.folder), "%s would name the user's own file" % name)
        done = subprocess.run([str(part) for part in command], cwd=str(cwd), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        output, errors = (stream.decode("utf-8", errors="backslashreplace").replace("\r\n", "\n")
                          for stream in (done.stdout, done.stderr))
        return done.returncode, output, errors

    def python(self, cwd, *args, **variables):
        return self.start(cwd, sys.executable, "-E", "-B", *args, **variables)

    def tool(self, cwd, name, *args, **variables):
        return self.python(cwd, self.tools / name, *args, **variables)

    def git(self, cwd, *args):
        status, output, errors = self.start(cwd, "git", "-c", "user.name=Made Up",
                                            "-c", "user.email=made.up@example.invalid", *args)
        self.assertEqual(0, status, "git %s: %s" % (" ".join(args), output + errors))
        return output

    def in_a_shell(self, shell, cwd, lines, **variables):
        """Call these lines in one shell, as a user does, and return the exit status of each. On Windows the bash is
        Git's own, some folders above git's programs: by its name alone the one that belongs to Windows can be found."""
        if shell == "bash" and sys.platform == "win32":
            top = Path(self.git(self.folder, "--exec-path").strip()).parents[2]
            found = [str(top / one) for one in ("bin/bash.exe", "usr/bin/bash.exe") if (top / one).is_file()]
            self.assertTrue(found, "git is here, and its bash was not found below %s" % top)
        else:
            found = [shutil.which("pwsh" if shell == "PowerShell" else shell)]
            if not found[0]:
                DECLARED.append(self.id())
                self.skipTest("this system has no %s" % shell)
        if shell == "PowerShell":
            script = "".join("%s\nif ($?) { 'ended: 0' } else { 'ended: 1' }\n" % line for line in lines)
            command = [found[0], "-NoProfile", "-NonInteractive", "-Command", script]
        else:
            script = self.write(self.folder / "lines.sh", "".join("%s\necho ended: $?\n" % line for line in lines))
            command = [found[0], script.as_posix()]
        status, output, errors = self.start(cwd, *command, **variables)
        ended = [int(one) for one in re.findall(r"(?m)^ended: (\d+)$", output)]
        self.assertEqual(len(lines), len(ended), "exit %s\n%s%s" % (status, output, errors))
        return ended, output + errors

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def knowledge_base(self, name="knowledge-base"):
        """A folder with a config file, an index and one claim."""
        base = self.folder / name
        self.write(base / ".kb-lint.yml", (ROOT / "plugins" / "aor-kb" / ".kb-lint.yml").read_bytes().decode("utf-8"))
        self.write(base / "kb" / "index.md", '---\nokf_version: "0.1"\n---\n\n# Made up\n')
        self.write(base / "kb" / "topic" / "claim.md", OWN)
        return base

    def link(self, link, target, written=False):
        """Make a link to a folder: a junction on Windows, a symbolic link elsewhere. It is removed, itself
        and not what it leads to, before the temporary folder is, and what it leads to must then still be
        there. A junction is removed as a folder is and a symbolic link as a file is; neither call goes
        through the link. With `written`, the test itself puts files into that folder, and what it holds is
        noted when the link is about to go."""
        before = names(target)

        def remove():
            held = names(target) if written else before
            (os.rmdir if sys.platform == "win32" else os.unlink)(link)
            self.assertEqual(held, names(target), "removing the link changed the folder it led to")
        if sys.platform == "win32":
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        else:
            os.symlink(target, link, target_is_directory=True)
        self.addCleanup(remove)
        return link

    def joined(self, text=FOREIGN):
        """A knowledge base with a link, kb/joined, to a folder outside it. Returns the knowledge base and
        the claim file in that folder."""
        base = self.knowledge_base()
        foreign = self.write(self.folder / "somewhere-else" / "foreign.md", text)
        self.link(base / "kb" / "joined", foreign.parent)
        return base, foreign

    def file_link(self, link, target):
        """Make a symbolic link to a single file. It is removed, itself and not the file it leads to, before
        the temporary folder is, and that file must then still be there."""
        def remove():
            os.unlink(link)
            self.assertTrue(target.is_file(), "removing the link removed the file it led to")
        os.symlink(target, link)
        self.addCleanup(remove)
        return link

    def with_a_linked_file(self, text=FOREIGN):
        """A knowledge base in which kb/topic/linked.md is a link to a claim file outside it. Returns the
        knowledge base and that file."""
        base = self.knowledge_base()
        foreign = self.write(self.folder / "somewhere-else" / "foreign.md", text)
        self.file_link(base / "kb" / "topic" / "linked.md", foreign)
        return base, foreign

    def staged(self, base, name):
        """Stage one more file in a repository, and be sure that it alone is staged."""
        self.git(base, "add", name)
        self.assertEqual([name], self.git(base, "diff", "--cached", "--name-only").splitlines())


class TheConfigOption(InAFolderOfItsOwn):
    def query(self, cwd, *args):
        status, output, errors = self.tool(cwd, "kb_query.py", *args)
        self.assertEqual(0, status, output + errors)
        self.assertEqual(["c-ownn"], served(output), output + errors)

    def check(self, cwd, *args):
        status, output, errors = self.tool(cwd, "kb_lint.py", "check", *args)
        self.assertEqual(0, status, output + errors)
        self.assertIn("OK: 2 files - 1 claims", output)

    def test_query_with_a_path_and_a_relative_config(self):
        self.query(self.knowledge_base(), "kb", "--config", ".kb-lint.yml")

    def test_lint_with_a_path_and_a_relative_config(self):
        self.check(self.knowledge_base(), "kb", "--config", ".kb-lint.yml")

    def test_query_with_a_path_and_a_config_through_a_linked_folder(self):
        link = self.link(self.folder / "link", self.knowledge_base())
        self.query(self.folder, link / "kb", "--config", link / ".kb-lint.yml")

    def test_lint_with_a_path_and_a_config_through_a_linked_folder(self):
        link = self.link(self.folder / "link", self.knowledge_base())
        self.check(self.folder, link / "kb", "--config", link / ".kb-lint.yml")

    def test_a_relative_config_without_a_path(self):
        first, second = self.knowledge_base(), self.knowledge_base("second")
        self.write(second / "kb" / "topic" / "claim.md", CLAIM % ("The second one's own claim.", "id: c-secd, "))
        with self.subTest("kb_query.py, from a folder where the search upwards finds another config"):
            status, output, errors = self.tool(first, "kb_query.py", "--config", "../second/.kb-lint.yml")
            self.assertEqual((0, ["c-secd"]), (status, served(output)), output + errors)
        with self.subTest("kb_lint.py, from a folder where the search upwards finds none"):
            self.check(self.folder, "--config", "second/.kb-lint.yml")


class TheListOfWorkFolders(InAFolderOfItsOwn):
    def setUp(self):
        super().setUp()
        if sys.platform == "win32":
            self.home = Path.home().resolve()
        else:                   # where the tool asks too: the list of accounts, and not HOME
            import pwd
            self.home = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
        try:
            self.under_home = (self.folder / "work").relative_to(self.home).as_posix()
        except ValueError:      # the temporary folder is elsewhere; the block compares names and needs no folder
            self.under_home = "aor-kb-made-up-folder/work"
        self.work = self.home / self.under_home
        self.elsewhere = self.folder / "elsewhere"

    def list(self, *lines):
        self.setting("KB_WORKPATHS", "".join(line + "\n" for line in lines))

    def ask(self, *places, how=""):
        return self.python(self.folder, "-c", ASK, self.tools, self.folder, how, *places)

    def answers(self, *places, how=""):
        status, output, errors = self.ask(*places, how=how)
        self.assertEqual(0, status, output + errors)
        return output.splitlines()

    def assertStopsAtLine(self, number, outcome):
        status, output, errors = outcome
        self.assertEqual(2, status, output + errors)
        self.assertIn(SETTINGS["KB_WORKPATHS"], errors)
        self.assertRegex(errors, r"\bline %d\b" % number)
        self.assertNotIn("Traceback", errors)

    def a_listed_folder_that_exists(self):
        """A folder that a line with `~` names or holds. The line is in the list."""
        if self.folder in self.work.parents:
            self.list("~/" + self.under_home)
            below = self.work / "below"
            below.mkdir(parents=True)
            return below
        self.list("~")
        return self.home

    def test_a_folder_under_a_home_line_cannot_be_registered_as_personal(self):
        status, output, errors = self.tool(self.a_listed_folder_that_exists(), "kb_capture.py", "register-workspace",
                                           "--choice", "personal", "--operator-confirm")
        self.assertEqual(2, status, output + errors)
        self.assertIn("work signal", errors)
        self.assertFalse((self.folder / "settings" / SETTINGS["KB_WORKSPACES"]).exists(), "a registry was written")

    def test_a_folder_under_a_home_line_that_is_registered_as_personal_cannot_save_there(self):
        folder = self.a_listed_folder_that_exists()
        self.setting("KB_WORKSPACES", '{"path": "%s", "choice": "personal", "ts": "2020-01-01"}\n' % folder.as_posix())
        status, output, errors = self.python(self.folder, "-c", ENFORCE, self.tools, self.folder, "", folder,
                                             KB_OVERRIDE_ACK="1")
        self.assertEqual(2, status, output + errors)
        self.assertIn("gate 1", errors)

    def test_each_form_of_a_home_line_blocks_its_folder_and_those_below(self):
        for line, folder in (("~/" + self.under_home, self.work), ("~", self.home)):
            with self.subTest(line[:2]):
                self.list(line)
                self.assertEqual(["blocked", "blocked"], self.answers(folder, folder / "below"))

    @only_on("win32", "a backslash divides the folders of a path on Windows only")
    def test_a_home_line_written_with_a_backslash_blocks_its_folder(self):
        self.list("~\\" + self.under_home.replace("/", "\\"))
        self.assertEqual(["blocked", "blocked"], self.answers(self.work, self.work / "below"))

    def test_the_home_folder_is_never_taken_from_the_environment(self):
        decoy = self.folder / "decoy"
        self.list("~/" + self.under_home)
        self.assertEqual(["blocked", "not blocked"], self.answers(self.work, decoy / self.under_home, how=decoy))

    def test_a_home_line_stops_the_tool_when_the_system_does_not_name_the_home_folder(self):
        self.list("# made up", "", "~/" + self.under_home, str(self.elsewhere))
        self.assertStopsAtLine(3, self.ask(self.work, how="no answer from the system"))

    def test_a_line_that_names_the_home_folder_of_somebody_else_stops_the_tool(self):
        self.list(str(self.elsewhere), "~somebody/x")
        self.assertStopsAtLine(2, self.ask(self.work))

    def test_a_first_line_behind_a_byte_order_mark_counts_like_any_other(self):
        mark = "\ufeff"         # what some editors put in front of a file they save as UTF-8
        with self.subTest("a line under the home folder"):
            self.list(mark + "~/" + self.under_home)
            self.assertEqual(["blocked"], self.answers(self.work))
        with self.subTest("a line that names the home folder of somebody else"):
            self.list(mark + "~somebody/x")
            self.assertStopsAtLine(1, self.ask(self.work))
        with self.subTest("an absolute line"):
            self.list(mark + str(self.elsewhere))
            self.assertEqual(["blocked"], self.answers(self.elsewhere))

    @only_on(("darwin", "linux"), "on Windows two of these three lines name a folder; a test for Windows asks the "
                                  "same with lines that are no full path there")
    def test_off_windows_a_line_that_is_no_full_path_stops_the_tool(self):
        for line in ("C:\\Work", "office/below", "~\\Work"):
            with self.subTest(line):
                self.list(str(self.elsewhere), line)
                outcome = self.ask(self.elsewhere)
                self.assertStopsAtLine(2, outcome)
                self.assertIn(line, outcome[2])

    @only_on("win32", "it shows that the rule is the same under both names of the system; the other systems have "
                      "the test above, with more lines")
    def test_a_relative_line_stops_the_tool_by_the_rules_off_windows(self):
        self.list(str(self.elsewhere), "office/below")
        outcome = self.ask(self.elsewhere, how="the rules off Windows")
        self.assertStopsAtLine(2, outcome)
        self.assertIn("office/below", outcome[2])
        self.list(str(self.elsewhere))
        self.assertEqual(["blocked"], self.answers(self.elsewhere, how="the rules off Windows"))

    @only_on("win32", "a test for the other systems asks the same with lines that are no full path there")
    def test_on_windows_a_line_that_is_no_full_path_stops_the_tool(self):
        for line in ("office", "C:office", "/office", "%USERPROFILE%/office", '"%s"' % (self.folder / "office")):
            with self.subTest(line):
                self.list(str(self.elsewhere), line)
                outcome = self.ask(self.elsewhere)
                self.assertStopsAtLine(2, outcome)
                self.assertIn(line, outcome[2])

    @only_on("win32", "only Windows reads two separators in front as the name of a server")
    def test_on_windows_a_line_that_names_a_server_and_no_share_stops_the_tool(self):
        """Such a line would block no folder on the server. Some Pythons call it a full path."""
        server, below = "\\\\made-up-server", "\\\\made-up-server\\share\\below"
        for line in (server, server + "\\"):
            with self.subTest(line):
                self.list(str(self.elsewhere), line)
                outcome = self.ask(below, how="names alone")
                self.assertStopsAtLine(2, outcome)
                self.assertIn(line, outcome[2])
                self.assertEqual(1, len(outcome[2].splitlines()), outcome[2])
        with self.subTest("a server with a share"):
            self.list(str(self.elsewhere), server + "\\share")
            self.assertEqual(["blocked"], self.answers(below, how="names alone"))

    @only_on("win32", "elsewhere each of these characters can stand in the name of a folder")
    def test_on_windows_a_line_with_a_character_that_no_folders_name_can_hold_stops_the_tool(self):
        office, prefix = str(self.folder / "office"), "\\\\?\\"
        lines = [(office + "\\*", "")] + [(office + "\\a%sb" % character, "") for character in '?"|<>']
        for line, how in lines + [(prefix + office + "\\*", "names alone")]:
            with self.subTest(line):
                self.list(str(self.elsewhere), line)
                outcome = self.ask(office, how=how)
                self.assertStopsAtLine(2, outcome)
                self.assertIn(ascii(line), outcome[2])
                self.assertIn("write the folder alone", outcome[2])
                self.assertEqual(1, len(outcome[2].splitlines()), outcome[2])
        with self.subTest("the way out"):
            self.list(office)
            self.assertEqual(["blocked", "blocked"], self.answers(office, office + "\\below"))
        with self.subTest("a name that the line itself goes back from"):
            self.list(office + "\\*\\..")
            self.assertEqual(["blocked", "blocked"], self.answers(office, office + "\\below"))

    def test_a_character_that_does_not_show_is_written_out_where_its_line_stops_the_tool(self):
        """A path copied out of a window can have such a character in front. The line then looks like a full
        path, and is none."""
        line = "\u202a" + str(self.folder / "office")
        self.list(str(self.elsewhere), line)
        outcome = self.ask(self.folder / "office")
        self.assertStopsAtLine(2, outcome)
        self.assertIn(ascii(line), outcome[2])

    def test_a_list_that_is_not_utf_8_stops_the_tool_and_stays_as_it_is(self):
        listed = self.folder / "settings" / SETTINGS["KB_WORKPATHS"]
        folder = self.folder / "added"
        folder.mkdir()
        office = str(self.folder / "bl\u00e5")
        for encoding in ("cp1252", "utf-16"):
            before = (office + "\n").encode(encoding)
            listed.write_bytes(before)
            for label, outcome in (("the list is asked", self.ask(office)),
                                   ("a folder is added", self.tool(self.folder, "kb_capture.py", "register-work-path",
                                                                   "--path", folder, "--operator-confirm"))):
                with self.subTest(label, encoding=encoding):
                    status, output, errors = outcome
                    self.assertEqual(2, status, output + errors)
                    self.assertIn("work-path list %s is not UTF-8 -- save it again as UTF-8" % listed, errors)
                    self.assertEqual(1, len(errors.splitlines()), errors)
                    self.assertEqual(before, listed.read_bytes())

    def test_a_list_in_which_a_letter_was_lost_stops_the_tool_until_the_name_is_right(self):
        """A program that cannot read a letter may write U+FFFD for it, and save all of the list as UTF-8. The line
        then names another folder than it was written for."""
        office = str(self.folder / "bl\u00e5")
        with self.subTest("as an old program saved it"):
            (self.folder / "settings" / SETTINGS["KB_WORKPATHS"]).write_bytes(
                ("%s\n%s\n" % (self.elsewhere, office)).encode("cp1252"))
            status, output, errors = self.ask(office)
            self.assertEqual(2, status, output + errors)
            self.assertIn("name of every folder", errors)
        with self.subTest("saved again, with a letter lost"):
            line = office.replace("\u00e5", "\ufffd")
            self.list(str(self.elsewhere), line)
            outcome = self.ask(office)
            self.assertStopsAtLine(2, outcome)
            self.assertIn(ascii(line), outcome[2])
            self.assertIn("name of every folder", outcome[2])
            self.assertEqual(1, len(outcome[2].splitlines()), outcome[2])
        with self.subTest("written right"):
            self.list(str(self.elsewhere), office)
            self.assertEqual(["blocked", "blocked"], self.answers(office, office + os.sep + "below"))

    def test_a_comment_in_which_a_letter_was_lost_stops_nothing(self):
        self.list("# bl\ufffd", str(self.elsewhere))
        self.assertEqual(["blocked", "not blocked"], self.answers(self.elsewhere, self.folder / "free"))

    def test_a_listed_folder_that_has_the_sign_of_a_lost_letter_in_its_name_stops_the_tool_with_the_way_out(self):
        """The name is right there, and the tool cannot know it."""
        folder = self.folder / "above" / "bl\ufffd"
        folder.mkdir(parents=True)
        self.list(str(self.elsewhere), str(folder))
        outcome = self.ask(folder)
        self.assertStopsAtLine(2, outcome)
        self.assertIn("rename it", outcome[2])
        self.assertIn("nearest folder above", outcome[2])
        for words in ("its new name", "knowledge base", "gone for good", "every command that reads this list"):
            with self.subTest("the message", words=words):
                self.assertIn(words, outcome[2])
        with self.subTest("the way out"):
            self.list(str(self.elsewhere), str(folder.parent))
            self.assertEqual(["blocked"], self.answers(folder))
        with self.subTest("the first way out"):
            renamed = folder.rename(folder.with_name("bl\u00e5"))
            self.list(str(self.elsewhere), str(renamed))
            self.assertEqual(["blocked", "not blocked"], self.answers(renamed, renamed.parent))

    @only_on("win32", "elsewhere a colon can stand in the name of a folder, so such a line is a full path there")
    def test_on_windows_two_folders_on_one_line_stop_the_tool(self):
        first, second = self.folder / "first", self.folder / "second"
        self.list(str(self.elsewhere), "%s%s" % (first, second))
        outcome = self.ask(first, second)
        self.assertStopsAtLine(2, outcome)
        self.assertIn("one folder on each line", outcome[2])
        self.assertEqual(1, len(outcome[2].splitlines()), outcome[2])

    def test_a_line_that_holds_a_nul_stops_the_tool(self):
        self.list(str(self.elsewhere), "%s\0x" % (self.folder / "office"))
        outcome = self.ask(self.folder / "office")
        self.assertStopsAtLine(2, outcome)
        self.assertIn("\\x00", outcome[2])
        self.assertEqual(1, len(outcome[2].splitlines()), outcome[2])

    @only_on("win32", "the prefix in front of a full path that this test is about is Windows' own")
    def test_a_folder_written_with_the_long_path_prefix_is_blocked_too(self):
        prefix = "\\\\?\\"      # Windows takes a path with it as the same place, and lets it be longer
        folder = self.a_listed_folder_that_exists()
        with self.subTest("the folder with the prefix, a line under the home folder"):
            self.assertEqual(["blocked"], self.answers(prefix + str(folder)))
        with self.subTest("the folder with the prefix, an absolute line"):
            self.list(str(folder))
            self.assertEqual(["blocked"], self.answers(prefix + str(folder)))
        with self.subTest("the line with the prefix"):
            self.list(prefix + str(folder))
            self.assertEqual(["blocked"], self.answers(folder))

    def test_an_absolute_line_blocks(self):
        self.list(str(self.elsewhere))
        self.assertEqual(["blocked", "blocked"], self.answers(self.elsewhere, self.elsewhere / "below"))

    def test_a_folder_under_no_line_is_not_blocked(self):
        self.list(str(self.elsewhere), "~/" + self.under_home)
        self.assertEqual(["not blocked"], self.answers(self.folder / "free"))

    def test_a_list_without_a_home_line_needs_no_answer_from_the_system(self):
        self.list(str(self.elsewhere))
        self.assertEqual(["blocked"], self.answers(self.elsewhere, how="no answer from the system"))

    @only_on("darwin", "it needs a disk that takes two spellings of a name as one folder, as a Mac's commonly does; "
                       "Windows compares names without regard to capitals already")
    def test_a_folder_listed_in_other_capitals_than_on_the_disk_is_blocked(self):
        on_disk = self.folder / "Office-Folder" / "below"
        on_disk.mkdir(parents=True)
        listed = self.folder / "office-folder"
        self.assertTrue(listed.is_dir(), "this disk tells capitals apart, so the test cannot show what it is for")
        self.list(str(listed))
        self.assertEqual(["blocked", "blocked"], self.answers(on_disk.parent, on_disk))

    @only_on("darwin", "it needs a disk that takes two spellings of an accented letter as one name, as a Mac's "
                       "commonly does")
    def test_a_folder_listed_with_an_accent_written_the_other_way_is_blocked(self):
        composed, decomposed = "caf\u00e9", "cafe\u0301"        # one letter; a letter and a mark that joins it
        on_disk = self.folder / decomposed / "below"
        on_disk.mkdir(parents=True)
        listed = self.folder / composed
        self.assertTrue(listed.is_dir(), "this disk tells the two spellings apart, so the test cannot show "
                                         "what it is for")
        self.list(str(listed))
        self.assertEqual(["blocked", "blocked"], self.answers(on_disk.parent, on_disk))

    @only_on("linux", "it needs a disk on which two names that differ in capitals only are two folders")
    def test_two_folders_that_differ_in_capitals_only_are_two_folders(self):
        for name in ("office", "Office"):
            (self.folder / name / "below").mkdir(parents=True)
        self.assertEqual(2, len([path for path in self.folder.iterdir() if path.name.lower() == "office"]))
        self.list(str(self.folder / "office"))
        self.assertEqual(["blocked", "not blocked", "not blocked"],
                         self.answers(self.folder / "office" / "below", self.folder / "Office",
                                      self.folder / "Office" / "below"))

    def test_a_folder_under_no_line_is_free_and_a_listed_folder_that_is_not_there_blocks_its_name(self):
        listed = self.folder / "listed"
        listed.mkdir()
        not_there = self.folder / "listed-and-not-there"
        self.list(str(listed), str(not_there))
        self.assertEqual(["not blocked", "not blocked", "blocked", "blocked"],
                         self.answers(self.folder / "free", self.folder, not_there, not_there / "below"))

    def add(self, folder):
        """Add the folder to the list with the tool's own command. Returns the bytes the list then holds."""
        folder.mkdir(exist_ok=True)
        status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder,
                                           "--operator-confirm")
        self.assertEqual(0, status, output + errors)
        return (self.folder / "settings" / SETTINGS["KB_WORKPATHS"]).read_bytes()

    def test_a_folder_whose_name_ends_in_a_no_break_space_is_blocked_once_it_is_added(self):
        folder = self.folder / "work\u00a0"
        after = self.add(folder)
        self.assertIn(folder.name, names(self.folder), "this disk keeps another name, so the test cannot show "
                                                       "what it is for")
        self.assertEqual(["blocked", "blocked"], self.answers(folder, folder / "below"), after)

    @only_on(("darwin", "linux"), "Windows drops a space at the end of a name, so no folder there has such a name")
    def test_a_folder_whose_name_ends_in_a_space_is_blocked_once_it_is_added(self):
        folder = self.folder / "work "
        after = self.add(folder)
        self.assertIn(folder.name, names(self.folder), "this disk keeps another name, so the test cannot show "
                                                       "what it is for")
        self.assertEqual(["blocked", "blocked"], self.answers(folder, folder / "below"), after)

    def test_a_folder_that_no_line_can_hold_is_refused_and_the_list_stays_as_it_is(self):
        """Such a folder would be listed, and a reader of the list would look for another one or for none."""
        self.list(str(self.elsewhere))
        listed = self.folder / "settings" / SETTINGS["KB_WORKPATHS"]
        before = listed.read_bytes()
        cases = [("a line separator", "work\u2028below", "\\u2028"),
                 ("half of a pair, which UTF-8 cannot write", "work\udcff", "\\udcff")]
        if sys.platform != "win32":     # Windows allows no line feed in a name
            cases.append(("a line feed", "work\nbelow", "\\n"))
        for label, name, escaped in cases:
            with self.subTest(label):
                folder = self.folder / name
                try:
                    folder.mkdir()
                except OSError:         # a Mac's disk takes only names that UTF-8 can write
                    self.assertEqual(("darwin", "work\udcff"), (this_system(), name))
                    continue
                status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder,
                                                   "--operator-confirm")
                self.assertEqual(2, status, output + errors)
                self.assertEqual(1, len(errors.splitlines()), errors)
                self.assertIn("register-work-path REFUSED", errors)
                self.assertIn(escaped, errors)
                self.assertEqual(before, listed.read_bytes())

    def test_a_folder_with_the_sign_of_a_lost_letter_in_its_path_is_refused_and_the_list_stays_as_it_is(self):
        """A line with that sign stops the tool, so the command must not write one."""
        self.list(str(self.elsewhere))
        listed = self.folder / "settings" / SETTINGS["KB_WORKPATHS"]
        before = listed.read_bytes()
        folder = self.folder / "above" / "bl\ufffd"
        (folder / "below").mkdir(parents=True)
        for label, declared in (("the folder", folder), ("a folder below it", folder / "below")):
            with self.subTest(label):
                status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path",
                                                   declared, "--operator-confirm")
                self.assertEqual(2, status, output + errors)
                self.assertEqual(1, len(errors.splitlines()), errors)
                self.assertIn("register-work-path REFUSED", errors)
                self.assertIn(ascii(str(declared)), errors)
                self.assertEqual(before, listed.read_bytes())

    def test_a_folder_whose_letter_was_lost_in_the_typing_is_refused_with_the_word_to_type_it_again(self):
        """No folder has the name that arrived, so to rename one is not the first thing to do."""
        (self.folder / "bl\u00e5").mkdir()
        status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path",
                                           self.folder / "bl\ufffd", "--operator-confirm")
        self.assertEqual(2, status, output + errors)
        self.assertEqual(1, len(errors.splitlines()), errors)
        self.assertRegex(errors, "type its name again.*rename the folder.*new name.*nearest folder above.*"
                                 "knowledge base")
        self.assertFalse((self.folder / "settings" / SETTINGS["KB_WORKPATHS"]).exists())

    def test_blanks_behind_a_line_do_not_hide_the_folder_and_a_comment_with_a_folder_on_its_end_stays_one(self):
        """The folders are not there: Windows finds one that is there in spite of a blank behind its name, and
        the line would then count although nobody took the blank off."""
        for blanks in ("  ", "\t", "\u00a0"):
            with self.subTest("a full path", blanks=ascii(blanks)):
                self.list(str(self.elsewhere) + blanks)
                self.assertEqual(["blocked", "blocked"], self.answers(self.elsewhere, self.elsewhere / "below"))
        with self.subTest("a folder under the home folder"):
            self.list("~/aor-kb-made-up-folder/not-there\u00a0")
            self.assertEqual(["blocked"], self.answers(self.home / "aor-kb-made-up-folder" / "not-there"))
        with self.subTest("the home folder"):
            self.list("~\u00a0")
            self.assertEqual(["blocked"], self.answers(self.home))
        with self.subTest("a comment line"):
            self.list("# made up" + str(self.elsewhere))
            self.assertEqual(["not blocked"], self.answers(self.elsewhere))

    def test_a_folder_is_not_added_to_a_list_with_a_line_that_stops_the_tool(self):
        self.list(str(self.elsewhere), "~somebody/x")
        listed = self.folder / "settings" / SETTINGS["KB_WORKPATHS"]
        before = listed.read_bytes()
        folder = self.folder / "added"
        folder.mkdir()
        self.assertStopsAtLine(2, self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder,
                                            "--operator-confirm"))
        self.assertEqual(before, listed.read_bytes())

    def test_a_folder_that_the_list_does_not_block_afterwards_is_not_said_to_be_protected(self):
        self.list(str(self.elsewhere))
        folder = self.folder / "added"
        folder.mkdir()
        status, output, errors = self.python(self.folder, "-c", REGISTER_A_WORK_FOLDER, self.tools, self.folder,
                                             "a list that takes no line", folder)
        self.assertEqual(2, status, output + errors)
        self.assertEqual(1, len(errors.splitlines()), errors)
        self.assertIn(str(self.folder / "settings" / SETTINGS["KB_WORKPATHS"]), errors)
        self.assertIn("not protected", errors)
        self.assertNotIn("structurally refused", output + errors)

    def test_a_folder_added_behind_a_last_line_without_a_line_end_leaves_both_blocked(self):
        first, second = self.folder / "first", self.folder / "second"
        self.setting("KB_WORKPATHS", str(first))
        after = self.add(second)
        self.assertEqual(["blocked", "blocked"], self.answers(first, second), after)
        self.assertEqual([str(first).encode("utf-8"), str(second).encode("utf-8")], after.splitlines())

    def test_a_folder_added_to_a_list_with_carriage_returns_and_a_byte_order_mark_leaves_all_blocked(self):
        first, second, third = (self.folder / name for name in ("first", "second", "third"))
        before = "\ufeff%s\r\n%s" % (first, second)
        self.setting("KB_WORKPATHS", before)
        after = self.add(third)
        self.assertEqual(["blocked"] * 3, self.answers(first, second, third), after)
        self.assertTrue(after.startswith(before.encode("utf-8")), after)
        self.assertEqual(before.encode("utf-8").splitlines() + [str(third).encode("utf-8")], after.splitlines())

    def test_a_folder_added_to_a_list_that_needs_no_line_end_adds_one_line_and_no_empty_one(self):
        folder = self.folder / "added"
        for label, before in (("no list", None), ("an empty list", ""), ("a byte order mark alone", "\ufeff"),
                              ("a line feed at the end", str(self.elsewhere) + "\n"),
                              ("a carriage return and a line feed at the end", str(self.elsewhere) + "\r\n"),
                              ("a carriage return at the end", str(self.elsewhere) + "\r")):
            with self.subTest(label):       # "no list" comes first, before any other has made one
                if before is not None:
                    self.setting("KB_WORKPATHS", before)
                self.assertEqual("%s%s\n" % (before or "", folder), self.add(folder).decode("utf-8"))

    def test_a_workspace_registered_behind_a_last_line_without_a_line_end_leaves_both_their_choice(self):
        first, second = self.folder / "first", self.folder / "second"
        for folder in (first, second):
            folder.mkdir()
        before = '{"path": "%s", "choice": "personal", "ts": "2020-01-01"}' % first.as_posix()
        self.setting("KB_WORKSPACES", before)
        status, output, errors = self.tool(second, "kb_capture.py", "register-workspace", "--choice", "work",
                                           "--operator-confirm")
        self.assertEqual(0, status, output + errors)
        status, output, errors = self.python(self.folder, "-c", CHOICES, self.tools, self.folder, "", first, second)
        self.assertEqual((0, ["personal", "work"]), (status, output.splitlines()), output + errors)
        after = (self.folder / "settings" / SETTINGS["KB_WORKSPACES"]).read_bytes()
        self.assertEqual(before.encode("utf-8"), after.splitlines()[0])
        self.assertEqual(2, len(after.splitlines()), after)


class LinksInAKnowledgeBase(InAFolderOfItsOwn):
    def assertFixedItsOwnAlone(self, own, foreign, outcome):
        """`fix` gave the claim in the file `own` an id, and left the foreign file as it was and said so."""
        status, output, errors = outcome
        self.assertEqual(FOREIGN_WITHOUT_ID, foreign.read_bytes().decode("utf-8"), output + errors)
        self.assertRegex(own.read_bytes().decode("utf-8"), r"\{id: c-[0-9a-z]{4}, ", output + errors)
        self.assertEqual(0, status, output + errors)
        said = [line for line in errors.splitlines() if "kb/joined/foreign.md" in line]
        self.assertEqual(1, len(said), errors)
        self.assertRegex(said[0], "(?i)not read")

    @only_on("win32", LINKED_FOLDER)
    def test_query_with_a_path_does_not_serve_a_foreign_claim(self):
        base, _ = self.joined()
        status, output, errors = self.tool(self.folder, "kb_query.py", base / "kb")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    @only_on("win32", LINKED_FOLDER)
    def test_query_without_a_path_does_not_serve_a_foreign_claim(self):
        base, _ = self.joined()
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    @only_on("win32", LINKED_FOLDER)
    def test_query_says_once_that_a_foreign_file_was_not_read(self):
        base, foreign = self.joined()
        for args in ([base / "kb"], [], [base / "kb", "--quiet"], ["--quiet"]):
            with self.subTest(" ".join(arg if isinstance(arg, str) else "<path>" for arg in args) or "no argument"):
                status, output, errors = self.tool(base, "kb_query.py", *args)
                self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
                said = [line for line in errors.splitlines() if "kb/joined/foreign.md" in line]
                self.assertEqual(1, len(said), "standard error:\n%sstandard output:\n%s" % (errors, output))
                self.assertRegex(said[0], "(?i)not read")
                self.assertNotIn(foreign.parent.name, errors, "the message gives away where the link leads")
                self.assertEqual([], [line for line in output.splitlines() if not line.startswith("[")])

    @only_on("win32", LINKED_FOLDER)
    def test_check_exits_0_when_a_foreign_file_was_left_out(self):
        base, _ = self.joined()
        status, output, errors = self.tool(base, "kb_lint.py", "check")
        self.assertEqual(0, status, output + errors)
        self.assertIn("OK: 2 files - 1 claims", output)
        self.assertEqual(1, len([line for line in errors.splitlines() if "kb/joined/foreign.md" in line]), errors)

    @only_on("win32", "the path is made too long for Windows, and for no other system")
    def test_check_does_not_pass_when_a_file_of_its_own_could_not_be_read(self):
        """The file's path has 262 characters, more than Windows takes where long paths are off. It is made and
        removed with the prefix that lets a path be longer. Where long paths are on the tool can read it, and
        the test asks that it did: the one claim in it has a wrong kind."""
        base = self.knowledge_base()
        prefix, name = "\\\\?\\", "\\claim.md"
        room = 262 - len(str(base / "kb")) - len(name) - 1
        top = str(base / "kb") + "\\" + "d" * (room // 2)
        deep = top + "\\" + "e" * (room - room // 2 - 1)
        os.makedirs(prefix + deep)
        self.addCleanup(shutil.rmtree, prefix + top)
        with open(prefix + deep + name, "wb") as file:
            file.write((CLAIM % ("An own claim far down.", "id: c-deep, ")).replace("[fact]", "[nokind]").encode("utf-8"))
        try:
            Path(deep + name).resolve(strict=True)
            long_paths = True
        except OSError:
            long_paths = False
        status, output, errors = self.tool(base, "kb_lint.py", "check")
        self.assertNotEqual(0, status, output + errors)
        self.assertNotIn("Traceback", errors)
        if long_paths:
            self.assertIn("nokind", output)
            self.assertNotIn("NOT READ", errors)
        else:
            said = [line for line in errors.splitlines() if Path(deep + name).relative_to(base).as_posix() in line]
            self.assertEqual(1, len(said), errors)
            self.assertIn("where it leads could not be found out", said[0])
            self.assertIn("this check is not whole", errors)
            self.assertNotIn("rm --cached", errors)     # that way out is for a commit hook

    @only_on("win32", LINKED_FOLDER)
    def test_fix_does_not_write_into_a_foreign_file(self):
        base, foreign = self.joined(FOREIGN_WITHOUT_ID)
        own = self.write(base / "kb" / "topic" / "second.md", OWN_WITHOUT_ID)
        self.assertFixedItsOwnAlone(own, foreign, self.tool(base, "kb_lint.py", "fix"))

    @only_on("win32", LINKED_FOLDER)
    def test_the_index_does_not_list_a_foreign_topic(self):
        base, _ = self.joined()
        status, output, errors = self.python(self.folder, "-c", REFRESH_THE_INDEX, self.tools, base / ".kb-lint.yml")
        self.assertEqual(0, status, output + errors)
        index = (base / "kb" / "index.md").read_bytes().decode("utf-8")
        self.assertEqual(["- topic/claim (1 claim)"], [line for line in index.splitlines() if line.startswith("- ")])

    @only_on("win32", LINKED_FOLDER)
    def test_fix_of_staged_files_does_not_write_into_a_foreign_file(self):
        base, foreign = self.joined(FOREIGN_WITHOUT_ID)
        own = self.write(base / "kb" / "topic" / "second.md", OWN_WITHOUT_ID)
        both = ["kb/joined/foreign.md", "kb/topic/second.md"]
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", *both)
        self.assertEqual(both, self.git(base, "diff", "--cached", "--name-only").splitlines())
        self.assertFixedItsOwnAlone(own, foreign, self.tool(base, "kb_lint.py", "fix", "--changed"))

    def test_a_staged_file_of_its_own_that_is_gone_from_the_disk_is_passed_over_without_a_word(self):
        base = self.knowledge_base()
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", ".")
        (base / "kb" / "topic" / "claim.md").unlink()
        status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed")
        self.assertEqual((0, ""), (status, errors), output + errors)

    def test_a_claims_folder_that_is_itself_a_link_out_serves_nothing(self):
        base = self.folder / "linked-claims"
        self.write(base / ".kb-lint.yml", (ROOT / "plugins" / "aor-kb" / ".kb-lint.yml").read_bytes().decode("utf-8"))
        self.link(base / "kb", self.write(self.folder / "somewhere-else" / "foreign.md", FOREIGN).parent)
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, []), (status, served(output)), output + errors)
        self.assertIn("kb/foreign.md", errors)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_nothing_to_lint_says_how_many_files_were_left_out(self):
        one_left_out = r"\AOK: nothing to lint\b.*\b1\b.*\n\Z"
        with self.subTest("the claims folder is itself a link out"):
            base = self.knowledge_base("linked-claims")
            shutil.rmtree(base / "kb")
            self.link(base / "kb", self.write(self.folder / "elsewhere" / "foreign.md", FOREIGN).parent)
            status, output, errors = self.tool(base, "kb_lint.py", "check")
            self.assertEqual(0, status, output + errors)
            self.assertRegex(output, one_left_out)
        with self.subTest("only a foreign file is staged"):
            base, _ = self.joined()
            self.git(base, "init", "-q", "-b", "main")
            self.staged(base, "kb/joined/foreign.md")
            status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed")
            self.assertEqual(0, status, output + errors)
            self.assertRegex(output, one_left_out)
        with self.subTest("nothing is staged"):
            base = self.knowledge_base("without-a-link")
            self.git(base, "init", "-q", "-b", "main")
            status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed")
            self.assertEqual((0, "OK: nothing to lint\n", ""), (status, output, errors))

    @only_on("win32", LINKED_FOLDER)
    def test_a_link_to_a_folder_of_the_same_knowledge_base_is_still_read(self):
        base = self.knowledge_base()
        near = self.write(base / "beside-kb" / "near.md",
                          CLAIM % ("A claim from beside the claims folder.", "id: c-near, "))
        self.link(base / "kb" / "joined", near.parent)
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, ["c-near", "c-ownn"]), (status, sorted(served(output))), output + errors)

    def test_a_commit_hook_passes_an_own_file(self):
        base = self.knowledge_base("without-a-link")
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", ".kb-lint.yml", "kb/index.md")
        self.git(base, "commit", "-q", "-m", "made up")
        self.staged(base, "kb/topic/claim.md")
        status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed", "--hook")
        self.assertEqual(0, status, output + errors)
        self.assertRegex(output, r"(?m)^OK: 1 files ")

    @only_on("win32", "elsewhere the system hands a started tool the real folder and never the link, so the test would show nothing")
    def test_a_knowledge_base_opened_through_a_link_to_its_whole_folder_serves_its_claim(self):
        link = self.link(self.folder / "link", self.knowledge_base())
        status, output, errors = self.tool(link, "kb_query.py")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    def test_a_path_outside_the_folder_of_the_config_is_refused(self):
        config = self.knowledge_base() / ".kb-lint.yml"
        outside = self.write(self.folder / "somewhere-else" / "foreign.md", FOREIGN).parent
        for tool in (["kb_query.py"], ["kb_lint.py", "check"]):
            with self.subTest(tool[0]):
                status, output, errors = self.tool(self.folder, *tool, outside, "--config", config)
                self.assertEqual(2, status, output + errors)
                self.assertIn("is outside the config root", errors)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_query_does_not_serve_a_claim_behind_a_link_to_a_single_file_and_says_so_once(self):
        base, foreign = self.with_a_linked_file()
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
        said = [line for line in errors.splitlines() if "kb/topic/linked.md" in line]
        self.assertEqual(1, len(said), "standard error:\n%sstandard output:\n%s" % (errors, output))
        self.assertRegex(said[0], "(?i)not read")
        self.assertNotIn(foreign.parent.name, errors, "the message gives away where the link leads")

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_fix_leaves_a_file_behind_a_link_to_a_single_file_as_it_was(self):
        base, foreign = self.with_a_linked_file(FOREIGN_WITHOUT_ID)
        own = self.write(base / "kb" / "topic" / "second.md", OWN_WITHOUT_ID)
        status, output, errors = self.tool(base, "kb_lint.py", "fix")
        self.assertEqual(FOREIGN_WITHOUT_ID.encode("utf-8"), foreign.read_bytes(), output + errors)
        self.assertTrue((base / "kb" / "topic" / "linked.md").is_symlink(), "the link was replaced by a file")
        self.assertRegex(own.read_bytes().decode("utf-8"), r"\{id: c-[0-9a-z]{4}, ", output + errors)
        self.assertEqual(0, status, output + errors)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_the_index_does_not_list_a_file_behind_a_link_to_a_single_file(self):
        base, _ = self.with_a_linked_file()
        status, output, errors = self.python(self.folder, "-c", REFRESH_THE_INDEX, self.tools, base / ".kb-lint.yml")
        self.assertEqual(0, status, output + errors)
        index = (base / "kb" / "index.md").read_bytes().decode("utf-8")
        self.assertEqual(["- topic/claim (1 claim)"], [line for line in index.splitlines() if line.startswith("- ")])

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_link_to_a_single_file_of_the_same_knowledge_base_is_read(self):
        """The control of the three tests above. The file lies inside the config's folder and outside the
        claims folder: inside the claims folder it would be served without the link too."""
        base = self.knowledge_base()
        near = self.write(base / "beside-kb" / "near.md",
                          CLAIM % ("A claim from beside the claims folder.", "id: c-near, "))
        self.file_link(base / "kb" / "topic" / "linked.md", near)
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, ["c-near", "c-ownn"]), (status, sorted(served(output))), output + errors)


class TheCommitHook(InAFolderOfItsOwn):
    """What the tool does with a foreign file when a commit hook calls it. It leaves the file out and says
    so in one line. "check" and "fix" refuse a commit that holds one; one that was committed earlier is no
    reason to refuse. The foreign file is staged through a linked folder on Windows, and is a link to a
    single file on macOS and Linux."""

    def committed(self, base, *files):
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", ".kb-lint.yml", "kb/index.md", "kb/topic/claim.md", *files)
        self.git(base, "commit", "-q", "-m", "made up")

    def hook(self, status, base, command, name, foreign=None):
        """Call the tool as a commit hook does and ask for the exit status. Whatever the command, the file
        `foreign` is as it was, no traceback is printed, and one line of standard error names the file `name`
        and says that it was not read. Returns both streams, and one text with both for a message."""
        before = foreign.read_bytes() if foreign else None
        got, output, errors = self.tool(base, "kb_lint.py", command, "--changed", "--hook")
        both = "%s, standard output:\n%sstandard error:\n%s" % (command, output, errors)
        if foreign:
            self.assertEqual(before, foreign.read_bytes(), both)
        self.assertNotIn("Traceback", errors, both)
        said = [line for line in errors.splitlines() if name in line and not re.match(r"kb-lint: +git ", line)]
        self.assertEqual(1, len(said), both)
        self.assertRegex(said[0], "(?i)not read", both)
        self.assertEqual(status, got, both)
        return output, errors, both

    def refused(self, base, command, name, foreign, why):
        """The same, and the commit is refused: one line says why, and the lines after it how to leave out what the
        link brought in, how to keep a copy before, and that a mended file has to be staged again. Nothing is being
        ended here, so there is no word of a merge."""
        _, errors, both = self.hook(1, base, command, name, foreign)
        refusal = [line for line in errors.splitlines() if "REFUSING" in line]
        self.assertEqual(1, len(refusal), both)
        self.assertIn(why, refusal[0], both)
        place = "kb/joined" if name.startswith("kb/joined/") else name
        self.assertEqual(['git --literal-pathspecs checkout-index --temp -- "<file>"',
                          'git --literal-pathspecs reset -- "%s"' % place], lines_of_git(errors), both)
        for words in ("without -a and without paths", "(git add)", "Everything staged below that name goes"):
            self.assertIn(words, in_one_line(errors), both)
        self.assertNotIn("is being ended", in_one_line(errors), both)
        self.assertEqual([], [line for line in errors.splitlines() if not line.startswith("kb-lint: ")], both)
        return errors

    def foreign_staged(self):
        base, foreign = self.joined()
        self.committed(base)
        self.staged(base, "kb/joined/foreign.md")
        return base, foreign

    def foreign_committed(self, name, text):
        """The foreign file was committed earlier, and the own file `name` is staged with this text."""
        base, foreign = self.joined()
        self.committed(base, "kb/joined/foreign.md")
        self.write(base / name, text)
        self.staged(base, name)
        return base, foreign

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_check_refuses_a_commit_that_holds_a_foreign_file(self):
        base, foreign = self.foreign_staged()
        self.refused(base, "check", "kb/joined/foreign.md", foreign, "a link takes out")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_fix_refuses_a_commit_that_holds_a_foreign_file(self):
        base, foreign = self.foreign_staged()
        self.refused(base, "fix", "kb/joined/foreign.md", foreign, "a link takes out")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_stats_does_not_count_a_staged_foreign_file(self):
        base, foreign = self.foreign_staged()
        output, _, both = self.hook(0, base, "stats", "kb/joined/foreign.md", foreign)
        self.assertNotRegex(output, r"claims: [1-9]", both)
        self.assertNotIn("A claim from somewhere else", output, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_strip_does_not_print_a_staged_foreign_file(self):
        base, foreign = self.foreign_staged()
        output, _, both = self.hook(0, base, "strip", "kb/joined/foreign.md", foreign)
        self.assertNotIn("A claim from somewhere else", output, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_check_does_not_find_a_claim_in_a_foreign_file_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/claim.md", SUPERSEDING)
        output, errors, both = self.hook(1, base, "check", "kb/joined/foreign.md", foreign)
        self.assertIn("not found in corpus", output, both)
        self.assertNotIn("REFUSING", errors, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_fix_does_not_follow_a_link_between_claims_into_a_foreign_file_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/claim.md", SUPERSEDING)
        output, _, both = self.hook(1, base, "fix", "kb/joined/foreign.md", foreign)
        self.assertNotIn("wrote: kb/joined/foreign.md", output, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_stats_counts_the_own_claim_alone_beside_a_foreign_file_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/claim.md", SUPERSEDING)
        output, _, both = self.hook(0, base, "stats", "kb/joined/foreign.md", foreign)
        self.assertRegex(output, r"(?m)^files: 1  claims: 1 ", both)
        self.assertNotIn("A claim from somewhere else", output, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_strip_prints_the_own_claim_alone_beside_a_foreign_file_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/claim.md", SUPERSEDING)
        output, _, both = self.hook(0, base, "strip", "kb/joined/foreign.md", foreign)
        self.assertIn("A claim that follows another", output, both)
        self.assertNotIn("A claim from somewhere else", output, both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_commit_of_an_own_file_and_a_foreign_one_is_refused_before_anything_is_written(self):
        base, foreign = self.joined()
        self.committed(base)
        own = self.write(base / "kb" / "topic" / "second.md", OWN_WITHOUT_ID)
        both = ["kb/joined/foreign.md", "kb/topic/second.md"]
        self.git(base, "add", *both)
        self.assertEqual(both, self.git(base, "diff", "--cached", "--name-only").splitlines())
        for command in ("check", "fix"):
            with self.subTest(command):
                self.refused(base, command, "kb/joined/foreign.md", foreign, "a link takes out")
                self.assertEqual(OWN_WITHOUT_ID.encode("utf-8"), own.read_bytes())

    def test_an_own_staged_file_that_is_gone_from_the_disk_is_still_checked(self):
        for name, gone in (("its folder is there", "kb/topic/second.md"), ("its folder is gone", "kb/apart/second.md")):
            with self.subTest(name):
                base = self.knowledge_base(name.replace(" ", "-"))
                self.committed(base)
                own = self.write(base / gone, SECOND)
                self.staged(base, gone)
                own.unlink()
                if own.parent != base / "kb" / "topic":
                    own.parent.rmdir()
                status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed", "--hook")
                self.assertEqual((0, ""), (status, errors), output + errors)
                self.assertRegex(output, r"(?m)^OK: 1 files ")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_check_passes_an_own_file_beside_a_foreign_one_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/second.md", SECOND)
        output, _, both = self.hook(0, base, "check", "kb/joined/foreign.md", foreign)
        self.assertRegex(output, r"(?m)^OK: 1 files ", both)

    def leave_it_out_as_the_refusal_says(self, base, foreign):
        """A commit with the foreign file is refused; taken out in the way the refusal names, the file is as it
        was, and the next commit passes. Git no longer holds the file then, so no line names it."""
        self.refused(base, "check", "kb/joined/foreign.md", foreign, "a link takes out")
        before = foreign.read_bytes()
        self.git(base, "--literal-pathspecs", "reset", "--", "kb/joined")
        self.assertEqual(before, foreign.read_bytes())
        self.write(base / "kb" / "topic" / "second.md", SECOND)
        self.staged(base, "kb/topic/second.md")
        status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed", "--hook")
        self.assertEqual((0, ""), (status, errors), output + errors)
        self.assertEqual(before, foreign.read_bytes())

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_foreign_file_can_be_left_out_of_the_commit_as_the_refusal_says(self):
        self.leave_it_out_as_the_refusal_says(*self.foreign_staged())

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_foreign_file_edited_since_it_was_staged_can_be_left_out_as_the_refusal_says(self):
        base, foreign = self.foreign_staged()
        self.write(foreign, FOREIGN + "\nEdited since.\n")
        self.leave_it_out_as_the_refusal_says(base, foreign)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_staged_file_behind_a_link_that_leads_nowhere_is_refused(self):
        base, foreign = self.foreign_staged()
        away = self.folder / "moved-away"
        foreign.parent.rename(away)
        self.addCleanup(away.rename, foreign.parent)        # before the link is removed, which looks at the folder
        for command in ("check", "fix"):
            with self.subTest(command):
                errors = self.refused(base, command, "kb/joined/foreign.md", away / foreign.name, "could not be found out")
                self.assertIn("own: mend the link of each, or go by what follows", in_one_line(errors))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_check_says_the_way_out_when_a_link_committed_earlier_leads_nowhere(self):
        base, foreign = self.foreign_committed("kb/topic/second.md", SECOND)
        away = self.folder / "moved-away"
        foreign.parent.rename(away)
        self.addCleanup(away.rename, foreign.parent)        # before the link is removed, which looks at the folder
        _, errors, both = self.hook(1, base, "check", "kb/joined/foreign.md", away / foreign.name)
        self.assertIn("not whole", errors, both)
        self.assertNotIn("REFUSING", errors, both)
        self.assertIn('git --literal-pathspecs rm --cached -- "<file>"', errors, both)
        self.git(base, "--literal-pathspecs", "rm", "--cached", "--", "kb/joined/foreign.md")
        status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed", "--hook")
        self.assertEqual((0, ""), (status, errors), output + errors)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_fix_gives_an_own_claim_its_id_beside_a_foreign_file_that_was_committed_earlier(self):
        base, foreign = self.foreign_committed("kb/topic/second.md", OWN_WITHOUT_ID)
        _, _, both = self.hook(0, base, "fix", "kb/joined/foreign.md", foreign)
        self.assertRegex((base / "kb" / "topic" / "second.md").read_bytes().decode("utf-8"),
                         r"\{id: c-[0-9a-z]{4}, ", both)

    def linked_committed(self, name, text):
        """The link kb/topic/linked.md was committed earlier, and the own file `name` is staged with this text."""
        base, foreign = self.with_a_linked_file()
        self.committed(base, "kb/topic/linked.md")
        self.write(base / name, text)
        self.staged(base, name)
        return base, foreign

    def with_a_link_that_leads_nowhere(self):
        """A knowledge base in which kb/topic/linked.md is a link to a file that is not there."""
        base = self.knowledge_base()
        link = base / "kb" / "topic" / "linked.md"
        os.symlink(self.folder / "somewhere-else" / "not-there.md", link)
        self.addCleanup(os.unlink, link)
        return base

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_check_refuses_a_commit_that_holds_a_link_to_a_single_file(self):
        base, foreign = self.with_a_linked_file()
        self.committed(base)
        self.staged(base, "kb/topic/linked.md")
        self.refused(base, "check", "kb/topic/linked.md", foreign, "a link takes out")

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_fix_refuses_a_commit_that_holds_a_link_to_a_single_file(self):
        base, foreign = self.with_a_linked_file()
        self.committed(base)
        self.staged(base, "kb/topic/linked.md")
        self.refused(base, "fix", "kb/topic/linked.md", foreign, "a link takes out")

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_check_passes_an_own_file_beside_a_link_to_a_single_file_that_was_committed_earlier(self):
        base, foreign = self.linked_committed("kb/topic/second.md", SECOND)
        output, _, both = self.hook(0, base, "check", "kb/topic/linked.md", foreign)
        self.assertRegex(output, r"(?m)^OK: 1 files ", both)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_fix_does_not_write_through_a_link_to_a_single_file_that_was_committed_earlier(self):
        base, foreign = self.linked_committed("kb/topic/claim.md", SUPERSEDING)
        self.hook(1, base, "fix", "kb/topic/linked.md", foreign)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_check_does_not_pass_beside_a_link_that_leads_nowhere_and_was_committed_earlier(self):
        base = self.with_a_link_that_leads_nowhere()
        self.committed(base, "kb/topic/linked.md")
        self.write(base / "kb" / "topic" / "second.md", SECOND)
        self.staged(base, "kb/topic/second.md")
        _, errors, both = self.hook(1, base, "check", "kb/topic/linked.md")
        self.assertIn("not whole", errors, both)
        self.assertIn('git --literal-pathspecs rm --cached -- "<file>"', errors, both)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_an_own_file_that_a_link_out_has_replaced_is_refused(self):
        base = self.knowledge_base()
        self.committed(base)
        foreign = self.write(self.folder / "somewhere-else" / "foreign.md", FOREIGN)
        (base / "kb" / "topic" / "claim.md").unlink()
        self.file_link(base / "kb" / "topic" / "claim.md", foreign)
        self.staged(base, "kb/topic/claim.md")
        self.refused(base, "check", "kb/topic/claim.md", foreign, "a link takes out")

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_staged_link_to_a_single_file_that_leads_nowhere_is_refused(self):
        base = self.with_a_link_that_leads_nowhere()
        self.committed(base)
        self.staged(base, "kb/topic/linked.md")
        for command in ("check", "fix"):
            with self.subTest(command):
                self.refused(base, command, "kb/topic/linked.md", None, "could not be found out")


# The check as a commit hook calls it, where the system does not say where kb/second.md leads, though it is an
# ordinary file. No test here knows a disk that gives this answer for a path without a link on it.
CHECK_WITHOUT_AN_ANSWER = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import kb_lint
resolve = type(Path()).resolve
def played(self, strict=False):
    if strict and self.name == "second.md":
        raise OSError("made up: the system does not say")
    return resolve(self, strict)
type(Path()).resolve = played
sys.argv = ["kb_lint.py", "check", "--changed", "--hook"]
sys.exit(kb_lint.main())
"""

# A topic file that both sides of a merge have changed: one has a claim more before the text in the middle, the other
# one after it.
HERE = CLAIM % ("An own claim in the folder that a link hides.", "id: c-here, ")
MIDDLE = "\nOne.\n\nTwo.\n\nThree.\n\n"
OF_THIS_SIDE = '- [fact] From this side. {id: c-this, v: ran-tool 2020-01-01, conf: high, src: "made up"}\n'
OF_THE_OTHER = '- [fact] From the other side. {id: c-othr, v: ran-tool 2020-01-01, conf: high, src: "made up"}\n'
ONE_MORE = '- [fact] %s {id: %s, v: ran-tool 2020-01-01, conf: high, src: "made up"}\n'


class ACommitInTheMiddleOfAMerge(InAFolderOfItsOwn):
    """The way out that a refused commit prints goes by what git is doing. Each line of git's is taken from the
    message and called as it stands there, with the id that the line before it gave in the place of <id>, up to a
    commit that goes through. The foreign file is staged through a junction, kb/joined, on Windows."""

    PICKED = {"merge": "HEAD MERGE_HEAD", "cherry-pick": "--merge-base=CHERRY_PICK_HEAD~1 HEAD CHERRY_PICK_HEAD",
              "revert": "--merge-base=REVERT_HEAD HEAD REVERT_HEAD~1",
              "rebase": "--merge-base=REBASE_HEAD~1 HEAD REBASE_HEAD"}
    BOTH = HERE + OF_THIS_SIDE + MIDDLE + OF_THE_OTHER
    PART = '"A commit refused in the middle of a merge"'

    def try_git(self, base, *args, **variables):
        """Git, as the user calls it: its exit status and what it printed on both streams."""
        status, output, errors = self.start(base, "git", "-c", "user.name=Made Up", "-c", "core.editor=true",
                                            "-c", "user.email=made.up@example.invalid", *args, **variables)
        return status, output + errors

    def in_git(self, base, what):
        status, output, _ = self.start(base, "git", "show", what)
        return output if status == 0 else None

    def repository(self, name, **files):
        """A repository with own files in kb/joined and a file outside the claims folder, all committed."""
        base = self.knowledge_base(name)
        for file, text in dict({"kb/joined/own.md": HERE + MIDDLE, "kb/joined/second.md": SECOND, "note.txt": "one\n"},
                               **files).items():
            self.write(base / file, text)
        self.git(base, "init", "-q", "-b", "main")
        self.commit_all(base)
        return base

    def commit_all(self, base):
        self.git(base, "add", "-A")
        self.git(base, "commit", "-q", "-m", "made up")

    def stopped(self, name, what, this=None, other=None, how=(), **files):
        """A repository in which `what` has stopped at a conflict in note.txt. Both sides changed kb/joined/own.md:
        git merged the two texts by itself, unless others are given. A revert takes OF_THE_OTHER out again."""
        own = "kb/joined/own.md"
        if what == "revert":
            base = self.repository(name, **files)
            self.write(base / own, HERE + MIDDLE + OF_THE_OTHER)
            self.write(base / "note.txt", "other\n")
            self.commit_all(base)
            self.write(base / own, self.BOTH)
            self.write(base / "note.txt", "this\n")
            self.commit_all(base)
            status, said = self.try_git(base, "revert", "--no-edit", "HEAD~1")
        else:
            base = self.repository(name, **files)
            self.git(base, "switch", "-q", "-c", "other")
            self.write(base / own, other or HERE + MIDDLE + OF_THE_OTHER)
            self.write(base / "note.txt", "other\n")
            if "kb/moved.md" in files:
                self.write(base / "kb" / "moved.md", files["kb/moved.md"] + "\nFrom the other side.\n")
            self.commit_all(base)
            self.git(base, "switch", "-q", "main")
            self.write(base / own, this or HERE + OF_THIS_SIDE + MIDDLE)
            self.write(base / "note.txt", "this\n")
            self.commit_all(base)
            if what == "rebase":
                self.git(base, "switch", "-q", "other")
            status, said = self.try_git(base, what, *how, "main" if what == "rebase" else "other")
        self.assertEqual(1, status, said)
        self.assertIn("note.txt", said)
        return base

    def linked(self, base, own=FOREIGN):
        """kb/joined is moved aside, and a junction to a folder outside has its place. Returns that folder and the
        copy. The test itself takes the link away (away); one that is left goes before the temporary folder does."""
        import _winapi
        outside, aside = self.folder / (base.name + "-outside"), self.folder / (base.name + "-aside")
        self.write(outside / "own.md", own)
        self.write(outside / "extra.md", CLAIM % ("One more from somewhere else.", "id: c-xtra, "))
        link = base / "kb" / "joined"
        if link.exists():
            self.moved_aside(link, aside)
        _winapi.CreateJunction(str(outside), str(link))
        self.addCleanup(self.away, base)
        return outside, aside

    def moved_aside(self, folder, aside):
        """Windows refuses to move a folder while another program has a file in it open, as one that looks into new files
        does for a moment. So a refused move is tried once more. The second refusal goes through as it is."""
        try:
            folder.rename(aside)
        except PermissionError:
            time.sleep(1)
            folder.rename(aside)

    def away(self, base):
        link = base / "kb" / "joined"
        if link.exists() and link.resolve() == (self.folder / (base.name + "-outside")).resolve():
            os.rmdir(link)

    def check(self, base):
        status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed", "--hook")
        self.assertNotIn("Traceback", errors)
        return status, output, errors, "exit %s, standard output:\n%sstandard error:\n%s" % (status, output, errors)

    def refused(self, base):
        status, _, errors, both = self.check(base)
        self.assertEqual(1, status, both)
        self.assertIn("REFUSING", errors, both)
        return errors, both

    LIST = "git -c core.quotePath=false --literal-pathspecs diff --cached --name-only --diff-filter=d -- "
    COPY = 'git --literal-pathspecs checkout-index --temp -- "<file>"'

    def follow(self, base, errors, both, what, *left_out):
        """Call the lines that are printed for `what`, but the last one, which ends it, and those in `left_out`. The
        link is away. The first lines, which list what is staged and keep a copy of it, change nothing. Returns what
        git's merge-tree printed."""
        before = lines_of_git(errors)
        kept = before.index(self.COPY)
        self.assertLess(0, kept, both)
        for line in before[:kept]:
            self.assertTrue(line.startswith(self.LIST), both)
            self.git(base, *shlex.split(line)[1:])
        first, *lines, end = before[kept + 1:]
        self.assertEqual("git merge-tree --write-tree " + self.PICKED[what], first, both)
        self.assertEqual("git commit" if what == "merge" else "git %s --continue" % what, end, both)
        status, told = self.try_git(base, *shlex.split(first)[1:])
        self.assertIn(status, (0, 1), told)
        tree = told.splitlines()[0]
        self.assertRegex(tree, "^[0-9a-f]{40}$")
        self.assertEqual([], [line for line in left_out if line not in lines], both)
        for line in lines:
            if line not in left_out:
                self.git(base, *shlex.split(line.replace("<id>", tree))[1:])
        return told

    def ended(self, base, errors):
        """The commit hook passes, and the last printed line ends what git was doing."""
        status, _, _, both = self.check(base)
        self.assertEqual(0, status, both)
        calls = calls_of_the_check(errors)["bash"]
        if lines_of_git(errors)[-1] == "git rebase --continue":     # git calls no hook then, so the user is told to
            self.assertIn("git rebase --continue does not call the commit hook", in_one_line(errors))
            call, = calls
            called = shlex.split(call)
            self.assertEqual([Path(sys.executable).as_posix(), "-E", "-B", (self.tools / "kb_lint.py").as_posix(), "check",
                              "--changed", "--hook"], called)
            status, output, said = self.start(base, *called)
            self.assertEqual(0, status, output + said)
        else:
            self.assertEqual([], calls)
        status, said = self.try_git(base, *shlex.split(lines_of_git(errors)[-1])[1:])
        self.assertEqual(0, status, said)
        self.assertEqual("", self.git(base, "status", "--porcelain"))

    def assertNamesWhatIsEnded(self, errors, both, what):
        said = in_one_line(errors)
        self.assertIn("a %s is being ended, do not reset, commit or call --abort yet" % what, said, both)
        self.assertEqual(1, said.count("--abort"), both)
        self.assertNotIn("git --literal-pathspecs reset -- ", said, both)
        for words in ("Take the link itself away, not what is in it", "do not stop before the last step",
                      "it has to lie outside the repository", "everything below these names, whether it is named here or "
                                                              "not",
                      "that begin with CONFLICT", "<<<<<<<", "This check does not look for them",
                      "not that a claim needs a new id", "An older copy lacks the other side's change",
                      "did not match any file known to git", "If it is the whole name", self.PART, "without -a:"):
            self.assertIn(words, said, both)
        self.assertLess(said.index("keep a copy of it first"), said.index("reset <id>"), both)

    def the_way_out_keeps_what_both_sides_brought(self, what):
        """With the foreign file staged by `git add .`, and with nothing of the folder staged by hand. The last commit
        then holds what git merged, and the own file that the link hid."""
        for by_hand in (True, False):
            with self.subTest("after git add ." if by_hand else "nothing staged by hand"):
                base = self.stopped("by-hand" if by_hand else "by-git", what)
                outside, _aside = self.linked(base)
                before = {name: (outside / name).read_bytes() for name in names(outside)}
                self.write(base / "note.txt", "both, by hand\n")
                self.git(base, "add", "." if by_hand else "note.txt")
                if by_hand:
                    self.assertEqual((FOREIGN, None), (self.in_git(base, ":kb/joined/own.md"),
                                                       self.in_git(base, ":kb/joined/second.md")))
                errors, both = self.refused(base)
                self.assertNamesWhatIsEnded(errors, both, what)
                self.away(base)
                self.follow(base, errors, both, what)
                self.ended(base, errors)
                self.assertEqual((self.BOTH if what != "revert" else HERE + OF_THIS_SIDE + MIDDLE, SECOND, None,
                                  "both, by hand\n"),
                                 tuple(self.in_git(base, "HEAD:" + name) for name in
                                       ("kb/joined/own.md", "kb/joined/second.md", "kb/joined/extra.md", "note.txt")))
                self.assertEqual(before, {name: (outside / name).read_bytes() for name in names(outside)})

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_in_a_merge_keeps_what_both_sides_brought(self):
        self.the_way_out_keeps_what_both_sides_brought("merge")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_in_a_cherry_pick_keeps_what_both_sides_brought(self):
        self.the_way_out_keeps_what_both_sides_brought("cherry-pick")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_in_a_revert_keeps_what_both_sides_brought(self):
        self.the_way_out_keeps_what_both_sides_brought("revert")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_in_a_rebase_keeps_what_both_sides_brought(self):
        self.the_way_out_keeps_what_both_sides_brought("rebase")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_goes_on_where_git_has_nothing_in_the_place_of_the_link(self):
        base = self.stopped("knowledge-base", "merge")
        self.git(base, "merge", "--abort")
        self.git(base, "rm", "-q", "-r", "kb/joined")
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "switch", "-q", "other")
        self.git(base, "rm", "-q", "-r", "kb/joined")
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "switch", "-q", "main")
        self.assertEqual(1, self.try_git(base, "merge", "other")[0])
        self.linked(base)
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.away(base)
        checkout = 'git --literal-pathspecs checkout -- "kb/joined"'
        self.follow(base, errors, both, "merge", checkout)
        status, said = self.try_git(base, *shlex.split(checkout)[1:])
        self.assertEqual(1, status, said)
        self.assertIn("did not match any file(s) known to git", said)
        self.ended(base, errors)
        self.assertEqual("", self.git(base, "ls-tree", "-r", "--name-only", "HEAD", "--", "kb/joined"))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_for_a_file_that_was_in_conflict_itself(self):
        """The text with the marks is back, merge-tree names the file, and the copy has the text that was resolved."""
        base = self.stopped("knowledge-base", "merge", this=HERE + OF_THIS_SIDE, other=HERE + OF_THE_OTHER)
        resolved = HERE + OF_THIS_SIDE + OF_THE_OTHER
        self.write(base / "kb" / "joined" / "own.md", resolved)
        _outside, aside = self.linked(base)
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.away(base)
        told = self.follow(base, errors, both, "merge")
        self.assertRegex(told, "(?m)^CONFLICT .*kb/joined/own.md$")
        self.assertIn("<<<<<<<", self.in_git(base, ":kb/joined/own.md"))
        self.assertIn("<<<<<<<", (base / "kb" / "joined" / "own.md").read_bytes().decode("utf-8"))
        (aside / "own.md").replace(base / "kb" / "joined" / "own.md")
        self.git(base, "add", "kb/joined/own.md")
        self.ended(base, errors)
        self.assertEqual(resolved, self.in_git(base, "HEAD:kb/joined/own.md"))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_of_an_ordinary_commit_also_after_a_rebase_that_has_ended(self):
        """Git keeps REBASE_HEAD then, and nothing is being ended. The line is for the place of the link, so the
        own file that the link hides stays in git too; the copy that is kept first is the staged text."""
        for rebased in (False, True):
            with self.subTest("after a rebase" if rebased else "no rebase"):
                if rebased:
                    base = self.stopped("after-a-rebase", "rebase")
                    self.write(base / "note.txt", "both, by hand\n")
                    self.git(base, "add", "note.txt")
                    self.assertEqual(0, self.try_git(base, "rebase", "--continue")[0])
                    self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
                else:
                    base = self.repository("no-rebase")
                held = self.in_git(base, "HEAD:kb/joined/own.md")
                outside, _aside = self.linked(base)
                self.git(base, "add", ".")
                self.assertIsNone(self.in_git(base, ":kb/joined/second.md"))
                errors, both = self.refused(base)
                self.assertNotIn("is being ended", in_one_line(errors), both)
                self.assertIn("git merge --squash, a --no-commit or git stash pop", in_one_line(errors), both)
                self.assertIn("it has to lie outside the repository", in_one_line(errors), both)
                copy, reset = lines_of_git(errors)
                printed = self.git(base, *shlex.split(copy.replace("<file>", "kb/joined/own.md"))[1:])
                kept = base / printed.split("\t")[0]
                self.assertEqual(FOREIGN.encode("utf-8"), kept.read_bytes())
                kept.replace(self.folder / (base.name + "-kept"))
                self.assertEqual('git --literal-pathspecs reset -- "kb/joined"', reset, both)
                self.git(base, *shlex.split(reset)[1:])
                self.assertEqual((held, SECOND, None), tuple(self.in_git(base, ":kb/joined/" + name)
                                                             for name in ("own.md", "second.md", "extra.md")))
                self.assertEqual("", self.git(base, "diff", "--cached", "--name-only"))
                self.assertEqual(FOREIGN.encode("utf-8"), (outside / "own.md").read_bytes())

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_it_cannot_be_told_which_fit(self):
        """What git keeps in the middle of each of these is put there by hand. The README has the lines then, and the
        message what they are to be called for."""
        base = self.repository("knowledge-base", **{"kb/moved.md": THIRD})
        first = self.git(base, "rev-parse", "HEAD").strip()
        tree = self.git(base, "rev-parse", "HEAD^{tree}").strip()
        one, two = (self.git(base, "commit-tree", "-p", first, "-m", message, tree).strip() for message in ("one", "two"))
        merged = self.git(base, "commit-tree", "-p", one, "-p", two, "-m", "made up", tree).strip()
        self.linked(base)
        (base / "kb" / "moved.md").unlink()
        self.git(base, "add", ".")
        for name, files, words in (
                ("a merge of more than two", {"MERGE_HEAD": one + "\n" + two + "\n"}, "more than two branches"),
                ("two at a time", {"MERGE_HEAD": one + "\n", "REVERT_HEAD": two + "\n"}, "MERGE_HEAD and REVERT_HEAD"),
                ("a merge is picked", {"CHERRY_PICK_HEAD": merged + "\n"}, "not exactly one parent"),
                ("the first commit is picked", {"CHERRY_PICK_HEAD": first + "\n"}, "not exactly one parent"),
                ("git am", {"REBASE_HEAD": one + "\n", "rebase-apply/applying": ""}, "`git am`")):
            with self.subTest(name):
                for file, content in files.items():
                    self.write(base / ".git" / file, content)
                errors, both = self.refused(base)
                self.assertEqual([], lines_of_git(errors), both)
                for wanted in (words, "Do not reset, commit or abort yet", self.PART,
                               "What it calls <place> is here: kb/joined ", "takes these topic files out of git"):
                    self.assertIn(wanted, in_one_line(errors), both)
                self.assertTrue(in_one_line(errors).endswith(" kb/moved.md"), both)
                for file in files:
                    (base / ".git" / file).unlink()
                if (base / ".git" / "rebase-apply").exists():
                    (base / ".git" / "rebase-apply").rmdir()
        with self.subTest("git cannot be asked"):
            status, output, errors = self.python(base, "-c", CHECK_WITHOUT_LS_FILES.replace("ls-files", "rev-parse"),
                                                 self.tools)
            self.assertEqual((1, []), (status, lines_of_git(errors)), output + errors)
            for wanted in ("could not be found out", "Do not reset, commit or abort yet", self.PART,
                           "What it calls <place> is here: kb/joined"):
                self.assertIn(wanted, in_one_line(errors))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_file_that_was_moved_to_behind_the_link_stays_in_git(self):
        """`git add` stages the move as a deletion of the old name, which lies beside the link. A deletion that was
        meant is named in the same way, and goes through when its line is left out."""
        base = self.repository("knowledge-base", **{"kb/moved.md": THIRD, "kb/meant.md": NEAR})
        outside, _aside = self.linked(base)
        (base / "kb" / "moved.md").replace(outside / "moved.md")
        (base / "kb" / "meant.md").unlink()
        self.git(base, "add", "-A")
        errors, both = self.refused(base)
        said = in_one_line(errors)
        for words in ("also takes the topic files named in the next lines out of git",
                      "move it back to its old name now, before the next git add", "only if you mean to delete"):
            self.assertIn(words, said, both)
        _copy, place, meant, moved = lines_of_git(errors)
        self.assertEqual(['git --literal-pathspecs reset -- "kb/%s"' % name for name in ("joined", "meant.md", "moved.md")],
                         [place, meant, moved], both)
        (outside / "moved.md").replace(base / "kb" / "moved.md")
        for line in (place, moved):
            self.git(base, *shlex.split(line)[1:])
        status, _, _, both = self.check(base)
        self.assertEqual(0, status, both)
        self.git(base, "commit", "-q", "-m", "made up")
        self.assertEqual((THIRD, None), (self.in_git(base, "HEAD:kb/moved.md"), self.in_git(base, "HEAD:kb/meant.md")))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_in_a_merge_a_file_that_was_moved_to_behind_the_link_keeps_what_the_other_side_brought(self):
        base = self.stopped("knowledge-base", "merge", **{"kb/moved.md": THIRD})
        merged = self.in_git(base, ":kb/moved.md")
        self.assertIn("From the other side.", merged)
        outside, _aside = self.linked(base)
        (base / "kb" / "moved.md").replace(outside / "moved.md")
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", "-A")
        errors, both = self.refused(base)
        said = in_one_line(errors)
        self.assertNamesWhatIsEnded(errors, both, "merge")
        self.assertIn("kb/moved.md", said, both)
        self.assertLess(-1, said.find("move it back to its old name now"), both)
        self.assertLess(said.index("move it back to its old name now"), said.index("Take the link itself away"), both)
        self.assertIn('git --literal-pathspecs reset <id> -- "kb/moved.md"', lines_of_git(errors), both)
        (outside / "moved.md").replace(base / "kb" / "moved.md")
        self.away(base)
        self.follow(base, errors, both, "merge")
        self.ended(base, errors)
        self.assertEqual(merged, self.in_git(base, "HEAD:kb/moved.md"))

    # Names that a shell can change: by a dollar sign, a backtick, a curly quote, an apostrophe, a pattern, and a `=/`
    # in the path of a file, behind which Git Bash looks for a place of its own. The last one is in no quotes safe.
    PLACES = ("kb/a$b", "kb/c`d", "kb/e \u201cf\u201d g", "kb/o\u2019clock", "kb/it's", "kb/a[1]b", "kb/h=/i", "kb/it's $5")

    def still_a_link(self, place):
        """Take a junction away that a failed test has left, and leave the folder that has its place otherwise."""
        if getattr(os.lstat(str(place)), "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT:
            os.rmdir(str(place))

    def the_way_out_acts_on_each_name(self, shell):
        """Each place has a junction, in a merge that both sides brought something to. Every line that is printed for this
        shell is called in it as it stands. The folder beside one of the names, which the name fits as a pattern, keeps
        an edit that is not staged."""
        import _winapi
        texts = {place + "/own.md": CLAIM % ("The claim of number %d." % number, "id: c-pl%02d, " % number) + MIDDLE
                 for number, place in enumerate(self.PLACES + ("kb/a1b",))}
        base = self.repository("knowledge-base", **texts)
        for name, value in (("user.name", "Made Up"), ("user.email", "made.up@example.invalid"), ("core.editor", "true")):
            self.git(base, "config", name, value)
        for branch, change in (("other", lambda text: text + "The other side.\n"),
                               ("main", lambda text: text.replace("One.", "This side.\n\nOne."))):
            self.git(base, "switch", "-q", *(["-c"] if branch == "other" else []), branch)
            for name, was in texts.items():
                self.write(base / name, change(was))
            self.write(base / "note.txt", branch + "\n")
            self.commit_all(base)
        self.assertEqual(1, self.try_git(base, "merge", "other")[0])
        self.write(base / "note.txt", "both, by hand\n")
        behind = self.write(self.folder / "outside" / "foreign.md", FOREIGN)
        for number, place in enumerate(self.PLACES):
            (base / place).rename(self.folder / ("aside-%d" % number))
            _winapi.CreateJunction(str(behind.parent), str(base / place))
            self.addCleanup(self.still_a_link, base / place)
        self.git(base, "add", ".")
        neighbour = self.write(base / "kb" / "a1b" / "own.md", "Edited, and not staged.\n").read_bytes()
        errors, both = self.refused(base)
        self.assertNotIn("<place>", errors, both)
        lines = [line for line in lines_for(shell, errors) if line != self.COPY]
        self.assertEqual(1, in_one_line(errors).count("No line is printed for kb/it's $5, because that name has "
                                                      "signs that no quotes carry unchanged through Git Bash and "
                                                      "PowerShell alike. Call "
                                                      "`git --literal-pathspecs reset <id>` and then"), both)
        first = lines.index("git merge-tree --write-tree HEAD MERGE_HEAD")
        away, lists, after = lines[:len(self.PLACES)], lines[len(self.PLACES):first], lines[first + 1:-1]
        self.assertEqual((len(self.PLACES), 2 * len(self.PLACES)), (len(lists), len(after)), both)
        ended, said = self.in_a_shell(shell, base, away + lists)
        self.assertEqual([0] * len(ended), ended, said)
        self.assertEqual([], [place for place in self.PLACES if os.path.lexists(str(base / place))])
        self.assertEqual(len(self.PLACES), said.count("foreign.md"), said)
        self.assertEqual(FOREIGN.encode("utf-8"), behind.read_bytes())
        tree = self.try_git(base, *shlex.split(lines[first])[1:])[1].splitlines()[0]
        ended, said = self.in_a_shell(shell, base, [line.replace("<id>", tree) for line in after])
        self.assertEqual([0] * len(ended), ended, said)
        self.assertEqual(neighbour, (base / "kb" / "a1b" / "own.md").read_bytes())
        status, _, _, both = self.check(base)
        self.assertEqual(0, status, both)
        ended, said = self.in_a_shell(shell, base, lines[-1:])
        self.assertEqual([0], ended, said)
        for name, was in texts.items():
            merged = was.replace("One.", "This side.\n\nOne.") + "The other side.\n"
            self.assertEqual(merged, self.in_git(base, "HEAD:" + name))
        self.assertNotIn("foreign.md", self.git(base, "ls-tree", "-r", "--name-only", "HEAD"))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_of_a_merge_acts_on_each_name_in_git_bash(self):
        self.the_way_out_acts_on_each_name("bash")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_of_a_merge_acts_on_each_name_in_powershell(self):
        self.the_way_out_acts_on_each_name("PowerShell")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_text_that_is_staged_and_nowhere_else_can_be_kept_in_the_way_out_of_a_merge(self):
        """The conflict in the own file was resolved and staged; then the folder was deleted, and the link has its place.
        A picture and a name with an accent are staged there too, which the message does not name."""
        base = self.stopped("knowledge-base", "merge", this=HERE + OF_THIS_SIDE, other=HERE + OF_THE_OTHER)
        staged = {"kb/joined/own.md": HERE + OF_THIS_SIDE + OF_THE_OTHER, "kb/joined/picture.png": "made up\n",
                  "kb/joined/bl\u00e5.txt": "one more\n"}
        for name, content in staged.items():
            self.write(base / name, content)
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", ".")
        shutil.rmtree(str(base / "kb" / "joined"))
        self.linked(base)
        self.git(base, "add", "kb/joined/extra.md")
        errors, both = self.refused(base)
        self.assertIn("in what is staged now, and the staged text goes", in_one_line(errors), both)
        self.away(base)
        listing, copy = lines_of_git(errors)[:2]
        self.assertEqual((self.LIST + '"kb/joined"', self.COPY), (listing, copy), both)
        named = self.git(base, *shlex.split(listing)[1:]).splitlines()
        self.assertEqual(sorted([*staged, "kb/joined/extra.md"]), sorted(named))
        for number, (name, content) in enumerate(staged.items()):
            printed = self.git(base, *shlex.split(copy.replace("<file>", name))[1:])
            kept = (base / printed.split("\t")[0]).replace(self.folder / ("kept-%d" % number))
            kept = self.folder / ("kept-%d" % number)
            self.assertEqual(content.encode("utf-8"), kept.read_bytes())
        self.follow(base, errors, both, "merge")
        self.assertIn("<<<<<<<", self.in_git(base, ":kb/joined/own.md"))
        for number, name in enumerate(staged):
            (self.folder / ("kept-%d" % number)).replace(base / name)
            self.git(base, "add", name)
        self.ended(base, errors)
        self.assertEqual(list(staged.values()), [self.in_git(base, "HEAD:" + name) for name in staged])

    def the_verbs(self, *verbs):
        """The variable that has git's list of a rebase edited: the first commits get these words."""
        script = self.write(self.folder / "verbs.py", "import sys\nwith open(sys.argv[1], encoding='utf-8') as file:\n"
                            "    lines = file.read().split('\\n')\nfor number, verb in enumerate(%r):\n"
                            "    lines[number] = verb + ' ' + lines[number].split(' ', 1)[1]\n"
                            "with open(sys.argv[1], 'w', encoding='utf-8', newline='\\n') as file:\n"
                            "    file.write('\\n'.join(lines))\n" % (verbs,))
        return {"GIT_SEQUENCE_EDITOR": '"%s" "%s"' % (Path(sys.executable).as_posix(), script.as_posix())}

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_where_a_rebase_stopped_to_edit_the_way_out_is_that_of_an_ordinary_commit(self):
        """The commit is made then, and the user has taken a claim out of it. The lines of a rebase would bring the
        claim back. The commit is one that git had to make anew, since its parent has changed."""
        base = self.repository("knowledge-base")
        own = base / "kb" / "joined" / "own.md"
        self.git(base, "switch", "-q", "-c", "other")
        self.write(own, HERE + OF_THIS_SIDE + MIDDLE)
        self.write(base / "kept.txt", "so that the commit does not become empty\n")
        self.commit_all(base)
        self.write(base / "note.txt", "other\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.write(base / "more.txt", "this\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "other")
        status, said = self.try_git(base, "rebase", "-i", "main", **self.the_verbs("edit", "pick"))
        self.assertEqual(0, status, said)
        self.assertEqual(HERE + OF_THIS_SIDE + MIDDLE, self.in_git(base, "HEAD:kb/joined/own.md"))
        self.write(own, HERE + MIDDLE)
        self.git(base, "commit", "-q", "-a", "--amend", "--no-edit")
        self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
        self.linked(base)
        self.write(base / "more.txt", "a second commit in the same stop\n")
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.assertNotIn("is being ended", in_one_line(errors), both)
        copy, reset = lines_of_git(errors)
        self.assertEqual((self.COPY, 'git --literal-pathspecs reset -- "kb/joined"'), (copy, reset), both)
        self.away(base)
        self.git(base, *shlex.split(reset)[1:])
        self.git(base, "checkout", "--", "kb/joined")
        status, _, _, both = self.check(base)
        self.assertEqual(0, status, both)
        self.git(base, "commit", "-q", "-m", "made up")
        status, said = self.try_git(base, "rebase", "--continue")
        self.assertEqual(0, status, said)
        self.assertEqual((HERE + MIDDLE, "other\n", "a second commit in the same stop\n"),
                         tuple(self.in_git(base, "HEAD:" + name) for name in ("kb/joined/own.md", "note.txt", "more.txt")))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_it_cannot_be_told_whether_the_stopped_commit_is_made(self):
        """After a conflict a plain `git reset` leaves the same signs as a commit of the user's own, whole or a part of
        it. Only the older kind of rebase can tell the first from the others: it keeps the id that HEAD had."""
        for how, act in ((how, act) for how in ("--merge", "--apply") for act in ("reset", "commit", "a part")):
            with self.subTest("%s, %s" % (how, act)):
                base = self.stopped(how[2:] + "-" + act.replace(" ", "-"), "rebase", how=(how,))
                self.write(base / "note.txt", "both, by hand\n")
                if act == "reset":
                    self.git(base, "reset", "-q")
                else:
                    self.git(base, "add", ".")
                    self.git(base, "commit", "-q", "-m", "made up", *(["note.txt"] if act == "a part" else []))
                self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
                self.linked(base)
                self.git(base, "add", ".")
                errors, both = self.refused(base)
                if (how, act) == ("--apply", "reset"):
                    self.assertNamesWhatIsEnded(errors, both, "rebase")
                    self.away(base)
                    self.follow(base, errors, both, "rebase")
                    self.ended(base, errors)
                    self.assertEqual(self.BOTH, self.in_git(base, "HEAD:kb/joined/own.md"))
                    continue
                self.assertEqual([], lines_of_git(errors), both)
                for wanted in ("a rebase has stopped, and it cannot be told whether the commit at which it stopped is made "
                               "already", "Do not reset, commit or abort yet", self.PART):
                    self.assertIn(wanted, in_one_line(errors), both)

    def refused_without_a_line(self, base, outside):
        """The commit is refused in a rebase of which it cannot be told whether the stopped commit is made. No line is
        printed, and neither git nor a file has changed."""
        message = base / ".git" / "MERGE_MSG"           # a clean squash leaves none

        def state():
            return (self.git(base, "rev-parse", "HEAD"), self.git(base, "ls-files", "-s"),
                    self.git(base, "status", "--porcelain"), message.read_bytes() if message.exists() else None,
                    {name: (outside / name).read_bytes() for name in names(outside)})
        before = state()
        errors, both = self.refused(base)
        self.assertEqual([], lines_of_git(errors), both)
        self.assertNotIn(" is being ended", in_one_line(errors), both)
        for wanted in ("a rebase has stopped, and it cannot be told whether the commit at which it stopped is made "
                       "already", "Do not reset, commit or abort yet", self.PART):
            self.assertIn(wanted, in_one_line(errors), both)
        self.assertEqual(before, state())

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_a_pick_after_the_own_commit_looks_like_the_conflict(self):
        """The user ended the conflict with a commit of their own, without the claim of either side, and called
        `git cherry-pick --no-commit` in the same stop. Git keeps a message again then, as at the conflict. The lines of
        a rebase would bring the claim of the stopped commit back and lose the picked one."""
        for name, message in (("another-message", "from a third branch"), ("the-same-message", "made up")):
            with self.subTest(name):
                base, beside = self.stopped(name, "rebase", how=("--merge",)), self.folder / (name + "-beside")
                self.write(base / "kb" / "joined" / "own.md", HERE + MIDDLE)
                self.write(base / "note.txt", "both, by hand\n")
                self.commit_all(base)
                self.assertFalse((base / ".git" / "MERGE_MSG").exists())
                self.git(base, "worktree", "add", "-q", "-b", "third", str(beside), "main~1")
                self.write(beside / "kb" / "joined" / "picked.md", THIRD)
                self.git(beside, "add", ".")
                self.git(beside, "commit", "-q", "-m", message)
                self.git(base, "cherry-pick", "--no-commit", "third")
                self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
                self.assertEqual(message, (base / ".git" / "MERGE_MSG").read_text(encoding="utf-8").strip())
                self.assertEqual(THIRD, self.in_git(base, ":kb/joined/picked.md"))
                outside, _aside = self.linked(base)
                self.git(base, "add", ".")
                self.refused_without_a_line(base, outside)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_the_message_of_the_stopped_commit_cannot_be_compared(self):
        """The message that a rebase keeps for itself tells an open conflict from a later pick, and so does the tree that git
        keeps of the merge it made last. Here that tree is gone, or the message is, or it has nothing in it, with which
        every text begins, or it cannot be read."""
        base = self.stopped("knowledge-base", "rebase", how=("--merge",))
        outside, _aside = self.linked(base)
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.assertNamesWhatIsEnded(errors, both, "rebase")
        tree = base / ".git" / "AUTO_MERGE"
        was = tree.read_bytes()
        with self.subTest("no tree of the last merge"):
            tree.unlink()
            self.refused_without_a_line(base, outside)
        tree.write_bytes(was)
        kept = base / ".git" / "rebase-merge" / "message"
        for state in ("gone", "empty", "a line end alone", "no file"):
            with self.subTest(state):
                if kept.exists():
                    kept.unlink()
                if state == "no file":
                    kept.mkdir()
                elif state != "gone":
                    self.write(kept, "" if state == "empty" else "\n")
                self.refused_without_a_line(base, outside)

    def two_stops(self, name, how="--merge"):
        """A rebase that has stopped at the first of two commits which conflict in note.txt. A third branch has a commit
        with the same message as every other here, which conflicts in the same file and adds kb/joined/picked.md. That of
        a fourth, `clean`, adds the same claim alone."""
        base = self.repository(name)
        self.git(base, "switch", "-q", "-c", "clean")
        self.write(base / "kb" / "joined" / "picked.md", THIRD)
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.git(base, "switch", "-q", "-c", "third")
        self.write(base / "kb" / "joined" / "picked.md", THIRD)
        self.write(base / "note.txt", "third\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "-c", "other", "main")
        self.write(base / "note.txt", "other\n")
        self.commit_all(base)
        self.write(base / "kb" / "joined" / "own.md", HERE + MIDDLE + OF_THE_OTHER)
        self.write(base / "note.txt", "other, two\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.write(base / "kb" / "joined" / "own.md", HERE + OF_THIS_SIDE + MIDDLE)
        self.write(base / "note.txt", "this\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "other")
        status, said = self.try_git(base, "rebase", how, "main")
        self.assertEqual(1, status, said)
        return base

    def settled_by_an_own_commit(self, base):
        self.write(base / "note.txt", "both, by hand\n")
        self.commit_all(base)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_a_pick_conflicts_as_the_stopped_commit_did(self):
        """The picked commit has the message of the stopped one and conflicts in the same file, so git keeps the same
        message as at the conflict of the rebase, down to the list of the files. The lines of a rebase would lose the
        picked claim. The user had ended the conflict with a commit of their own, at the first stop or at a second one,
        or had thrown it away."""
        for name in ("the-first-stop", "a-second-stop", "nothing-committed"):
            with self.subTest(name):
                base = self.two_stops(name)
                if name == "nothing-committed":
                    self.git(base, "reset", "-q", "--hard")
                else:
                    self.settled_by_an_own_commit(base)
                if name == "a-second-stop":
                    self.assertEqual(1, self.try_git(base, "rebase", "--continue")[0])
                    self.settled_by_an_own_commit(base)
                self.assertFalse((base / ".git" / "MERGE_MSG").exists())
                self.assertEqual(1, self.try_git(base, "cherry-pick", "--no-commit", "third")[0])
                self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
                kept = (base / ".git" / "rebase-merge" / "message").read_bytes()
                self.assertIn(b"note.txt", kept)
                self.assertEqual(kept, (base / ".git" / "MERGE_MSG").read_bytes())
                self.assertEqual(THIRD, self.in_git(base, ":kb/joined/picked.md"))
                self.write(base / "note.txt", "all three, by hand\n")
                outside, _aside = self.linked(base)
                self.git(base, "add", ".")
                self.refused_without_a_line(base, outside)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_no_lines_are_printed_where_a_pick_follows_a_hard_reset_in_the_older_kind_of_rebase(self):
        """HEAD is where the rebase stopped then, as at the open conflict, and the lines of a rebase would lose the picked
        claim. The tree that git keeps of the merge it made last is the pick's, at a later stop too, where that of the stop
        before can still be there."""
        clean = ("cherry-pick", "--no-commit", "clean")
        for name, words, ends in (("a-pick-in-conflict", ("cherry-pick", "--no-commit", "third"), 1),
                                  ("a-clean-pick", clean, 0), ("a-clean-squash", ("merge", "--squash", "clean"), 0),
                                  ("a-stash", ("stash", "pop"), 0), ("a-second-stop", clean, 0)):
            with self.subTest(name):
                base = self.two_stops(name, "--apply")
                if name == "a-second-stop":
                    self.write(base / "note.txt", "both, by hand\n")
                    self.git(base, "add", ".")
                    self.assertEqual(1, self.try_git(base, "rebase", "--continue")[0])
                    self.assertTrue((base / ".git" / "AUTO_MERGE").exists())
                elif name == "a-stash":
                    self.git(base, "reset", "-q", "--hard")
                    self.write(base / "kb" / "joined" / "picked.md", THIRD)
                    self.git(base, "add", ".")
                    self.git(base, "stash", "push", "-q")
                stopped_at = (base / ".git" / "rebase-apply" / "abort-safety").read_text(encoding="utf-8").strip()
                self.git(base, "reset", "-q", "--hard")
                status, said = self.try_git(base, *words)
                self.assertEqual(ends, status, said)
                self.assertEqual(stopped_at, self.git(base, "rev-parse", "HEAD").strip())
                self.assertEqual(THIRD, self.in_git(base, ":kb/joined/picked.md"))
                self.write(base / "note.txt", "all three, by hand\n")
                outside, _aside = self.linked(base)
                self.git(base, "add", ".")
                self.refused_without_a_line(base, outside)

    def the_command_called_once_more_brings_the_claim(self, what, how, command):
        """At the conflict another command has brought a claim into kb/joined, and the lines for `what` are printed. Followed
        to the letter they drop that claim, and the command, called once more at the end, brings it."""
        base, beside = self.stopped("knowledge-base", what, how=how), self.folder / "beside"
        self.git(base, "worktree", "add", "-q", "-b", "third", str(beside), "main~1")
        self.write(beside / "kb" / "joined" / "picked.md", THIRD)
        self.write(beside / "more.txt", "picked\n")
        self.git(beside, "add", ".")
        self.git(beside, "commit", "-q", "-m", "from a third branch")
        if what == "rebase":
            self.git(base, "reset", "-q", "--hard")
        else:
            self.write(base / "note.txt", "both, by hand\n")
            self.git(base, "add", ".")
        self.git(base, *command)
        self.assertEqual(THIRD, self.in_git(base, ":kb/joined/picked.md"))
        self.write(base / "note.txt", "both, by hand\n")
        self.linked(base)
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.assertNamesWhatIsEnded(errors, both, what)
        for words in ("What any other command has brought there goes too. If it was git merge --squash, a --no-commit or "
                      "git stash pop, call it once more when the %s has ended, and not before" % what,
                      "git stash apply with the id that git printed when it dropped the stash",
                      "Do not call git checkout <branch> -- <file> again: it writes the whole file over what came into it "
                      "since, and git restore --source=<branch> --staged --worktree -- <file> writes it over in the same "
                      "way. Once the %s has ended, take what you want of it by hand, from git show "
                      '"<branch>:./<file>"' % what, "Call every line in PowerShell, in Git Bash or in a shell of macOS or "
                                                    "Linux, not in cmd:",
                      "names a file whose text is now nowhere", "put it back by hand"):
            self.assertIn(words, in_one_line(errors), both)
        self.away(base)
        self.follow(base, errors, both, what)
        self.ended(base, errors)
        self.assertEqual((None, "picked\n"), (self.in_git(base, "HEAD:kb/joined/picked.md"),
                                              self.in_git(base, "HEAD:more.txt")))
        self.git(base, *command)
        self.git(base, "commit", "-q", "-m", "called once more")
        self.assertEqual((self.BOTH, SECOND, THIRD, None, "both, by hand\n", "picked\n"), tuple(
            self.in_git(base, "HEAD:" + name) for name in ("kb/joined/own.md", "kb/joined/second.md", "kb/joined/picked.md",
                                                           "kb/joined/extra.md", "note.txt", "more.txt")))
        self.assertNotIn("somewhere else", self.git(base, "log", "-p", "--format="))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_pick_by_a_strategy_of_its_own_in_the_older_kind_of_rebase_comes_back_when_it_is_called_once_more(self):
        """Git keeps no tree of such a merge, so after a `git reset --hard` the lines of a rebase are printed."""
        self.the_command_called_once_more_brings_the_claim(
            "rebase", ("--apply",), ("cherry-pick", "--no-commit", "--strategy=resolve", "third"))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_pick_on_a_merge_that_is_settled_comes_back_when_it_is_called_once_more(self):
        self.the_command_called_once_more_brings_the_claim("merge", (), ("cherry-pick", "--no-commit", "third"))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_line_that_calls_the_check_starts_the_python_that_runs_this_check(self):
        """As it is printed, in both shells. No folder of PATH has a `python`, and that of the interpreter has a blank in its
        name."""
        home = self.folder / "made up"
        status, output, errors = self.start(self.folder, sys.executable, "-m", "venv", "--without-pip", home)
        self.assertEqual(0, status, output + errors)
        base = self.stopped("knowledge-base", "rebase")
        self.linked(base)
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", ".")
        status, _, errors = self.start(base, home / "Scripts" / "python.exe", "-E", "-B", self.tools / "kb_lint.py", "check",
                                       "--changed", "--hook")
        self.assertEqual(1, status, errors)
        self.away(base)
        self.follow(base, errors, errors, "rebase")
        path = os.pathsep.join(one for one in os.environ["PATH"].split(os.pathsep) if one and not any(
            os.path.lexists(os.path.join(one, name)) for name in ("python.exe", "python3.exe", "py.exe", "python")))
        for shell in ("bash", "PowerShell"):
            with self.subTest(shell):
                call, = calls_of_the_check(errors)[shell]
                ended, said = self.in_a_shell(shell, base, [call], PATH=path)
                self.assertEqual([0], ended, call + "\n" + said)
                self.assertIn("OK: ", said)
                self.assertIn((home / "Scripts" / "python.exe").as_posix(), call)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_an_open_conflict_at_a_second_stop_of_the_older_kind_of_rebase_gets_its_lines(self):
        base = self.two_stops("knowledge-base", "--apply")
        self.write(base / "note.txt", "both, by hand\n")
        self.git(base, "add", ".")
        self.assertEqual(1, self.try_git(base, "rebase", "--continue")[0])
        self.assertTrue((base / ".git" / "rebase-apply").is_dir())
        self.write(base / "note.txt", "both once more, by hand\n")
        self.linked(base)
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.assertNamesWhatIsEnded(errors, both, "rebase")
        self.away(base)
        self.follow(base, errors, both, "rebase")
        self.ended(base, errors)
        self.assertEqual((self.BOTH, "both once more, by hand\n"),
                         (self.in_git(base, "HEAD:kb/joined/own.md"), self.in_git(base, "HEAD:note.txt")))

    IN_THE_WAY = ("because a file that git does not know lies in the way, and not at a conflict, %s from git "
                  "merge-tree on do not fit. Then do not end or undo anything before the link is away, and go by the point "
                  "of the plugin's README that begins \"A rebase that stopped because a file that git does not know lies in "
                  "the way\".")

    def at_a_stop(self, how, stop, cause):
        """A rebase that has stopped at its first or its second commit, at a conflict or because plan.txt, which git does not
        know, lies in the way. A first stop before the second is at a conflict. That commit has a claim in kb/joined too.
        The rebase is begun on main, since git takes plan.txt away where it goes from `other`."""
        base = self.repository("-".join((how[2:], stop, cause)))
        self.git(base, "switch", "-q", "-c", "other")
        if stop == "second":
            self.write(base / "note.txt", "other\n")
            self.commit_all(base)
        self.write(base / "kb" / "joined" / "own.md", HERE + MIDDLE + OF_THE_OTHER)
        self.write(base / ("note.txt" if cause == "conflict" else "plan.txt"), "other, the last\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.write(base / "kb" / "joined" / "own.md", HERE + OF_THIS_SIDE + MIDDLE)
        self.write(base / "note.txt", "this\n")
        self.commit_all(base)
        if cause == "file":
            self.write(base / "plan.txt", "git does not know it\n")
        status, said = self.rebased(base, how, stop)
        self.assertEqual(1, status, said)
        self.git(base, "rev-parse", "--verify", "REBASE_HEAD")
        return base

    def rebased(self, base, how, stop):
        """The rebase from its beginning up to its end, or to this stop. The first of two is settled by hand."""
        status, said = self.try_git(base, "rebase", how, "main", "other")
        if stop == "second":
            self.assertEqual(1, status, said)
            self.write(base / "note.txt", "both, by hand\n")
            self.git(base, "add", "note.txt")
            status, said = self.try_git(base, "rebase", "--continue")
        return status, said

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_file_in_the_way_of_the_older_kind_of_rebase_is_told_from_a_conflict(self):
        """That kind does not take up the stopped commit again, so the lines from merge-tree on would leave it out or make
        a part of it. At a conflict they are right, and are followed. At a file in the way the point of the README is. At a
        second stop the message prints no lines, and those it speaks of are the README's."""
        for stop, cause in (("first", "conflict"), ("second", "conflict"), ("first", "file"), ("second", "file")):
            with self.subTest("%s stop, %s" % (stop, cause)):
                base = self.at_a_stop("--apply", stop, cause)
                self.linked(base)
                if cause == "conflict":
                    self.write(base / "note.txt", "both, by hand\n")
                    self.git(base, "add", "note.txt")
                self.git(base, "add", "kb")
                errors, both = self.refused(base)
                if cause == "conflict":
                    self.assertNamesWhatIsEnded(errors, both, "rebase")
                    self.away(base)
                    self.follow(base, errors, both, "rebase")
                    self.ended(base, errors)
                    self.assertEqual(self.BOTH, self.in_git(base, "HEAD:kb/joined/own.md"))
                    continue
                whose = "the README's lines" if "No lines are printed here" in in_one_line(errors) else "the lines"
                self.assertEqual("the lines" if stop == "first" else "the README's lines", whose, both)
                self.assertIn(self.IN_THE_WAY % whose, in_one_line(errors), both)
                self.assertNotIn("--abort", in_one_line(errors).replace("do not reset, commit or call --abort yet", ""), both)
                self.away(base)
                for command in ("reset", "checkout"):
                    self.git(base, "--literal-pathspecs", command, "--", "kb/joined")
                (base / "plan.txt").replace(self.folder / "plan.txt")
                self.git(base, "rebase", "--abort")
                status, said = self.rebased(base, "--apply", stop)
                self.assertEqual(0, status, said)
                self.assertEqual((self.BOTH, "other, the last\n"), (self.in_git(base, "HEAD:kb/joined/own.md"),
                                                                    self.in_git(base, "HEAD:plan.txt")))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_newer_kind_of_rebase_gets_no_word_of_a_file_in_the_way(self):
        """It takes the stopped commit up again."""
        for stop, cause in (("first", "conflict"), ("second", "conflict"), ("first", "file"), ("second", "file")):
            with self.subTest("%s stop, %s" % (stop, cause)):
                base = self.at_a_stop("--merge", stop, cause)
                self.linked(base)
                self.git(base, "add", "kb")
                errors, both = self.refused(base)
                self.assertNotIn("lies in the way", in_one_line(errors), both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_an_open_conflict_gets_its_lines_whatever_the_rebase_did_before_it(self):
        """The last commit is not always one that the rebase made by itself: the user commits at an earlier stop, a line
        `exec` does, or git leaves out the first commits since they lie there already. A squash has files of its own."""
        def in_the_list(*verbs):
            base = self.repository("-".join(re.findall("[A-Za-z]+", " ".join(verbs))))
            for own, note in ((HERE + OF_THIS_SIDE + MIDDLE, "first\n"), (None, "second\n"), (self.BOTH, "third\n")):
                if own:
                    self.write(base / "kb" / "joined" / "own.md", own)
                self.write(base / "note.txt", note)
                self.commit_all(base)
            status, said = self.try_git(base, "rebase", "-i", "HEAD~3", **self.the_verbs(*verbs))
            if verbs[1].startswith("exec false") or verbs[0] == "edit":
                self.write(base / "more.txt", "an own commit at an earlier stop\n")
                self.commit_all(base)
                status, said = self.try_git(base, "rebase", "--continue")
            self.assertEqual(1, status, said)
            return base

        def after_an_own_commit():
            base = self.two_stops("after-an-own-commit")
            self.settled_by_an_own_commit(base)
            self.assertEqual(1, self.try_git(base, "rebase", "--continue")[0])
            return base

        # behind the word of a list stand the id and the message of the commit, which `#` hides from the shell
        for start in (after_an_own_commit, *(functools.partial(in_the_list, *verbs) for verbs in (
                ("pick", "drop", "pick"), ("edit", "drop", "pick"), ("pick", "exec false #", "pick"),
                ("pick", "exec git commit --amend -q -m amended #", "pick"), ("pick", "drop", "fixup"),
                ("pick", "drop", "fixup -C")))):
            with self.subTest(getattr(start, "args", "after an own commit")):
                base = start()
                self.write(base / "note.txt", "both, by hand\n")
                self.linked(base)
                self.git(base, "add", ".")
                errors, both = self.refused(base)
                self.assertNamesWhatIsEnded(errors, both, "rebase")
                self.away(base)
                self.follow(base, errors, both, "rebase")
                self.ended(base, errors)
                self.assertEqual((self.BOTH, "both, by hand\n"), (self.in_git(base, "HEAD:kb/joined/own.md"),
                                                                  self.in_git(base, "HEAD:note.txt")))

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_an_open_conflict_of_a_rebase_with_an_option_gets_its_lines(self):
        """With `-X ours` git settles by itself what is a conflict without it. A file that one side deleted is in conflict
        with it too."""
        base = self.repository("knowledge-base")
        self.git(base, "switch", "-q", "-c", "other")
        self.write(base / "kb" / "joined" / "own.md", HERE + OF_THE_OTHER)
        self.write(base / "note.txt", "other\n")
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.write(base / "kb" / "joined" / "own.md", HERE + OF_THIS_SIDE)
        (base / "note.txt").unlink()
        self.commit_all(base)
        self.git(base, "switch", "-q", "other")
        status, said = self.try_git(base, "rebase", "-X", "ours", "main")
        self.assertEqual(1, status, said)
        self.assertEqual("UD note.txt\n", self.git(base, "status", "--porcelain").replace("DU", "UD"))
        self.linked(base)
        self.git(base, "add", ".")
        errors, both = self.refused(base)
        self.assertNamesWhatIsEnded(errors, both, "rebase")
        self.assertIn("git merge-tree --write-tree " + self.PICKED["rebase"], lines_of_git(errors), both)

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_conflict_of_the_older_kind_of_rebase_and_one_of_a_squash_get_the_lines_of_a_rebase(self):
        """Neither looks like the usual conflict: the first keeps no message of the commit to come, and the second has
        the sign of a stop to edit."""
        for name in ("apply", "squash"):
            with self.subTest(name):
                if name == "apply":
                    base = self.stopped(name, "rebase", how=("--apply",))
                else:
                    base = self.repository(name)
                    for own, note in ((HERE + OF_THIS_SIDE + MIDDLE, "first\n"), (None, "second\n"), (self.BOTH, "third\n")):
                        if own:
                            self.write(base / "kb" / "joined" / "own.md", own)
                        self.write(base / "note.txt", note)
                        self.commit_all(base)
                    status, said = self.try_git(base, "rebase", "-i", "HEAD~3", **self.the_verbs("pick", "drop", "squash"))
                    self.assertEqual(1, status, said)
                    self.assertTrue((base / ".git" / "rebase-merge" / "amend").exists())
                self.linked(base)
                self.write(base / "note.txt", "both, by hand\n")
                self.git(base, "add", ".")
                errors, both = self.refused(base)
                self.assertIn("a rebase is being ended", in_one_line(errors), both)
                self.assertIn("git merge-tree --write-tree " + self.PICKED["rebase"], lines_of_git(errors), both)
                self.away(base)
                tree = self.try_git(base, "merge-tree", "--write-tree", *self.PICKED["rebase"].split())[1].splitlines()[0]
                for line in lines_of_git(errors):
                    if "reset <id>" in line or " checkout -- " in line:
                        self.git(base, *shlex.split(line.replace("<id>", tree))[1:])
                self.assertEqual(0, self.check(base)[0])
                self.assertEqual(0, self.try_git(base, "rebase", "--continue")[0])
                self.assertEqual((self.BOTH, SECOND), (self.in_git(base, "HEAD:kb/joined/own.md"),
                                                       self.in_git(base, "HEAD:kb/joined/second.md")))

    def test_without_a_link_on_the_path_the_lines_are_for_the_file(self):
        base = self.repository("knowledge-base")
        self.write(base / "kb" / "second.md", THIRD)
        self.git(base, "add", "kb/second.md")
        for merging in (False, True):
            with self.subTest("in a merge" if merging else "nothing is being ended"):
                if merging:
                    self.write(base / ".git" / "MERGE_HEAD", self.git(base, "rev-parse", "HEAD"))
                status, output, errors = self.python(base, "-c", CHECK_WITHOUT_AN_ANSWER, self.tools)
                self.assertEqual(1, status, output + errors)
                self.assertIn("could not be found out", errors)
                self.assertIn('git --literal-pathspecs reset %s-- "kb/second.md"' % ("<id> " if merging else ""),
                              lines_of_git(errors), errors)
                self.assertNotIn("Take the link itself away", in_one_line(errors))
                if merging:
                    self.assertIn("writes the place anew, in git and on the disk", in_one_line(errors))

    def test_an_own_file_can_take_the_place_of_a_link_that_a_merge_brings(self):
        """The other side holds kb/own-link.md as a link, and this repository is one that writes links as ordinary
        files, as Git for Windows does. A plain `git add` would keep the entry a link, with the claims as its text."""
        base = self.repository("knowledge-base")
        self.git(base, "config", "core.symlinks", "false")
        self.git(base, "switch", "-q", "-c", "other")
        blob = self.start(self.write(self.folder / "text", "../../somewhere-else/foreign.md").parent, "git", "-C", base,
                          "hash-object", "-w", self.folder / "text")[1].strip()
        self.git(base, "update-index", "--add", "--cacheinfo", "120000,%s,kb/own-link.md" % blob)
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "switch", "-q", "-f", "main")
        self.write(base / "note.txt", "this\n")
        self.commit_all(base)
        self.git(base, "merge", "-q", "--no-commit", "--no-ff", "other")
        for command in ("check", "fix"):
            with self.subTest(command):
                status, output, errors = self.tool(base, "kb_lint.py", command, "--changed", "--hook")
                self.assertEqual(1, status, output + errors)
                self.assertIn("Git holds a link under this name. To have your own file there instead:", output, errors)
                self.assertNotIn("missing frontmatter", output + errors)
        out, back = lines_of_git(output)
        self.git(base, *shlex.split(out)[1:])
        self.write(base / "kb" / "own-link.md", THIRD)
        self.git(base, *shlex.split(back)[1:])
        status, _, _, both = self.check(base)
        self.assertEqual(0, status, both)
        self.git(base, "commit", "-q", "--no-edit")
        self.assertEqual("100644", self.git(base, "ls-tree", "HEAD", "kb/own-link.md").split()[0])
        self.assertEqual(THIRD, self.in_git(base, "HEAD:kb/own-link.md"))

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_link_to_a_single_file_that_the_other_side_holds_can_give_way_to_an_own_file(self):
        """The lines bring the link back, since the other side holds it, and the message says how to choose the file."""
        base = self.repository("knowledge-base")
        foreign = self.write(self.folder / "somewhere-else" / "foreign.md", FOREIGN)
        link = base / "kb" / "linked.md"
        self.git(base, "switch", "-q", "-c", "other")
        os.symlink(foreign, link)
        self.commit_all(base)
        self.git(base, "switch", "-q", "main")
        self.write(base / "note.txt", "this\n")
        self.commit_all(base)
        self.git(base, "merge", "-q", "--no-commit", "--no-ff", "other")
        errors, both = self.refused(base)
        self.assertNamesWhatIsEnded(errors, both, "merge")
        self.assertIn("one of the two sides holds it", in_one_line(errors), both)
        out, back = ('git --literal-pathspecs rm --cached -f -- "kb/linked.md"',
                     'git --literal-pathspecs add -- "kb/linked.md"')
        link.unlink()
        self.follow(base, errors, both, "merge", out, back)
        self.assertTrue(link.is_symlink())
        self.git(base, *shlex.split(out)[1:])
        link.unlink()
        self.write(link, THIRD)
        self.git(base, *shlex.split(back)[1:])
        self.ended(base, errors)
        self.assertEqual("100644", self.git(base, "ls-tree", "HEAD", "kb/linked.md").split()[0])
        self.assertEqual(FOREIGN.encode("utf-8"), foreign.read_bytes())


class TheSettingsFolder(InAFolderOfItsOwn):
    """Where the tool looks for the user's settings, and what it does when it cannot tell."""

    def assertStopsInOneLine(self, status, outcome, *words):
        got, output, errors = outcome
        self.assertEqual(status, got, output + errors)
        self.assertEqual(1, len(errors.splitlines()), errors)
        for word in words:
            self.assertIn(word, errors)
        self.assertNotIn("Traceback", output + errors)

    @only_on("win32", "on Windows the answer of one of the two calls can be moved through USERPROFILE")
    def test_a_settings_folder_that_cannot_be_found_stops_the_tool_in_one_line(self):
        moved = self.folder / "moved-profile"
        moved.mkdir()
        self.assertStopsInOneLine(2, self.tool(self.folder, "kb_capture.py", "--help", USERPROFILE=str(moved)),
                                  "the settings folder of aor-kb could not be found", "the tool stops")

    def where(self, how="", *places):
        return self.python(self.folder, "-c", SETTINGS_FOLDER, self.tools, self.folder, how, *places)

    def test_on_a_system_it_does_not_know_the_tool_stops_with_a_status_of_its_own(self):
        self.assertStopsInOneLine(4, self.where("another system"), "sunos5", "cannot run")

    @only_on(("darwin", "linux"), "on Windows the settings folder is asked of Windows, and no list of accounts is read")
    def test_no_variable_moves_the_settings_folder_which_is_under_the_home_folder_the_system_names(self):
        import pwd
        home = Path(pwd.getpwuid(os.getuid()).pw_dir)
        below = {"darwin": ("Library", "Application Support"), "linux": (".local", "share")}[this_system()]
        decoy = self.folder / "decoy"
        decoy.mkdir()
        status, output, errors = self.where(decoy)
        self.assertEqual((0, [str(home.joinpath(*below, "aor-kb"))]), (status, output.splitlines()), output + errors)

    @only_on(("darwin", "linux"), "on Windows the settings folder is asked of Windows, and no list of accounts is read")
    def test_without_an_entry_in_the_list_of_accounts_the_tool_stops_and_does_not_fall_back_on_HOME(self):
        exists = self.folder / "a-home-that-exists"
        exists.mkdir()
        for name, places in (("HOME as it is", []), ("HOME names a folder that exists", [exists])):
            with self.subTest(name):
                self.assertStopsInOneLine(2, self.where("no entry in the list of accounts", *places),
                                          "the settings folder of aor-kb could not be found", "list of accounts")

    def test_a_home_folder_that_is_empty_or_no_full_path_stops_the_tool(self):
        """Taken as it stands, such an entry would put the settings folder under the folder the tool was
        started in. On Windows the list of accounts and the system's name are played, so that this runs there."""
        for home in ("", "relative/home"):
            with self.subTest(home):
                self.assertStopsInOneLine(2, self.where("an entry that names", home),
                                          "the settings folder of aor-kb could not be found", "no full path")


class WhenAFolderIsRegistered(InAFolderOfItsOwn):
    """A link is not registered in the place of the folder it leads to. Every refusal is known by its own
    words: exit status 2 alone is also what a call without --operator-confirm gets."""

    REFUSED = "is a junction/symlink"

    def written(self, name):
        return (self.folder / "settings" / SETTINGS[name]).exists()

    def test_a_link_is_refused_as_a_work_folder(self):
        target = self.folder / "target"
        target.mkdir()
        link = self.link(self.folder / "link", target)
        status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", link,
                                           "--operator-confirm")
        self.assertEqual(2, status, output + errors)
        self.assertIn(self.REFUSED, errors)
        self.assertFalse(self.written("KB_WORKPATHS"), "a list of work folders was written")

    @only_on("win32", "elsewhere the system hands a started tool the real folder and never the link")
    def test_a_folder_entered_through_a_junction_cannot_be_registered(self):
        target = self.folder / "target"
        target.mkdir()
        link = self.link(self.folder / "link", target)
        status, output, errors = self.tool(link, "kb_capture.py", "register-workspace", "--choice", "work",
                                           "--operator-confirm")
        self.assertEqual(2, status, output + errors)
        self.assertIn(self.REFUSED, errors)
        self.assertFalse(self.written("KB_WORKSPACES"), "a registry was written")

    @only_on(("darwin", "linux"), "on Windows a tool started in a junction is refused")
    def test_a_folder_entered_through_a_link_is_registered_as_the_real_folder(self):
        target = self.folder / "target"
        target.mkdir()
        link = self.link(self.folder / "link", target)
        status, output, errors = self.tool(link, "kb_capture.py", "register-workspace", "--choice", "work",
                                           "--operator-confirm", "--ts", "2020-01-01")
        self.assertEqual(0, status, output + errors)
        registry = (self.folder / "settings" / SETTINGS["KB_WORKSPACES"]).read_bytes().decode("utf-8")
        self.assertEqual([{"path": str(target), "choice": "work", "ts": "2020-01-01"}],
                         [json.loads(line) for line in registry.splitlines()])

    def roots(self, work, personal):
        self.setting("KB_MANIFEST", "".join(
            '%s:\n  root: "%s"\n  remote_owner: made-up\n  identity: made.up@example.invalid\n' % (name, root)
            for name, root in (("work", work), ("personal", personal))))

    def assertTooBroad(self, instance, outcome):
        status, output, errors = outcome
        self.assertEqual(2, status, output + errors)
        self.assertIn("contains the '%s' KB root" % instance, errors)
        self.assertIn("too broad", errors)
        self.assertFalse(self.written("KB_WORKPATHS"), "a list of work folders was written")

    @only_on(("darwin", "linux"), "on Windows the template's root is a full path, to a folder elsewhere")
    def test_a_work_folder_is_registered_from_itself_beside_the_roots_of_the_template(self):
        self.setting("KB_MANIFEST", (ROOT / "plugins" / "aor-kb" / "instances.yml.example").read_bytes().decode("utf-8"))
        folder = self.folder / "office"
        folder.mkdir()
        status, output, errors = self.tool(folder, "kb_capture.py", "register-work-path", "--path", ".",
                                           "--operator-confirm")
        self.assertEqual(0, status, output + errors)
        self.assertEqual([str(folder)], (self.folder / "settings" / SETTINGS["KB_WORKPATHS"])
                         .read_bytes().decode("utf-8").splitlines())

    @only_on("win32", "it plays on Windows what the test above asks of the other systems")
    def test_a_root_that_is_no_full_path_is_left_out_by_the_rules_off_windows(self):
        folder = self.folder / "office"
        (folder / "made-up").mkdir(parents=True)    # Python 3.9 leaves the name of a folder that is not there relative
        self.roots("made-up", (self.folder / "personal").as_posix())
        status, output, errors = self.python(folder, "-c", REGISTER_A_WORK_FOLDER, self.tools, self.folder,
                                             "the rules off Windows", ".")
        self.assertEqual(0, status, output + errors)
        self.assertTrue(self.written("KB_WORKPATHS"), "no list of work folders was written")

    def test_a_folder_that_holds_a_knowledge_base_is_refused_also_beside_a_root_that_is_no_full_path(self):
        """Started outside the folder: from inside, the root that is no full path could bring the refusal."""
        folder = self.folder / "office"
        (folder / "personal").mkdir(parents=True)
        self.roots("made-up", (folder / "personal").as_posix())
        self.assertTooBroad("personal", self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder,
                                                  "--operator-confirm"))

    @only_on("win32", "elsewhere such a root names no folder, and is left out")
    def test_on_windows_a_root_that_is_no_full_path_is_compared_under_the_current_folder(self):
        folder = self.folder / "office"
        (folder / "made-up").mkdir(parents=True)    # Python 3.9 leaves the name of a folder that is not there relative
        self.roots("made-up", (self.folder / "personal").as_posix())
        self.assertTooBroad("work", self.tool(folder, "kb_capture.py", "register-work-path", "--path", ".",
                                              "--operator-confirm"))


# Registers the current folder, declares a folder a work folder, or asks whether a note may be saved from the
# current one, all in this process, so that a disk of another kind can be played. "A disk that ignores capitals"
# is played on Windows, where the disk does ignore them: what is made up is only that a path keeps the spelling it
# was given and that two paths are compared with their capitals, as Python does on a Mac. "A disk without numbers"
# gives every folder the number 0, by which os.path.samefile, which compares numbers, takes any two folders for one.
REGISTRY = IMPORT_BOUNDARY + """
import kb_capture
if how == "a disk that ignores capitals":
    class Spelled(type(Path())):
        def resolve(self, strict=False):
            return type(self)(os.path.abspath(str(self)))
        def __eq__(self, other):
            return str(self) == str(other)
        def __hash__(self):
            return hash(str(self))
        def is_relative_to(self, other):
            return str(self) == str(other) or str(self).startswith(str(other) + os.sep)
    kb_boundary.Path = kb_capture.Path = Spelled
elif how == "a disk without numbers":
    os_stat = os.stat
    class WithoutANumber:
        st_ino = 0
        def __init__(self, real):
            self.real = real
        def __getattr__(self, name):
            return getattr(self.real, name)
    os.stat = lambda *args, **named: WithoutANumber(os_stat(*args, **named))
    os.path.samefile = lambda one, other: True
if places[0] == "register":
    sys.argv = ["kb_capture.py", "register-workspace", "--choice", places[1], "--operator-confirm"]
    sys.exit(kb_capture.main())
if places[0] == "declare":
    sys.argv = ["kb_capture.py", "register-work-path", "--path", places[1], "--operator-confirm"]
    sys.exit(kb_capture.main())
kb_boundary.enforce_workspace_policy(places[1], kb_boundary.Path.cwd(), confirm_personal=places[2] == "confirmed")
print("allowed")
"""


class TheRegistryOfWorkspaces(InAFolderOfItsOwn):
    """Which registered folder a folder belongs to, and which may stand in the registry side by side, asked by
    name and by the folder on the disk. In the tests that call renamed, proj is renamed to Proj once
    proj/Client is there: one folder, whose registered name differs from the one on the disk in capitals
    only."""

    IGNORES_CAPITALS = ("it needs a disk that takes two spellings of a name as one folder, as a Mac's commonly does "
                        "and Windows' does; on Linux these are commonly two folders")
    HOW = "a disk that ignores capitals" if sys.platform == "win32" else ""     # on a Mac nothing is played

    def register(self, folder, choice, how=""):
        folder.mkdir(parents=True, exist_ok=True)
        return self.python(folder, "-c", REGISTRY, self.tools, self.folder, how, "register", choice)

    def save(self, folder, instance, confirmed="", how=""):
        return self.python(folder, "-c", REGISTRY, self.tools, self.folder, how, "save", instance, confirmed,
                           KB_OVERRIDE_ACK="1")

    def assertGoesThrough(self, outcome, *words):
        status, output, errors = outcome
        self.assertEqual(0, status, output + errors)
        for word in words:
            self.assertIn(word, output)

    def assertRefused(self, outcome, words):
        status, output, errors = outcome
        self.assertEqual(2, status, output + errors)
        self.assertIn(words, errors)
        self.assertNotIn("Traceback", errors)

    def registry(self, *records):
        lines = [json.dumps({"path": str(folder), "choice": choice, "ts": "2020-01-01"}) for folder, choice in records]
        self.setting("KB_WORKSPACES", "".join(line + "\n" for line in lines))

    def registry_file(self):
        return self.folder / "settings" / SETTINGS["KB_WORKSPACES"]

    def in_the_registry(self, folder):
        """The folder as the tool writes it into the registry, where a search for it finds it."""
        written = json.dumps(str(folder))
        self.assertNotEqual(str(folder), written)
        return written

    def renamed(self):
        """Rename proj, which holds Client, to Proj. Returns Client by the name it now has on the disk."""
        old, new = self.folder / "proj", self.folder / "Proj"
        old.rename(new)
        self.assertIn("Proj", [path.name for path in self.folder.iterdir()])
        self.assertTrue((old / "Client").is_dir(), "this disk tells capitals apart, so the test cannot show "
                                                   "what it is for")
        return new / "Client"

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_folder_above_a_registered_one_in_other_capitals_cannot_be_registered(self):
        self.assertGoesThrough(self.register(self.folder / "proj" / "Client", "work", self.HOW))
        above = self.renamed().parent
        self.assertRefused(self.register(above, "personal", self.HOW), "overlaps the registered workspace")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_registry_that_holds_a_folder_and_one_above_it_in_other_capitals_lets_no_personal_save_through(self):
        client = self.folder / "proj" / "Client"
        client.mkdir(parents=True)
        here = self.renamed()
        self.git(here, "init", "-q")
        self.git(here, "config", "user.email", "made.up@example.invalid")      # so that nobody would be asked
        records = [(client, "work"), (here.parent, "personal")]
        for order in (records, records[::-1]):
            with self.subTest("%s first" % order[0][1]):
                self.registry(*order)
                self.assertRefused(self.save(here, "personal", how=self.HOW), "overlapping")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_personal_save_from_a_work_folder_in_other_capitals_is_refused_as_registered_work(self):
        self.assertGoesThrough(self.register(self.folder / "proj" / "Client", "work", self.HOW))
        self.assertRefused(self.save(self.renamed(), "personal", "confirmed", self.HOW), "is registered work")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_work_save_from_a_work_folder_in_other_capitals_goes_through(self):
        self.assertGoesThrough(self.register(self.folder / "proj" / "Client", "work", self.HOW))
        self.assertGoesThrough(self.save(self.renamed(), "work", how=self.HOW), "allowed")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_folder_registered_in_other_capitals_is_refused_with_the_way_out_which_works(self):
        client = self.folder / "proj" / "Client"
        self.assertGoesThrough(self.register(client, "work", self.HOW))
        self.assertGoesThrough(self.register(client, "personal", self.HOW))
        here = self.renamed()
        outcome = self.register(here, "both", self.HOW)
        for words in ("overlaps the registered workspace", str(client), str(self.registry_file()), "one folder",
                      "every line", self.in_the_registry(client)):
            self.assertRefused(outcome, words)
        self.setting("KB_WORKSPACES", "")       # every line named the old name
        self.assertGoesThrough(self.register(here, "both", self.HOW), "-> both")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_registry_that_holds_one_folder_under_two_names_stops_the_tool_with_the_way_out(self):
        client = self.folder / "proj" / "Client"
        client.mkdir(parents=True)
        here = self.renamed()
        self.registry((client, "work"), (here, "both"))
        outcome = self.save(here, "work", how=self.HOW)
        for words in ("registry load HALT: overlapping", str(self.registry_file()), "one folder", "every line",
                      "%s (work)" % client, "%s (both)" % here, "the one that stays decides",
                      self.in_the_registry(client), self.in_the_registry(here)):
            self.assertRefused(outcome, words)

    def test_a_registry_that_holds_a_folder_inside_another_stops_the_tool_and_shows_the_choice_of_each(self):
        """Without the line of the inner folder, the choice of the outer one holds for it."""
        outer = self.folder / "office"
        inner = outer / "below"
        inner.mkdir(parents=True)
        self.registry((outer, "personal"), (inner, "work"))
        outcome = self.save(inner, "personal", "confirmed")
        for words in ("registry load HALT: overlapping", str(self.registry_file()), "flat, non-nested",
                      "%s (personal)" % outer, "%s (work)" % inner,
                      "if the outer folder stays, the inner one gets its choice",
                      self.in_the_registry(outer), self.in_the_registry(inner)):
            self.assertRefused(outcome, words)

    def test_a_choice_in_the_registry_that_is_none_stops_the_tool_with_the_name_of_the_file(self):
        folder = self.folder / "office"
        folder.mkdir()
        self.registry((folder, "wrok"))
        outcome = self.save(folder, "work")
        for words in ("registry load HALT: bad choice 'wrok'", str(folder), str(self.registry_file()),
                      "write work, personal or both"):
            self.assertRefused(outcome, words)

    def test_a_registry_that_is_not_utf_8_stops_the_tool_and_stays_as_it_is(self):
        folder = self.folder / "office"
        folder.mkdir()
        before = ('{"path": "%s", "choice": "work", "ts": "2020-01-01"}\n' % (self.folder / "bl\u00e5").as_posix()
                  ).encode("cp1252")
        self.registry_file().write_bytes(before)
        for label, outcome in (("a save", self.save(folder, "work")),
                               ("a registration", self.register(folder, "work"))):
            with self.subTest(label):
                self.assertRefused(outcome, "registry load HALT: %s is not UTF-8 -- save it again as UTF-8"
                                            % self.registry_file())
                self.assertEqual(before, self.registry_file().read_bytes())

    def test_a_folder_inside_a_registered_one_is_refused_as_nested_and_not_as_the_same_folder(self):
        above = self.folder / "office"
        self.assertGoesThrough(self.register(above, "work"))
        outcome = self.register(above / "below", "work")
        self.assertRefused(outcome, "overlaps the registered workspace %s" % above)
        self.assertRefused(outcome, "flat, non-nested")
        self.assertNotIn("one folder", outcome[2])

    def test_a_registered_folder_that_is_not_there_stops_the_tool_with_the_name_of_the_file(self):
        here = self.folder / "office"
        here.mkdir()
        gone = self.folder / "gone"
        self.registry((here, "work"), (gone, "work"))
        outcome = self.save(here, "work")
        for words in ("registry load HALT: not a directory", str(gone), str(self.registry_file()),
                      self.in_the_registry(gone)):
            self.assertRefused(outcome, words)

    def test_a_first_line_of_the_registry_behind_a_byte_order_mark_counts_like_any_other(self):
        folder = self.folder / "office"
        folder.mkdir()
        self.setting("KB_WORKSPACES", "\ufeff" + json.dumps({"path": str(folder), "choice": "work", "ts": "2020-01-01"})
                     + "\n")
        status, output, errors = self.python(self.folder, "-c", CHOICES, self.tools, self.folder, "", folder)
        self.assertEqual((0, ["work"]), (status, output.splitlines()), output + errors)

    def test_a_registered_folder_can_be_given_another_choice_and_the_one_beside_it_a_choice_of_its_own(self):
        folder, beside = self.folder / "office", self.folder / "beside"
        self.assertGoesThrough(self.register(folder, "work"), "-> work")
        self.assertGoesThrough(self.register(folder, "both"), "-> both")
        self.assertGoesThrough(self.register(beside, "personal"), "-> personal")
        self.assertGoesThrough(self.save(beside, "personal", "confirmed"), "allowed")

    @only_on("linux", "it needs a disk on which two names that differ in capitals only are two folders")
    def test_two_folders_that_differ_in_capitals_only_have_a_choice_each(self):
        self.assertGoesThrough(self.register(self.folder / "office", "work"))
        self.assertGoesThrough(self.register(self.folder / "Office", "personal"))
        self.assertEqual(2, len([path for path in self.folder.iterdir() if path.name.lower() == "office"]))
        self.assertGoesThrough(self.save(self.folder / "Office", "personal", "confirmed"), "allowed")
        self.assertRefused(self.save(self.folder / "office", "personal", "confirmed"), "is registered work")

    def test_on_a_disk_without_numbers_a_folder_nobody_registered_has_no_choice(self):
        self.assertGoesThrough(self.register(self.folder / "registered", "personal"))
        never = self.folder / "never-registered"
        never.mkdir()
        self.assertRefused(self.save(never, "personal", "confirmed", "a disk without numbers"),
                           "is not assigned to a KB")

    def test_on_a_disk_without_numbers_two_separate_folders_can_both_be_registered(self):
        work, personal = self.folder / "work-folder", self.folder / "personal-folder"
        work.mkdir()
        personal.mkdir()
        self.registry((work, "work"), (personal, "personal"))
        self.assertGoesThrough(self.save(personal, "personal", "confirmed", "a disk without numbers"), "allowed")


# Makes the key that load_digest_salt keeps, at the place named, and prints how long it is.
MAKE_THE_KEY = IMPORT_BOUNDARY + """
print(len(kb_boundary.load_digest_salt(places[0])))
"""


# Runs init into the folder named, in this process, and prints as its last line what was asked of the system on
# the way: the mode of every call that makes that folder, and for every file in it that was opened to be written
# the file's name and whether it had to be new. Path.mkdir is recorded beside os.mkdir, because in Python 3.9 it
# does not go through the os.mkdir that is replaced here. A file is noted through Python's own report of every
# opening (its audit event "open"), whichever call opened it; a path given there as a number is a file that is
# open already. The paths are compared resolved: spelled in two ways, none would match and nothing would be
# recorded.
INIT_AND_TELL = IMPORT_BOUNDARY + """
import json, pathlib
import kb_capture
settings = Path(places[0]).resolve()
modes, opened = [], []
path_mkdir, os_mkdir = pathlib.Path.mkdir, os.mkdir
def note_the_folder(path, mode):
    if Path(path).resolve() == settings:
        modes.append(oct(mode))
def noting_path_mkdir(self, mode=0o777, *more, **named):
    note_the_folder(self, mode)
    return path_mkdir(self, mode, *more, **named)
def noting_os_mkdir(path, mode=0o777, **named):
    note_the_folder(path, mode)
    return os_mkdir(path, mode, **named)
def note_a_file(event, details):
    if event != "open" or isinstance(details[0], int):
        return
    path, _, flags = details
    if flags & (os.O_WRONLY | os.O_RDWR) and Path(os.fsdecode(path)).resolve().parent == settings:
        opened.append([Path(os.fsdecode(path)).name, bool(flags & os.O_EXCL)])
pathlib.Path.mkdir, os.mkdir = noting_path_mkdir, noting_os_mkdir
sys.addaudithook(note_a_file)
sys.argv = ["kb_capture.py", "init", "--root", places[0]]
status = kb_capture.main()
print(json.dumps({"modes": modes, "opened": opened}))
sys.exit(status)
"""


class WhoMayReadTheSettings(InAFolderOfItsOwn):
    """What the tool makes for the user's settings is for its owner alone, where the system has such modes:
    a folder gets mode 0700 and a file 0600, whatever the user's mask allows. The tests set the mask to
    022, with which a folder would otherwise get 0755 and a file 0644, and put it back."""

    NO_MODES = "Windows keeps no such mode for a file, and for a folder the tool passes none there"

    def mask_022(self):
        self.addCleanup(os.umask, os.umask(0o022))

    def modes(self, *paths):
        return [oct(stat.S_IMODE(os.stat(path).st_mode)) for path in paths]

    def a_folder_to_register(self):
        folder = self.folder / "a-folder-to-register"
        folder.mkdir()
        return folder

    @only_on(("darwin", "linux"), NO_MODES)
    def test_init_makes_the_folder_and_its_three_files_for_their_owner_alone(self):
        self.mask_022()
        root = self.folder / "new-settings"
        status, output, errors = self.tool(self.folder, "kb_capture.py", "init", "--root", root)
        self.assertEqual(0, status, output + errors)
        self.assertEqual(["0o700", "0o600", "0o600", "0o600"],
                         self.modes(root, *(root / name for name in SETTINGS.values())))

    @only_on(("darwin", "linux"), NO_MODES)
    def test_a_list_of_work_folders_made_on_first_use_is_for_its_owner_alone(self):
        self.mask_022()
        made = self.folder / "new-settings" / SETTINGS["KB_WORKPATHS"]
        status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path",
                                           self.a_folder_to_register(), "--operator-confirm", KB_WORKPATHS=str(made))
        self.assertEqual(0, status, output + errors)
        self.assertEqual(["0o700", "0o600"], self.modes(made.parent, made))

    @only_on(("darwin", "linux"), NO_MODES)
    def test_a_registry_made_on_first_use_is_for_its_owner_alone(self):
        self.mask_022()
        made = self.folder / "new-settings" / SETTINGS["KB_WORKSPACES"]
        status, output, errors = self.tool(self.a_folder_to_register(), "kb_capture.py", "register-workspace",
                                           "--choice", "work", "--operator-confirm", KB_WORKSPACES=str(made))
        self.assertEqual(0, status, output + errors)
        self.assertEqual(["0o700", "0o600"], self.modes(made.parent, made))

    @only_on(("darwin", "linux"), NO_MODES)
    def test_a_key_made_on_first_use_is_for_its_owner_alone(self):
        self.mask_022()
        made = self.folder / "settings" / "digest.salt"
        status, output, errors = self.python(self.folder, "-c", MAKE_THE_KEY, self.tools, self.folder, "", made)
        self.assertEqual((0, "32\n"), (status, output), output + errors)
        self.assertEqual(["0o600"], self.modes(made))

    def test_a_work_folder_can_be_registered_into_a_list_in_a_folder_that_is_not_there_yet(self):
        """Runs on every system, and asks only that the folder and the list are there afterwards: the tests
        above cannot run on Windows, and this one shows there that a test may name a settings file of its
        own and that the tool then makes the folder for it."""
        made = self.folder / "new-settings" / SETTINGS["KB_WORKPATHS"]
        folder = self.a_folder_to_register()
        status, output, errors = self.tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder,
                                           "--operator-confirm", KB_WORKPATHS=str(made))
        self.assertEqual(0, status, output + errors)
        self.assertEqual([str(folder)], made.read_bytes().decode("utf-8").splitlines())

    def init_and_tell(self, root):
        status, output, errors = self.python(self.folder, "-c", INIT_AND_TELL, self.tools, self.folder, "", root)
        self.assertEqual(0, status, output + errors)
        return json.loads(output.splitlines()[-1])

    @only_on("win32", "elsewhere the folder gets mode 0700, which the tests above hold")
    def test_on_windows_init_passes_no_mode_for_the_settings_folder(self):
        """Newer Pythons answer a mode of 0700 on Windows by rewriting who may open the new folder. This holds
        the call and not who may open the folder afterwards, because Python 3.9 does nothing for any mode."""
        modes = self.init_and_tell(self.folder / "new-settings")["modes"]
        self.assertTrue(modes, "no call that makes the folder was recorded, so this shows nothing")
        self.assertEqual({"0o777"}, set(modes), "a mode other than Python's own default was passed")

    @only_on("win32", "elsewhere init makes each file as a new one, for its owner alone, which a test above holds")
    def test_on_windows_init_does_not_make_its_files_exclusively(self):
        root = self.folder / "new-settings"
        opened = self.init_and_tell(root)["opened"]
        self.assertEqual(sorted(SETTINGS.values()), names(root))
        self.assertEqual(set(SETTINGS.values()), {name for name, _ in opened},
                         "not every file that init made was seen as it was opened, so this shows nothing")
        self.assertEqual([], [name for name, had_to_be_new in opened if had_to_be_new])

    @only_on(("darwin", "linux"), "on Windows init writes to the name as it is, and a link to a single file needs "
                                  "special rights there")
    def test_init_stops_in_one_line_where_a_name_is_taken(self):
        def stops(root):
            taken = root / SETTINGS["KB_WORKPATHS"]
            status, output, errors = self.tool(self.folder, "kb_capture.py", "init", "--root", root)
            self.assertEqual(2, status, output + errors)
            self.assertEqual(1, len(errors.splitlines()), errors)
            self.assertIn(str(taken), errors)
            self.assertNotIn("Traceback", output + errors)

        with self.subTest("a link to a file that is not there"):
            root, target = self.folder / "with-a-link", self.folder / "not-there"
            root.mkdir()
            os.symlink(target, root / SETTINGS["KB_WORKPATHS"])
            stops(root)
            self.assertFalse(target.exists(), "init wrote through the link")
        with self.subTest("a folder"):
            root = self.folder / "with-a-folder"
            (root / SETTINGS["KB_WORKPATHS"]).mkdir(parents=True)
            stops(root)
            self.assertEqual([], names(root / SETTINGS["KB_WORKPATHS"]))


# The start of the scripts that run a tool in this process, so that a Mac can be played on Windows. "Letters as
# typed": on a Mac resolve() follows links and gives an existing path in the letters it was typed in, or in those
# of a link's own text, and two paths are compared with their capitals, while the disk ignores them. Windows' disk
# ignores them too; what is made up is only what resolve() gives and how paths are compared. This says nothing
# about Linux, where two such names are two files.
#
# Two more plays are for a disk that opens one file or folder by a name that it does not list, as a Mac's commonly opens
# "strasse" by "stra\u00dfe". "A listing without" a name leaves that name out of what the tools see of a folder; the
# test has made it as a second name of a file (a hard link). A folder can have no such second name, so for "a folder
# also called" a name, os.lstat gives for that name what it gives for "strasse", and nothing else is played.
# "A folder of two names" really opens by the second one too: the test has made a link of that name, the listing
# leaves it out, and os.lstat gives for it what it gives for the first name, where there is one beside it, so that
# nothing tells that it is a link.
# To "a listing without" a name can be added that the disk gives no numbers, or no answer for one more file.
AS_TYPED = IMPORT_BOUNDARY + r"""
import kb_capture, kb_lint, kb_query
if how == "letters as typed":
    def as_typed(path):
        drive, rest = os.path.splitdrive(os.path.abspath(path))
        place = drive + os.sep
        for part in filter(None, rest.split(os.sep)):
            place = os.path.join(place, part)
            try:
                text = os.readlink(place)
            except OSError:         # no link
                continue
            place = as_typed(text[4:] if text.startswith("\\\\?\\") else text)
        return place
    class Spelled(type(Path())):
        def resolve(self, strict=False):
            if strict:
                os.stat(str(self))
            return type(self)(as_typed(str(self)))
        def __eq__(self, other):
            return str(self) == str(other)
        def __hash__(self):
            return hash(str(self))
        def relative_to(self, other):
            its = type(self)(other).parts
            if self.parts[:len(its)] != its:
                raise ValueError("%r is not below %r" % (str(self), str(other)))
            return type(self)(*self.parts[len(its):])
        def is_relative_to(self, other):
            its = type(self)(other).parts
            return self.parts[:len(its)] == its
    kb_lint.Path = kb_capture.Path = kb_query.Path = kb_boundary.Path = Spelled
elif how.startswith("a listing without "):
    hidden, _, besides = how[len("a listing without "):].partition(", and ")
    listed, walked, lstat_of = os.listdir, kb_lint.topic_files, os.lstat
    os.listdir = lambda *folder: [name for name in listed(*folder) if name != hidden]
    kb_lint.topic_files = lambda folder: [file for file in walked(folder) if file.name != hidden]
    class WithoutANumber:
        st_ino = 0
        def __init__(self, real):
            self.real = real
        def __getattr__(self, name):
            return getattr(self.real, name)
    def played(path, **named):
        if besides == "no answer for " + os.path.basename(os.fspath(path)):
            raise OSError("made up: the system does not say")
        found = lstat_of(path, **named)
        return WithoutANumber(found) if besides == "no numbers" else found
    os.lstat = played
elif how.startswith("a folder of two names: "):
    shown, hidden = how[len("a folder of two names: "):].split(" and ")
    listed, walked, lstat_of = os.listdir, kb_lint.topic_files, os.lstat
    os.listdir = lambda *folder: [name for name in listed(*folder) if name != hidden]
    kb_lint.topic_files = lambda folder: [file for file in walked(folder)
                                          if hidden not in file.relative_to(folder).parts]
    def by_the_first_name(path, **named):
        try:
            return lstat_of(os.sep.join(shown if part == hidden else part for part in os.fspath(path).split(os.sep)),
                            **named)
        except FileNotFoundError:       # a folder that has the second name alone, as the one --as-of makes can
            return lstat_of(path, **named)
    os.lstat = by_the_first_name
elif how.startswith("a folder also called "):
    also, os_lstat = how[len("a folder also called "):], os.lstat
    os.lstat = lambda path, **named: os_lstat(
        os.sep.join("strasse" if part == also else part for part in os.fspath(path).split(os.sep)), **named)
"""

RUN_A_TOOL = AS_TYPED + """
sys.argv = places
sys.exit({"kb_lint.py": kb_lint, "kb_query.py": kb_query, "kb_capture.py": kb_capture}[places[0]].main())
"""

# `add`, as the tool runs it once the current folder may write into the knowledge base: the destination is
# checked, against an entry given here, and the policy of the current folder is left out.
CAPTURE = AS_TYPED + """
import types
root, topic, text, *more = places
manifest = {"work": {"root": root, "remote_owner": "made-up", "identity": "made.up@example.invalid"}}
kb_boundary.resolve_instance_guarded = lambda instance, manifest, **named: kb_boundary.resolve_instance(instance,
                                                                                                       manifest)
given = dict.fromkeys(name.replace("-", "_") for name in kb_capture.FIELD_ORDER)
given.update(instance="work", topic=topic, kind="fact", text=text, v="unverified", verified_in_session=False,
             confirm_personal=False, dry_run=False, quiet=False)
given.update(pair.split("=", 1) for pair in more)
run = getattr(kb_capture, "as_permitted", lambda command, *given: command(*given))
sys.exit(run(kb_capture.cmd_add, types.SimpleNamespace(**given), manifest))
"""

# `reconfirm`, in the same way.
RECONFIRM = AS_TYPED + """
import types
manifest = {"work": {"root": places[0], "remote_owner": "made-up", "identity": "made.up@example.invalid"}}
kb_boundary.resolve_instance_guarded = lambda instance, manifest, **named: kb_boundary.resolve_instance(instance,
                                                                                                       manifest)
given = dict(claim_id=places[1], instance="work", confirm_personal=False, v=None, src=None, conf=None,
             verified_in_session=False, again=False, dry_run=False, quiet=False)
run = getattr(kb_capture, "as_permitted", lambda command, *given: command(*given))
sys.exit(run(kb_capture.cmd_reconfirm, types.SimpleNamespace(**given), manifest))
"""

INSTANCE_ROOT = AS_TYPED + """
print(kb_boundary.resolve_instance("work", {"work": {"root": places[0], "remote_owner": "made-up",
                                                     "identity": "made.up@example.invalid"}})[0])
"""

# Asks git through the tools' own call and prints what came back, escaped.
ASK_GIT = """
import sys
from pathlib import Path
tools, folder, *command = sys.argv[1:]
sys.path.insert(0, tools)
import kb_lint
print(ascii(kb_lint.run_git(folder, *command)))
"""

# The check as a commit hook calls it, where git cannot say which files it holds. Every other answer is git's own.
CHECK_WITHOUT_LS_FILES = """
import sys
sys.path.insert(0, sys.argv[1])
import kb_lint
ask = kb_lint.run_git
kb_lint.run_git = lambda cwd, *args, **named: (128, "") if args[0] == "ls-files" else ask(cwd, *args, **named)
sys.argv = ["kb_lint.py", "check", "--changed", "--hook"]
sys.exit(kb_lint.main())
"""

# The fix as a commit hook calls it, where git says nothing of a file whose name is not UTF-8, as it is expected to do on
# a disk that answers with another error than "not there"; and the rules off Windows.
FIX_WHERE_GIT_SAYS_NOTHING = """
import sys
sys.path.insert(0, sys.argv[1])
import kb_lint
ask = kb_lint.run_git
def played(cwd, *args, **named):
    status, output = ask(cwd, *args, **named)
    if "diff" in args and "--cached" not in args:
        output = "".join(name + "\\0" for name in output.split("\\0") if name and kb_lint.is_utf_8(name))
    return status, output
kb_lint.run_git, sys.platform = played, "darwin"
sys.argv = ["kb_lint.py", "fix", "--changed", "--hook"]
sys.exit(kb_lint.main())
"""

# The same check, or the fix, where a link has the name .gitattributes. It is played with no file of that name there,
# since git goes by the one in its index for such a link: so `git check-attr` did with git 2.56 on Ubuntu and macOS, and
# `git add` does by git's source, which no run has asked. The tools are told that something is there, that a file is
# behind it, and that it is a link.
WITH_LINKED_ATTRIBUTES = """
import os, stat, sys
sys.path.insert(0, sys.argv[1])
import kb_lint
def answered(ask, answer):
    return lambda path, **named: answer if os.path.basename(str(path)) == ".gitattributes" else ask(path, **named)
for name in ("lexists", "exists", "isfile", "islink"):
    setattr(os.path, name, answered(getattr(os.path, name), True))
os.lstat = answered(os.lstat, os.stat_result((stat.S_IFLNK | 0o777,) + (0,) * 9))
sys.argv = ["kb_lint.py", sys.argv[2], "--changed", "--hook"]
sys.exit(kb_lint.main())
"""

# A filter under which git keeps a claim with another sign in front of it. Whoever reads the text as git keeps it
# finds no claim there, and nothing to say against it.
CLEAN, SMUDGE = 'sed "s/^- \\[/@ [/"', 'sed "s/^@ \\[/- [/"'

UNSOUND = CLAIM.replace("[fact]", "[nokind]") % ("A claim of a kind there is none of.", "id: c-unsd, ")

# One name as a reader sees it, and two on a disk of Windows or Linux: one letter, or a letter and a mark.
COMPOSED, DECOMPOSED = "caf\u00e9", "cafe\u0301"
NOT_UTF_8 = b"kb/caf\xe9.md"       # as an old system wrote it

IGNORES_CAPITALS = ("it needs a disk that takes two spellings of a name as one, as a Mac's commonly does and "
                    "Windows' does; on Linux these are commonly two names")
TELLS_CAPITALS_APART = "it needs a disk on which two names that differ in capitals only are two files"
TELLS_A_SHARP_S = ("it needs a disk on which \"strasse\" and \"stra\u00dfe\" are two names; a Mac's commonly takes them as "
                   "one, as GitHub's Macs with macOS 15 and 26 showed")
TAKES_A_SHARP_S = "it needs a disk that takes \"strasse\" and \"stra\u00dfe\" as one name, as a Mac's commonly does"
PLAYS_A_SHARP_S = "it plays on the other systems what the test before it asks of a Mac"
SHORT_NAMES = "short names (8.3) are Windows' own"
TELLS_ACCENTS_APART = ("it needs a disk on which a name with an accent written in two ways is two names; a Mac's "
                       "commonly takes them as one")


class NamesInAKnowledgeBase(InAFolderOfItsOwn):
    """What the tests of names use. It holds no test itself."""

    HOW = "letters as typed" if sys.platform == "win32" else ""     # elsewhere nothing is played

    def a_tool(self, cwd, *args):
        """Run a tool in one process with the rules HOW names."""
        return self.python(cwd, "-c", RUN_A_TOOL, self.tools, self.folder, self.HOW, *args)

    def typed(self, path):
        """The folder's or file's place as a user could type it, in other capitals than the disk has."""
        typed = self.folder / path
        self.assertTrue(typed.exists(), "this disk tells capitals apart, so the test cannot show what it is for")
        return typed

    def repository(self, name="knowledge-base"):
        """A knowledge base under git, with its three files committed."""
        base = self.knowledge_base(name)
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", ".kb-lint.yml", "kb/index.md", "kb/topic/claim.md")
        self.git(base, "commit", "-q", "-m", "made up")
        return base

    def git_given(self, cwd, given, *args):
        """Git, with these bytes on its standard input. Returns what it printed, less the line end."""
        done = subprocess.run(["git", *args], cwd=str(cwd), env=environment(self.folder), input=given,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(0, done.returncode, "git %s: %r" % (" ".join(args), done.stderr))
        return done.stdout.strip()

    def into_the_index(self, base, files, mode=b"100644"):
        """Put files into git's index by name, which may be bytes, as the text may, and leave the disk alone."""
        lines = [mode + b" " + self.git_given(base, text if isinstance(text, bytes) else text.encode("utf-8"),
                                              "hash-object", "-w", "--stdin") + b"\t"
                 + (name if isinstance(name, bytes) else name.encode("utf-8")) + b"\0" for name, text in files.items()]
        self.git_given(base, b"".join(lines), "update-index", "-z", "--index-info")

    def in_the_index(self, base):
        return self.git_given(base, b"", "ls-files", "-z").split(b"\0")

    def renamed(self, base, old, new):
        """Rename a file or a folder of the knowledge base in its capitals only. Git keeps the old name."""
        (base / old).rename(base / "kb" / "for-a-moment")
        (base / "kb" / "for-a-moment").rename(base / new)
        self.assertIn(Path(new).name, os.listdir(str((base / new).parent)))

    def hook(self, base, command="check", **variables):
        """The tool as a commit hook calls it. Whatever it says, it prints no traceback."""
        status, output, errors = self.tool(base, "kb_lint.py", command, "--changed", "--hook", **variables)
        both = "%s: exit %s, standard output:\n%sstandard error:\n%s" % (command, status, output, errors)
        self.assertNotIn("Traceback", errors, both)
        return status, output, errors, both

    def assertPasses(self, base, files, **variables):
        for command in ("check", "fix"):
            status, output, _, both = self.hook(base, command, **variables)
            self.assertEqual(0, status, both)
            self.assertRegex(output, r"(?m)^OK: %d files " % files, both)

    def assertRefusesTheUnsoundText(self, base):
        for command in ("check", "fix"):
            status, output, _, both = self.hook(base, command)
            self.assertEqual(1, status, both)
            self.assertIn("nokind", output, both)

    def assertNamesThePair(self, errors, one, other):
        said = [line for line in errors.splitlines() if one in line and other in line]
        self.assertEqual(1, len(said), errors)
        self.assertIn("merge", said[0])

    def assertAsksForCopies(self, errors, pairs=1):
        """The line on two names that differ in their spelling only does not ask for a merge before there is a copy of each
        text, since a disk that takes the two as one shows only one of the texts, and it says where they lie. There is one
        such line for each pair of names, and no more."""
        said = [line for line in errors.splitlines() if "differ only in capitals or in how an accent is written" in line]
        self.assertEqual(pairs, len(said), errors)
        for line in said:
            for words in ("Such a disk shows only one of the two texts", '"One file under two names" in the plugin\'s README',
                          "Nothing was deleted or renamed"):
                self.assertIn(words, line)
            self.assertIn("copy of each", line.split("merge them")[0], line)

    def instance(self, name="knowledge-base"):
        """A knowledge base that `add` takes as the instance `work`, all committed."""
        base = self.knowledge_base(name)
        config = base / ".kb-lint.yml"
        self.write(config, config.read_bytes().decode("utf-8") + "\ninstance: work\n")
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "remote", "add", "origin", "https://github.com/made-up/knowledge.git")
        self.git(base, "config", "user.email", "made.up@example.invalid")
        self.all_committed(base)
        return base

    def all_committed(self, base):
        self.git(base, "add", ".")
        self.git(base, "commit", "-q", "-m", "made up")

    def add(self, root, topic, *fields, how=""):
        """Capture one claim, with the text "Captured." """
        return self.python(self.folder, "-c", CAPTURE, self.tools, self.folder, how, root, topic, "Captured.", *fields)

    def captured(self, outcome):
        """The names that a capture which went through printed after "wrote", as the capture page reads them."""
        status, output, errors = outcome
        self.assertEqual(0, status, output + errors)
        return sorted(set(re.findall(r"(?m)^wrote:? (?:new )?(\S+)", output)))

    def assertNothingCaptured(self, base, outcome, *words):
        status, output, errors = outcome
        self.assertEqual(2, status, output + errors)
        for word in words:
            self.assertIn(word, errors)
        self.assertNotIn("Traceback", errors)
        self.assertEqual("", self.git(base, "status", "--porcelain"), "something was written")


    def second_name(self, there, typed):
        """See to it that `typed` opens the file or folder `there`, and that no listing shows it. Returns what the
        tool's process has to play for that."""
        if sys.platform == "darwin":
            other = there.with_name(typed)
            self.assertTrue(other.exists() and os.path.samefile(str(there), str(other)),
                            "this disk tells the two names apart, so the test cannot show what it is for")
            self.assertNotIn(typed, os.listdir(str(there.parent)))
            return ""
        if there.is_dir():
            return "a folder also called " + typed
        os.link(str(there), str(there.with_name(typed)))
        return "a listing without " + typed

    def run_tool(self, base, how, *args):
        status, output, errors = self.python(base, "-c", RUN_A_TOOL, self.tools, self.folder, how, *args)
        self.assertNotIn("Traceback", errors)
        return status, output, output + errors

    def places_of_the_texts(self, base, files):
        """The ids of the claims in every place that the README names, looked for under each of these names: the disk's file,
        and git's lines as they are printed there. They change nothing."""
        page = (ROOT / "plugins" / "aor-kb" / "README.md").read_bytes().decode("utf-8")
        part = page.split("\n## One file under two names\n")[1].split("\n## ")[0]
        lines = sorted({line for line in re.findall('`(git show "[^"`]*<name>")`', part) if "<branch>" not in line})
        self.assertEqual(3, len(lines), part)
        found = [(base / file).read_bytes().decode("utf-8") for file in files if os.path.lexists(str(base / file))]
        for line in lines:
            for file in files:
                found.append(self.start(base, *shlex.split(line.replace("<name>", file)))[1])
        return set(re.findall("id: (c-[a-z]+)", "".join(found)))

    def assertOneFileForBoth(self, base, held, listed, ids, how=""):
        """An id is found twice in a commit, where this disk has one file for the names `held` and lists it as `listed`. For
        each two of them the message gives no claim a new id and has no line to be called, neither git nor the disk has
        changed, and each of these claims is in a place that the README names."""
        def state():
            on_the_disk = names(base / Path(listed).parts[0])
            self.assertIn("/".join(Path(listed).parts[1:]), on_the_disk)
            return self.git(base, "ls-files", "-s"), on_the_disk, (base / listed).read_bytes()
        before = state()
        for command in ("check", "fix"):
            status, output, both = self.run_tool(base, how, "kb_lint.py", command, "--changed", "--hook")
            self.assertEqual(1, status, both)
            found = re.findall("(?m)^.* L8  id .*$", output)
            self.assertTrue(found, both)
            for line in found:
                said = re.search("-- give no claim a new id: this disk has one file for both names, (.+) and (.+), and lists it as "
                                 "(.+?)\\. Git may hold several texts", line)
                self.assertTrue(said, both)
                self.assertNotEqual(said[1], said[2], both)
                self.assertLessEqual({said[1], said[2]}, set(held), both)
                self.assertEqual(listed, said[3], both)
                for words in ("Do not stage or commit before you have a copy of each of them",
                              'see "One file under two names" in the plugin\'s README'):
                    self.assertIn(words, line, both)
            for words in ("remove the `id:`", "`git ", "rm --cached"):
                self.assertNotIn(words, output, both)
        self.assertEqual(before, state())
        self.assertEqual(set(ids), self.places_of_the_texts(base, held))


class AFileTypedInAnotherSpelling(NamesInAKnowledgeBase):
    """A knowledge base, a file or a folder typed in other capitals than the disk has is the same one, where the
    disk takes it as the same."""

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_query_of_a_knowledge_base_typed_in_other_capitals_serves_its_claim(self):
        self.knowledge_base()
        status, output, errors = self.a_tool(self.folder, "kb_query.py", self.typed("Knowledge-Base/KB"))
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_file_typed_in_other_capitals_does_not_collide_with_itself(self):
        base = self.knowledge_base()
        self.typed("knowledge-base/kb/TOPIC/Claim.md")
        for paths in (["kb/TOPIC/Claim.md"], ["kb/topic/claim.md", "kb/Topic/claim.md"], ["KB", "kb/topic/claim.md"]):
            with self.subTest(" ".join(paths)):
                status, output, errors = self.a_tool(base, "kb_lint.py", "check", *paths)
                self.assertEqual(0, status, output + errors)
                self.assertRegex(output, "^OK: %d files - 1 claims" % (2 if "KB" in paths else 1))

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_config_typed_in_other_capitals_is_the_config_of_the_files_beside_it(self):
        base = self.knowledge_base()
        config = self.typed("Knowledge-Base/.kb-lint.yml")
        for tool in (["kb_query.py"], ["kb_lint.py", "check"]):
            with self.subTest(tool[0]):
                status, output, errors = self.a_tool(base, *tool, "kb", "--config", config)
                self.assertEqual(0, status, output + errors)
                self.assertRegex(output, r"(?m)^\[fact\|.*\|c-ownn\]|^OK: 2 files - 1 claims")

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_claims_folder_named_in_other_capitals_by_the_config_is_the_one_on_the_disk(self):
        base = self.knowledge_base()
        config = base / ".kb-lint.yml"
        self.write(config, config.read_bytes().decode("utf-8").replace("\nkb_path: kb/", "\nkb_path: KB/"))
        status, output, errors = self.a_tool(base, "kb_lint.py", "check", "kb")
        self.assertEqual(0, status, output + errors)
        self.assertIn("OK: 2 files - 1 claims", output)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_link_whose_text_has_other_capitals_than_the_folder_it_leads_to_is_read(self):
        """The link leads to an own file beside the claims folder: through a linked folder on Windows, and as a
        link to the single file elsewhere, since the walk of the claims folder goes into no linked folder there."""
        base = self.knowledge_base()
        self.write(base / "beside-kb" / "near.md", NEAR)
        written = self.typed("Knowledge-Base/Beside-KB")
        if sys.platform == "win32":
            self.link(base / "kb" / "joined", written)
        else:
            self.file_link(base / "kb" / "topic" / "linked.md", written / "near.md")
        status, output, errors = self.a_tool(base, "kb_query.py")
        self.assertEqual((0, ["c-near", "c-ownn"]), (status, sorted(served(output))), output + errors)
        self.assertNotIn("NOT READ", errors)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_capture_into_a_knowledge_base_and_a_topic_typed_in_other_capitals_goes_through(self):
        base = self.instance()
        before = names(base / "kb")
        outcome = self.add(self.typed("Knowledge-Base"), "Topic/CLAIM", how=self.HOW)
        self.assertEqual(["kb/topic/claim.md"], self.captured(outcome))
        self.assertEqual(before, names(base / "kb"))
        self.assertIn("Captured.", (base / "kb" / "topic" / "claim.md").read_bytes().decode("utf-8"))

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_the_root_of_an_instance_is_given_as_the_disk_writes_it(self):
        base = self.instance()
        status, output, errors = self.python(self.folder, "-c", INSTANCE_ROOT, self.tools, self.folder, self.HOW,
                                             self.typed("KNOWLEDGE-base"))
        self.assertEqual((0, str(base) + "\n"), (status, output), output + errors)

    @only_on("darwin", "it needs a disk that takes two spellings of an accented letter as one name, as a Mac's "
                       "commonly does")
    def test_a_file_typed_with_an_accent_written_the_other_way_does_not_collide_with_itself(self):
        base = self.knowledge_base()
        self.write(base / "kb" / (DECOMPOSED + ".md"), SECOND)
        status, output, errors = self.tool(base, "kb_lint.py", "check", "kb/%s.md" % COMPOSED)
        self.assertEqual(0, status, output + errors)
        self.assertIn("OK: 1 files - 1 claims", output)

    @only_on(("win32", "linux"), TELLS_ACCENTS_APART)
    def test_a_name_that_only_looks_like_that_of_another_file_is_not_taken_for_it(self):
        base = self.knowledge_base()
        self.write(base / "kb" / (COMPOSED + ".md"), SECOND)
        status, output, errors = self.tool(base, "kb_lint.py", "check", "kb/%s.md" % DECOMPOSED)
        self.assertEqual(2, status, output + errors)
        self.assertIn("no such path", errors)

    def test_two_names_of_one_file_that_do_not_look_alike_stay_two_files(self):
        """A hard link: one file on the disk by its number, and two files in every clone."""
        base = self.knowledge_base()
        os.link(str(base / "kb" / "topic" / "claim.md"), str(base / "kb" / "topic" / "other.md"))
        status, output, errors = self.tool(base, "kb_lint.py", "check")
        self.assertEqual(1, status, output + errors)
        self.assertIn("kb/topic/claim.md", output)
        self.assertIn("kb/topic/other.md", output)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_file_with_two_names_that_is_typed_in_other_capitals_is_the_one_whose_name_it_is(self):
        """A hard link again. The file typed is claim.md, so what its claim collides with is other.md alone."""
        base = self.knowledge_base()
        os.link(str(base / "kb" / "topic" / "claim.md"), str(base / "kb" / "topic" / "other.md"))
        status, output, errors = self.a_tool(base, "kb_lint.py", "check", "kb/topic/CLAIM.md")
        self.assertEqual(1, status, output + errors)
        self.assertIn("already used at kb/topic/other.md", output)
        self.assertNotIn("already used at kb/topic/claim.md", output)


class ATopicInAnotherSpelling(NamesInAKnowledgeBase):
    """A capture goes into the topic that is there, however its name was typed, and prints a name by which it can
    be committed. A query finds a topic in the same way."""

    def commit_as_the_capture_page_says(self, base, printed):
        """Stage and commit kb/index.md and the names printed, and be sure that nothing is left over."""
        self.git(base, "--literal-pathspecs", "add", "--", "kb/index.md", *printed)
        self.git(base, "--literal-pathspecs", "commit", "-q", "-m", "made up", "--", "kb/index.md", *printed)
        self.assertEqual("", self.git(base, "status", "--porcelain"))
        for name in printed:
            self.assertIn("Captured.", self.git(base, "show", "HEAD:" + name))

    def test_a_topic_typed_in_other_capitals_is_the_one_that_is_there(self):
        for number, typed in enumerate(("Topic/claim", "topic/CLAIM", "TOPIC/Claim.md")):
            with self.subTest(typed):
                base = self.instance("number-%d" % number)
                before = names(base / "kb")
                self.assertEqual(["kb/topic/claim.md"], self.captured(self.add(base, typed)))
                self.assertEqual(before, names(base / "kb"))
                self.commit_as_the_capture_page_says(base, ["kb/topic/claim.md"])

    def test_a_new_topic_in_a_folder_typed_in_other_capitals_goes_into_the_folder_that_is_there(self):
        base = self.instance()
        self.assertEqual(["kb/topic/New.md"], self.captured(self.add(base, "Topic/New")))
        self.assertEqual(["index.md", "topic", "topic/New.md", "topic/claim.md"], sorted(names(base / "kb")))
        self.commit_as_the_capture_page_says(base, ["kb/topic/New.md"])

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_after_a_rename_in_capitals_the_name_git_has_is_printed(self):
        base = self.instance()
        self.renamed(base, "kb/topic", "kb/Topic")
        self.assertEqual(["kb/topic/claim.md"], self.captured(self.add(base, "Topic/claim")))
        self.commit_as_the_capture_page_says(base, ["kb/topic/claim.md"])
        with self.subTest("a new topic, which git does not know yet"):
            self.assertEqual(["kb/Topic/new.md"], self.captured(self.add(base, "topic/new")))

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_after_a_rename_in_capitals_a_linked_topic_and_a_reconfirmed_one_are_printed_as_git_has_them(self):
        base = self.instance()
        self.write(base / "kb" / "other.md", SECOND)
        self.all_committed(base)
        self.renamed(base, "kb/other.md", "kb/Other.md")
        with self.subTest("a linked topic"):
            printed = self.captured(self.add(base, "topic/claim", "supersedes=c-secd"))
            self.assertEqual(["kb/other.md", "kb/topic/claim.md"], printed)
            self.git(base, "--literal-pathspecs", "add", "--", "kb/index.md", *printed)
            self.git(base, "--literal-pathspecs", "commit", "-q", "-m", "made up", "--", "kb/index.md", *printed)
            self.assertEqual("", self.git(base, "status", "--porcelain"))
        with self.subTest("a reconfirmed one"):
            status, output, errors = self.python(self.folder, "-c", RECONFIRM, self.tools, self.folder, "", base, "c-secd")
            self.assertEqual(0, status, output + errors)
            self.assertIn("reconfirmed c-secd (fact) in kb/other.md ", output)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_after_the_claims_folder_was_renamed_in_capitals_the_printed_names_can_be_committed(self):
        """The index too is committed by the name that was printed for it, after "refreshed"."""
        base = self.instance()
        (base / "kb").rename(base / "for-a-moment")
        (base / "for-a-moment").rename(base / "KB")
        outcome = self.add(base, "topic/claim")
        self.assertEqual(["kb/topic/claim.md"], self.captured(outcome))
        printed = re.findall(r"(?m)^refreshed (\S+)$", outcome[1]) + ["kb/topic/claim.md"]
        self.assertEqual(["kb/index.md", "kb/topic/claim.md"], printed)
        self.git(base, "--literal-pathspecs", "add", "--", *printed)
        self.git(base, "--literal-pathspecs", "commit", "-q", "-m", "made up", "--", *printed)
        self.assertEqual("", self.git(base, "status", "--porcelain"))

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_change_to_a_linked_topic_that_was_renamed_in_capitals_is_seen(self):
        base = self.instance()
        other = self.write(base / "kb" / "other.md", SECOND)
        self.all_committed(base)
        self.renamed(base, "kb/other.md", "kb/Other.md")
        self.write(other, SECOND + "\nA change nobody has committed.\n")
        before = (base / "kb" / "topic" / "claim.md").read_bytes()
        status, output, errors = self.add(base, "topic/claim", "supersedes=c-secd")
        self.assertEqual(1, status, output + errors)
        self.assertIn("which has uncommitted changes", errors)
        self.assertEqual(before, (base / "kb" / "topic" / "claim.md").read_bytes())

    @only_on("linux", TELLS_CAPITALS_APART)
    def test_of_two_topics_that_differ_in_capitals_the_one_typed_exactly_is_taken(self):
        base = self.instance()
        self.write(base / "kb" / "notes.md", SECOND)
        self.write(base / "kb" / "Notes.md", THIRD)
        self.all_committed(base)
        with self.subTest("typed exactly"):
            outcome = self.add(base, "Notes")
            self.assertEqual(["kb/Notes.md"], self.captured(outcome))
            self.assertNamesThePair(outcome[2], "kb/Notes.md", "kb/notes.md")
            self.all_committed(base)
        with self.subTest("typed as neither"):
            self.assertNothingCaptured(base, self.add(base, "NOTES"), "kb/Notes.md", "kb/notes.md")

    @only_on(("win32", "linux"), TELLS_ACCENTS_APART)
    def test_of_two_topics_that_differ_in_an_accent_the_one_typed_exactly_is_taken(self):
        base = self.instance()
        self.write(base / "kb" / (COMPOSED + ".md"), SECOND)
        self.write(base / "kb" / (DECOMPOSED + ".md"), THIRD)
        self.all_committed(base)
        with self.subTest("typed exactly"):
            outcome = self.add(base, DECOMPOSED)
            self.assertEqual(["kb/%s.md" % DECOMPOSED], self.captured(outcome))
            self.assertNamesThePair(outcome[2], "kb/caf\\xe9.md", "kb/cafe\\u0301.md")
            self.all_committed(base)
        with self.subTest("typed as neither"):
            self.assertNothingCaptured(base, self.add(base, COMPOSED.upper()), "kb/caf\\xe9.md", "kb/cafe\\u0301.md")

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_topic_typed_in_other_capitals_that_is_a_link_out_is_refused(self):
        base = self.instance()
        foreign = self.write(self.folder / "somewhere-else" / "foreign.md", FOREIGN)
        self.file_link(base / "kb" / "notes.md", foreign)
        self.all_committed(base)
        for typed in ("notes", "Notes"):
            with self.subTest(typed):
                self.assertNothingCaptured(base, self.add(base, typed), "resolves outside")
                self.assertEqual(FOREIGN.encode("utf-8"), foreign.read_bytes())

    def test_a_backslash_divides_a_topic_on_every_system(self):
        base = self.instance()
        self.assertEqual(["kb/topic/new.md"], self.captured(self.add(base, "topic\\new")))
        self.assertEqual(["index.md", "topic", "topic/claim.md", "topic/new.md"], sorted(names(base / "kb")))

    def test_a_topic_with_a_backslash_that_is_no_topic_is_refused_on_every_system(self):
        for number, (typed, words) in enumerate((("sub\\index", "reserved file"), ("sub\\LOG.MD", "reserved file"),
                                                 ("\\new", "relative"), ("/new", "relative"),
                                                 ("topic\\..\\..\\new", "no '..'"))):
            with self.subTest(typed):
                base = self.instance("number-%d" % number)
                self.assertNothingCaptured(base, self.add(base, typed), words)

    def test_a_topic_typed_with_its_ending_in_capitals_gets_no_second_ending(self):
        base = self.instance()
        with self.subTest("a topic that is there"):
            self.assertEqual(["kb/topic/claim.md"], self.captured(self.add(base, "topic/claim.MD")))
        with self.subTest("a new one"):
            self.assertEqual(["kb/new.MD"], self.captured(self.add(base, "new.MD")))
            self.assertIn("- new (1 claim)", (base / "kb" / "index.md").read_bytes().decode("utf-8").splitlines())

    def test_a_topic_whose_file_ends_in_capitals_is_the_one_that_is_there(self):
        base = self.instance()
        self.write(base / "kb" / "Notes.MD", SECOND)
        self.all_committed(base)
        self.assertEqual(["kb/Notes.MD"], self.captured(self.add(base, "notes")))
        self.assertEqual(["Notes.MD", "index.md", "topic", "topic/claim.md"], sorted(names(base / "kb")))

    def test_a_query_finds_a_topic_in_every_spelling(self):
        base = self.knowledge_base()
        self.write(base / "kb" / "other.md", SECOND)
        for topic in ("TOPIC/claim", "Claim", "topic\\claim", "topic/claim.md", "claim.MD"):
            with self.subTest(topic):
                status, output, errors = self.tool(base, "kb_query.py", "--topic", topic)
                self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
                self.assertNotIn("no claims for topic", errors)
        with self.subTest("a topic that is not there is named as it was typed"):
            status, output, errors = self.tool(base, "kb_query.py", "--topic", "Claim,Not\\There")
            self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
            self.assertIn("no claims for topic(s): Not\\There\n", errors)


class ATopicTheDiskOpensByAnotherName(NamesInAKnowledgeBase):
    """The tools take "strasse" and "stra\u00dfe" as two names, and a Mac's disk commonly takes them as one. The topic of a
    capture, a file or a claims folder typed by the one is the entry that has the other, by its number on the disk.
    On a Mac nothing is played; on the other systems second_name plays such a disk."""

    PLAIN, SHARP = "strasse", "stra\u00dfe"

    def assertCapturedInto(self, base, name, outcome, index):
        """The claim went into `name`, which can be staged and passes a commit hook, and git's index then holds
        these names and no other."""
        self.assertEqual([name], self.captured(outcome))
        self.assertIn("Captured.", (base / name).read_bytes().decode("utf-8"))
        self.git(base, "--literal-pathspecs", "add", "--", "kb/index.md", name)
        self.assertPasses(base, 2)
        self.assertEqual(sorted(index), sorted(self.in_the_index(base)))

    def capture_into_a_file(self):
        for number, (there, typed) in enumerate(((self.PLAIN, self.SHARP), (self.SHARP, self.PLAIN))):
            with self.subTest("%s is there, %s is typed" % (ascii(there), ascii(typed))):
                base = self.instance("number-%d" % number)
                file = self.write(base / "kb" / (there + ".md"), SECOND)
                self.all_committed(base)
                index = self.in_the_index(base)
                how = self.second_name(file, typed + ".md")
                self.assertCapturedInto(base, "kb/%s.md" % there, self.add(base, typed, how=how), index)
                self.assertIn("c-secd", file.read_bytes().decode("utf-8"))

    def capture_into_a_folder(self):
        base = self.instance()
        old = self.write(base / "kb" / self.PLAIN / "old.md", SECOND)
        self.all_committed(base)
        index = self.in_the_index(base) + [b"kb/strasse/new.md"]
        how = self.second_name(old.parent, self.SHARP)
        self.assertCapturedInto(base, "kb/strasse/new.md", self.add(base, self.SHARP + "/new", how=how), index)
        self.assertEqual(["index.md", "strasse", "topic"], sorted(os.listdir(str(base / "kb"))))

    def check_a_file(self):
        for number, (there, typed) in enumerate(((self.PLAIN, self.SHARP), (self.SHARP, self.PLAIN))):
            with self.subTest("%s is there, %s is typed" % (ascii(there), ascii(typed))):
                base = self.knowledge_base("number-%d" % number)
                how = self.second_name(self.write(base / "kb" / (there + ".md"), SECOND), typed + ".md")
                status, output, errors = self.python(base, "-c", RUN_A_TOOL, self.tools, self.folder, how, "kb_lint.py",
                                                     "check", "kb/%s.md" % typed)
                self.assertEqual(0, status, output + errors)
                self.assertRegex(output, "^OK: 1 files - 1 claims")

    def judge_a_claims_folder(self):
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                config = base / ".kb-lint.yml"
                self.write(config, config.read_bytes().decode("utf-8").replace("\nkb_path: kb/",
                                                                               "\nkb_path: %s/" % self.SHARP))
                second = self.write(base / self.PLAIN / "second.md", text)
                self.git(base, "add", "strasse/second.md")
                how = self.second_name(second.parent, self.SHARP)
                status, output, errors = self.python(base, "-c", RUN_A_TOOL, self.tools, self.folder, how, "kb_lint.py",
                                                     "check", "--changed", "--hook")
                self.assertEqual(0 if passes else 1, status, output + errors)
                self.assertIn("OK: 1 files - 1 claims" if passes else "nokind", output)

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_a_topic_typed_by_the_other_name_is_the_file_that_is_there(self):
        self.capture_into_a_file()

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_a_topic_typed_by_the_other_name_is_the_file_that_is_there(self):
        self.capture_into_a_file()

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_a_new_topic_in_a_folder_typed_by_the_other_name_goes_into_the_folder_that_is_there(self):
        self.capture_into_a_folder()

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_a_new_topic_in_a_folder_typed_by_the_other_name_goes_into_the_folder_that_is_there(self):
        self.capture_into_a_folder()

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_a_file_typed_by_the_other_name_does_not_collide_with_itself(self):
        self.check_a_file()

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_a_file_typed_by_the_other_name_does_not_collide_with_itself(self):
        self.check_a_file()

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_a_claims_folder_that_the_config_names_by_the_other_name_is_judged(self):
        self.judge_a_claims_folder()

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_a_claims_folder_that_the_config_names_by_the_other_name_is_judged(self):
        self.judge_a_claims_folder()

    def test_where_the_file_that_was_typed_has_two_listed_names_none_is_picked(self):
        """A hard link, with two names that the listing shows. Which one was meant cannot be told, so the name stays
        as it was typed, and the refusal names it."""
        base = self.instance()
        file = self.write(base / "kb" / (self.PLAIN + ".md"), SECOND)
        os.link(str(file), str(base / "kb" / "other.md"))
        self.all_committed(base)
        how = self.second_name(file, self.SHARP + ".md")
        status, output, errors = self.add(base, self.SHARP, how=how)
        self.assertEqual(1, status, output + errors)
        self.assertIn("REFUSED -- NOTHING was written to kb/%s.md." % self.SHARP, errors)
        self.assertEqual(SECOND.encode("utf-8"), file.read_bytes())


    def test_where_one_of_two_files_that_may_be_meant_cannot_be_asked_none_is_picked(self):
        """The same hard link. The system does not say of other.md which file it is."""
        base = self.instance()
        file = self.write(base / "kb" / (self.PLAIN + ".md"), SECOND)
        os.link(str(file), str(base / "kb" / "other.md"))
        self.all_committed(base)
        self.second_name(file, self.SHARP + ".md")
        status, output, errors = self.add(base, self.SHARP, how="a listing without %s.md, and no answer for other.md"
                                                                % self.SHARP)
        self.assertEqual(1, status, output + errors)
        self.assertIn("REFUSED -- NOTHING was written to kb/%s.md." % self.SHARP, errors)

    def test_on_a_disk_without_numbers_a_name_that_no_listing_shows_stays_as_it_was_typed(self):
        """Two files, of which the listing shows one. Every number is 0, so by the numbers they would be one."""
        base = self.instance()
        other = self.write(base / "kb" / "single" / "other.md", SECOND)
        self.write(base / "kb" / "single" / (self.SHARP + ".md"), THIRD)
        self.all_committed(base)
        outcome = self.add(base, "single/" + self.SHARP, how="a listing without %s.md, and no numbers" % self.SHARP)
        self.assertEqual(["kb/single/%s.md" % self.SHARP], self.captured(outcome))
        self.assertEqual(SECOND.encode("utf-8"), other.read_bytes())

    def test_a_linked_folder_typed_by_the_other_name_is_not_taken_for_the_one_it_leads_to(self):
        base = self.instance()
        old = self.write(base / "kb" / "other" / "old.md", SECOND)
        self.all_committed(base)
        link = self.link(base / "kb" / self.PLAIN, old.parent, written=True)
        how = ""
        if sys.platform == "darwin":
            self.assertTrue(link.with_name(self.SHARP).exists(), "this disk tells the two names apart, so the test "
                                                                 "cannot show what it is for")
        else:
            self.link(link.with_name(self.SHARP), old.parent, written=True)
            how = "a folder of two names: %s and %s" % (self.PLAIN, self.SHARP)
        self.assertEqual(["kb/strasse/new.md"], self.captured(self.add(base, self.SHARP + "/new", how=how)))

    def test_a_capture_does_not_go_into_a_reserved_file_that_the_disk_opens_by_another_name(self):
        base = self.instance()
        config = base / ".kb-lint.yml"
        self.write(config, config.read_bytes().decode("utf-8").replace("\nreserved_files: [index.md, log.md]",
                                                                       "\nreserved_files: [index.md, strasse.md]"))
        reserved = self.write(base / "kb" / (self.PLAIN + ".md"), "# Made up\n")
        self.all_committed(base)
        before = (base / "kb" / "index.md").read_bytes()
        status, output, errors = self.add(base, self.SHARP, how=self.second_name(reserved, self.SHARP + ".md"))
        self.assertEqual(2, status, output + errors)
        self.assertIn("reserved file 'strasse.md'", errors)
        self.assertEqual((b"# Made up\n", before), (reserved.read_bytes(), (base / "kb" / "index.md").read_bytes()))


class AClaimsFolderOfTwoNames(NamesInAKnowledgeBase):
    """The config names the claims folder by a name that the disk opens and does not list, and git may hold the
    folder under either name, or under both. On a Mac this is asked of the disk itself, on Windows also of a short
    name (8.3) where the disk gives one. Elsewhere the second name is a link that no listing shows; git cannot be
    asked to stage a file behind it, so there the text is put into its index under the name."""

    PLAIN, SHARP = "strasse", "stra\u00dfe"

    def laid_out(self, way, state, name):
        """A knowledge base, all committed, whose claims folder git holds under the names `state` has: "typed",
        "listed" or both. Returns it with the two names and what the tool's process has to play."""
        base = self.instance(name)
        shown = "knowledge-claims" if way == "short" else self.PLAIN
        (base / "kb").rename(base / shown)
        typed, how = self.SHARP, ""
        if way == "short":
            import ctypes
            buffer = ctypes.create_unicode_buffer(1000)
            ctypes.windll.kernel32.GetShortPathNameW(str(base / shown), buffer, 1000)
            typed = Path(buffer.value).name
            if typed.lower() in ("", shown):
                DECLARED.append(self.id())
                self.skipTest("this disk gives no short names")
        elif way == "a Mac's":
            self.assertTrue((base / typed).exists(), "this disk tells the two names apart, so the test cannot show "
                                                     "what it is for")
        else:
            self.link(base / typed, base / shown, written=True)
            how = "a folder of two names: %s and %s" % (shown, typed)
        config = base / ".kb-lint.yml"
        self.write(config, config.read_bytes().decode("utf-8").replace("\nkb_path: kb/", "\nkb_path: %s/" % typed))
        self.git(base, "rm", "-q", "-r", "--cached", "kb")
        self.git(base, "add", ".kb-lint.yml")
        for folder in ([typed] if "typed" in state else []) + ([shown] if "listed" in state else []):
            self.into_the_index(base, {"%s/%s" % (folder, one): (base / shown / one).read_bytes()
                                       for one in ("index.md", "topic/claim.md")})
        self.git(base, "commit", "-q", "-m", "made up")
        return base, typed, shown, how

    def stage(self, base, name, how):
        if how:
            self.into_the_index(base, {name: (base / name).read_bytes()})
        else:
            self.git(base, "--literal-pathspecs", "add", "--", name)

    def unstage(self, base, name):
        """Take a file that is staged as it lies on the disk out of git's index, and leave the disk alone. `git rm`
        without -f asks the disk whether the two texts are the same. On Linux, where a symbolic link plays the folder's
        second name, it said that they are not, and a run was red here. So that is asked here, and git is told to go on."""
        on_the_disk = (base / name).read_bytes()
        self.assertEqual(on_the_disk.decode("utf-8"), self.git(base, "show", ":" + name))
        self.git(base, "rm", "-q", "--cached", "-f", "--", name)
        self.assertNotIn(name.encode("utf-8"), self.in_the_index(base))
        self.assertEqual(on_the_disk, (base / name).read_bytes())

    def assertJudges(self, base, how, name, text, passes):
        """The hook's answer to this text, staged as a new file of this name."""
        self.write(base / name, text)
        self.stage(base, name, how)
        for command in ("check", "fix"):
            status, output, both = self.run_tool(base, how, "kb_lint.py", command, "--changed", "--hook")
            self.assertEqual(0 if passes else 1, status, both)
            self.assertIn("OK: 1 files - 1 claims" if passes else "nokind", output, both)

    def assertCapturedOnce(self, base, how, folder):
        """A capture prints the names git has, and git holds each file once when they are staged."""
        before = self.in_the_index(base)
        outcome = self.add(base, "topic/claim", how=how)
        self.assertEqual(["%s/topic/claim.md" % folder], self.captured(outcome))
        printed = re.findall(r"(?m)^refreshed (\S+)$", outcome[1])
        self.assertEqual(["%s/index.md" % folder], printed)
        for name in printed + ["%s/topic/claim.md" % folder]:
            self.stage(base, name, how)
        self.assertEqual(before, self.in_the_index(base))
        self.assertIn("Captured.", self.git(base, "show", ":%s/topic/claim.md" % folder))

    def git_has_the_typed_name(self, way):
        base, typed, _shown, how = self.laid_out(way, "typed", "typed")
        with self.subTest("a sound staged text"):
            self.assertJudges(base, how, typed + "/second.md", SECOND, True)
        with self.subTest("an unsound one"):
            self.assertJudges(base, how, typed + "/second.md", UNSOUND, False)
        self.unstage(base, typed + "/second.md")
        (base / typed / "second.md").unlink()
        with self.subTest("a capture"):
            self.assertCapturedOnce(base, how, typed)
        with self.subTest("--as-of"):
            status, output, both = self.run_tool(base, how, "kb_query.py", "--as-of", "2099-01-01")
            self.assertEqual((0, ["c-ownn"]), (status, served(output)), both)
        with self.subTest("the whole folder, by each of its names"):
            for name in (typed, _shown, "."):
                status, _output, both = self.run_tool(base, how, "kb_lint.py", "check", name)
                self.assertEqual(0, status, both)

    def git_has_the_listed_name(self, way):
        base, typed, shown, how = self.laid_out(way, "listed", "listed")
        with self.subTest("a sound staged text"):
            self.assertJudges(base, how, shown + "/second.md", SECOND, True)
        with self.subTest("an unsound one"):
            self.assertJudges(base, how, shown + "/second.md", UNSOUND, False)
        self.unstage(base, shown + "/second.md")
        (base / shown / "second.md").unlink()
        with self.subTest("a capture"):
            self.assertCapturedOnce(base, how, shown)
        with self.subTest("without a repository"):
            (base / ".git").rename(base / "no-repository")
            status, output, both = self.run_tool(base, how, "kb_query.py")
            self.assertEqual(0, status, both)
            self.assertIn("c-ownn", served(output), both)

    def git_has_both_names(self, way):
        for which in ("typed", "listed"):
            with self.subTest("an unsound text staged under the %s name" % which):
                base, typed, shown, how = self.laid_out(way, "typed and listed", which)
                self.assertJudges(base, how, "%s/second.md" % (typed if which == "typed" else shown), UNSOUND, False)

    def git_has_one_file_twice(self, way):
        """One file on the disk, and in git a text under both names. The claim keeps its id, and every text is in a place
        that the README names: where the two are one text, staged under the listed name or under both, and where each has
        a claim of its own and the disk's file has one more. Then the last commit alone has the claim c-this."""
        for staged in (["listed"], ["listed", "typed"], ["three texts"]):
            with self.subTest("staged: " + " and ".join(staged)):
                base, typed, shown, how = self.laid_out(way, "typed and listed", "-".join(staged).replace(" ", "-"))
                second, listed, ids = typed + "/topic/claim.md", shown + "/topic/claim.md", {"c-ownn"}
                if staged == ["three texts"]:
                    self.into_the_index(base, {second: OWN + OF_THIS_SIDE})
                    self.git(base, "commit", "-q", "-m", "made up")
                    self.into_the_index(base, {second: OWN + OF_THE_OTHER, listed: OWN + ONE_MORE % ("Three.", "c-thre")})
                    self.write(base / listed, OWN + ONE_MORE % ("Four.", "c-four"))
                    ids = {"c-ownn", "c-this", "c-othr", "c-thre", "c-four"}
                else:
                    self.write(base / listed, OWN + "\nMore.\n")
                    for name in [listed, second][:len(staged)]:
                        self.stage(base, name, how)
                self.assertOneFileForBoth(base, (listed, second), listed, ids, how)

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_one_file_that_git_holds_under_both_names_of_the_folder_keeps_its_claim(self):
        self.git_has_one_file_twice("a Mac's")

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_one_file_that_git_holds_under_both_names_of_the_folder_keeps_its_claim(self):
        self.git_has_one_file_twice("played")

    @only_on("win32", SHORT_NAMES)
    def test_one_file_that_git_holds_under_the_short_name_of_the_folder_too_keeps_its_claim(self):
        self.git_has_one_file_twice("short")

    def test_of_two_files_that_have_one_id_a_claim_gets_a_new_one_as_before(self):
        base = self.repository()
        self.write(base / "kb" / "second.md", OWN)
        self.git(base, "add", "kb/second.md")
        status, output, _, both = self.hook(base)
        self.assertEqual(1, status, both)
        self.assertIn("remove the `id:` from the claim that should get a new one and stage that file", output, both)
        self.assertNotIn("one file for both names", output, both)

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_the_claims_folder_goes_by_the_typed_name_where_git_has_that_alone(self):
        self.git_has_the_typed_name("a Mac's")

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_the_claims_folder_goes_by_the_typed_name_where_git_has_that_alone(self):
        self.git_has_the_typed_name("played")

    @only_on("win32", SHORT_NAMES)
    def test_a_claims_folder_typed_by_its_short_name_goes_by_that_where_git_has_it_alone(self):
        self.git_has_the_typed_name("short")

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_the_claims_folder_goes_by_the_listed_name_where_git_has_that_or_neither(self):
        self.git_has_the_listed_name("a Mac's")

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_the_claims_folder_goes_by_the_listed_name_where_git_has_that_or_neither(self):
        self.git_has_the_listed_name("played")

    @only_on("win32", SHORT_NAMES)
    def test_a_claims_folder_typed_by_its_short_name_goes_by_the_listed_one_where_git_has_that_or_neither(self):
        self.git_has_the_listed_name("short")

    @only_on("darwin", TAKES_A_SHARP_S)
    def test_on_a_mac_a_commit_hook_judges_the_claims_folder_under_both_names_where_git_has_both(self):
        self.git_has_both_names("a Mac's")

    @only_on(("win32", "linux"), PLAYS_A_SHARP_S)
    def test_as_on_a_mac_a_commit_hook_judges_the_claims_folder_under_both_names_where_git_has_both(self):
        self.git_has_both_names("played")

    @only_on("win32", SHORT_NAMES)
    def test_a_commit_hook_judges_the_claims_folder_under_its_short_name_too_where_git_has_both(self):
        self.git_has_both_names("short")


class AKnowledgeBaseNamedToACommand(NamesInAKnowledgeBase):
    """register-work-path and verify-boundary, given a folder in other capitals than the disk has."""

    def declare(self, folder):
        return self.a_tool(self.folder, "kb_capture.py", "register-work-path", "--path", folder, "--operator-confirm")

    def the_instance_below(self, folder):
        """A knowledge base in this folder, which is the root of the instance `work`."""
        base = self.instance("%s/knowledge" % folder)
        self.setting("KB_MANIFEST", "work:\n  root: %s\n  remote_owner: made-up\n  identity: made.up@example.invalid\n"
                                    % base.as_posix())

    def listed(self):
        file = self.folder / "settings" / SETTINGS["KB_WORKPATHS"]
        return file.read_bytes().decode("utf-8").splitlines() if file.exists() else []

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_folder_that_holds_a_knowledge_base_is_refused_as_a_work_folder_in_any_capitals(self):
        self.the_instance_below("outer")
        for name in ("outer", "OUTER"):
            with self.subTest(name):
                status, output, errors = self.declare(self.typed(name))
                self.assertEqual(2, status, output + errors)
                self.assertIn("contains the 'work' KB root", errors)
                self.assertEqual([], self.listed())

    @only_on("linux", "it needs a disk on which two names that differ in capitals only are two folders")
    def test_a_folder_beside_one_that_holds_a_knowledge_base_is_a_work_folder_of_its_own(self):
        self.the_instance_below("outer")
        beside = self.folder / "OUTER"
        beside.mkdir()
        status, output, errors = self.declare(beside)
        self.assertEqual(0, status, output + errors)
        self.assertEqual([str(beside)], self.listed())

    def test_on_a_disk_without_numbers_a_folder_that_holds_no_knowledge_base_can_be_a_work_folder(self):
        self.the_instance_below("outer")
        office = self.folder / "office"
        office.mkdir()
        status, output, errors = self.python(self.folder, "-c", REGISTRY, self.tools, self.folder,
                                             "a disk without numbers", "declare", office)
        self.assertEqual(0, status, output + errors)
        self.assertEqual([str(office)], self.listed())

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_the_boundary_check_names_the_knowledge_base_as_the_disk_does(self):
        self.instance("knowledge")
        for name in ("knowledge", "KNOWLEDGE"):
            with self.subTest(name):
                status, output, errors = self.a_tool(self.folder, "kb_capture.py", "verify-boundary", "--repo",
                                                     self.typed(name))
                self.assertEqual((0, "boundary OK: knowledge is instance 'work'\n"), (status, output), errors)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_the_boundary_check_blocks_a_knowledge_base_of_another_owner_in_any_capitals(self):
        base = self.instance("knowledge")
        self.git(base, "remote", "set-url", "origin", "https://github.com/somebody-else/knowledge.git")
        for name in ("knowledge", "KNOWLEDGE"):
            with self.subTest(name):
                status, output, errors = self.a_tool(self.folder, "kb_capture.py", "verify-boundary", "--repo",
                                                     self.typed(name))
                self.assertEqual((1, ""), (status, output), errors)
                self.assertIn("BLOCKED -- instance 'work' expects remote owner 'made-up'", errors)


class OneFileUnderTwoNames(NamesInAKnowledgeBase):
    """Git holds two names, and the disk has one file for both, which it lists by one of them or by a third. An id under both
    is then no reason for a new one: it is one claim, or git holds two texts that have it. For the claims folder itself this
    is asked in AClaimsFolderOfTwoNames. Where the disk lists both names, or has nothing under one, the advice stays."""

    def listed(self, base):
        """The one topic file of this knowledge base beside those of every one, by the name that the disk lists."""
        found = ["kb/" + name for name in names(base / "kb") if name.endswith(".md")
                 and name not in ("index.md", "topic/claim.md")]
        self.assertEqual(1, len(found), "this disk has more files, so the test cannot show what it is for")
        return found[0]

    def in_a_clone(self, name, files):
        """A clone on this disk of a knowledge base in which these texts were committed, on a disk that holds them all."""
        origin, base = self.repository(name + "-origin"), self.folder / name
        self.git(origin, "rm", "-q", "-r", "kb/topic")
        self.into_the_index(origin, files)
        self.git(origin, "commit", "-q", "-m", "made up")
        self.git(self.folder, "clone", "-q", str(origin), str(base))
        return base

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_in_a_clone_every_text_under_names_that_differ_in_capitals_is_named(self):
        """All were committed on a disk that holds them side by side. For two folders the clone lists the name of the one
        and has the text of the other, so what is on the disk is not the text of the name that is listed. Where folder and
        file differ, it lists a name that git does not have, and so it does after a rename."""
        third = OWN + ONE_MORE % ("From a third text.", "c-thrd")
        for number, (held, renamed) in enumerate(((("kb/Topic/a.md", "kb/topic/a.md"), ""), (("kb/Notes.md", "kb/notes.md"), ""),
                                                  (("kb/Topic/A.md", "kb/topic/a.md"), ""),
                                                  (("kb/Notes.md", "kb/notes.md"), "kb/NOTES.md"),
                                                  (("kb/Topic/A.md", "kb/topic/a.md", "kb/Topic/a.md"), ""))):
            with self.subTest(" and ".join(held) + (", renamed" if renamed else "")):
                base = self.in_a_clone("clone-%d" % number, dict(zip(held, (OWN + OF_THIS_SIDE, OWN + OF_THE_OTHER, third))))
                listed = self.listed(base)
                if renamed:
                    self.renamed(base, listed, renamed)
                    listed = self.listed(base)
                self.assertEqual(len(held) == 2 and number < 2, listed in held[:2])
                text = (base / listed).read_bytes().decode("utf-8")
                self.write(base / listed, text + ONE_MORE % ("Four.", "c-four"))
                self.git(base, "add", held[1])      # by a name that git has: by a third one it stages nothing, without a word
                self.assertIn("c-four", self.git(base, "show", ":" + held[1]))
                self.assertOneFileForBoth(base, held, listed, {"c-ownn", "c-this", "c-othr", "c-four"}
                                          | ({"c-thrd"} if len(held) == 3 else set()))

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_in_a_clone_that_shows_one_of_two_texts_copies_come_before_the_merge(self):
        """The two have no id in common, so this line is all that is said, and the commit passes."""
        for number, held in enumerate((("kb/Topic/a.md", "kb/topic/a.md"), ("kb/Notes.md", "kb/notes.md"))):
            with self.subTest("%s and %s" % held):
                base = self.in_a_clone("clone-%d" % number, dict(zip(held, (SECOND, THIRD))))
                listed = self.listed(base)
                text = (base / listed).read_bytes().decode("utf-8")
                self.write(base / listed, text + ONE_MORE % ("Four.", "c-four"))
                self.git(base, "add", listed)
                status, output, errors, both = self.hook(base)
                self.assertEqual(0, status, both)
                self.assertRegex(output, "(?m)^OK: 1 files ", both)
                self.assertAsksForCopies(errors)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_in_a_merge_a_claim_that_was_staged_over_is_found_on_the_other_side(self):
        """The user took the own file back, which git calls changed, and staged it under the other name too. Then only the
        commit that is being merged has the claim that the other side brought."""
        base = self.repository()
        self.git(base, "switch", "-q", "-c", "other")
        self.into_the_index(base, {"kb/notes.md": SECOND + OF_THE_OTHER})
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "switch", "-q", "-f", "main")
        self.write(base / "kb" / "Notes.md", SECOND + OF_THIS_SIDE)
        self.git(base, "add", "kb/Notes.md")
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "merge", "-q", "--no-commit", "other")
        (base / "kb" / "notes.md").unlink()
        self.write(base / "kb" / "Notes.md", SECOND + OF_THIS_SIDE)
        self.into_the_index(base, {"kb/notes.md": SECOND + OF_THIS_SIDE})
        self.assertOneFileForBoth(base, ("kb/Notes.md", "kb/notes.md"), self.listed(base), {"c-secd", "c-this", "c-othr"})

    def test_one_text_under_a_name_with_ss_and_one_with_a_sharp_s_is_one_file(self):
        """On a Mac nothing is played. Elsewhere the second name is a hard link that no listing shows. Git has the one name,
        a capture went into the file, and the user staged the other: as a file, and as a folder."""
        for name, other in (("strasse.md", "stra\u00dfe.md"), ("stra\u00dfe.md", "strasse.md")):
            with self.subTest("%s is listed" % ascii(name)):
                base = self.repository("listed-" + ("plain" if name == "strasse.md" else "sharp"))
                file = self.write(base / "kb" / name, SECOND + OF_THIS_SIDE)
                self.into_the_index(base, {"kb/" + other: SECOND})
                self.git(base, "commit", "-q", "-m", "made up")
                self.into_the_index(base, {"kb/" + name: SECOND + OF_THIS_SIDE})
                self.assertOneFileForBoth(base, ("kb/" + name, "kb/" + other), "kb/" + name, {"c-secd", "c-this"},
                                          self.second_name(file, other))
        with self.subTest("a folder"):
            base = self.repository("a-folder")
            file = self.write(base / "kb" / "strasse" / "new.md", SECOND + OF_THIS_SIDE)
            self.into_the_index(base, {"kb/stra\u00dfe/new.md": SECOND})
            self.git(base, "commit", "-q", "-m", "made up")
            self.into_the_index(base, {"kb/strasse/new.md": SECOND + OF_THIS_SIDE})
            if sys.platform != "darwin":        # the folder's second name really opens it
                self.link(base / "kb" / "stra\u00dfe", file.parent)
            how = "" if sys.platform == "darwin" else "a folder of two names: strasse and stra\u00dfe"
            self.assertOneFileForBoth(base, ("kb/strasse/new.md", "kb/stra\u00dfe/new.md"), "kb/strasse/new.md",
                                      {"c-secd", "c-this"}, how)

    @only_on("win32", SHORT_NAMES)
    def test_a_topic_file_under_its_short_name_is_one_file(self):
        import ctypes
        base = self.repository()
        file = self.write(base / "kb" / "a-name-that-is-long.md", SECOND + OF_THIS_SIDE)
        buffer = ctypes.create_unicode_buffer(1000)
        ctypes.windll.kernel32.GetShortPathNameW(str(file), buffer, 1000)
        short = Path(buffer.value).name
        if short.lower() in ("", file.name):
            DECLARED.append(self.id())
            self.skipTest("this disk gives no short names")
        self.into_the_index(base, {"kb/" + short: SECOND})
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "add", "kb/" + file.name)
        self.assertOneFileForBoth(base, ("kb/" + file.name, "kb/" + short), "kb/" + file.name, {"c-secd", "c-this"})

    def the_advice_stays(self, base, name):
        """The claim of kb/topic/claim.md, staged under this name too, is one that should get a new id."""
        self.into_the_index(base, {name: OWN})
        status, output, _, both = self.hook(base)
        self.assertEqual(1, status, both)
        self.assertIn("remove the `id:` from the claim that should get a new one and stage that file", output, both)
        self.assertNotIn("one file for both names", output, both)

    def test_two_hard_links_that_the_disk_lists_are_two_files(self):
        base = self.repository()
        os.link(str(base / "kb" / "topic" / "claim.md"), str(base / "kb" / "topic" / "other.md"))
        self.the_advice_stays(base, "kb/topic/other.md")

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_a_linked_folder_beside_the_one_it_leads_to_is_a_name_of_its_own(self):
        base = self.repository()
        self.link(base / "kb" / "joined", base / "kb" / "topic")
        self.the_advice_stays(base, "kb/joined/claim.md")

    def test_a_name_that_the_disk_does_not_have_is_a_file_of_its_own(self):
        self.the_advice_stays(self.repository(), "kb/not-there.md")


class NamesThatDifferInTheirSpellingOnly(NamesInAKnowledgeBase):
    """Two files, or two folders, whose names differ in capitals or in how an accent is written only. A clone on
    another system may not be able to hold both, so the tools name them once and ask for them to be merged. The
    exit status is not changed by it, and nothing is deleted or renamed."""

    def said_by_each_tool(self, base, *pairs):
        before = names(base / "kb")
        for tool in (["kb_lint.py", "check"], ["kb_lint.py", "check", "kb/topic/claim.md"], ["kb_lint.py", "fix"],
                     ["kb_query.py"], ["kb_query.py", "--quiet"]):
            with self.subTest(" ".join(tool)):
                status, output, errors = self.tool(base, *tool)
                self.assertEqual(0, status, output + errors)
                for one, other in pairs:
                    self.assertNamesThePair(errors, one, other)
                self.assertAsksForCopies(errors, len(pairs))
        self.assertEqual(before, names(base / "kb"))

    @only_on(("win32", "linux"), TELLS_ACCENTS_APART)
    def test_two_files_that_differ_in_an_accent_are_named(self):
        base = self.knowledge_base()
        self.write(base / "kb" / (COMPOSED + ".md"), SECOND)
        self.write(base / "kb" / (DECOMPOSED + ".md"), THIRD)
        self.said_by_each_tool(base, ("kb/caf\\xe9.md", "kb/cafe\\u0301.md"))

    @only_on("linux", TELLS_CAPITALS_APART)
    def test_two_files_and_two_folders_that_differ_in_capitals_are_named(self):
        base = self.knowledge_base()
        self.write(base / "kb" / "topic" / "notes.md", SECOND)
        self.write(base / "kb" / "topic" / "Notes.md", THIRD)
        self.said_by_each_tool(base, ("kb/topic/Notes.md", "kb/topic/notes.md"))
        self.write(base / "kb" / "Topic" / "near.md", NEAR)
        self.said_by_each_tool(base, ("kb/topic/Notes.md", "kb/topic/notes.md"), ("kb/Topic", "kb/topic"))

    def test_a_commit_hook_says_nothing_of_two_files_that_differ_in_ss_and_a_sharp_s(self):
        """A Mac's disk commonly takes them as one, and the line that asks for two files to be merged names no such pair. Only
        an id that both have is a reason to name them (OneFileUnderTwoNames). In git's index alone, so that this can be
        asked on every system."""
        base = self.repository()
        self.into_the_index(base, {"kb/strasse.md": SECOND, "kb/stra\u00dfe.md": THIRD})
        status, output, errors, both = self.hook(base)
        self.assertEqual((0, ""), (status, errors), both)
        self.assertRegex(output, "(?m)^OK: 2 files ", both)

    @only_on(("win32", "linux"), TELLS_A_SHARP_S)
    def test_a_knowledge_base_without_such_names_gets_no_word_of_them(self):
        """Two of its names differ in more than their spelling, though some comparisons take them as one."""
        base = self.knowledge_base()
        self.write(base / "kb" / "strasse.md", SECOND)
        self.write(base / "kb" / "stra\u00dfe.md", THIRD)
        self.assertEqual({"strasse.md", "stra\u00dfe.md"}, {name for name in names(base / "kb") if "stra" in name},
                         "this disk takes the two names as one, so the test cannot show what it is for")
        status, output, errors = self.tool(base, "kb_lint.py", "check")
        self.assertEqual((0, ""), (status, errors), output + errors)

    def test_a_commit_hook_judges_both_files_and_names_them(self):
        for name, one, other, passes in (("both-sound", SECOND, THIRD, True), ("the-second-unsound", SECOND, UNSOUND, False),
                                         ("the-first-unsound", UNSOUND, THIRD, False)):
            with self.subTest(name):
                base = self.repository(name)
                self.into_the_index(base, {"kb/Notes.md": one, "kb/notes.md": other})
                self.write(base / "kb" / "notes.md", SECOND)
                if passes:
                    self.assertPasses(base, 2)
                else:
                    self.assertRefusesTheUnsoundText(base)
                self.assertNamesThePair(self.hook(base)[2], "kb/Notes.md", "kb/notes.md")

    def test_a_commit_hook_reads_each_file_of_a_folder_that_git_has_in_two_spellings(self):
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                self.into_the_index(base, {"kb/Topic/a.md": text})
                self.write(base / "kb" / "topic" / "a.md", SECOND)
                if passes:
                    self.assertPasses(base, 1)
                else:
                    self.assertRefusesTheUnsoundText(base)
                self.assertNamesThePair(self.hook(base)[2], "kb/Topic", "kb/topic")

    def test_two_such_files_outside_the_knowledge_base_are_no_business_of_a_commit_hook(self):
        base = self.repository()
        self.into_the_index(base, {"README.md": "one\n", "readme.md": "other\n"})
        self.write(base / "kb" / "second.md", SECOND)
        self.git(base, "add", "kb/second.md")
        self.assertPasses(base, 1)
        self.assertEqual("", self.hook(base)[2])

    def test_as_of_a_date_with_such_files(self):
        base = self.repository()
        self.into_the_index(base, {"kb/Notes.md": SECOND, "kb/notes.md": THIRD})
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01")
        self.assertIn("kb/Notes.md", errors, output)
        self.assertIn("kb/notes.md", errors, output)
        if this_system() == "linux":
            self.assertEqual((0, ["c-ownn", "c-secd", "c-thrd"]), (status, sorted(served(output))), output + errors)
            self.assertNamesThePair(errors, "kb/Notes.md", "kb/notes.md")
        else:
            self.assertEqual((2, ""), (status, output), errors)
            self.assertIn("a system that tells capitals apart", errors)

    def test_as_of_a_date_with_two_such_folders_serves_what_is_in_both(self):
        base = self.repository()
        self.into_the_index(base, {"kb/Topic/a.md": SECOND})
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01")
        self.assertEqual((0, ["c-ownn", "c-secd"]), (status, sorted(served(output))), output + errors)
        self.assertNamesThePair(errors, "kb/Topic", "kb/topic")

    @only_on("linux", TELLS_CAPITALS_APART)
    def test_as_of_a_date_with_the_claims_folder_in_two_spellings_names_what_it_does_not_read(self):
        base = self.repository()
        self.into_the_index(base, {"KB/topic/other.md": SECOND, "KB/third.md": THIRD})
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01", "--quiet")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
        for name in ("KB/topic/other.md", "KB/third.md"):
            said = [line for line in errors.splitlines() if name in line]
            self.assertEqual(1, len(said), errors)
            self.assertRegex(said[0], "NOT READ -- .*KB.*kb")
        self.assertNotIn("kb/topic/claim.md", errors)


class WhatACommitHookJudges(NamesInAKnowledgeBase):
    """A commit hook judges the text that git's index holds, for each name the index gives. The disk is asked one
    thing about such a file: whether a link takes it out of the knowledge base."""

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_two_staged_names_that_lead_to_one_file_are_judged_each_by_its_own_text(self):
        """kb/joined/claim.md is staged while kb/joined leads to a folder beside the claims; then the link is made
        to lead to kb/topic, and kb/topic/claim.md is staged."""
        for text, own in ((UNSOUND, SECOND), (THIRD, UNSOUND)):
            with self.subTest("unsound behind the link" if text is UNSOUND else "unsound under its own name"):
                base = self.repository("behind" if text is UNSOUND else "own")
                self.into_the_index(base, {"kb/joined/claim.md": text})
                self.link(base / "kb" / "joined", base / "kb" / "topic")
                self.write(base / "kb" / "topic" / "claim.md", own)
                self.git(base, "add", "kb/topic/claim.md")
                self.assertEqual([b"kb/joined/claim.md", b"kb/topic/claim.md"], self.in_the_index(base)[2:4])
                self.assertRefusesTheUnsoundText(base)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_staged_file_that_a_link_to_another_one_has_replaced_is_judged_by_its_own_text(self):
        base = self.repository()
        self.into_the_index(base, {"kb/topic/linked.md": UNSOUND})
        self.write(base / "kb" / "topic" / "claim.md", SECOND)
        self.git(base, "add", "kb/topic/claim.md")
        self.file_link(base / "kb" / "topic" / "linked.md", base / "kb" / "topic" / "claim.md")
        self.assertRefusesTheUnsoundText(base)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_after_a_rename_in_capitals_the_staged_text_is_judged(self):
        for name, folder in (("kb/topic/claim.md", "kb/topic"), ("kb/second.md", "kb/second.md")):
            for text, passes in ((SECOND, True), (UNSOUND, False)):
                with self.subTest("%s, %s" % (folder, "sound" if passes else "unsound")):
                    base = self.repository("%s-%s" % (len(folder), passes))
                    self.write(base / name, text)
                    self.git(base, "add", name)
                    self.write(base / name, SECOND)
                    self.renamed(base, folder, folder.replace("kb/topic", "kb/Topic").replace("second", "Second"))
                    if passes:
                        self.assertPasses(base, 1)
                    else:
                        self.assertRefusesTheUnsoundText(base)

    def test_a_file_behind_a_link_to_a_folder_of_the_same_knowledge_base_is_judged_by_its_staged_text(self):
        for text, passes in ((NEAR, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                near = self.write(base / "beside-kb" / "near.md", NEAR)
                self.link(base / "kb" / "joined", near.parent)
                self.into_the_index(base, {"kb/joined/near.md": text})
                if passes:
                    self.assertPasses(base, 1)
                else:
                    self.assertRefusesTheUnsoundText(base)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_staged_link_to_a_single_file_of_the_same_knowledge_base_does_not_collide_with_itself(self):
        base = self.repository()
        near = self.write(base / "beside-kb" / "near.md", NEAR)
        self.file_link(base / "kb" / "topic" / "linked.md", near)
        self.git(base, "add", "kb/topic/linked.md")
        self.assertPasses(base, 1)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_link_that_was_committed_earlier_holds_no_claims_for_a_commit_hook(self):
        base = self.repository()
        near = self.write(base / "beside-kb" / "near.md", NEAR)
        self.file_link(base / "kb" / "topic" / "linked.md", near)
        self.all_committed(base)
        self.write(base / "kb" / "second.md", NEAR)
        self.git(base, "add", "kb/second.md")
        self.assertPasses(base, 1)

    def test_a_claims_folder_that_git_has_in_other_capitals_is_judged(self):
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                self.git(base, "rm", "-q", "-r", "--cached", "kb")
                index = (base / "kb" / "index.md").read_bytes().decode("utf-8")
                self.into_the_index(base, {"KB/index.md": index, "KB/topic/claim.md": text})
                self.write(base / "kb" / "topic" / "claim.md", SECOND)
                if passes:
                    self.assertPasses(base, 2)
                else:
                    self.assertRefusesTheUnsoundText(base)

    def test_a_staged_file_whose_ending_is_in_capitals_is_judged(self):
        base = self.repository()
        self.write(base / "kb" / "Notes.MD", UNSOUND)
        self.git(base, "add", "kb/Notes.MD")
        self.assertRefusesTheUnsoundText(base)
        with self.subTest("without --hook"):
            status, output, errors = self.tool(base, "kb_lint.py", "check", "--changed")
            self.assertEqual(1, status, output + errors)
            self.assertIn("nokind", output)

    def test_a_file_that_git_leaves_out_of_the_working_tree_does_not_stop_a_commit_hook(self):
        base = self.repository()
        self.git(base, "update-index", "--skip-worktree", "kb/topic/claim.md")
        (base / "kb" / "topic" / "claim.md").unlink()
        self.write(base / "kb" / "second.md", SECOND)
        self.git(base, "add", "kb/second.md")
        self.assertPasses(base, 1)

    def test_a_staged_text_is_read_through_the_filters_git_has_for_the_file(self):
        """Git keeps the claim in a form in which it is none. The filter can be a script in the repository, and git
        can know of it from a .gitattributes that is not in git itself."""
        for name, script, required, tracked in (("a-script", True, "false", True),
                                                ("a-required-script", True, "true", True),
                                                ("attributes-not-in-git", False, "false", False)):
            for text, disk, passes in ((UNSOUND, SECOND, False), (SECOND, UNSOUND, True)):
                with self.subTest("%s, %s" % (name, "sound" if passes else "unsound")):
                    base = self.with_a_filter("%s-%s" % (name, passes), script, required, tracked)
                    self.write(base / "kb" / "second.md", text)
                    self.git(base, "add", "kb/second.md")
                    self.assertIn("\n@ [", self.git(base, "cat-file", "blob", ":kb/second.md"))
                    self.write(base / "kb" / "second.md", disk)
                    if passes:
                        self.assertPasses(base, 1)
                        self.assertIn("OK: 1 files - 1 claims", self.hook(base)[1])
                    else:
                        self.assertRefusesTheUnsoundText(base)
            with self.subTest("%s, a fix writes into the file" % name):
                base = self.with_a_filter(name + "-fix", script, required, tracked)
                self.write(base / "kb" / "second.md", OWN_WITHOUT_ID)
                self.git(base, "add", "kb/second.md")
                status, output, _, both = self.hook(base, "fix")
                self.assertEqual(0, status, both)
                self.assertIn("wrote: kb/second.md", output, both)
                self.assertRegex((base / "kb" / "second.md").read_bytes().decode("utf-8"), r"\bid: c-\w{4}\b")

    def test_a_staged_text_goes_by_the_attributes_in_the_index_where_the_disk_has_none(self):
        """As `git add` does. The text is staged before .gitattributes goes from the disk."""
        for text, disk, passes in ((UNSOUND, SECOND, False), (SECOND, UNSOUND, True)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.with_a_filter("sound" if passes else "unsound", False, "false", True)
                self.write(base / "kb" / "second.md", text)
                self.git(base, "add", "kb/second.md")
                (base / ".gitattributes").unlink()
                self.write(base / "kb" / "second.md", disk)
                if passes:
                    self.assertPasses(base, 1)
                    self.assertIn("OK: 1 files - 1 claims", self.hook(base)[1])
                else:
                    self.assertRefusesTheUnsoundText(base)

    def where_the_attributes_are_not_an_ordinary_file(self):
        """A repository in which kb/second.md is staged through a filter that git knows of from the index alone. Gives
        for a sound and an unsound staged text, each with another one on the disk: whether it passes, and the
        repository."""
        for text, disk, passes in ((UNSOUND, SECOND, False), (SECOND, UNSOUND, True)):
            base = self.with_a_filter("sound" if passes else "unsound", False, "false", True)
            self.write(base / "kb" / "second.md", text)
            self.git(base, "add", "kb/second.md")
            (base / ".gitattributes").unlink()
            self.write(base / "kb" / "second.md", disk)
            yield passes, base

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_staged_text_goes_by_the_attributes_in_the_index_where_the_disk_has_a_link_for_them(self):
        """Git does not follow such a link. Git itself is asked first by which attributes it then goes."""
        for passes, base in self.where_the_attributes_are_not_an_ordinary_file():
            with self.subTest("sound" if passes else "unsound"):
                self.file_link(base / ".gitattributes", self.write(base / "other-rules", "kb/second.md -filter\n"))
                self.assertEqual("kb/second.md: filter: signs\n",
                                 self.git(base, "check-attr", "filter", "--", "kb/second.md"),
                                 "git does not go by the index where .gitattributes is a link, so there is nothing "
                                 "here for the tool to do as git does")
                if passes:
                    self.assertPasses(base, 1)
                    self.assertIn("OK: 1 files - 1 claims", self.hook(base)[1])
                else:
                    self.assertRefusesTheUnsoundText(base)

    @only_on("win32", "it plays on Windows what the test before it asks of the other systems")
    def test_as_with_a_link_for_the_attributes_a_staged_text_goes_by_those_in_the_index(self):
        """What git does with such a link is not shown by this."""
        for passes, base in self.where_the_attributes_are_not_an_ordinary_file():
            for command in ("check", "fix"):
                with self.subTest("%s, %s" % ("sound" if passes else "unsound", command)):
                    status, output, errors = self.python(base, "-c", WITH_LINKED_ATTRIBUTES, self.tools, command)
                    self.assertEqual(0 if passes else 1, status, output + errors)
                    self.assertIn("OK: 1 files - 1 claims" if passes else "nokind", output)

    def with_a_filter(self, name, script, required, tracked):
        """A repository in which kb/second.md goes through a filter."""
        base = self.repository(name)
        self.write(base / "tools" / "smudge", "#!/bin/sh\nexec %s\n" % SMUDGE)
        for key, value in (("clean", CLEAN), ("smudge", "sh ./tools/smudge" if script else SMUDGE), ("required", required)):
            self.git(base, "config", "filter.signs." + key, value)
        self.write(base / ".gitattributes", "kb/second.md filter=signs\n")
        if tracked:
            self.git(base, "add", ".gitattributes")
            self.git(base, "commit", "-q", "-m", "made up")
        return base

    def test_a_staged_text_that_git_cannot_hand_over_stops_a_commit_hook(self):
        base = self.with_a_filter("knowledge-base", True, "true", True)
        self.write(base / "kb" / "second.md", SECOND)
        self.git(base, "add", "kb/second.md")
        self.write(base / "kb" / "second.md", SECOND + "\nMore.\n")
        (base / "tools" / "smudge").unlink()
        for command in ("check", "fix"):
            status, output, errors, both = self.hook(base, command)
            self.assertEqual((2, ""), (status, output), both)
            self.assertIn("`git cat-file` exited 128", errors, both)
            self.assertIn("Re-run once git is healthy", errors, both)

    def test_the_text_of_a_link_goes_through_no_filter(self):
        """As in a checkout. The filter is required, and it fails on the text of the link, which was committed earlier.
        All in git's index, since Windows does not make such a link without special rights."""
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                for key, value in (("clean", "cat"), ("smudge", "false"), ("required", "true")):
                    self.git(base, "config", "filter.refuses." + key, value)
                self.write(base / ".gitattributes", "kb/linked.md filter=refuses\n")
                self.git(base, "add", ".gitattributes")
                self.into_the_index(base, {"kb/linked.md": "topic/claim.md"}, mode=b"120000")
                self.git(base, "commit", "-q", "-m", "made up")
                self.write(base / "kb" / "second.md", text)
                self.git(base, "add", "kb/second.md")
                if passes:
                    self.assertPasses(base, 1)
                else:
                    self.assertRefusesTheUnsoundText(base)

    def test_a_link_whose_text_is_not_utf_8_does_not_end_a_commit_hook(self):
        """It leads to a name that an old system wrote. It was committed earlier, and it holds no claims."""
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                self.into_the_index(base, {"kb/linked.md": b"topic/caf\xe9.md"}, mode=b"120000")
                self.git(base, "commit", "-q", "-m", "made up")
                self.write(base / "kb" / "second.md", text)
                self.git(base, "add", "kb/second.md")
                if passes:
                    self.assertPasses(base, 1)
                else:
                    self.assertRefusesTheUnsoundText(base)

    def test_a_staged_file_whose_name_holds_a_line_end_is_judged_by_its_own_text(self):
        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("sound" if passes else "unsound"):
                base = self.repository("sound" if passes else "unsound")
                self.git(base, "config", "core.protectNTFS", "false")   # Windows' git takes no such name otherwise
                self.into_the_index(base, {"kb/two\nlines.md": text, "kb/third.md": THIRD})
                if passes:
                    self.assertPasses(base, 2)
                else:
                    self.assertRefusesTheUnsoundText(base)

    def test_a_file_whose_changes_git_was_told_not_to_look_for_is_judged_by_its_staged_text(self):
        for bit in ("--assume-unchanged", "--skip-worktree"):
            for text, disk, passes in ((UNSOUND, SECOND, False), (SECOND, UNSOUND, True), (UNSOUND, None, False),
                                       (SECOND, None, True)):
                name = "%s-%s-%s" % (bit[2:], "sound" if passes else "unsound", "there" if disk else "gone")
                with self.subTest(name):
                    base = self.repository(name)
                    second = self.write(base / "kb" / "second.md", text)
                    self.git(base, "add", "kb/second.md")
                    self.git(base, "update-index", bit, "kb/second.md")
                    if disk:
                        self.write(second, disk)
                    else:
                        second.unlink()
                    self.assertEqual("", self.git(base, "diff", "--name-only"))
                    if passes:
                        self.assertPasses(base, 1)
                    else:
                        self.assertRefusesTheUnsoundText(base)
        with self.subTest("a file committed earlier"):
            base = self.repository()
            self.git(base, "update-index", "--assume-unchanged", "kb/topic/claim.md")
            self.write(base / "kb" / "topic" / "claim.md", SECOND)
            self.write(base / "kb" / "second.md", SECOND)
            self.git(base, "add", "kb/second.md")
            self.assertPasses(base, 1)

    def test_a_fix_writes_such_a_file_only_where_the_disk_holds_the_staged_text(self):
        for bit in ("--assume-unchanged", "--skip-worktree"):
            for state, writes in (("the same", True), ("edited", False), ("gone", False)):
                with self.subTest("%s, %s" % (bit, state)):
                    base = self.repository(bit[2:] + "-" + state.replace(" ", "-"))
                    second = self.write(base / "kb" / "second.md", OWN_WITHOUT_ID)
                    self.git(base, "add", "kb/second.md")
                    self.git(base, "update-index", bit, "kb/second.md")
                    if state == "edited":
                        self.write(second, OWN_WITHOUT_ID + "\nMore.\n")
                    if state == "gone":
                        second.unlink()
                    before = second.read_bytes() if second.exists() else None
                    status, output, errors, both = self.hook(base, "fix")
                    after = second.read_bytes() if second.exists() else None
                    if writes:
                        self.assertEqual(0, status, both)
                        self.assertIn("wrote: kb/second.md", output, both)
                        self.assertRegex(after.decode("utf-8"), r"\bid: c-\w{4}\b")
                    else:
                        self.assertEqual((1, before), (status, after), both)
                        self.assertIn("REFUSED -- the fix must write kb/second.md", errors, both)

    FOLLOWS_THIRD = CLAIM % ("It follows another.", "id: c-secd, supersedes: c-thrd, ")
    FOLLOWS_OWN = CLAIM % ("It follows another.", "id: c-secd, supersedes: c-ownn, ")

    def a_fix_that_must_write_an_odd_name(self, name, *beside, on_the_disk=True):
        """A staged claim follows one in a file whose name is not UTF-8. That file was committed earlier, together
        with the ones named in `beside`, and git has checked them out."""
        base = self.with_a_real_hook(name)
        self.into_the_index(base, {NOT_UTF_8: THIRD})
        for number, other in enumerate(beside):
            self.into_the_index(base, {other: CLAIM % ("Another.", "id: c-bsd%d, " % number)})
        self.git(base, "commit", "-q", "-m", "made up", "--no-verify")
        if on_the_disk:
            self.git(base, "checkout", "--", "kb")
        self.write(base / "kb" / "second.md", self.FOLLOWS_THIRD)
        self.git(base, "add", "kb/second.md")
        status, output, _, both = self.hook(base)
        self.assertEqual(1, status, both)
        self.assertIn("still fixable at commit time", output, both)
        self.assertIn("If it refuses a file, it names the file and what to do", output, both)
        return base

    def the_fix_refuses(self, base, *words):
        status, _, errors, both = self.hook(base, "fix")
        self.assertEqual(1, status, both)
        for wanted in ("REFUSED -- the fix must write ",) + words:
            self.assertIn(wanted, in_one_line(errors), both)
        return errors, both

    @only_on("win32", "elsewhere the disk has the file under git's own name, or cannot hold it")
    def test_a_fix_says_how_a_file_gets_a_name_that_this_disk_and_git_can_hold(self):
        """Git calls the file unchanged, so there is nothing to stage. A new name goes in, and then the old one out:
        with both in git, the claim's id would stand there twice. Each printed line is called as it stands."""
        for edited in (False, True):
            with self.subTest("edited" if edited else "as it was checked out"):
                base = self.a_fix_that_must_write_an_odd_name("edited" if edited else "unchanged")
                file, = [base / "kb" / name for name in os.listdir(str(base / "kb")) if name.startswith("caf")]
                if edited:
                    self.write(file, THIRD + "\nMore.\n")
                errors, both = self.the_fix_refuses(base, "kb/caf\\xe9.md", "under another name than git",
                                                    "rename the file on the disk; stage it under the new name (git add); "
                                                    "take the old name out of git")
                self.assertNotIn("Stage or stash", in_one_line(errors), both)
                self.assertIn("changes on the disk that are not staged" if edited else "There is nothing to stage",
                              in_one_line(errors), both)
                line, = lines_of_git(errors)
                file.rename(base / "kb" / "new-name.md")
                self.git(base, "add", "kb/new-name.md")
                self.git(base, *shlex.split(line)[1:])
                status, output, _, both = self.hook(base, "fix")
                self.assertEqual(0, status, both)
                self.assertIn("wrote: kb/new-name.md", output, both)
                self.git(base, "add", "kb/new-name.md")
                status, said = self.commit(base)
                self.assertEqual(0, status, said)
                held = self.git(base, "show", "HEAD:kb/new-name.md")
                self.assertIn("superseded-by: c-secd", held)
                self.assertEqual(edited, "More." in held)
                self.assertNotIn(NOT_UTF_8, self.in_the_index(base))

    @only_on("win32", "elsewhere the disk has the file under git's own name, or cannot hold it")
    def test_a_fix_names_the_other_files_that_the_line_for_the_old_name_takes_out(self):
        base = self.a_fix_that_must_write_an_odd_name("knowledge-base", b"kb/caf\xe8.md")
        self.the_fix_refuses(base, "their names are not UTF-8 either", "kb/caf\\xe8.md")

    def test_a_fix_says_that_a_file_whose_name_is_not_utf_8_is_not_on_this_disk(self):
        base = self.a_fix_that_must_write_an_odd_name("knowledge-base", on_the_disk=False)
        errors, both = self.the_fix_refuses(base, "kb/caf\\xe9.md", "this disk does not hold the file",
                                            "A checkout on a disk that can hold it has to make this change")
        self.assertEqual([], lines_of_git(errors), both)
        self.assertNotIn("Stage or stash", errors, both)

    @only_on("linux", "it needs a disk that has the file under git's own name")
    def test_a_fix_that_must_write_an_edited_file_whose_name_is_not_utf_8_asks_for_another_name(self):
        """Staged under its own name the commit would be refused for the name, so that is not what the message says."""
        base = self.a_fix_that_must_write_an_odd_name("knowledge-base")
        odd = os.fsencode(str(base)) + b"/" + NOT_UTF_8
        with open(odd, "ab") as file:
            file.write(b"\nMore.\n")
        errors, both = self.the_fix_refuses(base, "kb/caf\\xe9.md", "no commit can hold it under that name",
                                            "rename the file on the disk; stage it under the new name (git add); take the "
                                            "old name out of git")
        self.assertNotIn("Stage or stash", in_one_line(errors), both)
        line, = lines_of_git(errors)
        os.rename(odd, os.fsencode(str(base / "kb" / "new-name.md")))
        self.git(base, "add", "kb/new-name.md")
        self.git(base, *shlex.split(line)[1:])
        self.assertEqual(0, self.hook(base, "fix")[0])
        self.git(base, "add", "kb/new-name.md")
        status, said = self.commit(base)
        self.assertEqual(0, status, said)

    def test_a_fix_says_that_the_disk_lacks_such_a_file_also_where_git_does_not_say_so(self):
        """A disk that cannot hold the name, as a Mac's, can answer git with another error than "not there", and git then
        says nothing of the file. Played on every system: git leaves the name out, and there is no other name for it."""
        base = self.a_fix_that_must_write_an_odd_name("knowledge-base", on_the_disk=False)
        status, output, errors = self.python(base, "-c", FIX_WHERE_GIT_SAYS_NOTHING, self.tools)
        self.assertEqual(1, status, output + errors)
        self.assertIn("this disk does not hold the file", in_one_line(errors))
        self.assertNotIn("under another name than git", in_one_line(errors))
        self.assertEqual([], lines_of_git(errors))

    def test_a_fix_brings_back_a_file_that_is_not_on_the_disk_before_anything_is_staged(self):
        """It is staged, with a claim that has no id, and gone from the disk: `git add` would take it out of git. The
        printed lines bring it back and end the marks, and the commit then holds it. A file beside it, which the name
        fits as a pattern, keeps an edit that is not staged."""
        name, near = "kb/far/no[1]te.md", "kb/far/no1te.md"
        for marks in ([], ["assume-unchanged"], ["skip-worktree"], ["assume-unchanged", "skip-worktree"]):
            with self.subTest(" and ".join(marks) or "no mark"):
                base = self.with_a_real_hook("-".join(marks) or "no-mark")
                gone, beside = self.write(base / name, OWN_WITHOUT_ID), self.write(base / near, SECOND)
                self.git(base, "add", "kb")
                for mark in marks:
                    self.git(base, "update-index", "--" + mark, name)
                gone.unlink()
                self.write(beside, SECOND + "\nEdited.\n")
                errors, both = self.the_fix_refuses(base, name + ", but this disk does not have the file",
                                                    "Bring it back first, with the text that is staged")
                self.assertNotRegex(in_one_line(errors), "git add|Stage or stash", both)
                back, *ends = lines_of_git(errors)
                self.assertEqual('git --literal-pathspecs checkout %s-- "%s"'
                                 % ("--ignore-skip-worktree-bits " if "skip-worktree" in marks else "", name), back, both)
                self.assertEqual(['git update-index --no-%s -- "%s"' % (mark, name) for mark in marks], ends, both)
                self.assertEqual(bool(marks), "End that when the file is back, and not before" in in_one_line(errors), both)
                for line in lines_of_git(errors):
                    self.git(base, *shlex.split(line)[1:])
                self.assertEqual(OWN_WITHOUT_ID, gone.read_bytes().decode("utf-8"))
                status, output, _, both = self.hook(base, "fix")
                self.assertEqual(0, status, both)
                self.assertIn("wrote: " + name, output, both)
                self.git(base, "--literal-pathspecs", "add", "--", name)
                status, said = self.commit(base)
                self.assertEqual(0, status, said)
                self.assertRegex(self.git(base, "show", "HEAD:" + name), r"\{id: c-\w{4}, ")
                self.assertEqual(SECOND, self.git(base, "show", "HEAD:" + near))
                self.assertIn("Edited.", beside.read_bytes().decode("utf-8"))

    def test_a_fix_brings_back_a_file_that_a_sparse_checkout_leaves_out(self):
        """The other side of a merge brings a claim without an id into a file that this checkout does not have."""
        base = self.repository()
        far = self.write(base / "kb" / "far" / "far.md", THIRD)
        self.git(base, "add", "kb")
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "switch", "-q", "-c", "other")
        brought = THIRD + "- [fact] New." + OWN_WITHOUT_ID.split("of its own.")[1]
        self.write(far, brought)
        self.git(base, "commit", "-q", "-a", "-m", "made up")
        self.git(base, "switch", "-q", "main")
        self.git(base, "sparse-checkout", "set", "--cone", "kb/topic")
        self.assertFalse(far.exists())
        self.git(base, "merge", "-q", "--no-commit", "--no-ff", "other")
        self.assertFalse(far.exists())
        errors, both = self.the_fix_refuses(base, "kb/far/far.md, but this disk does not have the file")
        for line in lines_of_git(errors):
            self.git(base, *shlex.split(line)[1:])
        self.assertEqual(brought, far.read_bytes().decode("utf-8"))
        status, output, _, both = self.hook(base, "fix")
        self.assertEqual(0, status, both)
        self.git(base, "add", "--sparse", "kb/far/far.md")
        self.assertEqual(0, self.hook(base)[0])
        self.git(base, "commit", "-q", "-m", "made up")
        self.assertEqual(2, self.git(base, "show", "HEAD:kb/far/far.md").count("id: c-"))

    # Names that a shell can change, and two that no quotes carry through both shells. Windows takes no double quote in a
    # name, and reads a backslash as the end of a folder's.
    SIGNS = ("a$b", "c`d", "e \u201cf\u201d g", "o\u2019clock", "it's", "a[1]b", "it's $5", "no\u00a0break") + (
        () if sys.platform == "win32" else ('h"i', "j\\k", "it's \"l\\m\""))

    def the_lines_act_on_each_name(self, shell):
        """Files with such names, staged, marked, and gone from the disk. Each printed line is called in the shell."""
        base = self.repository()
        for number, name in enumerate(self.SIGNS):
            file = self.write(base / "kb" / (name + ".md"), OWN_WITHOUT_ID.replace("A second", "Number %d, a" % number))
            self.git(base, "--literal-pathspecs", "add", "--", "kb/%s.md" % name)
            self.git(base, "update-index", "--skip-worktree", "kb/%s.md" % name)
            file.unlink()
        beside = self.write(base / "kb" / "a1b.md", SECOND)
        self.git(base, "add", "kb/a1b.md")
        self.write(beside, SECOND + "\nEdited.\n")
        errors, both = self.the_fix_refuses(base)
        self.assertNotIn('"<file>"', errors, both)
        for words in ("No line is printed for kb/it's $5.md, because that name has signs that no quotes carry unchanged",
                      "No line is printed for kb/no\\xa0break.md, because that name holds what does not show"):
            self.assertIn(words, in_one_line(errors), both)
        lines = lines_for(shell, errors)
        self.assertEqual(2 * len(self.SIGNS), len(lines), both)
        ended, said = self.in_a_shell(shell, base, lines)
        self.assertEqual([0] * len(lines), ended, "\n".join(lines) + "\n" + said)
        self.assertEqual(sorted(name + ".md" for name in self.SIGNS + ("a1b", "index")),
                         sorted(name for name in os.listdir(str(base / "kb")) if name != "topic"))
        self.assertEqual([], [entry for entry in self.git_given(base, b"", "ls-files", "-v", "-z").split(b"\0")
                              if entry and not entry.startswith(b"H ")])
        self.assertIn("Edited.", beside.read_bytes().decode("utf-8"))
        status, _, _, both = self.hook(base, "fix")
        self.assertEqual(0, status, both)

    def test_each_printed_line_acts_on_the_very_name_in_git_bash_or_bash(self):
        self.the_lines_act_on_each_name("bash")

    def test_each_printed_line_acts_on_the_very_name_in_powershell(self):
        self.the_lines_act_on_each_name("PowerShell")

    def test_a_fix_says_how_to_stage_a_file_that_git_was_told_not_to_look_at(self):
        """Two marks, and neither line ends the other one. A file with skip-worktree takes part only while it is
        itself staged, so it is staged first in each case here."""
        for number, marks in enumerate((["assume-unchanged"], ["skip-worktree"], ["assume-unchanged", "skip-worktree"])):
            with self.subTest(" and ".join(marks)):
                base = self.repository("number-%d" % number)
                claim = self.write(base / "kb" / "topic" / "claim.md", OWN + "\nStaged.\n")
                self.write(base / "kb" / "second.md", self.FOLLOWS_OWN)
                self.git(base, "add", "kb")
                for mark in marks:
                    self.git(base, "update-index", "--" + mark, "kb/topic/claim.md")
                self.write(claim, OWN + "\nEdited.\n")
                self.assertEqual("", self.git(base, "diff", "--name-only"))
                errors, both = self.the_fix_refuses(base, "kb/topic/claim.md, but its working-tree copy differs",
                                                    "Git was told not to look at this file",
                                                    "Then look at its changes (git diff), since git status did not show "
                                                    "them")
                self.assertEqual(['git update-index --no-%s -- "kb/topic/claim.md"' % mark for mark in marks],
                                 lines_of_git(errors), both)
                for line in lines_of_git(errors):
                    self.git(base, *shlex.split(line)[1:])
                self.git(base, "add", "kb/topic/claim.md")
                status, output, _, both = self.hook(base, "fix")
                self.assertEqual(0, status, both)
                self.assertIn("wrote: kb/topic/claim.md", output, both)

    @only_on(("win32", "linux"), CHECKED_OUT)
    def test_a_topic_whose_name_is_not_utf_8_does_not_stop_a_real_commit_where_git_has_checked_it_out(self):
        """Git for Windows writes such a file under another name and calls it unchanged. The hook knows the file by
        the name git has, and reads its text from the index: a claim that takes the id of the one in it is refused."""
        base = self.with_a_real_hook("knowledge-base")
        self.into_the_index(base, {NOT_UTF_8: THIRD})
        self.git(base, "commit", "-q", "-m", "made up", "--no-verify")
        self.git(base, "checkout", "--", "kb")
        self.assertEqual(1, len([name for name in os.listdir(str(base / "kb")) if name.startswith("caf")]))
        self.assertEqual("", self.git(base, "diff", "--name-only", "--", "kb"))
        before = self.git(base, "rev-parse", "HEAD")
        self.write(base / "kb" / "second.md", THIRD)
        self.git(base, "add", "kb/second.md")
        status, said = self.commit(base)
        self.assertEqual((1, before), (status, self.git(base, "rev-parse", "HEAD")), said)
        self.assertIn("id 'c-thrd' already used", said)
        self.write(base / "kb" / "second.md", SECOND)
        self.git(base, "add", "kb/second.md")
        self.assertPasses(base, 1)
        status, said = self.commit(base)
        self.assertEqual(0, status, said)
        self.assertIn("OK: 1 files", said)
        self.assertEqual(SECOND, self.git(base, "show", "HEAD:kb/second.md"))

    def test_a_staged_link_and_the_file_it_leads_to_are_judged_once(self):
        """A stand-in that runs on every system: git holds kb/joined/claim.md as a link, and on the disk kb/joined
        leads to kb/topic, so that the name leads to kb/topic/claim.md as the link itself would."""
        def linked(name, *folders):
            base = self.repository(name)
            for folder in folders:
                self.link(base / "kb" / folder, base / "kb" / "topic")
                self.into_the_index(base, {"kb/%s/claim.md" % folder: "../topic/claim.md"}, mode=b"120000")
            return base

        for text, passes in ((SECOND, True), (UNSOUND, False)):
            with self.subTest("the file is staged too, %s" % ("sound" if passes else "unsound")):
                base = linked("both-%s" % passes, "joined")
                self.write(base / "kb" / "topic" / "claim.md", text)
                self.git(base, "add", "kb/topic/claim.md")
                if passes:
                    self.assertPasses(base, 1)
                else:
                    self.assertRefusesTheUnsoundText(base)
                    self.assertEqual(1, self.hook(base)[1].count("nokind"))
        with self.subTest("two links to one file"):
            self.assertPasses(linked("two-links", "joined", "joined-too"), 1)

    @only_on(("win32", "darwin"), IGNORES_CAPITALS)
    def test_a_staged_link_and_a_file_whose_folder_was_renamed_in_capitals_are_judged_once(self):
        """The same stand-in. The link leads to the folder's name on the disk, and git has the other one."""
        base = self.repository()
        self.write(base / "kb" / "topic" / "claim.md", SECOND)
        self.git(base, "add", "kb/topic/claim.md")
        self.renamed(base, "kb/topic", "kb/Topic")
        self.link(base / "kb" / "joined", base / "kb" / "Topic")
        self.into_the_index(base, {"kb/joined/claim.md": "../Topic/claim.md"}, mode=b"120000")
        self.assertPasses(base, 1)

    @only_on(("darwin", "linux"), FILE_LINK)
    def test_a_link_to_a_single_file_can_be_committed_together_with_that_file(self):
        base = self.knowledge_base()
        self.git(base, "init", "-q", "-b", "main")
        for name in ("again.md", "linked.md"):
            self.file_link(base / "kb" / "topic" / name, base / "kb" / "topic" / "claim.md")
        self.git(base, "add", ".")
        self.assertPasses(base, 2)
        self.git(base, "rm", "-q", "--cached", "kb/topic/claim.md")
        with self.subTest("the links alone"):
            self.assertPasses(base, 2)

    def with_a_real_hook(self, name, how=""):
        """A repository whose own commit hook runs the check, or in its place the script `how`. README.md and readme.md
        were committed earlier."""
        base = self.repository(name)
        self.into_the_index(base, {"README.md": "one\n", "readme.md": "other\n"})
        self.git(base, "commit", "-q", "-m", "made up")
        call = '"%s" check --changed --hook' % (self.tools / "kb_lint.py").as_posix()
        if how:
            call = '"%s" "%s"' % (self.write(self.folder / "played.py", how).as_posix(), self.tools.as_posix())
        hook = self.write(base / ".git" / "hooks" / "pre-commit", '#!/bin/sh\nexec "%s" -E -B %s\n'
                          % (Path(sys.executable).as_posix(), call))
        hook.chmod(0o755)
        return base

    def commit(self, base, *paths):
        status, output, errors = self.start(base, "git", "-c", "user.name=Made Up", "-c",
                                            "user.email=made.up@example.invalid", "commit", "-q", "-m", "made up", *paths)
        return status, output + errors

    def test_a_real_commit_hook_judges_what_is_committed(self):
        """The committed claim has an edit on the disk that takes the id of the one being committed. So a commit
        goes through only when the hook reads that file's text from the index that git names to it."""
        for paths in ([], ["--", "kb/second.md"]):
            with self.subTest("git commit " + " ".join(paths)):
                base = self.with_a_real_hook("with-paths" if paths else "without-paths")
                self.write(base / "kb" / "topic" / "claim.md", SECOND)
                self.write(base / "kb" / "second.md", UNSOUND)
                self.git(base, "add", "kb/second.md")
                before = self.git(base, "rev-parse", "HEAD")
                status, said = self.commit(base, *paths)
                self.assertEqual(1, status, said)
                self.assertIn("nokind", said)
                self.assertEqual(before, self.git(base, "rev-parse", "HEAD"))
                self.write(base / "kb" / "second.md", SECOND)
                self.git(base, "add", "kb/second.md")
                if paths:       # what is staged and not committed is nothing the hook looks at
                    self.into_the_index(base, {"kb/third.md": UNSOUND})
                status, said = self.commit(base, *paths)
                self.assertEqual(0, status, said)
                self.assertIn("OK: 1 files", said)
                self.assertEqual(SECOND, self.git(base, "show", "HEAD:kb/second.md"))

    def taken_out_as_the_message_says(self, base, file, newer, refused, beside=False):
        """`file` was committed earlier, and a newer text of it is staged. A commit of another own file by its path is
        refused, since it could not be found out where `file` leads. The way that takes it out of git is followed to the
        letter, up to the commit that passes: then the newer text is in the copy, and git holds the other file. With
        `beside` something else is staged for another commit, and stays staged."""
        other, text = "kb/topic/claim.md", OWN + "\nMore.\n"
        self.write(base / other, text)
        status, said = self.commit(base, "--", other)
        self.assertEqual(1, status, said)
        self.assertNotIn("REFUSING", said)
        words = ("For each file of which it is said above that where it leads could not be found out, and for no other: mend "
                 "the link", "If the claims in the file are yours, that is the way that keeps them",
                 "leaves this disk alone, but the file goes from every other clone at its next pull",
                 "A newer text of it that is staged goes too", "first keep a copy of it", "Move that copy out of the repository",
                 "Then: git --literal-pathspecs rm --cached", "If git refuses that because of the staged content, put -f "
                 "behind --cached once the copy is out of the repository", "Call both lines for each such file. When all "
                 "are out, commit without paths and without -a. That takes everything that is staged, so stage first (git "
                 "add) what you had named by its path", "If something is staged that belongs to another commit",
                 "Where something stands at the file's own place, that does not work, and the other work goes into this "
                 "commit")
        places = [in_one_line(said).find(one) for one in words]
        self.assertNotIn(-1, places, said)
        self.assertEqual(sorted(places), places, said)
        copy, line = lines_of_git(said)
        printed = self.git(base, *shlex.split(copy.replace("<file>", file))[1:])
        kept = self.folder / "kept.md"
        (base / printed.split("\t")[0]).replace(kept)
        self.assertEqual(newer.encode("utf-8"), kept.read_bytes())
        status, _, answer = self.start(base, *shlex.split(line.replace("<file>", file)))
        self.assertEqual(1 if refused else 0, status, answer)
        if refused:
            self.assertIn("use -f to force removal", answer)
            self.git(base, *shlex.split(line.replace("<file>", file).replace("--cached", "--cached -f"))[1:])
        self.assertEqual(1, self.commit(base, "--", other)[0], "a commit limited to paths has the file in its index again")
        call, = re.findall('`(git [^`]* commit -- [^`]*)`', in_one_line(said))
        self.assertEqual('git --literal-pathspecs commit -- "<your file>" "<file>"', call)
        if beside:
            self.write(base / "note.txt", "for another commit\n")
            self.git(base, "add", "note.txt")
            words = shlex.split(call.replace("<your file>", other).replace("<file>", file))
            status, said = self.commit(base, *words[words.index("--"):])
        else:
            self.git(base, "add", other)
            status, said = self.commit(base)
        self.assertEqual(0, status, said)
        self.assertEqual("note.txt\n" if beside else "", self.git(base, "diff", "--cached", "--name-only"))
        self.assertEqual(text, self.git(base, "show", "HEAD:" + other))
        self.assertNotIn(file, self.git(base, "ls-tree", "-r", "--name-only", "HEAD").splitlines())

    @only_on("win32", STAGED_THROUGH_A_LINK)
    def test_the_way_out_behind_a_link_that_leads_nowhere_keeps_a_newer_staged_text(self):
        """Git finds no file there and does not refuse the line. A commit that names the file among its paths takes it out
        there, and leaves what is staged for another commit."""
        for beside in (False, True):
            with self.subTest("other work is staged" if beside else "nothing else is staged"):
                base, file = self.with_a_real_hook("beside" if beside else "alone"), "kb/joined/own.md"
                newer = SECOND + "\nStaged, nowhere else.\n"
                self.into_the_index(base, {file: SECOND})
                self.git(base, "commit", "-q", "-m", "made up")
                outside, away = self.folder / ("outside-" + base.name), self.folder / ("moved-away-" + base.name)
                outside.mkdir()
                self.link(base / "kb" / "joined", outside)
                outside.rename(away)
                self.addCleanup(away.rename, outside)       # before the link is removed, which looks at the folder
                self.into_the_index(base, {file: newer})
                self.taken_out_as_the_message_says(base, file, newer, refused=False, beside=beside)

    def test_the_way_out_keeps_a_newer_staged_text_also_where_git_refuses_the_line(self):
        """Git compares where the disk has something under the name. An ordinary file stands there, and it is played that the
        system does not say where it leads, as of a link at that place which leads nowhere."""
        base, file = self.with_a_real_hook("knowledge-base", CHECK_WITHOUT_AN_ANSWER), "kb/second.md"
        self.into_the_index(base, {file: SECOND})
        self.git(base, "commit", "-q", "-m", "made up", "--no-verify")
        newer = SECOND + "\nStaged, nowhere else.\n"
        self.into_the_index(base, {file: newer})
        self.write(base / file, THIRD)
        self.taken_out_as_the_message_says(base, file, newer, refused=True)
        self.assertEqual(THIRD.encode("utf-8"), (base / file).read_bytes())

    def test_a_commit_hook_reads_the_index_that_git_names_to_it_also_by_a_path_that_is_not_full(self):
        base = self.repository()
        shutil.copy(str(base / ".git" / "index"), str(base / ".git" / "another-index"))
        for index, text in ((None, SECOND), (".git/another-index", UNSOUND)):
            blob = self.git_given(base, text.encode("utf-8"), "hash-object", "-w", "--stdin").decode("ascii")
            status, output, errors = self.start(base, "git", "update-index", "--add", "--cacheinfo",
                                                "100644,%s,kb/second.md" % blob,
                                                **({"GIT_INDEX_FILE": index} if index else {}))
            self.assertEqual(0, status, output + errors)
        self.write(base / "kb" / "second.md", SECOND)
        named = {"GIT_DIR": ".git", "GIT_INDEX_FILE": ".git/another-index"}
        status, output, _, both = self.hook(base, "check", **named)
        self.assertEqual(1, status, both)
        self.assertIn("nokind", output, both)
        self.assertPasses(base, 1, GIT_DIR=".git")


class TheOrderOfFiles(NamesInAKnowledgeBase):
    """The files come in one order on every system, the one they always had on Windows: by the parts of the path
    in small letters. "strat" stands before "stra\u00dfe" there; an order that reads the sharp s as "ss" turns the two
    round. No two of the names are such as a Mac's disk commonly takes as one, which would leave a file less than was
    written."""

    TOPICS = ["_a/x", "a/z-a", "a/Z", "a b", "A-b/x", "a", "b/a", "b/B", "b/c", "b", "strat", "stra\u00dfe", "Z",
              "\u00c4pfel", "\u00e4q"]

    def test_the_index_lists_the_topics_in_the_order_it_always_had(self):
        base = self.knowledge_base()
        shutil.rmtree(str(base / "kb" / "topic"))
        for topic in reversed(self.TOPICS):
            self.write(base / "kb" / (topic + ".md"), OWN)
        status, output, errors = self.python(self.folder, "-c", REFRESH_THE_INDEX, self.tools, base / ".kb-lint.yml")
        self.assertEqual(0, status, output + errors)
        written = "".join("- %s (1 claim)\n" % topic for topic in self.TOPICS if not topic.startswith("_"))
        self.assertEqual('---\nokf_version: "0.1"\n---\n\n# kb index\n\n' + written,
                         (base / "kb" / "index.md").read_bytes().decode("utf-8"))

    def test_a_query_serves_the_files_in_the_order_it_always_had(self):
        base = self.knowledge_base()
        shutil.rmtree(str(base / "kb" / "topic"))
        for number, topic in reversed(list(enumerate(self.TOPICS))):
            self.write(base / "kb" / (topic + ".md"), CLAIM % ("Number %d." % number, "id: c-no%02d, " % number))
        status, output, errors = self.tool(base, "kb_query.py")
        self.assertEqual((0, ["c-no%02d" % number for number in range(len(self.TOPICS))]), (status, served(output)),
                         output + errors)

    def test_a_topic_file_whose_ending_is_in_capitals_is_read_and_listed(self):
        base = self.knowledge_base()
        self.write(base / "kb" / "Notes.MD", SECOND)
        with self.subTest("the query"):
            status, output, errors = self.tool(base, "kb_query.py")
            self.assertEqual((0, ["c-secd", "c-ownn"]), (status, served(output)), output + errors)
        with self.subTest("the index"):
            status, output, errors = self.python(self.folder, "-c", REFRESH_THE_INDEX, self.tools,
                                                 base / ".kb-lint.yml")
            self.assertEqual(0, status, output + errors)
            index = (base / "kb" / "index.md").read_bytes().decode("utf-8")
            self.assertEqual(["- Notes (1 claim)", "- topic/claim (1 claim)"],
                             [line for line in index.splitlines() if line.startswith("- ")])


class NamesThatGitHands(NamesInAKnowledgeBase):
    """Git hands a name as bytes. One with an accent, or one that is not UTF-8, loses no file in silence and ends
    no tool in a traceback."""

    def test_as_of_serves_a_file_whose_name_has_an_accent_or_an_ending_in_capitals(self):
        base = self.repository()
        self.into_the_index(base, {"kb/%s.md" % COMPOSED: SECOND, "kb/Notes.MD": THIRD})
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01")
        self.assertEqual((0, ["c-ownn", "c-secd", "c-thrd"]), (status, sorted(served(output))), output + errors)

    def test_as_of_serves_a_claims_folder_that_git_had_in_other_capitals(self):
        base = self.repository()
        self.git(base, "rm", "-q", "-r", "--cached", "kb")
        self.into_the_index(base, {"KB/topic/claim.md": OWN})
        self.git(base, "commit", "-q", "-m", "made up")
        for topic in ([], ["--topic", "topic/claim"]):
            with self.subTest(" ".join(topic) or "no topic"):
                status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01", *topic)
                self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    def test_as_of_serves_a_knowledge_base_whose_claims_lie_beside_its_config(self):
        """kb_path is the config's own folder, which is the top of the repository or a folder in it."""
        config = (ROOT / "plugins" / "aor-kb" / ".kb-lint.yml").read_bytes().decode("utf-8")
        for number, (kb_path, inside) in enumerate(((".", ""), ("./", ""), (".", "inside/"), ("./", "inside/"))):
            with self.subTest("%s in %s" % (kb_path, inside or "the top")):
                top = self.folder / ("repository-%d" % number)
                base = top / inside
                self.write(base / ".kb-lint.yml", config.replace("\nkb_path: kb/", '\nkb_path: "%s"' % kb_path))
                self.write(base / "topic" / "claim.md", OWN)
                if inside:
                    self.write(top / "beside.md", SECOND)
                self.git(top, "init", "-q", "-b", "main")
                self.all_committed(top)
                for asked in ([], ["--as-of", "2090-01-01"]):
                    status, output, errors = self.tool(base, "kb_query.py", *asked)
                    self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)

    def test_as_of_names_a_file_whose_name_is_not_utf_8_and_serves_the_rest(self):
        base = self.repository()
        self.into_the_index(base, {NOT_UTF_8: SECOND, b"kb/caf\xe9.png": "no topic\n"})
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01", "--quiet")
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
        self.assertEqual(1, len(errors.splitlines()), errors)
        self.assertIn("kb/caf\\xe9.md", errors)
        self.assertRegex(errors, "(?i)not read")

    @only_on("win32", "elsewhere each of these is a name like any other")
    def test_as_of_names_a_file_that_windows_cannot_hold_and_writes_it_nowhere(self):
        base = self.repository()
        blob = self.git_given(base, SECOND.encode("utf-8"), "hash-object", "-w", "--stdin")
        own = self.git_given(base, OWN.encode("utf-8"), "hash-object", "-w", "--stdin")
        odd = [b"a\\b.md", b"..\\..\\..\\made-up-escape.md", b"claim.md:made-up.md"]
        kb = self.git_given(base, b"".join(b"100644 blob %s\t%s\0" % pair for pair in [(blob, name) for name in odd]
                                           + [(own, b"claim.md")]), "mktree", "-z")
        top = self.git_given(base, b"040000 tree %s\tkb\0" % kb, "mktree", "-z").decode("ascii")
        commit = self.git(base, "commit-tree", "-m", "made up", top).strip()
        self.git(base, "update-ref", "HEAD", commit)
        temporary = self.folder / "one" / "two"
        temporary.mkdir(parents=True)
        status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01", TEMP=str(temporary),
                                           TMP=str(temporary))
        self.assertEqual((0, ["c-ownn"]), (status, served(output)), output + errors)
        for name in odd:
            said = [line for line in errors.splitlines() if "kb/" + name.decode("ascii") in line]
            self.assertEqual(1, len(said), errors)
            self.assertRegex(said[0], "(?i)not read")
        self.assertEqual([], [path for path in self.folder.rglob("*escape*")])

    def test_a_name_that_is_not_utf_8_outside_the_topics_is_no_business_of_a_commit_hook(self):
        for name in (b"docs/caf\xe9.md", b"kb/caf\xe9.png"):
            for earlier in (False, True):
                with self.subTest("%r, %s" % (name, "committed earlier" if earlier else "staged")):
                    base = self.repository("%s-%s" % (name[:2].decode("ascii"), earlier))
                    self.into_the_index(base, {name: "made up\n"})
                    if earlier:
                        self.git(base, "commit", "-q", "-m", "made up")
                    self.write(base / "kb" / "second.md", SECOND)
                    self.git(base, "add", "kb/second.md")
                    self.assertPasses(base, 1)

    def test_a_topic_whose_name_is_not_utf_8_and_was_committed_earlier_does_not_stop_a_commit_hook(self):
        base = self.repository()
        self.into_the_index(base, {NOT_UTF_8: THIRD})
        self.git(base, "commit", "-q", "-m", "made up")
        self.write(base / "kb" / "second.md", CLAIM % ("It follows another.", "id: c-secd, supersedes: c-thrd, "))
        self.git(base, "add", "kb/second.md")
        status, output, errors, both = self.hook(base)
        self.assertEqual(1, status, both)               # the link back is missing, so the claim there was found
        self.assertIn("missing reciprocal superseded-by: c-secd", output, both)

    def follow_the_way_out(self, base, errors, instead=("", "")):
        """Call the one line of git's that the hook printed, as it stands there, or with one part put in the place
        of another."""
        line = [line for line in errors.splitlines() if re.match(r"kb-lint: +git ", line)]
        self.assertEqual(1, len(line), errors)
        self.git(base, *shlex.split(line[0][line[0].index("git "):].replace(*instead))[1:])

    def odd_entry(self, base):
        """What git's index holds for the file whose name is not UTF-8: its mode and its text's id."""
        return [entry for entry in self.git_given(base, b"", "ls-files", "-z", "-s").split(b"\0")
                if entry.endswith(NOT_UTF_8)]

    def test_a_staged_topic_whose_name_is_not_utf_8_is_refused_with_a_way_out_that_works(self):
        base = self.repository()
        beside = "kb/%s au lait.md" % COMPOSED
        self.into_the_index(base, {NOT_UTF_8: SECOND, beside: THIRD})
        errors = ""
        for command in ("check", "fix"):
            with self.subTest(command):
                status, output, errors, both = self.hook(base, command)
                self.assertEqual((2, ""), (status, output), both)
                self.assertIn("kb/caf\\xe9.md", errors, both)
                self.assertNotIn("au lait", errors, both)
        self.follow_the_way_out(base, errors)
        self.assertIn(beside.encode("utf-8"), self.in_the_index(base))
        self.assertNotIn(NOT_UTF_8, self.in_the_index(base))
        self.assertPasses(base, 1)

    def test_the_way_out_works_before_the_first_commit_and_for_a_file_that_the_last_commit_holds(self):
        with self.subTest("before the first commit"):
            base = self.knowledge_base("new")
            self.git(base, "init", "-q", "-b", "main")
            self.git(base, "add", ".kb-lint.yml", "kb/index.md", "kb/topic/claim.md")
            self.into_the_index(base, {NOT_UTF_8: SECOND})
            status, _, errors, both = self.hook(base)
            self.assertEqual(2, status, both)
            self.follow_the_way_out(base, errors)
            self.assertEqual([], self.odd_entry(base))
            self.assertPasses(base, 2)
        with self.subTest("the last commit holds the file"):
            base = self.repository()
            self.into_the_index(base, {NOT_UTF_8: SECOND})
            self.git(base, "commit", "-q", "-m", "made up")
            held = self.odd_entry(base)
            self.into_the_index(base, {NOT_UTF_8: UNSOUND, "kb/third.md": THIRD})
            self.assertNotEqual(held, self.odd_entry(base))
            status, _, errors, both = self.hook(base)
            self.assertEqual(2, status, both)
            self.follow_the_way_out(base, errors)
            self.assertEqual(held, self.odd_entry(base), "the commit would take the file out of git")
            self.assertPasses(base, 1)
            self.assertIn("the last commit holds", errors, both)
            self.assertIn("At the end of a merge", errors, both)

    @only_on(("win32", "linux"), CHECKED_OUT)
    def test_the_way_out_works_for_a_file_that_was_edited_after_it_was_staged(self):
        for earlier in (False, True):
            with self.subTest("the last commit holds the file" if earlier else "a new file"):
                base = self.repository("held" if earlier else "new")
                if earlier:
                    self.into_the_index(base, {NOT_UTF_8: SECOND + "\nAs it was.\n"})
                    self.git(base, "commit", "-q", "-m", "made up")
                held = self.odd_entry(base)
                self.into_the_index(base, {NOT_UTF_8: SECOND})
                self.git(base, "checkout-index", "-a")
                file, = [base / "kb" / name for name in os.listdir(str(base / "kb")) if name.startswith("caf")]
                self.write(file, SECOND + "\nMore.\n")
                before = file.read_bytes()
                status, _, errors, both = self.hook(base)
                self.assertEqual(2, status, both)
                self.follow_the_way_out(base, errors)
                self.assertEqual((held, before), (self.odd_entry(base), file.read_bytes()))
                self.assertEqual("", self.git(base, "diff", "--cached", "--name-only"))
                file.rename(base / "kb" / "new-name.md")
                self.git(base, "add", "kb/new-name.md")
                if earlier:
                    self.assertIn("with `rm --cached` in", errors, both)
                    self.follow_the_way_out(base, errors, ("reset", "rm --cached"))
                self.assertPasses(base, 1)
                self.git(base, "commit", "-q", "-m", "made up")
                self.assertEqual([b"kb/index.md", b"kb/new-name.md", b"kb/topic/claim.md"], self.in_the_index(base)[1:4])
                self.assertEqual("", self.git(base, "status", "--porcelain"))

    def test_the_way_out_says_so_when_it_cannot_be_found_out_which_other_files_it_takes_out(self):
        base = self.repository()
        self.into_the_index(base, {b"kb/x\xe9\xe9.md": SECOND, "kb/x\u00e9.md": THIRD})
        status, output, errors = self.python(base, "-c", CHECK_WITHOUT_LS_FILES, self.tools)
        self.assertEqual((2, ""), (status, output), errors)
        said = [line for line in errors.splitlines() if "could not be found out" in line]
        self.assertEqual(1, len(said), errors)
        self.assertIn("`git ls-files` exited 128", said[0])

    def test_the_way_out_says_so_when_it_takes_out_another_file_too(self):
        """Both names have two bytes where the pattern takes any byte that is no printable ASCII."""
        base = self.repository()
        self.into_the_index(base, {b"kb/x\xe9\xe9.md": SECOND, "kb/x\u00e9.md": THIRD})
        status, _, errors, both = self.hook(base)
        self.assertEqual(2, status, both)
        self.assertIn("kb/x\\xe9\\xe9.md", errors, both)
        self.assertIn("kb/x\u00e9.md", errors, both)

    def test_the_way_out_takes_the_old_name_out_only_after_a_rename(self):
        """The file is in the last commit, and it is not renamed. What the text orders without a condition is done: it
        stays in git."""
        base = self.repository()
        self.into_the_index(base, {NOT_UTF_8: SECOND})
        self.git(base, "commit", "-q", "-m", "made up")
        held = self.odd_entry(base)
        self.into_the_index(base, {NOT_UTF_8: SECOND + "\nMore.\n"})
        status, _, errors, both = self.hook(base)
        self.assertEqual(2, status, both)
        self.follow_the_way_out(base, errors)
        sentence, = [one for one in re.split(r"(?<=\.) ", in_one_line(errors)) if "take its old name out too" in one]
        if not sentence.startswith("If you did that and the last commit holds the file, "):
            self.follow_the_way_out(base, errors, ("reset", "rm --cached"))
        self.assertEqual(held, self.odd_entry(base), "the commit would take the file out of git")
        self.assertIn("If you did not rename the file, do not call that", in_one_line(errors), both)

    @only_on(("win32", "linux"), CHECKED_OUT)
    def test_the_way_out_brings_back_another_file_whose_name_is_not_utf_8_under_a_new_one(self):
        """The line fits three names. The one that is UTF-8 is added again; of the other two each gets a new name."""
        base = self.repository()
        odd, other, fine = b"kb/x\xe9\xe9.md", b"kb/x\xe8\xe8.md", "kb/x\u00e9.md"
        texts = {odd: SECOND + "\nAs it was.\n", other: THIRD, fine: NEAR}
        self.into_the_index(base, texts)
        self.git(base, "commit", "-q", "-m", "made up")
        self.git(base, "checkout", "--", "kb")
        self.into_the_index(base, {odd: SECOND})
        self.git(base, "checkout-index", "-a", "-f")
        status, _, errors, both = self.hook(base)
        self.assertEqual(2, status, both)
        said = in_one_line(errors)
        self.assertIn("their names are not UTF-8 either", said, both)
        again, new = said.index("Add them again after it"), said.index("their names are not UTF-8 either")
        self.assertLess(again, new, both)
        self.assertIn("kb/x\u00e9.md", said[again:new], both)
        self.assertNotIn("kb/x\\xe8", said[again:new], both)
        self.assertIn("kb/x\\xe8\\xe8.md", said[new:], both)
        for words in ("rename each on the disk and add it in the same commit", "do not call `rm --cached` here"):
            self.assertIn(words, said[new:], both)
        self.follow_the_way_out(base, errors)
        for number, text in enumerate((SECOND, THIRD)):
            file, = [path for path in (base / "kb").iterdir() if path.is_file()
                     and path.read_bytes() == text.encode("utf-8")]
            file.rename(base / "kb" / ("new-%d.md" % number))
            self.git(base, "add", "kb/new-%d.md" % number)
        self.follow_the_way_out(base, errors, ("reset", "rm --cached"))
        self.git(base, "add", fine)
        self.assertPasses(base, 2)
        self.git(base, "commit", "-q", "-m", "made up")
        self.assertEqual([SECOND, THIRD, NEAR], [self.git(base, "show", "HEAD:" + name)
                                                 for name in ("kb/new-0.md", "kb/new-1.md", fine)])
        self.assertEqual("", self.git(base, "status", "--porcelain"))

    def test_a_text_that_is_not_utf_8_does_not_pass_on_in_silence(self):
        base = self.repository()
        with self.subTest("an answer of git's that is no name"):
            (base / ".git" / "config").write_bytes((base / ".git" / "config").read_bytes()
                                                   + b"[made]\n\tup = caf\xe9\n")
            status, output, errors = self.python(base, "-c", ASK_GIT, self.tools, base, "config", "made.up")
            self.assertNotEqual(0, status, output + errors)
        with self.subTest("a file as of a date"):
            blob = self.git_given(base, SECOND.encode("utf-8") + b"\ncaf\xe9\n", "hash-object", "-w", "--stdin")
            self.git(base, "update-index", "--add", "--cacheinfo", "100644,%s,kb/second.md" % blob.decode("ascii"))
            self.git(base, "commit", "-q", "-m", "made up")
            status, output, errors = self.tool(base, "kb_query.py", "--as-of", "2090-01-01")
            self.assertNotEqual(0, status, output + errors)

    def test_line_ends_in_an_answer_of_gits_are_those_of_a_text(self):
        base = self.repository()
        self.into_the_index(base, {"kb/second.md": "one\r\ntwo\n"})
        status, output, errors = self.python(base, "-c", ASK_GIT, self.tools, base, "show", ":kb/second.md")
        self.assertEqual((0, "(0, 'one\\ntwo\\n')\n"), (status, output), errors)


# Prints what a capture says of topic files whose names cannot be written as UTF-8, by the rules of this system or of
# those off Windows. The names are made up, and two arguments are enough for the text.
SAY_WHO_IS_UNNAMED = IMPORT_BOUNDARY + """
import kb_capture
if how == "the rules off Windows":
    sys.platform = "linux"
print(kb_capture.unnamed_account(["(names)"], "kb"))
"""

# The same by the rules off Windows, where git holds four files with such names, two of which give one pattern, and one of
# which is no topic file; a fifth is not on the disk.
SAY_WHAT_GIT_HOLDS = IMPORT_BOUNDARY + """
import kb_capture
sys.platform = "linux"
renamed = ["kb/f\\udce9/inside.md", "kb/f\\udce9/picture.png", "kb/th\\udce8.md", "kb/th\\udce9.md"]
print(kb_capture.unnamed_account(["(names)"], "kb", renamed, renamed + places))
"""


class ATopicFileThatNoIndexCanName(NamesInAKnowledgeBase):
    """Such a file stops every capture, and the message has the line that gives it another name: for PowerShell on
    Windows, and elsewhere for the shell, with the Python that runs the tool."""

    def said(self, how):
        status, output, errors = self.python(self.folder, "-c", SAY_WHO_IS_UNNAMED, self.tools, self.folder, how)
        self.assertEqual(0, status, output + errors)
        return output

    def test_the_line_for_powershell_is_printed_on_windows_alone(self):
        off_windows = self.said("the rules off Windows")
        for words in ("PowerShell", "Get-ChildItem", "surrogate"):
            self.assertNotIn(words, off_windows)
        self.assertIn(" -E -B -c ", off_windows)
        self.assertIn("a topic file whose name is not UTF-8", off_windows)
        if sys.platform == "win32":
            self.assertIn("rename it with a tool that lists the folder, for example from the repository root in "
                          "PowerShell: Get-ChildItem -LiteralPath kb -Recurse | ", self.said(""))

    def test_the_lines_for_git_leave_no_old_name_behind_and_no_file_out(self):
        """Followed in git's index, on every system: the renaming itself is played, by the names that it gives."""
        base = self.repository()
        old = {b"kb/f\xe9/inside.md": THIRD, b"kb/f\xe9/picture.png": "made up\n", b"kb/th\xe8.md": NEAR,
               b"kb/th\xe9.md": SECOND}
        self.into_the_index(base, old)
        self.git(base, "commit", "-q", "-m", "made up")
        status, output, errors = self.python(self.folder, "-c", SAY_WHAT_GIT_HOLDS, self.tools, self.folder, "")
        self.assertEqual(0, status, output + errors)
        lines = lines_of_git(output)
        self.assertEqual(['git rm --cached -- "kb/%s"' % name for name in
                          ("f[^ -~]/inside.md", "f[^ -~]/picture.png", "th[^ -~].md")], lines, output)
        self.assertIn("which takes out kb/th\\xe8.md and kb/th\\xe9.md", output)
        said = in_one_line(output)
        self.assertLess(said.index("give the first"), said.index("add each file under its new name (git add)"))
        self.assertLess(said.index("Only then take the old names out"), said.index("Then commit the renames."))
        for name, text in zip(("f_/inside.md", "f_/picture.png", "another-name.md", "th_.md"), old.values()):
            self.write(base / "kb" / name, text)
            self.git(base, "add", "kb/" + name)
        for line in lines:
            self.git(base, *shlex.split(line)[1:])
        self.assertEqual([], [name for name in self.in_the_index(base) if not name.isascii()])
        self.assertPasses(base, 3)
        self.git(base, "commit", "-q", "-m", "made up")
        self.assertEqual("", self.git(base, "status", "--porcelain"))
        with self.subTest("a file that this disk does not have"):
            output = self.python(self.folder, "-c", SAY_WHAT_GIT_HOLDS, self.tools, self.folder, "", "kb/th\u00ea.md")[1]
            self.assertNotIn("out of git too", output)      # a letter in UTF-8 is two bytes, and the pattern has one
            self.assertNotRegex(output, r"\([A-Z]+\d+\)")       # no label that only its author can look up

    def refused_for_a_name(self, base):
        status, output, errors = self.add(base, "topic/claim")
        self.assertEqual(1, status, output + errors)
        self.assertIn("REFUSED -- NOTHING was written", errors)
        return errors

    def rename_as_it_says(self, base, errors):
        line, = [line.strip() for line in errors.splitlines() if " -E -B -c " in line]
        status, output, said = self.start(base, "sh", "-c", line)
        self.assertEqual((0, "", ""), (status, output, said))

    def odd(self, base, name, text):
        """A file whose name is bytes, below the knowledge base."""
        full = os.fsencode(str(base)) + b"/" + name
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as file:
            file.write(text.encode("utf-8"))

    @only_on("linux", "it needs a disk that holds a name which is not UTF-8 as it is")
    def test_the_line_for_the_shell_renames_the_file_and_the_next_capture_goes_through(self):
        for committed in (False, True):
            with self.subTest("committed before" if committed else "not in git"):
                base = self.instance("committed" if committed else "not-in-git")
                self.write(base / "kb" / (COMPOSED + ".md"), NEAR)
                self.write(base / "kb" / "\U0001f600.md", CLAIM % ("A face for a name.", "id: c-face, "))
                self.all_committed(base)
                self.odd(base, b"kb/th\xe9.md", SECOND)
                self.odd(base, b"kb/f\xe9/inside.md", THIRD)
                self.odd(base, b"kb/f\xe9/picture.png", "made up\n")
                if committed:
                    self.all_committed(base)
                before = {path: path.read_bytes() for path in (base / "kb" / name for name in (
                    COMPOSED + ".md", "\U0001f600.md", "index.md", "topic/claim.md"))}
                errors = self.refused_for_a_name(base)
                self.rename_as_it_says(base, errors)
                self.assertEqual(before, {path: path.read_bytes() for path in before})
                self.assertEqual(SECOND.encode("utf-8"), (base / "kb" / "th_.md").read_bytes())
                self.assertEqual(THIRD.encode("utf-8"), (base / "kb" / "f_" / "inside.md").read_bytes())
                lines = lines_of_git(errors)
                self.assertEqual(['git rm --cached -- "kb/%s"' % name for name in
                                  ("f[^ -~]/inside.md", "f[^ -~]/picture.png", "th[^ -~].md")]
                                 if committed else [], sorted(lines), errors)
                self.git(base, "add", "kb/th_.md", "kb/f_")
                for line in lines:
                    self.git(base, *shlex.split(line)[1:])
                self.git(base, "commit", "-q", "-m", "made up")
                self.assertEqual(["kb/topic/claim.md"], self.captured(self.add(base, "topic/claim")))
                self.git(base, "add", "kb/index.md", "kb/topic/claim.md")
                status, _, _, both = self.hook(base)
                self.assertEqual(0, status, both)

    @only_on("linux", "it needs a disk that holds a name which is not UTF-8 as it is")
    def test_of_two_files_that_would_get_one_name_the_second_stays_until_the_first_has_another(self):
        """The way is followed to a commit hook that passes, and git holds both files."""
        base = self.instance()
        self.odd(base, b"kb/th\xe9.md", SECOND)
        self.odd(base, b"kb/th\xe8.md", THIRD)
        self.all_committed(base)
        errors = self.refused_for_a_name(base)
        self.assertIn("Of two that would get one name the second stays", in_one_line(errors))
        self.rename_as_it_says(base, errors)
        texts = sorted(path.read_bytes() for path in (base / "kb").glob("th*.md"))
        self.assertEqual(sorted(text.encode("utf-8") for text in (SECOND, THIRD)), texts)
        again = self.refused_for_a_name(base)
        stayed, = re.findall(r"would list (\S+) -- a topic file", in_one_line(again))
        self.assertRegex(stayed, r"^kb/th\\udce[89]\.md$")     # as Python has the byte in a name
        self.rename_as_it_says(base, again)
        self.assertEqual(texts, sorted(path.read_bytes() for path in (base / "kb").glob("th*.md")))
        (base / "kb" / "th_.md").rename(base / "kb" / "another-name.md")
        self.rename_as_it_says(base, again)
        self.git(base, "add", "kb/th_.md", "kb/another-name.md")
        line, = lines_of_git(errors)
        self.git(base, *shlex.split(line)[1:])
        status, _, _, both = self.hook(base)
        self.assertEqual(0, status, both)
        self.git(base, "commit", "-q", "-m", "made up")
        self.assertEqual(texts, sorted(self.git(base, "show", "HEAD:kb/" + name).encode("utf-8")
                                       for name in ("th_.md", "another-name.md")))
        self.assertEqual(["kb/topic/claim.md"], self.captured(self.add(base, "topic/claim")))


# Resolves the root of the instance `work`, given as the place, by the rules of this system or of those off Windows.
THE_ROOT = IMPORT_BOUNDARY + """
if how == "the rules off Windows":
    sys.platform = "linux"
print(kb_boundary.resolve_instance("work", {"work": {"root": places[0], "remote_owner": "made-up",
                                                     "identity": "made.up@example.invalid"}})[0])
"""


class ARootThatIsNoFullPath(NamesInAKnowledgeBase):
    """Off Windows a root such as the template's `C:/path/to/...` names no folder. It is quoted as it was written,
    and not as a place below the current folder."""

    @only_on(("darwin", "linux"), "on Windows the template's root is a full path")
    def test_the_root_of_the_template_is_quoted_as_it_is_written(self):
        self.setting("KB_MANIFEST", (ROOT / "plugins" / "aor-kb" / "instances.yml.example").read_bytes().decode("utf-8"))
        status, output, errors = self.tool(self.folder, "kb_query.py", "--instance", "work")
        self.assertEqual(2, status, output + errors)
        self.assertIn("'C:/path/to/your-work-kb-repo'", errors)
        self.assertIn(str(self.folder / "settings" / SETTINGS["KB_MANIFEST"]), errors)
        self.assertIn("full path", errors)
        self.assertNotIn(str(self.folder / "C:"), errors)

    @only_on("win32", "it plays on Windows what the test above asks of the other systems")
    def test_by_the_rules_off_windows_a_root_is_quoted_as_it_is_written(self):
        base = self.instance("knowledge")
        with self.subTest("the rules off Windows"):
            status, output, errors = self.python(self.folder, "-c", THE_ROOT, self.tools, self.folder,
                                                 "the rules off Windows", "knowledge")
            self.assertEqual((2, ""), (status, output), errors)
            self.assertIn("'knowledge'", errors)
            self.assertIn(str(self.folder / "settings" / SETTINGS["KB_MANIFEST"]), errors)
            self.assertIn("full path", errors)
        with self.subTest("a control: on Windows such a root is taken as before"):
            status, output, errors = self.python(self.folder, "-c", THE_ROOT, self.tools, self.folder, "", "knowledge")
            self.assertEqual((0, [str(base)]), (status, output.splitlines()), errors)


# Runs a tool in this process, where the system refuses to let one file be written, or fails in another way: `how`
# is the name of the system's error and that of the file.
WHERE_A_WRITE_IS_REFUSED = IMPORT_BOUNDARY + """
import errno
import kb_capture, kb_lint
error, name = how.split(" at ")
number, write = getattr(errno, error), kb_lint.write_utf8
def played(path, text):
    if os.path.basename(str(path)) == name:
        raise OSError(number, "made up", str(path))
    write(path, text)
kb_lint.write_utf8 = played
sys.argv = places
sys.exit({"kb_lint.py": kb_lint, "kb_capture.py": kb_capture}[places[0]].main())
"""


# Runs a command of kb_capture.py in this process, where the system refuses one more access, `how`: to the manifest, or to
# the list of a `register` command after the line was written, or for good from then on.
WHERE_AN_ACCESS_IS_REFUSED = IMPORT_BOUNDARY + """
import errno
import kb_capture
def refused(path):
    raise PermissionError(errno.EACCES, "made up", str(path))
class NotToBeLookedAt(type(Path())):
    def is_file(self):
        refused(self)
if how == "the manifest":
    where = kb_boundary.manifest_path()
    kb_boundary.manifest_path = lambda: NotToBeLookedAt(where)
else:
    for command, file in (("append_workpath", kb_boundary.workpaths_path()),
                          ("append_registry", kb_boundary.registry_path())):
        def written_and_refused(*args, write=getattr(kb_boundary, command), file=file):
            write(*args)
            if how == "after the write and for good":
                type(Path()).read_bytes = lambda self: refused(self)
            refused(file)
        setattr(kb_boundary, command, written_and_refused)
sys.argv = ["kb_capture.py", *places]
sys.exit(kb_capture.main())
"""


class AWriteThatTheSystemRefuses(NamesInAKnowledgeBase):
    """An agent can be kept from writing outside its project folder. The tool says in one line which file the system
    refused and whether a claim is on the disk, and ends with exit 1. A file made read-only stands in for such a
    file."""

    def locked(self, path):
        """The file may not be written until the test ends."""
        os.chmod(str(path), stat.S_IREAD)
        self.addCleanup(os.chmod, str(path), stat.S_IREAD | stat.S_IWRITE)
        return path

    def assertNotPermitted(self, outcome, path, *words):
        status, output, errors = outcome
        said = [line for line in errors.splitlines() if "NOT PERMITTED" in line]
        self.assertNotIn("Traceback", output + errors)
        self.assertEqual((1, 1), (status, len(said)), output + errors)
        self.assertIn("the system refused access to %s" % path, said[0])
        for wanted in words:
            self.assertIn(wanted, said[0])
        return said[0]

    def test_a_topic_file_that_may_not_be_written_leaves_no_claim(self):
        base = self.instance()
        claim = self.locked(base / "kb" / "topic" / "claim.md")
        outcome = self.add(base, "topic/claim")
        said = self.assertNotPermitted(outcome, claim, "No claim was written.", "the knowledge base's folder")
        self.assertNotIn("is on the disk", said)
        self.assertNotIn("wrote", outcome[1])
        self.assertEqual("", self.git(base, "status", "--porcelain"))

    def test_add_and_reconfirm_say_so_when_they_are_called_as_a_user_calls_them(self):
        """Through the command line, with a folder that is registered for the knowledge base."""
        base = self.instance("work")
        office = self.folder / "office"
        office.mkdir()
        self.setting("KB_WORKSPACES", json.dumps({"path": str(office), "choice": "work", "ts": "2020-01-01"}) + "\n")
        claim = self.locked(base / "kb" / "topic" / "claim.md")
        for command in (("add", "--topic", "topic/claim", "--kind", "fact", "--text", "Captured.", "--v", "unverified"),
                        ("reconfirm", "c-ownn")):
            with self.subTest(command[0]):
                self.assertNotPermitted(self.tool(office, "kb_capture.py", *command, "--instance", "work"), claim,
                                        "No claim was written.")

    def test_a_manifest_that_may_not_be_looked_at_ends_every_command_in_one_line(self):
        manifest = self.folder / "settings" / SETTINGS["KB_MANIFEST"]
        for command, words in ((("route",), "Nothing was written."), (("reconfirm", "c-ownn"), "No claim was written."),
                               (("add", "--topic", "a", "--kind", "fact", "--text", "A."), "No claim was written.")):
            with self.subTest(command[0]):
                self.assertNotPermitted(self.python(self.folder, "-c", WHERE_AN_ACCESS_IS_REFUSED, self.tools, self.folder,
                                                    "the manifest", *command, "--instance", "work"), manifest, words)

    def test_a_register_command_that_is_refused_after_the_write_says_what_stands_in_the_file(self):
        folder = self.folder / "office"
        folder.mkdir()
        for name, command in (("KB_WORKPATHS", ("register-work-path", "--path", folder)),
                              ("KB_WORKSPACES", ("register-workspace", "--choice", "work"))):
            for how, words in (("after the write", "But %s stands in %s now, so it is registered."),
                               ("after the write and for good", "Whether %s was registered could not be found out, since "
                                                                "%s")):
                with self.subTest("%s, %s" % (command[0], how)):
                    self.setting(name, "")
                    file = self.folder / "settings" / SETTINGS[name]
                    said = self.assertNotPermitted(
                        self.python(folder, "-c", WHERE_AN_ACCESS_IS_REFUSED, self.tools, self.folder, how, *command,
                                    "--operator-confirm"), file, words % (folder, file))
                    self.assertNotIn("Nothing was registered", said)
                    self.assertEqual(1, len(file.read_bytes().splitlines()))

    def test_an_index_that_may_not_be_written_leaves_the_claim_on_the_disk_and_the_line_says_so(self):
        base = self.instance()
        index = self.locked(base / "kb" / "index.md")
        said = self.assertNotPermitted(self.add(base, "topic/claim"), index,
                                       "The claim is on the disk, in kb/topic/claim.md. Do not capture it again, it would "
                                       "stand there twice.", "Not done: the index, which the next capture makes anew.")
        self.assertNotIn("No claim was written", said)
        self.assertNotIn("`kb-lint fix`", said)
        line, = re.findall(r"`(git [^`]+)`", said)
        self.assertEqual(" M kb/topic/claim.md\n", self.git(self.folder, *shlex.split(line)[1:]))
        self.assertIn("Captured.", (base / "kb" / "topic" / "claim.md").read_bytes().decode("utf-8"))

    def test_a_linked_file_that_may_not_be_written_leaves_the_link_and_the_index_undone(self):
        base = self.instance()
        self.write(base / "kb" / "second.md", SECOND)
        self.all_committed(base)
        second = self.locked(base / "kb" / "second.md")
        self.assertNotPermitted(self.add(base, "topic/claim", "supersedes=c-secd"), second,
                                "The claim is on the disk, in kb/topic/claim.md.", "`kb-lint fix`",
                                "the index, which the next capture makes anew")
        self.assertEqual(SECOND.encode("utf-8"), second.read_bytes())

    def test_the_fix_that_the_capture_page_gives_then_writes_into_no_draft_of_another_session(self):
        """The command is taken out of the page's text and called for the topic file, from the folder of the knowledge base
        and from another one. The claim gets its id, its link the other end in a second file, and a third file, which holds
        a claim without an id, stays as it is. A fix over the whole folder writes into that one too."""
        line, = [line for line in text_of("plugins/aor-kb/skills/aor-kb-capture/SKILL.md").splitlines()
                 if "NOT PERMITTED" in line and "Never say that the claim was saved" in line]     # not that of reconfirm
        command, = re.findall("`(<PY> [^`]* fix [^`]*)`", line)
        for place in ("the folder of the knowledge base", "another folder"):
            with self.subTest("called in " + place):
                base = self.instance(place.replace(" ", "-"))
                self.write(base / "kb" / "second.md", SECOND)
                self.all_committed(base)
                claim = self.write(base / "kb" / "topic" / "claim.md", OWN + '- [fact] Captured. {supersedes: c-secd, '
                                   'v: ran-tool 2020-01-01, conf: high, src: "made up"}\n')
                draft = self.write(base / "kb" / "draft.md", OWN_WITHOUT_ID)
                filled = command
                for name, value in (("<PY>", "python -E -B"), ("<plugin-root>", self.tools.parent.as_posix()),
                                    ("<repo-root>", base.as_posix()), ("<topic file>", "kb/topic/claim.md")):
                    filled = filled.replace(name, value)
                self.assertNotIn("<", filled)
                status, output, errors = self.start(base if place.startswith("the") else self.folder, sys.executable,
                                                    *shlex.split(filled)[1:])
                self.assertEqual(OWN_WITHOUT_ID.encode("utf-8"), draft.read_bytes(), "%s wrote into the draft" % filled)
                self.assertEqual(0, status, output + errors)
                self.assertEqual(["kb/second.md", "kb/topic/claim.md"], sorted(re.findall(r"(?m)^wrote: (\S+)", output)))
                given, = re.findall(r"Captured\. \{id: (c-\w+), supersedes: c-secd, ", claim.read_bytes().decode("utf-8"))
                self.assertIn("superseded-by: " + given, (base / "kb" / "second.md").read_bytes().decode("utf-8"))
                status, output, errors = self.tool(base, "kb_lint.py", "fix")       # a control
                self.assertEqual(0, status, output + errors)
                self.assertNotEqual(OWN_WITHOUT_ID.encode("utf-8"), draft.read_bytes())

    def test_a_reconfirmed_claim_that_may_not_be_written_and_one_whose_link_may_not(self):
        base = self.instance()
        claim = self.write(base / "kb" / "topic" / "claim.md",
                           CLAIM % ("It follows another.", "id: c-ownn, supersedes: c-secd, "))
        second = self.write(base / "kb" / "second.md", SECOND)
        self.all_committed(base)
        with self.subTest("the claim itself"):
            self.locked(claim)
            before = claim.read_bytes()
            outcome = self.python(self.folder, "-c", RECONFIRM, self.tools, self.folder, "", base, "c-ownn")
            self.assertNotPermitted(outcome, claim, "No claim was written.")
            self.assertEqual(before, claim.read_bytes())
            os.chmod(str(claim), stat.S_IREAD | stat.S_IWRITE)
        with self.subTest("the link in another file"):
            self.locked(second)
            outcome = self.python(self.folder, "-c", RECONFIRM, self.tools, self.folder, "", base, "c-ownn")
            said = self.assertNotPermitted(outcome, second, "The claim is on the disk, in kb/topic/claim.md",
                                           "Do not reconfirm it again.", "`kb-lint fix`")
            self.assertNotIn("the index", said)
            self.assertNotIn("count twice", said)       # a fact has no count
            self.assertNotIn(before, claim.read_bytes())
        with self.subTest("the same for a lesson, which has a count"):
            os.chmod(str(second), stat.S_IREAD | stat.S_IWRITE)
            self.git(base, "checkout", "-q", "--", "kb")
            self.write(claim, OWN.split("- [fact]")[0] + "- [lesson] It follows another. {id: c-less, seen: 1, "
                                                         "confirmed: 2020-01-01, supersedes: c-secd}\n")
            self.all_committed(base)
            self.locked(second)
            outcome = self.python(self.folder, "-c", RECONFIRM, self.tools, self.folder, "", base, "c-less")
            self.assertNotPermitted(outcome, second, "Do not reconfirm it again, it would count twice.")

    def test_a_list_or_a_registry_that_may_not_be_written_registers_nothing(self):
        folder = self.folder / "office"
        folder.mkdir()
        for name, command in (("KB_WORKPATHS", ("register-work-path", "--path", folder)),
                              ("KB_WORKSPACES", ("register-workspace", "--choice", "work"))):
            with self.subTest(command[0]):
                self.setting(name, "")
                file = self.locked(self.folder / "settings" / SETTINGS[name])
                self.assertNotPermitted(self.tool(folder, "kb_capture.py", *command, "--operator-confirm"), file,
                                        "Nothing was registered.", "the settings folder")
                self.assertEqual(b"", file.read_bytes())

    def test_init_says_which_of_its_files_it_has_made(self):
        for refused, words in (("instances.yml", "init has made none of its three files."),
                               ("workspaces.jsonl", "init has made instances.yml of its three files.")):
            for error in ("EACCES", "EPERM", "EROFS"):      # what a system answers for a file, a sandbox and a whole disk
                with self.subTest(refused, error=error):
                    root = self.folder / ("without-%s-%s" % (refused, error))
                    outcome = self.python(self.folder, "-c", WHERE_A_WRITE_IS_REFUSED, self.tools, self.folder,
                                          error + " at " + refused, "kb_capture.py", "init", "--root", root)
                    self.assertNotPermitted(outcome, root / refused, words, "the settings folder")

    def test_a_fix_says_which_files_it_has_written_so_far(self):
        base = self.repository()
        first = self.write(base / "kb" / "a.md", OWN_WITHOUT_ID)
        second = self.locked(self.write(base / "kb" / "b.md", OWN_WITHOUT_ID))
        self.assertNotPermitted(self.tool(base, "kb_lint.py", "fix"), second, "Written so far: kb/a.md.")
        self.assertIn("{id: c-", first.read_bytes().decode("utf-8"))
        self.assertNotPermitted(self.tool(base, "kb_lint.py", "fix"), second, "Nothing was written.")

    def test_a_fix_in_a_commit_hook_says_that_what_it_has_written_is_to_be_staged(self):
        """Else the next fix refuses it, since it differs from its staged copy."""
        base = self.repository()
        first = self.write(base / "kb" / "a.md", OWN_WITHOUT_ID)
        second = self.write(base / "kb" / "b.md", OWN_WITHOUT_ID)
        self.git(base, "add", "kb")
        self.locked(second)
        self.assertNotPermitted(self.tool(base, "kb_lint.py", "fix", "--changed", "--hook"), second,
                                "Written so far: kb/a.md. Stage what was written (git add)")
        self.assertIn("{id: c-", first.read_bytes().decode("utf-8"))
        self.git(base, "add", "kb/a.md")
        os.chmod(str(second), stat.S_IREAD | stat.S_IWRITE)
        status, output, _, both = self.hook(base, "fix")
        self.assertEqual(0, status, both)
        self.assertIn("wrote: kb/b.md", output, both)

    def test_another_fault_of_the_system_ends_as_before(self):
        """A control: what is not a refusal is not called one, so that a fault of the tool stays in sight."""
        for tool in ("kb_capture.py init", "kb_lint.py fix"):
            with self.subTest(tool):
                name = "instances.yml" if "init" in tool else "a.md"
                base = self.repository(tool.split()[1])
                self.write(base / "kb" / "a.md", OWN_WITHOUT_ID)
                more = ["--root", self.folder / "new-settings"] if "init" in tool else []
                status, output, errors = self.python(base, "-c", WHERE_A_WRITE_IS_REFUSED, self.tools, self.folder,
                                                     "ENOSPC at " + name, *tool.split(), *more)
                self.assertEqual(1, status, output + errors)
                self.assertIn("Traceback", errors)
                self.assertNotIn("NOT PERMITTED", errors)


# The wheels whose contents lie in the plugin's third_party: the package's name and version, the sha256 of the wheel, and
# the sha256 of its RECORD, which lists every file with its hash.
WHEELS = {
    "strictyaml-1.7.3": ("fb5c8a4edb43bebb765959e420f9b3978d7f1af88c80606c03fb420888f5d1c7",
                         "5e30e5d171744274629a019ca34ebaa6a7d0bd870729d4f02a3261d74889a7cd"),
    "python_dateutil-3.0.0": ("3c79630202e4152c6add678446984236efe4f57e84d8e892aab0637bab82e9fd",
                              "7349f5d111629e2aa8cbb4969b220558c9edd72f9873c56bd5b60804dae9fb47"),
    "six-1.17.0": ("4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274",
                   "5067d83422e8d7118fdca18230fc735d9f9afabf72647606bacc7a70d5f6901d")}
LICENCES = ("strictyaml-1.7.3.dist-info/LICENSE.txt", "python_dateutil-3.0.0.dist-info/licenses/LICENSE",
            "six-1.17.0.dist-info/LICENSE", "LICENSE-ruamel.yaml.txt", "LICENSE-PyYAML.txt")


class TheCopies(unittest.TestCase):
    """The folder third_party holds what three wheels hold, byte for byte, and three files that came in none of them."""

    def setUp(self):
        folder = ROOT / "plugins" / "aor-kb" / "third_party"
        self.held = {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*")
                     if path.is_file()}

    def test_every_file_is_the_one_that_its_wheel_brought(self):
        wrong, known = [], {"SOURCES.md", "LICENSE-ruamel.yaml.txt", "LICENSE-PyYAML.txt"}
        for wheel, (_, digest) in WHEELS.items():
            record = wheel + ".dist-info/RECORD"
            raw = self.held.get(record, b"")
            if hashlib.sha256(raw).hexdigest() != digest:
                wrong.append("not the RECORD of the wheel: " + record)
            known.add(record)
            for name, listed, _size in csv.reader(io.StringIO(raw.decode("utf-8"))):
                known.add(name)
                found = base64.urlsafe_b64encode(hashlib.sha256(self.held.get(name, b"")).digest()).decode("ascii")
                if name not in self.held:
                    wrong.append("not there: " + name)
                elif name != record and listed != "sha256=" + found.rstrip("="):
                    wrong.append("changed: " + name)
        self.assertEqual([], wrong + ["in no RECORD: " + name for name in sorted(set(self.held) - known)])

    def test_the_page_beside_them_names_each_with_its_version_and_its_wheel(self):
        page = self.held.get("SOURCES.md", b"").decode("utf-8")
        for wheel, (digest, _) in WHEELS.items():
            name, version = wheel.replace("_", "-").rsplit("-", 1)
            line = next((line for line in page.splitlines() if digest in line), "")
            self.assertIn("| `%s` | %s | `%s-" % (name, version, wheel), line, "no such line for " + wheel)
        self.assertIn("ruamel.yaml", page)
        self.assertIn("0.16.13", page)

    def test_the_licence_of_each_is_there(self):
        for name in LICENCES:
            with self.subTest(name):
                self.assertIn(b"opyright", self.held.get(name, b""))
                self.assertIn(name, self.held.get("SOURCES.md", b"").decode("utf-8"))
        # no RECORD holds the hash of these two: strictyaml's wheel leaves them out
        for name, digest in (("ruamel.yaml", "c23c8e074b284ac664e9bbe42ee0eb10287fd0c562130f169696f452a0aa5485"),
                             ("PyYAML", "d0d8b09800a45cd982e9568fc7669d9c1a4c330e275a821bbe24d54366d16fe9")):
            with self.subTest(name):
                self.assertEqual(digest, hashlib.sha256(self.held.get("LICENSE-%s.txt" % name, b"")).hexdigest())

    def test_the_library_knows_the_longest_name_of_a_module_in_them(self):
        """By it the message for a path that is too long is chosen."""
        listed = [line.split(",")[0] for record in self.held if record.endswith("/RECORD")
                  for line in self.held[record].decode("utf-8").splitlines()]
        number = re.search(r"(?m)^LONGEST = (\d+)\b", text_of("plugins/aor-kb/tools/kb_library.py"))
        self.assertIsNotNone(number, "kb_library.py has no such number")
        self.assertEqual(max(len(name) for name in listed if name.endswith(".py")), int(number[1]))


# Runs a tool as a script and says at the end, whatever ended it, from where each module came that the user may have of
# their own.
TELL = """
import atexit, json, os, runpy, sys
def tell():
    names = ("strictyaml", "dateutil", "six")
    came = {name: getattr(sys.modules.get(name), "__file__", None)
            for name in [*names, "_ruamel_yaml", "ruamel.ordereddict", *(
                name for name in list(sys.modules) if name.split(".")[0] in names)]}
    print("TELL " + json.dumps(came), file=sys.__stderr__)
atexit.register(tell)
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(sys.argv[0])
runpy.run_path(sys.argv[0], run_name="__main__")
"""

# Imports kb_library from the folder named first, with this version in the place of Python's own when one is given.
IMPORT_LIBRARY = """
import json, sys
from pathlib import Path
tools, version = sys.argv[1], json.loads(sys.argv[2])
if version:
    sys.version_info = tuple(version)
sys.path.insert(0, tools)
before = set(sys.modules)
import kb_library
"""

# A user's own packages. Each would show: strictyaml fails when it is used, and the two that strictyaml looks for beside
# itself say so. dateutil has the module that strictyaml imports.
OF_THE_USER = {
    "strictyaml.py": "def dirty_load(*args, **named):\n    raise RuntimeError('made up: the user\\'s own strictyaml')\n",
    "dateutil/__init__.py": "", "dateutil/parser.py": "def parse(*args, **named):\n    raise RuntimeError('made up')\n",
    "six.py": "", "_ruamel_yaml.py": "class CParser: pass\nclass CEmitter: pass\n", "ruamel/__init__.py": "",
    "ruamel/ordereddict.py": "from collections import OrderedDict as ordereddict\n"}

# Puts the user's own `six` in front of every search path, as a package that is installed to be edited can do.
FINDER = """import importlib.util, sys
from pathlib import Path
class Finder:
    @staticmethod
    def find_spec(name, path=None, target=None):
        if name == "six":
            return importlib.util.spec_from_file_location(name, str(Path(__file__).with_name("six.py")))
sys.meta_path.insert(0, Finder)
"""


class TheLibrary(InAFolderOfItsOwn):
    """The tools read YAML with the copies inside the plugin, whatever else is installed, and say so when they cannot.
    The user's own packages lie in an environment that is made in the test's folder, without a network."""

    def an_environment(self, name, packages=(), **files):
        """Python in an environment of its own that holds these packages, and files such as one that loads modules before
        a tool's first line. Returns the program and the folder of the packages."""
        home = self.folder / name
        status, output, errors = self.start(self.folder, sys.executable, "-m", "venv", "--without-pip", home)
        self.assertEqual(0, status, output + errors)
        python = home / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        _, output, _ = self.start(self.folder, python, "-E", "-c",
                                  "import json, sysconfig; print(json.dumps(sysconfig.get_path('purelib')))")
        site = Path(json.loads(output))
        self.assertTrue(site.resolve().is_relative_to(self.folder), site)
        for file, text in dict(packages, **files).items():
            self.write(site / file, text)
        return python, site

    def a_copy(self, name="plugin", without="__pycache__"):
        """The plugin, copied but for one file or folder. Its tools are the ones that the test starts from then on. What
        shall be missing is left out and not deleted: a scanner can hold a file that has just been written."""
        copy = self.folder / name
        shutil.copytree(str(ROOT / "plugins" / "aor-kb"), str(copy),
                        ignore=shutil.ignore_patterns("__pycache__", without))
        self.tools = copy / "tools"
        return copy

    def three_calls(self, base):
        return [("kb_query.py",), ("kb_lint.py", "check", base / "kb"), ("kb_capture.py", "--help")]

    def assertTheCopies(self, python, *flags, **variables):
        """Each of the three tools that can be started does its work, with the copies and nothing else."""
        base = self.knowledge_base()
        copies = (self.tools.parent / "third_party").resolve()
        for name, *more in self.three_calls(base):
            status, output, errors = self.start(base, python, *flags, "-c", TELL, self.tools / name, *more, **variables)
            both = "%s: exit %s\n%s%s" % (name, status, output, errors)
            self.assertEqual(0, status, both)
            self.assertNotIn("Traceback", errors, both)
            self.assertIn({"kb_query.py": "c-ownn", "kb_lint.py": "1 claims", "kb_capture.py": "usage:"}[name], output, both)
            came = json.loads(re.findall("(?m)^TELL (.*)$", errors)[0])
            self.assertEqual((None, None), (came.pop("_ruamel_yaml"), came.pop("ruamel.ordereddict")), both)
            self.assertIn("dateutil.parser", came)
            for one, file in came.items():
                if not one.startswith("six.moves"):     # six makes these up, and they have no file
                    self.assertTrue(file and Path(file).resolve().is_relative_to(copies), "%s: %s\n%s" % (one, file, both))

    def test_the_packages_of_the_user_are_not_used(self):
        python, _ = self.an_environment("own", OF_THE_USER)
        self.assertTheCopies(python, "-E", "-B")

    def test_a_package_of_the_user_that_is_loaded_before_the_tool_is_not_used(self):
        python, _ = self.an_environment("own", OF_THE_USER, **{
            "made-up.pth": "import six, strictyaml, _ruamel_yaml, dateutil.parser\n"})
        self.assertTheCopies(python, "-E", "-B")

    def test_a_package_of_the_user_on_pythonpath_is_not_used(self):
        python, _ = self.an_environment("own")
        for file, text in OF_THE_USER.items():
            self.write(self.folder / "on-the-path" / file, text)
        self.assertTheCopies(python, "-B", PYTHONPATH=str(self.folder / "on-the-path"))

    def test_the_tools_leave_no_bytecode_in_the_plugin(self):
        """Without `-B`, and with `-E`, since the test's environment holds the variable that forbids bytecode."""
        copy, base = self.a_copy(), self.knowledge_base()
        for name, *more in self.three_calls(base):
            status, output, errors = self.start(base, sys.executable, "-E", self.tools / name, *more)
            self.assertEqual(0, status, output + errors)
        self.assertEqual([], [name for name in names(copy) if name.endswith((".pyc", "__pycache__"))])

    def test_loading_the_library_brings_nothing_that_reaches_a_network_or_starts_a_program(self):
        status, output, errors = self.python(self.folder, "-c", IMPORT_LIBRARY + "print(json.dumps(sorted("
                                             "set(sys.modules) - before)))\n", self.tools, "null")
        self.assertEqual(0, status, errors)
        loaded = json.loads(output)
        self.assertIn("strictyaml.parser", loaded)
        self.assertEqual([], [name for name in ("socket", "ssl", "http.client", "urllib.request", "subprocess",
                                                "dateutil.zoneinfo") if name in loaded])

    def test_the_folder_of_the_copies_can_be_a_link(self):
        copy, base = self.a_copy(without="third_party"), self.knowledge_base()
        elsewhere = self.folder / "elsewhere"
        shutil.copytree(str(ROOT / "plugins" / "aor-kb" / "third_party"), str(elsewhere))
        self.link(copy / "third_party", elsewhere)
        for name, *more in self.three_calls(base):
            status, output, errors = self.tool(base, name, *more)
            self.assertEqual(0, status, output + errors)
        status, output, errors = self.python(self.folder, copy / "smoke-test.py")
        self.assertIn("PASS SMOKE-8", output)
        self.assertEqual(0, status, output + errors)

    def cannot_be_loaded(self, python, *words):
        """The tools say why, and exit with 3."""
        said = []
        for name in ("kb_query.py", "kb_lint.py", "kb_capture.py"):
            status, output, errors = self.start(self.folder, python, "-E", "-B", self.tools / name, "--help")
            self.assertEqual((3, ""), (status, output), errors)
            self.assertNotIn("Traceback", errors)
            said.append(errors)
        self.assertEqual(1, len(set(said)), said)
        self.assertRegex(errors.splitlines()[0], "^aor-kb: the plugin's own copy of its library cannot be loaded")
        self.assertNotIn("pip install", errors)
        said = " ".join(errors.split())
        for wanted in ("nothing to install with pip", "Python %d.%d.%d" % sys.version_info[:3], str(python),
                       str(self.tools.parent / "third_party"), *words):
            self.assertIn(wanted, said)
        return said

    def test_a_folder_that_is_damaged_is_said_to_be_so(self):
        """With packages of the user's own and without them: they fill no gap, and are not named as the cause."""
        nothing = "__pycache__"
        damages = {     # {the damage: (what is missing, up to where parser.py goes, what the message names)}
            "no dateutil": ("dateutil", None, "dateutil"),
            "a file that ends early": (nothing, lambda raw: 4000, "ImportError"),
            "no copies at all": ("third_party", None, "Error"),
            "a file that ends in a bracket": (nothing, lambda raw: re.search(rb"\ndef \w+\(", raw).end(),
                                              "SyntaxError")}
        with_them, without = self.an_environment("own", OF_THE_USER)[0], self.an_environment("none")[0]
        for number, (damage, (missing, end, word)) in enumerate(damages.items()):
            file = self.a_copy("plugin-%d" % number, missing) / "third_party" / "strictyaml" / "parser.py"
            if end:
                raw = file.read_bytes()
                file.write_bytes(raw[:end(raw)])
            for python in (with_them, without):
                with self.subTest("%s, %s" % (damage, "packages of the user's own" if python == with_them else "none")):
                    said = self.cannot_be_loaded(python, word, "incomplete or damaged", "reinstall the plugin")
                    self.assertNotIn("another package", said)

    def test_the_smoke_test_of_a_plugin_without_one_of_the_copies_says_so_and_gets_to_its_last_line(self):
        copy = self.a_copy(without="dateutil")
        status, output, errors = self.python(self.folder, copy / "smoke-test.py")
        both = output + errors
        self.assertEqual(1, status, both)
        self.assertNotIn("Traceback", both)
        self.assertIn("\nFAIL SMOKE-8", output, both)
        self.assertIn("the plugin's own copy of its library cannot be loaded", output, both)
        self.assertRegex(output.splitlines()[-1], "^RED -- ", both)

    def test_a_folder_that_may_not_be_read_is_told_with_the_same_exit_status(self):
        """In Python 3.9 and 3.12 the question whether a file is there raises where the folder may not be read, and in 3.9 the
        one for the folder's own place does too. That is played, for copies that cannot be loaded, with packages of the
        user's own and without them."""
        copy = self.a_copy(without="six.py")
        refuse = ("from pathlib import Path\nresolve = Path.resolve\ndef refuse(self):\n"
                  "    raise PermissionError(13, 'made up: refused', str(self))\nPath.is_file = refuse\n"
                  "Path.resolve = lambda self: refuse(self) if self.name == 'third_party' else resolve(self)\n")
        for python in (self.an_environment("own", OF_THE_USER)[0], self.an_environment("none")[0]):
            with self.subTest(python.parents[1].name):
                status, output, errors = self.start(self.folder, python, "-E", "-B", "-c", refuse + IMPORT_LIBRARY,
                                                    copy / "tools", "null")
                self.assertNotIn("Traceback", errors)
                self.assertEqual((3, ""), (status, output), errors)
                for words in ("incomplete or damaged", "Or this user may not read all of it", "nothing to install with pip"):
                    self.assertIn(words, " ".join(errors.split()))
                self.assertNotIn("another package", errors)

    @only_on("win32", "only Windows has a length that a path may not reach")
    def test_a_path_that_is_too_long_for_windows_is_named(self):
        """The plugin lies so deep that the longest path of the copies reaches 260 signs. Where Windows takes long paths all
        the same, sound copies are loaded as ever; copies that cannot be loaded get the same words there."""
        top = self.folder / "deep"
        deep = top / ("d" * (216 - len(str(top / "plugin-0")) - 1))
        self.addCleanup(shutil.rmtree, "\\\\?\\" + str(top))       # that prefix takes a path of any length
        for number, missing in enumerate(("__pycache__", "six.py")):
            with self.subTest("without " + missing):
                plugin = deep / ("plugin-%d" % number)
                self.assertEqual(216, len(str(plugin)))
                shutil.copytree(str(ROOT / "plugins" / "aor-kb"), "\\\\?\\" + str(plugin),
                                ignore=shutil.ignore_patterns("__pycache__", missing))
                self.tools = plugin / "tools"
                status, output, errors = self.tool(self.folder, "kb_query.py", "--help")
                if status == 0 and missing != "six.py":
                    self.assertIn("usage:", output)
                    continue
                said = self.cannot_be_loaded(sys.executable, "too long for Windows", "a folder with a shorter path")
                self.assertNotIn("damaged", said)

    def test_a_package_that_steps_in_front_of_the_copies_is_named(self):
        """The copies are sound, so to reinstall the plugin would mend nothing."""
        self.a_copy()
        python, site = self.an_environment("own", OF_THE_USER, **{"finder.py": FINDER, "made-up.pth": "import finder\n"})
        said = self.cannot_be_loaded(python, "another package of this Python", "an environment without that package")
        place, = re.findall(r"`six` came from (.*six\.py)", said)
        self.assertEqual((site / "six.py").resolve(), Path(place).resolve())
        self.assertNotIn("reinstall the plugin", said)

    def with_the_version(self, version, tools):
        return self.python(self.folder, "-c", IMPORT_LIBRARY + "print('loaded')\n", tools, json.dumps(version))

    def test_a_python_that_is_too_old_is_said_to_be_so_before_anything_is_loaded(self):
        self.a_copy(without="third_party")      # so that a question that comes too late shows
        for version in ([3, 8, 19], [3, 7, 0]):
            with self.subTest(version):
                status, output, errors = self.with_the_version(version, self.tools)
                self.assertEqual((3, ""), (status, output), errors)
                self.assertEqual("aor-kb: this is Python %d.%d.%d, and this plugin needs Python 3.9 or later"
                                 % tuple(version), errors.splitlines()[0])
                self.assertNotIn("Traceback", errors)
                self.assertNotIn("copy", errors)
                self.assertIn(sys.executable, errors)
        status, output, errors = self.with_the_version([3, 9, 0], ROOT / "plugins" / "aor-kb" / "tools")
        self.assertEqual((0, "loaded\n"), (status, output), errors)

    def test_a_python_newer_than_those_that_were_tried_is_named_only_where_the_copies_fail(self):
        sound = self.tools
        broken = self.a_copy(without="six.py")
        for version, named in (([3, 15, 9], False), ([3, 16, 0], True)):
            with self.subTest(version):
                self.assertEqual((0, "loaded\n"), self.with_the_version(version, sound)[:2])
                status, output, errors = self.with_the_version(version, broken / "tools")
                self.assertEqual((3, ""), (status, output), errors)
                self.assertNotIn("Traceback", errors)
                self.assertIn("reinstall the plugin", " ".join(errors.split()))
                self.assertEqual(named, "newer than 3.15" in " ".join(errors.split()), errors)

    def test_the_first_lines_of_the_library_can_be_read_by_an_older_python(self):
        """The question for the version stands in this file, so a Python that is too old has to be able to read it, and
        each tool that it is started with."""
        for name in ("kb_library", "kb_lint", "kb_boundary", "kb_query", "kb_capture"):
            with self.subTest(name):
                ast.parse(text_of("plugins/aor-kb/tools/%s.py" % name), feature_version=(3, 7))

    def test_what_a_user_with_an_own_strictyaml_sees_does_not_depend_on_it(self):
        """A query, a check of the whole and one of what is staged, for a knowledge base with three claims."""
        base = self.knowledge_base()
        self.write(base / "kb" / "topic" / "second.md", SECOND)
        self.git(base, "init", "-q", "-b", "main")
        self.git(base, "add", "-A")
        self.git(base, "commit", "-q", "-m", "made up")
        self.write(base / "kb" / "topic" / "third.md", THIRD)
        self.git(base, "add", "-A")
        said = []
        for python in (self.an_environment("own", OF_THE_USER)[0], self.an_environment("none")[0]):
            said.append([self.start(base, python, "-E", "-B", self.tools / name, *more) for name, *more in (
                ("kb_query.py",), ("kb_lint.py", "check"), ("kb_lint.py", "check", "--changed", "--hook"))])
        self.assertEqual([0, 0, 0], [status for status, _, _ in said[0]], said[0])
        self.assertEqual(["c-ownn", "c-secd", "c-thrd"], sorted(served(said[0][0][1])))
        self.assertIn("1 claims", said[0][2][1])
        self.assertEqual(said[1], said[0])


PAGES = tuple("plugins/aor-kb/skills/aor-kb-%s/SKILL.md" % name for name in ("capture", "query", "setup"))


def text_of(name):
    return (ROOT / name).read_bytes().decode("utf-8")


def texts_about_the_plugin():
    """{name: text} of every file of the plugin but those that came in a wheel, which its RECORD lists, and of the
    repository's README and marketplace."""
    plugin = ROOT / "plugins" / "aor-kb"
    copies = plugin / "third_party"
    came = {copies / line.split(",")[0] for record in copies.glob("*.dist-info/RECORD")
            for line in record.read_bytes().decode("utf-8").splitlines()}
    files = [path.relative_to(ROOT).as_posix() for path in sorted(plugin.rglob("*"))
              if path.is_file() and path not in came and path.suffix != ".pyc"]
    return {name: text_of(name) for name in [*files, "README.md", ".claude-plugin/marketplace.json"]}


class WhatIsSaidOfTheSystems(unittest.TestCase):
    """The plugin's texts name one and the same systems, and say alike which Python its tools are started with."""

    WHICH_PYTHON = ("**Which Python.** On macOS and Linux try `python3` first, then `python`. On Windows try `python` "
                    "first, then `py -3`. Take the first whose `--version` says 3.9 or later, and use it in place of "
                    "`python` in `PY`. If none does, tell the user that this plugin needs Python 3.9 or later, stop, and "
                    "install nothing yourself.")

    def test_the_three_skills_say_alike_which_python_to_take(self):
        for page in PAGES:
            with self.subTest(page):
                paragraphs = [" ".join(one.split()) for one in text_of(page).split("\n\n")]
                self.assertEqual(1, paragraphs.count(self.WHICH_PYTHON))
                before = paragraphs[paragraphs.index(self.WHICH_PYTHON) - 1]
                self.assertRegex(before, "^``` PY += <python> -E -B .*```$", "it does not follow the block of constants")
                self.assertNotIn("alternative interpreter", text_of(page))
                self.assertNotIn("python -E -B", text_of(page))

    def test_no_skill_gives_a_fix_over_the_whole_claims_folder(self):
        given = []
        for page in PAGES:
            with self.subTest(page):
                self.assertNotIn("fix kb/", text_of(page))
                for behind in re.findall(r"kb_lint\.py fix\b([^`\n]*)", text_of(page)):
                    self.assertRegex(behind, r"^ '<repo-root>/[^' ]*(<topic file>|\.md)'$", "not one topic file")
                    given.append(page)
        self.assertEqual([PAGES[0]], given, "the capture page gives one such call, and it was not found")

    def test_no_text_says_that_python_has_one_name(self):
        for name, text in texts_about_the_plugin().items():
            with self.subTest(name):
                self.assertNotIn("on PATH as", " ".join(text.replace("`", "").split()))

    def test_no_text_asks_for_a_package_to_be_installed(self):
        for name, text in texts_about_the_plugin().items():
            with self.subTest(name):
                self.assertNotIn("requirements.txt", text)
                self.assertNotRegex(text, r"(?i)\bpip3? +install\b")
        wanted = "eeds Python 3.9 or later on PATH."
        for name in (".claude-plugin/marketplace.json", "plugins/aor-kb/.claude-plugin/plugin.json"):
            with self.subTest(name):
                self.assertIn("; n" + wanted + '"', text_of(name))
        for page in PAGES:
            with self.subTest(page):
                line, = [line for line in text_of(page).splitlines() if line.startswith("compatibility: ")]
                self.assertTrue(line.endswith(" N" + wanted + '"'), line)

    def test_the_marketplace_and_the_plugin_end_in_the_same_sentence_about_the_systems(self):
        marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_bytes().decode("utf-8"))
        entry, = [one for one in marketplace["plugins"] if one["name"] == "aor-kb"]
        plugin = json.loads((ROOT / "plugins" / "aor-kb" / ".claude-plugin" / "plugin.json").read_bytes().decode("utf-8"))
        ours, theirs = (re.split(r"(?<=\.) ", one["description"])[-1] for one in (plugin, entry))
        self.assertIn("Windows", ours)
        self.assertEqual(ours, theirs)

    def test_the_three_skills_say_the_same_of_the_systems(self):
        lines = []
        for name in ("aor-kb-capture", "aor-kb-query", "aor-kb-setup"):
            page = (ROOT / "plugins" / "aor-kb" / "skills" / name / "SKILL.md").read_bytes().decode("utf-8")
            lines += [line for line in page.splitlines() if line.startswith("compatibility: ")]
        self.assertEqual(3, len(lines))
        self.assertEqual(1, len(set(lines)), "\n".join(lines))
        self.assertIn("Windows", lines[0])


class Result(unittest.TextTestResult):
    """What unittest keeps of a run and, beside it, the name of every test that was started. exit_status
    counts the tests from these names, so that its answer does not rest on what a Python counts into
    `testsRun`."""

    started = ()

    def startTest(self, test):
        super().startTest(test)
        self.started += (test.id(),)


def exit_status(result, platform):
    """0 only when no test failed, at least one test ran and was not skipped, and every skipped test was
    declared by only_on. So a skip nobody declared fails the run, and so does a run of skips alone, which
    would show nothing. The answer is the same on every system: `platform` changes nothing, and the tests
    ask for each system by name to hold that."""
    skipped = {test.id() for test, _ in result.skipped}
    ran = set(result.started) - skipped
    return 0 if result.wasSuccessful() and ran and skipped <= set(DECLARED) else 1


class Named:
    """Stands in for a test where a result asks only for its name."""

    def __init__(self, name):
        self.name = name

    def id(self):
        return self.name


class TheExitStatus(unittest.TestCase):
    """The run's exit status, asked for each system by name. These tests run on every system."""

    def status(self, platform, passed=(), skipped=(), declared=(), failed=()):
        """What exit_status gives for a made-up run, by the names of its tests: those that passed, those
        that were skipped, those of them that only_on declared, and those that failed."""
        result = Result(io.StringIO(), False, 0)
        for name in (*passed, *skipped, *failed):
            result.startTest(Named(name))
        for name in skipped:
            result.addSkip(Named(name), "made up")
        for name in failed:
            result.failures.append((Named(name), "made up"))
        before = DECLARED[:]
        DECLARED[:] = declared
        try:
            return exit_status(result, platform)
        finally:
            DECLARED[:] = before

    def test_a_run_in_which_every_test_ran_gives_0(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(0, self.status(platform, passed=["one", "two"]))

    def test_a_declared_skip_beside_a_test_that_ran_gives_0(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(0, self.status(platform, passed=["one"], skipped=["two"], declared=["two"]))

    def test_a_skip_that_nobody_declared_gives_1(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(1, self.status(platform, passed=["one"], skipped=["two", "three"], declared=["two"]))

    def test_a_run_of_skips_alone_gives_1(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(1, self.status(platform, skipped=["one", "two"], declared=["one", "two"]))

    def test_a_run_of_no_test_gives_1(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(1, self.status(platform))

    def test_a_failed_test_gives_1(self):
        for platform in SYSTEMS:
            with self.subTest(platform):
                self.assertEqual(1, self.status(platform, passed=["one"], failed=["two"]))

    def test_only_on_refuses_a_system_it_does_not_know(self):
        for systems in ("windows", ("windows", "win32")):
            with self.subTest(systems):
                with self.assertRaisesRegex(ValueError, "windows"):
                    only_on(systems, "made up")

    def test_only_on_declares_the_skip_it_makes_and_makes_none_on_its_own_system(self):
        another = next(name for name in SYSTEMS if name != this_system())

        class MadeUp(unittest.TestCase):
            @only_on(another, "made up")
            def test_elsewhere(self):
                raise AssertionError("a test for another system was run")

            @only_on((another, this_system()), "made up")
            def test_here(self):
                pass

        result = Result(io.StringIO(), False, 0)
        before = DECLARED[:]
        DECLARED[:] = []
        try:
            unittest.defaultTestLoader.loadTestsFromTestCase(MadeUp).run(result)
            declared = DECLARED[:]
        finally:
            DECLARED[:] = before
        elsewhere = MadeUp("test_elsewhere").id()
        self.assertEqual(([], []), (result.failures, result.errors))
        self.assertEqual([elsewhere], declared)
        self.assertEqual([elsewhere], [test.id() for test, _ in result.skipped])
        self.assertEqual(sorted([elsewhere, MadeUp("test_here").id()]), sorted(result.started))


def main():
    global ROOT
    ap = argparse.ArgumentParser(description="test what aor-kb does with --config, the list of work "
                                             "folders, the registry of workspaces, links, its settings folder, "
                                             "the names of files, its texts and the library it brings along")
    ap.add_argument("--root", type=Path, default=ROOT,
                    help="the repository to look in (default: the one this file is in)")
    args, tests = ap.parse_known_args()
    ROOT = args.root.resolve()
    runner = unittest.TextTestRunner(verbosity=2, resultclass=Result)
    result = unittest.main(argv=sys.argv[:1] + tests, testRunner=runner, exit=False).result
    status = exit_status(result, sys.platform)
    skipped = [test.id() for test, _ in result.skipped]
    undeclared = [name for name in skipped if name not in DECLARED]
    if not result.started:
        print("test_safeguards: no test ran", file=sys.stderr)
    elif undeclared:
        print("test_safeguards: skipped, and not declared as a test for another system: %s" % ", ".join(undeclared),
              file=sys.stderr)
    elif status and result.wasSuccessful():
        print("test_safeguards: every test was skipped, so this run shows nothing", file=sys.stderr)
    print("test_safeguards: %d ran, %d skipped as declared for another system, %d skipped and not declared"
          % (len(set(result.started) - set(skipped)), len(skipped) - len(undeclared), len(undeclared)), file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
