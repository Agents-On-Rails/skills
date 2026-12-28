#!/usr/bin/env python3
"""Tests of what aor-comm's tool, md2teams.py, does on each system: Windows, macOS, Linux and any other.

    python -B scripts/tests/aor-comm/test_md2teams.py
    python -B scripts/tests/aor-comm/test_md2teams.py --root <a copy of the repository>

Standard library only, for Python 3.9 and later, no network. Each test builds what it needs in a
temporary folder of its own and removes it again. A test that cannot run on this system is skipped by
name, with its reason. The exit status is other than 0 when a test fails or when no test ran.

HOW A TEST REACHES THE TOOL. Most tests start a child Python that imports md2teams and calls
md2teams.main(arguments, system), where the system is "win32", "cygwin", "darwin", "linux" or
"sunos5". So one machine can show what the tool does on another system. sys.platform is never set.

THE FENCE. Every child begins with the lines of FENCE, before it imports the tool:
  - Python's temporary folder is a folder inside the test's own, so that nothing the tool writes or
    removes lies in the user's real temporary folder;
  - on Windows the two libraries the clipboard is written through are replaced by an object whose every
    attribute raises "the real clipboard was reached";
  - where the tool has a way to copy on macOS, that way raises the same error unless a test hands it a
    program of its own to start in place of the system's.
So no child can read, empty or write a clipboard: it can only fail. A test that wants a copy to go
through puts a function of its own in place of the copying. One test, of a clipboard that cannot be
written, puts two made-up libraries in place of the two on Windows; they call nothing of the system.

THE ONE TEST THAT SETS A CLIPBOARD runs only on macOS and only when this file is started with
--real-clipboard: it starts the tool as a user does, and so replaces whatever was on the clipboard of
the machine it runs on. Without the option it is skipped.
"""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "plugins" / "aor-comm" / "skills" / "aor-format-teams-message"
REAL_CLIPBOARD = False

REACHED = "the real clipboard was reached"

# The lines in front of every child. `given` is what the test hands to its child, read from a file.
FENCE = '''\
import json, os, sys, tempfile

with open(sys.argv[1], encoding="utf-8") as _given:
    given = json.load(_given)
if given["without_windll"]:
    import ctypes
    ctypes.__dict__.pop("WinDLL", None)
tempfile.tempdir = given["tmp"]
sys.path.insert(0, given["skill"])


class _Fenced:
    def __getattr__(self, name):
        raise AssertionError("the real clipboard was reached")


if given["fence_windows"] and sys.platform == "win32":
    import teamsfmt.winclip
    teamsfmt.winclip._user32 = _Fenced()
    teamsfmt.winclip._kernel32 = _Fenced()

if os.path.isfile(os.path.join(given["skill"], "teamsfmt", "macclip.py")):
    import teamsfmt.macclip
    _true_set_clipboard = teamsfmt.macclip.set_clipboard

    def _fenced_set_clipboard(html, text, program=None):
        if program is None:
            raise AssertionError("the real clipboard was reached")
        return _true_set_clipboard(html, text, program=program)

    teamsfmt.macclip.set_clipboard = _fenced_set_clipboard


def tell(what):
    with open(given["told"], "w", encoding="utf-8") as _told:
        json.dump(what, _told)

'''

# The tool's main(), with the system named or, where none is given, with the system it runs on.
CALL_MAIN = '''\
import md2teams
if given["system"]:
    sys.exit(md2teams.main(given["arguments"], given["system"]))
sys.exit(md2teams.main(given["arguments"]))
'''

# The Windows copy with the two clipboard functions replaced on top of the fence: in the module that
# holds them and, where the tool holds those names itself, there too.
COPY_ON_WINDOWS = '''\
import md2teams
import teamsfmt.winclip as winclip
handed = []


def record(payloads):
    handed.append(sorted(payloads))


def made_up_format():
    return 49999


for holder in (winclip, md2teams):
    for name, stand_in in (("set_clipboard", record), ("html_format_id", made_up_format)):
        if holder is winclip or hasattr(holder, name):
            setattr(holder, name, stand_in)
if given["system"]:
    status = md2teams.main(given["arguments"], given["system"])
else:
    status = md2teams.main(given["arguments"])
tell({"status": status, "handed": handed})
'''

# The tool's main() with its question "is this a network path?" replaced by a recorder that says yes.
ASK_A_RECORDER = '''\
import md2teams
asked = []


def record(*arguments):
    asked.append([a if isinstance(a, str) else repr(a) for a in arguments])
    return True


md2teams._refused_as_network = record
status = md2teams.main(given["arguments"])
tell({"status": status, "asked": asked})
'''

# A program started in place of osascript: it writes down what it was handed and keeps a copy of it.
STAND_IN = '''\
import json, os, shutil, sys
here = os.path.dirname(os.path.abspath(__file__))
arguments = sys.argv[1:]
with open(os.path.join(here, "stand_in.json"), "w", encoding="utf-8") as out:
    json.dump({"arguments": arguments, "there": [os.path.isfile(a) for a in arguments]}, out)
if len(arguments) == 3:
    shutil.copyfile(arguments[1], os.path.join(here, "handed.html"))
    shutil.copyfile(arguments[2], os.path.join(here, "handed.txt"))
sys.exit(STATUS)
'''

# Reads the clipboard of a Mac back into two files, in a process of its own.
READ_BACK = '''\
ObjC.import('AppKit');
function run(argv) {
  const pb = $.NSPasteboard.generalPasteboard;
  const wr = (type, path) => {
    const s = pb.stringForType(type);
    if (s.isNil()) return false;
    return s.writeToFileAtomicallyEncodingError(path, true, $.NSUTF8StringEncoding, null);
  };
  const h = wr($.NSPasteboardTypeHTML, argv[0]), t = wr($.NSPasteboardTypeString, argv[1]);
  if (!h || !t) throw new Error('the clipboard could not be read back');
  return 'read back';
}
'''

DRAFT = "**bold** and bl\u00e5b\u00e6r \u2014 \u2192\n"
WITH_A_PICTURE = 'A picture:\n\n<img src="name:shot" alt="a picture">\n'
FRAGMENT = "<p>bl\u00e5b\u00e6r \u2014 \u2192 <strong>bold</strong></p>"
PLAIN = "bl\u00e5b\u00e6r \u2014 \u2192 bold"
FOLDER_NAME = "aor-comm" if os.name == "nt" else "aor-comm-%d" % os.getuid()
THIRD_LINE = ("Open it in a browser, select all, copy, and paste into Teams. That way into Teams has not "
              "been confirmed. The file is deleted when the next message is made.")
NO_FILE_EITHER = (r"NOT COPIED -- this tool cannot copy on this system \(linux\), and the HTML file could not "
                  r"be left in (.+) \(([A-Za-z]+)\)\. Nothing was written\. If this program is confined to "
                  r"one folder, allow it that one too\.")
MAY_BE_EMPTIED = ("The clipboard may have been emptied before the copying failed, so whatever you had copied may "
                  "be gone.")
ON_THIS_MACHINE = ("This seems to be a session over SSH, or a machine without a desktop. The file lies on this "
                   "machine. To get the message with its formatting, run this skill on the machine where Teams is "
                   "open: on Windows and macOS it copies there. A paste into Teams is confirmed from Windows, and "
                   "from macOS 26 in the Teams app.")
FOLDER_REFUSED = ("NOT COPIED -- this tool cannot copy on this system (linux), and no HTML file could be left: %s %s. "
                  "That path must be free, or be a folder of your own, before a file can be left there.")
COPIED_OVER_SSH = ("This seems to be a session over SSH. The clipboard was set on the machine this ran on, and that may "
                   "not be the clipboard you paste from. If Teams is open on another machine, run this skill there: on "
                   "Windows and macOS it copies.")
MAY_BE_CLEARED = ("The clipboard may have been cleared before the write failed, so whatever you had copied may be "
                  "gone.")
NO_SESSION = {"SSH_CONNECTION": "", "DISPLAY": "", "WAYLAND_DISPLAY": ""}
OVER_SSH = dict(NO_SESSION, SSH_CONNECTION="made up")


def document(fragment):
    """The HTML file the tool leaves for a message, byte for byte."""
    return ('<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>Teams message</title></head><body>\n'
            + fragment + "\n</body></html>\n").encode("utf-8")


def png():
    """A picture of one pixel."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))


def text(raw):
    return raw.decode("utf-8", errors="backslashreplace").replace("\r\n", "\n")


def child_environment(more=None):
    """This process's environment for a child: no bytecode is written, because a .pyc holds the path of
    its source and would be left inside the skill's folder; and the shell that started this file does
    not choose the encoding of the child's output."""
    environment = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment.update(more or {})
    return environment


class Done:
    """How a child ended."""

    def __init__(self, status, out, err, told):
        self.status, self.out, self.err, self.told = status, out, err, told

    @property
    def shown(self):
        return "the child ended with %r\n--- standard output\n%s\n--- standard error\n%s\n--- told\n%r" % (
            self.status, self.out, self.err, self.told)


class ToolTest(unittest.TestCase):
    """A folder of the test's own, with the fenced temporary folder and an empty working folder in it."""

    def setUp(self):
        made = TemporaryDirectory(prefix="aor-comm-tests-")
        self.addCleanup(made.cleanup)
        self.base = Path(made.name).resolve()
        self.tmp = self.base / "tmp"
        self.work = self.base / "work"
        self.tmp.mkdir()
        self.work.mkdir()

    def child(self, body, fence_windows=True, without_windll=False, cwd=None, env=None, **given):
        told = self.base / "told.json"
        if told.exists():
            told.unlink()
        given.update(tmp=str(self.tmp), skill=str(SKILL), told=str(told),
                     fence_windows=fence_windows, without_windll=without_windll)
        (self.base / "given.json").write_text(json.dumps(given), encoding="utf-8")
        (self.base / "child.py").write_text(FENCE + body, encoding="utf-8")
        done = subprocess.run([sys.executable, "-B", str(self.base / "child.py"), str(self.base / "given.json")],
                              cwd=str(cwd or self.base), env=child_environment(env),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        heard = json.loads(told.read_text(encoding="utf-8")) if told.exists() else None
        return Done(done.returncode, text(done.stdout), text(done.stderr), heard)

    def main(self, arguments, system=None, **how):
        return self.child(CALL_MAIN, arguments=[str(a) for a in arguments], system=system, **how)

    def draft(self, source, name="draft.md"):
        path = self.base / name
        path.write_bytes(source.encode("utf-8"))
        self.assertTrue(path.is_file(), "the draft was not written")
        return path

    def render(self, draft):
        """What --print prints for the draft, without the line break that print puts after it."""
        done = self.main([draft, "--print"])
        self.assertEqual(done.status, 0, done.shown)
        self.assertTrue(done.out.endswith("\n"), done.shown)
        return done.out[:-1]

    def nothing_was_left(self):
        self.assertEqual(os.listdir(str(self.tmp)), [], "something was written into the temporary folder")

    def in_the_tools_folder(self, path):
        """The file lies in the tool's own folder, and that folder in the test's temporary folder."""
        self.assertEqual(path.parent.parent, self.tmp)
        self.assertEqual(path.parent.name, FOLDER_NAME)
        self.assertRegex(path.name, r"^message-[0-9]+\.html$")

    def the_file_named_after(self, first_line, done):
        """The path on the line after `first_line` of standard error; the line after that is the advice."""
        lines = done.err.split("\n")
        self.assertIn(first_line, lines, done.shown)
        at = lines.index(first_line)
        self.assertTrue(lines[at + 1].startswith("  "), done.shown)
        self.assertEqual(lines[at + 2], THIRD_LINE, done.shown)
        path = Path(lines[at + 1][2:])
        self.in_the_tools_folder(path)
        return path

    def below_a_plain_file(self):
        """A place where no folder can be made."""
        plain = self.base / "plain.txt"
        plain.write_text("a file, not a folder", encoding="utf-8")
        return str(plain / "below")

    def stand_in(self, status):
        path = self.base / "stand_in.py"
        path.write_text(STAND_IN.replace("STATUS", str(status)), encoding="utf-8")
        written = self.base / "stand_in.json"
        if written.exists():
            written.unlink()
        return path


class TheFence(ToolTest):
    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is about the Windows clipboard calls")
    def test_a_fenced_child_cannot_reach_the_windows_clipboard(self):
        # The two look-ups come first and call nothing: a fence built wrong ends the child there.
        done = self.child('''\
import teamsfmt.winclip as winclip
seen = []
for owner, name in ((winclip._user32, "OpenClipboard"), (winclip._kernel32, "GlobalAlloc")):
    try:
        getattr(owner, name)
    except AssertionError as exc:
        seen.append(str(exc))
    else:
        tell({"not fenced": name})
        sys.exit(3)
try:
    winclip.html_format_id()
except AssertionError as exc:
    seen.append(str(exc))
else:
    tell({"not fenced": "html_format_id"})
    sys.exit(4)
tell({"seen": seen})
''')
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told, {"seen": [REACHED, REACHED, REACHED]}, done.shown)


class StartingWithoutTheWindowsLibraries(ToolTest):
    """Off Windows Python has no ctypes.WinDLL. These children take it away on Windows too, so the fence
    cannot load the Windows clipboard file here and leaves that part out; nothing here copies."""

    def without(self, arguments):
        return self.main(arguments, fence_windows=False, without_windll=True)

    def test_capabilities_are_printed_without_them(self):
        done = self.without(["--capabilities"])
        self.assertEqual(done.status, 0, done.shown)
        self.assertIn("verified", done.out, done.shown)

    def test_a_draft_is_printed_without_them(self):
        done = self.without([self.draft("**bold**\n"), "--print"])
        self.assertEqual(done.status, 0, done.shown)
        self.assertIn("<strong>bold</strong>", done.out, done.shown)

    def test_a_draft_is_refused_without_them(self):
        done = self.without([self.draft("#### Four\n"), "--print"])
        self.assertEqual(done.status, 1, done.shown)
        self.assertIn("REFUSED", done.err, done.shown)
        self.assertIn("h4", done.err, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)

    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is the Windows way of copying")
    def test_the_windows_copy_still_hands_over_two_formats(self):
        done = self.child(COPY_ON_WINDOWS, arguments=[str(self.draft(DRAFT))], system=None)
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told, {"status": 0, "handed": [[13, 49999]]}, done.shown)
        self.assertTrue(any(line.startswith("Copied. Paste into Teams with Ctrl+V.") for line in done.out.split("\n")),
                        done.shown)


class TheHtmlFile(ToolTest):
    def test_the_file_lies_in_a_folder_of_the_tools_own_and_holds_the_message(self):
        done = self.child('''\
import teamsfmt.htmlfile as htmlfile
path = htmlfile.leave(given["fragment"])
tell({"path": str(path), "folder": str(htmlfile.folder())})
''', fragment=FRAGMENT)
        self.assertEqual(done.status, 0, done.shown)
        path = Path(done.told["path"])
        self.in_the_tools_folder(path)
        self.assertEqual(Path(done.told["folder"]), path.parent)
        self.assertEqual(path.read_bytes(), document(FRAGMENT))

    def test_the_next_message_removes_the_last_and_nothing_else(self):
        done = self.child('''\
import teamsfmt.htmlfile as htmlfile
first = htmlfile.leave("<p>first</p>")
other = os.path.join(str(htmlfile.folder()), "other.html")
with open(other, "w", encoding="utf-8") as out:
    out.write("not the tool's")
second = htmlfile.leave("<p>second</p>")
tell({"first": str(first), "second": str(second), "other": other})
''')
        self.assertEqual(done.status, 0, done.shown)
        second = Path(done.told["second"])
        self.in_the_tools_folder(second)
        self.assertEqual(sorted(p.name for p in second.parent.glob("message-*.html")), [second.name])
        self.assertEqual(second.read_bytes(), document("<p>second</p>"))
        self.assertNotEqual(Path(done.told["first"]).name, second.name, "each message gets a new name")
        self.assertTrue(Path(done.told["other"]).is_file(), "a file that is not the tool's was removed")

    @unittest.skipIf(sys.platform == "win32", "macOS and Linux only: access modes mean nothing here on Windows")
    def test_the_folder_and_the_file_are_for_their_owner_only(self):
        done = self.child('''\
import stat
import teamsfmt.htmlfile as htmlfile
path = str(htmlfile.leave("<p>private</p>"))
tell({"path": path, "folder": stat.S_IMODE(os.lstat(os.path.dirname(path)).st_mode),
      "file": stat.S_IMODE(os.lstat(path).st_mode)})
''')
        self.assertEqual(done.status, 0, done.shown)
        self.in_the_tools_folder(Path(done.told["path"]))
        self.assertEqual((done.told["folder"], done.told["file"]), (0o700, 0o600), done.shown)

    @unittest.skipIf(sys.platform == "win32", "macOS and Linux only: the test makes a symbolic link")
    def test_a_link_in_the_folders_place_is_refused(self):
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        done = self.child('''\
import teamsfmt.htmlfile as htmlfile
os.symlink(given["elsewhere"], str(htmlfile.folder()))
try:
    htmlfile.leave("<p>through a link</p>")
except htmlfile.HtmlFileError:
    tell({"raised": True})
else:
    tell({"raised": False})
''', elsewhere=str(elsewhere))
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told, {"raised": True}, done.shown)
        self.assertEqual(os.listdir(str(elsewhere)), [], "a file was written through the link")

    def test_a_folder_that_cannot_be_used_raises_the_modules_own_error(self):
        below = self.below_a_plain_file()
        for case in ("a plain file stands in the folder's place", "the folder cannot be made"):
            with self.subTest(case):
                done = self.child('''\
import teamsfmt.htmlfile as htmlfile
if given["case"] == "the folder cannot be made":
    kind = type(htmlfile.folder())
    htmlfile.folder = lambda: kind(given["below"])
else:
    with open(str(htmlfile.folder()), "w", encoding="utf-8") as out:
        out.write("in the way")
try:
    htmlfile.leave("<p>nowhere</p>")
except htmlfile.HtmlFileError as exc:
    tell({"raised": "the module's own", "says": str(exc)})
except OSError as exc:
    tell({"raised": type(exc).__name__})
else:
    tell({"raised": None})
''', case=case, below=below)
                self.assertEqual(done.status, 0, done.shown)
                self.assertEqual(done.told["raised"], "the module's own", done.shown)
                if case == "the folder cannot be made":
                    self.assertIn(below, done.told["says"], "the error does not name the folder")
                    self.assertNotIn("\n", done.told["says"], "the error is more than one line")


class WhereNothingIsCopied(ToolTest):
    # The tool's main() on Linux, with something in the folder's place that the tool refuses to use.
    REFUSED_FOLDER = '''\
import md2teams
import teamsfmt.htmlfile as htmlfile
where = str(htmlfile.folder())
if os.path.islink(where):
    os.unlink(where)
if given["case"] == "a plain file":
    with open(where, "w", encoding="utf-8") as out:
        out.write("in the way")
elif given["case"] == "a link":
    os.symlink(given["elsewhere"], where)
else:
    os.mkdir(where, 0o700)
    htmlfile.folder = lambda: where
    mine = os.getuid()
    os.getuid = lambda: mine + 1
tell({"where": where})
sys.exit(md2teams.main(given["arguments"], "linux"))
'''

    def the_folder_is_refused(self, case, reason, elsewhere=None):
        done = self.child(self.REFUSED_FOLDER, arguments=[str(self.draft(DRAFT))], case=case, elsewhere=elsewhere)
        self.assertEqual(done.status, 4, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        self.assertEqual(done.err.split("\n").count(FOLDER_REFUSED % (done.told["where"], reason)), 1, done.shown)
        self.assertNotIn("allow it that one too", done.err, done.shown)

    def the_file_way(self, system):
        draft = self.draft(DRAFT)
        done = self.main([draft], system)
        self.assertEqual(done.status, 4, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        path = self.the_file_named_after(
            "NOT COPIED -- this tool cannot copy on this system (%s). The message was left as an HTML file "
            "instead:" % system, done)
        self.assertEqual(path.read_bytes(), document(self.render(draft)))

    def test_linux_gets_the_file_and_status_4(self):
        self.the_file_way("linux")

    def test_an_unknown_system_gets_the_file_and_status_4(self):
        self.the_file_way("sunos5")

    def test_a_refused_draft_is_refused_first_and_leaves_no_file(self):
        done = self.main([self.draft("#### Four\n")], "linux")
        self.assertEqual(done.status, 1, done.shown)
        self.assertIn("REFUSED", done.err, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        self.nothing_was_left()

    def test_print_and_capabilities_leave_no_file(self):
        printed = self.main([self.draft(DRAFT), "--print"], "linux")
        self.assertEqual(printed.status, 0, printed.shown)
        self.assertIn("<strong>bold</strong>", printed.out, printed.shown)
        capabilities = self.main(["--capabilities"], "linux")
        self.assertEqual(capabilities.status, 0, capabilities.shown)
        self.nothing_was_left()

    def test_status_4_and_no_traceback_where_no_file_can_be_left(self):
        below = self.below_a_plain_file()
        done = self.child('''\
import md2teams
import teamsfmt.htmlfile as htmlfile
kind = type(htmlfile.folder())
htmlfile.folder = lambda: kind(given["below"])
sys.exit(md2teams.main(given["arguments"], "linux"))
''', arguments=[str(self.draft(DRAFT))], below=below)
        self.assertEqual(done.status, 4, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        said = [re.fullmatch(NO_FILE_EITHER, line) for line in done.err.split("\n")]
        said = [match for match in said if match]
        self.assertEqual(len(said), 1, done.shown)
        self.assertEqual(said[0].group(1), below, done.shown)
        self.nothing_was_left()

    def test_a_file_in_the_folders_place_is_named_as_the_reason(self):
        self.the_folder_is_refused("a plain file", "is a link or is not a folder; no file is left through it")

    @unittest.skipIf(sys.platform == "win32",
                     "macOS and Linux only: the test makes a symbolic link and asks who owns a folder")
    def test_a_link_or_another_users_folder_is_named_as_the_reason(self):
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        with self.subTest("a link"):
            self.the_folder_is_refused("a link", "is a link or is not a folder; no file is left through it",
                                       elsewhere=str(elsewhere))
            self.assertEqual(os.listdir(str(elsewhere)), [], "a file was written through the link")
        with self.subTest("another user's"):
            self.the_folder_is_refused("another user's", "belongs to another user; no file is left in it")

    def test_over_ssh_and_without_a_desktop_the_tool_says_where_the_file_lies(self):
        draft = self.draft(DRAFT)
        for system, more in (("linux", {}), ("sunos5", {}),
                             ("linux", {"DISPLAY": ":0", "SSH_CONNECTION": "made up"})):
            with self.subTest(system=system, more=more):
                done = self.main([draft], system, env=dict(NO_SESSION, **more))
                self.assertEqual(done.status, 4, done.shown)
                self.assertEqual(done.err.split("\n").count(ON_THIS_MACHINE), 1, done.shown)

    def test_in_a_desktop_session_the_tool_says_nothing_about_another_machine(self):
        draft = self.draft(DRAFT)
        for system, more in (("linux", {"DISPLAY": ":0"}), ("linux", {"WAYLAND_DISPLAY": "wayland-0"}),
                             ("cygwin", {})):
            with self.subTest(system=system, more=more):
                done = self.main([draft], system, env=dict(NO_SESSION, **more))
                self.assertEqual(done.status, 4, done.shown)
                self.assertNotIn(ON_THIS_MACHINE, done.err, done.shown)

    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is the Windows way of copying")
    def test_windows_named_as_the_system_still_copies(self):
        done = self.child(COPY_ON_WINDOWS, arguments=[str(self.draft(DRAFT))], system="win32")
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told, {"status": 0, "handed": [[13, 49999]]}, done.shown)
        self.assertTrue(any(line.startswith("Copied. Paste into Teams with Ctrl+V.") for line in done.out.split("\n")),
                        done.shown)
        self.nothing_was_left()


class CopyingOnMacOS(ToolTest):
    HAND_OVER = '''\
import teamsfmt.macclip as macclip
if given["below"]:
    tempfile.tempdir = given["below"]
try:
    macclip.set_clipboard(given["html"], given["text"], program=[sys.executable, "-B", given["stand_in"]])
except macclip.MacClipboardError:
    raised = "the module's own"
except OSError as exc:
    raised = type(exc).__name__
else:
    raised = None
tell({"raised": raised, "left": os.listdir(given["tmp"])})
'''

    def test_the_message_is_handed_over_in_two_files_that_are_removed_again(self):
        stand_in = self.stand_in(0)
        # First without a program of the test's own: the fence must stop that call before it writes.
        done = self.child('''\
import teamsfmt.macclip as macclip
try:
    macclip.set_clipboard(given["html"], given["text"])
except AssertionError as exc:
    fenced = str(exc)
else:
    fenced = None
written = os.listdir(given["tmp"])
macclip.set_clipboard(given["html"], given["text"], program=[sys.executable, "-B", given["stand_in"]])
tell({"fenced": fenced, "written by the fenced call": written, "left": os.listdir(given["tmp"])})
''', html=FRAGMENT, text=PLAIN, stand_in=str(stand_in))
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told["fenced"], REACHED, done.shown)
        self.assertEqual(done.told["written by the fenced call"], [], done.shown)
        handed = json.loads((self.base / "stand_in.json").read_text(encoding="utf-8"))
        self.assertEqual(handed["there"], [True, True, True], handed)
        script, html, plain = handed["arguments"]
        self.assertTrue(os.path.samefile(script, str(SKILL / "teamsfmt" / "setclip.js")), script)
        self.assertEqual(Path(html).parent.parent, self.tmp)
        self.assertEqual(Path(html).parent, Path(plain).parent)
        self.assertEqual((Path(html).name, Path(plain).name), ("message.html", "message.txt"))
        self.assertEqual((self.base / "handed.html").read_bytes(), ("<meta charset='utf-8'>" + FRAGMENT).encode("utf-8"))
        self.assertEqual((self.base / "handed.txt").read_bytes(), PLAIN.encode("utf-8"))
        self.assertFalse(os.path.exists(html) or os.path.exists(plain) or os.path.exists(os.path.dirname(html)),
                         "the two files or their folder are still there")
        self.assertEqual(done.told["left"], [], done.shown)

    def test_a_failed_hand_over_raises_and_leaves_nothing_behind(self):
        with self.subTest("the program ends with 1"):
            stand_in = self.stand_in(1)
            done = self.child(self.HAND_OVER, html=FRAGMENT, text=PLAIN, stand_in=str(stand_in), below=None)
            self.assertEqual(done.status, 0, done.shown)
            self.assertEqual(done.told, {"raised": "the module's own", "left": []}, done.shown)
            self.assertTrue((self.base / "stand_in.json").is_file(), "the program was never started")
        with self.subTest("the folder for the two files cannot be made"):
            stand_in = self.stand_in(0)
            done = self.child(self.HAND_OVER, html=FRAGMENT, text=PLAIN, stand_in=str(stand_in),
                              below=self.below_a_plain_file())
            self.assertEqual(done.status, 0, done.shown)
            self.assertEqual(done.told, {"raised": "the module's own", "left": []}, done.shown)
            self.assertFalse((self.base / "stand_in.json").exists(), "the program was started all the same")

    def test_macos_copies_and_removes_an_earlier_html_file(self):
        draft = self.draft(DRAFT)
        done = self.child('''\
import md2teams
import teamsfmt.macclip as macclip
import teamsfmt.htmlfile as htmlfile
from teamsfmt.plaintext import plain_text_fallback
handed = []


def record(html, text, program=None):
    handed.append([html, text])


macclip.set_clipboard = record
folder = str(htmlfile.folder())
os.mkdir(folder, 0o700)
with open(os.path.join(folder, "message-1.html"), "w", encoding="utf-8") as out:
    out.write("an earlier message")
status = md2teams.main(given["arguments"], "darwin")
tell({"status": status, "handed": handed, "left": os.listdir(folder),
      "plain": [plain_text_fallback(html) for html, text in handed]})
''', arguments=[str(draft)])
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told["status"], 0, done.shown)
        self.assertTrue(any(re.fullmatch(r"Copied\. Paste into Teams with Cmd\+V\. \([0-9]+ chars HTML\)", line)
                            for line in done.out.split("\n")), done.shown)
        self.assertEqual(done.told["left"], [], "an HTML file is there after a copy that went through")
        self.assertEqual(done.told["handed"], [[self.render(draft), done.told["plain"][0]]], done.shown)
        self.assertIn("<strong>bold</strong>", done.told["handed"][0][0])

    def test_a_failed_copy_on_macos_leaves_the_html_file(self):
        draft = self.draft(DRAFT)
        done = self.child('''\
import md2teams
import teamsfmt.macclip as macclip


def fail(html, text, program=None):
    raise macclip.MacClipboardError("made up")


macclip.set_clipboard = fail
sys.exit(md2teams.main(given["arguments"], "darwin"))
''', arguments=[str(draft)])
        self.assertEqual(done.status, 4, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        first = [line for line in done.err.split("\n")
                 if line.startswith("NOT COPIED -- the clipboard could not be set through osascript (")
                 and line.endswith("). The message was left as an HTML file instead:")]
        self.assertEqual(len(first), 1, done.shown)
        path = self.the_file_named_after(first[0], done)
        self.assertEqual(path.read_bytes(), document(self.render(draft)))

    @unittest.skipUnless(sys.platform == "darwin", "macOS only: it sets the clipboard through osascript and reads it back")
    def test_the_real_clipboard_of_a_mac_holds_the_message(self):
        if not REAL_CLIPBOARD:
            self.skipTest("only with --real-clipboard: it replaces the clipboard of the machine it runs on")
        draft = self.draft(DRAFT)
        render = self.render(draft)
        plain = self.child('''\
from teamsfmt.plaintext import plain_text_fallback
tell(plain_text_fallback(given["html"]))
''', html=render).told
        # The tool as a user starts it. This start is not fenced, so what it writes is sent to the
        # test's own folder through TMPDIR.
        tool = subprocess.run([sys.executable, "-B", str(SKILL / "md2teams.py"), str(draft)], cwd=str(self.base),
                              env=child_environment({"TMPDIR": str(self.tmp)}),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        shown = "the tool ended with %r\n%s\n%s" % (tool.returncode, text(tool.stdout), text(tool.stderr))
        self.assertEqual(tool.returncode, 0, shown)
        self.assertIn("Cmd+V", text(tool.stdout), shown)
        reader = self.base / "getclip.js"
        reader.write_text(READ_BACK, encoding="utf-8")
        back = subprocess.run(["osascript", "-l", "JavaScript", str(reader),
                               str(self.base / "back.html"), str(self.base / "back.txt")],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        self.assertEqual(back.returncode, 0, text(back.stdout) + text(back.stderr))
        self.assertEqual((self.base / "back.html").read_bytes(), ("<meta charset='utf-8'>" + render).encode("utf-8"))
        self.assertEqual((self.base / "back.txt").read_bytes(), plain.encode("utf-8"))


class AFailedCopyOnMacOSSaysWhy(ToolTest):
    """Most tests here start, in place of osascript, a program that writes to standard error and ends
    with 3; one starts a program that does not end in time, and one names a program that is not there.
    No clipboard is near: every start hands over a program of the test's own, and the fence stops a
    start without one."""

    SENTENCE = "a made-up reason, with bl\u00e5b\u00e6r in it"
    FIRST_LINE = ("NOT COPIED -- the clipboard could not be set through osascript (MacClipboardError). "
                  "The message was left as an HTML file instead:")

    # A program started in place of osascript: it writes WROTE to standard error and ends with 3.
    SAYS_WHY = '''\
import sys
sys.stderr.buffer.write(WROTE)
sys.stderr.buffer.flush()
sys.exit(3)
'''

    HAND_OVER = '''\
import teamsfmt.macclip as macclip
try:
    macclip.set_clipboard(given["html"], given["text"], program=[sys.executable, "-B", given["stand_in"]])
except macclip.MacClipboardError as exc:
    tell({"raised": True, "status": getattr(exc, "status", None), "wrote": getattr(exc, "wrote", None)})
else:
    tell({"raised": False})
'''

    # The tool's main() on macOS, with the copying handed on to the true one with the program above.
    COPY = '''\
import md2teams
import teamsfmt.macclip as macclip
hand_on = macclip.set_clipboard


def with_a_stand_in(html, text, program=None):
    return hand_on(html, text, program=[sys.executable, "-B", given["stand_in"]])


macclip.set_clipboard = with_a_stand_in
sys.exit(md2teams.main(given["arguments"], "darwin"))
'''

    # The same with a program and a time limit that the test names.
    COPY_WITH = '''\
import md2teams
import teamsfmt.macclip as macclip
hand_on = macclip.set_clipboard
macclip._SECONDS = given["seconds"]


def with_a_program(html, text, program=None):
    return hand_on(html, text, program=given["program"])


macclip.set_clipboard = with_a_program
sys.exit(md2teams.main(given["arguments"], "darwin"))
'''

    def says_why(self, wrote):
        path = self.base / "says_why.py"
        path.write_text(self.SAYS_WHY.replace("WROTE", repr(wrote)), encoding="utf-8")
        return str(path)

    def raised(self, wrote):
        """What the error holds when the program wrote these bytes to standard error."""
        done = self.child(self.HAND_OVER, html=FRAGMENT, text=PLAIN, stand_in=self.says_why(wrote))
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told["raised"], True, done.shown)
        return done.told

    def after_the_lines_that_stand(self, wrote):
        """Standard error after the three lines of a failed copy, which are there as they were."""
        draft = self.draft(DRAFT)
        done = self.child(self.COPY, arguments=[str(draft)], stand_in=self.says_why(wrote))
        self.assertEqual(done.status, 4, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        lines = done.err.split("\n")
        self.assertEqual(lines.count(self.FIRST_LINE), 1, done.shown)
        path = self.the_file_named_after(self.FIRST_LINE, done)
        self.assertEqual(path.read_bytes(), document(self.render(draft)))
        return "\n".join(lines[lines.index(self.FIRST_LINE) + 3:])

    def test_the_error_of_a_failed_hand_over_carries_the_status_and_what_the_program_wrote(self):
        told = self.raised(self.SENTENCE.encode("utf-8"))
        self.assertEqual((told["status"], told["wrote"]), (3, self.SENTENCE))

    def test_a_failed_copy_on_macos_shows_the_status_and_what_the_program_wrote(self):
        after = self.after_the_lines_that_stand(self.SENTENCE.encode("utf-8"))
        self.assertIn("status 3", after)
        self.assertIn(self.SENTENCE, after)

    def test_a_program_that_wrote_nothing_is_said_to_have_written_nothing(self):
        after = self.after_the_lines_that_stand(b" \n")
        self.assertIn("status 3", after)
        self.assertIn("wrote nothing", after)

    def test_a_failed_copy_on_macos_says_that_the_clipboard_may_be_empty(self):
        after = self.after_the_lines_that_stand(self.SENTENCE.encode("utf-8"))
        self.assertEqual(after.split("\n").count(MAY_BE_EMPTIED), 1, after)

    def test_a_copy_that_does_not_end_says_so_too(self):
        sleeps = self.base / "sleeps.py"
        sleeps.write_text("import time\ntime.sleep(20)\n", encoding="utf-8")
        done = self.child(self.COPY_WITH, arguments=[str(self.draft(DRAFT))], seconds=1,
                          program=[sys.executable, "-B", str(sleeps)])
        self.assertEqual(done.status, 4, done.shown)
        self.assertIn("(TimeoutExpired)", done.err, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        self.assertEqual(done.err.split("\n").count(MAY_BE_EMPTIED), 1, done.shown)

    def test_a_program_that_never_started_emptied_nothing(self):
        done = self.child(self.COPY_WITH, arguments=[str(self.draft(DRAFT))], seconds=60,
                          program=[str(self.base / "not-there")], env=NO_SESSION)
        self.assertEqual(done.status, 4, done.shown)
        self.assertIn("(FileNotFoundError)", done.err, done.shown)
        self.assertNotIn(MAY_BE_EMPTIED, done.err, done.shown)
        self.assertNotIn(ON_THIS_MACHINE, done.err, done.shown)

    def test_what_the_program_wrote_is_made_safe_to_print(self):
        cases = (
            ("nothing", b"", ""),
            ("bytes that are not UTF-8", b"caf\xe9 \xff", "caf\ufffd \ufffd"),
            ("white space at both ends", b"\n  a reason \r\n\t", "a reason"),
            ("control characters, of which a tab and a line feed stay",
             b"a\x1b[2Jb\rc\x00d\x7fe" + "\u009b".encode("utf-8") + b"f\tg\nh",
             "a\ufffd[2Jb\ufffdc\ufffdd\ufffde\ufffdf\tg\nh"),
            ("2,000 characters, which is not too long", b"z" * 2000, "z" * 2000),
        )
        for case, wrote, safe in cases:
            with self.subTest(case):
                self.assertEqual(self.raised(wrote)["wrote"], safe)
        with self.subTest("more than 2,000 characters are cut, with a mark"):
            wrote = self.raised(b"z" * 2500)["wrote"]
            self.assertIsInstance(wrote, str)
            self.assertEqual(wrote[:2000], "z" * 2000)
            self.assertTrue(wrote[2000:], "nothing marks the cut")
            self.assertNotIn("z", wrote[2000:], "more than 2,000 characters were kept")


class ACopyOverSSH(ToolTest):
    """A copy that succeeds sets the clipboard of the machine the tool runs on. Over SSH that may not be
    the one the user pastes from, and the tool says so. No session over SSH is near: only the variable
    that an SSH server sets is given to the child, with a made-up value."""

    def copied(self, system, env):
        """The tool's output after a copy that went through: on Windows into a function of the test's
        own, on macOS through a program of the test's own that ends with 0."""
        draft = str(self.draft(DRAFT))
        if system == "win32":
            done = self.child(COPY_ON_WINDOWS, arguments=[draft], system=system, env=env)
            self.assertEqual(done.told, {"status": 0, "handed": [[13, 49999]]}, done.shown)
        else:
            done = self.child(AFailedCopyOnMacOSSaysWhy.COPY, arguments=[draft], stand_in=str(self.stand_in(0)), env=env)
            self.assertTrue((self.base / "stand_in.json").is_file(), "the program was never started")
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(sum(line.startswith("Copied. ") for line in done.out.split("\n")), 1, done.shown)
        return done

    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is the Windows way of copying")
    def test_a_copy_on_windows_over_ssh_says_which_clipboard_was_set(self):
        done = self.copied("win32", OVER_SSH)
        self.assertEqual(done.err.split("\n").count(COPIED_OVER_SSH), 1, done.shown)

    def test_a_copy_on_macos_over_ssh_says_which_clipboard_was_set(self):
        done = self.copied("darwin", OVER_SSH)
        self.assertEqual(done.err.split("\n").count(COPIED_OVER_SSH), 1, done.shown)

    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is the Windows way of copying")
    def test_a_copy_on_windows_without_ssh_says_nothing_about_another_machine(self):
        done = self.copied("win32", NO_SESSION)
        self.assertNotIn("over SSH", done.out + done.err, done.shown)

    def test_a_copy_on_macos_without_ssh_says_nothing_about_another_machine(self):
        done = self.copied("darwin", NO_SESSION)
        self.assertNotIn("over SSH", done.out + done.err, done.shown)

    def test_a_failed_copy_on_macos_over_ssh_says_where_the_file_lies(self):
        done = self.child(AFailedCopyOnMacOSSaysWhy.COPY, arguments=[str(self.draft(DRAFT))],
                          stand_in=str(self.stand_in(1)), env=OVER_SSH)
        self.assertEqual(done.status, 4, done.shown)
        self.assertEqual(done.err.split("\n").count(ON_THIS_MACHINE), 1, done.shown)
        self.assertNotIn(COPIED_OVER_SSH, done.err, done.shown)


class AFailedCopyOnWindows(ToolTest):
    # The Windows copy with two made-up libraries in place of the fence's. One call of them fails, and
    # nothing of the system is called.
    LIBRARIES = '''\
import md2teams
import teamsfmt.winclip as winclip
called = []


def call(name, gives):
    def made_up(*arguments):
        called.append(name)
        return 0 if name == given["fails"] else gives
    return made_up


class MadeUp:
    def __init__(self, **calls):
        for name, gives in calls.items():
            setattr(self, name, call(name, gives))


winclip._user32 = MadeUp(RegisterClipboardFormatW=49999, OpenClipboard=1, EmptyClipboard=1, CloseClipboard=1)
winclip._kernel32 = MadeUp(GlobalAlloc=1)
status = md2teams.main(given["arguments"], "win32")
tell({"status": status, "emptied": "EmptyClipboard" in called})
'''

    @unittest.skipUnless(sys.platform == "win32", "Windows only: it is the Windows way of copying")
    def test_a_clipboard_that_cannot_be_written_may_have_been_cleared(self):
        draft = str(self.draft(DRAFT))
        for fails, emptied in (("RegisterClipboardFormatW", False), ("OpenClipboard", False), ("GlobalAlloc", True)):
            with self.subTest(fails):
                done = self.child(self.LIBRARIES, arguments=[draft], fails=fails)
                self.assertEqual(done.status, 0, done.shown)
                self.assertEqual(done.told, {"status": 1, "emptied": emptied}, done.shown)
                self.assertIn("could not write the clipboard (ClipboardError). " + MAY_BE_CLEARED, done.err, done.shown)


class ANetworkPath(ToolTest):
    """No test here hands a path that begins with two slashes or two backslashes to anything that opens
    a file on Windows: there, opening one is a call to another machine. The two functions asked below
    open nothing."""

    SIX = ["\\\\host\\share\\x.png", "//host/share/x.png", "\\\\?\\UNC\\host\\share\\x.png",
           "\\\\?\\C:\\x.png", "C:\\work\\x.png", "x.png"]

    def asked(self, pairs):
        done = self.child('''\
import md2teams
tell([md2teams._refused_as_network(path, system) for path, system in given["asked"]])
''', asked=pairs)
        self.assertEqual(done.status, 0, done.shown)
        return done.told

    def test_two_slashes_are_local_off_windows(self):
        self.assertEqual(self.asked([["//host/x/y.png", "linux"], ["//host/x/y.png", "darwin"]]), [False, False])

    def test_windows_refuses_a_network_path_and_keeps_a_local_one(self):
        self.assertEqual(self.asked([[path, "win32"] for path in self.SIX]), [True, True, True, False, False, False])

    def test_a_network_path_is_refused_under_cygwins_and_msyss_python(self):
        self.assertEqual(self.asked([[path, system] for system in ("cygwin", "msys") for path in self.SIX]),
                         [True, True, True, False, False, False] * 2)

    def test_the_windows_test_itself_says_the_same(self):
        done = self.child('''\
import pathlib
import md2teams
tell([md2teams._is_unc(pathlib.PureWindowsPath(path)) for path in given["asked"]])
''', asked=self.SIX)
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told, [True, True, True, False, False, False])

    def test_the_tool_asks_with_the_system_before_it_opens_the_file(self):
        # The working folder is empty: a tool that read the file first would answer "could not be read".
        done = self.child(ASK_A_RECORDER, cwd=self.work,
                          arguments=["--print", "--image", "shot=x.png", str(self.draft(WITH_A_PICTURE))])
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told["status"], 1, done.shown)
        self.assertIn("network location", done.err, done.shown)
        self.assertNotIn("could not be read", done.err, done.shown)
        self.assertEqual(done.told["asked"], [["x.png", sys.platform]], done.shown)

    @unittest.skipIf(sys.platform == "win32", "macOS and Linux only: on Windows such a path names another machine")
    def test_a_local_path_with_two_slashes_binds_off_windows(self):
        picture = self.base / "x.png"
        picture.write_bytes(png())
        written = "/" + str(picture)
        self.assertTrue(written.startswith("//") and not written.startswith("///"), written)
        done = self.main(["--print", "--image", "shot=" + written, self.draft(WITH_A_PICTURE)])
        self.assertEqual(done.status, 0, done.shown)
        self.assertIn("data:image/png;base64,", done.out, done.shown)


class ATildeInAPicturesPath(ToolTest):
    """The child gets a home folder of the test's own, and an empty working folder."""

    def setUp(self):
        super().setUp()
        self.home = self.base / "home"
        self.home.mkdir()
        (self.home / "x.png").write_bytes(png())
        self.how = {"cwd": self.work, "env": {"HOME": str(self.home), "USERPROFILE": str(self.home)}}

    def test_a_tilde_names_the_home_folder(self):
        draft = self.draft(WITH_A_PICTURE)
        for form in ["~/x.png"] + (["~\\x.png"] if sys.platform == "win32" else []):
            with self.subTest(form):
                done = self.main(["--print", "--image", "shot=" + form, draft], **self.how)
                self.assertEqual(done.status, 0, done.shown)
                self.assertIn("data:image/png;base64,", done.out, done.shown)

    def test_the_expanded_path_is_what_the_network_test_is_asked(self):
        done = self.child(ASK_A_RECORDER, arguments=["--print", "--image", "shot=~/x.png", str(self.draft(WITH_A_PICTURE))],
                          **self.how)
        self.assertEqual(done.status, 0, done.shown)
        self.assertEqual(done.told["status"], 1, done.shown)
        self.assertEqual(len(done.told["asked"]), 1, done.shown)
        asked = done.told["asked"][0][0]
        self.assertNotEqual(asked, "~/x.png", done.shown)
        self.assertEqual(os.path.normcase(os.path.normpath(asked)),
                         os.path.normcase(os.path.normpath(str(self.home / "x.png"))), done.shown)

    def test_a_full_path_binds(self):
        done = self.main(["--print", "--image", "shot=" + str(self.home / "x.png"), self.draft(WITH_A_PICTURE)], **self.how)
        self.assertEqual(done.status, 0, done.shown)
        self.assertIn("data:image/png;base64,", done.out, done.shown)

    def test_another_users_tilde_is_left_as_written(self):
        done = self.main(["--print", "--image", "shot=~nobody/x.png", self.draft(WITH_A_PICTURE)], **self.how)
        self.assertEqual(done.status, 1, done.shown)
        self.assertIn("~nobody", done.err, done.shown)
        self.assertIn("could not be read", done.err, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)


class TheKeyAndTheExamplePaths(ToolTest):
    def test_capabilities_show_an_example_path_of_the_system(self):
        linux = self.main(["--capabilities"], "linux")
        self.assertEqual(linux.status, 0, linux.shown)
        self.assertIn("/path/to/shot.png", linux.out, linux.shown)
        self.assertNotIn("C:\\", linux.out, linux.shown)
        windows = self.main(["--capabilities"], "win32")
        self.assertEqual(windows.status, 0, windows.shown)
        self.assertIn("C:\\work\\shot.png", windows.out, windows.shown)

    def test_capabilities_say_on_which_system_a_network_path_is_refused(self):
        refused, windows_only = "refused before it is opened", "Network paths (UNC) are refused on Windows only"
        for system, says, not_said in (("linux", windows_only, refused), ("darwin", windows_only, refused),
                                       ("win32", refused, windows_only), ("cygwin", refused, windows_only)):
            with self.subTest(system):
                done = self.main(["--capabilities"], system)
                self.assertEqual(done.status, 0, done.shown)
                self.assertIn(says, done.out, done.shown)
                self.assertNotIn(not_said, done.out, done.shown)

    def test_a_malformed_binding_shows_an_example_path_of_the_system(self):
        done = self.main(["--print", "--image", "nonsense", self.draft(DRAFT)], "linux")
        self.assertEqual(done.status, 1, done.shown)
        self.assertNotIn("Traceback", done.err, done.shown)
        self.assertIn("/path/to/shot.png", done.err, done.shown)
        self.assertNotIn("C:\\", done.err, done.shown)

    def test_the_two_refusals_of_an_img_show_a_neutral_example(self):
        refusals = (('<img src="name:a.b" alt="a picture">\n', "does not name an image"),
                    ('<img src="x.png" alt="a picture">\n', "must be a data: URI or a name: reference"))
        for source, refusal in refusals:
            with self.subTest(refusal):
                done = self.main([self.draft(source), "--print"])
                self.assertEqual(done.status, 1, done.shown)
                self.assertIn(refusal, done.err, done.shown)
                self.assertIn("shot=PATH", done.err, done.shown)
                self.assertNotIn("C:", done.err, done.shown)

    @unittest.skipUnless(sys.platform == "win32", "Windows only: with no system named, the example is this system's")
    def test_capabilities_on_windows_show_a_windows_path(self):
        done = self.main(["--capabilities"])
        self.assertEqual(done.status, 0, done.shown)
        self.assertIn("C:\\work\\shot.png", done.out, done.shown)


def main():
    global ROOT, SKILL, REAL_CLIPBOARD
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="the tests of what aor-comm's tool does on each system")
    ap.add_argument("--root", type=Path, default=ROOT,
                    help="the repository to test (default: the one this file is in)")
    ap.add_argument("--real-clipboard", action="store_true",
                    help="macOS only: also run the one test that REPLACES THE CLIPBOARD of this machine")
    args = ap.parse_args()
    if args.real_clipboard and sys.platform == "win32":
        print("test_md2teams: --real-clipboard is for macOS. On Windows no test may touch the clipboard; "
              "nothing was run.")
        return 2
    ROOT = args.root.resolve()
    SKILL = ROOT / "plugins" / "aor-comm" / "skills" / "aor-format-teams-message"
    REAL_CLIPBOARD = args.real_clipboard
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    if result.testsRun - len(result.skipped) < 1:
        print("test_md2teams: no test ran")
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
