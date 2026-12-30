---
name: aor-kb-capture
description: Record something you learned this session as a properly evidence-graded KB claim, routed to the personal or work instance. Routing is fail-closed but it is not a boundary guarantee - it never reads the claim's content and cannot tell work knowledge from personal, it takes its signal from the working directory the command runs in, and its signal lists are empty until you fill them. Thin wrapper over the OKF-E kb_capture CLI.
allowed-tools: Bash, AskUserQuestion
argument-hint: "<personal|work> <kind> \"<claim>\" [how-known] [conf] [source]  |  help  |  (or just describe it in a sentence)"
license: MIT
compatibility: "Windows; macOS 15 and 26 (Apple's chip) and Ubuntu 24.04 and 26.04 checked by automated tests only: nobody has used this version by hand there. Any other macOS and any other Linux: not tried. Needs Python 3.9 or later on PATH."
---

# /aor-kb-capture — record an evidence-graded KB claim

Thin wrapper over the OKF-E `kb_capture` CLI. **The employer-boundary control lives in the tool, not
here** — it validates the instance against the target repo's live git remote + identity and HALTs
fail-closed on any mismatch. Your job is to gather the right fields (kind-specific), show a dry-run,
get an explicit confirmation, and let the tool do the boundary-checked write. **Never hand-edit KB
files; never guess the instance.**

## Constants (preflight — verify before running)

The tool ships inside this plugin, in `tools/` at the **plugin root** — the directory two levels
above this SKILL.md (`../../` from here). Resolve that once and use the resolved path.

```
PY  = <python> -E -B
CAP = <plugin-root>/tools/kb_capture.py
```

**Which Python.** On macOS and Linux try `python3` first, then `python`. On Windows try `python`
first, then `py -3`. Take the first whose `--version` says 3.9 or later, and use it in place of
`python` in `PY`. If none does, tell the user that this plugin needs Python 3.9 or later, stop, and
install nothing yourself.

The tools load the library that parses every file from the plugin's own folder, whatever else is
installed. `-E` ignores `PYTHON*` environment variables, so a `PYTHONPATH` cannot put another file in
the place of a module of Python's own, such as `json`. `-B` is a second
layer against `.pyc` in the shipped tree — the tools already set `sys.dont_write_bytecode`
themselves, so the flag is what still covers a run that dies before reaching that line.
Both are part of the command — do not drop them.
If `tools/kb_capture.py` is not where this says, say so plainly and stop — do not guess another
path.

## Operating discipline

- **Invocation acknowledgement:** first line = ``Running as `aor-kb-capture` → <personal|work> KB.``
- **Help:** if the argument is `help`, `--help`, `?`, or **empty with no capturable content**, print the HELP block below verbatim and stop.
- **Instance is required and never guessed.** Resolve `work` or `personal` from the user. If the session is mixed or the instance is ambiguous, **HALT and ask** — do not default.
- **Recorder, not verifier.** Record how you actually know something; never inflate a grade.
- **Don't `cd` before invoking** — there is no `--workspace` override; the SEC-002 guard trusts the real shell cwd, so run the tool from the folder you're actually working in.

## SEC-002 workspace binding — how to handle the two new HALTs

The tool ties the **folder you're working in** to a KB. The first capture from a new folder, and every
personal save from a mixed/unassigned folder, needs a one-time or one-tap operator answer. **Relay these
in plain language — the operator sees only "this folder" + "work KB / personal KB", never a path/jargon,
except where a bullet below says to relay the message.**

- **`workspace-choice HALT … not assigned to a KB`** → the folder is unregistered. Ask via `AskUserQuestion`:
  *"Which knowledge base should notes from **`<folder leaf name>`** go to? I only ask once."* →
  **Work KB** / **Personal KB** / **Not now** (Not now = cancel, nothing saved). On an answer, run
  ``<PY> <CAP> register-workspace --choice <work|personal> --operator-confirm`` **from that same folder**,
  then retry from step 1. (`both` is not offered here — reach it only via the guided upgrade below.)
  - If the HALT includes an **advisory work-pattern note** (the folder name matched one of your
    configured `advisory_name_patterns`, e.g. `acme-*`), relay it as a
    soft nudge only — *"(the name looks like it could be work — your call)"* — it decides nothing.
  - For a **gitless work folder** you want structurally protected (so a future personal save from it is
    hard-refused, not just confirm-gated), offer to run
    ``<PY> <CAP> register-work-path --path <dir> --operator-confirm`` — the operator's explicit "this is a
    work directory" declaration.
- **`workspace-policy HALT: work signal … -> personal`** → the folder looks like work: its git
  remote or commit email matched your configured work domains;
  a personal save is refused, hard. Do **not** work around it. Tell the operator plainly and capture the
  note from a personal folder instead.
- **`workspace-policy HALT: personal-only -> work`** (or `work-only -> personal`) → the folder is registered
  for the *other* KB. Offer a **guided upgrade**: *"this folder is set to <KB>; does it feed **both**?"* →
  if yes, ``register-workspace --choice both --operator-confirm``; if no, cancel. (A `-> personal` upgrade is
  auto-refused by the tool for a work-signalled folder — never a quiet widen.)
  - If that is **refused because the folder is registered under another name** (`one folder under two names`:
    the folder or one above it was renamed, in capitals only, say), relay the message, which names the
    registry file and the old name. The operator takes the lines out of that file; **you never edit it**.
    Then run the same command again.
- **A message that begins `work-path list ...` or `registry load HALT: ...`** → something in one of the
  operator's two settings files, `work-paths.txt` or `workspaces.jsonl`, stops the tool. Nothing was saved.
  Relay the message whole. The operator corrects the file; **you never edit either of them, and never suggest
  taking a line out of `work-paths.txt` to get a save through**. If the operator asks whether a line may go: only
  when the folder itself, under its right name, no longer exists, which the operator looks up, since a line with a
  damaged name finds no folder either way. Then run the same command again.

## Flow (conversational-primary — the user may just describe the claim)

1. **Preflight + boundary probe** (read-only): `<PY> <CAP> route --instance <instance>` → expect `(boundary OK)`.
   If it HALTs, handle per **SEC-002 workspace binding** above (register / upgrade / redirect), or for a
   destination mismatch translate to plain language, stop, and offer the other instance.
2. **Determine the kind** (fact | decision | procedure | lesson) and gather the **kind-specific** fields — ask only for what that kind needs:
   - **fact** → `--v <how-known> [--conf <level> --src "<origin>"]` (conf + src required unless `--v unverified`, which is bare)
   - **procedure** → `--v <how-known>` (a last-known-working method; `--conf`/`--src` optional)
   - **decision** → `--status proposed|accepted --why "<rationale>" --date <today>` (NO `--v`, NO `--conf`)
   - **lesson** → `--seen <count> --confirmed <today>` (NO `--v`, NO `--conf`)
   - always: `--topic <slug>` (the kb/ file it joins; suggest one, e.g. `release-process`). Names that differ only in capitals, or in how an accent is written, are one topic: the claim goes into the file that is there, and its name is printed.
   - for `<today>`, get the real date (`date +%F` / `Get-Date -Format yyyy-MM-dd`), don't hardcode.
3. **How-known + the honesty gate (facts/procedures).** Map the user's basis to `--v`:
   `author-asserted` (you/a source stated it) · `model-inferred` (you inferred it — name inputs in `--src`) · `unverified` (unsure — bare). If the user claims **`ran-tool`** or **`read-primary-source`**, ASK: "did you actually run that tool / read that source *this session*?" — if yes, add `--verified-in-session`; if no, record `author-asserted` instead and tell them. (The tool enforces this floor regardless.)
4. **Dry-run first, then confirm by naming the KB back.**
   ```
   <PY> <CAP> add --instance <instance> --dry-run --topic <slug> --kind <kind> --text "<claim>" [fields]
   ```
   Show the exact claim line + the resolved **repo path** it will land in. Ask the user to confirm by **naming the instance** ("yes, work" / "yes, personal") — not a bare "ok".
   - **Folded personal confirm (SEC-002):** if `--instance personal` from a **`both`** or unattested folder, that same "yes, personal" IS the safety confirm — phrase it *"…and this folder feeds both KBs, so confirming: this note is personal, not work? It syncs to personal GitHub."* Only on a "yes, personal" do you add `--confirm-personal` at step 5.
5. **Write, and commit in the same step** (drop `--dry-run`, and do not pass `--quiet`: it hides the fix's `wrote:` lines, which this step reads; add `--confirm-personal` only per the folded confirm above). Read the exit code, then:
   - **Exit 0** = written and linted clean. Commit at once in the instance repo, staging **the index, by the path printed after `refreshed`,** and **every path the write printed after `wrote`**: the topic file, plus any other topic file the fix wrote into because the other end of a link lives there. Both halves of a link go into one commit; a half-linked commit is served as quarantined. Each file is staged whole, so first check each one with `git -C <repo-root> --literal-pathspecs diff HEAD -- <file>`, which shows every change since the last commit, staged or not, and with `git -C <repo-root> --literal-pathspecs status --porcelain -- <file>`, which also shows a file git does not track yet (`??`); `git diff HEAD` prints nothing for that. The topic file you appended to may also hold another session's uncommitted claim, and that would ride into this commit: a change you did not make, or `??` on a file the write did not print as `new` (someone created it and has not committed it), means stop and ask the operator.
     ```
     git -C <repo-root> --literal-pathspecs add -- <the path printed after "refreshed"> <every path printed after "wrote"> && git -C <repo-root> --literal-pathspecs commit -m "kb: capture <short note>" -- <the path printed after "refreshed"> <every path printed after "wrote">
     ```
     The index is `kb/index.md` as a rule; take it as it was printed all the same, since git may have it in other capitals than the disk. The `--` and the paths limit the commit to exactly these files. Another session may have staged a change anywhere in the repository, and `git commit -m` alone would commit that too. `--literal-pathspecs` makes each path name exactly one file: without it, a topic file named `notes[1].md` is a pattern that also matches `notes1.md`. Single-quote each path you substitute, in these commands and in the checks above (`'kb/notes[1].md'`): unquoted, Bash can expand the same pattern before git sees it.
   - **Exit 1 with `REFUSED`** = **nothing was written**. The REFUSED line names what stops the write:
     - the new claim itself: a target that exists nowhere, a `deprecated` target, or a target another claim already supersedes;
     - a claim already in that topic file, which must be fixed before anything can be appended there;
     - or another topic file that the write or its fix would change and that has uncommitted changes: the file holding a claim you supersede or are superseded by, or one that a link from a claim already in your topic file points into. If those changes are your own captures or reconfirms from earlier in this session, commit them first, then continue; otherwise ask the operator.
     - or a topic file whose name cannot be written as UTF-8 (an earlier version could create one): the index refresh after the write would fail. Report it with the whole message, which says how to rename it; the operator renames that file.

     There is nothing to commit.
   - **A line on standard error that says two names `differ only in capitals or in how an accent is written`** changes no exit code and stops nothing. Relay it once: the operator merges the two files or folders; you never do that unasked.
   - **The commit ends in git's `did not match any file(s) known to git`** = git has another name for the file than the disk. The claim is on disk and nothing was committed. `git -C <repo-root> -c core.quotePath=false ls-files` shows git's names and changes nothing. There are two causes. The folder of a new topic, or the claims folder itself, was renamed in capitals only, and git still has the old name; `git add` has then left the index and the topic file staged, and the README's "Names of topic files" says how git gets the new name. Or git has the file under two names that differ in capitals or in an accent, and the disk lists a third: the README's "One file under two names" says what to do, and a copy of each text comes before anything else. Report which of the two it is; do not work around it.
   - **Exit 1 with `WROTE … then the fix pass failed on <file>`** = the claim **is** on disk, but the named file does not lint. Report it and fix what is named before you commit; never commit a file the fix pass failed on.
   - **Exit 1 with `NOT PERMITTED`** = the system refused the tool access to the file it names. You may be allowed to write in your project folder only. Relay the line whole. Never say that the claim was saved unless the line says that it is on the disk, and then do not capture it again and do not commit it yet: it can lack its id, the link in another file and its line in the index. The operator gives you access. If the line says that no claim was written, begin again at the dry run once you have it. Otherwise, before anything is written, check the topic file that the line names, and the file that holds the other end of a link of your claim, as under Exit 0: a change that is not yours means stop and ask. If the line's `Not done` names an id or a link, run `<PY> <plugin-root>/tools/kb_lint.py fix '<repo-root>/<topic file>'`, for that one file and never for the folder, since a plain fix also writes into files that hold another session's draft. It writes the id and the link, not the index, which the next capture makes anew. If no fix was needed, or it exits 0, check the topic file and every path printed after `wrote:`, by the capture or by the fix, as under Exit 0. Look at `git -C <repo-root> status --porcelain -- <the claims folder>` too, since the refused run may have written a linked file and never named it: a file there that holds the other end of a link of your claim belongs to the commit, any other is not yours and stays out. Commit them without the index, and tell the operator that the index lacks this claim until then. If the fix ends in another way, relay it and stop. Do not try another way to write.
   - **Exit 2** = a routing/boundary/workspace HALT, or an input refused before anything was written. The input cases: an empty or whitespace-only `--text`; a double quote in a brace value (rephrase with single quotes); a line that would not read back exactly as given, which means a `--text` ending in a `{...}` block with no field given, or a field value holding `{` without any of `,` `}` `:` (rephrase it); a control or line-break character, or text that cannot be written as UTF-8; or a `--topic` that is not a plain file name (an empty name, one of only dots, or a name holding a `~` followed by a digit, counts as not plain), that names a reserved file such as `index.md`, in any letter case, or that fits two files whose names differ only in capitals or in an accent and is exactly neither (the message names both; ask which one). Report it, or handle a `CONFIRM: -> personal` HALT by asking "yes, personal" then re-running with `--confirm-personal`.
   - **Exit 4** = the tool cannot run on this system: it knows no way here to ask the system where its settings folder is. Nothing was written. Relay its one line, and do not try again.

   **No pre-commit hook ships with this preview** (see README); the boundary and lint checks already ran before the write. An instance may carry its own machine-local hook. Where one runs, a refusal at commit is the gate working (fix what it names and commit again), and it is never bypassed. **Such a hook can widen the commit:** its fix pass can write into a linked topic file and stage that file whole. It refuses to write a file that has unstaged changes, and exits non-zero; the hook must stop on that exit. It names the file and what to do. Stage your own changes and commit again; where it asks for a rename, for `git rm --cached`, for a file to be brought back or for the end of a mark by which git was told not to look at a file, where it says that this disk has one file for two names (then stage nothing more, take nothing out and merge nothing by yourself), or where the changes are not yours, relay the message and ask the operator. Its check also refuses a commit that still carries any fixable finding. A hook built to the README's guidance (none ships with this plugin) also refuses a commit made with `git commit -- <paths>` (or `-o`) whenever its own fix wrote anything, since git would commit the write but leave your index without it; it names the files, so stage them, then commit again with them among the paths.
   **Pushing is operator-gated (Tier-2)**: do not push unless the operator says so.

## Reconfirm — you re-derived a claim the KB already holds

Never capture a second claim for something the KB holds: bump the one that exists. Find its id, preview it, confirm as in step 4 (the same `--confirm-personal` rule applies), then run it without `--dry-run`. Do not pass `--quiet`: it hides the fix's `wrote:` lines, which the commit below reads.
```
<PY> <CAP> reconfirm <id> --instance <instance> --dry-run [--v <how-known>] [--src "<origin>"] [--conf <level>]
```
If the preview FAILS, stop and report it: unlike `add`, reconfirm writes before it lints, so running it would rewrite the claim whatever the preview said.

It edits the claim in place, in whichever topic file holds it, and prints `reconfirmed <id> (<kind>) in <file>`. Its fix can also write a linked topic file, printed after `wrote:`. A lesson takes no `--v`; a decision is refused.
- **Exit 0** = written and linted clean. Commit it the way step 5 does. The file it edited is staged whole and may hold another session's uncommitted claim, so first check it with `git -C <repo-root> --literal-pathspecs diff HEAD -- <file>` and `git -C <repo-root> --literal-pathspecs status --porcelain -- <file>`; if a change there is not yours, stop and ask the operator. Then commit exactly those files, each path single-quoted as step 5 says:
  ```
  git -C <repo-root> --literal-pathspecs add -- <file> <every path printed after "wrote:"> && git -C <repo-root> --literal-pathspecs commit -m "kb: reconfirm <id>" -- <file> <every path printed after "wrote:">
  ```
- **Exit 1 with reconfirm's own line, `REFUSED -- NOTHING was written to <file>`** = nothing was written: a file its fix would change has uncommitted changes, or git could not report its state, as in step 5. **Any other exit 1 after the `reconfirmed <id> … in <file>` line** means the claim was rewritten and the fix after it failed on the file named; that includes a `kb-lint: REFUSED …` line, which the fix prints after the claim was rewritten. Fix what is named before you commit. An exit 1 with a traceback and no `reconfirmed` line wrote nothing: report it.
- **Exit 1 with `NOT PERMITTED`** = as in step 5: relay the line whole, never say that the claim was saved unless the line says that it is on the disk, go on as step 5 says where it is (after a reconfirm the index lacks nothing), and do not try another way to write.
- **Exit 2** = nothing was written: a HALT, or a refusal that names its reason. The refusals: an id that no claim in this instance has; a decision; `--v` on a lesson; a weaker method than the recorded one; `ran-tool` or `read-primary-source` without `--verified-in-session`; a recorded stamp with no date, or one in the future; a same-day repeat without `--again`; a value refused as in step 5; an edited brace that would not read back as given; or a brace with no field to anchor a new key after.

## HELP

```
aor-kb-capture — record something you learned this session as an evidence-graded KB claim.

WHAT IT DOES  Writes ONE claim to the instance you name, tagged with how you know it, then lints it.
              It is a RECORDER, not a verifier: by default a captured claim lands QUARANTINED
              (v: unverified or model-inferred) and is served only with --include-quarantined. You can
              record a trusted (T1) grade ONLY if you actually ran the tool / read the source THIS
              session — the --verified-in-session honesty gate.
WHEN TO USE   at session end — whatever routine closes your session — for durable knowledge
              worth reusing. Not for transient task notes.
USAGE         aor-kb-capture <personal|work> <fact|decision|procedure|lesson> "<claim>" [fields…]
              Instance is REQUIRED (no default). Required fields depend on the KIND:
                fact       how-you-know (v:) + confidence + source
                           (source & confidence required for every grade EXCEPT bare 'unverified')
                procedure  how-you-know (v: = last-known-working); source & confidence optional
                decision   status (proposed|accepted) + why    — NO how-you-know, NO confidence
                lesson     seen (count) + confirmed (date)      — NO how-you-know, NO confidence
HOW-YOU-KNOW  (facts & procedures only) — sets the claim's trust tier:
                ran-tool · read-primary-source  T1 verified    you did it this session (needs --verified-in-session)
                author-asserted                 T2 attested    you/a source stated it, not tool-verified
                model-inferred                  T3 quarantined you inferred it; name the inputs in 'source'
                unverified                      T4 quarantined unsure; written 'bare' (no source/confidence)
CONTROL       I show a dry-run of the exact claim + which repo it lands in; you confirm by naming the
              KB back ('yes, personal'); then I write + lint + commit. Pushing is your call (Tier-2).
EXAMPLES      aor-kb-capture work fact "The release API returns at most 100 items per page" ran-tool high "probe run, see notes" --verified-in-session
              aor-kb-capture personal fact "The DNS filter blocks the staging hostname" unverified
              aor-kb-capture work decision "Release branch gates on a green smoke suite" --status accepted --why "2026-07 retro"
              aor-kb-capture personal lesson "Long-running jobs need a heartbeat log" --seen 2 --confirmed <today>
BOUNDARY      'personal' → the personal repo only; 'work' → the work repo only, each as your
              instances.yml names it. Two structural guards: (1) the
              target repo's git remote owner + user.email must match the instance; (2) SEC-002 — the
              FOLDER you're working in is bound to a KB, and a personal save from a work-signalled or
              unassigned folder is refused (work content can't reach personal GitHub). First capture from
              a new folder asks a one-time "work KB / personal KB?" It asks; it never guesses.
```

**Copilot CLI (no button UI):** run the same tool; where `AskUserQuestion` isn't available, ask the
workspace/confirm question in plain text and **wait for the operator's word** before running
`register-workspace --operator-confirm` or adding `--confirm-personal`. The structural HALT is identical
across tools — neither can write without clearing it.
