#!/usr/bin/env python3
"""kb-lint -- OKF-E v0.1 write-time linter (pilot P1, PoC).

Normative spec: okf-e-profile.md. Config: .kb-lint.yml (walk-up from target).
Skeleton lifted from agentskills/agentskills (skills-ref) @ 0c0c567, validator.py:
closed ALLOWED set, per-field validators returning error lists, parse/validate split.

Checks L1-L8; G = gating (hard reject), F = fixable (`kb-lint fix` repairs).
Exit codes are the API: 0 clean - 1 gating errors (for `fix`, also: a write it refused -- a file whose
working tree differs from its staged copy in hook mode, or a claim the editor will not touch: one whose
live brace already holds another value for the key, one that is deprecated (a tombstone is never flipped),
or one whose status: value is not on one line of its brace -- or a gating error it introduced into a file
it followed a link into, or a file that the system did not let it read or write, which one line names with what
was written before; under `check --changed --hook`, also any fixable finding still present; for
`check`, also a file it left out because where the file leads could not be found out; under
`check --changed --hook` and `fix --changed --hook`, also a staged file it left out, for that reason or
because a link takes the file out of the knowledge base) - 2 usage/config error, and under
`check --changed --hook` and `fix --changed --hook` a staged topic file whose name is not UTF-8 - 3 the
plugin's own copy of its library cannot be loaded, or this Python is older than 3.9.
Subcommands: check (default) / fix / strip / stats.

A topic file is one whose name ends in .md, in any capitals. A file or folder typed in other capitals than
the disk has is the same one where the disk takes it as the same. Two files or folders whose names differ
only in capitals, or in how an accent is written, are named on stderr by `check` and `fix`, with the request
to merge them; the exit status does not change.
"""

import argparse
import errno
import os
import random
import re
import shlex
import stat
import subprocess
import sys
import textwrap
import unicodedata
import uuid
from collections import Counter
from datetime import date
from pathlib import Path

# No bytecode (#44), and it MUST be set before the sibling import below: kb_library and the
# library's copies lie inside the plugin, and their .pyc would too. It is in each of the CLIs,
# because ANY of them can be the first one you run. See kb_query.py for why a .pyc in this
# tree is a leak.
sys.dont_write_bytecode = True

# Self-locate BEFORE importing siblings (K4): under a plugin install the tools
# are reached by absolute path from a SKILL.md, so cwd is the caller's, not tools/.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_library import dirty_load  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAIR_RE = re.compile(r"^([a-z][a-z-]*):\s+(.+)$", re.DOTALL)
KIND_RE = re.compile(r"^\[([a-z-]+)\]\s*(.*)$", re.DOTALL)
ID_CHARS = "0123456789abcdefghijklmnopqrstuvwxyz"
EVIDENCE_KEYS = {"profile", "defaults", "review"}  # closed set of evidence: subkeys


# ---------------------------------------------------------------- names and places

def name_key(name):
    """What two names have in common that a disk may take as one: part by part, the letters without regard to
    capitals, and an accented letter however it is written. Not casefold(), which makes one of `ß` and `ss`:
    on Windows' disk, where it was tried, these are two names. GitHub's Macs take them as one; the key keeps them
    apart there too, and say_alike() names no such pair. The message about an id that is found twice does, where the
    disk has one file for both (dup_id_hint). Known limit: a Greek final sigma stays another letter than
    the ordinary one."""
    return "/".join(unicodedata.normalize("NFC", unicodedata.normalize("NFC", part).lower())
                    for part in name.split("/"))


def is_topic_file(name):
    """Whether a file's name has the ending of a topic file, in any capitals. The one place that says so: a disk
    of Windows or a Mac's takes notes.MD for notes.md, and a clone on Linux must read the same files."""
    return name.lower().endswith(".md")


def without_ending(name):
    return name[:-len(".md")] if is_topic_file(name) else name


def is_utf_8(name):
    """Whether a name as run_git gives it was UTF-8 in git."""
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def shown(name):
    """A name as a message can show it: a byte that is not UTF-8 and a character that does not print are
    written out."""
    try:
        raw = name.encode("utf-8", "surrogateescape")
    except UnicodeEncodeError:      # half of a character, as Windows can hold it in a name
        raw = name.encode("utf-8", "backslashreplace")
    return "".join(ch if ch.isprintable() else ch.encode("unicode_escape").decode("ascii")
                   for ch in raw.decode("utf-8", "backslashreplace"))


def each_told_apart(names):
    """Names that differ in their spelling only, each as a text by which a reader can tell it from the others: where two
    look the same on the screen, all have their accents written out."""
    if len({unicodedata.normalize("NFC", name) for name in names}) < len(names):
        return [name.encode("ascii", "backslashreplace").decode("ascii") for name in names]
    return [shown(name) for name in names]


def told_apart(names):
    return " and ".join(each_told_apart(names))


TWO_NAMES_PART = '"One file under two names"'
_ALIKE, _ALIKE_SAID = {}, set()     # names that differ in their spelling only: found in this run, and named


def note_alike(names):
    """Remember which of these names, given from the config's folder and with `/`, are two files or two folders
    in one folder that differ in their spelling only. say_alike() names them."""
    spelled = {}
    for name in names:
        parts = name.split("/")
        for depth, part in enumerate(parts):
            spelled.setdefault(("/".join(parts[:depth]), name_key(part)), set()).add(part)
    for (folder, _key), parts in spelled.items():
        if len(parts) > 1:
            _ALIKE[tuple(folder + "/" + part if folder else part for part in sorted(parts))] = True


def say_alike():
    """Name each of them once a run on stderr, also under --quiet, and ask for them to be merged, after a copy of each
    text is made: where the disk takes the two names as one, whoever reads this sees one file and one text, and taking
    the other name out of git for a merge would lose the claims of the text that is not on the disk. The exit status does
    not change, and nothing is deleted or renamed."""
    for names in sorted(set(_ALIKE) - _ALIKE_SAID):
        _ALIKE_SAID.add(names)
        print(f"kb-lint: {told_apart(names)} differ only in capitals or in how an accent is written, and some disks "
              "take them as one name. Such a disk shows only one of the two texts. So have a copy of each outside "
              "the repository before you stage or take out anything to bring the two together, and only then merge them "
              "into one: "
              f"{TWO_NAMES_PART} in the plugin's README says where the texts lie. Nothing was deleted or renamed.", file=sys.stderr)


# What the disk has been asked in this run: {folder: the names in it, or None}, and {folder as typed: as written}.
_LISTED, _AS_WRITTEN = {}, {}


def forget_the_disk():
    """Called wherever the tools have written a file: what they know of the folders may be out of date."""
    _LISTED.clear()
    _AS_WRITTEN.clear()


def _names_in(folder):
    """The names in a folder, or None where it cannot be listed."""
    key = str(folder)
    if key not in _LISTED:
        try:
            _LISTED[key] = frozenset(os.listdir(key))
        except OSError:
            _LISTED[key] = None
    return _LISTED[key]


def _the_same(names, name, folder):
    """Of `names`, the one that `name` stands for in `folder`, or `name` itself. Exactly that name comes first.
    Otherwise it is the one name that has the same key AND is the same file: either alone would not do, since
    on a disk that tells capitals apart Notes.md and notes.md are two files, and a file with two names (a hard
    link) is two files in every clone."""
    if name in names:
        return name
    key, same = name_key(name), []
    for one in names:
        if name_key(one) == key:
            try:
                if os.path.samefile(os.path.join(str(folder), one), os.path.join(str(folder), name)):
                    same.append(one)
            except OSError:
                pass
    return same[0] if len(same) == 1 else name


def _opened_by(folder, name):
    """The one entry of `folder` that the disk opens by `name`, which no entry has as its name, or None. A disk can
    take more names as one than name_key does: a Mac's commonly opens `strasse` by `straße`. The entry is known by
    its number on the disk, asked of the name itself, so that a link is not taken for what it leads to. Where two
    entries are that file, or one cannot be asked and may be it too, or the disk gives no numbers, nothing tells which
    one was meant."""
    try:
        asked = os.lstat(os.path.join(str(folder), name))
    except (OSError, ValueError):
        return None
    same = []
    for entry in (_names_in(folder) or ()) if asked.st_ino else ():
        try:
            if os.path.samestat(asked, os.lstat(os.path.join(str(folder), entry))):
                same.append(entry)
        except OSError:
            return None
    return same[0] if len(same) == 1 else None


def entry_name(folder, name):
    """`name` as the entry of `folder` it names is written on the disk: the one with this name, or with this name
    in another spelling, or else the one that the disk opens by it all the same (_opened_by). Where there is no such
    entry, or the folder cannot be listed, it is the name as given."""
    names = _names_in(folder) or ()
    found = _the_same(names, name, folder)
    return found if found in names else _opened_by(folder, name) or name


def entries_alike(folder, name):
    """Every entry of `folder` whose name differs from `name` in its spelling only, or not at all. Where there is
    none, the one that the disk opens by `name` all the same (_opened_by), if there is one."""
    alike = sorted(entry for entry in _names_in(folder) or () if name_key(entry) == name_key(name))
    return alike or list(filter(None, [_opened_by(folder, name)]))


def on_disk(path):
    """A full path with each part written as the disk writes it. It follows no link, so a path that may go
    through one is resolved first (place()): the text of a link brings its own letters in."""
    path = Path(path)
    if not path.is_absolute() or path.parent == path:
        return path
    folder = _AS_WRITTEN.get(str(path.parent))
    if folder is None:
        folder = _AS_WRITTEN[str(path.parent)] = on_disk(path.parent)
    return folder / entry_name(folder, path.name)


def place(path):
    """Where a path leads, written as the disk writes it. On Windows resolve() alone gives this for a file that
    is there. On a Mac it keeps the letters as typed, and one file then has as many names as people type."""
    return on_disk(Path(path).resolve())


def folder_as_written(top: Path, name):
    """A folder below `top`, given as text with `/`, with each part written as the disk writes it. A part `.`
    or an empty one stays."""
    out = []
    for part in name.split("/"):
        if part not in ("", "."):
            part = entry_name(top, part)
            top = top / part
        out.append(part)
    return "/".join(out)


def in_order(name):
    """The key by which names are sorted on every system: by the parts of the path in small letters, which is the
    order of paths on Windows, then by the name itself."""
    return [part.lower() for part in name.split("/")], name


def topic_files(folder: Path):
    """Every topic file below a folder, in the one order. The ending is asked of each name here: a pattern given
    to rglob would leave notes.MD out on macOS and Linux, and sorted paths come in another order there."""
    return sorted((f for f in folder.rglob("*") if is_topic_file(f.name)),
                  key=lambda f: in_order(f.relative_to(folder).as_posix()))


def below(folder, name):
    """What follows `folder` in `name`, both relative and with `/`, or None where `name` does not lie in it. The
    folder may be written in other capitals there: git keeps the old name of a folder that was renamed in its
    capitals only."""
    head, parts = folder.split("/"), name.split("/")
    if len(parts) > len(head) and name_key("/".join(parts[:len(head)])) == name_key(folder):
        return "/".join(parts[len(head):])
    return None


def claims_folder(top: Path, typed):
    """(the name by which the claims folder goes, its other name or None), for a kb_path given as text with `/`. It
    goes by the name the disk lists. Where that differs from the typed one by more than its spelling, git may hold
    the folder under the typed name, for git keeps the name of a folder that was renamed on the disk, and it takes a
    short name of Windows as it is typed. Then git's index decides: where it has files below the typed name and none
    below the listed one, the folder goes by the typed name, as git knows it. Where it has none there, or files below
    both, or git cannot be asked, the listed name stands. A commit hook looks below both names (in_claims_folder)."""
    listed = folder_as_written(top, typed)
    if name_key(listed) == name_key(typed):
        return listed, None
    typed = "/".join(there if name_key(there) == name_key(part) else part
                     for part, there in zip(typed.split("/"), listed.split("/")))
    try:
        held = names_in_git(str(top))
    except OSError:         # there is no git to ask
        held = ()
    if any(below(typed, name) for name in held) and not any(below(listed, name) for name in held):
        return typed, listed
    return listed, typed


def in_claims_folder(cfg, name):
    """What follows the claims folder in a name that is given from the config's folder, under whichever of its two
    names, or None. The one place that says which of git's files lie in it."""
    other = cfg.get("kb_path_too")
    return below(cfg["kb_path"], name) or (below(other, name) if other else None)


def by_its_name(cfg, name):
    """A name, given from the config's folder, with the claims folder in it by the name it goes by: place() gives the
    one that the disk lists."""
    other = cfg.get("kb_path_too")
    if other and name_key(name) == name_key(other):
        return cfg["kb_path"]
    rest = below(other, name) if other else None
    return cfg["kb_path"] + "/" + rest if rest else name


WINDOWS_REFUSES = frozenset('<>:"|?*\\') | {chr(code) for code in range(32)}


def why_not_here(name):
    """Why a file of this name, relative and with `/`, cannot be written on this system, or None."""
    if not is_utf_8(name):
        return "its name is not UTF-8"
    if sys.platform == "win32" and any(set(part) & WINDOWS_REFUSES or part != part.rstrip(" .")
                                       for part in name.split("/")):
        return "Windows cannot hold a file of this name"
    return None


# ---------------------------------------------------------------- config

def find_config(start: Path):
    for d in [start] + list(start.parents):
        cand = d / ".kb-lint.yml"
        if cand.is_file():
            return cand
    return None


def given_config(value):
    """The file a --config names, with its folder resolved as the paths given beside it are. The two
    are compared, so a relative --config, or one that goes through a linked folder, must not read as
    another place than the files next to it. Only the folder is resolved: a config file that is
    itself a link does not move the knowledge base to the folder it points to."""
    path = Path(value)
    return path.parent.resolve() / path.name


def load_config(path: Path):
    try:
        data = dirty_load(path.read_text(encoding="utf-8"), allow_flow_style=True).data
    except Exception as e:  # report type only (standing rule: never echo raw exc)
        die(f"config {path} failed to parse ({type(e).__name__})")
    # #60: the required keys are read through _require, so a config that PARSES but omits one
    # dies NAMING it at exit 2. They were read directly -- outside the try above -- so a
    # hand-made .kb-lint.yml raised a bare KeyError traceback, contradicting this payload's
    # own principle of exiting "naming exactly what is missing, rather than failing on an
    # ImportError traceback", on a path the README now documents. Optional keys keep their
    # .get() defaults and are deliberately NOT required.
    def _require(dotted):
        cur = data
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                die(f"config {path} is missing required key '{dotted}' -- copy the shipped "
                    ".kb-lint.yml template to your KB repo root and set instance: on the copy")
            cur = cur[part]
        return cur

    # kb_path decides where a capture WRITES as well as what a query reads, now that every
    # consumer honours it. A parent hop or an absolute path moved captures out of the repository
    # the boundary had just verified, so a value that can name a folder outside the repository is
    # refused here, once, for every consumer. A junction under the repository is invisible to a
    # textual rule; each consumer that resolves the folder refuses that case itself, and a walk
    # of the folder leaves out what the junction leads to where that lies outside the config's folder
    # (leave_out_foreign). With --changed --hook the files come from git's index and not from a walk;
    # the same rule leaves them out.
    kb_path_raw = str(data.get("kb_path", "kb/"))
    kb_path = kb_path_raw.replace("\\", "/")
    if (kb_path.startswith("/") or Path(kb_path).is_absolute() or Path(kb_path).drive
            or ".." in Path(kb_path).parts or not kb_path.strip("/")):
        die(f"config {path}: kb_path '{kb_path_raw}' must be a relative folder inside the "
            "knowledge base repository -- no absolute path, no drive, no '..'")

    folder = on_disk(path.parent)
    kb_path, kb_path_too = claims_folder(folder, kb_path.strip("/"))
    cfg = {
        "dir": folder,
        "profile": _require("profile"),
        "kb_path": kb_path,
        "kb_path_too": kb_path_too,     # the same folder by its other name, or None
        "kinds": _require("enums.kind"),
        "methods": _require("enums.verified_by"),
        "confs": _require("enums.conf"),
        "claim_keys": _require("claim_keys"),
        "defaults_inheritable": data.get("defaults_inheritable", ["src"]),
        "status_enum": data.get("status_enum", []),
        "id_format": re.compile(_require("id_format")),
        "id_prefix": data.get("id_assign_prefix", "c-"),
        "reserved": data.get("reserved_files", ["index.md", "log.md"]),
        "ledger_type": data.get("ledger_type", "Ledger"),
    }
    cfg["verified_grades"] = [m for m in cfg["methods"] if m != "unverified"]
    return cfg


def die(msg):
    print(f"kb-lint: {msg}", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- errors

class Err:
    def __init__(self, file, line, check, cls, msg, fix=None):
        self.file, self.line, self.check, self.cls, self.msg, self.fix = (
            file, line, check, cls, msg, fix)


def label(claim):
    kid = claim.fields.get("id", "?")
    k = claim.kind if claim.kind_valid else "?"
    return f"[{k}] {kid}:"


# ---------------------------------------------------------------- parsing

def split_frontmatter(text):
    """Return (fm_text|None, body_lines, body_start_lineno)."""
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return ("\n".join(lines[1:i]), lines[i + 1:], i + 2)
    return (None, lines, 1)


class Claim:
    """One parsed top-level list item from a claim file."""

    def __init__(self, file, line):
        self.file, self.line = file, line   # first physical line (1-based)
        self.text_lines = []                # [(lineno, text, raw_col_offset)]
        self.kind, self.kind_valid = None, False
        self.text = ""                      # claim text (brace removed)
        self.fields, self.order = {}, []    # explicit brace pairs
        self.brace_open = None              # (lineno, RAW col) of '{'
        self.brace_close = None             # (lineno, RAW col) of final '}'


def scan_brace(text_lines):
    """Join an item's text lines (single-space) into (joined, posmap), where posmap maps each
    flat index -> (lineno, raw column). Brace location is done by find_meta_brace on `joined`;
    this only assembles the text + position map (ARCH-005/CODE-008: the old opens/closes were
    computed here but discarded by the caller)."""
    flat, posmap = [], []
    for lineno, text, off in text_lines:
        for col, ch in enumerate(text):
            flat.append(ch)
            posmap.append((lineno, off + col))
        flat.append(" ")  # line join
        posmap.append((lineno, off + len(text)))
    joined = "".join(flat).rstrip()
    return joined, posmap


def split_pairs(s):
    parts, buf, in_q = [], [], False
    for ch in s:
        if ch == '"':
            in_q = not in_q
        if ch == "," and not in_q:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def parse_claim_items(body_lines, body_start, relpath, errs, cfg):
    """Assemble top-level list items; parse kind + brace. Prose/nested bullets inert."""
    claims, cur = [], None
    for i, raw in enumerate(body_lines):
        lineno = body_start + i
        if raw.startswith("- "):
            if cur:
                claims.append(cur)
            cur = Claim(relpath, lineno)
            cur.text_lines = [(lineno, raw[2:], 2)]
        elif cur and raw.startswith("  ") and raw.strip():
            if raw.lstrip().startswith("- "):
                continue  # nested sub-bullet: inert (spec parse rule 5)
            cur.text_lines.append((lineno, raw.strip(),
                                   len(raw) - len(raw.lstrip())))
        else:
            if cur:
                claims.append(cur)
                cur = None
    if cur:
        claims.append(cur)

    for c in claims:
        lineno, first, off = c.text_lines[0]
        m = KIND_RE.match(first)
        if not m:
            errs.append(Err(relpath, c.line, "L3", "G",
                            "claim has no [kind] tag -- untyped claims cannot enter the "
                            f"store (choose: {'  '.join(cfg['kinds'])})"))
            continue
        c.kind = m.group(1)
        consumed = len(first) - len(m.group(2))
        c.text_lines[0] = (lineno, m.group(2), off + consumed)
        if c.kind not in cfg["kinds"]:
            errs.append(Err(relpath, c.line, "L3", "G",
                            f"kind '{c.kind}' not in the closed enum "
                            f"(choose: {'  '.join(cfg['kinds'])}; extension goes through "
                            ".kb-lint.yml, gate G6)"))
        else:
            c.kind_valid = True
        _extract_brace(c, relpath, errs, cfg)
    return claims


def find_meta_brace(joined):
    """The trailing metadata brace {...}, located by a quote-aware BACKWARD scan from the
    final '}'. Prose before it is inert -- including an ODD number of `"` or a stray `{`/`}`
    in the claim text, which the old forward whole-line scan mis-handled (the prose quote
    flipped the in-string state and swallowed the real brace; handover §5). Within-brace
    quotes are balanced, so toggling `in_q` while walking left correctly skips a `}`/`{`
    sitting inside a quoted value. Returns (open_idx, close_idx) or None (no/unbalanced brace)."""
    if not joined.endswith("}"):
        return None
    depth, in_q = 0, False
    for i in range(len(joined) - 1, -1, -1):
        ch = joined[i]
        if ch == '"':
            in_q = not in_q
        elif not in_q:
            if ch == "}":
                depth += 1
            elif ch == "{":
                depth -= 1
                if depth == 0:
                    return i, len(joined) - 1
    return None  # unbalanced -> the trailing '}' is plain text (rule 1)


def _brace_blind_match(joined):
    """Backward brace match IGNORING quotes -- structural pairing only. Lets _extract_brace tell
    an unterminated quote INSIDE an intended metadata brace (a real '{...}' pair that the
    quote-aware find_meta_brace rejects) apart from genuine no-brace prose (no structural '{'
    at all). Returns (open_idx, close_idx) or None."""
    if not joined.endswith("}"):
        return None
    depth = 0
    for i in range(len(joined) - 1, -1, -1):
        ch = joined[i]
        if ch == "}":
            depth += 1
        elif ch == "{":
            depth -= 1
            if depth == 0:
                return i, len(joined) - 1
    return None


def _extract_brace(c, relpath, errs, cfg):
    joined, posmap = scan_brace(c.text_lines)
    meta = find_meta_brace(joined)
    if meta is None:
        # find_meta_brace failed but a STRUCTURAL '{...}' pair exists with an odd (unterminated)
        # quote inside -> the quote-aware scan flipped in_q and skipped the real '{' (CODE-002/
        # TEST-004). Emit the targeted L2 instead of a vague downstream matrix error; still fails
        # closed. Genuine no-brace prose (no structural '{', e.g. 'she said } done}') has no blind
        # match and falls through unchanged. PARTIAL cover by design: a few deeper-malformed
        # braces also fall through (a '}' inside the FIRST quoted value defeats the blind match;
        # nested quotes can leave an EVEN count) -- those get the generic L4 matrix error instead
        # of this targeted message, but every such line still fails CLOSED (fuzz-verified, panel
        # 2026-07-10: 0 usable fields in any fallthrough).
        blind = _brace_blind_match(joined)
        if blind is not None and joined[blind[0]:blind[1] + 1].count('"') % 2:
            errs.append(Err(relpath, c.line, "L2", "G",
                            "unterminated quoted value in the metadata brace -- every '\"' must "
                            "be closed (quote a value that contains , or })"))
            c.text = joined[:blind[0]].strip()
            return
        c.text = joined  # no brace: legal iff defaults+matrix satisfied (rule 4)
        return
    open_seq, end_seq = meta
    c.brace_open = posmap[open_seq]
    c.brace_close = posmap[end_seq]
    c.text = joined[:open_seq].strip()
    body = joined[open_seq + 1:end_seq]
    for pair in split_pairs(body):
        m = PAIR_RE.match(pair)
        if not m:
            errs.append(Err(relpath, c.line, "L2", "G",
                            f"malformed pair '{pair}' -- grammar is 'key: value' "
                            "(quote the value if it contains , or })"))
            continue
        k, v = m.group(1), m.group(2).strip()
        if k not in cfg["claim_keys"]:
            errs.append(Err(relpath, c.line, "L2", "G",
                            f"unknown brace key '{k}' -- the whitelist is closed (typo "
                            "defence); extension goes through .kb-lint.yml, not ad-hoc keys"))
            continue
        if v.startswith('"'):
            if len(v) < 2 or not v.endswith('"'):
                errs.append(Err(relpath, c.line, "L2", "G",
                                f"unterminated quoted value for '{k}'"))
                continue
            v = v[1:-1]
        if k in c.fields:
            errs.append(Err(relpath, c.line, "L2", "G", f"duplicate key '{k}'"))
            continue
        c.fields[k] = v
        c.order.append(k)


# ---------------------------------------------------------------- per-file checks

NO_FRONTMATTER = "missing frontmatter"


def classify(fm, cfg):
    if fm and fm.get("type") == cfg["ledger_type"]:
        return "ledger"
    return "claim"


def check_file(path: Path, cfg, text=None):
    """Parse + L1..L6 for one file. Returns (claims, errs, meta). `text` overrides the
    on-disk content (kb_capture --dry-run lints a candidate appended in-memory to the
    real file -- same checks, no write; the file need not exist on disk)."""
    try:
        relpath = path.relative_to(cfg["dir"]).as_posix()
    except ValueError:
        die(f"{path} is outside the config root {cfg['dir']} -- kb-lint expects "
            ".kb-lint.yml at the instance root (next to kb/)")
    errs, claims = [], []
    if text is None:
        text = path.read_text(encoding="utf-8")
    fm_text, body_lines, body_start = split_frontmatter(text)
    fm = None
    if fm_text is not None:
        try:
            fm = dirty_load(fm_text, allow_flow_style=True).data
        except Exception as e:
            errs.append(Err(relpath, 1, "L1", "G",
                            f"frontmatter YAML failed to parse ({type(e).__name__})"))
            return claims, errs, {"class": "claim"}
    name = path.name

    # reserved files (OKF SS3.1): index.md / log.md
    if name in cfg["reserved"]:
        # by the key: git may hold the claims folder in other capitals than the disk
        if name == "index.md" and (name_key(relpath) == name_key(Path(cfg["kb_path"], name).as_posix())
                                   or in_claims_folder(cfg, relpath) == name):
            if not fm or not str(fm.get("okf_version") or "").strip():
                errs.append(Err(relpath, 1, "L1", "G",
                                "bundle-root index.md must declare okf_version in a "
                                "frontmatter block (OKF SPEC SS11; canonical home of "
                                "the pin)"))
        elif fm is not None:
            errs.append(Err(relpath, 1, "L1", "G",
                            f"reserved file '{name}' must not carry frontmatter "
                            "(OKF reserved name; only the bundle-root index.md "
                            "okf_version block is permitted)"))
        return claims, errs, {"class": "reserved"}

    if fm is None:
        errs.append(Err(relpath, 1, "L1", "G",
                        NO_FRONTMATTER + " -- every non-reserved .md under kb/ needs "
                        "a frontmatter block with type: (OKF SS9) and, for claim files, "
                        "evidence.profile"))
        return claims, errs, {"class": "claim"}
    cls = classify(fm, cfg)
    if not str(fm.get("type") or "").strip():
        errs.append(Err(relpath, 1, "L1", "G",
                        "frontmatter needs a non-empty type: (OKF SS9 conformance rule 2)"))

    if cls == "ledger":
        if "evidence" in fm:
            errs.append(Err(relpath, 1, "L1", "G",
                            f"type: {cfg['ledger_type']} files are append-only trails, "
                            "not claim stores -- remove the evidence: block (spec SS2)"))
        return claims, errs, {"class": cls}

    # claim file: L1 evidence shape
    ev = fm.get("evidence")
    if not isinstance(ev, dict) or not ev.get("profile"):
        errs.append(Err(relpath, 1, "L1", "G",
                        "claim files must declare evidence.profile -- add the evidence: "
                        f"block (or type: {cfg['ledger_type']} if this is a trail file); "
                        "a file without it would be silently inert (spec SS2)"))
        return claims, errs, {"class": cls}
    if ev["profile"] != cfg["profile"]:
        errs.append(Err(relpath, 1, "L1", "G",
                        f"unknown profile '{ev['profile']}' -- this linter implements "
                        f"{cfg['profile']}"))
    for k in ev:
        if k not in EVIDENCE_KEYS:
            errs.append(Err(relpath, 1, "L1", "G",
                            f"unknown evidence: subkey '{k}' (allowed: "
                            f"{sorted(EVIDENCE_KEYS)})"))
    defaults = ev.get("defaults") or {}
    for k in defaults:
        if k not in cfg["defaults_inheritable"]:
            errs.append(Err(relpath, 1, "L1", "G",
                            f"defaults: may carry {cfg['defaults_inheritable']} only "
                            f"(d-defaults) -- '{k}' is a per-claim affirmation; move it "
                            "onto each claim"))
    if "review" in ev and not ISO_RE.match(str(ev["review"])):
        errs.append(Err(relpath, 1, "L1", "G",
                        "evidence.review must be an ISO date (re-verify-by)"))

    claims = parse_claim_items(body_lines, body_start, relpath, errs, cfg)
    default_src = "src" in defaults
    for c in claims:
        if c.kind_valid:
            check_claim(c, default_src, errs, cfg)
    return claims, errs, {"class": cls}


def check_claim(c, default_src, errs, cfg):
    """L4 per-kind matrix + L5 evidence asymmetry + L6 value validity."""
    f = c.fields
    where = (c.file, c.line)
    method, vdate = None, None

    # L6: v: parses as method [iso-date]
    if "v" in f:
        parts = f["v"].split()
        method = parts[0]
        if method not in cfg["methods"]:
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} v method '{method}' not in {cfg['methods']}"))
            method = None
        elif method == "unverified":
            if len(parts) > 1:
                errs.append(Err(*where, "L6", "G",
                                f"{label(c)} v: unverified carries no date -- there was "
                                "no verification event to date"))
        else:
            if len(parts) != 2 or not ISO_RE.match(parts[1]):
                errs.append(Err(*where, "L6", "G",
                                f"{label(c)} v: '{f['v']}' -- active methods fuse "
                                "method + ISO date (a verification is an EVENT): "
                                "v: ran-tool 2026-07-07"))
            else:
                vdate = parts[1]

    # L4: per-kind required/forbidden (the matrix is the semantic source of truth)
    if c.kind == "fact":
        if "v" not in f:
            errs.append(Err(*where, "L4", "G",
                            f"{label(c)} facts carry v: (how you know + when) -- record "
                            "the verification event or admit v: unverified"))
    elif c.kind == "decision":
        for req in ("date", "status"):
            if req not in f:
                errs.append(Err(*where, "L4", "G",
                                f"{label(c)} decisions are ratified, not verified -- "
                                "use date: + status: (proposed/accepted; superseded once "
                                "replaced)"))
                break
        if "v" in f:
            errs.append(Err(*where, "L4", "G",
                            f"{label(c)} v: is forbidden on decisions -- decisions are "
                            "ratified, not verified; use date: + status:"))
    elif c.kind == "procedure":
        if "v" not in f:
            errs.append(Err(*where, "L4", "G",
                            f"{label(c)} procedures carry v: = last-known-working "
                            "(method + date)"))
    elif c.kind == "lesson":
        for req in ("seen", "confirmed"):
            if req not in f:
                errs.append(Err(*where, "L4", "G",
                                f"{label(c)} lessons are validated by recurrence -- "
                                "evidence is seen: (count) + confirmed: (date), "
                                f"and '{req}' is missing"))
        for k in ("v", "conf"):
            if k in f:
                errs.append(Err(*where, "L4", "G",
                                f"{label(c)} {k}: is forbidden on lessons -- recurrence "
                                "(seen:/confirmed:) is the evidence, not verification"))

    # L5: evidence asymmetry (fact-scoped full force -- spec SS7; matrix wins)
    if c.kind == "fact" and method:
        if method in cfg["verified_grades"]:
            if "src" not in f and not default_src:
                errs.append(Err(*where, "L5", "G",
                                f"{label(c)} v is '{method}' but 'src' is missing -- "
                                "verified-grade claims REQUIRE a source (evidence "
                                "asymmetry; add src: or downgrade v: to unverified)"))
            if "conf" not in f:
                errs.append(Err(*where, "L5", "G",
                                f"{label(c)} v is '{method}' but 'conf' is missing -- "
                                "verified-grade claims REQUIRE a confidence (GRADE-4: "
                                f"{'/'.join(cfg['confs'])})"))
        else:  # unverified must be visibly naked (explicit keys only)
            for k in ("src", "conf"):
                if k in f:
                    errs.append(Err(*where, "L5", "G",
                                    f"{label(c)} v: unverified must be BARE -- either "
                                    f"verify (upgrade v:) or drop {k}: (bare admission "
                                    "is visibly bare)"))
    # universal: deprecated needs its tombstone reason (any kind)
    if f.get("status") == "deprecated" and "reason" not in f:
        errs.append(Err(*where, "L5", "G",
                        f"{label(c)} status: deprecated requires reason: -- the "
                        "tombstone must say why, so nobody re-adds it"))
    if "reason" in f and f.get("status") != "deprecated":
        errs.append(Err(*where, "L4", "G",
                        f"{label(c)} reason: rides only with status: deprecated -- "
                        "for decision rationale use why:"))

    # L6: remaining value validity
    today = date.today().isoformat()
    for k in ("date", "confirmed"):
        if k in f:
            if not ISO_RE.match(f[k]):
                errs.append(Err(*where, "L6", "G",
                                f"{label(c)} {k}: must be an ISO date"))
            elif f[k] > today:
                errs.append(Err(*where, "L6", "G",
                                f"{label(c)} {k}: {f[k]} is in the future -- event "
                                "dates record what happened"))
    if vdate and vdate > today:
        errs.append(Err(*where, "L6", "G",
                        f"{label(c)} v: date {vdate} is in the future"))
    if "until" in f:
        if not ISO_RE.match(f["until"]):
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} until: must be an ISO date (expiry)"))
        elif vdate and f["until"] <= vdate:
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} until: must be strictly later than the "
                            f"v: date ({vdate})"))
    if "conf" in f and f["conf"] not in cfg["confs"]:
        errs.append(Err(*where, "L6", "G",
                        f"{label(c)} conf '{f['conf']}' not in GRADE-4 {cfg['confs']}"))
    if "seen" in f and (not f["seen"].isdigit() or int(f["seen"]) < 1):
        errs.append(Err(*where, "L6", "G",
                        f"{label(c)} seen: must be a positive integer"))
    if "status" in f:
        st = f["status"]
        if st not in cfg["status_enum"]:
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} status '{st}' not in {cfg['status_enum']} "
                            "(implicit value is active -- omit the key)"))
        elif st in ("proposed", "accepted") and c.kind != "decision":
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} status: {st} is the decision ratification "
                            "lifecycle -- not valid on a " + c.kind))
        elif st == "promoted" and c.kind != "lesson":
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} status: promoted marks a lesson lifted to the "
                            "always-on layer -- not valid on a " + c.kind))
        if st == "superseded" and "superseded-by" not in f:
            errs.append(Err(*where, "L6", "G",
                            f"{label(c)} status: superseded requires superseded-by: "
                            "(who replaced it)"))


# ---------------------------------------------------------------- corpus checks

def chain_head(claim, by_id):
    """Follow superseded-by: links from `claim` to the claim nothing has replaced yet."""
    node, seen = claim, set()
    while node.fields.get("superseded-by") and node.fields.get("id") not in seen:
        seen.add(node.fields.get("id"))
        nxt = by_id.get(node.fields["superseded-by"])
        if nxt is None:
            break
        node = nxt
    return node


# Round 4, W6 (the round-3 check's V19, and L4's "related"): what an id collision's L8 line advises. It said "run
# `kb-lint fix` to assign fresh ids", but a fix assigns ids only to id-less claims, so following it changed nothing in
# any context -- and in hook context it named the plain command, which has no working-tree rule and can sweep another
# session's draft into the commit. hook_hints() swaps in the hook-context form.
DUP_ID_HINT = ("ids must be corpus-unique, and a fix never changes an id that is already set: remove the `id:` from "
               "the claim that should get a new one, then run `kb-lint fix` to mint a fresh one (a link naming that "
               "id will then mean the claim that kept it)")
DUP_ID_HOOK_HINT = ("ids must be corpus-unique, and a fix never changes an id that is already set: remove the `id:` "
                    "from the claim that should get a new one and stage that file, then run `kb-lint fix --changed "
                    "--hook` to mint a fresh one and stage exactly what it names (a link naming that id will then "
                    "mean the claim that kept it)")


HOOK_FIX = "`kb-lint fix --changed --hook`"


def one_file_for_both(cfg, one, other):
    """The name by which the disk lists the file, where git holds these two names, given from the config's folder, and this
    disk has one file for both; or None. So it is for the two names of the claims folder (claims_folder), and for any other
    pair that the disk writes in one way: two that differ in capitals, `ss` and `ß` on a Mac's disk, or a short name of
    Windows. That can be a third name: in a clone, a folder and a file in it can each go by the name of another one of the
    two. Two hard links, or a linked folder beside its target, are two names that the disk lists, and so two files."""
    written = folder_as_written(cfg["dir"], one)
    typed = cfg.get("kb_path_too")
    for listed, second in ((one, other), (other, one)):
        rest = below(typed, second) if typed else None
        if rest and rest == below(cfg["kb_path"], listed):
            return written
    alike = one != other and written == folder_as_written(cfg["dir"], other)
    return written if alike and os.path.lexists(cfg["dir"] / written) else None


def dup_id_hint(cfg, one, other):
    """What the line about an id that is found twice, in these two files, advises. Where this disk has one file for both
    (one_file_for_both), none should get a new id: it is one claim, or git holds two texts that both have it. No command
    is named then. The claims can lie in the disk's file, in what is staged and in what was committed under either name,
    and on the other side of a merge, and a fixed order of steps that does not lose one of them was not found."""
    listed = one_file_for_both(cfg, one, other)
    if listed is None:
        return DUP_ID_HINT
    held = list(dict.fromkeys((one, other, listed)))
    said = dict(zip(held, each_told_apart(held)))
    return (f"give no claim a new id: this disk has one file for both names, {said[one]} and {said[other]}, and lists it as "
            f"{said[listed]}. Git may hold several texts of it, each with claims that the others lack. Do not stage "
            f"or commit before you have a copy of each of them outside the repository: see {TWO_NAMES_PART} in the plugin's "
            "README, which says where they lie")


def hook_hints(errs):
    """In hook context, every finding's remedy names the hook-mode fix: an id collision's L8 line takes
    DUP_ID_HOOK_HINT (round 4, W6), and every other `kb-lint fix` becomes `kb-lint fix --changed --hook` (round 5,
    X4 = the round-4 check's K4-6). The plain fix has no working-tree rule, so it can write into a file that holds
    another session's draft. Applied by `check --changed --hook` and by `fix --changed --hook` alike."""
    for e in errs:
        if DUP_ID_HINT in e.msg:
            e.msg = e.msg.replace(DUP_ID_HINT, DUP_ID_HOOK_HINT)
        e.msg = e.msg.replace("`kb-lint fix`", HOOK_FIX)
    return errs


def corpus_checks(all_claims, errs, cfg, pool=None):
    """L7 referential integrity + L8 id uniqueness, corpus-wide.

    `all_claims` is the REPORT set: the claims of the files the caller named or staged --
    every error is about one of them. `pool` is the RESOLUTION set: every other claim in
    the corpus, which links may point at and ids may collide with, but which is never
    reported here (issue 73, ruling R3 of 2026-09-24: resolve corpus-wide in every check;
    keep the gate on the touched/staged set). A link whose target lives in another file is
    therefore a link, not a dangling id; a link to an id that exists nowhere still gates.

    Supersession (issue 70, rulings R1/R2; issue 74): a claim that carries a back-link but
    reads any status other than superseded is a FIXABLE finding -- the flip is entailed by
    the link and `fix` writes it, unless that back-link is itself refused, dangling or
    self-referential (then nothing is flipped). The link shapes below are GATING on the
    LINKING claim, raised here so the fixer never writes onto their target:
      - superseding a deprecated claim, whether or not the pair is complete (a tombstone has
        no successor); likewise a deprecated claim that carries superseded-by: itself, since
        completing that pair would write exactly the refused link;
      - superseding a claim another claim already supersedes: with a back-link the message
        names the chain head; with none, every claim linking to that target gates (S1), and
        so does the mirror, two claims naming one successor that links back to neither
        (a single-valued key cannot hold a fork). The second link is looked for in the pool
        as well as the report set, so a fork is seen whichever file its other end lives in.
    """
    by_id = {}
    flagged = set()   # ids whose FIRST claim has already been reported (A2)
    for c in all_claims:
        kid = c.fields.get("id")
        if not kid:
            errs.append(Err(c.file, c.line, "L8", "F",
                            f"[{c.kind}] claim has no id -- run `kb-lint fix` to assign "
                            "one (beads-style, never hand-typed)", fix=("id", c)))
            continue
        if not cfg["id_format"].match(kid):
            errs.append(Err(c.file, c.line, "L8", "G",
                            f"id '{kid}' does not match the id format "
                            f"({cfg['id_format'].pattern})"))
        if kid in by_id:
            o = by_id[kid]
            # A2: flag BOTH claims, not only the later one. Only the second was
            # reported, so kb_query tainted only the second and served the FIRST with a
            # clean label -- which of two claims sharing an id reached the consumer was
            # decided by sorted(rglob) file order, silently, at read time. Erroring on
            # both makes an ambiguous id serve NOTHING rather than something arbitrary.
            if kid not in flagged:
                errs.append(Err(o.file, o.line, "L8", "G",
                                f"id '{kid}' is also used at {c.file}:{c.line} -- "
                                + dup_id_hint(cfg, o.file, c.file)))
                flagged.add(kid)
            errs.append(Err(c.file, c.line, "L8", "G",
                            f"id '{kid}' already used at {o.file}:{o.line} -- " + dup_id_hint(cfg, c.file, o.file)))
        else:
            by_id[kid] = c
    for p in pool or ():
        kid = p.fields.get("id")
        if not kid or not cfg["id_format"].match(kid):
            continue
        if kid in by_id:
            c = by_id[kid]
            if c in all_claims:   # a NAMED claim collides with one in a file not named
                errs.append(Err(c.file, c.line, "L8", "G",
                                f"id '{kid}' already used at {p.file}:{p.line} -- "
                                + dup_id_hint(cfg, c.file, p.file)))
            continue              # first-wins among pool claims; their own check reports them
        by_id[kid] = p

    # Who links to each target, over the report set AND the pool: a fork onto a target that
    # carries no back-link is visible only here, and its second link may live in a file the
    # caller did not name (A3, S1 of the 2026-09-24 build review).
    linkers = {}
    for c in list(all_claims) + list(pool or ()):
        for key in ("supersedes", "superseded-by"):
            if c.fields.get(key):
                linkers.setdefault((key, c.fields[key]), []).append(c)

    for c in all_claims:
        cid = c.fields.get("id")
        sb_refused = False    # the claim's own superseded-by: is refused, dangling or self (A4)
        for key, recip in (("supersedes", "superseded-by"),
                           ("superseded-by", "supersedes")):
            tgt = c.fields.get(key)
            if not tgt:
                continue
            refuse = key == "superseded-by"
            if tgt == cid:
                errs.append(Err(c.file, c.line, "L7", "G",
                                f"{label(c)} self-supersession -- a claim cannot "
                                f"{key.replace('-', ' ')} itself"))
                sb_refused |= refuse
                continue
            other = by_id.get(tgt)
            if other is None:
                errs.append(Err(c.file, c.line, "L7", "G",
                                f"{label(c)} {key} target '{tgt}' not found in corpus "
                                "-- link to an existing claim id (retire, never delete)"))
                sb_refused |= refuse
                continue
            existing = other.fields.get(recip)
            # The refusals come BEFORE the id guard: a candidate at the write path has no id
            # yet (it is assigned after the append), and must still be refused here. The two
            # tombstone refusals come before the pair-complete check too, so a complete legacy
            # pair onto a deprecated claim is refused like a new link (A10).
            if key == "supersedes" and other.fields.get("status") == "deprecated":
                errs.append(Err(c.file, c.line, "L7", "G",
                                f"{label(c)} supersedes '{tgt}', which is deprecated "
                                "(never-true) -- a tombstone has no successor: write the "
                                "corrected claim WITHOUT a link, and leave the tombstone"))
                continue
            if key == "superseded-by" and c.fields.get("status") == "deprecated":
                errs.append(Err(c.file, c.line, "L7", "G",
                                f"{label(c)} is deprecated but carries superseded-by: {tgt} -- a "
                                "tombstone has no successor: remove superseded-by: here (and any "
                                f"supersedes: {cid or 'link'} on {tgt}); the tombstone stays"))
                sb_refused = True
                continue
            if cid and existing == cid:
                continue          # the pair is complete
            if existing:          # the target already links to a DIFFERENT claim
                if key == "supersedes":
                    head = chain_head(other, by_id).fields.get("id", existing)
                    errs.append(Err(c.file, c.line, "L7", "G",
                                    f"{label(c)} supersedes '{tgt}', which is already "
                                    f"superseded by {existing} -- a claim has one successor: "
                                    f"supersede the chain head {head} instead"))
                else:
                    errs.append(Err(c.file, c.line, "L7", "G",
                                    f"{label(c)} superseded-by '{tgt}', but {tgt} supersedes "
                                    f"{existing} -- a claim supersedes one claim: correct "
                                    "the link on one side"))
                sb_refused |= refuse
                continue
            others = [o for o in linkers.get((key, tgt), ()) if o is not c]
            if others:            # a fork onto a target that links back to none of them (S1)
                names = ", ".join(o.fields.get("id") or f"the id-less claim at {o.file}:{o.line}"
                                  for o in others)
                if key == "supersedes":
                    errs.append(Err(c.file, c.line, "L7", "G",
                                    f"{label(c)} supersedes '{tgt}', and so does {names} -- a "
                                    f"claim has one successor and {tgt} links back to none of "
                                    "them: keep one link, and make the other supersede the "
                                    "claim that replaced it"))
                else:
                    errs.append(Err(c.file, c.line, "L7", "G",
                                    f"{label(c)} superseded-by '{tgt}', and so is {names} -- a "
                                    f"claim supersedes one claim and {tgt} links back to none of "
                                    "them: correct the link on one side"))
                sb_refused |= refuse
                continue
            if not cid:
                continue          # its own id is assigned first; the reciprocal follows
            errs.append(Err(other.file, other.line, "L7", "F",
                            f"{label(other)} missing reciprocal {recip}: {cid} -- run "
                            "`kb-lint fix`", fix=("reciprocal", other, recip, cid)))
        sb = c.fields.get("superseded-by")
        st = c.fields.get("status")
        if sb and st not in ("superseded", "deprecated") and not sb_refused:
            errs.append(Err(c.file, c.line, "L7", "F",
                            f"{label(c)} carries superseded-by: {sb} but reads status: "
                            f"{st or 'active'} -- superseded is entailed by the link; run "
                            "`kb-lint fix`", fix=("status", c)))
        tgt = c.fields.get("promoted-to")
        if tgt and cfg["id_format"].match(tgt) and tgt not in by_id:
            errs.append(Err(c.file, c.line, "L7", "G",
                            f"{label(c)} promoted-to target '{tgt}' not found in corpus"))
        # (non-id promoted-to targets are always-on-layer paths; existence is not
        #  gated in v0.1 -- promotion mechanics land at P3)

    # supersession cycles (self-loops already caught above)
    edges = {c.fields["id"]: c.fields["supersedes"] for c in all_claims
             if c.fields.get("id") and c.fields.get("supersedes")}
    for start in edges:
        seen, node = set(), start
        while node in edges and node not in seen:
            seen.add(node)
            node = edges[node]
        if node in seen:
            c = by_id[start]
            errs.append(Err(c.file, c.line, "L7", "G",
                            f"{label(c)} supersession cycle detected through "
                            f"{sorted(seen)}"))
            break


# ---------------------------------------------------------------- targets & report

_NAMED_AS_NOT_READ = set()   # what leave_out_foreign has said in this run, so it says it once
_PLACE_NOT_FOUND_OUT = set()   # those of them that may be the knowledge base's own (whole_or_1, refuse_commit)


def leave_out_foreign(cfg, files, from_index=False):
    """`files` without those that a link takes out of the knowledge base: the place as written lies
    inside the config's folder, and the place it leads to does not. Such a file is not this
    knowledge base's own, so it must not be served, listed or written as if it were. The border is
    the config's folder, the one check_file draws, so a link to another folder beside the claims is
    followed as before. Both sides are resolved: a knowledge base opened through a link to its whole
    folder is still itself. Both are written as the disk writes them, since a link's text can name a folder
    in other capitals than the folder has.

    The resolving is strict. Without that, a path that cannot be followed comes back as far as it
    got, which can look as if it lay inside; here it is left out, because it cannot be shown to be.
    What is resolved is the file. With `from_index` the files are named by git's index, which can hold
    one that is gone from the disk: then it is the nearest part of the path that is there, the config's
    folder at the latest. A link that leads nowhere is there, so a file behind it is left out.

    Each file left out is named once a run on stderr, also under --quiet, by its place in the
    knowledge base and without the place it leads to. The exit status is what it would be if the
    file were not there, but for two cases: `check` does not pass when it could not be found out where
    a file leads (whole_or_1), and with --changed --hook `check` and `fix` refuse a commit that holds a
    file left out here (refuse_commit). A path that itself lies outside is kept: check_file refuses it."""
    root = place(cfg["dir"])
    kept = []
    for f in files:
        try:
            name = f.relative_to(cfg["dir"]).as_posix()
        except ValueError:
            kept.append(f)
            continue
        there = f
        while from_index and there != cfg["dir"] and not os.path.lexists(there):
            there = there.parent
        try:
            why = "" if on_disk(there.resolve(strict=True)).is_relative_to(root) else (
                "a link takes it out of the knowledge base's folder")
        except (OSError, RuntimeError):   # RuntimeError: a loop of links, on some Pythons
            why = "where it leads could not be found out"
            _PLACE_NOT_FOUND_OUT.add(name)
        if not why:
            kept.append(f)
        elif name not in _NAMED_AS_NOT_READ:
            _NAMED_AS_NOT_READ.add(name)
            print(f"kb-lint: {name} was NOT READ -- {why}", file=sys.stderr)
    return kept


def say_on_stderr(*lines):
    for line in lines:
        print("kb-lint: " + line, file=sys.stderr)


def whole_or_1(status, under_hook=False):
    """The exit status of a `check` that would end with `status`: 1 in place of 0 when it could not be
    found out where a file leads. Such a file may be the knowledge base's own, so a check that did not read it must
    not pass. As a rule a link is the cause, one that leads nowhere or in a circle. A check without --hook, which reads
    the disk, can also meet a path that is too long for Windows. A file that a link takes out does not count.

    `under_hook` is for --changed --hook. A staged file of that sort was refused before (refuse_commit), so
    these were committed earlier, and the way out is printed. In a whole commit the index holds of them what the
    last commit holds, so `git rm --cached` loses no staged text. For `git commit -- <paths>` git gives the hook an
    index of its own, made from the last commit and these paths. A newer text that is staged of such a file is not
    in it, so it was not refused, and `git rm --cached` would lose it: a copy comes first. And the file is in that index
    again after it was taken out of the other one, unless it is among the paths and the disk has nothing under its name:
    then git takes it out there too, and whatever else is staged stays out of the commit."""
    if not _PLACE_NOT_FOUND_OUT:
        return status
    say_on_stderr(f"{len(_PLACE_NOT_FOUND_OUT)} of the files named above could not be read, so this "
                  "check is not whole")
    if under_hook:
        say_on_stderr(*said("For each file of which it is said above that where it leads could not be found out, and for "
                            "no other: mend the link. A drive may not be connected, or a folder may have moved. If the "
                            "claims in the file are yours, that is the way that keeps them."),
                      *said("The other way is to take the file out of git. That leaves this disk alone, but the file "
                            "goes from every other clone at its next pull. A newer text of it that is staged goes "
                            "too. If there is one, first keep a copy of it, in the folder that holds .kb-lint.yml:"),
                      *KEEP_A_COPY, "Then:",
                      '    git --literal-pathspecs rm --cached -- "<file>"',
                      *said("If git refuses that because of the staged content, put -f behind --cached once the copy "
                            "is out of the repository. Call both lines for each such file. When all are out, commit "
                            "without paths and without -a. That takes everything that is staged, so stage first (git "
                            "add) what you had named by its path."),
                      *said("If something is staged that belongs to another commit, commit by paths, and name each file "
                            "that you took out beside your own, or the commit is refused again: `git "
                            "--literal-pathspecs commit -- \"<your file>\" \"<file>\"`. The rest stays staged. That works "
                            "for a file behind a linked folder. Where something stands at the file's own place, that does "
                            "not work, and the other work goes into this commit."))
    return status or 1


def said(words):
    """A text for say_on_stderr, as lines of one width. No line but the first begins with the word git, so that none
    looks like one to be called, and a command between backticks stays on one line."""
    words = re.sub("`[^`]+`", lambda found: found.group().replace(" ", "\0"), words).replace(" git ", "\0git ")
    lines = textwrap.wrap(words, 74, break_long_words=False, break_on_hyphens=False)
    return [line.replace("\0", " ") for line in lines]


# What PowerShell takes for a single quote and for a double one.
SINGLE_QUOTES, DOUBLE_QUOTES = "'\u2018\u2019\u201a\u201b", '"\u201c\u201d\u201e'


def as_git_reads(name):
    """The name as it reaches git from Git Bash. That shell takes what follows `=/` for a place of its own and puts its
    folder in front; git on Windows takes `\\` as `/`."""
    return name.replace("=/", "=\\") if sys.platform == "win32" else name


def in_quotes(name):
    """The name between quotes that carry it to git unchanged in Git Bash, in PowerShell 7 and in the shells of other
    systems, or None where no quotes do, or where it holds what does not show."""
    if not (name.isprintable() and is_utf_8(name)):
        return None
    name = as_git_reads(name)
    if not set(name) & set("$`!\\" + DOUBLE_QUOTES):
        return f'"{name}"'
    return None if set(name) & set(SINGLE_QUOTES) else f"'{name}'"


def for_each_shell(name):
    """[(a shell, the name as it has to be written there)], for a name that in_quotes has none for."""
    name, plain = as_git_reads(name), name.isprintable() and is_utf_8(name)
    if plain:
        bash = "'" + name.replace("'", "'\\''") + "'"
        powershell = "'" + re.sub(f"([{SINGLE_QUOTES}])", r"\1\1", name) + "'"
    else:       # a character that does not show, by its number
        bash = "$'" + "".join(
            "\\" + ch if ch in "'\\" else ch if ch.isprintable() else
            "".join(f"\\x{byte:02x}" for byte in ch.encode("utf-8", "surrogateescape")) for ch in name) + "'"
        powershell = '"' + "".join("`" + ch if ch in "$`" + DOUBLE_QUOTES else ch if ch.isprintable() else
                                   f"`u{{{ord(ch):x}}}" for ch in name) + '"'
    return [("Git Bash" if sys.platform == "win32" else "a POSIX shell", bash)] + (
        [("PowerShell", powershell)] if is_utf_8(name) else [])


def git_lines(commands, name):
    """The lines that show each of these commands of git's with this name behind it, ready to be copied. Each acts on
    exactly this name in Git Bash and in PowerShell. Where no quotes do that, no line is shown, but why, and how the
    name is written in each of the two. No command line on Windows can carry a name that is not UTF-8: it gets a
    pattern (as_a_pattern), but for `update-index`, which takes none."""
    quoted = in_quotes(name)
    if quoted:
        return [f"    {command} -- {quoted}" for command in commands]
    if not is_utf_8(name) and "update-index" not in commands[0]:
        each = " and then ".join(f'`{command.replace(" --literal-pathspecs", "")} -- "{as_a_pattern(name)[0]}"`'
                                 for command in commands)
        return said(f"No line is printed for {shown(name)}, whose name is not UTF-8. Call {each} for it: each [^ -~] "
                    "stands for one byte that cannot be typed, so look first whether another file fits that too.")
    why = "holds what does not show" if not name.isprintable() else (
        "has signs that no quotes carry unchanged through Git Bash and PowerShell alike")
    return [*said(f"No line is printed for {shown(name)}, because that name {why}. Call "
                  + " and then ".join(f"`{command}`" for command in commands)
                  + " for it yourself, with ` -- ` and the name behind it. The name is written so:"),
            *(f"    in {shell}: {form}" for shell, form in for_each_shell(name))]


HOW_TO_QUOTE = ("Put a name that holds a $, a backtick, a ! or a curly double quote between single quotes, since a "
                "shell can change it between double ones. One with an apostrophe and none of these signs stays between "
                "the double ones; for one that holds both see the plugin's README.")


def is_a_link(path):
    """Whether this entry of the disk is itself a link: a symbolic one, or a junction, of which islink() says no."""
    try:
        found = os.lstat(path)
    except (OSError, ValueError):
        return False
    return (stat.S_ISLNK(found.st_mode)
            or getattr(found, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", None))


def places_of_links(cfg, names):
    """{place: whether a link stands there} for the files that were left out. The place is the first part of the file's
    path, from the config's folder down, that is a link; without one on the path it is the file itself."""
    places = {}
    for name in sorted(names, key=in_order):
        parts = name.split("/")
        link = next((one for one in ("/".join(parts[:end]) for end in range(1, len(parts) + 1))
                     if is_a_link(cfg["dir"] / one)), None)
        places[link or name] = link is not None
    return places


# What git can be about to end, by the name it keeps for the other side: what it is called, the two sides for
# `git merge-tree`, the command that ends it, and the oldest git that has that line. `~1` and not `^`, which a
# shell of Windows takes for itself.
ENDINGS = {
    "MERGE_HEAD": ("a merge", "HEAD MERGE_HEAD", "git commit", "2.38"),
    "CHERRY_PICK_HEAD": ("a cherry-pick", "--merge-base=CHERRY_PICK_HEAD~1 HEAD CHERRY_PICK_HEAD",
                         "git cherry-pick --continue", "2.40"),
    "REVERT_HEAD": ("a revert", "--merge-base=REVERT_HEAD HEAD REVERT_HEAD~1", "git revert --continue", "2.40"),
    "REBASE_HEAD": ("a rebase", "--merge-base=REBASE_HEAD~1 HEAD REBASE_HEAD", "git rebase --continue", "2.40"),
}


UNTOLD_STOP = "a rebase has stopped, and it cannot be told whether the commit at which it stopped is made already"
A_FILE_IN_THE_WAY = ("If the rebase stopped because a file that git does not know lies in the way, and not at a conflict, "
                     "{} from git merge-tree on do not fit. Then do not end or undo anything before the link is "
                     "away, and go by the point of the plugin's README that begins \"A rebase that stopped because a "
                     "file that git does not know lies in the way\".")


def is_an_older_rebase(cfg):
    """Whether a rebase of the older kind, `git rebase --apply`, is under way. It does not take up again a commit that a
    file in the way has stopped, and the signs it keeps do not tell that stop from a conflict (stopped_rebase).
    `git am` keeps a folder of the same name, with a file `applying` in it."""
    rc, out = run_git(cfg["dir"], "rev-parse", "--git-path", "rebase-apply", names=True)
    folder = cfg["dir"] / re.sub(r"\r?\n\Z", "", out)
    return rc == 0 and folder.is_dir() and not (folder / "applying").exists()


def being_ended(cfg):
    """(the name in ENDINGS of what is being ended, or None; why it cannot be said which lines fit, or None). For an
    ordinary commit both are None.

    REBASE_HEAD stays behind when a rebase has ended, so it counts only while git keeps a folder for a rebase.
    `git am` keeps one of the same name, with a file `applying` in it. And it is there at a stop of a rebase that ends
    no conflict too (stopped_rebase)."""
    cwd, there = cfg["dir"], []
    unasked = "it could not be found out whether git is in the middle of a merge or the like"
    for name in ENDINGS:
        rc, _out = run_git(cwd, "rev-parse", "--verify", "--quiet", name)
        if rc not in (0, 1):
            return None, unasked
        there += [name] if rc == 0 else []
    rc, out = run_git(cwd, "rev-parse", "--git-path", "rebase-merge", "--git-path", "rebase-apply", "--git-path",
                      "MERGE_HEAD", "--git-path", "MERGE_MSG", names=True)
    paths = [cwd / one for one in re.split(r"\r?\n", out)[:-1]]
    if rc != 0 or len(paths) != 4:
        return None, unasked
    merging, applying, merged, message = paths
    if (applying / "applying").exists():
        return None, "a `git am` is being ended"
    if "REBASE_HEAD" in there and not (merging.is_dir() or applying.is_dir()):
        there.remove("REBASE_HEAD")
    if len(there) > 1:
        return None, "more than one thing is being ended: git has " + " and ".join(there)
    if there == ["REBASE_HEAD"]:
        conflict = stopped_rebase(cwd, merging, applying, message)
        if conflict is None:
            return None, UNTOLD_STOP
        there = there if conflict else []
    if not there:
        return None, None
    if there == ["MERGE_HEAD"]:
        try:
            sides = len(merged.read_text(encoding="utf-8").split())
        except (OSError, UnicodeDecodeError):
            return None, unasked
        return ("MERGE_HEAD", None) if sides == 1 else (None, "a merge of more than two branches is being ended")
    rc, out = run_git(cwd, "rev-list", "--parents", "-n", "1", there[0])
    if rc != 0:
        return None, unasked
    if len(out.split()) != 2:
        return None, f"{ENDINGS[there[0]][0]} of a commit that has not exactly one parent is being ended"
    return there[0], None


def stopped_rebase(cwd, merging, applying, message):
    """Whether a rebase has stopped at a conflict that is not ended yet: False where it stopped to edit a commit, which
    is made then, and None where that cannot be told. As git was seen to do it: at a conflict it keeps the message of
    the commit to come, and a plain `git reset` takes that away as a commit does. A `git cherry-pick --no-commit` in the
    same stop keeps one anew, and that one is the picked commit's: at the conflict it begins with what the rebase keeps in
    `rebase-merge/message`. Where that is empty it tells nothing, since every text begins so. A pick of a commit with the
    same message that conflicts in the same files is told by the merge itself (the_stopped_merge). At a stop to edit git
    keeps `amend` alone, at a squash in conflict `message-squash` beside it. The older kind of rebase keeps no message, but
    the id that HEAD had when it stopped. HEAD has it after a `git reset --hard` and a pick as well, so the merge made last
    must not be another one: it is that of the stopped commit, or there is none. Then a reset has taken it away, or none was
    made at all: a file that git does not know lies in the way, or the last command made none, such as a pick with a
    strategy of its own. What such a command brought is not told by the signs, but by the message (way_out_of_a_merge)."""
    if not merging.is_dir():
        rc, head = run_git(cwd, "rev-parse", "--verify", "--quiet", "HEAD")
        try:
            stopped_at = (applying / "abort-safety").read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            return None
        if rc != 0 or head.strip() != stopped_at:
            return None
        rc, _out = run_git(cwd, "rev-parse", "--verify", "--quiet", "AUTO_MERGE")
        return True if rc == 1 or the_stopped_merge(cwd, merging) else None
    to_edit = (merging / "amend").exists() and not (merging / "message-squash").exists()
    if not message.exists():
        return False if to_edit else None
    if to_edit:
        return None
    try:
        kept = (merging / "message").read_bytes().rstrip()
        alike = kept and message.read_bytes().startswith(kept)
    except OSError:
        return None
    return True if alike and the_stopped_merge(cwd, merging) else None


def the_stopped_merge(cwd, merging):
    """Whether the merge that git made last here is that of the stopped commit onto HEAD, which the lines for a rebase make
    once more. Git keeps its tree as AUTO_MERGE, with the marks in the files in conflict, until a commit or a reset; a
    later pick puts its own there. HEAD tells less: a line `exec` or the user can have made it before the conflict. The
    lines that begin and end a conflict name the commits, and not alike in the two trees, so they do not count. False
    where that cannot be told, as with a strategy that keeps no such tree. The older kind of rebase merges in a way of its
    own: where that gives another tree (it can mend blanks, and it follows a renamed file or folder in another way), or
    where it stopped without a merge and the tree is that of an earlier stop, the answer is False too."""
    options = merging / "strategy_opts"     # what `-X` gave, each between double quotes
    try:
        given = shlex.split(options.read_text(encoding="utf-8")) if options.exists() else []
    except (OSError, ValueError):
        return False
    rc, out = run_git(cwd, "merge-tree", "--write-tree", *("-X" + one.lstrip("-") for one in given),
                      *ENDINGS["REBASE_HEAD"][1].split(), names=True)
    if rc not in (0, 1):
        return False
    rc, others = run_git(cwd, "diff-tree", "-r", "-p", "--no-ext-diff", "--no-textconv", "-I", "^[<>|]{7,} ",
                         out.partition("\n")[0], "AUTO_MERGE", "--", as_bytes=True)
    return rc == 0 and not others


def taken_out_beside(cfg, places):
    """The topic files that the commit takes out of git and that do not lie below one of these places, or None where
    git could not be asked. A file that was moved into a linked folder is one of them under its old name."""
    rc, out = run_git(cfg["dir"], "diff", "--cached", "--name-only", "-z", "--diff-filter=D", "--no-renames",
                      names=True)
    if rc != 0:
        return None
    return [name for name in out.split("\0") if in_claims_folder(cfg, name) and is_topic_file(name)
            and not any(name == one or name.startswith(one + "/") for one in places)]


OWN_FILE_FOR_A_LINK = "Git holds a link under this name. To have your own file there instead:"


def own_file_for_a_link(place):
    """The lines that put an ordinary file in the place of a link that git holds. A plain `git add` is not enough:
    where the disk has no links git keeps the entry as a link, and the user's claims would be the link's text."""
    return [*git_lines(["git --literal-pathspecs rm --cached -f"], place),
            *said("Take the link away if the disk has one, put your file in its place, then:"),
            *git_lines(["git --literal-pathspecs add"], place)]


MERGE_PART = '"A commit refused in the middle of a merge"'
LIST_WHAT_IS_STAGED = "git -c core.quotePath=false --literal-pathspecs diff --cached --name-only --diff-filter=d"
KEEP_A_COPY = ['    git --literal-pathspecs checkout-index --temp -- "<file>"',
               *said("That writes it under a name that it prints (.merge_file_...). Move that copy out of the "
                     "repository before the next git add. " + HOW_TO_QUOTE)]
OWN_FOLDER_ASIDE = ("If you moved the own folder or file aside, it is your copy, and it has to lie outside the "
                    "repository: inside it git add stages it like any other file, and its claims would count twice. "
                    "If that has happened, move it out and call `git --literal-pathspecs rm -r --cached -- "
                    "\"<copy>\"`.")


def way_out_of_a_commit(places, gone):
    """Where nothing is being ended: what was staged at each place goes back to what the last commit holds. By the
    place and not by the file, since `git add .` stages the deletion of every own file that a linked folder hides."""
    lines = [*said("To leave out what came through the link, call these lines in the folder that holds "
                   ".kb-lint.yml. If a staged text is nowhere else, first keep a copy of it:"),
             *KEEP_A_COPY, "Then:"]
    for one in places:
        lines += git_lines(["git --literal-pathspecs reset"], one)
    lines += said("Everything staged below that name goes with the line, whether it is named here or not, and git then "
                  "holds there what the last commit holds. No file on the disk changes, but the staged text goes.")
    lines += said("If the staged changes came from git merge --squash, a --no-commit or git stash pop, this line "
                  f"also drops what they brought there. Then do not commit yet: {MERGE_PART} in the plugin's README "
                  "says how git brings it in again. Do not stage a copy that is older than they are.")
    lines += said(OWN_FOLDER_ASIDE)
    if gone:
        lines += said("This commit also takes the topic files named in the next lines out of git. If you moved one to "
                      "where the link leads, move it back to its old name now, before the next git add: that would "
                      "stage the deletion alone, and nothing would be said. Then call its line, which keeps the file "
                      "in git, and stage the file again if you edited it. Leave the line out only if you mean to "
                      "delete or rename the file.")
        for one in gone:
            lines += git_lines(["git --literal-pathspecs reset"], one)
    return lines + said("Then commit again without -a and without paths: with them git can stage it again. A file that "
                        "was mended or put in the place of the link has to be staged again (git add) before you "
                        "commit.")


def take_a_link_away(places):
    """How the links at these places are taken away, and not what they lead to, in either sort of shell. PowerShell
    reads a name as a pattern unless it is told not to, and Git Bash's rmdir does not take a junction."""
    forms = [[in_quotes(one)] * 2 if in_quotes(one) else [form for _shell, form in for_each_shell(one)]
             for one in places]
    return [*said("Take the link itself away, not what is in it: while it is there, the next lines write through "
                  "it, into what it leads to. In Git Bash and other shells that are not PowerShell:"),
            *(f"    rm -- {bash}" for bash, _powershell in forms), "In PowerShell:",
            *(f"    Remove-Item -LiteralPath {powershell}" for _bash, powershell in forms),
            *said("From then on this check does not see what came through the link, and passes a commit that holds it: "
                  "so do not stop before the last step. " + OWN_FOLDER_ASIDE)]


def way_out_of_a_merge(cfg, head, places, gone):
    """Where a merge, a cherry-pick, a revert or a rebase is being ended. A reset to the last commit would drop the
    other branch's change, and git no longer has the merged text once `git add` has staged the one from behind the
    link. So git makes the merge once more, beside the index, and the place is taken from there. What any other command
    brought to the place is not in that merge. What git merges, as merge --squash, a --no-commit and a stash do, comes back
    when the command is called once more at the end, and not before, since a second tree for the same place would take out
    what the first one brought. `git checkout <branch> -- <file>` and `git restore --source` merge nothing: called once
    more they write the whole file over, so what is wanted of it is taken by hand, at the end too."""
    what, sides, end, oldest = ENDINGS[head]
    linked = [one for one, link in places.items() if link]
    steps = []
    if gone:
        steps.append([*said("This commit also takes these topic files out of git. If you moved one to where the link "
                            "leads, move it back to its old name now: the next step takes the link away, and the file "
                            "behind it may be the only one."),
                      *(f"    {shown(one)}" for one in gone)])
    if linked:
        steps.append(take_a_link_away(linked))
    lines = said("The step after this one writes the place anew, in git and on the disk. What you resolved or "
                 "edited there by hand is then only in a copy that you made"
                 + (", behind the link if the link was there before you did it," if linked else "")
                 + " or in what is staged now, and the staged text goes: everything below these names, whether it is "
                   "named here or not. This lists it:")
    for one in places:
        lines += git_lines([LIST_WHAT_IS_STAGED], one)
    steps.append([*lines, *said("If one of these texts is nowhere else, keep a copy of it first:"), *KEEP_A_COPY,
                  *said("What any other command has brought there goes too. If it was git merge --squash, a --no-commit "
                        f"or git stash pop, call it once more when the {what[2:]} has ended, and not before; in the place "
                        "of git stash pop call git stash apply with the id that git printed when it dropped the stash. Do "
                        "not call git checkout <branch> -- <file> again: it writes the whole file over what came into it "
                        "since, and git restore --source=<branch> --staged --worktree -- <file> writes it over in the "
                        f"same way. Once the {what[2:]} has ended, take what you want of it by hand, from git show "
                        "\"<branch>:./<file>\".")])
    lines = [*said("Let git make it once more, beside what is staged:"),
             f"    git merge-tree --write-tree {sides}",
             *said(f"Its first line is an id. Exit 1 is usual, it says that the {what[2:]} has conflicts. If the "
                   f"first line is no id, your git is older than {oldest} or cannot do it again: see {MERGE_PART} in "
                   "the plugin's README. Then, with that id in the place of <id>:")]
    for one in places:
        lines += git_lines(["git --literal-pathspecs reset <id>", "git --literal-pathspecs checkout"], one)
    for one in gone or ():
        lines += git_lines(["git --literal-pathspecs reset <id>"], one)
    lines += said("Git and the disk then hold there what git makes of it by itself, and everything else that you "
                  "resolved or staged stays. If checkout answers that a name did not match any file known to git, look "
                  "at the name in that answer. If it is the whole name, as it stands in this message, git has nothing "
                  "there: go on. If it is not, a shell has changed it, and neither line has done its work: call both "
                  "again, with the name as your shell needs it.")
    if head == "REVERT_HEAD":
        lines += said("After git revert --no-commit git keeps the name of the last one only. If you called it more "
                      "than once, these lines drop what the others did there: call those once more when this is "
                      "committed.")
    if gone:
        lines += said("The last of these lines keep the files that were moved. Such a file stays on the disk as it is: "
                      "stage it only if it has the other side's change in it. If you did not edit it, call `git "
                      "--literal-pathspecs checkout` for it too, which takes git's text. Leave its line out if you "
                      "mean to delete or rename the file.")
    steps.append(lines)
    steps.append(said("Look at the lines of merge-tree that begin with CONFLICT, a word that git may write in your "
                      "language. A file named there that is one of these names, or lies below one, has the conflict "
                      "marks in its text again: lines that begin with <<<<<<<, ======= and >>>>>>>. This check does "
                      "not look for them and can pass them. If it says that an id is found twice in such a file, "
                      "that means the marks, and not that a claim needs a new id. If your copy holds the text you "
                      "resolved, put it in the place of the file and stage it (git add). An older copy lacks the "
                      "other side's change: then, or without a copy, settle the marks by hand, or take your text "
                      "from behind the link. "
                      + ("Of a file that you moved back git has the marks, and the disk has your text without them. "
                         if gone else "")
                      + "A file that one side deleted has no marks, and it is staged: if you do not want it, take "
                        "it out with `git rm -f`. If such a line names a file whose text is now nowhere, neither "
                        "staged nor on the disk, under no name, put it back by hand, from your copy or from the commit "
                        "that brought it, and stage it."))
    # a junction is nothing that git can hold
    for one in linked:
        if os.path.islink(cfg["dir"] / one):
            steps.append([*said(f"If the link {shown(one)} is back on the disk now, one of the two sides holds it, and "
                                "this commit would be refused again. " + OWN_FILE_FOR_A_LINK),
                          *own_file_for_a_link(one)])
    if head == "REBASE_HEAD":
        steps.append([*said("git rebase --continue does not call the commit hook. So call the check yourself first, "
                            "and go on only if it passes:"), *the_check()])
    steps.append([*said("End it, without -a:"), f"    {end}"])
    lines = said(f"Here {what} is being ended, do not reset, commit or call --abort yet: each of these can lose a "
                 "text. " + (A_FILE_IN_THE_WAY.format("the lines") + " Otherwise do this"
                             if head == "REBASE_HEAD" and is_an_older_rebase(cfg)
                             else "Do this") +
                 ", in this order, in the folder that holds .kb-lint.yml. Call every line in PowerShell, in Git Bash or "
                 "in a shell of macOS or Linux, not in cmd:")
    for number, (first, *others) in enumerate(steps, 1):
        lines += [f"{number}. {first}", *(one if one.startswith("    ") else "   " + one for one in others)]
    return lines


def the_check():
    """The line that calls this check as a commit hook does, with the interpreter that runs it now: `python` can be another
    one, or none. PowerShell calls a path between quotes only with a `&` in front of it, so such a path gets a line for
    each sort of shell. Where the interpreter is not known, or no quotes carry its path, the line says `python`."""
    tool = in_quotes(Path(__file__).resolve().as_posix())
    if not tool:
        return said("`python -E -B`, then the plugin's tools/kb_lint.py, and `check --changed --hook`")
    path = Path(sys.executable).as_posix() if sys.executable else "python"
    rest = f"-E -B {tool} check --changed --hook"
    if re.fullmatch("[A-Za-z0-9_./:+-]+", path) or not in_quotes(path):
        return [f"    {path if in_quotes(path) else 'python'} {rest}"]
    return ["In Git Bash and other shells that are not PowerShell:", f"    {in_quotes(path)} {rest}",
            "In PowerShell:", f"    & {in_quotes(path)} {rest}"]


def refuse_commit(cfg):
    """For `check` and `fix` under --changed --hook, once the staged files are collected: True when one
    of them was left out, with each reason and the way out on stderr. The run did not read that file, so it
    cannot say that the commit is sound. Which way out is printed goes by what git is doing: one for an ordinary
    commit, one for the end of a merge, a cherry-pick, a revert or a rebase, and where that cannot be told none, but
    the name of the README's part. `git rm --cached` is advised for none of them: it fails when the file was
    edited after it was staged, and it takes a file that the last commit holds out of git."""
    unknown = len(_PLACE_NOT_FOUND_OUT)
    out = len(_NAMED_AS_NOT_READ) - unknown
    if not (out or unknown):
        return False
    if out:
        say_on_stderr(f"REFUSING -- this commit holds {out} topic file(s) that a link takes out of",
                      "the knowledge base's folder. They are named above and were not read,",
                      "so the commit could not be judged.")
    if unknown:
        say_on_stderr(f"REFUSING -- it could not be found out where {unknown} staged file(s) lead.",
                      "They are named above and were not read, so the commit could not be",
                      "judged. They may be the knowledge base's own: mend the link of each, or go",
                      "by what follows.")
    head, why_not = being_ended(cfg)
    places = places_of_links(cfg, _NAMED_AS_NOT_READ)
    gone = taken_out_beside(cfg, places)
    if why_not:
        say_on_stderr(*said(f"No lines are printed here, because {why_not}. Do not reset, commit or abort yet: "
                            f"see {MERGE_PART} in the plugin's README. What it calls <place> is here:"),
                      *(f"    {shown(one)}" for one in places))
        if why_not == UNTOLD_STOP and is_an_older_rebase(cfg):
            say_on_stderr(*said(A_FILE_IN_THE_WAY.format("the README's lines")))
        if gone:
            say_on_stderr(*said("This commit also takes these topic files out of git. If you moved one to where the "
                                "link leads, move it back to its old name before you take the link away:"),
                          *(f"    {shown(one)}" for one in gone))
    else:
        say_on_stderr(*(way_out_of_a_merge(cfg, head, places, gone) if head else way_out_of_a_commit(places, gone)))
    if gone is None:
        say_on_stderr(*said("It could not be found out whether this commit also takes other topic files out of git. If "
                            "you moved one to where the link leads, move it back before you take the link away."))
    return True


_NOT_UTF_8 = []     # the staged topic files whose names are not UTF-8 (refuse_names)


def as_a_pattern(name):
    """(a pattern by which git finds this name and that can be typed in every shell, the same as a regular expression
    for the bytes of a name). No command line on Windows can carry a name that is not UTF-8, so a sign takes the
    place of each byte that is no printable ASCII. Such a pattern can fit another file too (who_else_fits)."""
    typed, fits = "", b""
    for byte in name.encode("utf-8", "surrogateescape"):
        ch = chr(byte)
        if not " " <= ch <= "~":
            typed, fits = typed + "[^ -~]", fits + b"[^ -~]"
        elif ch in "*?[":           # a pattern's own characters stand for themselves in brackets
            typed, fits = typed + f"[{ch}]", fits + re.escape(ch).encode("ascii")
        elif ch in '"$`\\!':        # and a shell's cannot be typed alike in every shell
            typed, fits = typed + "?", fits + b"."
        else:
            typed, fits = typed + ch, fits + re.escape(ch).encode("ascii")
    return typed, fits


def who_else_fits(names, held):
    """Of the names in `held`, those that the pattern of one of `names` fits beside that name itself."""
    return list(dict.fromkeys(one for name in names for one in held if one != name and re.fullmatch(
        as_a_pattern(name)[1], one.encode("utf-8", "surrogateescape"), re.DOTALL)))


def say_who_else_fits(others, reset=False):
    """Name the other files that such a line takes out, and what brings each back. One whose own name is not UTF-8
    cannot be added again under it. With `reset` the line was printed with that command."""
    known = [one for one in others if is_utf_8(one)]
    odd = [one for one in others if not is_utf_8(one)]
    if known:
        say_on_stderr(*(["These files fit such a line too: `reset` takes out what is staged of them, and",
                         "`rm --cached` the files themselves. Add them again after it (git add):"] if reset else
                        ["These files fit such a line too, and it takes them out of git. Add them again",
                         "after it (git add):"]),
                      *(f"    {shown(one)}" for one in known))
    if odd:
        say_on_stderr(*said("These files fit such a line too, and their names are not UTF-8 either. "
                            + ("`reset` takes out what is staged of them. " if reset else "") +
                            "`rm --cached` takes them out of git as well, and they can only come back under a new "
                            "name: rename each on the disk and add it in the same commit. Where this disk does not "
                            "hold one, do not call `rm --cached` here:"),
                      *(f"    {shown(one)}" for one in odd))


def refuse_names(cfg):
    """For `check` and `fix` under --changed --hook: stop at exit 2 when the name of a staged topic file is not
    UTF-8. No line of kb/index.md can hold it, and some disks cannot hold the file. The way out goes by the
    index, with a pattern in the place of the name (as_a_pattern). Another file that it fits is named. `git reset`
    and not `git rm --cached`, for the two reasons refuse_commit() gives."""
    if not _NOT_UTF_8:
        return
    rc, out = run_git(cfg["dir"], "ls-files", "-z", names=True)
    others = who_else_fits(_NOT_UTF_8, list(filter(None, out.split("\0"))) if rc == 0 else [])
    lines = [line for name in _NOT_UTF_8
             for line in (f"    {shown(name)}", f'    git reset -- "{as_a_pattern(name)[0]}"')]
    say_on_stderr("REFUSING -- this commit holds topic files whose names are not UTF-8, so it",
                  "could not be judged. Each is named here, and under it the line that takes what",
                  "is staged of it out of the commit, to be called in the folder that holds",
                  ".kb-lint.yml:", *lines,
                  "Each [^ -~] stands for one byte that cannot be typed. A new file is then not",
                  "in the commit; of one that the last commit holds, that version stays in git.",
                  "No file on the disk changes, but the staged text goes. If the file is on the",
                  "disk and you want its text in git, rename it there and add it under its new",
                  "name. If you did that and the last commit holds the file, take its old name",
                  "out too, since git would hold its claims twice: call the line once more,",
                  "with `rm --cached` in the place of `reset`. If you did not rename the file, do",
                  "not call that: it would take the file out of git. Then commit again without",
                  "-a and without paths: with them git can stage the file again.",
                  "At the end of a merge the line leaves the other branch's version of that file",
                  "out of the commit.")
    if rc != 0:
        say_on_stderr(f"It could not be found out which other files fit such a line: `git ls-files` exited {rc}.")
    say_who_else_fits(others, reset=True)
    sys.exit(2)


def collect_files(cfg, paths, changed=False, hook=False):
    if changed:
        # T: git's letter for a tracked file that a link has replaced, or the other way round
        rc, out = run_git(cfg["dir"], "diff", "--cached", "--name-only", "-z",
                          "--diff-filter=ACMRT", names=True)
        if rc != 0:
            # REPORT, do not halt (#50). An empty list here means "lint nothing", which
            # a hook reads as "clean" -- so a git outage silently turns the check green.
            # Saying so is the whole fix: halting would block a commit on any transient
            # git failure, and friction on a safety control breeds workarounds.
            #
            # #51 splits that ruling rather than overturning it. The friction argument is
            # about a HUMAN who gets blocked and routes around the gate; in hook context
            # there is no human waiting to be told, only a commit to stop, and the failure
            # is silent-green in the irreversible direction. So the hook refuses and the
            # interactive path is left exactly as #50 ruled it.
            if hook:
                die(f"REFUSING -- `git diff --cached` exited {rc} in {cfg['dir']}. In hook "
                    "context a staged-file list that could not be read is a FAILURE, not an "
                    "empty list: linting zero files would report this commit clean without "
                    "having looked at it. Re-run once git is healthy.")
            print(f"kb-lint: WARNING -- `git diff --cached` exited {rc} in {cfg['dir']}; "
                  "the staged-file list is empty because git could not be read, NOT "
                  "because nothing is staged. Anything below covers zero files.",
                  file=sys.stderr)
        files = [cfg["dir"] / f for f in out.split("\0") if in_claims_folder(cfg, f) and is_topic_file(f)]
        # In hook context a staged file is linted from the index whether or not the working
        # tree still holds it -- the commit carries it either way (A7 of the 2026-09-24 build
        # review). Interactively, a staged file deleted from disk is skipped, as before.
        # A foreign file is left out in both. In hook context the commit carries it, so main() then
        # refuses the commit for `check` and `fix`: "nothing to lint" would let it pass.
        # In hook context the files keep the names git gives them, each once, and none is dropped because two
        # of them lead to one file on the disk: the commit carries a text for each name.
        if hook:
            staged = (f.relative_to(cfg["dir"]).as_posix() for f in files)
            _NOT_UTF_8.extend(name for name in staged if not is_utf_8(name))
            return leave_out_foreign(cfg, files, from_index=True)
        return _dedupe(leave_out_foreign(cfg, [f for f in files if f.is_file()]))
    if not paths:
        paths = [cfg["dir"] / cfg["kb_path"]]
    files = []
    for p in paths:
        p = Path(p)
        if p.is_relative_to(cfg["dir"]):
            p = cfg["dir"] / by_its_name(cfg, p.relative_to(cfg["dir"]).as_posix())
        if p.is_dir():
            walked = topic_files(p)
            note_alike(f.relative_to(cfg["dir"]).as_posix() for f in walked if f.is_relative_to(cfg["dir"]))
            files.extend(leave_out_foreign(cfg, walked))
        elif p.is_file():
            files.append(p)
        else:
            die(f"no such path: {p}")
    return _dedupe(files)


def _dedupe(files):
    """One entry per FILE, not per path argument (D1).

    Callers pass whatever the user typed, and `kb-lint check kb/ kb/a.md` or
    `kb-query kb/ kb/a.md` names a.md twice. run_checks then parses it twice, so every
    claim in it appears twice in the corpus and L8 reports each id as colliding WITH
    ITSELF -- the message names the same file and the same line on both sides.

    On the write path that is a false gate. On the READ path it is worse and silent, and
    the two argument shapes do NOT behave the same way -- do not conflate them. A directory
    plus a file inside it taints only that file's claims and still serves everything else,
    which looks healthy: measured 416 served of 437. The SAME directory named twice taints
    the whole corpus and serves NOTHING at exit 0. Both read to a consumer like "the KB
    holds nothing on this", so they re-derive what they already knew, but only the second
    is obvious. Observed, not reasoned.

    Keyed on place() so the same file spelled two ways collapses; the first spelling
    is the one returned, because callers report paths back the way they were given.
    """
    out, seen = [], set()
    for f in files:
        try:
            key = place(f)
        except OSError:
            key = f            # unresolvable: fall back to the literal path
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def as_text(data):
    """Bytes that must be UTF-8, with the line ends of a text; other bytes raise."""
    return data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def run_git(cwd, *args, names=False, given=None, as_bytes=False):
    """(returncode, stdout). The exit code is PART OF THE ANSWER (#50).

    `names`: the call asks git for names, with -z where git knows it. A name need not be UTF-8, and one that is
    not comes back with its odd bytes kept apart (surrogateescape), and with its line ends as they are. Any
    other answer must be UTF-8, and one that is not raises: what a file holds must not pass on changed, and the
    identity and the remote feed a safeguard. Standard error is not decoded at all, since git prints names
    there and no caller reads it.
    `given` is text for git's standard input, encoded as a name is. `as_bytes` gives the answer as it came.

    Returning stdout alone made "git succeeded and said nothing" and "git failed and so
    could say nothing" the same value, so every caller that tested only the text fell
    open on a git outage. `rev-parse --is-inside-work-tree` exits 128 with empty stdout
    for a directory that is not a repo AND for a repo whose .git points nowhere --
    kb_boundary.git_signal_status() is where those two are told apart.

    Deliberately does NOT assert returncode == 0: non-zero is a NORMAL state for several
    of these queries (`remote get-url origin` on a repo with no origin, `config
    user.email` with no identity set), so the judgement belongs in each caller, not here.
    An absent git binary still RAISES out of subprocess -- loud rather than fail-open,
    and left that way on purpose.
    """
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                       input=None if given is None else given.encode("utf-8", "surrogateescape"))
    if as_bytes:
        return r.returncode, r.stdout
    if names:
        return r.returncode, r.stdout.decode("utf-8", "surrogateescape")
    return r.returncode, as_text(r.stdout)


def git_path(cwd, what):
    """(returncode, path) of `git rev-parse <what>`, less the line end that git puts behind it."""
    rc, out = run_git(cwd, "rev-parse", what, names=True)
    return rc, re.sub(r"\r?\n\Z", "", out)


_IN_GIT = {}    # {the config's folder: the names that git's index holds there}


def names_in_git(folder):
    """The names that git's index holds in a folder, given from there: none where git fails, as it does where there
    is no repository."""
    if folder not in _IN_GIT:
        rc, out = run_git(folder, "ls-files", "-z", names=True)
        _IN_GIT[folder] = frozenset(filter(None, out.split("\0"))) if rc == 0 else frozenset()
    return _IN_GIT[folder]


def git_name(cfg, relpath):
    """The name by which a file, given from the config's folder, is handed to git: git's own where its index
    knows the file, else the name given. Git compares letters exactly, so after a rename in capitals only it
    finds nothing under the name on the disk, neither a change nor a file to commit."""
    folder = str(cfg["dir"])
    return _the_same(names_in_git(folder), relpath, folder)


def corpus_files(cfg):
    """Every .md under kb_path, from disk -- or none when that directory does not exist yet. A
    first capture into a new instance creates it, so a missing corpus is an EMPTY one, never a
    halt (A6 of the 2026-09-24 build review: resolving corpus-wide had made collect_files'
    "no such path" fire before the append that creates the directory).
    What leave_out_foreign leaves out is not among them."""
    return collect_files(cfg, []) if (cfg["dir"] / cfg["kb_path"]).exists() else []


def default_pool(cfg, files):
    """The resolution pool a check uses unless told otherwise: every corpus file the caller
    did not name, read from disk (ruling R3: resolve corpus-wide in every check)."""
    named = {place(f) for f in files}
    return [(f, None) for f in corpus_files(cfg) if place(f) not in named]


def gate_unfixed(errs):
    """Operator ruling OR8 (2026-09-25): in hook context, a finding that is still FIXABLE when
    `check --changed --hook` runs is a fix that could not land, so it gates. Without this, a hook
    that ignores the fixer's exit (the operator's own, and any adopter's that runs the fix and
    stages with `git add -u`) printed the fixer's REFUSED line and then committed a half-link, or
    id-less claims (the re-review's N3 = R1). R2's "fixable" is amended for hook context only.

    Applied to EVERY fixable finding -- a missing back-link, a missing id, a stale status -- not
    only the back-link the ruling names: the rationale is the same for each, and R1's case 3
    committed two id-less claims by the same mechanism. That width is ruled (OR11, 2026-09-25).

    The advice (round 3, T7 = the round-2 check's M4) is the hook-mode fix, which writes only files
    whose working tree equals their staged copy and names each file it writes. A plain `kb-lint fix`
    has no such rule: it would write into a file holding another session's unstaged draft, and
    staging what it names would sweep the draft in. The finding's own hint names that plain command
    too; hook_hints(), which runs first, rewrites it to the hook-mode one (round 5 moved that rewrite
    there, so a hand-run `fix --changed --hook` gets it as well). Nor does the line claim that a fix
    ran -- under a hook that only checks, none did."""
    for e in errs:
        if e.cls == "F":
            e.cls = "G"
            e.msg += (" -- still fixable at commit time, so the commit is refused (OR8; the width is "
                      "OR11). Run `kb-lint fix --changed --hook`: it writes only files whose working "
                      "tree equals their staged copy and names each one it writes. Stage exactly those "
                      "files and commit again. If it refuses a file, it names the file and what to do")


class DiskView:
    """The corpus as the working tree holds it: every read from disk, every file writable.
    What `check`, `fix` and kb_capture use outside hook context."""

    marks = {}      # as in IndexView; outside hook context no file is kept from being written

    def known_as(self, f):
        """What a text is kept under and looked up by: the file's place on the disk."""
        return place(f)

    def overrides_for(self, files):
        return None

    def pool_for(self, files):
        return None       # run_checks' default_pool: the rest of the corpus, from disk

    def writable(self, relpath):
        return True

    def printed(self, relpath):
        """The name a fix prints for a file it wrote."""
        return relpath


class CaptureView(DiskView):
    """The same for kb_capture, whose caller commits the files by the names that are printed."""

    def __init__(self, cfg):
        self.cfg = cfg

    def printed(self, relpath):
        return git_name(self.cfg, relpath)


class IndexView:
    """The corpus as the commit will carry it, less the foreign files (ruling R3: in hook context the
    corpus is the index -- HEAD plus staged changes), for `check --changed --hook` and
    `fix --changed --hook`.

    A file is known by the name git gives it, here and in every map of texts: two names in the index
    can lead to one file on the disk, and one that was renamed in its capitals only has another name
    there than git has for it. The disk is asked one thing about such a file, whether a link takes it out
    of the knowledge base: leave_out_foreign leaves those out before any text is read. The index holds
    such a file and an own one alike, so an own file is left out too when a link out has taken its place,
    or its folder's, on the disk.

    Of the others, a file whose working-tree copy git reports as differing from
    its staged copy (`git diff --name-only`, which applies git's own line-ending filters, so a
    tool's LF write is not mistaken for a change) is read from that staged copy (_staged_texts). So is one of
    which git does not say so though the disk may hold another text, or none: a file that is not on the disk
    under git's name (git can have written it under another one there), and one with the bit assume-unchanged
    or skip-worktree. Any other is read from disk, which then holds the same content, unless a clean filter drops
    something for good. A link that git holds as
    a link counts by the text git has for it, which holds no claims; one that is itself staged is judged by the
    file it leads to, once in a run (judged_once). Staged files included
    (A7 of the 2026-09-24 build review): they were read from the working tree, so a commit was
    judged on content it does not carry. A file that was left out, or is not in the index, is not in
    this corpus.

    The write rule (operator ruling OR4): the fixer may write a file only when its working-tree
    copy matches its staged copy -- the only case in which an edit computed from what the
    commit carries lands on the same content. A file with unstaged edits, a file deleted from
    the working tree, and a file that is not in this corpus are never
    written; the fix run then fails naming the file. That last case cannot arise from the
    corpus itself -- every link between claims resolves into it -- so it is the fail-closed answer to a
    state nothing should produce."""

    def __init__(self, cfg, staged):
        self.cfg = cfg
        # --full-name, because `git diff --name-only` gives its names from the top of the repository too.
        # -s gives the mode, the text's id and the stage, and -v an S for a file git leaves out of the working
        # tree (skip-worktree, as in a sparse checkout). Such a file takes part only when it is itself staged.
        # A small letter stands for the bit assume-unchanged. Git reports no change of a file with either bit.
        rc, out = run_git(cfg["dir"], "ls-files", "-z", "-s", "-v", "--full-name", names=True)
        if rc != 0:
            die(f"REFUSING -- `git ls-files` exited {rc} in {cfg['dir']}: the hook cannot read which files "
                "the commit holds. Re-run once git is healthy.")
        self.blobs, self.links, unreported = {}, set(), set()
        self.marks = {}     # {name: its letter of `ls-files -v`} where git was told not to look at the file
        # whether git holds a .gitattributes that is no ordinary file on the disk: since 2.32 git ignores a link there
        self.attributes_gone = False
        staged = {self.known_as(f) for f in staged}
        for entry in filter(None, out.split("\0")):
            (tag, mode, blob, stage), name = entry.split("\t", 1)[0].split(" "), entry.split("\t", 1)[1]
            if name.rsplit("/", 1)[-1] == ".gitattributes" \
                    and (os.path.islink(cfg["dir"] / name) or not os.path.isfile(cfg["dir"] / name)):
                self.attributes_gone = True
            if in_claims_folder(cfg, name) and is_topic_file(name) and stage == "0" \
                    and (tag in "Hh" or tag in "Ss" and name in staged) \
                    and mode != "160000":     # another repository, which holds no text here
                self.blobs[name] = blob
                if mode == "120000":
                    self.links.add(name)
                if tag != "H":
                    self.marks[name] = tag
                if tag != "H" or not os.path.isfile(cfg["dir"] / name):
                    unreported.add(name)
        held = sorted(self.blobs, key=in_order)
        note_alike(held)
        # asked for the claims folder alone, in each spelling git has for it
        depth = cfg["kb_path"].count("/") + 1
        folders = sorted({"/".join(name.split("/")[:depth]) + "/" for name in held})
        out = ""
        if folders:
            rc, out = run_git(cfg["dir"], "--no-optional-locks", "--literal-pathspecs", "diff", "--name-only", "-z",
                              "--no-renames", "--", *folders, names=True)
        if rc != 0:
            die(f"REFUSING -- `git diff` exited {rc} in {cfg['dir']}: the hook cannot tell which "
                "files carry unstaged edits, so it cannot judge the commit. Re-run once git is "
                "healthy.")
        self.dirty = {f for f in out.split("\0") if f}
        self.indexed = {self.known_as(f) for f in
                        leave_out_foreign(cfg, [cfg["dir"] / name for name in held], from_index=True)}
        self.texts, self._verdict = {}, {}
        # The files whose text is taken from the index and not from the disk. Where the disk holds the staged text
        # after all, such a file is read from it like any other, so that what a fix writes there is read again.
        self.from_index = self.indexed & (self.dirty | self.links | unreported)
        self._staged_texts(self.from_index)
        self.from_index -= {rel for rel in self.from_index & unreported - self.dirty - self.links
                            if self._on_disk(rel) == self.texts[rel]}

    def _staged_texts(self, rels):
        """Read these files' texts from the index into self.texts, by the names git gives them. Git hands them out
        in one answer, because the disk may be unable to hold two of the names side by side, or one of them at
        all. Each but that of a link goes through git's own filters, as in a checkout; git is started where the
        other calls are, so a filter's relative path and a .gitattributes on the disk count as they do for `git add`.
        A second answer has the texts that are asked for by their ids alone and go through no filter: those of
        links, and those of files whose names hold a line end, since git takes one name a line. The text of a link
        holds no claims, and it need not be UTF-8: what is not has replacement characters here.

        Before each text git prints a line that is made up for this one call, so no text can hold it, and after
        each a line end of its own. The size that git could print there is that of the text before the filters.

        Where a .gitattributes is gone from the disk, `git add` goes by the one in the index. Where a link has its
        name, which git ignores since 2.32 by its release notes, `git check-attr` went by the one in the index too, with
        git 2.56 on Ubuntu and macOS. For `git add` git's source says the same, and no run has asked it. This call does
        so only once it has read the index, so it is then asked first for an entry that is not there, and says so."""
        rels, cwd = sorted(set(rels) - set(self.texts)), self.cfg["dir"]
        by_id = [rel for rel in rels if "\n" in rel or rel in self.links]
        for asked, filters in ((sorted(set(rels) - set(by_id)), True), (by_id, False)):
            if not asked:
                continue
            token = uuid.uuid4().hex
            nowhere = f":0:{token}" if filters and self.attributes_gone else ""
            rc, out = run_git(cwd, "cat-file", "--batch=" + token, *(["--filters"] if filters else []), as_bytes=True,
                              given=(nowhere and nowhere + "\n")
                              + "".join(self.blobs[rel] + (f" {rel}\n" if filters else "\n") for rel in asked))
            before, *texts = out.split(token.encode("ascii") + b"\n")
            if rc != 0 or before != (nowhere and nowhere + " missing\n").encode("ascii") \
                    or len(texts) != len(asked) or not all(text.endswith(b"\n") for text in texts):
                die(f"REFUSING -- `git cat-file` exited {rc} in {cwd} and gave {len(texts)} of {len(asked)} files: "
                    "the hook cannot read what the commit holds. Re-run once git is healthy.")
            self.texts.update((rel, text[:-1].decode("utf-8", "replace") if rel in self.links else as_text(text[:-1]))
                              for rel, text in zip(asked, texts))

    def _on_disk(self, rel):
        """The text the disk holds under this name, or None where it holds none that can be read."""
        try:
            return (self.cfg["dir"] / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None

    def known_as(self, f):
        """What a text is kept under and looked up by: git's name, as text, since on Windows two paths that
        differ in capitals only are equal. Every path here is made from such a name, and a name stays one."""
        return f if isinstance(f, str) else f.relative_to(self.cfg["dir"]).as_posix()

    def printed(self, relpath):
        return relpath

    def is_gone(self, rel):
        """Whether the disk lacks this file, whose own name it does not have. On Windows it can have it under another
        name, and git knows: it misses the file or not. Elsewhere there is no other name. Git is not asked there,
        since a disk that cannot hold such a name can answer with another error than "not there", and git then says
        nothing of the file."""
        if sys.platform != "win32":
            return True
        if rel not in self.dirty:
            return False
        rc, out = run_git(self.cfg["dir"], "--no-optional-locks", "diff", "--name-only", "-z", "--no-renames",
                          "--diff-filter=D", names=True)
        return rc != 0 or rel in out.split("\0")

    def name_the_links(self, errs):
        """Of a staged link the hook judges the link's own text where the disk has no link to follow, and finds no
        frontmatter in it. Said of the plain file that a user sees there, that would be untrue: say what git holds."""
        for e in errs:
            if e.file in self.links and self._leads_to(e.file) == e.file and e.msg.startswith(NO_FRONTMATTER):
                lines = [OWN_FILE_FOR_A_LINK, *own_file_for_a_link(e.file)]
                e.msg = "\n        ".join(line.strip() for line in lines)

    def _leads_to(self, rel):
        """`rel`, and for a link the name of the file it leads to, git's own where git has the file, where that
        lies in the config's folder."""
        if rel in self.links:
            there = place(self.cfg["dir"] / rel)
            if there.is_relative_to(place(self.cfg["dir"])):
                there = by_its_name(self.cfg, there.relative_to(place(self.cfg["dir"])).as_posix())
                return _the_same(self.indexed, there, self.cfg["dir"])
        return rel

    def judged_once(self, files):
        """`files` without each link that leads to a file which is judged in this run anyway, under its own name
        or through an earlier link: its claims would collide with themselves."""
        kept, judged = [], {self.known_as(f) for f in files} - self.links
        for f in files:
            name = self.known_as(f)
            leads_to = self._leads_to(name)
            if name not in self.links or leads_to not in judged:
                kept.append(f)
                judged.add(leads_to)
        return kept

    def overrides_for(self, files):
        found = {self.known_as(f): self._leads_to(self.known_as(f)) for f in files}
        return {name: self.texts[rel] for name, rel in found.items() if rel in self.from_index}

    def pool_for(self, files):
        named = {name for f in files for name in (self.known_as(f), self._leads_to(self.known_as(f)))}
        return [(self.cfg["dir"] / rel, self.texts[rel] if rel in self.from_index else None)
                for rel in sorted(self.indexed) if rel not in named]

    def writable(self, relpath):
        """OR4's rule, plus the re-review's N10 (row T3 of round 2): the dirty set is a snapshot
        taken at start-up, and another live session can edit a clean file inside the hook's run,
        so before a file's FIRST write its disk text must still equal its indexed text. Both are
        read with newline translation, so a CRLF checkout under core.autocrlf compares equal.
        The verdict is kept, so this run's own later writes to the file are not refused."""
        if relpath not in self._verdict:
            rel = self._leads_to(relpath)
            clean = rel in self.indexed and rel not in self.dirty and relpath not in self.dirty
            if clean:
                self._staged_texts(self.indexed)      # all of them, in one call: a fix may write many
            self._verdict[relpath] = clean and self._on_disk(relpath) == self.texts[rel]
        return self._verdict[relpath]


def run_checks(cfg, files, overrides=None, resolve=None, known_as=place):
    """Full check pass. `overrides` maps a file -> content: those files are linted from the
    given text instead of disk (in-memory candidates, kb_capture --dry-run). They are matched by
    `known_as`: by their place on the disk, so caller path spelling never misses, or in hook context
    by git's name (IndexView). `resolve` is the resolution pool as
    [(path, text-or-None)]; None means the rest of the corpus from disk (default_pool), and
    an empty list means nothing beyond `files`."""
    ov = {known_as(k): v for k, v in overrides.items()} if overrides else {}
    all_errs, all_claims, nfiles = [], [], 0
    for f in files:
        text = ov.get(known_as(f)) if ov else None
        claims, errs, meta = check_file(f, cfg, text=text)
        nfiles += 1
        all_errs.extend(errs)
        if meta["class"] == "claim":
            all_claims.extend([c for c in claims if c.kind_valid])
    pool = []
    for p, text in (default_pool(cfg, files) if resolve is None else resolve):
        if text is None and ov:
            text = ov.get(known_as(p))
        try:
            claims, _errs, meta = check_file(p, cfg, text=text)
        except SystemExit:
            continue   # a pool file outside the config root resolves nothing; not ours to report
        if meta["class"] == "claim":
            pool.extend([c for c in claims if c.kind_valid])
    corpus_checks(all_claims, all_errs, cfg, pool=pool)
    return all_errs, all_claims, nfiles


# What each fixable kind is called in the summary. A stale status is present and wrong, not
# missing (C19 of the 2026-09-24 build review).
FIX_NAMES = {"id": "missing id", "reciprocal": "missing reciprocal", "status": "stale status"}


def report(errs, claims, nfiles, quiet=False, fix_cmd="kb-lint fix"):
    """Print the findings and the summary; 1 if any finding gates. `fix_cmd` is the command the summary advises:
    the hook-mode fix in hook context (round 5, X4)."""
    g = sum(1 for e in errs if e.cls == "G")
    fx = [e for e in errs if e.cls == "F"]
    if quiet:  # Q8: silent under --quiet so the hook's fix pass never double-prints
        return 1 if g else 0
    by_file = {}
    for e in errs:
        by_file.setdefault(e.file, []).append(e)
    for f in sorted(by_file):
        print(f)
        for e in sorted(by_file[f], key=lambda e: e.line):
            print(f"  :{e.line}  {e.check}  {e.msg}")
    if g or fx:
        detail = ""
        if fx:
            kinds = {}
            for e in fx:
                kinds[e.fix[0]] = kinds.get(e.fix[0], 0) + 1
            detail = f" (run `{fix_cmd}`: " + ", ".join(
                f"{n} {FIX_NAMES.get(k, 'missing ' + k)}" for k, n in sorted(kinds.items())) + ")"
        print(f"FAIL: {g} gating errors - {len(fx)} fixable{detail}")
    elif not quiet:
        print(f"OK: {nfiles} files - {len(claims)} claims - 0 errors")
    return 1 if g else 0


# ---------------------------------------------------------------- fix

def new_id(cfg, taken):
    while True:
        kid = cfg["id_prefix"] + "".join(random.choices(ID_CHARS, k=4))
        if kid not in taken:
            taken.add(kid)
            return kid


FORMAT_WIDTH = 100


def format_pass(cfg, files, run=None, view=None):
    """F4 normalizer (P2): move an overlong INLINE brace to its own indented
    line (the grammar's continuation form). Multi-line braces are already in
    continuation form and are left alone. Idempotent: a brace alone on its
    line is never touched again. Writes go through the run, so `wrote:` names
    them too (A8), and a file the view does not let it write is refused (OR4).
    Returns the number of braces reflowed in files written."""
    run, view = run or FixRun(cfg), view or DiskView()
    ov = view.overrides_for(files) or {}
    _, claims, _ = run_checks(cfg, files, overrides=ov, resolve=[], known_as=view.known_as)  # their claims suffice
    ov = {view.known_as(k): v for k, v in ov.items()}
    by_file = {}
    for c in claims:
        if not c.brace_open or c.brace_open[0] != c.brace_close[0]:
            continue
        ln, col = c.brace_open
        by_file.setdefault(c.file, []).append((ln, col))
    changed = 0
    for relpath, items in by_file.items():
        p = cfg["dir"] / relpath
        text = ov.get(view.known_as(p))
        lines = (p.read_text(encoding="utf-8") if text is None else text).split("\n")
        n = 0
        for ln, col in sorted(items, key=lambda t: -t[0]):
            raw = lines[ln - 1]
            head = raw[:col].rstrip()
            if len(raw) <= FORMAT_WIDTH or not head.strip():
                continue  # short enough, or brace already alone on its line
            lines[ln - 1] = head
            lines.insert(ln, "  " + raw[col:].rstrip())
            n += 1
        if n and run.write(relpath, "\n".join(lines)):
            changed += n
    return changed


def corpus_ids(cfg):
    """Every id in the corpus -- for id MINTING only (A3).

    apply_fixes lints whatever file set the caller passed, and kb_capture passes the
    single file it just wrote, so `taken` held one file's ids and a freshly minted id
    was unique only within that file. A collision minted this way is not caught at
    write time and costs a claim at read time (see the L8 note in corpus_checks).

    Read through the parser (operator ruling OR13, item 3): the text scan this replaces read
    ids only from `- [kind]` lines, so it missed every id in the continuation form -- a brace
    on its own indented line, which is how every live claim is written (817 of 817, the round-2
    check's Q7-a) -- and the avoid-set was empty on a real corpus. The parser finds a brace in
    every form it accepts, which is exactly the set L8 compares. Its errors are discarded: this
    must not surface findings from files the caller did not ask about.
    """
    ids = set()
    for f in corpus_files(cfg):
        try:
            claims, _errs, _meta = check_file(f, cfg)
        except (OSError, UnicodeDecodeError, SystemExit):
            continue   # an unreadable file cannot narrow the avoid-set; minting stays safe
        ids.update(c.fields["id"] for c in claims if c.fields.get("id"))
    return ids


NOT_PERMITTED = (errno.EACCES, errno.EPERM, errno.EROFS)
_WRITTEN = []       # what the fix has written in this run, by the names relative to the config's folder


def refused_access(exc):
    """How the one line begins that tells of an access which the system refused, or None for any other fault."""
    if exc.errno not in NOT_PERMITTED:
        return None
    path = os.fsdecode(exc.filename) if exc.filename is not None else "a file that it did not name"
    return f"NOT PERMITTED -- the system refused access to {shown(path)}."


def fix_as_permitted(command, args, cfg):
    """Run the fix. Where the system refuses it access to a file, say in one line which, and what was written before,
    and end with 1: an agent can be kept from writing outside its project folder. Every other fault stays one."""
    try:
        return command(args, cfg)
    except OSError as exc:
        refused = refused_access(exc)
        if refused is None:
            raise
        so_far = f"Written so far: {', '.join(map(shown, _WRITTEN))}." if _WRITTEN else "Nothing was written."
        if _WRITTEN and args.changed and args.hook:
            so_far += (" Stage what was written (git add): the next fix refuses a file that differs from its staged "
                       "copy.")
        print(f"kb-lint: {refused} {so_far} An agent may be allowed to write in its project folder only: the fix needs "
              "the knowledge base's folder. What is not fixed yet, the next fix does.", file=sys.stderr)
        return 1


def write_utf8(path, text):
    """Write `text` as UTF-8 with its newlines untranslated, ENCODING FIRST (operator ruling OR13,
    item 1). Path.write_text opens the file for writing -- emptying it -- before the encoder runs, so
    text that cannot be encoded (a lone surrogate) left an empty file behind a traceback. Here the
    bytes exist before the file is opened, so a failure leaves the file as it was."""
    data = text.encode("utf-8")
    Path(path).write_bytes(data)
    forget_the_disk()


class FixRun:
    """What one fix run wrote, and whether it may write. Every write goes through write(),
    so `wrote` holds exactly the files whose bytes this run changed -- the format pass's too
    (A8 of the 2026-09-24 build review) -- `pre` each written file's text from before the run
    (A5), `blocked` the files the run had to write but the view does not allow (OR4: in hook
    mode, a file whose working tree differs from its staged copy, or that has none), and
    `refused` the claims the editor would not touch because their live brace already carries
    the key with another value (A1)."""

    def __init__(self, cfg, writable=None):
        self.cfg = cfg
        self.writable = writable or (lambda relpath: True)
        self.wrote, self.pre, self.blocked, self.refused = set(), {}, set(), []

    def may_write(self, relpath):
        """Asked BEFORE a file with pending edits is even read: a blocked file fails the run
        whether or not its working-tree copy happens to hold the edit already -- a silent no-op
        there would commit a half-link under R8 (K6)."""
        if self.writable(relpath):
            return True
        self.blocked.add(relpath)
        return False

    def write(self, relpath, text):
        if not self.may_write(relpath):
            return False
        p = self.cfg["dir"] / relpath
        old = p.read_text(encoding="utf-8") if p.is_file() else None
        if old == text:
            return False
        self.pre.setdefault(relpath, old)
        write_utf8(p, text)
        self.wrote.add(relpath)
        if relpath not in _WRITTEN:
            _WRITTEN.append(relpath)
        return True

    def refuse(self, relpath, claim, why):
        self.refused.append(relpath)
        print(f"kb-lint: REFUSED -- {relpath}:{claim.line} {claim.fields.get('id')}: {why}. "
              "Nothing was written onto this claim.", file=sys.stderr)


def say_why_not_written(view, rel):
    """Name a file that the fix had to write and did not (its working-tree copy is not its staged one), and what to do.
    "Stage or stash its changes" is no help for a file that git was told not to look at, nor for one whose name is not
    UTF-8, which no commit can hold and some disks have under another name. And for a file that is not on the disk it
    would do harm: staging that stages the deletion."""
    mark, there = view.marks.get(rel, "H"), os.path.lexists(view.cfg["dir"] / rel)
    refused = "REFUSED -- the fix must write "
    ends = [f"git update-index {end}" for end, marked in (("--no-assume-unchanged", mark.islower()),
                                                          ("--no-skip-worktree", mark in "Ss")) if marked]
    if not is_utf_8(rel):
        say_of_an_odd_name(view, rel, there, mark, refused)
    elif not there:
        say_on_stderr(f"{refused}{shown(rel)}, but this disk does not have the file, so nothing was written.",
                      *said("Bring it back first, with the text that is staged, in the folder that holds "
                            ".kb-lint.yml:"),
                      *git_lines(["git --literal-pathspecs checkout"
                                  + (" --ignore-skip-worktree-bits" if mark in "Ss" else "")], rel),
                      *(said("Git was told not to look at this file. End that when the file is back, and not before: "
                             "the other way round a commit with -a can take the file out of git in between.")
                        + git_lines(ends, rel) if ends else []),
                      *said(f"Then call {HOOK_FIX} again, and go on as it says."))
        return
    else:
        say_on_stderr(f"{refused}{rel}, but its working-tree copy differs from its staged copy (or it has no staged "
                      "copy), so nothing was written to it. Stage or stash its changes, then commit again.")
    if ends and there:
        say_on_stderr(*said("Git was told not to look at this file, so git add passes over it or stops, and git status "
                            "says nothing of its changes. End that first, in the folder that holds .kb-lint.yml:"),
                      *git_lines(ends, rel),
                      *said("Then look at its changes (git diff), since git status did not show them, and stage them."))


def say_of_an_odd_name(view, rel, there, mark, refused):
    """The same for a file whose name is not UTF-8. A commit that holds it is refused for the name alone
    (refuse_names), so the way out is another name, on every system."""
    if not there and (mark != "H" or view.is_gone(rel)):
        say_on_stderr(f"{refused}{shown(rel)}, and nothing was written to it.",
                      *said("Its name is not UTF-8, and this disk does not hold the file"
                            + (" under that name, and git was told not to look at it, so whether it is here under "
                               "another one could not be found out" if mark != "H" and sys.platform == "win32" else "")
                            + ". A checkout on a disk that can hold it has to make this change."))
        return
    say_on_stderr(f"{refused}{shown(rel)}, and nothing was written to it.",
                  *said(("Its name is not UTF-8, and no commit can hold it under that name. " if there else
                         "This disk has the file under another name than git, because that name is not UTF-8. ")
                        + ("The file also has changes on the disk that are not staged, and git add of the new "
                           "name takes them in: look at them first. " if there or rel in view.dirty else
                           "There is nothing to stage. ")
                        + "Do this, in this order: rename the file on the disk; stage it under the new name (git "
                        "add); take the old name out of git, in the folder that holds .kb-lint.yml:"),
                  f'    git rm --cached -- "{as_a_pattern(rel)[0]}"',
                  *said(f"Then call {HOOK_FIX} again, stage what it names, and commit."))
    say_who_else_fits(who_else_fits([rel], sorted(names_in_git(str(view.cfg["dir"])), key=in_order)))


def apply_fixes(cfg, files, do_format=False, quiet=False, view=None, announce=False,
                outcome=None):
    """Assign missing ids, then (re-parsed) write missing reciprocal links and the status
    flips they entail -- into whichever file the linked claim lives in (R3: the fix follows
    the link). Prints `wrote: <relpath>` for every file it changed, unless quiet; always
    under `announce` (the hook passes it, so it can stage exactly those files -- R8).

    `view` is where the corpus is read from and what may be written: DiskView by default,
    IndexView under `--changed --hook` (A7, OR4). Exit 1 when the named files still gate, when
    a file the fix had to write was not writable, when the editor refused a claim, or when
    the run introduced a gating error into a file it followed a link into (A5). `outcome`, if
    given, receives {"failed": [relpath, ...]} naming every file behind a failure."""
    view = view or DiskView()
    ov, pool = view.overrides_for(files), view.pool_for(files)
    run = FixRun(cfg, view.writable)
    # pass 1: ids
    errs, claims, _ = run_checks(cfg, files, overrides=ov, resolve=pool, known_as=view.known_as)
    taken = {c.fields["id"] for c in claims if c.fields.get("id")} | corpus_ids(cfg)
    edits = {}  # relpath -> [(lineno, edit_fn)]
    for e in errs:
        if e.fix and e.fix[0] == "id":
            c = e.fix[1]
            edits.setdefault(c.file, []).append(_id_edit(c, new_id(cfg, taken)))
    _write_edits(cfg, edits, run)
    wrote = run.wrote
    # pass 2: reciprocals and status flips (ids may be fresh); claim-level, re-parsed at
    # write time so an edit into a file outside `files` lands on that file's live lines
    errs, claims, _ = run_checks(cfg, files, overrides=ov, resolve=pool, known_as=view.known_as)
    claim_edits = {}  # relpath -> {claim id -> {"append": [pairs], "status": value|None}}
    for e in errs:
        if not e.fix:
            continue
        if e.fix[0] == "reciprocal":
            _, c, recip, val = e.fix
            slot = claim_edits.setdefault(c.file, {}).setdefault(c.fields["id"], {"append": [], "status": None})
            slot["append"].append(f"{recip}: {val}")
            if recip == "superseded-by":
                slot["status"] = "superseded"  # mechanically entailed by the link (R1)
        elif e.fix[0] == "status":
            c = e.fix[1]
            slot = claim_edits.setdefault(c.file, {}).setdefault(c.fields["id"], {"append": [], "status": None})
            slot["status"] = "superseded"
    _apply_claim_edits(cfg, claim_edits, run)
    if do_format:
        n = format_pass(cfg, files, run, view)
        if not quiet:
            print(f"format: {n} brace(s) reflowed to the indented-brace form "
                  f"(width {FORMAT_WIDTH})")
    if not quiet or announce:
        for rel in sorted(wrote):
            print(f"wrote: {view.printed(rel)}")
    for rel in sorted(run.blocked):
        say_why_not_written(view, rel)
    # in hook context every remedy this run prints names the hook-mode fix (round 4, W6 = the round-3 check's L4):
    # the plain `kb-lint fix` has no working-tree rule, so it can write into a file holding another session's draft
    hook = isinstance(view, IndexView)
    again = HOOK_FIX if hook else "`kb-lint fix`"
    introduced = _introduced(cfg, run, files, view)
    for rel, found in introduced:
        print(f"kb-lint: this fix run introduced a gating error into {rel}, a file it followed a "
              f"link into -- the run fails; fix what is named, then run {again} again:",
              file=sys.stderr)
        for e in (hook_hints(found) if hook else found):
            print(f"  {rel}:{e.line}  {e.check}  {e.msg}", file=sys.stderr)
    errs, claims, nfiles = run_checks(cfg, files, overrides=ov, resolve=pool, known_as=view.known_as)
    if hook:
        hook_hints(errs)
        view.name_the_links(errs)
    if not quiet:
        print("fix: done; re-check follows")
    rc = report(errs, claims, nfiles, quiet=quiet, fix_cmd=HOOK_FIX.strip("`") if hook else "kb-lint fix")
    if outcome is not None:
        gating = {e.file for e in errs if e.cls == "G"}
        outcome["failed"] = sorted(view.printed(rel) for rel in gating | run.blocked | set(run.refused)
                                   | {rel for rel, _ in introduced})
    return 1 if (run.refused or run.blocked or introduced) else rc


def _introduced(cfg, run, files, view):
    """[(relpath, [Err])] for every file this run wrote that the caller did not name -- a file
    it followed a link into -- where THIS run introduced a gating finding (A5, stated default S2
    of the 2026-09-24 build review). The file is checked twice, as it stood before the run and
    as it stands now, each against the rest of the corpus at the same moment, and the gating
    findings are compared as (check, message) multisets, so a finding that only moved lines is
    not new. An error that was already there stays unsurfaced: R3 keeps the gate on the named
    files, and that is not reopened."""
    named = {view.known_as(f) for f in files}
    before_ov = {view.known_as(cfg["dir"] / rel): text for rel, text in run.pre.items() if text is not None}
    out = []
    for rel in sorted(run.wrote):
        p = cfg["dir"] / rel
        if view.known_as(p) in named:
            continue
        pool = view.pool_for([p])
        before, _, _ = run_checks(cfg, [p], overrides=before_ov, resolve=pool, known_as=view.known_as)
        after, _, _ = run_checks(cfg, [p], resolve=pool)
        seen = Counter((e.check, e.msg) for e in before if e.cls == "G" and e.file == rel)
        found = []
        for e in after:
            if e.cls != "G" or e.file != rel:
                continue
            if seen[(e.check, e.msg)]:
                seen[(e.check, e.msg)] -= 1
            else:
                found.append(e)
        if found:
            out.append((rel, found))
    return out


def _brace_field_span(c, key):
    """Where `key`'s value sits in the claim's metadata brace, as (lineno, lo, hi) raw columns
    on ONE physical line, or None when the key is absent or its value spans a line break.

    The edit is brace-scoped and key-anchored (A2 of the 2026-09-24 build review; ruling R2
    named kb_capture.apply_to_brace's shape): the brace is the one the parser itself found
    (find_meta_brace over the joined item text), and the key is matched only at the START of a
    pair, walking the pairs quote-aware the way split_pairs does. `status:` in the claim's
    prose, or inside a quoted value such as `why: "the status: quo"`, can never match -- the
    line-wide regex this replaces rewrote both, and could delete the brace's `{id: ...`."""
    joined, posmap = scan_brace(c.text_lines)
    meta = find_meta_brace(joined)
    if meta is None:
        return None
    lo_seq, hi_seq = meta
    start, in_q = lo_seq + 1, False
    for i in range(lo_seq + 1, hi_seq + 1):
        ch = joined[i]
        if i < hi_seq and ch == '"':
            in_q = not in_q
        if i == hi_seq or (ch == "," and not in_q):
            seg = joined[start:i]
            m = re.match(r"\s*" + re.escape(key) + r":\s*", seg)
            if m:
                vs, ve = start + m.end(), start + len(seg.rstrip())
                if ve <= vs:
                    return None
                (l1, c1), (l2, c2) = posmap[vs], posmap[ve - 1]
                return (l1, c1, c2 + 1) if l1 == l2 else None
            start = i + 1
    return None


def _edit_claim(run, relpath, c, lines, ed):
    """One claim's appends and status flip, judged against its LIVE brace (A1): a value the
    brace already holds is a no-op, never a second key; another value for a key it holds is
    refused, and then nothing is written onto the claim. A status is REPLACED in place through
    _brace_field_span (A2), or appended when the claim has none."""
    add, pending = [], {}
    for pair in ed["append"]:
        key, val = pair.split(": ", 1)
        have = c.fields.get(key, pending.get(key))
        if have == val:
            continue
        if have is not None:
            run.refuse(relpath, c, f"it already carries {key}: {have}, and the fix would add "
                                   f"{key}: {val} beside it -- a single-valued key cannot hold both")
            return
        pending[key] = val
        add.append(pair)
    status, have = ed["status"], c.fields.get("status")
    if status and have == "deprecated":
        run.refuse(relpath, c, f"it is deprecated, and the fix would set status: {status} -- "
                               "a tombstone is never flipped")
        return
    span = None
    if status and have not in (None, status):
        span = _brace_field_span(c, "status")
        if span is None:
            run.refuse(relpath, c, "its status: value could not be located on one line of its "
                                   "brace, so it cannot be replaced safely")
            return
    elif status and have is None:
        add.append(f"status: {status}")
    if add:   # at the closing brace, which lies after every value on its line
        ln, col = c.brace_close
        lines[ln - 1] = lines[ln - 1][:col] + ", " + ", ".join(add) + lines[ln - 1][col:]
    if span:
        ln, lo, hi = span
        lines[ln - 1] = lines[ln - 1][:lo] + status + lines[ln - 1][hi:]


def _apply_claim_edits(cfg, claim_edits, run=None):
    """Apply per-claim edits by re-parsing each file from disk and locating the claim by id,
    so the coordinates are the file's live ones whether or not it was in the checked set.
    Appends land at the closing brace; a status is REPLACED in place (never appended
    twice -- the additive form is how a duplicate key gets written). Returns the relpaths
    written."""
    run = run or FixRun(cfg)
    for relpath, per_claim in claim_edits.items():
        p = cfg["dir"] / relpath
        if not run.may_write(relpath):
            continue
        claims, _errs, _meta = check_file(p, cfg)
        lines = p.read_text(encoding="utf-8").split("\n")
        for c in sorted(claims, key=lambda c: -(c.brace_close[0] if c.brace_close else c.line)):
            kid = c.fields.get("id")
            if kid in per_claim and c.brace_close:
                _edit_claim(run, relpath, c, lines, per_claim[kid])
        run.write(relpath, "\n".join(lines))
    return sorted(run.wrote)


def _id_edit(c, kid):
    if c.brace_open:
        ln, col = c.brace_open
        return (ln, lambda line: line[:col + 1] + f"id: {kid}, " + line[col + 1:])
    ln = c.text_lines[-1][0]
    return (ln, lambda line: line.rstrip() + f" {{id: {kid}}}")


def _write_edits(cfg, edits, run=None):
    """Line-level edits (id assignment). Returns the relpaths written."""
    run = run or FixRun(cfg)
    for relpath, lst in edits.items():
        p = cfg["dir"] / relpath
        if not run.may_write(relpath):
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        for ln, fn in sorted(lst, key=lambda t: -t[0]):  # bottom-up keeps lines valid
            lines[ln - 1] = fn(lines[ln - 1])
        run.write(relpath, "\n".join(lines))
    return sorted(run.wrote)


# ---------------------------------------------------------------- strip

def do_strip(cfg, files, outdir):
    """Emit the control-arm corpus: same content, evidence structure removed."""
    for f in files:
        # by the key, since git may hold the claims folder in other capitals than the disk
        rel = (below(Path(cfg["kb_path"]).as_posix(), f.relative_to(cfg["dir"]).as_posix())
               or in_claims_folder(cfg, f.relative_to(cfg["dir"]).as_posix())
               or f.relative_to(cfg["dir"] / cfg["kb_path"]))
        text = f.read_text(encoding="utf-8")
        fm_text, body_lines, body_start = split_frontmatter(text)
        cls, fm_out = "claim", []
        if fm_text is not None:
            try:
                fm = dirty_load(fm_text, allow_flow_style=True).data
                cls = classify(fm, cfg)
            except Exception:
                fm = None
            skip = False
            for line in fm_text.split("\n"):
                if not line.startswith(" "):
                    skip = line.split(":")[0].strip() == "evidence"
                if not skip:
                    fm_out.append(line)
        if f.name in cfg["reserved"] or cls != "claim":
            out_text = text
        else:
            claims = parse_claim_items(body_lines, body_start, "", [], cfg)
            spans = {c.line - body_start: c for c in claims}
            out, i = [], 0
            while i < len(body_lines):
                c = spans.get(i)
                if c is None:
                    out.append(body_lines[i])
                    i += 1
                    continue
                last = c.text_lines[-1][0] - body_start
                if not c.kind_valid:
                    out.extend(body_lines[i:last + 1])  # passthrough, don't invent
                else:
                    out.append("- " + c.text)  # kind tag + brace gone; wrap collapsed
                    for j in range(i + 1, last + 1):
                        if body_lines[j].lstrip().startswith("- "):
                            out.append(body_lines[j])  # keep inert nested bullets
                i = last + 1
            head = ["---", *fm_out, "---"] if fm_out else []
            out_text = "\n".join(head + out)
        if outdir:
            dest = Path(outdir) / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            write_utf8(dest, out_text)
        else:
            print(out_text)
    if outdir:
        print(f"strip: control arm written to {outdir}")
    return 0


# ---------------------------------------------------------------- stats

def do_stats(cfg, files):
    errs, claims, nfiles = run_checks(cfg, files)
    kinds, methods, confs = {}, {}, {}
    nfields, inherit = 0, 0
    for c in claims:
        kinds[c.kind] = kinds.get(c.kind, 0) + 1
        nfields += len(c.fields)
        if c.kind == "fact" and "v" in c.fields:
            m = c.fields["v"].split()[0]
            methods[m] = methods.get(m, 0) + 1
            if "src" not in c.fields and m != "unverified":
                inherit += 1
        if "conf" in c.fields:
            confs[c.fields["conf"]] = confs.get(c.fields["conf"], 0) + 1
    print(f"files: {nfiles}  claims: {len(claims)}  "
          f"gating-errors: {sum(1 for e in errs if e.cls == 'G')}")
    print(f"per kind: {kinds}")
    print(f"fact v: methods: {methods}  ({inherit} facts lean on the {{src}} default)")
    print(f"conf distribution: {confs}")
    if claims:
        print(f"fields/claim: {nfields / len(claims):.1f}")
    q = sum(n for m, n in methods.items() if m in ("model-inferred", "unverified"))
    print(f"quarantine share (T3/T4 facts): {q}")
    print("n/a until P2+: first-commit failure rate (hook log), never-served claims "
          "(no serving record is kept)")
    return 0


# ---------------------------------------------------------------- index refresh (a2)

def is_claim_line(line):
    """The linter's real claim predicate: a top-level '- [kind] ...' bullet whose tag matches
    KIND_RE. parse_claim_items detects items by the '- ' prefix ALONE and validates the kind
    separately (L3); this predicate folds both into one test -- identical outcomes on every
    lint-green file, which is where index counting matters (ARCH-004: don't re-implement the
    authority in kb_capture). '- [ ] todo' is excluded (a
    space is not [a-z-]+); '- [x] done' DOES match (kind 'x'), exactly as the parser treats it --
    an invalid kind is then rejected by the L3 kind-enum check, so a '- [x]' line can never reach a
    committed (lint-green) concept file where the count matters. Nested/indented bullets don't
    match (no '- ' at column 0)."""
    return line.startswith("- ") and bool(KIND_RE.match(line[2:]))


def index_topic_files(cfg):
    """[(path, relpath under kb_path)] for every topic file kb/index.md lists -- the ONE definition of that set,
    which refresh_index renders and kb_capture checks before a write (W4). Reserved files (cfg['reserved'], by
    BASENAME, so a nested foo/index.md is reserved too, per check_file) and any '_'-prefixed path segment are
    excluded, and so is a file that a link takes out of the knowledge base (leave_out_foreign)."""
    kb_root = cfg["dir"] / cfg["kb_path"]
    reserved = set(cfg["reserved"])
    out = []
    for f in leave_out_foreign(cfg, topic_files(kb_root)):
        rel = f.relative_to(kb_root).as_posix()
        if f.name in reserved or any(p.startswith("_") for p in rel.split("/")):
            continue
        out.append((f, rel))
    return out


def unwritable_index_names(cfg):
    """The relpaths (from the instance root) of topic files the index would list whose NAME cannot be written as UTF-8:
    on Windows half of a surrogate pair, which an earlier --topic could create, elsewhere a name of bytes that are
    not UTF-8. refresh_index would meet it after a capture had already written its claim, so kb_capture asks first and
    writes nothing."""
    return [f"{cfg['kb_path']}/{rel}" for _f, rel in index_topic_files(cfg) if not is_utf_8(rel)]


def unencodable_index_names(cfg):
    """The same names as a message can show them, with the bad character written as an escape."""
    return [name.encode("utf-8", "backslashreplace").decode("utf-8") for name in unwritable_index_names(cfg)]


def refresh_index(cfg):
    """Regenerate kb/index.md (the infuse artifact, spec §9) so the concept list stays current
    after a capture. Preserves the existing okf_version frontmatter; one line per concept file
    with its real claim count (is_claim_line, not a raw '- [' prefix that over-counts task items).
    Reserved files (cfg['reserved'], by BASENAME -- so a nested foo/index.md is reserved too, per
    check_file) and any '_'-prefixed path segment are excluded. index.md is itself reserved (body
    not claim-parsed), so the plain list lines are safe. Idempotent. Lives in kb_lint (not
    kb_capture) so it reuses cfg['reserved'] + the parser predicate rather than duplicating them
    (ARCH-004/CODE-003/CODE-004)."""
    # index.md itself is read and written where it stands: if it is a link to a file elsewhere, that
    # file is written, although a walk may have named it as not read.
    kb_root = cfg["dir"] / cfg["kb_path"]
    index = kb_root / "index.md"
    fm = '---\nokf_version: "0.1"\n---\n'
    if index.is_file():
        txt = index.read_text(encoding="utf-8")
        if txt.startswith("---"):
            close = txt.find("\n---", 3)
            if close != -1:
                fm = txt[:close + 4].rstrip("\n") + "\n"
            else:
                # CODE-005: unclosed frontmatter -- WARN, do not silently substitute the default
                # (that would discard the operator's okf_version block). Keep the default only
                # after saying so, so a malformed fence is a visible fix-me, not silent data loss.
                print(f"kb-lint: WARNING {index} has an unclosed frontmatter fence; keeping the "
                      "default okf_version -- fix the closing '---'", file=sys.stderr)
    concepts = []
    for f, rel in index_topic_files(cfg):
        n = sum(1 for ln in f.read_text(encoding="utf-8").splitlines() if is_claim_line(ln))
        concepts.append((without_ending(rel), n))
    body = ("\n".join(f"- {slug} ({n} claim{'' if n == 1 else 's'})" for slug, n in concepts)
            if concepts else "_(empty -- capture lands concepts here)_")
    write_utf8(index, fm + "\n# kb index\n\n" + body + "\n")
    return index


# ---------------------------------------------------------------- main

def main():
    sub = {"check", "fix", "strip", "stats"}
    argv = sys.argv[1:]
    if not argv or argv[0] not in sub:
        argv = ["check"] + argv  # check is the default subcommand

    ap = argparse.ArgumentParser(prog="kb-lint", description=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("paths", nargs="*", help="files/dirs (default: kb_path)")
    common.add_argument("--config", help="explicit .kb-lint.yml (default: walk-up)")
    common.add_argument("--changed", action="store_true",
                        help="the staged topic files only: below kb_path, ending in .md in any capitals")
    common.add_argument("--hook", action="store_true",
                        help="caller is a git hook: an unreadable staged-file list is a "
                             "failure, not an empty list (#51); with --changed, check and fix judge "
                             "the commit from git's index and refuse one that holds a file which a "
                             "link takes out of the knowledge base, or whose place could not be "
                             "found out, or a topic file whose name is not UTF-8")
    common.add_argument("--quiet", action="store_true")
    sp.add_parser("check", parents=[common])
    p_fix = sp.add_parser("fix", parents=[common])
    p_fix.add_argument("--format", action="store_true",
                       help="normalize brace formatting (P2)")
    p_fix.add_argument("--materialize", action="store_true",
                       help="expand defaults in place (RESERVED for gate G1)")
    p_strip = sp.add_parser("strip", parents=[common])
    p_strip.add_argument("--out", help="write control-arm tree here (default: stdout)")
    sp.add_parser("stats", parents=[common])
    args = ap.parse_args(argv)

    start = place(args.paths[0]) if args.paths else Path.cwd()
    if start.is_file():
        start = start.parent
    cfg_path = given_config(args.config) if args.config else find_config(start)
    if not cfg_path or not cfg_path.is_file():
        die("no .kb-lint.yml found (walk-up from target; or pass --config)")
    cfg = load_config(cfg_path)

    if args.cmd == "fix" and args.materialize:
        die("--materialize is reserved for gate G1 (v0.2): defaults expansion is "
            "admitted only after the write-friction + no-laundering audit")

    status = fix_as_permitted(run, args, cfg) if args.cmd == "fix" else run(args, cfg)
    if args.cmd in ("check", "fix"):
        say_alike()
    return status


def run(args, cfg):
    files = collect_files(cfg, [place(p) for p in args.paths], args.changed,
                          hook=args.hook)
    if args.changed and args.hook and args.cmd in ("check", "fix"):
        refuse_names(cfg)
        if refuse_commit(cfg):
            return 1
    if not files:
        if not args.quiet:
            n = len(_NAMED_AS_NOT_READ)
            print("OK: nothing to lint"
                  + (f" - {n} file{'' if n == 1 else 's'} left out, named on standard error" if n else ""))
        return whole_or_1(0) if args.cmd == "check" else 0
    # where the corpus is read from: disk -- or, in hook context, the INDEX, staged files
    # included, so a commit is judged on what it will contain (R3, A7), less the foreign files
    # that leave_out_foreign has named, and the fix writes only files whose working tree equals
    # their staged copy (OR4)
    view = DiskView()
    if args.changed and args.hook:
        view = IndexView(cfg, files)
        files = view.judged_once(files)
    if args.cmd == "check":
        errs, claims, nfiles = run_checks(cfg, files, overrides=view.overrides_for(files),
                                          resolve=view.pool_for(files), known_as=view.known_as)
        if isinstance(view, IndexView):
            hook_hints(errs)
            view.name_the_links(errs)
            gate_unfixed(errs)
            return whole_or_1(report(errs, claims, nfiles, quiet=args.quiet, fix_cmd=HOOK_FIX.strip("`")),
                              under_hook=True)
        return whole_or_1(report(errs, claims, nfiles, quiet=args.quiet))
    if args.cmd == "fix":
        return apply_fixes(cfg, files, do_format=args.format, quiet=args.quiet,
                           view=view, announce=args.hook)
    if args.cmd == "strip":
        return do_strip(cfg, files, args.out)
    if args.cmd == "stats":
        return do_stats(cfg, files)


if __name__ == "__main__":
    sys.exit(main())
