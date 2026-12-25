"""The macOS clipboard: standard library only, through osascript, which macOS brings.

`set_clipboard` hands the message to the script beside this file, setclip.js, as two files:
the HTML and the plain text. The script empties the clipboard and puts both on it in one go,
so a paste target that understands HTML gets the formatting and any other gets the text.

The two files lie in a folder that only this user can read, made for this one call inside
the temporary folder, and they are removed again whatever happens: a message is not left on
disk by a copy.

The clipboard is not read back here. The script itself throws where the system refuses the
data, and osascript then ends with a status other than 0, which is raised as this module's
error.
"""

from __future__ import annotations

import os
import subprocess
import tempfile

__all__ = ["MacClipboardError", "set_clipboard"]

_OSASCRIPT = ["osascript", "-l", "JavaScript"]
_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setclip.js")
_SECONDS = 60


class MacClipboardError(RuntimeError):
    """The clipboard could not be set through osascript."""


def set_clipboard(html: str, text: str, program: list[str] | None = None) -> None:
    """Replace the clipboard contents with the HTML fragment and its plain text.

    `program` stands in for the first three words of the command, `osascript -l JavaScript`,
    so that the hand-over can be tested where there is no osascript. The tool never passes it.
    """
    command = list(_OSASCRIPT if program is None else program)
    folder = None
    try:
        folder = tempfile.mkdtemp(prefix="aor-comm-")
        html_file = os.path.join(folder, "message.html")
        text_file = os.path.join(folder, "message.txt")
        with open(html_file, "wb") as out:
            out.write(("<meta charset='utf-8'>" + html).encode("utf-8"))
        with open(text_file, "wb") as out:
            out.write(text.encode("utf-8"))
        done = subprocess.run(
            command + [_SCRIPT, html_file, text_file],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise MacClipboardError(f"{command[0]} did not end within {_SECONDS} seconds") from exc
    except OSError as exc:
        raise MacClipboardError(
            f"the message could not be handed to {command[0]} ({type(exc).__name__})"
        ) from exc
    finally:
        if folder is not None:
            _remove(folder)
    if done.returncode != 0:
        raise MacClipboardError(f"{command[0]} ended with status {done.returncode}")


def _remove(folder: str) -> None:
    """Remove the two files and their folder; what is already gone is no error."""
    for name in ("message.html", "message.txt"):
        try:
            os.unlink(os.path.join(folder, name))
        except OSError:
            pass
    try:
        os.rmdir(folder)
    except OSError:
        pass
