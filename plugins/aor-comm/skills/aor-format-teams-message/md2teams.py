#!/usr/bin/env python3
"""Turn a Markdown draft into a Teams-ready clipboard payload.

    python md2teams.py draft.md              # render, validate, copy (Windows and macOS; elsewhere an HTML file is left)
    python md2teams.py draft.md --print      # show the HTML, do not touch the clipboard
    python md2teams.py draft.md --image shot=C:\\work\\shot.png    # bind an image file
    python3 md2teams.py draft.md --image shot=/path/to/shot.png   # the same on macOS and Linux
    python md2teams.py --capabilities        # print the verified formatting vocabulary

Exit codes:
    0  clipboard set (or --print/--capabilities succeeded)
    1  refused or failed: the draft uses something Teams cannot render, a file or an --image
       binding cannot be used, the clipboard could not be written, or the CF_HTML the tool
       built failed its self-check; the tool says which
    2  usage error
    4  the draft is fine, but nothing was copied: this tool cannot copy on this system, or
       the copy failed on macOS. The message was left as an HTML file to copy from by hand,
       and the tool says where

Refusing rather than degrading is deliberate. A silently downgraded message is only
discovered after it has been pasted into a real conversation; a non-zero exit with the
offending construct named is discovered immediately, and an agent can correct itself.

THIS FILE IS THE ONLY PLACE AN IMAGE FILE IS OPENED, and it opens only paths given on
argv. The draft refers to a bound image by NAME (<img src="name:shot">); the name is a
dict key, never joined onto a directory, so a path written inside the draft cannot
select a file -- not "is rejected", cannot. See teamsfmt/images.py for why that
matters.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path, PureWindowsPath

# Leave no bytecode behind, and do it before the teamsfmt imports below. A .pyc records the
# absolute path of its source, so every run of this file otherwise writes the running user's
# install location into __pycache__ inside the delivered skill folder -- and this skill's
# folder is exactly what a skill-scope install copies. Seven such files were found here
# (#45), invisible to the publish gate, which enumerates through git, and to CI, which checks
# out a tree where they do not exist. Structural rather than remembered: a `-B` documented in
# SKILL.md would not have covered the runs that actually created them.
sys.dont_write_bytecode = True

sys.path.insert(0, str(Path(__file__).resolve().parent))

from teamsfmt import htmlfile, macclip  # noqa: E402
from teamsfmt.console import force_utf8_output  # noqa: E402
from teamsfmt.images import IMAGE_NAME, VERIFIED_IMAGE_BYTES  # noqa: E402
from teamsfmt.plaintext import plain_text_fallback  # noqa: E402
from teamsfmt.render import RenderError, render_with_images  # noqa: E402
from teamsfmt.validate import ValidationError, load_manifest, validate_html  # noqa: E402

# The systems this tool copies on, in sys.platform's terms. This is the one place that says so.
# On every other system the message is left as an HTML file and the exit status is 4.
_COPIES_ON = ("win32", "darwin")

# What sys.platform says on a Windows machine. A Python of Cygwin or MSYS does not say "win32"
# there, and this tool does not copy under it; but a path that begins with two slashes names
# another machine to it as well.
_ON_WINDOWS = ("win32", "cygwin", "msys")

# "Nothing was copied here" has a status of its own. Before it had one, a caller could not tell
# "this cannot run here" from 1, "refused or failed" -- and at 1 an agent whose draft was refused
# is told to fix the Markdown and run again, which mends nothing when the system is the reason.
_NOTHING_COPIED = 4

_NOT_COPIED_HERE = "NOT COPIED -- this tool cannot copy on this system ({system})"
_NOT_COPIED_ON_MACOS = "NOT COPIED -- the clipboard could not be set through osascript ({error})"
_LEFT_AS_A_FILE = (
    "{begin}. The message was left as an HTML file instead:\n"
    "  {path}\n"
    "Open it in a browser, select all, copy, and paste into Teams. That way into Teams has not "
    "been confirmed. The file is deleted when the next message is made."
)
_ON_THIS_MACHINE = (
    "This seems to be a session over SSH, or a machine without a desktop. The file lies on this machine. "
    "To get the message with its formatting, run this skill on the machine where Teams is open: on "
    "Windows and macOS it copies there. A paste into Teams is confirmed from Windows, and from macOS 26 "
    "in the Teams app."
)
_COPIED_OVER_SSH = (
    "This seems to be a session over SSH. The clipboard was set on the machine this ran on, and that may "
    "not be the clipboard you paste from. If Teams is open on another machine, run this skill there: on "
    "Windows and macOS it copies."
)
_NO_FILE_EITHER = (
    "{begin}, and the HTML file could not be left in {folder} ({error}). Nothing was written. "
    "If this program is confined to one folder, allow it that one too."
)
_FOLDER_REFUSED = (
    "{begin}, and no HTML file could be left: {reason}. That path must be free, or be a folder of "
    "your own, before a file can be left there."
)
_OSASCRIPT_WROTE = "osascript ended with status {status} and wrote: {wrote}"
_OSASCRIPT_WROTE_NOTHING = "osascript ended with status {status} and wrote nothing to standard error."
_MAY_BE_EMPTIED = (
    "The clipboard may have been emptied before the copying failed, so whatever you had copied may be gone."
)


def _capabilities_text(system: str) -> str:
    m = load_manifest()
    lines = [
        f"Teams compose-box formatting, verified {m['verified_on']} ({m['verified_client']}).",
        "",
        "Markdown you can use:",
        "  # H1   ## H2   ### H3          headings (h1-h3; h4-h6 refused -- Teams silently downgrades them to h3)",
        "  **bold**  *italic*  ~~strike~~  ++underline++  ==highlight==",
        "  `inline code`                   ```fenced code blocks```",
        "  - bullet      1. numbered      indent 2 spaces to nest (depth 3 verified, ul and ol)",
        "     A long line may wrap: a following line with no list marker JOINS the one above",
        "     and renders as a line break, so **emphasis** may span the wrap. A blank line, a",
        "     new marker, or any other block (heading, ---, >, fence, table) ends the list.",
        "  > blockquote                    ---  horizontal rule",
        "  [text](https://url)             | GFM | tables |",
        "",
        "Raw HTML you may also write inline:",
        "  <u> <strong> <b> <i> <em> <s> <strike> <code> <br>",
        '  <span style="color: red"> and <span style="background-color: yellow">',
        "",
        "  <img src=\"data:image/png;base64,...\" alt=\"...\">   inline image, base64 you supply",
        "  <img src=\"name:shot\" alt=\"...\">                  inline image, file bound on argv:",
        (
            "     ... --image shot=C:\\work\\shot.png            (repeatable; name is [A-Za-z0-9_-]{1,64})"
            if system == "win32"
            else "     ... --image shot=/path/to/shot.png           (repeatable; name is [A-Za-z0-9_-]{1,64})"
        ),
        "     A path written in the DRAFT is never read -- only paths given on the command",
        *(
            (
                "     line, and that path must be LOCAL: a UNC path is refused before it is opened,",
                "     because opening one offers this machine's credentials to that host.",
            )
            if system in _ON_WINDOWS
            else (
                "     line. Network paths (UNC) are refused on Windows only: on this system a path that",
                "     begins with two slashes is read like any other.",
            )
        ),
        "     PNG/JPEG, metadata and colour profile stripped, NO size cap. An http(s) src makes Teams reject",
        "     the ENTIRE paste. Past ~8.8 MB of images you get a NOTE, never a refusal:",
        "     that is the largest payload ever verified end to end, not a limit.",
        "",
        "Refused (the converter exits non-zero and names it):",
        "  <div>, any other raw tag, h4-h6, ![alt](src) markdown image syntax,",
        "  <img> with an http(s) src, any span style beyond colour/background,",
        "  a name: with no --image binding, and an --image binding the draft never uses.",
        "",
        "Known limits:",
    ]
    for key, value in m["gotchas"].items():
        lines.append(f"  - {key}: {value}")
    lines.append("")
    lines.append("Not yet verified (avoid or test first): " + "; ".join(m["untested"]))
    return "\n".join(lines)


class DraftError(ValueError):
    """The draft could not be read at all -- before formatting is even considered."""


class BindingError(ValueError):
    """An --image binding is unusable. Carries every problem found, like RenderError."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def _is_unc(path: Path) -> bool:
    """True when the path names another host rather than this machine.

    This runs BEFORE stat(), and the ordering is the whole control: on Windows the
    stat() call is itself what opens the SMB connection and offers this machine's
    NTLM credentials to whoever answers. An exception telling us the host was
    unreachable would arrive after the handshake, which is far too late to be a
    safeguard.

    The draft grammar already makes a path unexpressible, so the draft cannot reach
    here. The command line can -- and a drafting agent composes the command line too,
    from content it may have ingested from anywhere. Argv being gated and displayed
    by the host is a real difference, but it is a procedural one, and a credential
    exfiltration primitive is worth closing structurally instead.

    PureWindowsPath().drive is the discriminator rather than a leading-backslash
    test: it normalises both slash directions, and it tells an extended-length LOCAL
    path (\\\\?\\C:) apart from an extended-length UNC one (\\\\?\\UNC\\host\\share),
    which a string prefix check cannot.
    """
    drive = PureWindowsPath(path).drive
    if not drive.startswith(("\\\\", "//")):
        return False
    # \\?\C: and \\.\C: are local devices in UNC-looking clothing.
    return re.fullmatch(r"[\\/]{2}[?.][\\/][A-Za-z]:", drive) is None


def _refused_as_network(raw_path: str, system: str) -> bool:
    """True when this system would connect to another host by opening the path.

    That is Windows' own hazard, and the test for it is made on Windows only, there also where
    the Python is Cygwin's or MSYS's. On macOS and Linux a path that begins with two slashes is
    a local path: opening it offers nothing to anybody. Asking _is_unc there refused such a path
    from Python 3.12 on and let it through before, because Python hands a POSIX path to
    PureWindowsPath by its parts before 3.12 and as a string from then on.

    Takes the path as the string it was given, and opens nothing.
    """
    if system not in _ON_WINDOWS:
        return False
    return _is_unc(PureWindowsPath(raw_path))


def _with_home(raw_path: str, system: str) -> str:
    """The path with a ~ at its start replaced by the home folder.

    A shell expands ~ at the start of a word only, so in `--image shot=~/x.png` it arrives
    here as written, and was read as a folder named ~. Only ~ alone, or ~ followed by a
    separator of this system, is expanded; ~name is left as written. The result is what the
    network-path question is asked of, so a home folder on another machine is refused like
    any other such path. Opens nothing.
    """
    separators = ("/", "\\") if system == "win32" else ("/",)
    if raw_path == "~" or (raw_path.startswith("~") and raw_path[1:2] in separators):
        return os.path.expanduser(raw_path)
    return raw_path


def _bind_images(specs: list[str], system: str) -> dict[str, bytes]:
    """Read every `--image NAME=PATH` file. The only file-opening code in the tool.

    Every problem is collected rather than raised at the first one, so an agent
    fixing a command line sees all of them at once -- the same bargain the renderer
    makes with draft problems.
    """
    problems: list[str] = []
    bound: dict[str, bytes] = {}

    for spec in specs:
        name, sep, raw_path = spec.partition("=")
        if not sep:
            example = "--image shot=C:\\work\\shot.png" if system == "win32" else "--image shot=/path/to/shot.png"
            problems.append(
                f"--image {spec!r} is malformed: expected --image NAME=PATH, "
                f'e.g. {example}, referenced as <img src="name:shot">.'
            )
            continue
        if not IMAGE_NAME.match(name):
            problems.append(
                f"--image name {name!r} is not usable: names are 1-64 characters of "
                f"letters, digits, underscore and hyphen. The NAME is a label the draft "
                f"refers to, not a path."
            )
            continue
        if name in bound:
            problems.append(
                f"--image {name}=... was given more than once. A name binds exactly one "
                f"file; which one won would decide silently what gets published."
            )
            continue
        if not raw_path:
            problems.append(f"--image {name}= has no path after the '='.")
            continue

        raw_path = _with_home(raw_path, system)
        path = Path(raw_path)
        if _refused_as_network(raw_path, system):
            problems.append(
                f"--image {name}=... names a network location. This tool reads local "
                f"files only: opening a UNC path makes Windows connect to that host and "
                f"offer your credentials to whoever answers, so the path is refused "
                f"before it is touched. Copy the image to a local folder and bind that."
            )
            continue
        try:
            # There used to be a stat()-before-read size guard here, so a mistyped
            # path pointing at something enormous was refused rather than loaded.
            # It went with the cap on 2026-07-30, deliberately: it shared the cap's
            # constant, so leaving it would have kept refusing --image files over
            # 2 MB and made the removal inert on the argv path -- the one path the
            # flag exists for. The residual hazard is a typo costing memory, which
            # is local to this process and loud when it happens. If it ever does,
            # the guard comes back sized to a mistyped PATH, not to an image.
            bound[name] = path.read_bytes()
        except OSError as exc:
            problems.append(f"--image {name}={path} could not be read ({type(exc).__name__}).")

    if problems:
        raise BindingError(problems)
    return bound


def _read_draft(source: Path | None) -> str:
    """Read the draft as UTF-8 -- from a file, or from piped stdin.

    stdin is read as BYTES and decoded here rather than through sys.stdin's own
    decoder, because that decoder is also built from the locale: cp1252 with
    errors='surrogateescape'. A piped UTF-8 draft therefore arrived mojibaked,
    and -- unlike the --print crash -- did so SILENTLY. Exit 0, a corrupted
    message on the clipboard, discovered only once it had been pasted into a
    real conversation. That is the exact outcome this tool exists to prevent, so
    the input side gets the same bargain as the formatting side: if we cannot
    read the draft faithfully, we refuse it rather than degrade it.

    Decoding strictly here is also what keeps force_utf8_output's error handler
    (teamsfmt/console.py) unreachable: surrogateescape is the only way a lone
    surrogate could enter the text, and nothing downstream (wrap_cf_html, the
    utf-16-le plain fallback) can encode one.
    """
    if source is not None:
        raw = source.read_bytes()
        where = str(source)
    elif hasattr(sys.stdin, "buffer"):
        raw = sys.stdin.buffer.read()
        where = "piped stdin"
    else:  # a caller replaced stdin with a text object; trust what it decoded
        return sys.stdin.read()

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DraftError(
            f"{where} is not valid UTF-8 -- byte {exc.start} ({exc.reason}). "
            "Save the draft as UTF-8 and run again."
        ) from exc


def main(argv: list[str] | None = None, system: str | None = None) -> int:
    """Run the tool. `system` is the system it runs on, as sys.platform names it.

    A caller that gives none gets sys.platform, read here and nowhere else. The system is a
    parameter so that the way each system is treated can be tested on any machine. Neither
    an environment variable nor a command-line option chooses it: a program other than the
    user could set either.
    """
    if system is None:
        system = sys.platform
    force_utf8_output()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?", type=Path, help="Markdown file (omit to read stdin)")
    ap.add_argument("--print", dest="show", action="store_true", help="print the HTML instead of copying")
    ap.add_argument("--capabilities", action="store_true", help="print the verified formatting vocabulary")
    ap.add_argument("--tight", action="store_true", help="omit the blank-line spacers between blocks")
    ap.add_argument(
        "--image",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help='bind an image file to a name the draft uses as <img src="name:NAME"> (repeatable)',
    )
    args = ap.parse_args(argv)

    if args.capabilities:
        print(_capabilities_text(system))
        return 0

    if args.source is None and sys.stdin.isatty():
        ap.error("need a Markdown file, or piped stdin")

    try:
        text = _read_draft(args.source)
    except (DraftError, OSError) as exc:
        print(f"REFUSED -- the draft could not be read:\n  - {exc}", file=sys.stderr)
        return 1

    try:
        bindings = _bind_images(args.image, system)
    except BindingError as exc:
        print("REFUSED -- an --image binding is unusable:", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    try:
        fragment, images = render_with_images(text, spacers=not args.tight, images=bindings)
    except RenderError as exc:
        print("REFUSED -- the draft uses formatting Teams cannot render:", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        print("\nRun with --capabilities to see the supported vocabulary.", file=sys.stderr)
        return 1

    try:
        validate_html(fragment)
    except ValidationError as exc:
        # Reaching here means the renderer produced something the evidence does not
        # cover -- a bug in this tool, not in the draft. Say so plainly.
        print("REFUSED -- generated HTML failed manifest validation (this is a bug):", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    if args.show:
        # Image details go to stderr so stdout stays pure HTML for redirection.
        for n, info in enumerate(images, 1):
            print(f"  image {n}: {info.summary()}", file=sys.stderr)
        _note_if_past_the_evidence(images)
        print(fragment)
        return 0

    _note_if_past_the_evidence(images)

    if system not in _COPIES_ON:
        return _leave_as_file(fragment, images, _NOT_COPIED_HERE.format(system=system), system)
    if system == "darwin":
        return _copy_on_macos(fragment, images)
    return _copy_on_windows(fragment, images)


def _copy_on_macos(fragment: str, images: list) -> int:
    """Put the message on the macOS clipboard through osascript, with a plain-text fallback.

    Where that fails -- osascript is not there, ends with an error, or does not end -- the
    message is left as an HTML file, as on a system this tool cannot copy on. Where osascript
    ended with an error, its status and what it wrote to standard error are shown after that.
    """
    try:
        macclip.set_clipboard(fragment, plain_text_fallback(fragment))
    except macclip.MacClipboardError as exc:
        error = type(exc.__cause__ or exc).__name__
        status = _leave_as_file(fragment, images, _NOT_COPIED_ON_MACOS.format(error=error), "darwin")
        # The script empties the clipboard before it writes. Where it was started, nobody can say
        # from here whether it got that far, so the line says "may". It stands before osascript's
        # own words, which can run over several lines.
        if exc.started:
            print(_MAY_BE_EMPTIED, file=sys.stderr)
        # Where osascript is not there or does not end, the name in the bracket is the reason.
        # Where it ran and ended with an error, that name says nothing: the reason is in the
        # status and in what osascript wrote to standard error. What it wrote to standard
        # output is not shown.
        if exc.status is not None:
            if exc.wrote:
                print(_OSASCRIPT_WROTE.format(status=exc.status, wrote=exc.wrote), file=sys.stderr)
            else:
                print(_OSASCRIPT_WROTE_NOTHING.format(status=exc.status), file=sys.stderr)
        return status

    # The copy went through, so an HTML file that an earlier, failed copy left is out of date:
    # "deleted when the next message is made" holds for this message too. A file that cannot
    # be removed does not fail the copy.
    try:
        htmlfile.clear()
    except htmlfile.HtmlFileError:
        pass

    # The same echo of every embedded image as on the Windows way, and for the same reason.
    for n, info in enumerate(images, 1):
        print(f"  image {n}: {info.summary()}")
    print(f"Copied. Paste into Teams with Cmd+V. ({len(fragment)} chars HTML)")
    if _may_be_far_from_the_user("darwin"):
        print(_COPIED_OVER_SSH, file=sys.stderr)
    return 0


def _may_be_far_from_the_user(system: str) -> bool:
    """True when the user may not sit at this machine, or it may have no desktop.

    They may then be unable to open a file of this machine, or paste from another clipboard than
    the one that was set here. The SSH server sets SSH_CONNECTION; on Windows and macOS that alone
    is asked. On any other system a desktop session has DISPLAY or WAYLAND_DISPLAY; Python's own
    webbrowser module looks at the same two. An empty value counts as none. This chooses a line of
    advice and nothing else: whether the tool copies is never asked of the environment.
    """
    if os.environ.get("SSH_CONNECTION"):
        return True
    if system == "darwin" or system in _ON_WINDOWS:
        return False
    return not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _leave_as_file(fragment: str, images: list, begin: str, system: str) -> int:
    """Nothing was copied: leave the message as an HTML file and say where.

    The draft was accepted before this is reached, so the status is not 1. The file is the
    way out for a user whose system this tool cannot copy on; nobody has confirmed what
    Teams keeps of a message copied from a browser, and the lines say so.
    """
    try:
        path = htmlfile.leave(fragment)
    except htmlfile.HtmlFileError as exc:
        if exc.__cause__ is None:
            # The system refused nothing: this tool did, because of what stands at the folder's
            # name. The error's own words say why, and more access would not help.
            print(_FOLDER_REFUSED.format(begin=begin, reason=exc), file=sys.stderr)
        else:
            error = type(exc.__cause__).__name__
            print(_NO_FILE_EITHER.format(begin=begin, folder=exc.folder, error=error), file=sys.stderr)
        return _NOTHING_COPIED

    # The same echo of every embedded image as on the copying way, and for the same reason.
    for n, info in enumerate(images, 1):
        print(f"  image {n}: {info.summary()}")
    print(_LEFT_AS_A_FILE.format(begin=begin, path=path), file=sys.stderr)
    if _may_be_far_from_the_user(system):
        print(_ON_THIS_MACHINE, file=sys.stderr)
    return _NOTHING_COPIED


def _copy_on_windows(fragment: str, images: list) -> int:
    """Write the message to the Windows clipboard as CF_HTML, with a plain-text fallback."""
    # Imported here, where the Windows clipboard is written, and not at the top of the file:
    # teamsfmt/winclip.py loads user32 and kernel32 when it is imported, through a class that
    # Python has on Windows only. Imported at the top, it made every call of this tool crash
    # off Windows -- --help, --capabilities and --print too, which need no clipboard -- and
    # the crash ended with exit status 1, the status that a refused draft has as well.
    from teamsfmt.winclip import (
        CF_UNICODETEXT,
        ClipboardError,
        html_format_id,
        set_clipboard,
        unwrap_cf_html,
        wrap_cf_html,
    )

    payload = wrap_cf_html(fragment)
    plain = plain_text_fallback(fragment)
    try:
        set_clipboard({html_format_id(): payload, CF_UNICODETEXT: plain.encode("utf-16-le") + b"\x00\x00"})
    except (ClipboardError, MemoryError, OSError) as exc:
        # This arrived with the removal of the size cap, for payloads too large to
        # allocate. It must not surface as a traceback: by the time an allocation
        # fails, EmptyClipboard() has already run, so what the user had copied is
        # GONE and they need to be told that in words. A clipboard that could not be
        # opened, because another program holds it, ends here too, and then nothing
        # was emptied. The line does not tell the two apart, so it says "may".
        print(
            f"REFUSED -- could not write the clipboard ({type(exc).__name__}). "
            "The clipboard may have been cleared before the write failed, so whatever "
            "you had copied may be gone. Nothing was pasted anywhere. If the draft "
            "carries large images, that is the first thing to suspect.",
            file=sys.stderr,
        )
        return 1

    # Verify in the SAME process that set it. The clipboard is ambient machine-wide
    # state; a check performed in a later process proves nothing about our write.
    # NOTE: this unwraps the payload we built, not a read-back of the clipboard, so
    # it proves the CF_HTML framing is self-consistent -- NOT that the write landed
    # intact. A truncated write would still pass here.
    check = unwrap_cf_html(payload)
    if not check["offsets_consistent"] or check["fragment"] != fragment:
        print("REFUSED -- CF_HTML payload failed self-check; clipboard may be unreliable", file=sys.stderr)
        return 1

    # Echo every embedded image. A draft names an image by filename; what goes on
    # the clipboard is bytes. Without this, "there was an image in there and I did
    # not realise" is possible; with it, it is not. It still cannot tell anyone
    # what the picture SHOWS -- that judgement stays human.
    for n, info in enumerate(images, 1):
        print(f"  image {n}: {info.summary()}")

    print(f"Copied. Paste into Teams with Ctrl+V. ({len(fragment)} chars HTML, {len(payload)} bytes CF_HTML)")
    if _may_be_far_from_the_user("win32"):
        print(_COPIED_OVER_SSH, file=sys.stderr)
    return 0


def _note_if_past_the_evidence(images: list) -> None:
    """Say so when a draft's images go past what has actually been proven to work.

    This is a NOTE, never a refusal. It exists because of what replaced the size
    cap: the operator's policy is to fit limits to observed problems rather than
    guess them, and that policy needs something capable of producing the
    observation. Nothing else here can. Image quality is size-invariant on this
    surface -- Teams re-encodes to roughly 800 px whatever you send -- so a size
    problem reaches a human as "Teams is slow" or "the paste was flaky", and the
    sending client provably cannot see what a recipient got -- copying a sent
    message from the sending client can return that client's own session-local
    blob: reference, which establishes nothing about delivery. So the one honest
    signal available is: you have left the evidenced band, and if this message
    misbehaves for someone else, start here.
    """
    if not images:
        return
    total = sum(info.emitted_bytes for info in images)
    if total <= VERIFIED_IMAGE_BYTES:
        return
    print(
        f"NOTE -- {len(images)} image(s), {total} bytes total, past the largest payload "
        f"ever verified end to end ({VERIFIED_IMAGE_BYTES} bytes). Not a limit and not a "
        "refusal: Teams has never been observed rejecting this, but it has never been "
        "observed accepting it either. If a recipient reports a broken or missing image, "
        "suspect this first -- and note that your own client cannot show you their view.",
        file=sys.stderr,
    )


if __name__ == "__main__":
    raise SystemExit(main())
