# Contributing

Thanks for looking. This repository publishes the `aor-*` agent skills, maintained by Troels Vognsen
(<agentsonrails@trvo.dk>) as a personal open-source project. Contributions are welcome; the
following is what to expect, because some of it is unusual.

## Before you spend time on a change

**Open an issue first for anything more than a fix.** Every plugin here comes out of a design record
kept outside this repository, and a change that reads as an obvious improvement may cut against a
decision already taken for a reason that is not visible in the tree. An issue costs you five minutes
and can save you an afternoon.

Small things — a typo, a broken link, a command that does not work as documented — go straight to a
pull request. No issue needed.

**These plugins are `0.x` and move.** Names, invocation strings, flags and file locations can change
in any release, with no deprecation period. A change that depends on today's shape may not survive.

## What happens to your pull request

**CI will go red, and that is by design, not your fault.** The publish-safety gate has two
detection layers. The pattern layer and the tree rules run on your PR and report normally. The
literal layer needs a private identifier list that reaches CI as an organisation secret, and GitHub
withholds organisation secrets from fork-based pull requests — so on a fork it reports "denylist not
loaded" and the `gate` job fails. Read the other layers' output; ignore that one line.

That line is the only red by design. The plugin checks need no secret and run on your pull request, on the
merge of your branch into `main`: on Windows and Ubuntu in `plugin-checks`, on macOS in
`plugin-checks-mac`. For a first pull request GitHub may wait for a maintainer's yes before it runs
anything, and it runs nothing while your branch has a conflict with `main`. A red `plugin-checks` means
a red test, a step that broke before it, or time that ran out. GitHub often has no free Mac, so in
`plugin-checks-mac` look at two jobs: **no test is red** is red for a red test, a broken step or time that
ran out, and not for a machine that never came, and **macOS 15 and 26 each green once** is also red when no
machine came, which is not your fault either.
`plugin-install`, which installs `aor-comm` and `aor-kb` from that merge with Claude Code, has no such job:
there a Mac job that was cancelled before its first step is one that no machine came for.

**The merge button is never used.** A maintainer reviews the diff, fetches your branch, merges it on
`main` through the local git hooks — which run the full gate, literal layer included — and pushes.
Your commits keep their authorship. This is the only path by which anything reaches `main`, and it
exists so that no content ever lands here without the full gate having run over it.

Practical consequence: a merge may take a while, because it needs the maintainer at a machine with
the gate installed. It is not stuck. **If you have heard nothing after two weeks, comment on the
pull request** — that is a reasonable nudge, not a nuisance.

## What the gate will refuse

Your change is scanned for content, not just reviewed. It will be refused if it contains a machine
path, a home directory, an account name, or anything matching this repository's secret patterns —
including inside a code example. If you need to show a path, use a placeholder.

Tree rules also apply: only a fixed set of entries may exist at the repository root, file names that
look like session artifacts are refused, no file may exceed 1 MB, no binary files, and every
`SKILL.md` must sit at `plugins/aor-<family>/skills/<name>/SKILL.md` or `legacy/<name>/SKILL.md`
with a frontmatter `name` equal to its directory and unique across the tree.

**You can run the gate yourself**, and it is worth doing before you open a pull request. Write your
own identifier list — it is a plain text file you author by hand, one entry per line, and it holds
whatever *you* would not want to publish; the maintainer's list is private and is the one CI uses,
but the gate does not care whose list it reads. `README.md` has the full setup under "Setting up a
clone".

⚠ **One caution the setup script does not announce loudly enough:** `install-gate.ps1` rewrites your
clone's remote URL to HTTPS and installs a credential helper that reads your token from the `gh`
keyring. That is fine on a clone you made for this, and surprising on one you use for other things.
Read step 4 before you run it.

## Scope

- **`plugins/`** — the shipped plugins. Changes here are adopter-visible and get the most scrutiny.
  Any change to a plugin must raise that plugin's `version` in its `plugin.json`; the gate enforces
  this on push, for every plugin the push touches.
- **`scripts/`** — the publish-safety gate and its fixture suite, and in `scripts/tests/` the plugin
  checks, which compare the smoke tests of `aor-comm` and `aor-kb`, but not that of `aor-models`, with
  a committed set of expected results, test
  `aor-comm`'s tool, test the files that `init`, `--as-of` and the smoke test of
  `aor-kb` write, and test how `aor-kb` takes `--config`, reads its list of work folders and its
  registry of workspaces, treats a link inside a knowledge base, judges a commit and says the way out of
  one that it refuses, also in the middle of a merge, knows a file whose name is written in another way,
  says so when the system refuses it a write, finds its settings folder and loads the copies of the
  library that it brings along; a test that cannot run on every system names its systems.
  `known_faults.py` there asks a public database whether a fault is known in one of these copies. Before
  a release the maintainer runs it by hand: exit 0 goes on, and 1 (a fault is known) or 2 (the database
  could not be asked) needs the maintainer's written decision with its reason. In `scripts/tests/` lies also
  the install check, `install_check.py`, which installs `aor-comm` and `aor-kb`, but not `aor-models`, with
  Claude Code, compares the files and runs the two installed smoke tests. One more Python on a machine that
  the plugin checks know is one line in `jobs.json` and a set in the `expected.ini` of `aor-comm` and in that
  of `aor-kb`; a new machine also needs its entry in `MACHINES` in `test_run_smoke.py`, and one in `SYSTEMS`
  in `run_smoke.py` when its name begins with a new word. A new check in one of the two smoke tests goes into
  `checks` and into every set of that plugin's `expected.ini`, and the number of its checks in `PLUGINS` in
  `install_check.py` goes up. A change to gate behaviour needs a fixture case that goes red without it,
  including a positive control: a check that cannot fail is worse than no check.
- **`legacy/`** — parked first-generation material, not installable and not maintained. Please do
  not send changes here; it is scheduled to be ported, and edits will be lost.

## Platform

`aor-kb` is for Windows; on macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04 it is checked
by automated tests only, and any other macOS and any other Linux is not tried.

`aor-comm` copies on Windows and macOS, and on Linux it leaves an HTML file.
`aor-models` is instructions for Claude Code, and nobody has used it on macOS or Linux. The gate and its
helpers run on Windows and Linux x64 and throw elsewhere, so a macOS contributor can edit and read
but cannot run the gate locally. CI runs the gate's fixture suite on Windows and Linux. On a push to
`main` or to a branch named `cross-platform/**`, on a plugin's release tag, for a pull request to `main` and
once a week, CI also runs the plugin checks and the install check on Windows, Ubuntu and macOS, also on Macs
with an Intel processor and, for the plugin checks, on macOS 27, which the pages of `aor-kb` do not name yet.
On all three they expect the smoke tests of `aor-comm` and `aor-kb` to pass. A green job on any system,
Windows included, is no proof that a plugin works: the plugin checks look at the two smoke tests, at
`aor-comm`'s tool, and for `aor-kb` at the files that it writes and its safeguards, and the install check at what Claude Code installed.
The tests of the files that `aor-kb` writes run with the Python that comes with macOS too, on a push to a
branch named `cross-platform/**` only. Once a week, from `main`, CI runs `known_faults.py` and its tests.

## Licence

MIT, as in `LICENSE`, for this project's own files. There is no CLA. By opening a pull request you are
offering your contribution under that licence. The copies of other projects' packages in
`plugins/aor-kb/third_party` have their own licences, which `SOURCES.md` there names. They are not edited
here: send a change to the project it belongs to.
