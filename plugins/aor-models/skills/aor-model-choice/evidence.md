# What each row rests on

As of 31 December 2026, for Opus 5.6, Fable 5.2, Sonnet 5.6 and Haiku 5.5. A newer version of a model is untested here.

**How a row is chosen.** The yardstick is Opus 5.6 at `xhigh`. A cheaper setting takes a row only when a loss of more than
10 points against that is ruled out. So "`xhigh`" often means "nothing has shown that less is enough", and not "less was
shown to be worse". Where a loss is "ruled out", that is at one-sided 95% certainty. **For the public tests that is a rough estimate
of ours:** they print no margins, so we took the tasks as the unit and assumed that scores differ between tasks by 0.4
(standard deviation).

**1. Looking for faults in code: Opus, `xhigh`.** Our test of 29 and 30 December 2026: 94 changes from 34 public projects,
with 110 severe faults listed beforehand, each change read once by each setting. The judge, Fable 5.2 at `high`, did not know the
setting; Opus 5.6 at `high` judged a quarter again. A fault counts when it is named in the file where the list has it.

| Setting | Severe faults named | Findings that are not real, on 32 of the changes | List price for each change |
|---|---:|---:|---:|
| Opus 5.6, `xhigh` | 84 of 110 (76.4%) | 5.8% | $1.34 |
| Opus 5.6, `high` | 76 of 110 (69.1%) | 4.2% | $0.92 |
| Haiku 5.5, `medium` | 48 of 110 (43.6%) | 47.7% | $0.03 |

`high` found 7.3 points fewer, and the loss may be as large as 12.4, so it did not pass. The models may have seen these
public changes in training.

Two public tests, at `medium`, `high` and `xhigh`, do not agree. Both come from firms that sell code review.
In Greptile's Validation Bench, the benchmark that our changes come from,
Opus 5.6 with Claude Code's `/code-review` caught 72.7, 77.2 and 82.5% of the severe bugs, at $0.93, $1.23 and $2.29 a review (Sonnet 5.6 at `medium`: $0.43). By
our estimate the step from `high` to `xhigh` lies within the margin there, and the command's own review level rose together with
the effort. CodeRabbit saw no gain: 73.8, 75.5 and 74.3% of the known issues, and 80.7, 85.1 and 78.1% of the
critical ones. An older and smaller test of ours, 18 faults in one program with three runs for each setting, had Sonnet 5.6 at
`high` in front (74% against 50% for Opus at `xhigh`), but the difference was not large enough to count as shown; on two of four
versions of our list of faults it was.

**2. Checking claims against their sources: Opus, `xhigh`.** Our test on one text with 14 wrong statements among 41, three runs
for each setting: `xhigh` found 95%, `high` 88%, `medium` 81%. No difference is shown. `xhigh` also raised more false alarms (5.3
in a run against 2.3). A second test, with 38 planted errors, ended before `high` was run: `xhigh` had found 37 of them and Haiku
5.5 between 31 and 38, by how strictly one counts, so it was too easy to tell settings apart.

**3. A second reader where a miss is costly: Fable, `high`.** One run each on one small fix, beside Opus 5.6 at `high`: of 13 findings
Opus had 9, Fable 6, and they shared 2. So a second reader may see other things. A second run of the same model might have done so too,
and it does not show which of them is better. We sorted the findings knowing whose they were. Fable took 12 minutes against 3 and
wrote three times as much. In a public index of mixed tasks, by Artificial Analysis, Fable at `high` cost $11.00 a task at list
price and Opus at `xhigh` $3.48.

**4. Critical reading of a text: Opus, `xhigh`.** Our test on one draft with 94 points, three runs for each setting: `xhigh` found 65%,
`high` 55%, Sonnet 5.6 at `high` 45%, `medium` 42%. `xhigh` is shown to be better than the others, on this one draft.

**5. Research on the web: Opus, `medium`.** WANDR, 500 tasks, in the system card for Opus 5.6 and Sonnet 5.6 from Anthropic, who
make the models: `medium` 70.4%, `xhigh` 74.3%. A loss of more than about 8 points is ruled out. The test used a frozen copy of the
web, a model as judge, and it rewards collecting much, not judging sources well.

**6. Building and changing code: Opus, `medium`.** The 132 tasks of FrontierCode 2.0, run by two firms: Cognition has `medium` 1.6
points under `xhigh`, and Artificial Analysis, with its own set-up, 0.3. Losses of more than 9.7 and 8.4 points are ruled out.
The first only just keeps our line of 10: with 0.42 in place of the assumed 0.4 it would be 10.1. In
Artificial Analysis's tests of scientific work and of hard terminal tasks, `medium` lost 10.9 and 2.5 points against `xhigh`, hence
`xhigh` there.

**7. Text for people, planning, test design: Opus, `xhigh`.** Untested by us. In one public test of office documents,
by Artificial Analysis, `high` lost nothing on the points that can be checked (57.4% at both levels), but the work as a whole was
rated a little lower. For planning, test design and other texts nothing we know of rules out a loss of 10 points for a cheaper
setting, so this row is a careful default.

**The rules beside the table** are judgement and not results. "One level up when much is open" is our reading of published tests.
"Never `low`" rests on Anthropic's figures for Opus 5.5, an older version; for Opus 5.6, in the test behind row 5, `low` came within half
a point of `medium`. "`max` only when the user asks" is about cost.

## Credits

- The changes and the listed faults in row 1 come from [Validation Bench](https://github.com/greptileai/validation-bench) by
  Greptile, data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We used a selection of them, with our own
  readers and judge, so our figures are not the benchmark's results.
- The second test in row 2 was built from [SciCiteVal](https://huggingface.co/datasets/birdie0111/SciCiteVal), under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with errors that we planted.
