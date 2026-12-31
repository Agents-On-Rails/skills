---
name: aor-model-choice
description: Choose the model and the effort of a sub-agent before you start it, from a table of seven kinds of work. Use BEFORE every start of a sub-agent, helper, teammate or workflow agent in Claude Code, whether for a review, a check of claims, web research, building, writing or planning, and when the user asks which model or effort a helper should run on. Both are then named in the start, so that no helper runs on a setting nobody chose. It never changes the model or effort of the session itself.
license: MIT
compatibility: "Made for Claude Code; untried on GitHub Copilot CLI. Instructions only; the one program in the plugin is a check for the user."
---

# Name the model and effort of each sub-agent

A sub-agent whose start names no model and no effort runs on settings that nobody chose for its work. Claude Code tells
you to leave the effort out unless the user, a `CLAUDE.md` or a skill asks for it (as of December 2026). **This skill asks
for it, at every start that fits a row below.** It also asks for the model in the table where that one costs more than the
session's own.

## At each start

1. **Once in a session, before the first start,** look for what the user has already chosen:
   - **Their own table:** `aor-model-choice.md` in their settings folder, which is `~/.claude` unless `CLAUDE_CONFIG_DIR`
     names another. Its rows go before the same rows here, and whatever else it says goes before the rules here. If it is
     not there, go on; do not create it or ask about it. If you are not allowed to read it, tell the user in one line.
   - **Their default for sub-agents:** the environment variables `CLAUDE_CODE_SUBAGENT_MODEL` and
     `CLAUDE_CODE_SUBAGENT_EFFORT`.
2. **Leave a choice that somebody made alone,** since your call would override it. If the agent type or the user's default
   sets a model, leave out both `model` and `effort`: the table's effort is meant for the table's model. If it sets only an
   effort, leave out the effort. A row of the user's own table is taken as written and goes before their default, but
   not before the agent type.
   - Built in, `web-fetch` and `claude-code-guide` run on Haiku and `statusline-setup` on Sonnet: leave out both. The other
     built-in types follow the session, so nobody has chosen for them.
   - For a type from the user, the project or a plugin, look once at `model` and `effort` at the top of its file, in an
     `agents` folder. `inherit` also sets a model. If you cannot find the file, leave out both.
3. **Find the kind of work** in the table. If two rows fit, take the one with the higher effort. A second reader
   where a miss is costly goes by row 3.
4. **Name both `model` and `effort`** in the `Agent` call. In a workflow script, name them in each `agent()` call.

## The table

| | Kind of work | `model` | `effort` | How far to trust it |
|---|---|---|---|---|
| 1 | Looking for faults in code | `opus` | `xhigh` | our test on 94 changes: `high` found fewer severe faults |
| 2 | Checking claims against their sources | `opus` | `xhigh` | one small test, no difference shown |
| 3 | A second reader beside the first, only where a miss is costly | `fable` | `high` | one run each |
| 4 | Critical reading of a text | `opus` | `xhigh` | one test on one draft: it found the most |
| 5 | Research on the web: finding and collecting | `opus` | `medium` | one public test, by the models' maker |
| 6 | Building and changing code | `opus` | `medium`; `high` when much is open; `xhigh` for hard scientific or terminal work | public tests by two firms, on the same 132 tasks |
| 7 | Text for people, planning, test design | `opus` | `xhigh` | **untested:** a careful default, not a result |

The rows were made in December 2026 with Opus 5.6 and Fable 5.2. A call names a model by its short name, such as `opus`, and
not by its version; Claude Code decides which version that is. If you know that it is another one, use the row all the same,
and tell the user once that it was not tested on that version.

## Rules

- **What goes first:** what the user says in this conversation, then their `CLAUDE.md`, then their own table, then this one.
- **Row 3 adds a reader and never replaces one.** Use it only where a miss would be expensive or hard to undo, and **ask the
  user first, and name the price:** in a public test Fable at `high` cost about 3 times as much as Opus at `xhigh`, and
  on some plans it is paid from usage credits. If nobody can answer, as in an unattended run, leave it out and say so.
- **One level up in row 5** when the question leaves much open or its sources have to be weighed: `medium` becomes `high`.
  Row 6 has that step in the table. No other row moves.
- **Never `low`** on Opus for reviews or research. **`max` only** when the user asks for it.
- **No row fits,** as with a plain search for files: leave both out, as you would without this skill.
- **A fork** runs on its parent's model and effort. There is nothing to name.
- **The model is refused or not available:** start again without `model`, keep `effort`, and tell the user. In row 3 start
  nothing instead, since a second reader on the same model is not what that row is for.
- **Say what you asked for, not what it ran on.** The user's settings can replace a model or limit an effort without a word
  to you.
- **Leave the session itself alone:** its model, its effort, the user's settings, and their table unless they ask.

If the user asks why a row says what it says, read `evidence.md` beside this file. You do not need it for a start.
