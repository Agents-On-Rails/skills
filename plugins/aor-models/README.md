# aor-models

Preview `0.x`. For anyone whose Claude Code session starts helpers (sub-agents). A helper runs on a model, and on an effort
(how much it thinks), that nobody chose for its work unless the start names them, and Claude Code tells your agent to leave the
effort out (as of December 2026). This plugin has your agent name both, by the kind of work.

| Skill | What it does |
|---|---|
| `aor-model-choice` | Before the start of a sub-agent, picks its model and effort from a table of seven kinds of work, and names both in the start. |

It is one page of instructions, and it never changes the model of the session itself. The only program in it is a small check that you
can run yourself after installing; your agent never runs it.

## Read this before you install

- **Expect it to cost more than you spend now.** Unless you have changed it, Claude Code runs Opus 5.6 at medium effort (Opus 5.5 on
  Enterprise, Sonnet 5.6 on Microsoft Foundry). Four of the seven rows move an Opus helper to extra-high. At list price that took
  1.3 to 2.1 times as much in our own tests, and 2.5 times as much in a public test of code review. If your session runs on Sonnet
  or Haiku the step is far larger, since every row names Opus or Fable: on code review more than 5 times as much from Sonnet and
  nearly 50 times from Haiku, both at medium. Use your own table (below) if your limit is small.
- **One row adds Fable 5.2 where a miss is costly,** and your agent is told to ask you first. At list price Fable at high cost about
  3 times as much as Opus at extra-high in a public test of mixed tasks. It uses up your plan's limit faster. Depending on your
  plan it can be paid from usage credits.
- **Nothing enforces this.** Your agent can forget it. The line for your `CLAUDE.md` below should help; nobody has measured how much.
- **This does not measure or limit your use.**
- **Your agent is told to leave your sub-agent settings alone:** the model or effort that an agent type sets, and
  `CLAUDE_CODE_SUBAGENT_MODEL` and `CLAUDE_CODE_SUBAGENT_EFFORT`. Only a row of your own table goes before those two.
- **What your agent names is not always what runs.** `CLAUDE_CODE_EFFORT_LEVEL`, `maxEffortLevel` and `availableModels` in your
  settings go before it. And a helper that starts helpers of its own can pass its effort on to them.
- **Each row says what it rests on:** mostly few runs or public tests, and one row is untested. A newer model version is untested too.
  The figures and the sources: [`evidence.md`](skills/aor-model-choice/evidence.md).
- **The version you get may not be the one we tested.** An agent can ask for "opus", not for "Opus 5.6"; Claude Code decides which
  version that is.
- **Where it was tried:** we have used the table on Windows, and tried the skill there once, before the last corrections. On macOS
  and Linux nobody has used it, and an automated test there can show only that it installs. Nobody has tried the skill yet with a
  table or sub-agent settings of their own, or with Fable.
- **Made for Claude Code;** untried on GitHub Copilot CLI.

## Install

Use Claude Code 2.1.354 or later (`claude update`), so that `opus` can mean Opus 5.6. Before 2.1.292 a start cannot name an effort.

```
claude plugin marketplace add Agents-On-Rails/skills
claude plugin install aor-models@aor
```

Then add this line to your `~/.claude/CLAUDE.md`, or to a project's `CLAUDE.md`. The plugin does not do it for you:

```
Before you start a sub-agent, use the skill aor-models:aor-model-choice and follow it for the model and effort.
```

## Your own table

Write the rows you want different into `~/.claude/aor-model-choice.md`. They go before ours, the kinds of work you leave out
keep our row, and an update of the plugin does not touch the file. For example:

```
| Kind of work | model | effort |
|---|---|---|
| Looking for faults in code | opus | high |
| Building and changing code | sonnet | medium |
```

You can add rules in plain words too, such as "never start Fable". If you keep your settings in another folder with
`CLAUDE_CONFIG_DIR`, both this file and the line above belong in that folder.

## Check that it arrived whole

```
python <plugin-root>/smoke-test.py
```

`<plugin-root>` is the folder that Claude Code installed the plugin into, by default
`~/.claude/plugins/cache/aor/aor-models/<version>`. On macOS and Linux write `python3` if that is the name your Python has.

Five checks: one looks at your Python, which has to be 3.9 or later, and four only read the plugin's own files. `GREEN` when all five
hold. Nothing else here needs Python. We have run it on Windows. It does not show that an agent follows the instructions.

## Turn it off or remove it

```
claude plugin disable aor-models@aor
claude plugin uninstall aor-models@aor
```

Take the line out of your `CLAUDE.md` as well. Your own table stays until you delete it.

## Feedback

Did your agent forget to name a model, or was a row wrong for your work? Tell us in an
[issue](https://github.com/Agents-On-Rails/skills/issues), with `aor-models` in the title.

## Not in this preview

- A guard that refuses a start without a model and an effort.
- A report on what your sub-agents use, or a budget.
- Advice on the model of the session itself.

MIT licensed, see `LICENSE`. The data behind two of our tests is credited in [`evidence.md`](skills/aor-model-choice/evidence.md).
