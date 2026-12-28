# aor-comm

Preview `0.x`. Communication skills for agents. Today there is one: it drafts a rich Microsoft
Teams message and puts it on the clipboard. On Windows it is ready to paste with a single `Ctrl+V`;
on macOS it copies too, and a paste is confirmed in the Teams app on macOS 26; on Linux it leaves
an HTML file to copy from by hand. It prepares the clipboard or that file, nothing more — it never
sends a message, uploads a file or attaches anything.

| Skill | What it does |
|---|---|
| `aor-format-teams-message` | Turns Markdown into the formatting Teams actually keeps, as tried from Windows — headings, nested bullets, numbered lists, tables, code blocks, quotes, colour, highlight and inline images — and writes it to the clipboard, on Windows as `CF_HTML`; on Linux it leaves an HTML file instead. Refuses, naming the construct, rather than silently dropping what Teams, as tried from Windows, cannot render. |

## Requirements

- **Windows:** copies; a paste into Teams is confirmed in Teams web in Edge and the Teams desktop
  app, on Windows 11. **macOS:** copies through `osascript`, which macOS brings; a paste
  into Teams is confirmed in the Teams app on macOS 26, tried by one person, once: all 22 lines of
  a test message kept their formatting. Not tried: Teams in a browser on a Mac. That the picture
  also reaches the person you write to has not been seen yet. Copying was checked on macOS 15 and
  26, other versions are not checked. **Linux:** nothing is copied; the message is left as an HTML
  file to copy from by hand, and that way into Teams has not been tried.
- **Python 3.9 or later**, on `PATH` as `python3` or `python` on macOS and Linux, and as `python`
  or `py -3` on Windows.
- **No third-party dependencies.** Standard library only, so there is no `requirements.txt` and
  nothing to install.

## Using it

Write Markdown and run this command. If it says "Copied.", paste into Teams.

```
python <plugin-root>/skills/aor-format-teams-message/md2teams.py <file.md>
```

On macOS and Linux write `python3` where these commands say `python`, if that is the name your
Python has.

The vocabulary it targets is **verified by live round trip** — clipboard, paste, send, then read
the rendered message back — rather than taken from documentation. Microsoft publishes no allowlist
for this surface, and the tables that do exist describe the Graph and bot APIs, which behave
differently: they reject tables and horizontal rules that the compose box accepts. What was
verified, and against which clients, is recorded in
[`capabilities.json`](skills/aor-format-teams-message/capabilities.json); it was probed against
Teams web in Edge and Teams desktop on Windows 11, and other Chromium browsers were not; one
test message, pasted from a Mac, is recorded there too.

Ask for what the tool knows it can do:

```
python <plugin-root>/skills/aor-format-teams-message/md2teams.py --capabilities
```

## Refusal rather than silent loss

A construct Teams cannot render, as tried from Windows, is **refused by name**, at a non-zero
exit, with nothing copied. The alternative — dropping it quietly — puts a message on the clipboard that looks finished and
is not, and the person pasting it has no way to tell. A refusal is recoverable; a silent
downgrade discovered after sending is not.

## Checking it runs here

The plugin ships a smoke test rather than its development suites, so an adopter can confirm that
the tool starts, renders and refuses on their own machine without inheriting a test tree they did
not ask for:

```
python <plugin-root>/smoke-test.py
```

Five falsifiable checks, `GREEN — 5 of 5` when all five hold. None of them copies anything, so
green does not show that the tool can copy on this machine, or that a paste into Teams works.

## Not in this preview

- **No sending.** The clipboard, or the HTML file left where nothing is copied, is the whole
  surface. Nothing is posted, uploaded or attached.
- **Off Windows a paste is confirmed in the Teams app on macOS 26 only.** See "Requirements".
- **One client family verified in full.** Teams web in Edge and Teams desktop on Windows 11; in the
  Teams app on macOS 26 one test message was pasted, once; other browsers are unprobed rather than
  known-broken.

MIT licensed — see `LICENSE`.
