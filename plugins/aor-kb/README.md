# aor-kb

Preview `0.x`. An evidence-graded knowledge base for agents: every claim records **how you know
it**, and the query tool serves a claim back only with the trust label that grade earns. Prose is
never authority — only `- [kind] … {…}` list items are claims.

| Skill | What it does |
|---|---|
| `aor-kb-query` | Searches one KB and prints every matching claim **with its trust label**, which says how the claim is known. The label informs you; it does not stop you acting on a weak or stale claim. Read-only. |
| `aor-kb-capture` | Records what a session learned as a graded claim, behind a fail-closed boundary guard that binds the folder you are working in to exactly one KB. |
| `aor-kb-setup` | Wires this machine to a KB you have already cloned: a check that the tools start, config root, manifest entry, and the repo scaffold. It never creates a repository, commits, pushes, or registers a workspace. |

## Requirements

- **Windows; macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04 checked by automated tests
  only.** Those tests are the plugin's smoke test, the tests of the files that it writes and the tests
  of its safeguards. They run with Python 3.9, 3.10, 3.11, 3.12 and 3.15 on Windows and macOS, with 3.9
  alone on Ubuntu 24.04, and with 3.10, 3.11, 3.12 and 3.15 on Ubuntu 26.04. These Pythons are installed
  for the tests. With the one that comes with macOS only the tests of the files are run, on macOS 15.
  Ubuntu's own `python3` is 3.12 in 24.04 and 3.14 in 26.04: no job runs these two pairs. Nobody has
  used this version by hand on macOS or Linux, so the first who does may meet something that nobody has
  seen. Any other macOS and any other Linux: not tried. The tools ask the system, never an environment
  variable, where their settings folder is: Windows through its own API and the process token, macOS and
  Linux through the system's list of accounts. The check that refuses to register a link in the place of
  the folder it leads to sees a junction or a symbolic link on Windows, and a symbolic link elsewhere.
- **Python 3.9 or later**, on `PATH`. The skills look for `python3` and then `python` on macOS and
  Linux, and for `python` and then `py -3` on Windows, and take the first that is 3.9 or later. In the
  commands on this page, `python` stands for that name.
- **`git`**, on `PATH`. The tools start it, and a knowledge base is a git repository.
- **No Python package to install.** The plugin carries unchanged copies of `strictyaml` 1.7.3, `python-dateutil`
  3.0.0 and `six` 1.17.0, and its tools read YAML with these and no others;
  [`third_party/SOURCES.md`](third_party/SOURCES.md) says where they come from. If you installed
  `strictyaml` for this plugin before: the tools no longer use that copy and do not change it. It can
  stay, or go if nothing else needs it. A commit hook of your own that still names the folder of an older
  version needs it: point the hook at the new folder first.

  When a tool ends with exit **3**, the plugin's own copy of its library cannot be loaded, or this
  Python is older than 3.9. Its message says which, and what mends it. Exit 3 is distinct from
  1 (gating) and 2 (usage), so a caller can tell that from a failing KB.
  Exit **4** is a status of its own too: this system is none of those the tool can ask for its settings
  folder (Windows, macOS and Linux), so it cannot run here. `kb_lint.py`, and a query that names no
  instance, never ask for that folder and do not stop there.

## First run

Two things that the rest of this page takes for granted:

- **`<plugin-root>`** is the folder in which the plugin lies. In Claude Code `claude plugin list --json`
  prints it as `installPath` in the entry `aor-kb@aor`; its last part is the version, so an update
  brings another folder. Where Copilot CLI puts it was not tried here. The skills find it by
  themselves.
- **`kb-lint`, `kb-query` and `kb-capture`** are no commands that a shell knows. They stand for
  `python -E -B <plugin-root>/tools/kb_lint.py`, and so with `kb_query.py` and `kb_capture.py`.

**The short path: run `/aor-kb:aor-kb-setup personal`, or `/aor-kb:aor-kb-setup work`, from inside a
clone of your KB repository.** In Copilot CLI ask for it in words, and say which of the two it is. It
does steps 2 to 5 below — checks that the tools start, creates the config root, writes this machine's
manifest entry, and scaffolds the repo if it is empty — and stops before committing anything, so you
review the diff yourself and then go on with step 6. Run it once per KB.

The long path, if you would rather do it by hand:

**1. You need a KB repository, and nothing here creates one.** Create it on GitHub and clone it. It
must be a git repo whose `origin` owner and `git config user.email` match what you put in the
manifest below — both are checked on every call, and both fail closed.

**2. Create the config root.** Neither tool works until it exists; the manifest is a fail-closed
precondition.

```
python <plugin-root>/tools/kb_capture.py init
```

`init` writes `instances.yml` from the shipped placeholder template, creates an empty workspace
registry and an empty work-path list, and prints the directory it wrote them to. It is
non-interactive and it never overwrites an existing manifest. The directory is the same for every
knowledge base of yours on this machine:

| System | Settings folder |
|---|---|
| Windows | `%LOCALAPPDATA%\aor-kb` |
| macOS | `~/Library/Application Support/aor-kb` |
| Linux | `~/.local/share/aor-kb` |

`~` is the home folder that the system's list of accounts has for you, whatever `HOME` says. The path on
macOS has a blank in it: a shell there takes it as `~/"Library/Application Support/aor-kb"`.

**3. Point an instance at your clone.** Edit `instances.yml` — `root`, `remote_owner` and `identity`
for `work`, `personal`, or both. **Those two names are the only writable ones:** any other name is
readable but refused on every write, because the boundary policy defines exactly two directions.

**4. Give the repository the three files it needs.** These live in the KB repo, not here, and
nothing in this plugin creates them:

| File | Why |
|---|---|
| `.kb-lint.yml` at the repo root | Copy `<plugin-root>/.kb-lint.yml` and **set `instance:`** to match the manifest keyword. The shipped copy leaves it commented out on purpose — the template is not itself an instance — and without it every call fails closed. |
| `kb/index.md` | The index the query tool reads. Frontmatter `okf_version: "0.1"`, then a `# kb index` heading. |
| `kb/_serve/` in `.gitignore` | Versions up to 0.1.6 logged every query under that directory. The query tool writes nothing there now; the rule keeps a clone shared with someone on an older version from tracking their log. |

**5. Confirm it works:**

```
python <plugin-root>/tools/kb_query.py --instance personal
```

Exit 0 is a pass — `served 0 of 0 claims` on a new KB means the whole destination check cleared. ⚠
**Do not verify with `route`.** `route` is a write preflight, so it also applies the workspace
policy, and it will refuse from a folder that has not yet chosen a KB — which is every folder on a
fresh install, including your clone. That refusal is the workspace binding working, not a broken
setup.

**6. Commit the three files,** in the folder that holds `.kb-lint.yml`, and push them as you push anything else:

```
git add ".kb-lint.yml" "kb/index.md" ".gitignore"
git commit -m "kb: start"
```

A capture commits its topic file, the index and the files that it linked, and never the other two. A
clone that has no `.kb-lint.yml` with its `instance:` fails closed.

**7. Say which knowledge base a folder feeds.** A capture is bound to the folder that you call it from.
The capture skill asks once for each folder, at the first capture there. To say it beforehand, call this
from that folder, with `work`, `personal` or `both`:

```
python <plugin-root>/tools/kb_capture.py register-workspace --choice personal --operator-confirm
```

The config root lives outside this plugin directory, because a package manager owns and replaces
the plugin directory on every version bump. There is no environment variable to relocate it: one
variable would silently redirect all four boundary inputs at once, with no banner and nothing to
acknowledge, so the channel is refused rather than guarded.

## Trust tiers

Computed from each claim's verification method, never stored:

| Tier | Method | Served |
|---|---|---|
| T1 verified | `ran-tool`, `read-primary-source` | by default |
| T2 attested | `author-asserted` | by default, weaker |
| T3 quarantined | `model-inferred` | only with `--include-quarantined` |
| T4 quarantined | `unverified` | only with `--include-quarantined` |

Retirement is a separate axis: `superseded` and `deprecated` claims are hidden unless you ask for
`--history`. Never treat a quarantined, superseded or deprecated claim as current truth.

The tier names are not printed. A served claim is one line,
`[kind|basis|conf|id|flag] claim text (src: …)`, and you read the tier off it:

| Field | What it holds |
|---|---|
| `basis` | For a fact or procedure, its `v:` method and date, such as `ran-tool 2026-09-24`; the method gives the tier. For a decision, its status and date. For a lesson, `seen <n>, confirmed <date>`. Decisions and lessons are always T2. |
| `conf` | The confidence grade, or `-` where there is none. `QUARANTINED` for T3 and T4, and `QUARANTINED:<check>` for a claim with any lint finding, a fixable one included. |
| `flag` | Only on a retired or expired claim: `SUPERSEDED-BY: <id>`, `DEPRECATED: <reason>` or `EXPIRED: <date>`. |

A claim in a file past its `evidence.review` date carries no flag and is still served; `--fresh` hides it.

## Names of topic files

`kb-lint` and `kb-query` stand here for the plugin's `kb_lint.py` and `kb_query.py`, as "First run" writes them out.

- **Names that differ only in capitals, or in how an accent is written, are one topic.** A capture typed
  `Topic/Claim` goes into `kb/topic/claim.md` if that is there, and `kb-query --topic` finds it under either
  name. `\` divides a topic as `/` does, and you may type the ending too.
- **A topic file ends in `.md`, in any capitals.** A file named `Notes.MD` is read like any other.
- **A knowledge base that already holds two files, or two folders, whose names differ in that way only** gets a
  line on standard error that names both and asks you to merge them, once you have a copy of each text. `kb-lint check`
  and `fix`, a capture and a query print it, once a run, where the disk lists both; under `--changed --hook` the names
  are those in git's index and are looked at only when a topic file is staged and the commit is not refused for a link or
  a name, and `fix` also names two that lie on the disk only. Some disks take the two names as one: names that differ in
  capitals on Windows and commonly on a Mac, names that differ in how an accent is written commonly on a Mac. A clone
  there cannot hold both. It shows one of the two texts, and the other is in git alone. A plain `check` or `fix`, a
  capture and a query without `--as-of` print nothing of the pair there. Their silence does not mean that git holds one
  name: `git -c core.quotePath=false ls-files` lists all that it holds. So whoever sees one file there and takes the other
  name out of git loses the claims of a text that was never on that disk. Have a copy of each outside the repository before you
  stage or take out anything for the merge: "One file under two names" says where the texts lie. A Mac's disk commonly
  takes `ss` and `ß` as one as well: two files whose names differ in that only cannot lie side by side in a clone there.
  This line names no such pair, but the message about an id that is found twice does, where the disk has one file for
  both, and sends you to the same part.
  Nothing is deleted or renamed for you, and the exit status does not change. A capture whose topic fits both
  and is exactly neither exits 2 and writes nothing.
- **After you rename a folder in capitals only, let git have the new name too**, in two steps:
  `git mv kb/topic kb/other`, then `git mv kb/other kb/Topic`, and commit. Where the disk takes other capitals for the
  same name, as a rule on Windows and commonly on a Mac, a capture prints the name git has for a file it knows, so
  capturing into such a file works before that, for a folder in the claims folder and for the claims folder itself. A
  new topic in a renamed folder does not: the commit of it ends in git's error `did not match any file(s) known to git`.
  Elsewhere, as on Ubuntu, a folder that was renamed on the disk alone is a new one for git, which still has the old
  one, and a commit of a capture there can hold each claim twice. `git mv` does not find the old name then. Before you
  capture, call `git add "kb/Topic"` and `git rm -r --cached "kb/topic"`, and commit both together. Where it is the
  claims folder itself, `kb_path` comes first: see "Known limits".
- **A file name that is not UTF-8** comes from an old system and cannot be typed on Windows. `check` and `fix`
  under `--changed --hook` refuse a commit that holds such a topic file at exit 2, and print the line that takes
  what is staged of it out of the commit: a new file is then not in it, and of a file that the last commit holds,
  that version stays in git. At the end of a merge the line leaves the other branch's version of the file out.
  Such a file that was committed earlier and is not staged stops no commit by its name, and any other staged file
  with such a name does not concern them. But a claim that supersedes one in such a file cannot be committed before
  the file has another name, on any system, because the link back has to be written into the file and committed with
  it; the message says how.
- **`--as-of` goes by the names git had on that date.** A topic file that cannot be written on this system, because
  of such a name or because Windows does not allow it, is named on standard error as not read, and the rest is
  served. So is one in a second spelling of the claims folder itself, where this disk keeps the two apart. If two
  names of that date are one file on this disk, the query exits 2 and names both.

## One file under two names

Git tells names apart that a disk can take as one: two that differ in capitals, `ss` and `ß` on a Mac's disk, or the
long and the short name on Windows. Where git holds both, such a disk has one file for them. It lists that file by one
of the two names, or by a third: where folder and file both differ, a clone can have the folder's name from the one and
the file's from the other. An id that stands under both is then found twice in a commit, and the message sends you
here. Give no claim a new id: it is one claim, or a claim that two texts have. The line that asks you to merge two names
sends you here too, also where the two texts have no id in common.

Git may hold several texts of that file, each with claims that the others lack. The disk shows one of them, and not
always the one of the name that it lists. Git can also hold three or more such names: then what is said here of the two
is for each of them, and `git -c core.quotePath=false ls-files` lists them all. The texts lie here:

| The text | Where it is |
|---|---|
| on the disk | the file itself |
| staged, under each of the two names | `git show ":./<name>"` |
| in the last commit, under each of the two names | `git show "HEAD:./<name>"` |
| on the other side, while a merge is being ended | `git show "MERGE_HEAD:./<name>"`; in the place of `MERGE_HEAD` it is `CHERRY_PICK_HEAD` for a cherry-pick, `REVERT_HEAD~1` for a revert and `REBASE_HEAD` for a rebase |
| on the other side, where git keeps no name for it: `git merge --squash`, `git cherry-pick --no-commit`, `git stash pop`, or a file from `git checkout` or `git restore` | `git show "<branch>:./<name>"`; in the place of `<branch>` it is the commit for a cherry-pick, and for a stash the id that git printed when it dropped the stash. A stash that git kept, after a `git stash pop` that stopped or a `git stash apply`, is `stash@{0}`, or the entry that you named: `git stash list` shows it. What was staged in the stash is under `<id>^2`, and a file that git did not know then under `<id>^3`, and so with `stash@{0}` |
| replaced by a later commit, or dropped by a merge | in the commits that `git log --full-history -- "<name>"` lists. Without `--full-history` git leaves out the side that a merge dropped |

These lines are called in the folder that holds `.kb-lint.yml`, and they change nothing. Where a name has no text in
one of these places, git says so. A text that was staged, never committed, and then staged over is in none of them. For a
name that holds a `$`, an apostrophe or the like, "A commit refused in the middle of a merge" says which quotes it needs.

Before you stage, commit or take out anything, have a copy of each text outside the repository. Give each copy a file
name of its own: two that are called as the two names are would be one file here as well.

- **The disk's file:** copy it and do not move it. Without it the check cannot see that the two names are one file here,
  and asks for a new id after all.
- **What is staged:** `git --literal-pathspecs checkout-index --temp -- "<name>"` writes it under a name that it prints
  (`.merge_file_...`), letter for letter, with the line ends of a checkout. Move that copy out of the repository.
- **The others:** `git show "HEAD:./<name>" > "<copy>"`, and so with each line above, in Git Bash or in PowerShell 7,
  where it was tried with 7.6. Do not do that in Windows PowerShell 5.1, or in a PowerShell 7 before 7.4: there `>`
  writes the text anew, and letters such as `æ` and `ß` can come out as others.

No steps are given for what comes then, because they depend on the disk. `git add` of the one name can write into the
entry that git has for the other, `git add` of a name that git does not hold can stage nothing without a word, and
`git rm --cached` of a name can take the newest text with it. The commit is right when git holds one of the two names,
and under it every claim that your copies have, each once and with the id that it has. One id can stand in two versions,
one of them reconfirmed, superseded or deprecated since: compare them, and keep that one. Where one was reconfirmed and
the other superseded or deprecated, keep the superseded or deprecated one: the claim is retired.

A check that passes proves nothing here. It passes, and can say "nothing to lint", where the claims of one text are gone.
So look before you commit: `git -c core.quotePath=false ls-files` lists the names that git holds, and
`git show ":./<name>"` prints what is staged under the one that stays. Hold that against your copies.

On such a disk one of the two names goes out of git only in a commit without paths, which takes everything that is staged.
A commit limited to one of the two names has both again, and is refused again where an id stands under both. A commit
limited to another topic is not refused for them.

## Upgrading from 0.1.7

Run this once after upgrading, from the root of each knowledge-base clone. `<plugin-root>` is the
plugin's directory whose `.claude-plugin/plugin.json` reads `0.1.8` or later; an older version's directory
can still sit beside it, and its tools do none of this. `kb/` is the default `kb_path`: if your
`.kb-lint.yml` sets another, use that directory in both commands. First check that nothing there is
uncommitted, so the fix writes only into files that hold committed claims and nothing else:

```
git status --porcelain -- kb/
```

If it prints anything, do not run the fix: commit your own changes first, and have anyone else's committed
or set aside. When it prints nothing, run:

```
python -E -B <plugin-root>/tools/kb_lint.py fix kb/
```

Then review and commit every file the fix prints after `wrote:`. If the fix exits 1, it has
still made its other repairs: commit the files it printed, correct by hand each claim it names as gating
(the refused shapes below say how), commit those edits, and run it again. Repeat until it exits 0.

Below, as on the whole page, `kb-lint` and `kb-query` are short for
`python -E -B <plugin-root>/tools/kb_lint.py` and `python -E -B <plugin-root>/tools/kb_query.py`.

What changes:

- **A supersede flips the older claim's status.** It now reads `status: superseded` whatever it
  carried before (a decision's `accepted`, a lifted lesson's `promoted`, which keeps its
  `promoted-to:`). A claim that already carries a `superseded-by:` link with an older status is
  reported as fixable (`stale status`), and that one `fix` run repairs it. A `deprecated` claim is
  never flipped.
- **Some supersedes are refused**, with a gating error on the claim that carries the link, and the
  claim they point at is never written. A capture that would create one writes nothing at all; a
  `kb-lint fix` run still makes its other repairs, such as assigning a missing id. The refused shapes:
  - onto a `deprecated` claim, even when both links are already in place: write the corrected claim
    without a link and leave the tombstone. A tombstone that carries `superseded-by:` itself gates
    too; remove that link;
  - onto a claim another claim already supersedes: supersede the chain head instead. If the older
    claim has no `superseded-by:` yet, every claim superseding it gates, and no back-link is written
    until you remove all but one of those links by hand;
  - a claim whose `superseded-by:` names a claim that supersedes a different one, and two claims
    naming the same successor when that successor links back to neither.

  So a knowledge base that already holds two superseders of one claim gets exit 1 from that upgrade
  `fix`, and a capture into either topic file is refused until one link is edited by hand.
- **Links resolve across topic files.** A `supersedes:` whose target lives in another topic file is a
  normal write: the check resolves it against the whole knowledge base, and the fix writes the
  reciprocal and the status into the other file. The gate stays on the files you name or stage.
  Errors already in other files are not reported, but a fixable finding about a linked claim is printed
  under its own file's name. A fix run that introduces a gating error into a file it followed a link
  into exits 1 and names that file.
- **An id that collides with one in another file gates**, even when you check a single file.
- **A capture into a topic file with any gating error is refused**, and nothing is written; the
  REFUSED line names the claim that gates. The capture's dry run reports on that topic file only, so an
  error in another file never refuses it.
- **A capture writes exactly what it was given, or nothing.** It parses the line it would append and
  refuses at exit 2, writing nothing, unless the line reads back as exactly the given text and fields.
  Two inputs fail that test:
  - a `--text` that ends in a `{...}` block when no field is given: the line has no brace of its own,
    so that block would be read as the claim's metadata. With any field given, the text is written as
    prose;
  - a field value holding a `{` but none of `,` `}` `:`. It is written unquoted, and the `{` would
    move where the metadata starts. A value holding `,`, `}` or `:` is quoted and written as given.

  Also refused at exit 2: an empty or whitespace-only `--text`; a double quote in a brace value (`--src`,
  `--why` and the rest), since the grammar cannot hold one inside a quoted value (use single quotes); a
  control or line-break character
  in any value, U+0085, U+2028 and U+2029 included; and text that cannot be written as UTF-8, such as
  half of a surrogate pair. `--topic` must be a plain file name: no path segment may hold
  `< > : " | ? *`, end in a dot or a space, be a device name such as `nul`, or hold a `~` followed by a
  digit (the shape of a Windows 8.3 short name, which can resolve to another, longer-named file); the
  file name may not be empty or only dots and whitespace (`./`, `.md`, `.`, `...`); and it may not name a reserved file
  (`index.md`, `log.md`) in any letter case.
- **A capture refuses when another file it would change has uncommitted changes**, staged or not. Such a
  file is one the fix after the write would write a back-link into: the file holding the claim that
  `--supersedes` or `--superseded-by` names, or one that a link from a claim already in the topic file
  points into. The capture exits 1 with REFUSED, writes nothing, and names every such file; so does its
  dry run, and `reconfirm` refuses the same way. Committing that file would carry those changes too. If
  they are your own earlier captures or reconfirms, commit them first, then continue. (The topic file
  the capture appends to is not checked, nor is the generated `kb/index.md`; see the capture page's
  step 5.)
- **A capture refuses while a topic file's name cannot be written as UTF-8** (on Windows half of a surrogate
  pair, which an earlier version's `--topic` could create). The index refresh after the write would fail on it,
  so the capture writes nothing and names the file; the message says how to rename it.
- **A machine-local hook's check now gates a fixable finding.** Under `kb-lint check --changed --hook`,
  a missing back-link, a missing id or a stale status that is still there at commit time refuses the
  commit, whether the hook's fix could not write it or no fix ran (see "Not in this preview").
- **A query narrowed to a path resolves outgoing links only.** `kb-query kb/<file>.md` resolves a link
  from that file into another one. It does not compute a link into it from outside, so a claim
  superseded from another file whose back-link is missing is served there as current. Without the path,
  or with `--topic`, that claim is held back instead: the missing back-link is a finding, so it shows as
  `QUARANTINED:L7` under `--include-quarantined`. Once `kb-lint fix` writes the back-link, it reads
  `SUPERSEDED-BY:` under `--history`.

## Upgrading from 0.1.6

Older versions logged each query to `kb/_serve/` and took `--no-log`. 0.1.7 does neither: a script
that passes `--no-log` now exits 2, and the `kb/_serve/` directory can be deleted.

## Not in this preview

- **No pre-commit hook ships.** A hook has to find the tools at commit time, and under a plugin
  install the only path it could record is a versioned cache directory that the next version bump
  orphans. The guard every adopter has is the check `kb_capture` runs before it appends. An instance
  MAY carry its own machine-local hook (one that reads the interpreter and the tools' directory from
  its local git config); where one runs, a refusal at commit time is the gate working, and the hook
  is never bypassed with `--no-verify`. **A hook must stop when `kb-lint fix --changed --hook` exits
  non-zero**: read that command's own exit status, never through a pipe, whose status is the last
  command's (`fix … | tee` reports the `tee`). That fix judges the commit from the
  index and writes only files whose working tree equals their staged copy. If a file it must write has
  unstaged changes, or is not on the disk, it writes nothing there and exits 1; it names the file and what to do.
  Both `check` and `fix` under `--changed --hook` also refuse a commit that holds, among its staged changes, a topic
  file which a link takes out of the knowledge base, or one whose place could not be found out. They name the file and
  say how to leave out of the commit what came through the link; at the end of a merge that is another way than in
  any other commit (see "A commit refused in the middle of a merge"). Any other file behind the link is not looked at. It is neither
  named nor counted, and goes out with the same line. A topic file which a link takes out and that
  was committed earlier is no reason to refuse. When a commit holds a claims file of your own, such a file is
  left out and named, so its claims do not count: a claim of your own that supersedes one of them is an
  error, and **one of your own with the same id is not noticed here**; a plain `kb-lint check` in another
  clone reports it where git holds an ordinary file; where git holds the link itself, no check names it. If its
  link leads nowhere, `check --changed --hook` does not pass a commit of your own
  claims until the link is mended or the file is taken out of git. If the claims in that file are yours, mend the
  link. `git rm --cached` leaves this disk alone, but the file goes from every other clone at its next pull, and a newer
  text of it that is staged goes too, so keep a copy of that first: the message has the lines. Then commit without
  paths and without `-a`: that takes everything that is staged. Where some of that belongs to another commit, name the
  file that you took out beside your own, `git --literal-pathspecs commit -- "<your file>" "<file>"`, and the rest stays
  staged; with your own paths alone the commit is refused again. Such a commit takes your file as it is on the disk, not
  as it is staged, and puts that text in the place of the staged one. So look at
  `git --literal-pathspecs diff -- "<your file>"` first: it prints nothing where the two are the same. If the staged text
  has something that the disk does not have, keep a copy of it: "One file under two names" has the line. The commit by paths
  works for a file behind a linked folder. Where something stands at the file's own place it does not, and the other work
  goes into this commit.
  **A link to a single file of your own that was committed earlier** counts there as a text without claims, whatever the
  file holds. So where claims are reached through such a link only, because their file lies beside the claims folder,
  the same two things hold:
  a staged claim that supersedes one of them is an error, though a plain `kb-lint check` passes it, and one with
  the same id is not noticed, though a plain check reports it wherever the disk has the link.
  **A hook finds staged claims only when `.kb-lint.yml` lies at the top of the repository**, `kb_path` is
  written without `./`, and git holds the claims folder under the name in `kb_path` or under the one that the disk
  lists. Otherwise, once it has found that config, it says "nothing to lint" and passes. So if you change `kb_path`,
  or want another name for the folder, rename it with `git mv`, in two steps where git refuses one. Where the folder
  has its new name on the disk already, the way depends on the disk. Where the disk takes the old and the new name for
  the same one, as a rule on Windows and commonly on a Mac for names that differ in capitals only, `git mv` still works,
  in the two steps that "Names of topic files" gives. In every other case `git mv` finds the old one no more: stage the
  new name (`git add`) and take the old one out of git (`git rm -r --cached`).
  As a backstop, `kb-lint check --changed --hook` refuses a commit that still carries any
  fixable finding. To clear it, run `kb-lint fix --changed --hook`, stage exactly the files it names, and
  commit again; a plain `kb-lint fix` has no working-tree rule and can write into a file that holds
  someone else's unstaged edits. **A hook can widen a commit.** The fix writes into
  any file a staged link points into, and a hook that stages the files the fix names stages each one
  whole. A hook that stages more than the fix names (`git add -u`, say) can also sweep another session's
  uncommitted edits into the commit. A hook that stages what the fix names must stage each path
  literally, as `git --literal-pathspecs add -- <path>`, since otherwise a topic file named `notes[1].md`
  is a glob that also stages `notes1.md`; and it must strip the carriage return that Python on Windows
  ends each captured line with. It must also refuse a commit limited to paths (`git commit -- <paths>`,
  or `-o`) whenever the fix wrote anything: git runs the hook on a temporary index, so it would commit
  the write but leave the real index without it. A hook can tell by the name in `GIT_INDEX_FILE`: git
  calls the repository's own index `index` (or `index.lock` under `-a` and `-i`), so treat any other name
  as such a commit, which also covers an index the user set.
- **An agent that may write only in its project folder.** The tools write into the knowledge base's folder, and
  `init`, `register-workspace` and `register-work-path` into the settings folder. Where an agent is kept from
  writing there, no promise is made that a capture works. The tool then ends with exit 1 and one line that has
  `NOT PERMITTED` in it and names what the system refused. For a capture and `reconfirm` the line says whether the
  claim is on the disk and what was not done, for `kb-lint fix` which files were written before, and for the others
  what was made or registered, so that nobody believes a claim was saved which was not. A manifest or a
  `.kb-lint.yml` that is there and may not be read is called a file with a fault instead, or one without its
  `instance:` key.

## Known limits

On macOS and Linux this version is checked by automated tests only: "Requirements" says which systems and tests. Beyond
that, this is what it does not do right, or not everywhere. Only the point on two sessions is about a claim that can be
lost; in all others it is still on the disk or in git. The lines are called in the folder that holds `.kb-lint.yml`.

- **After names were changed in capitals or accents only**, on every system, `kb-query --as-of` can leave claims out or
  stop with an error. It deletes nothing, and says on standard error what it did not read, or which two names stopped it.
- **In rare states of a rebase** a refused commit gets no steps from the tool. It names the part "A commit refused in the
  middle of a merge" below, which has them.
- **`kb_path` gives the claims folder in other capitals than the folder has.** Where the disk takes these for the same
  name, as a rule on Windows and commonly on a Mac, they do no harm. Elsewhere, as on Ubuntu, `kb_path` has to be letter
  for letter the name of the folder. Else a plain query and `kb-lint check` stop with `no such path`, but **a capture
  makes a second folder by the name in `kb_path` and writes there**, at exit 0, and from then on the claims in the first
  folder are not read any more. So look at `kb_path` before the first capture there. To mend it, bring the claims of the
  second folder into the first, each with the id that it has, take the second folder out, and put `kb_path` right, all
  in one commit.
- **`kb_path` gives the claims folder by a short name of Windows**, such as `KNOWLE~1`. Then `kb-query --as-of` can end
  in a traceback (`FileNotFoundError`), the commit check can say "nothing to lint" and pass though claims are staged,
  and `kb-lint fix .` can print a name that git does not have: staged by it, git holds the file twice. So write the
  folder's name in `kb_path` as the disk lists it. **If git has the short name** (`git -c core.quotePath=false ls-files`
  shows it), **give git the listed one in the same commit:** with the config alone changed, the check says "nothing to
  lint" and passes whatever is staged under the short one. If that list shows the listed name as well, each of the two
  can have claims that the other lacks, and the last line below takes those of the short one out: first go by "One file
  under two names". First commit what is open in that folder. Then change `kb_path`, stage `.kb-lint.yml`, and call
  `git add "<listed name>"` and `git rm -r --cached "<short name>"`. Where git had the short name alone, `--as-of` exits
  2 for a date before that commit, since git had no folder of the new name then: the next point says how to read it.
- **Where git holds the claims folder under a short name and the listed one**, `kb-query --as-of` reads one of them and
  does not name the other. `git rev-list -1 --before=<date> HEAD` prints the commit of a date,
  `git -c core.quotePath=false ls-tree -r --name-only <commit>` its files, and `git show "<commit>:./<file>"` the text
  of one.
- **Where git holds a file under two names that differ in capitals or accents, and the disk lists a third**, a capture
  prints the disk's name, which git does not have. `git add` of it stages nothing, without a word, and the commit ends in
  `did not match any file(s) known to git`. The claim is on the disk. "One file under two names" says what to do before
  you bring the names together.
- **With Python 3.9 on Windows, a linked folder in the claims folder that leads nowhere** ends `kb-lint check` and
  `fix`, a query, a capture and a `reconfirm` in a traceback (`FileNotFoundError`), each before it has written anything:
  no claim was saved. Mend the link or take it away, and call them again. With 3.12 and 3.15 it does not happen; no
  other version was tried.
- **In a sparse checkout** the tools see only what is checked out, and do not say that files are missing. A plain query
  serves the claims of these files alone, a capture leaves the other topics out of `kb/index.md`, and a claim that
  supersedes one outside is refused with `not found in corpus`, though the id exists: do not drop the link for that.
  Have the claims folder checked out whole: `git sparse-checkout add "<claims folder>"`, or
  `git sparse-checkout disable` where that does not bring all of it. If `git add` refuses a file that the fix names,
  because it lies outside the sparse checkout, nothing is lost: `git --literal-pathspecs add --sparse -- "<file>"`
  stages it.
- **A staged link that is called `log.md`, or `index.md` in a subfolder**, passes the commit check unnamed where the
  disk holds it as an ordinary file. `git ls-files -s` shows it by the number `120000`, and
  `git --literal-pathspecs reset -- "<file>"` leaves it out of the commit. Only where the last commit holds the link
  already, which `git ls-tree -r HEAD` shows by the same number, does it take
  `git --literal-pathspecs rm --cached -- "<file>"` and a commit to have it out of git.
- **`kb-lint check --changed` without `--hook`** says "nothing to lint" of a staged file that the disk does not have
  under git's name, such as one whose name is not UTF-8. With `--hook` it looks at the file, or refuses the commit for
  its name.
- **A topic file whose text is not UTF-8** ends every plain `kb-lint check` and `fix`, every query, every capture and
  every `reconfirm` in a traceback (`UnicodeDecodeError`) that does not name the file. A capture that ends so has
  written nothing: no claim was saved. `check` and `fix` under `--changed --hook` end so as well once any topic file is
  staged, also when the faulty one was committed earlier. This names it, with your claims folder in the place of `kb`:

  ```
  python -c "import pathlib; [print(f) for f in pathlib.Path('kb').rglob('*') if f.name.lower().endswith('.md') and f.is_file() and f.read_bytes().decode('utf-8', 'ignore').encode('utf-8') != f.read_bytes()]"
  ```

  First have a copy of that file outside the repository. Open it in the encoding that it was written in, save it as
  UTF-8, and then look at its letters. An editor that opens it as UTF-8 puts a sign in the place of each letter that it
  cannot read; once that is saved the letters are gone, and the line above names the file no more. `--as-of` ends in the
  same traceback for a date at which git held such a file: ask for another date, or read single files with the lines
  above that begin with `git show`.
- **Names that differ only in how an accent is written** are printed with the accents written out, such as `caf\xe9.md`,
  in the two messages that send you to "One file under two names", so that you can tell them apart; other messages can
  print the two alike. Git does not know a name by that. `git -c core.quotePath=false ls-files -s` lists each with an id
  before it, and `git show <id>` prints the text that is staged; `git -c core.quotePath=false ls-tree -r HEAD` does the
  same for the last commit.
- **Two sessions that write into one topic file at the same time.** A `reconfirm` writes the whole file from the text
  that it read at its start, and does not look again; a capture does the same within a much shorter time. A claim that
  another session wrote in between is then gone from the disk and was never in git, though that session was told
  `wrote`. So do not capture or reconfirm into one topic from two sessions at once.
- **The list of work folders, `work-paths.txt`, does not tell you of a line that protects nothing.** A line that begins
  with `#` is a comment, also where a folder stands in it. A folder that is not there, by a slip or a later renaming,
  blocks nothing, and on Windows neither does a line with a tab or most other control characters in it. The folder that
  you meant is then open to personal saves, as far as this list goes. So do not write the lines by hand:
  `python <plugin-root>/tools/kb_capture.py register-work-path --path "<folder>" --operator-confirm` refuses a folder
  that is not there. Call it for each folder, and again after you rename one; a folder may stand in the list twice.
- **A claim that only a claim in a left-out file supersedes** is served as current. A link that takes a file out of the
  knowledge base has the tools leave the file out; the check and a query say at most that it was `NOT READ`, and nothing
  of the older claim. Have the newer claim in the claims folder itself: `kb-lint fix` then writes the link back, and the
  older one is retired.
- **Two claims that supersede the same older one, which has no `superseded-by`:** a plain query serves the older one as
  current and leaves both newer ones out. `kb-lint check` names the two. Keep the link of one of them, let the other one
  supersede that claim, and call `kb-lint fix`.

## How to take it out

These lines are for Claude Code, and were tried with 2.1.358. For Copilot CLI, by its documentation,
`copilot plugin disable <plugin name>` switches a plugin off, `copilot plugin uninstall <plugin name>` takes it out, and
`copilot plugin marketplace remove aor` takes the marketplace out; by its release notes an uninstall removes the
plugin's files. None of that was tried here. Point 1 comes first there too, and point 3 is about what this plugin leaves
under either.

1. **First take out a commit hook of your own that calls these tools**, in each knowledge base, or point it elsewhere. A
   hook that names the plugin's folder still works right after the plugin is uninstalled, because Claude Code only marks
   that folder then. By its documentation a cleanup removes the folder once the mark is at least 14 days old, and not
   while no plugin at all is installed. So such a hook can go on working for two weeks or longer, and then it stops
   every commit.
2. `claude plugin disable aor-kb@aor` switches the plugin off and leaves it installed; `claude plugin enable aor-kb@aor`
   switches it on again. `claude plugin uninstall aor-kb@aor` takes it out.
3. **What stays where it is:** your knowledge base, with its history, and the settings folder that `init` made ("First
   run", step 2, says where it is). Nothing in this plugin deletes either. The settings folder holds `instances.yml`,
   which says where your knowledge bases are, `workspaces.jsonl`, the choice made for each folder, and `work-paths.txt`,
   the list of work folders from which a personal save is refused. All copies of the plugin that you have share it, one
   under Copilot CLI too. So delete it by hand only if no copy uses it any more, and keep a copy of `work-paths.txt`:
   after a new install you are asked for the choice of each folder again, but that list is empty, and those folders are
   not refused any more.

`claude plugin marketplace remove aor` takes out every plugin that you have from this marketplace, not this one alone.

## A commit refused in the middle of a merge

`kb-lint check` and `fix` under `--changed --hook` refuse a commit that holds a topic file which a link takes out of
the knowledge base. While a merge, a cherry-pick or a revert is being ended, or a rebase that stopped at a conflict, a
plain `git reset` of that file would drop what the other side brought. The message prints the lines that fit. Here is
the same way once more. All lines are called in the folder that holds `.kb-lint.yml`, and `<place>` is where the link
stands: the first part of the file's path that is a link, such as `kb/joined` for `kb/joined/own.md`. The message
names it.

A line that the message prints has the real name in it, between quotes that Git Bash and PowerShell both leave alone,
or the message says how each of the two needs that name written. Where you put a name into a line yourself, as below:
double quotes are right for most names. A name that holds a `$`, a backtick, a `!` or a curly double quote needs
single quotes. If it has an apostrophe or a curly single quote as well, write that one in Git Bash as `'\''` (a curly
one stays as it is), and in PowerShell twice. In the wrong quotes a line can reach another name, and git does not
always say so.

1. Do not reset, commit or call `--abort` yet. While the link is there, `--abort` can delete a file behind it.
2. If you moved a file of your own to where the link leads, move it back to its old name now. The one behind the link
   may be the only one.
3. Take the link itself away, not what is in it: while it is there, the lines of step 5 write through it, into what it
   leads to. In Git Bash that is `rm -- "<place>"`, in PowerShell `Remove-Item -LiteralPath "<place>"`. From then on
   the check does not see what came through the link, and passes a commit that holds it: so do not stop before the last
   step. If you moved the own folder or file aside, it is your copy, and it has to lie outside the repository: inside
   it `git add` stages it like any other file, and its claims would count twice. If that has happened, move it out and
   call `git --literal-pathspecs rm -r --cached -- "<copy>"`.
4. Step 5 writes `<place>` anew, in git and on the disk. What you resolved or edited there by hand is then only in a
   copy that you made, behind the link if the link was there before you did it, or in what is staged now, and the staged
   text goes: everything below `<place>`, whether the message names it or not. This lists it:

   ```
   git -c core.quotePath=false --literal-pathspecs diff --cached --name-only --diff-filter=d -- "<place>"
   ```

   If one of these texts is nowhere else, keep a copy of it first:

   ```
   git --literal-pathspecs checkout-index --temp -- "<file>"
   ```

   That writes it under a name that it prints (`.merge_file_...`). Move that copy out of the repository.
5. Let git make the merge once more, beside what is staged. The first line of what it prints is an id; exit 1 is
   usual and says that there are conflicts.

   | Being ended | Line |
   |---|---|
   | a merge | `git merge-tree --write-tree HEAD MERGE_HEAD` |
   | a cherry-pick | `git merge-tree --write-tree --merge-base=CHERRY_PICK_HEAD~1 HEAD CHERRY_PICK_HEAD` |
   | a revert | `git merge-tree --write-tree --merge-base=REVERT_HEAD HEAD REVERT_HEAD~1` |
   | a rebase | `git merge-tree --write-tree --merge-base=REBASE_HEAD~1 HEAD REBASE_HEAD` |

   Then, with that id in the place of `<id>`:

   ```
   git --literal-pathspecs reset <id> -- "<place>"
   git --literal-pathspecs checkout -- "<place>"
   ```

   Git and the disk then hold there what git makes of it by itself, and everything else that you resolved or staged
   stays. What any other command has brought to `<place>` is dropped. If it was `git merge --squash`, a `--no-commit`
   or `git stash pop`, call it once more when the merge, the cherry-pick, the revert or the rebase has ended, and not
   before (for `git stash pop`: `git stash apply` with the id that git printed when it dropped the stash, or with
   `"stash@{0}"`, in quotes, where git kept it: `git stash list` shows the entries). A conflict that you had settled
   for it can come back then, and is to be settled again. Do not call `git checkout <branch> -- <file>` again: it
   writes the whole file over what came into it since, and names no conflict.
   `git restore --source=<branch> --staged --worktree -- <file>` writes it over in the same way. Once the merge, the
   cherry-pick, the revert or the rebase has ended, take what you want of it by hand, from
   `git show "<branch>:./<file>"`. If the second line answers that a name did not match any file known to git, look
   at the name in that answer. If it is the whole name of `<place>`, git has nothing there: go on. If it is not, a
   shell has changed it, and neither line has done its work: call both again, with the name in other quotes.

   For a file that you moved back in step 2, call the first line alone, with its old name in the place of `<place>`.
   Git then holds what it makes of that file, and the disk keeps your text as it is. Stage that only if it has the
   other side's change in it; if you did not edit the file, call the second line for it too, which takes git's text.
6. Look at the lines of `git merge-tree` that begin with `CONFLICT`, a word that git may write in your language. A file
   named there that is `<place>` itself, or one that you moved back, or that lies below `<place>`, has the conflict
   marks in its text again: lines that begin with `<<<<<<<`, `=======` and `>>>>>>>`. This check does not look for them
   and can pass them. If it says that an id is found twice in such a file, that means the marks, and not that a claim
   needs a new id. If your copy holds the text you resolved, put it in the place of the file and stage it. An older
   copy lacks the other side's change: then, or without a copy, settle the marks by hand, or take your text from behind
   the link. A file that one side deleted has no marks, and it is staged: if you do not want it, take it out with
   `git rm -f`. If such a line names a file whose text is now nowhere, neither staged nor on the disk, under no name, put
   it back by hand, from your copy or from the commit that brought it, and stage it.
7. For a rebase, call `kb-lint check --changed --hook` yourself now, and go on only if it passes:
   `git rebase --continue` does not call the commit hook. Then end it without `-a`: `git commit`,
   `git cherry-pick --continue`, `git revert --continue` or `git rebase --continue`.

What else to know:

- **The hook does not see every end of a rebase.** `git rebase --continue` commits without it, so what a link brought in
  is refused only when you call `git commit` or the check yourself.
- **A rebase that stopped to edit a commit** has made that commit already: there the way out of any other commit is
  right, and the message prints it. If you have undone that commit since, to split it (`git reset HEAD^`), its change at
  `<place>` is not in the last commit, and this way leaves it out: stage it again from your own copy for the commit that
  is to hold it. Where a rebase stopped at a conflict and what git keeps does not show that it is still open, the check
  cannot tell which way fits, and prints no lines. You can. If you have committed all of the conflict yourself with
  `git commit`, take the link away and call `git --literal-pathspecs reset -- "<place>"`, as for any other commit. If the
  conflict is still open, go by the steps above with the line for a rebase: so if you have committed nothing of it yet
  (a `git commit` that was refused has committed nothing), also after you edited git's message or called `git reset`,
  and if you have committed a part. Either way drops what another command, such as `git cherry-pick --no-commit`, has
  brought to `<place>` since the stop. Where you went by the line for a rebase, step 5 says how to have it again when the
  rebase has ended, and the lines of the point that begins "After `git merge --squash`, a `--no-commit` or
  `git stash pop`" are not for you. Where you called the plain reset, that point says how to have it again; for
  `git checkout <branch> -- <file>` step 5 says it.
- **A rebase that stopped because a file that git does not know lies in the way** has begun nothing of that commit. Take
  that file out of the way. The newer kind of rebase takes the commit up again: take the link away and call the plain
  reset of the point above. `git rebase --apply` does not take it up again, and would leave it out or commit the part at
  `<place>` alone: there begin again as the last point says, with `git rebase --abort`, whatever the message prints.
- **After `git merge --squash`, a `--no-commit` or `git stash pop`** a commit is refused like any other, and the line of
  that message drops what they brought to `<place>`. This point is for a commit of its own, and not for the middle of a
  merge, a cherry-pick, a revert or a rebase whose conflict is still open, where these lines would take out what step 5
  brought: there step 5 says how to have it again. For a commit of its own, call these before you commit, once the link
  is away and that line is called. For a squash, `git merge-tree --write-tree HEAD <branch>`. For a cherry-pick,
  `git merge-tree --write-tree --merge-base=<commit>~1 HEAD <commit>`. For a stash the same line, with the id that git
  printed when it dropped the stash. A stash that git kept is `stash@{0}`, or the entry that `git stash list` shows, and
  needs quotes: `git merge-tree --write-tree "--merge-base=stash@{0}~1" HEAD "stash@{0}"`. Then the two lines of step 5.
  Steps 4 and 6 hold here too: keep a copy of what you settled by hand and of a folder that you have put back in its
  place, since these lines write over both, and look at the lines that begin with `CONFLICT` before you commit. Each
  brings in one of them; after more than one, settle the rest by hand.
- **After more than one `git revert --no-commit`** git keeps the name of the last one only, and the lines of step 5 drop
  what the others did at `<place>`: call those once more when this is committed.
- **The line needs git 2.38 or later** for a merge, and 2.40 or later for the other three. It makes the merge as git does
  without options: if you gave `-s` or `-X`, look at the text, and if the two histories have no commit in common, add
  `--allow-unrelated-histories` behind `--write-tree`.
- **Where one of the two sides holds the link itself**, the lines bring it back, and the hook refuses again. Then choose
  which of the two the knowledge base shall have. A link that leads out of it is refused each time. To have your own
  file there, call `git --literal-pathspecs rm --cached -f -- "<place>"`, take the link away if the disk has one, put
  your file in its place, and call `git --literal-pathspecs add -- "<place>"`. A plain `git add` is not enough: where
  the disk has no such links, git would keep the entry a link, with your claims as its text.
- **The other way is to stop and begin again.** It is the one for a git that does not know the line, and where the message
  prints no lines and nothing above helps: for a merge of more than two branches, for a commit that has not exactly one
  parent, while two of these things are under way, for `git am`, or where git could not be asked. After steps 2 to 4
  call `git --literal-pathspecs reset -- "<place>"` and `git --literal-pathspecs checkout -- "<place>"`, the first also
  for each file that you moved back, and then the command with `--abort`, such as `git merge --abort`; while two things
  are under way, that of the one you began last, and then that of the other. That gives up every conflict resolved so
  far, in every file, and all that is staged; for a cherry-pick or a revert of several commits also those already
  made, and for `git am` the patches already applied; for a rebase also edits of tracked files that were not staged.
  Keep a copy of what you want to have again.

MIT licensed — see `LICENSE`. That holds for this project's own files; the copies in `third_party` have their own
licences, which `third_party/SOURCES.md` names.
