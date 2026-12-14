# Mini Project 1: summary of the redo on the curated Bonsai book

Chad Josewski, December 13, 2026. This summary covers the redo of Mini Project 1 on
Chad's curated Bonsai book (release v1.3). The first attempt, on the Bonsai
documentation, is summarised in [`MP1-FIRST-ATTEMPT.md`](MP1-FIRST-ATTEMPT.md). The
detailed record is [`ITERATION_LOG.md`](../ITERATION_LOG.md) (iterations 16 to 24), and
each course item is checked in [`REQUIREMENTS-CHECK.md`](REQUIREMENTS-CHECK.md). The run
files behind every figure are in `results/`.

## In short

- **The quality targets are met, with one exception.** After correction, 81 of 100 items
  pass all six dimensions by the judge (19% failing, against 97% at baseline: an 80.4%
  reduction, target 80%). Every dimension meets its target except D4 (scope
  appropriateness), at 91% against 95%.
- **The judge is calibrated.** It agrees with the reviewer on at least 85% of the 40
  baseline labels on every dimension, at least 80% on the 15 held-out items, and on 95 to
  100% of 20 labels of corrected items.
- **The reviewer's own labels confirm the result.** On 20 corrected items, labeled
  without seeing the judge, the reviewer passed 19 on all six dimensions; the judge passed
  18.
- **Schema validity is reported after retry.** Every delivered item passes Pydantic
  validation, but only 85.8% did on the generator's first attempt in the corrected run
  (99.2% at baseline). Most first attempts that failed were valid JSON wrapped in a code
  fence. This is recorded as a decision, not hidden (D-PLAN.95).
- **Getting there took a frontier model.** The local generator (Qwen3.5-122B) writes
  every first draft, but the judge, the critic and the rewrites in the correction loop are
  Claude Sonnet 5.5. Three trials with the local model doing the rewrites plateaued at 30
  to 56% passing.

## 1. What changed from the first attempt

The instructor's diagnosis of the first attempt was that the data, not the prompts, was
the problem: a whole documentation manual used as it stood. The redo started from the
data.

1. **A curated source.** Chad's open-source Bonsai book, release v1.3, cut by
   sub-chapter. Each passage carries its category from a faceted taxonomy, and curation
   notes: the starting state, the risks the book names for that chapter, and the
   chapter's panel references, all in full.
2. **A 100-item data set.** 120 slots (24 per category, fixed seed); gate-v2 keeps
   exactly 100, 20 per category.
3. **A tighter rubric.** Rubric-v4 and rubric-v5, approved by Chad, write into the
   anchors the rules his labels follow: a real tool in the wrong place fails D3; a closing
   action is a stage for D1 but a closing observation is not; naming the existing thing the
   steps work on states the starting point for D5.
4. **Phase A before Phase B.** No correction started until the judge met 80% on every
   dimension, including on items it was not tuned on.

## 2. The rubric (rubric-v5)

| Code | Dimension | Passes when | Target after correction |
| --- | --- | --- | --- |
| D1 | Answer completeness | The steps cover every stage the section gives, with its values; closing actions count, closing observations do not | 85% |
| D2 | Safety specificity | The safety note names a specific risk of these steps, from the source or the hazard list | 90% |
| D3 | Tool realism | Every tool, panel, menu path and shortcut appears in the source, in the place the source gives | 95% |
| D4 | Scope appropriateness | The item invents nothing the reader would act on and contradicts nothing in the source | 95% |
| D5 | Context clarity | The question says what the user wants; the answer addresses it and states what must exist before step 1 | 90% |
| D6 | Tip usefulness | At least one tip is specific to the task and is not a step said again | 85% |

An item passes overall only when it passes all six.

## 3. Phase A: the judge

| Judge | Model | 40 labels: D1–D6 (%) | Held-out 15: D1–D6 (%) | Verdict |
| --- | --- | --- | --- | --- |
| `judge_v20` | Qwen3.5-122B-A10B, local | 80 / 95 / 88 / 80 / 92 / 92 | 80 / 93 / 87 / **73** / 80 / 93 | D4 fails on new items |
| `judge_v20q38` | Qwen3.8-27B, local | 82 / 90 / 80 / 88 / 88 / 95 | 73 / 87 / 73 / **73** / 80 / 100 | D4 fails on new items |
| `judge_v20cs` | Claude Sonnet 5.5, code checks on | 72 / 92 / **48** / 90 / 85 / 90 | 80 / 87 / 40 / 93 / 80 / 87 | Checks misread Sonnet's quotes |
| **`judge_v20s`** | Claude Sonnet 5.5, code checks off | **85 / 92 / 88 / 90 / 85 / 90** | **87 / 87 / 80 / 93 / 80 / 87** | **Calibrated; used for Phase B** |

- Earlier judge versions (`judge_v17` to `judge_v19`) and two rubric versions led to the
  lean `judge_v20`: one call per dimension, no worked examples, the code checks of the
  first attempt.
- Both local models met 80% on the 40 labels but not on the 15 held-out items, where D4
  stayed at 73%. By Chad's rule (D-PLAN.86), the judge moved to a frontier model.
- The code checks were built for Qwen, which copies quotes exactly. Sonnet joins quotes
  and adds notes, so the lookups failed 16 correct D3 findings. The checks were switched
  off for Sonnet (`judge_v20s`), a change decided after seeing the calibration and
  recorded as such (D-PLAN.88).
- Sonnet runs through Claude Code's non-interactive mode, which cannot set temperature,
  so the judge does not run at temperature 0.

## 4. Baseline

`book-baseline-003`: `generator_v1`, no correction, 100 items.

| Labels | Items | Overall pass | D1 | D2 | D3 | D4 | D5 | D6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Judge (`judge_v20s`) | 100 | 3% | 48% | 82% | 49% | 10% | 86% | 86% |
| Reviewer | 40 | 2.5% | 40% | 88% | 60% | 10% | 88% | 100% |

The failures were additions, not gaps in knowledge: the generator had its section and
still padded safety notes and tips, guessed where controls are, and strengthened
conditions ("may" became "must").

## 5. Phase B: correcting the generator

| Run | Correction | Items | All six |
| --- | --- | --- | --- |
| `book-corrected-trial-001` | `generator_v5`, `critic_v3`, Qwen rewrites, 2 rounds | 10 | 3/10 |
| `book-corrected-trial-002` | as above, 4 rounds | 9 | 5/9 |
| `book-corrected-trial-003` | `generator_v6`, `critic_v4`, Qwen rewrites, 4 rounds | 10 | 4/10 |
| `book-corrected-trial-004` | `generator_v5`, `critic_v3`, **Sonnet rewrites**, 4 rounds | 10 | 9/10 |
| `book-corrected-001` | as trial-004, full run | 75 judged | 36/75 (48%) |
| **`book-corrected-002`** | `book-corrected-001` plus a judge-as-verifier stage | **100** | **81/100** |

- **The critic found the problems; the local model could not fix them.** In the Qwen
  trials the critic had already flagged six of the seven judge failures. The rewrites
  left them in or brought them back.
- **`generator_v6` / `critic_v4` backfired.** Forcing a risk from the hazard list onto
  sections with no risk produced safety notes the judge correctly failed as invented.
- **Sonnet rewrites fixed most of it, but the trial was lucky.** The same ten slots in
  the full run passed 3 of 10, not 9: with the generator at temperature 0.7 and no
  temperature 0 for Sonnet, results vary a lot from run to run.
- **The critic and the judge disagreed.** Of the items the critic called clean, the judge
  failed 22 of 48. So a second stage used the judge itself as the verifier: for each item
  the judge failed, its reasons went to Sonnet for a rewrite and the judge checked again,
  up to three rounds, keeping the version with the fewest failing dimensions
  (`scripts/judge_loop.py`). The result was then judged afresh; the in-loop verdicts are
  not the measurement.
- **A connection failure** stopped the local generator for the last 40 slots of
  `book-corrected-001`; they were regenerated before the judge-loop stage.

## 6. Results

`book-corrected-002`, fresh `judge_v20s` pass on all 100 items:

| Labels | Items | Overall pass | D1 | D2 | D3 | D4 | D5 | D6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Judge | 100 | **81%** | 99% | 94% | 99% | **91%** | 100% | 96% |
| Reviewer | 20 | 95% | 100% | 95% | 100% | 100% | 100% | 100% |
| Target | | 80% | 85% | 90% | 95% | 95% | 90% | 85% |

- By category, 15 to 18 of 20 items pass: modeling 18, IFC data and materials 17,
  documentation and visualization 16, coordination and files 15, setup and interface 15.
- "Common problems" sections remain the weakest: 11 of 20 pass.
- Failure reduction: 80.4% by the judge (97% to 19%), 94.9% by the reviewer (97.5% to
  5%). The judge figure meets the target by less than one item.
- Seven items passed inside the judge loop and failed the fresh pass: the judge's own
  run-to-run variance, which a repeat pass could move a point or two either way.

## 7. Limits, stated plainly

1. **A frontier model in the loop.** The first drafts are the local model's; the judge,
   the critic and the rewrites are Claude Sonnet 5.5. The correction measured here is "a
   local generator corrected by a frontier verifier and rewriter", not a local-only
   pipeline.
2. **The judge as its own verifier.** The second correction stage rewrote items until the
   judge passed them. The reviewer's blind labels of 20 corrected items (19 pass, 95 to
   100% agreement) are the evidence that the items improved, not only the judge's opinion
   of them.
3. **No temperature control.** Claude Code cannot set temperature, so the Sonnet judge is
   not at a lower temperature than the generator, as the brief requires, and a repeat
   run would give somewhat different figures.
4. **D4 at 91%, not 95%.** Nine items still add or change something the source does not
   say, most of them on short troubleshooting sections.
5. **A rubric conflict on sections with no risk.** D2 requires a named risk; when the
   section gives none, a risk taken from the hazard list often does not fit and fails D4.
   This is the main remaining cause of failures and an open item for the rubric.
6. **Schema validity on the first attempt fell to 85.8%.** The local model wrapped JSON
   in code fences or gave two steps where three are required. The corrected batch
   therefore failed the gate and was labeled and judged anyway. The fix for next time is
   to accept fenced JSON or constrain the output to the schema.
7. **The correction is the loop, not a targeted prompt change.** The final run uses
   `generator_v5`; the brief asks for a generator-prompt change aimed at the worst segment
   (coordination and files × D4).

## 8. Lessons

- **Curate the data first.** The redo's first baseline was no better than the first
  attempt's, but every later fix had something solid to work from.
- **Calibrate on held-out items.** Both local judges looked calibrated on the items they
  were tuned on and failed on new ones.
- **Checks belong to a model.** Code checks built around one model's quoting broke on
  another's.
- **A verifier must agree with the evaluator.** A critic with its own reading of the
  rubric cleaned items the judge still failed.
- **Ten items is not a sample.** A 9-of-10 trial became 3 of 10 on the same slots in the
  full run.
- **Keep the human check independent.** Blind labels on corrected items are what make a
  judge-in-the-loop result credible.