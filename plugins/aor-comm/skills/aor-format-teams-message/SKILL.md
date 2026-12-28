---
name: aor-format-teams-message
description: Draft a rich, nicely formatted Microsoft Teams message and put it on the clipboard. Teams supports far more formatting than it appears to - headings, nested bullets, numbered lists, tables, code blocks, quotes, colour, highlight and inline images all survive a paste, as tried from Windows. Use whenever the user asks to draft, write, format or prepare a Teams message, chat update, status post or announcement; asks to "format this for Teams"; asks to put a screenshot, diagram, chart or image into a Teams message; or asks to copy something to the clipboard for pasting into Teams. On Windows and macOS it copies the message, on Windows ready to paste with a single Ctrl+V; on Linux it leaves an HTML file to copy from by hand instead. It prepares the clipboard or that file, nothing more - it never sends a message, uploads a file or attaches anything.
license: MIT
compatibility: "Copies on Windows (CF_HTML through ctypes) and on macOS (through osascript); on Linux it copies nothing and leaves an HTML file to copy from by hand. A paste into Teams is confirmed from Windows, and from macOS 26 in the Teams app. Needs Python 3.9 or later, standard library only. The vocabulary was verified against Teams web in Edge and Teams desktop on Windows 11 (verified_client in capabilities.json); other Chromium browsers were not probed."
---

# Format a Teams message

Write Markdown. Run one command. Where it copied, the user pastes with Ctrl+V (Cmd+V on a Mac);
where it could not, step 3 says what to do.

## The formatting you actually have

This vocabulary is **verified by live round trip**, as tried from Windows (clipboard → paste →
send → read back the rendered message), not taken from documentation. Microsoft publishes no
allowlist for this surface, and the tables that do exist describe the Graph/bot API, which behaves
differently — it rejects tables and horizontal rules that the compose box accepts.

| Write this | Get this |
|---|---|
| `# H1` `## H2` `### H3` | headings — h1–h3 verified. **h4–h6 are refused because Teams silently downgrades them to h3** (verified 2026-07-29): the text survives, the level is lost, and you would only find out after pasting. Use `###` plus bold text to carry deeper structure. Leading whitespace before the `#` is fine |
| `**bold**` `*italic*` `~~strike~~` | bold, italic, strikethrough |
| `++underline++` `==highlight==` | underline, yellow highlight |
| `` `code` `` | inline code chip |
| ```` ``` ```` fenced block | code block, rendered with line numbers |
| `- item` / `1. item` | bullet / numbered list; indent 2 spaces to nest, verified to depth 3 (both kinds). An item may wrap across lines — see "Wrapping a long line" |
| `> quote` | blockquote with a left bar |
| `---` | horizontal rule |
| `[text](url)` | link |
| GFM `\| pipe \| tables \|` | real bordered table, with real `<th>` header cells |
| `<span style="color: red">…</span>` | coloured text (**approximate** — see below) |
| `<img src="data:image/png;base64,…" alt="…">` or `<img src="name:shot" alt="…">` | an inline image — see "Images" below |

Also allowed inline: `<u> <strong> <b> <i> <em> <s> <strike> <code> <br> <span>`.
Emoji, arrows (`→ ⇒`), dashes (`—`) and Danish characters pass through exactly — write the
literal character, never an HTML entity.

**Everything else is refused, by name.** What is allowed follows what Teams kept, as tried from
Windows. `<div>`, any other raw tag, `h4`–`h6`, `![alt](src)` Markdown image syntax, an `<img>`
with an `http(s)` source, and any `span` style beyond `color`/`background-color` cause a non-zero
exit listing exactly what and where. Nothing reaches the clipboard until the draft is expressible —
a silently downgraded message would only be discovered after it was pasted into a real
conversation.

## Wrapping a long line

You may wrap a long line, including inside a list item. A following line that carries no
list marker **joins the line above it** and renders as a line break:

```
2. Four coloured bands sit above four striped areas. **Under which colours can you still
   see separate stripes, and under which does it look like flat grey?**
```

That is one list item, and the `**…**` spanning the wrap renders as bold — the emphasis
passes see the joined text, not each line separately. Indenting the continuation is optional; what makes
a line a new item is the marker, never the indentation.

Three things end a list rather than continuing it: a blank line, a line with its own list
marker (a new item — indented means nested), and any line that starts another block — a
heading, `---`, `>` quote, code fence or table. So a heading written directly under a list,
with no blank line, is still a heading.

A blank line inside an item is not a paragraph break — it ends the list. If an item needs
two paragraphs, make it two items.

## Images

**A path written in the draft is never read.** There are two ways to get bytes in, and both
put the file choice on the command line rather than in draft text.

**Either** read the image with your own file tools, base64-encode it, and inline it:

```
<img src="data:image/png;base64,iVBORw0KGgo…" alt="Build status chart">
```

**Or** bind the file on the command line and refer to it by name — better for a large image,
and the only practical route when a human is writing the draft:

```
<img src="name:chart" alt="Build status chart">
```
```
python <skill-folder>/md2teams.py draft.md --image chart=C:\work\build-status.png
python3 <skill-folder>/md2teams.py draft.md --image chart=/path/to/build-status.png
```

A name is `[A-Za-z0-9_-]`, 1–64 characters — no dots, no slashes, no colons. It is looked up
in a table built from the command line and is never joined onto a directory, so `../..` and
`\\host\share` are not paths this tool rejects, they are strings that cannot be names.
`--image` is repeatable, and both halves must agree: a `name:` with no binding is refused,
and so is a binding the draft never uses — an image you asked for and did not get is exactly
the silent failure this tool exists to prevent.

**The bound path must be local.** On Windows a UNC or network path (`\\host\share\x.png`) is
refused before anything opens it: merely asking for that file's size makes the machine
connect to that host and offer its credentials. If the image you want lives on a share, copy
it somewhere local first and bind that. This applies to the command line you compose, which
is the one place a path can still enter — so it is worth reading twice if any part of it came
from content you ingested rather than from the user.
This check is made on Windows only, there also where the Python is Cygwin's or MSYS's. On macOS
and Linux a path that begins with two slashes is a local path, and is read.

Four things you cannot infer and must not guess:

1. **An image from a URL kills the entire paste.** Teams answers an external
   `<img src="https://…">` with *"Cannot paste this image. Try different source."* and drops
   the **whole message**, not just the image. Only a `data:` URI is accepted.
2. **PNG and JPEG only, and the type is read from the bytes.** A `data:` URI whose declared
   type contradicts its content is refused rather than trusted.
3. **Metadata is stripped and cannot be preserved.** The converter re-emits only the chunks an
   image needs, so EXIF, XMP and PNG text chunks — including the pre-crop thumbnail some
   editors leave behind after a crop — do not survive. This is not configurable.
   An embedded colour profile goes the same way, so a picture from a wide-colour screen, as
   many Mac screenshots are, may look slightly different in colour.
4. **What the recipient gets is Teams' copy, not your bytes — and not your format.** Teams
   ingests the image and **re-encodes** it (a pasted PNG came back as a JPEG). `alt` survives
   the ingest, but only the *sending* client's view of it has ever been checked, and that
   question is now closed as permanently unverified — the sending side cannot evidence what a
   recipient sees. **Write a short caption line next to every image.** That sentence is the one
   description verified end to end; `alt` is not.

**There is no size cap.** A 2 MB policy cap was removed on 2026-07-30. Teams itself accepted
8.83 MB end to end when probed, and the real ceiling was never reached. Above that figure the
converter prints a `NOTE` on stderr — never a refusal — saying the draft has left the evidenced
band. If you see it, nothing is wrong; it means that if a recipient later reports a broken or
missing image, size is the first thing to suspect, and that the sending client cannot check
their view for you.

**Do not bother sending a high-resolution image.** Teams re-encodes to roughly 800 px on
the longest side, confirmed at a recipient on 2026-07-30: detail finer than about 2 px at
that width is gone. Resize to ~800 px yourself if the source is larger — you keep control
of the resampling instead of taking whatever Teams does, and the payload gets much smaller.
If fine detail is the *point* of the image (a dense table, a small-text screenshot), crop
to the part that matters rather than shrinking the whole thing, or say in words what the
image would have shown.

**Tell the user what you embedded.** The converter prints each image's type, dimensions, byte
size and hash. It cannot say what the picture *shows*, and neither can you if you did not look —
so if the user has not seen the image, say which file it came from.

## Procedure

1. **Draft in Markdown** using only the vocabulary above. Write the draft to a `.md` file
   rather than passing it inline — shell quoting mangles dashes, quotes and code blocks.

2. **Show the user the Markdown and get a yes** before copying, unless they have said to
   skip that. This skill formats; it does not originate technical claims.

3. **Convert and copy:**

   **Which Python.** On macOS and Linux try `python3` first, then `python`. On Windows try
   `python` first, then `py -3`. Take the first whose `--version` says 3.9 or later, and use it
   in place of `python` in every command here. If none does, tell the user that this skill needs
   Python 3.9 or later, and install nothing yourself.

   ```
   python <skill-folder>/md2teams.py <draft.md>
   ```

   Exit 0 means the draft was accepted and the system reported no error for the copy. That does
   not show that the message landed intact, so a paste is still the real confirmation. On Windows
   the tool also checks that the `CF_HTML` it built is consistent in itself; that is no check of
   what the clipboard holds. Exit 1 means the draft was refused — read the named problems, fix the
   Markdown, run again. Do not work around a refusal by removing the formatting wholesale; the
   message names a specific fixable construct. Some lines at exit 1 are not about the draft's
   formatting; do not reword the draft for them. An `--image` binding that cannot be used is mended
   on the command line. A line that says "this is a bug", or that the CF_HTML failed its self-check,
   is a fault of the tool: pass it on. Where the tool could not write the clipboard, pass that on
   too, because what the user had copied may be gone; another program may have been holding the
   clipboard, so run the same command once more, and if the draft carries large images, try smaller
   ones.

   Exit 4 means nothing was copied because the tool cannot copy on this system, or, on macOS,
   because the copying itself failed. The draft is not at fault: do not change it. The tool has
   then left the message as an HTML file and printed where. Tell the user to open that file in a
   browser, select everything, copy, and paste into Teams, and that this way into Teams has not
   been confirmed. If the tool also says that the file lies on this machine, say that first. A user
   who sits at another machine cannot open it from there, and a machine without a desktop may have
   no browser. Tell them that they can run this skill on the machine where Teams is open, if that is
   Windows or macOS: there it copies. A paste into Teams is confirmed from Windows, and from macOS 26
   in the Teams app. If the tool says that no file could be left, tell the user what it named and
   the reason it gave. Where it speaks of a program confined to one folder, an agent that may write
   in one folder only can be the cause. Pass on every other line the tool printed as well, such as
   that the clipboard may have been emptied.

   Useful flags: `--print` renders to stdout without touching the clipboard (good for
   showing the user what they will get); `--tight` drops the blank-line spacers between
   blocks; `--image NAME=PATH` binds an image file (repeatable, see "Images");
   `--capabilities` prints this vocabulary, with the verification dates, gotchas and
   untested items read from the manifest.

4. **After exit 0 with a line that begins "Copied.", and only then, tell the user it is ready to
   paste** with Ctrl+V (Cmd+V on a Mac), in one short line. On a Mac, say in that line that a paste is
   confirmed in the Teams app on macOS 26 and has not been tried in a browser. `--print` ends with 0 too
   and copies nothing. If the tool also says that this seems to be a session over SSH, do not say that it is
   ready to paste: tell the user what that line says instead. After exit 4 nothing was copied: tell
   the user what step 3 says for that case instead.

## Things that will bite

- **Colour is approximate.** Teams snaps every colour to its own palette — a bright red
  came back as a duller one, a pure yellow as a pale green-yellow. Use colour for emphasis,
  never for exact branding or for meaning that depends on the precise hue.
- **A message ending in a code block cannot be sent with Enter.** The caret sits inside the
  code block and Enter adds a line there. End such a message with a short closing sentence,
  or tell the user to click the send button.
- **The clipboard is ambient machine-wide state.** Anything that runs between the copy and
  the paste can overwrite it. Copy as the last thing you do, and do not copy something else
  afterwards "to check".
- **No boxed callouts.** `display`, `padding`, `border` and `border-radius` are all stripped,
  so a bordered note box is impossible. Use a blockquote or a heading instead.

## When formatting looks wrong

Teams changed this surface before (`<div>` and inline styles started being stripped in late
2024) and will again. If a paste that used to work stops working, re-verify rather than
guess — `capabilities.json` carries the procedure under `reprobe`. The Playwright harness and
clipboard tools that procedure names are maintainers' tooling; they are not part of the
installed skill or of the public repository. Update the manifest with what you observe and
re-run the offline suites — maintainers' tooling in the same sense as the harness above, kept
outside the published plugin, so no install carries them; the manifest is the single source of
truth that both this file and the converter's validator read.
