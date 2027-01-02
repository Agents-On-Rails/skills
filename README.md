# Agents-On-Rails skills

The public home of the `aor-*` agent skills: one repository that users of Claude Code and GitHub
Copilot CLI add as an install source, and that `gh skill` and `npx skills` install from directly
where a skill is self-contained, with every skill family shipped as a plugin under `plugins/` and
versioned on its own.

Maintained by Troels Vognsen (<agentsonrails@trvo.dk>) as a personal open-source project.
`Agents-On-Rails` is a GitHub organisation used for that work; there is no company behind it and no
support commitment. To report a security problem, see [`.github/SECURITY.md`](.github/SECURITY.md);
for anything else, open an issue.

The marketplace is named `aor`. Three plugins ship today, each as a `0.x` preview:

| Plugin | Version | Skills | Needs |
|---|---|---|---|
| `aor-comm` | 0.1.5 | `aor-format-teams-message`: drafts a rich Microsoft Teams message and puts it on the clipboard. On Windows it is ready to paste; on macOS it copies too, and a paste is confirmed in the Teams app on macOS 26; on Linux it leaves an HTML file to copy from by hand | Python 3.9 or later. Windows, or macOS (paste confirmed in the Teams app on macOS 26); on Linux it leaves an HTML file |
| `aor-kb` | 0.2.0 | `aor-kb-query`: searches a knowledge base and prints the matching claims, each stamped with a trust label that says how the claim is known; quarantined and retired claims are held back unless you ask for them. `aor-kb-capture`: records what a session learned as a graded claim and routes it to a personal or a work base. Routing is fail-closed but **not a boundary guarantee** — it never reads the claim's content and cannot tell work knowledge from personal, it takes its signal from the working directory the command runs in, and its signal lists are empty until you fill them. `aor-kb-setup`: wires this machine to a knowledge base you have already cloned — a check that the tools start, config root, manifest entry, repo scaffold — and never creates a repository, commits, pushes, or registers a workspace | Windows; macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04 checked by automated tests only; any other macOS and any other Linux not tried. Python 3.9 or later and `git`, both on PATH |
| `aor-models` | 0.1.0 | `aor-model-choice`: has a Claude Code session name the model and the effort of the sub-agents it starts, from a table of seven kinds of work that says what each choice rests on. It can cost more than you spend now: every row names Opus or Fable, most at high effort or above. It is instructions: nothing enforces it, and it does not measure or limit your use | Claude Code; untried on GitHub Copilot CLI. The table was used on Windows and the skill tried there once; nobody has used it on macOS or Linux. Python 3.9 or later only for the check you can run yourself |

## Before you install

**What these skills do on your machine.** `aor-comm` and `aor-kb` are Python that runs locally when
you invoke the skill. `aor-models` is instructions for your agent, and its only program is a small
Python check that you can run yourself. None of the three makes a network call.
`aor-kb` starts one other program, `git`, run against a local
repository you named — the subcommands it uses are all local ones. `aor-comm` starts one on macOS
only: `osascript`, which macOS brings, to put the message on the clipboard.
`aor-kb` reads YAML with unchanged copies of three packages, `strictyaml`, `python-dateutil` and
`six`. Their code is in this repository, in `plugins/aor-kb/third_party`, where `SOURCES.md` says where
it comes from. No file of the copies starts a program or opens a connection. One of them imports
`urllib.parse`, which takes web addresses apart and opens none; apart from that, no module in any of
the three plugins imports anything network-capable. On Windows `python-dateutil` opens one key of the registry
for reading when it is loaded, the one with the names of the time zones.

- **`aor-comm`** reads the files you name on the command line, plus the files it ships with, read
  from its install directory: `capabilities.json`, its own manifest, on every render, and on macOS a
  short script that it hands to `osascript`. On Windows it replaces the clipboard and writes nothing
  to disk at all. On macOS it replaces the clipboard too, and to hand the message to `osascript` it
  writes it into two files in a folder of its own inside your temporary folder, which it removes
  again before it ends. Where it does not copy — on Linux and every other system, and on macOS when
  the copying fails — it leaves the message as one HTML file in a folder of its own inside your
  temporary folder, readable by you only, and tells you where. That file stays until the next
  message is made, and is deleted then.
- **`aor-kb`** reads and writes a knowledge base you point it at. Two things worth knowing before
  you install it. **A query writes nothing into the knowledge base** — versions up to 0.1.6 logged
  each query there, and the plugin's README says what that leaves behind. And it writes a small
  configuration directory — `%LOCALAPPDATA%\aor-kb` on Windows, `~/Library/Application Support/aor-kb`
  on macOS and `~/.local/share/aor-kb` on Linux — created when you run `kb-capture init` or when a
  capture first records a workspace, not merely by querying. One more,
  only if you ask for it: `--as-of` reconstructs the knowledge base as it stood at a past date, and
  materialises that snapshot into a temporary directory outside both the knowledge base and that
  configuration directory.
- **`aor-models`** tells your agent to name a model and an effort when it starts a sub-agent for one
  of seven kinds of work, which can cost more than you spend now, and to leave alone what is already
  set. To see what is set, the agent reads your own table if there is one, a few environment
  variables, and the file of the agent type if it has one. The check reads only the plugin's own files and writes
  nothing.

**The clipboard is emptied before it is written.** On Windows and macOS `aor-comm` clears the clipboard
and then writes the new contents. If the write fails part-way, the clipboard is already empty —
whatever was on it before is gone. Do not run it holding something you cannot regenerate. On Linux,
and on every other system where it does not copy, it leaves an HTML file and does not touch the
clipboard.

**Two limits of `aor-kb` to know first.** After names of files or folders were changed in capitals or accents
only, `kb-query --as-of` can, on every system, leave claims out or stop with an error; it deletes nothing. And
when a commit is refused in the middle of a rebase, the tool prints no steps in some rare states, and names the
part of the plugin's README that has them. That README lists the others under
[Known limits](plugins/aor-kb/README.md#known-limits). It also says
[how to take the plugin out](plugins/aor-kb/README.md#how-to-take-it-out) of Claude Code, and names the commands of
Copilot CLI for that, which were not tried here.

**An unpinned install follows this repository.** On the channels that do not pin — Copilot CLI,
which tracks the tip of `main`, and `gh skill` or `npx skills` without a pin — the next update runs
whatever has been committed here since, with the file-system and clipboard access you gave the
skill. **Not every channel can pin.** Claude Code and `gh skill` can, and their sections say how;
Copilot CLI accepts a pin syntax whose effect on install is unconfirmed here; `npx skills` has no
pin at all. If you need a fixed version, use Claude Code or `gh skill --pin`.

**What a pin does and does not give you.** A pinned tag cannot be moved: repository rulesets refuse
tag deletion and non-fast-forward tag pushes, and the publish gate refuses to repoint a tag the
remote already carries. That is immutability. It is **not** authenticity — nothing in this
repository is signed, every commit reports `verified=false reason=unsigned`, and the tag objects
carry no signature. Pinning means "the same bytes as last time"; it does not mean "the bytes came
from the maintainer". If you need that, review the diff yourself.

**Which systems.** `aor-kb` is for Windows. On macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04
it is checked by automated tests only: nobody has used this version by hand there, so the first who does
may meet something that nobody has seen. Any other macOS and any other Linux: not tried. `aor-kb` asks
the system, never an environment variable, where its settings folder is.
On a system that is none of Windows, macOS and Linux `aor-kb-capture`, and any query that names an
instance, stop with exit status 4. (A query that names no instance never asks for that folder, so it
does not stop there; that is an accident of where the check sits, not a supported configuration.)
`aor-comm` copies on Windows, where a paste into Teams is confirmed, and on macOS, where a paste is
confirmed in the Teams app on macOS 26; on Linux it leaves an HTML file to copy from by hand, and that
way into Teams has not been tried.
`aor-models` is made for Claude Code: its table was used on
Windows and its skill tried there once, and nobody has used it on macOS or Linux.
The publish-safety gate and its helpers in `scripts/` run on Windows
and Linux and throw on anything else; the plugin checks in `scripts/tests/` also start on macOS. They
cover `aor-comm` and `aor-kb`, not `aor-models`, and expect both smoke tests to pass on Windows, Ubuntu
and macOS.

## Install

### What you need first

**Python 3.9 or later.** `aor-models` needs it only for the check that you can run yourself.
The skills of `aor-comm` and `aor-kb` look for `python3` and then `python` on macOS and
Linux, and for `python` and then `py -3` on Windows, and take the first that is Python 3.9 or
later. Check a name with `--version`, for example `python --version`. On Windows a fresh machine
often resolves `python` to the Microsoft Store stub, which opens the Store instead of running
anything — if `python --version` opens the Store or prints nothing, install Python and make sure it
precedes the stub on PATH.

**`git`, for `aor-kb`.** It starts `git`, which has to be on PATH, and a knowledge base is a git repository.

**On a new Mac** Apple's command line tools have to be there for `git` and for the Mac's own `python3`.
macOS offers to install them when `git` is first called in a terminal.

None of the three plugins needs a Python package installed.

**Per channel**, in addition:

| Channel | Also needs |
|---|---|
| Claude Code | Claude Code itself, and an SSH key registered with GitHub unless you set the HTTPS variable below |
| Copilot CLI | GitHub Copilot CLI |
| `gh skill` | GitHub CLI new enough to carry `gh skill`, which is a preview subcommand — `gh skill --help` tells you whether you have it |
| `npx skills` | Node and npx |

### Which channel gives you what

The same skill has a different name depending on how you installed it, and only the plugin channels
carry `aor-kb`.

| Channel | Command shape | Installed as | How you invoke it |
|---|---|---|---|
| Claude Code plugin | `claude plugin install aor-comm@aor` | plugin, namespaced | `/aor-comm:aor-format-teams-message` |
| Copilot CLI plugin | `copilot plugin install aor-comm@aor` | plugin, bare name when unique | you describe the task; Copilot matches on the skill's description rather than a typed command |
| `gh skill` | `gh skill install Agents-On-Rails/skills aor-format-teams-message --agent <agent> --scope <scope>` | bare name, in the directory `--agent` and `--scope` select | the bare skill name, per your agent's convention |
| `npx skills` | `npx skills add Agents-On-Rails/skills --skill aor-format-teams-message -a <agent>` | bare name, in the directory `-a` selects — with `-a claude-code`, `.claude/skills/` in the current project | the bare skill name, per your agent's convention |

The double prefix in `/aor-kb:aor-kb-query` is deliberate: the plugin is `aor-kb` and the skill is
`aor-kb-query`, so that the bare name stays globally unique on the channels that install it flat.

**If two channels install the same skill on one machine you get two copies on separate update
lines**, and which one answers depends on the host:

- **Claude Code** refuses a second plugin that declares a name an installed plugin already owns, and
  names the remedy. A personal skill of the same bare name shadows the plugin's bare alias.
- **Copilot CLI** resolves first-found-wins across its discovery tiers, and plugin skills rank below
  every project and personal skills directory. So a copy installed by `gh skill` or `npx skills`
  beats the plugin's, and the plugin's is **silently ignored** — no message, no error.
  `copilot skill list` is what shows you which one won.
- **`gh skill`** refuses a same-named skill from a second repository unless you pass `--force`, which
  overwrites. The two never coexist.

Pick one channel per machine unless you have a reason not to.

### Claude Code

```
claude plugin marketplace add Agents-On-Rails/skills
claude plugin install aor-comm@aor
claude plugin install aor-kb@aor
claude plugin install aor-models@aor
```

Inside a session the same steps are `/plugin marketplace add Agents-On-Rails/skills` and
`/plugin install aor-comm@aor`, `/plugin install aor-kb@aor` or `/plugin install aor-models@aor`.

- **Name after install** — plugin skills are namespaced: `/aor-comm:aor-format-teams-message`,
  `/aor-kb:aor-kb-query`, `/aor-kb:aor-kb-capture`, `/aor-kb:aor-kb-setup` and
  `/aor-models:aor-model-choice`.
- **One more step for `aor-models`** — its README gives
  [a line for your `CLAUDE.md`](plugins/aor-models/README.md#install) that tells your agent to use the
  skill before it starts a sub-agent. The plugin does not add it for you.
- **Transport** — the first command clones over SSH, so it needs an SSH key registered with GitHub.
  Without one, set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` first and it clones over HTTPS.
- **Updates** — Claude Code installs the version named in the plugin's manifest and updates only
  when that version rises, so a commit here that does not raise the version never reaches you. Run
  `claude plugin marketplace update aor`, then `claude plugin update aor-comm@aor`, then restart.
  Marketplaces you add yourself do not auto-update unless you enable it for them.
- **To pin** — add the marketplace at a tag before installing:
  `claude plugin marketplace add Agents-On-Rails/skills@aor-comm--v0.1.5`, then
  `claude plugin install aor-comm@aor`. A marketplace pins to a branch or a tag, never to a commit.
  On macOS pin `aor-comm` to 0.1.5 or later: earlier versions do not work there. On macOS and Linux pin
  `aor-kb` to 0.2.0 or later: earlier versions are for Windows alone. **One tag serves all the plugins**,
  because all of them come from the one marketplace `aor`, and a marketplace stands at one tag only. So for
  `aor-kb` on macOS or Linux add it at `aor-kb--v0.2.0`, which has `aor-comm` 0.1.5 as well; at the tag
  in the example above, `aor-kb` is 0.1.9. `aor-models` is in neither of these two tags: the first that
  has it is `aor-models--v0.1.0`, which has the other two plugins as well.
- **Confirm it worked** — restart, then `claude plugin list`. You should see `aor-comm@aor` with
  status `✔ enabled` and the version you expect. A running session keeps resolving the copy it
  started with, so the restart is not optional and `plugin list` in a new terminal says nothing
  about a session already open.
  ⚠ **`✔ enabled` means loaded, not working.** For `aor-kb` it will say `✔ enabled` even when no
  Python is found, or only one that is too old. The only check that covers that is to run the tools:
  `/aor-kb:aor-kb-setup personal`, or `work`, from inside the clone of your knowledge base starts them
  in its first step, before it writes anything.

### GitHub Copilot CLI

```
copilot plugin marketplace add Agents-On-Rails/skills
copilot plugin install aor-comm@aor
copilot plugin install aor-kb@aor
```

`aor-models` is not in this list: it is made for Claude Code and untried on GitHub Copilot CLI.

- **Name after install** — the bare skill name, `aor-format-teams-message`. If another plugin ever
  ships the same skill name, both appear plugin-qualified as `aor-comm:aor-format-teams-message`.
  Copilot has no user-typed slash commands: the skill is selected by matching your request against
  its description, so you describe the task rather than naming the skill.
- **Transport** — a public marketplace needs no login step.
- **Updates** — Copilot installs the tree at the tip of `main`, and
  `copilot plugin update aor-comm@aor` refreshes to it whether or not the version has changed. For
  Copilot the tracked branch is the release line and the version string is informational.
- **To pin** — `copilot plugin marketplace add Agents-On-Rails/skills#aor-comm--v0.1.0` is accepted
  and the ref is recorded in the profile settings (on macOS name `aor-comm--v0.1.5` or later, and
  for `aor-kb` on macOS or Linux `aor-kb--v0.2.0` or later). Its effect on a subsequent install has not been
  confirmed here, so treat Copilot as an unpinned channel unless you have verified otherwise
  yourself.
- **Confirm it worked** — run `copilot skill list`. It runs in its own process and reads the
  installed set directly, so it tells you the install landed.
  ⚠ **Then start a new session before using the skill.** Copilot enumerates skills once at session
  start, so a session that was already open when you installed will answer "not found" no matter
  what `skill list` says. The two checks answer different questions: `skill list` tells you the
  files are there, a new session is what makes them reachable.
  ⚠ **Being listed means loaded, not working.** As on Claude Code, an `aor-kb` that finds no Python,
  or only one that is too old, lists normally. Ask Copilot to do something the skill covers and see it
  answer.

### The next step for `aor-kb`

Once it is installed, on either of the two channels above, `aor-kb` has nothing to read or to write yet.
Create a git repository for your knowledge base on GitHub, clone it, and start the agent in the clone.
In Claude Code call `/aor-kb:aor-kb-setup personal`, or `work`; in Copilot CLI ask for the knowledge
base to be set up, and say which of the two it is. The plugin's README goes on from there under
[First run](plugins/aor-kb/README.md#first-run).

### gh skill

```
gh skill install Agents-On-Rails/skills aor-format-teams-message --agent claude-code --scope user
```

**Name the agent and the scope.** Run non-interactively without them, `gh skill` defaults to
`--agent github-copilot` and `--scope project`, so the command lands the skill somewhere you may not
have meant. Substitute `--agent github-copilot` for Copilot, or drop `--scope user` to install into
the current repository instead of your home directory.

**Do not install `aor-kb-query`, `aor-kb-capture` or `aor-kb-setup` this way — install `aor-kb` as
a plugin instead** (`claude plugin install aor-kb@aor` or `copilot plugin install aor-kb@aor`, above).
⚠ **The installer will offer them to you anyway**: they are declared in the marketplace manifest, so
`--list` shows all three skills and an install of any of them will appear to succeed. It does not. A
skill-level install delivers a skill's own folder and nothing above it. All three `aor-kb` skills
share their `tools/`, `third_party/` and `instances.yml.example` at the **plugin** root, so a
skill-level install places a `SKILL.md` whose tool is not there. **It looks like it worked**: the
command exits 0, prints no warning, and writes exactly one file. `aor-format-teams-message` keeps
its tool beside its own `SKILL.md`, which is why it installs cleanly this way.
`aor-model-choice` has no tool; its folder holds two files, `SKILL.md` and `evidence.md`. Nobody has
tried installing it this way. If you do, add the line for your `CLAUDE.md` that
[its README](plugins/aor-models/README.md#install) gives, with the bare name `aor-model-choice` in it.

- **Name after install** — the bare skill name, in a flat per-scope directory. Names must therefore
  be unique across every repository you install from, not just within this one.
- **Placement** — `--scope` takes `project` or `user` and **defaults to `project`**. `--agent`
  selects the host directory; the values you are likely to want are `claude-code` and
  `github-copilot`, and `gh skill install --help` lists all of them. Run non-interactively with no
  `--agent`, it defaults to `github-copilot`. `--dir` overrides both.
- **Updates** — `gh skill update --all` refreshes installed skills; `--dry-run` reports what would
  change without touching anything.
- **To pin** — `--pin aor-comm--v0.1.5`, or name it as
  `aor-format-teams-message@aor-comm--v0.1.5`. A pin takes a tag or a commit SHA, and a pinned
  install is left alone by `gh skill update` until `--unpin`.
- **Unpinned resolution is repository-wide, and that will surprise you.** `gh skill install --help`
  states the order as "latest tagged release in the repository, else default branch HEAD". Measured
  here, "tagged release" means a **GitHub Release**, not a git tag: plain tags are ignored and
  prereleases do not count. This repository tags every plugin release but has exactly one Release,
  `v0.1.0-preview`, which is marked prerelease — so today an unpinned install resolves to the tip of
  `main`, not to any of those tags. **The first non-prerelease Release, for any plugin, would
  become the resolution target for every unpinned install of every skill here**, because the search
  is repository-wide rather than per-skill. Pin if that matters to you.
- **Confirm it worked** — `gh skill` has no `list` command. Look in the directory the install
  reported and check the skill's folder is there with its `SKILL.md` **and its tool files**; a
  one-file result is the silent failure described above. On Windows the success output may end with
  `(could not read directory)` even when every file is present — that message is a false alarm, not
  a failed install.

### npx skills

```
npx skills add Agents-On-Rails/skills --skill aor-format-teams-message -a claude-code
```

**Name the agent.** Without `-a` the installer prompts, and the identifier for Claude Code is
`claude-code` — `-a claude` is rejected. Add `-y` to skip the prompts entirely, and `-g` to install
globally rather than into the current project.

**Do not install `aor-kb-query`, `aor-kb-capture` or `aor-kb-setup` this way either** — same reason
as the `gh skill` section above, and the same successful-looking one-file result. `--list` will show all
three skills here too. Install `aor-kb` as a plugin.

- **Name after install** — the bare skill name. With `-a claude-code` it lands in
  `.claude/skills/<name>/` **inside the current project**, not in your home directory; `-g` installs
  globally instead.
- **Placement** — `-a` takes an agent identifier, and the identifier for Claude Code is
  `claude-code`; `-a claude` is rejected. `npx skills add Agents-On-Rails/skills --list` shows what
  this repository offers, and `npx skills list` shows what you have installed. By default the
  installer **symlinks** into the agent directory; `--copy` copies instead.
- **Updates** — `npx skills update`. There is no pin flag: this channel follows the repository, so
  treat it as unpinned. It writes a `skills-lock.json` beside the install, and
  `npx skills experimental_install` restores from it.
- **Telemetry** — the installer has an install telemetry event, which its `--metadata` flag attaches
  JSON to. That is the installer's behaviour, not this repository's, and it is worth knowing before
  you run it in a place where that matters.
- **Confirm it worked** — `npx skills list`, and check the skill's folder holds its tool files and
  not a lone `SKILL.md`. For `aor-model-choice` look for `SKILL.md` and `evidence.md`: it has no tool.
  Nobody has tried installing it this way either, and it wants the same line in your `CLAUDE.md`, with
  the bare name.

### When these notes were taken

Everything above about how the four installers behave was observed on Windows on **2026-09-09**
against Claude Code 2.1.266, GitHub Copilot CLI 1.0.83, GitHub CLI 2.93.0, and the `skills` npm
package 1.5.25 run through npm/npx 11.12.1 on Node 26. **`skills@latest` is a moving target** — the
command this page gives you resolves whatever is newest at the time you run it, which may not be
1.5.25. `gh skill` is a GitHub CLI **preview** and is documented as subject to change
without notice; Copilot CLI released point versions roughly weekly over the period these notes were
built from. All four installers move faster than this page does. **Where an installer's behaviour
has changed since, its own `--help` wins over this page** — and if you find a difference, please
report it, because that is the failure mode this section exists to make visible.

## Versions and releases

Each plugin carries one `version`, in its `plugin.json`, and every push that changes a plugin raises
it. A release is that version plus the tag `<plugin>--v<version>` (`aor-comm--v0.1.0`), pushed
together. While a plugin is `0.x`, its releases are tags only; a GitHub Release, if any, is marked
as a prerelease.

**What `0.x` means here.** Anything may change in any release: skill names, invocation strings,
command-line flags and file locations. There is no deprecation period, no migration path and no
support commitment. If you need a fixed version, pin a tag — each install section above says how for
its channel. None of these plugins is close to 1.0.

## Layout

- `plugins/aor-<family>/` holds one plugin per skill family, each with its own
  `.claude-plugin/plugin.json` and `skills/<name>/SKILL.md`; the marketplace manifest at
  `.claude-plugin/marketplace.json` lists them.
- `legacy/<skill>/` holds the first-generation requirements skills (`aor-req`, `aor-test-trace`,
  `aor-review`, `aor-review-adhoc`) and their SME agents under `legacy/agents/`, parked untouched
  until they are ported into a family. They are not installable through a plugin. The tag
  `v0.1.0-preview` keeps the original layout and the documents that described it.
- `scripts/` holds the publish-safety gate, its installer, the scanner fetcher and the fixture suite,
  and in `scripts/tests/` the plugin checks: a program that compares the smoke tests of `aor-comm`
  and `aor-kb`, but not that of `aor-models`, with a
  committed set of expected results, that program's own tests, the sets, the tests of `aor-comm`'s
  tool, tests of the files that `init`, `--as-of` and the smoke test
  of `aor-kb` write, and tests of how `aor-kb` takes `--config`, reads its list of work folders and
  its registry of workspaces, treats a link inside a knowledge base, judges a commit and says the way
  out of one that it refuses, also in the middle of a merge, knows a file whose name is written in
  another way, says so when the system refuses it a write, finds its settings folder and loads the
  copies of the library that it brings along. One of the last that cannot run on every system names
  its systems and is skipped, by name, on the others. `jobs.json` there lists the machines and Pythons
  that the plugin checks run on, and `ci_jobs.py` says which of them a run still has to start;
  `install_check.py` is described below. `scripts/known_faults.py` asks a public database
  whether a fault is known in one of these copies, and has tests of its own beside the plugin checks.
- `.github/workflows/gate.yml` runs the same gate as detection in CI, the fixture suite on Windows
  and Linux, and the two root validators.
- `.github/workflows/plugin-checks.yml` runs the plugin checks on Windows and Ubuntu, and
  `.github/workflows/plugin-checks-mac.yml` runs them on macOS. Both start on a push to `main` or to a
  branch named `cross-platform/**`, on a plugin's release tag, for a pull request to `main`, and once a
  week. In a public repository GitHub switches a workflow file's weekly start off after 60 days without
  activity, and its pages do not say whether the file's other starts then go on; so when a push starts no
  checks, look at the Actions page first and switch the file on again there. A run leaves out what is
  already green for the same commit, in an earlier attempt of the same run too, so "Re-run all jobs" on a run
  whose test jobs are all green starts no test. The weekly run leaves out nothing, and neither does one for a
  pull request, which tests the merge, a commit of its own. They expect the smoke tests of `aor-comm` and
  `aor-kb` to pass on every machine and Python of the list, which also has Macs with an Intel processor and
  macOS 27, two kinds that the pages of `aor-kb` do not name yet. A green job on any system, Windows
  included, says that nothing moved, not that a plugin works. It checks the two smoke tests, `aor-comm`'s
  tool, and for `aor-kb` the files that it writes and its safeguards.
- GitHub often has no free Mac, and then counts the run as failed. Two last jobs of the Mac file say
  what a red run means: **no test is red** is red when a job had a machine and did not end green (a red
  test, or a step that broke before the tests, or time that ran out), when a job got no machine now and
  was not green when it last had one for the same commit, and when the run's plan broke or was not carried
  out; **macOS 15 and 26 each green once** is red as long as one of the two has not been green on an Apple
  chip for that commit, and in the weekly run, in that run alone. Either is also red when GitHub's answer
  could not be read. A release of `aor-comm` or `aor-kb` waits for both, in a run of the same commit on a
  branch named `cross-platform/**`, before its tag is made. Both green does not mean that every Mac and
  Python of the list was tested: the log of **no test is red** names each job that got no machine.
- `.github/workflows/plugin-checks-apple-python.yml` runs the tests of the files `aor-kb` writes with
  the Python that comes with macOS. It runs only on a push to a branch named `cross-platform/**`, so never
  on `main`, for a pull request or by the clock.
- `.github/workflows/plugin-install.yml` starts on the same occasions as the plugin checks and installs
  `aor-comm` and `aor-kb`, but not `aor-models`, with Claude Code on Windows, Ubuntu and macOS, where nobody
  has signed in; `scripts/tests/install_check.py` then compares the installed files with the commit they
  must come from and runs the two installed smoke tests. For a pull request it installs from the checkout
  and not from GitHub, which shows less. A job is red, through no fault of the commit, when its branch has
  moved on or was deleted while the job waited for a machine; when it has moved on, the log line names both
  commits.
- `.github/workflows/known-faults.yml` runs `scripts/known_faults.py` once a week from `main`. It is red
  when a fault is known in one of the copies in `aor-kb`, and also when the database could not be asked.
- `.github/SECURITY.md` and `.github/CONTRIBUTING.md` carry the disclosure path and the contribution
  terms.

## The publish-safety gate

Everything in this repository is public, and it is maintained from a context that also holds
private material. The gate is what keeps the two apart, and it is structural rather than
editorial: a commit or push that carries the wrong thing is refused, not flagged for later.

One script, `scripts/publish-gate.ps1`, runs in three places: as the local pre-commit hook over
the staged tree, as the local pre-push hook over every commit in the push range, and in CI over
the pushed range. It uses two instruments. The literal layer runs `git grep -F` over a private
list of identifiers the maintainer must never publish; the list lives outside every repository
(its path in the clone's local git config) and reaches CI as an organisation secret read through
stdin, the gate refuses to run without it, and it never prints a matched value. The pattern layer
runs a hash-pinned release of [gitleaks](https://github.com/gitleaks/gitleaks) with the tracked
`.gitleaks.toml`, which extends gitleaks' default secret rules with this repository's own rules
for path shapes that would reveal a machine or an account; the config file is the only place
those patterns are spelled. Tree rules make process noise impossible to commit: only a fixed set
of entries may exist at the root, file names that look like session artifacts are refused, every
`SKILL.md` must sit at `plugins/aor-<family>/skills/<name>/SKILL.md` or `legacy/<name>/SKILL.md`
with a frontmatter `name` equal to its directory and unique across the tree, every plugin
directory must carry a complete manifest and exactly one marketplace entry, no file may exceed
1 MB, and no binary file is accepted. The noise, size and binary rules also run over every commit
tree inside a push range, not only its tip, and file names, commit messages, authors and tag
messages pass through both the identifier list and the pattern rules. Every run first proves its
own detection with a positive control and re-hashes the scanner; an error is a failure, never an
empty result.

Pushes to `main` must raise the `version` of every plugin they touch; a tag must be named
`<plugin>--v<version>`, match that plugin's manifest at the tagged commit and be reachable from
`main`; non-fast-forward pushes to `main` and tag deletions are refused outside INCIDENT MODE.
Two repository rulesets are the second lock: one on the default branch and one on all tags, each
refusing deletion and non-fast-forward pushes, **each with no bypass actors — so they bind the
maintainer too.** Moving or deleting a published tag takes disabling a ruleset first, which is a
deliberate and visible act rather than a quiet force-push. Note that these are **rulesets**, not
classic branch protection, and the two APIs disagree in a way that will waste your time:
`repos/.../branches/main/protection` returns **404 "Branch not protected"** while
`repos/.../branches/main` returns **`protected: true`**. Both are accurate about their own question.
Check `repos/.../rulesets`.

### On a hit

The gate prints the path, the line numbers and the number of matching lines, never the matched
text. The maintainer re-derives the culprit locally with `git grep -n`. A file whose name
contains a listed identifier is reported only as a count, and the name is withheld.

### Setting up a clone (maintainers)

1. Have PowerShell 7 (`pwsh`), git 2.28 or later, the GitHub CLI (`gh`, signed in) and Claude Code (a native install or the npm package) on PATH.
2. Write the identifier list by hand, outside every repository: one identifier per line, `#`
   comment lines allowed, UTF-8. The default location is `~/.aor/publish-denylist.txt`.
3. Fetch the pinned scanner: `pwsh scripts/get-gitleaks.ps1`. It verifies the download against
   the hashes pinned in the gate script and refuses anything else.
4. Install: `pwsh scripts/install-gate.ps1 -GitHubUser <your login>`. It aborts at the first failed
   guard and writes nothing on abort. The guards, in order: the clone is not nested inside another
   work tree; the identifier list and the pinned scanner are both in place; `pwsh` and both root
   validators (`claude`, `gh`) are on PATH; **`core.hooksPath` is unset in every scope**; and a
   remote `origin` exists. Then it writes the two hooks, records the list and scanner paths in local
   git config, rewrites the `origin` URL to HTTPS **if it is a github.com URL** — a non-GitHub origin
   is left alone — and sets a credential helper that reads your token from the `gh` keyring. Safe to
   re-run.
   ⚠ **The `core.hooksPath` guard catches people out.** If you use husky, a global hooks directory,
   or anything else that sets it, this aborts and tells you nothing about which scope set it. Check
   `git config --show-origin --get core.hooksPath`.

**Maintaining requires Windows or Linux.** The scanner fetcher and the gate both resolve a pinned
binary for Windows x64 or Linux x64 and throw on anything else, so the gate cannot run on macOS, and
CI runs it on neither macOS nor any arm64 host. (The plugin checks, which do not use the gate, do run
on arm64 macOS machines.) The platform test looks at the operating
system only and never at the architecture, so on an arm64 machine the fetch takes the x64 branch,
downloads the x64 binary and **passes both hash checks** — the pins are on the x64 artefact. Whether it
then runs is up to your emulation layer. Untested here; treat arm64 as unsupported rather than as
known-broken.

From then on every commit and push from that clone runs the gate. Bypassing it (`--no-verify`,
editing the local config) is a deliberate, visible act; the threat model is accidental exposure
by the maintainer's own tools, not a hostile maintainer.

To check a plugin directory that lives elsewhere, before it moves here:
`pwsh scripts/publish-gate.ps1 -Path <directory>` treats it as `plugins/<basename>/` and applies
the same rules (without the root set and the marketplace check), reading the list and scanner
paths from that repository's local config.

### Exceptions

The literal layer has none, in any file, name or message. The pattern layer accepts only scoped
entries in `.gitleaks.toml`, each with a description naming its reason, never a content literal
and never a `.gitleaksignore`. The gate pins the number of such entries, so adding one is a
two-file commit that names the entry, confirmed by the maintainer. There are none today. The
pattern config is accepted at the root only, a gitleaks ignore file nowhere, and a .gitattributes
line may not change how git tells text from binary or add a filter, because either would change
what the gate sees.

### If the CI gate fails on content that is already on the remote

1. **Freeze.** No further pushes until the rest is done.
2. **Remove.** Rewrite the ref so that no reachable commit carries the content; delete or move
   every tag that points at a removed commit in the same push; delete any GitHub Release on such
   a tag. The hooks accept a non-fast-forward push to `main` and a tag deletion only with
   `AOR_GATE_INCIDENT=1` set for that one push, and they still scan the whole new range. Disable the
   branch and tag rulesets for that push and re-enable them afterwards. Never use `--no-verify`.
3. **Purge.** Ask GitHub Support, through their documented request, to remove cached views and
   pull-request references. Forks and clones made inside the window are out of reach; record
   them as such.
4. **Rotate.** Anything that is a secret is rotated. Identifiers cannot be rotated; the exposure
   window is recorded.
5. **Reinstate.** Confirm both rulesets are active again and re-run the CI gate green.

### Pull requests from forks

CI withholds the organisation secret from a fork, so the literal layer reports "denylist not
loaded" and the `gate` job is red by design, while its pattern and tree layers still report. A
maintainer reviews the diff, fetches the branch, merges it on `main` through the local hooks and
pushes. The merge button is never on the path. See [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md).

### Scanner cost on Windows

The scanner is an unsigned binary in the user profile. Windows Defender may re-scan it on every
launch, which can add a second or two to each commit. That is accepted; a system-wide install on
PATH would trade the hash pin for speed.

## License

MIT, see `LICENSE`. That holds for this project's own files. The copies of other projects' packages in
`plugins/aor-kb/third_party` have their own licences, which `SOURCES.md` there names.
