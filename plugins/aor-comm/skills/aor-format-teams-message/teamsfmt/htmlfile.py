"""The message as one HTML file, for the systems where this tool cannot copy.

Where nothing can be put on the clipboard, the message is left as a file to open in a browser
and copy from by hand. Three rules shape this module:

* The file lies in a folder of the tool's own inside the temporary folder, and that folder is
  the user's alone. On Linux the temporary folder is as a rule /tmp, which every user of the
  machine shares: so the folder is made with mode 0700, looked at before every use, and never
  used when it is a link, is no folder, or belongs to somebody else. The file is made new, in
  a way that fails where its name exists already, also as a link.
* The last message is deleted when the next is made. A message is something its author chose
  to send to somebody, not something to keep on disk: `leave` removes the earlier files before
  it writes, and `clear` does the same for a caller whose copy went through.
* Nothing stands inside <body> but the message: what is there is what the user selects and
  copies.

Which folder is said in one place, `folder`.
"""

from __future__ import annotations

import fnmatch
import os
import stat
import tempfile
import time

__all__ = ["HtmlFileError", "clear", "folder", "leave"]

_OURS = "message-*.html"
_HEAD = '<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>Teams message</title></head><body>\n'
_TAIL = "\n</body></html>\n"


class HtmlFileError(RuntimeError):
    """The HTML file could not be left, or an earlier one not removed. `folder` names where."""

    def __init__(self, message: str, folder: str) -> None:
        super().__init__(message)
        self.folder = folder


def folder() -> str:
    """The tool's own folder inside the temporary folder. It is not made here."""
    name = "aor-comm" if os.name == "nt" else "aor-comm-%d" % os.getuid()
    return os.path.join(tempfile.gettempdir(), name)


def _look(where: str, make: bool) -> bool:
    """True when `where` is a folder this user alone can use; False when it is not there.

    Anything else that stands at that name raises: a link, a file, somebody else's folder.
    """
    try:
        found = os.lstat(where)
    except FileNotFoundError:
        if not make:
            return False
        os.mkdir(where, 0o700)
        found = os.lstat(where)
    # On Windows a junction is a folder to lstat; its attributes say that it leads elsewhere.
    leads_elsewhere = getattr(found, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    if stat.S_ISLNK(found.st_mode) or leads_elsewhere or not stat.S_ISDIR(found.st_mode):
        raise HtmlFileError(f"{where} is a link or is not a folder; no file is left through it", where)
    if os.name != "nt":
        if found.st_uid != os.getuid():
            raise HtmlFileError(f"{where} belongs to another user; no file is left in it", where)
        if stat.S_IMODE(found.st_mode) & 0o077:
            os.chmod(where, 0o700)
    return True


def clear() -> None:
    """Remove the files earlier messages left: those named message-*.html, and never a folder.

    Where the tool's folder is not there, nothing is done and it is not made.
    """
    where = _named()
    try:
        if not _look(where, make=False):
            return
        for name in os.listdir(where):
            path = os.path.join(where, name)
            if fnmatch.fnmatchcase(name, _OURS) and not stat.S_ISDIR(os.lstat(path).st_mode):
                os.unlink(path)
    except OSError as exc:
        raise HtmlFileError(
            f"an earlier HTML file could not be removed from {where} ({type(exc).__name__})", where
        ) from exc


def leave(fragment: str) -> str:
    """Write the message as one new HTML file in the tool's folder, and give back its path.

    Every file an earlier message left is removed first. Each message gets a new name, so
    that a browser tab still showing the last one is not taken for this one.
    """
    where = _named()
    try:
        _look(where, make=True)
        earlier = set(os.listdir(where))
        clear()
        number = time.time_ns()
        while f"message-{number}.html" in earlier:
            number += 1
        path = os.path.join(where, f"message-{number}.html")
        opened = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        with os.fdopen(opened, "wb") as out:
            out.write((_HEAD + fragment + _TAIL).encode("utf-8"))
    except OSError as exc:
        raise HtmlFileError(
            f"the HTML file could not be left in {where} ({type(exc).__name__})", where
        ) from exc
    return path


def _named() -> str:
    """`folder()`, with the one failure it can have turned into this module's error."""
    try:
        return folder()
    except OSError as exc:  # Python found no temporary folder at all
        raise HtmlFileError(
            f"no temporary folder could be found ({type(exc).__name__})", "the temporary folder"
        ) from exc
