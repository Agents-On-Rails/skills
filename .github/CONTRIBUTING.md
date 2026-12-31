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
  a committed set of expected results, test what
  `aor-comm`'s tool does on each system, test the files that `init`, `--as-of` and the smoke test of
  `aor-kb` write, and test how `aor-kb` takes `--config`, reads its list of work folders and its
  registry of workspaces, treats a link inside a knowledge base, judges a commit and says the way out of
  one that it refuses, also in the middle of a merge, knows a file whose name is written in another way,
  says so when the system refuses it a write, finds its settings folder and loads the copies of the
  library that it brings along; a test that cannot run on every system names its systems.
  `known_faults.py` there asks a public database whether a fault is known in one of these copies. Before
  a release the maintainer runs it by hand: exit 0 goes on, and 1 (a fault is known) or 2 (the database
  could not be asked) needs the maintainer's written decision with its reason. A change to gate
  behaviour needs a fixture case that goes red without it, including a positive control: a check that
  cannot fail is worse than no check.
- **`legacy/`** — parked first-generation material, not installable and not maintained. Please do
  not send changes here; it is scheduled to be ported, and edits will be lost.

## Platform

`aor-kb` is for Windows; on macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04 it is checked
by automated tests only, and any other macOS and any other Linux is not tried.

`aor-comm` copies on Windows and macOS, and on Linux it leaves an HTML file.
`aor-models` is instructions for Claude Code, and nobody has used it on macOS or Linux. The gate and its
helpers run on Windows and Linux x64 and throw elsewhere, so a macOS contributor can edit and read
but cannot run the gate locally. CI runs the gate's fixture suite on Windows and Linux. On a push to
a branch named `cross-platform/**`, and not on `main` or for a pull request, CI also runs the plugin
checks on Windows, Ubuntu and macOS. On all three they expect the smoke tests of `aor-comm` and `aor-kb` to
pass. A
green job on any system, Windows included, is no proof that a plugin works: it checks the two smoke
tests, what `aor-comm`'s tool does on each system, and for `aor-kb` the files that it writes and its
safeguards. Once a week, from `main`, CI runs `known_faults.py` and its tests.

## Licence

MIT, as in `LICENSE`, for this project's own files. There is no CLA. By opening a pull request you are
offering your contribution under that licence. The copies of other projects' packages in
`plugins/aor-kb/third_party` have their own licences, which `SOURCES.md` there names. They are not edited
here: send a change to the project it belongs to.
