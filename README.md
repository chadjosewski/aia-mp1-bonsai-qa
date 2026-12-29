# Bonsai help Q&A: synthetic data and evaluation

An evaluation pipeline for an AI help assistant. It generates help questions and answers for
[Bonsai](https://bonsaibim.org/), the BIM add-on for Blender, checks them, has a human
and an LLM judge label them on six quality dimensions, and then corrects the generation
prompt and measures the improvement.

Each item is written from one section of a reference source, for the software setup
that source describes. That section, with the rest of its page as context, is the only
evidence the generator, the judge and the human reviewer use.

## At a glance

| | |
| --- | --- |
| **Problem** | Show, before launch, whether an AI help assistant's answers are complete, safe and grounded in its documentation, when no real user questions exist yet |
| **Status** | Complete (December 13, 2026). An evaluation pipeline, not a deployed assistant |
| **Data** | 100 help items, 20 in each of five categories, each written from one section of a curated technical book (523 sections) |
| **Models** | Qwen3.5-122B-A10B (local, llama-server) writes first drafts; Claude Sonnet 5.5 is the judge, critic and rewriter; any OpenAI-compatible endpoint works |
| **Evaluation** | Six-dimension rubric; human labels on 40 baseline items (15 held out) and 20 corrected items; the judge must agree with the human on 80% of items on every dimension, held-out items included, before its scores count |
| **Result** | Items passing all six dimensions: 3% before correction, 81% after (judge); 95% of 20 corrected items by blind human labels. One target missed: 91% against 95% on the invention check |
| **More** | Project page with charts: <https://aia-portfolio.cjosewski.workers.dev/projects/bonsai> · write-up: <https://aia-portfolio.cjosewski.workers.dev/posts/synthetic-data-llm-judges> |

## Status

Done on 2026-12-13, redone on Chad's curated Bonsai book (release v1.3) after a review of the
first attempt traced its problems to the uncurated source. The judge is calibrated, and after correction
81 of 100 items pass all six dimensions (an 80.4% reduction in failures). One
per-dimension target is not met: D4 at 91% against 95%.
[`docs/MP1-SUMMARY.md`](docs/MP1-SUMMARY.md) summarises the redo: the process, what
worked, what did not, the results and their limits.
[`docs/REQUIREMENTS-CHECK.md`](docs/REQUIREMENTS-CHECK.md) checks each acceptance
criterion, with evidence. [`docs/DATASET-CARD.md`](docs/DATASET-CARD.md) describes the data set on one page, with content hashes in `results/manifest.json`. The first attempt, on the Bonsai documentation,
is in [`docs/MP1-FIRST-ATTEMPT.md`](docs/MP1-FIRST-ATTEMPT.md); the rest of this README
still describes the pipeline as built for it, and the commands are the same.

| Step | What it does | State |
| --- | --- | --- |
| 1 | Generate items from one prompt, set by category and section | `book-baseline-003` and `book-corrected-002`: 120 slots each. Schema-valid on the first attempt: 99.2% and 85.8%; 100% after retry |
| 2 | First-pass gate | gate-v2 keeps exactly 100 items, 20 per category |
| 3 | Human labels | 40 baseline items (15 of them held out) and 20 corrected items, under rubric-v5 |
| 4 | LLM judge on every item | `judge_v20s` (Claude Sonnet 5.5) on all 100 items of both runs |
| 5 | Metrics, traces and charts | `results/book-comparison.json`, `visualizations/` |
| 6 | Judge calibration, then generator correction | Phase A met before Phase B; correction by a check-and-rewrite loop and a judge-as-verifier stage |

## Results

From `mp1 analyze --baseline book-baseline-003 --corrected book-corrected-002 --judge
judge_v20s` and the label files. An item passes overall only when it passes all six
dimensions.

| Run | Labels | Items | Overall pass | D1 | D2 | D3 | D4 | D5 | D6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `book-baseline-003` | Judge | 100 | 3% | 48% | 82% | 49% | 10% | 86% | 86% |
| `book-baseline-003` | Reviewer | 40 | 2.5% | 40% | 88% | 60% | 10% | 88% | 100% |
| `book-corrected-002` | Judge | 100 | **81%** | 99% | 94% | 99% | **91%** | 100% | 96% |
| `book-corrected-002` | Reviewer | 20 | 95% | 100% | 95% | 100% | 100% | 100% | 100% |
| Brief's target (corrected) | | | 80% | 85% | 90% | 95% | 95% | 90% | 85% |

**Failure reduction:** 80.4% by the judge (target 80%), 94.9% by the reviewer.

**Judge agreement with the reviewer** (`judge_v20s`): 85 / 92 / 88 / 90 / 85 / 90% on the
40 baseline labels, 87 / 87 / 80 / 93 / 80 / 87% on the 15 of them held out, and 100 / 95
/ 100 / 100 / 100 / 100% on the 20 corrected items.

**How the result was reached,** stated plainly: the first drafts are the local model's
(Qwen3.5-122B-A10B); the judge, the critic and the rewrites are Claude Sonnet 5.5, which
cannot run at temperature 0; and a second correction stage used the judge as its own
verifier, which is why the reviewer's blind labels of corrected items matter. The details
are in [`docs/MP1-SUMMARY.md`](docs/MP1-SUMMARY.md).

### How the result was reached: the iteration log in charts

Every change, with the exact diff, the runs it was measured on and its figures before
and after, is in [`ITERATION_LOG.md`](ITERATION_LOG.md) (summary table and iterations 16
to 24) and in `results/iteration_log.jsonl`. The two charts below are drawn from that log
by `tools/iteration_charts.py`.

**Phase B: the overall failure rate after each change.** Trials on 9 to 10 items are
grey; full runs are blue. The target line is 19.4%, an 80% reduction from the 97% baseline.

![Phase B: overall failure rate after each change](visualizations/iteration_phase_b_failure.png)

**Phase A: the lowest human/judge agreement of each judge version,** on the labels it was
tuned on and on the 15 held-out labels. Both local judges reach 80% on the labels and
fall to 73% on held-out items; `judge_v20s` (Claude Sonnet 5.5) holds 80% or more on both.

![Phase A: lowest agreement of each judge version](visualizations/iteration_phase_a_agreement.png)

### The evaluation in charts

Drawn by `mp1 analyze --baseline book-baseline-003 --corrected book-corrected-002 --judge
judge_v20s`.

**Before and after, per dimension,** for the judge (100 items) and the reviewer:

![Before and after per dimension](visualizations/before_after_by_dimension.png)

**The judge's pass rate per dimension against the brief's targets:**

![Pass rate by dimension](visualizations/pass_rate_by_dimension.png)

**Segment heatmap:** the judge's pass rate for each run and category on each dimension.

![Segment heatmap](visualizations/segment_heatmap.png)

**Human/judge agreement per dimension, for each judge version:**

![Human and judge agreement](visualizations/human_llm_agreement.png)

**Category distribution against the benchmark's even split:**

![Category distribution](visualizations/category_distribution.png)

The first attempt's results are in [`docs/MP1-FIRST-ATTEMPT.md`](docs/MP1-FIRST-ATTEMPT.md)
and `results/baseline-001`, `corrected-001`, `corrected-002`; its charts are in
`visualizations/first-attempt/`.
## Reproduce the redo (curated Bonsai book)

The figures in Results come from these commands. They need, besides `uv sync`:
- a checkout of [chadjosewski/bonsai-book](https://github.com/chadjosewski/bonsai-book) (tag
  `v1.3` is commit `7d3c832`; curation reads that commit, whatever is checked out);
- a local OpenAI-compatible server for the generator: llama-server with
  Qwen3.5-122B-A10B Q4_K_M, thinking off (`--jinja --reasoning off`), on port 18081;
- [Claude Code](https://code.claude.com) for the judge, the critic and the rewrites,
  signed in with a Claude subscription or given an API key (see the shim below).

```bash
cp config.claude.example.toml config.claude.toml

# 0. Curate the book (already done: curation/bonsai-book-v1.3/ is in the repository).
#    Re-running it rebuilds the same sections.jsonl byte for byte.
uv run mp1 curate --book ../bonsai-book --source bonsai-book@v1.3

# The judge's endpoint: a local OpenAI-compatible server that answers with `claude -p`.
# --billing api reads an Anthropic API key from ~/.config/mp1/anthropic_api_key
# (never from this repository); without it the Claude Code login is used.
uv run python scripts/claude_cli_shim.py --model sonnet --port 18090 --billing api

# 1-2. Baseline: 120 slots, gate-v2 keeps 100 (20 per category).
uv run mp1 generate --config config.claude.toml --run-id book-baseline-003 --prompt prompts/generator_v1.md
uv run mp1 gate --config config.claude.toml --run-id book-baseline-003

# 3. Human labels (40 baseline items: 25 for tuning, 15 held out).
uv run mp1 label --config config.claude.toml --run-id book-baseline-003 --per-category 8

# 4. The calibrated judge on every item, with the agreement in its summary.
uv run mp1 judge --config config.claude.toml --run-id book-baseline-003 --prompt prompts/judge_v20s.toml

# 6B. Correction, stage 1: Qwen first drafts, critic_v3 checks, Sonnet rewrites, 4 rounds.
uv run mp1 generate --config config.claude.toml --run-id book-corrected-001 \
  --prompt prompts/generator_v5.md --critic prompts/critic_v3.toml --rounds 4 --rewriter critic

# 6B. Correction, stage 2: the judge as verifier on the items it fails, up to 3 rounds.
uv run python scripts/judge_loop.py --config config.claude.toml \
  --from-run book-corrected-001 --to-run book-corrected-002 --rounds 3

# 2-4 again on the corrected run. Its gate fails on first-attempt schema validity
# (85.8%), so labeling needs --allow-failed-gate; see docs/REQUIREMENTS-CHECK.md.
uv run mp1 gate --config config.claude.toml --run-id book-corrected-002
uv run mp1 judge --config config.claude.toml --run-id book-corrected-002 --prompt prompts/judge_v20s.toml
uv run mp1 label --config config.claude.toml --run-id book-corrected-002 --per-category 4 --allow-failed-gate

# 5. Metrics, the check of every target, and the charts.
uv run mp1 analyze --config config.claude.toml --baseline book-baseline-003 \
  --corrected book-corrected-002 --judge judge_v20s
```

A fresh run will not reproduce the figures exactly: the generator runs at temperature
0.7, and Claude Code cannot set the judge's temperature, so the judge's verdicts vary
from run to run (seven items passed inside the judge loop and failed the fresh pass).
The runs behind the Results are exported in `results/`.
## Limits found, for retrieval work

Curating the source fixed most of what limited the first attempt (its limits are in
[`docs/MP1-FIRST-ATTEMPT.md`](docs/MP1-FIRST-ATTEMPT.md)). What the redo still runs into
are the first requirements for the retrieval work:

1. **Sections that say little.** Troubleshooting ("Common problems") sections pass least
   often (12 of 21 after correction, D4 71%): they give a cause and a fix, and little a
   safety note or a tip can come from.
2. **A rubric that asks for what the source does not have.** D2 requires a named risk;
   when the section gives none, a risk from the hazard list often does not fit, and D4
   fails it. Retrieval from the rest of the book, where the chapter's risks are written,
   is the natural fix.
3. **Local models at the edge of the task.** Both local judges held 80% agreement on the
   items they were tuned on and dropped to 73% on D4 for new items, and the local
   generator could not fix the problems the critic named. The final result needed a
   frontier model as judge, critic and rewriter.
4. **No temperature control on the judge.** Claude Code cannot set it, so the judge's
   verdicts vary between runs: 7 of 100 items passed inside the judge loop and failed
   the fresh pass.

## What is in this repository

| Path | Contents |
| --- | --- |
| `docs/MP1-SUMMARY.md` | The redo: process, results, limits and lessons |
| `docs/REQUIREMENTS-CHECK.md` | The acceptance criteria, item by item, with evidence |
| `docs/DATASET-CARD.md` | The data set on one page: source, what was dropped, labels, slices, gaps |
| `docs/MP1-FIRST-ATTEMPT.md` | The first attempt, on the Bonsai documentation |
| `docs/TAXONOMY.md` | The faceted taxonomy the book's sections are labeled from |
| `curation/bonsai-book-v1.3/` | The curated book: passages, the section pack the runs use, overrides, a review sheet and the licence notice |
| `results/book-baseline-003/`, `results/book-corrected-001/`, `results/book-corrected-002/` | The redo's runs: items, gate decisions, every human and judge label with its reasons, per-item traces, the loop's and the judge loop's records, the metrics |
| `results/book-comparison.json` | The redo's baseline against its post-correction run, threshold by threshold |
| `results/manifest.json` | A SHA-256 for every file a reported figure rests on |
| `results/baseline-001/`, `pilot-gen-v3/`, `corrected-001/`, `corrected-002/`, `analysis/comparison.json` | The first attempt's runs and comparison |
| `visualizations/` | The five charts for the redo; the first attempt's are in `visualizations/first-attempt/` |
| `ITERATION_LOG.md` | Every change to a prompt, a check or the rubric (iterations 1 to 15: the first attempt; 16 to 24: the redo), with a summary table of what changed in each iteration and what it did |
| `results/iteration_log.jsonl` | The redo's iterations as data: what was changed (files and recorded hashes), the runs, the metrics before and after, the decision; written by `tools/iteration_log.py` from the run files |

`results/` is copied from `runs/` (which Git ignores) by `tools/export_results.py`,
which leaves out the raw judge logs and checks that no local address or machine name is
copied; `tools/make_manifest.py` then writes the hashes. Runs store prompt versions and
hashes, not prompt text; the source text is in `curation/` (the book, CC BY-SA 4.0) and
`data/docs/` (the documentation, GPL-3.0-or-later).

## Reference sources

| Source | Used by | Setup its items are written for | Sections |
| --- | --- | --- | --- |
| *Bonsai BIM for Blender*, Chad's open-source book, tag `v1.3` (commit `7d3c832`), curated | The redo | Blender 5.2 with Bonsai 0.9.0post1, IFC4 | 523 curated, 280 task-like |
| Bonsai documentation, IfcOpenShell tag `bonsai-0.9.0post1`, 25 pages | The first attempt | Blender 5.2 with Bonsai 0.9.0-post1, IFC4 | 86 task-like |
| Construye Mejor "Blender & Bonsai" manual, English translation, chapters 7 to 12 | The first attempt (second source) | Blender 5.0, IFC4 | 25 task-like |

The book's curated pack is in the repository. The documentation pages and their pack are
in `data/docs/` and `data/sections.jsonl`. The manual is a purchased book: its text and
pack stay local.

## Pipeline reference

The rest of this README describes each command. Its examples are the first attempt's
(`baseline-001`, `judge_v15`, the documentation packs); the redo uses the same
commands with `--config config.claude.toml` and the runs and prompts shown in
"Reproduce the redo". What the redo added: `mp1 curate` (the book), gate-v2
(`config/gate_v2.toml`: exactly 20 per category), rubric-v5, judge prompts with a
`code_checks` switch, `mp1 generate --rewriter critic`, `scripts/claude_cli_shim.py`
and `scripts/judge_loop.py`.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.

```bash
uv sync
cp config.example.toml config.toml   # then set the endpoints and model names
uv run pytest                        # offline; no model needed
```

Any OpenAI-compatible endpoint works (llama-server, Ollama, LM Studio or a hosted API).

## Section packs

```bash
# data/docs already holds the pages at the pinned tag. To fetch them again:
git clone --depth 1 --branch bonsai-0.9.0post1 --filter=blob:none --sparse \
    https://github.com/IfcOpenShell/IfcOpenShell.git ifcopenshell-docs
git -C ifcopenshell-docs sparse-checkout set src/bonsai/docs
mkdir -p data/docs && cp -r ifcopenshell-docs/src/bonsai/docs/. data/docs/

# Cut the docs pages under data/docs into sections and pick the task-like ones.
uv run mp1 sections --list

# Optional second source: cut the manual PDF by its heading sizes.
uv sync --extra pdf
uv run mp1 manual-sections --pdf path/to/manual.pdf --list
```

A section is task-like when a how-to question can be written from it alone: a numbered
procedure of at least 40 words, or a list or instruction-heavy passage of at least 80
words, and no more than 900 words either way. Each section also carries up to 600
words of context: the nearest other sections of the same page, whole sections only.
`config.toml` lists the packs a run draws on (`run.sections_paths`).

## Step 1: generate

```bash
# A five-item trial, one per category, then the full run (16 slots per category).
uv run mp1 generate --run-id trial-001 --prompt prompts/generator_v1.md --limit 5
uv run mp1 generate --run-id baseline-001 --prompt prompts/generator_v1.md
```

A run writes to `runs/<run-id>/`:

| File | Contents |
| --- | --- |
| `run.json` | Prompt version and hash, model, temperature, seed and the digest of the section packs |
| `plan.json` | The slot plan: category, section and source for every slot |
| `generation.jsonl` | One record per slot: every attempt's raw response, validation errors, timing |
| `items.jsonl` | The valid items with their category, section, source and prompt version |
| `generation_summary.json` | First-attempt validity, retry recovery and failures |

The slot plan depends only on the seed and the section packs, so a baseline run and a
corrected run use the same sections. A run can be stopped and started again, and
extended with `--per-category`: a longer plan starts with the shorter one. A run id
cannot be reused with a different prompt, model, temperature or section pack.
`--category`, `--source` and `--limit` choose which planned slots a call works on.

## Step 2: gate

```bash
uv run mp1 gate --run-id baseline-001    # exit code 1 when the gate fails
```

An item is dropped when it fails any per-item check. The pre-checks are cheap rules
that screen out obviously bad items; they are not the six-dimension evaluation.

| Check | Dimension | An item is dropped when |
| --- | --- | --- |
| `schema` | | a field is missing or empty, or there are fewer than 3 steps, no tool or no tip |
| `d1_answer_length` | D1 | the answer has fewer than 40 words |
| `d1_step_detail` | D1 | a step has fewer than 3 words |
| `d2_safety_length` | D2 | `safety_info` is shorter than 80 characters |
| `d2_generic_safety` | D2 | fewer than 5 content words are left once stock warnings ("be careful", "stay safe") are cut out |
| `d3_out_of_scope_tools` | D3 | `tools_required` names other software or scripting that the source does not mention |
| `d3_hotkeys_in_evidence` | D3 | the item names a keyboard shortcut that the source does not give |
| `d4_hedging` | D4 | the item hedges about the software ("in some versions", "may be called") |
| `d5_question_form` | D5 | the question has no question mark or fewer than 6 words |
| `d5_addresses_problem` | D5 | the answer and steps share fewer than 2 content words with the question and the problem |
| `d6_specific_tip` | D6 | no tip is 40 characters or longer with 5 content words left once stock advice is cut out |
| `d6_tip_not_step` | D6 | every such tip repeats one of the steps |

Then, across the batch:

- **Duplicates.** A question that shares 80% or more of its words with an earlier one
  is dropped, and the count is reported.
- **Balance.** Each of the five categories must be at least 18% of the generated set
  (the 20% target with a small tolerance) and of the kept set. If the kept set is out
  of balance, items are taken from the largest category, latest slot first, until the
  smallest category holds its share.
- **Size.** At least 50 items must be kept. This is the project's own floor.

The gate passes when at least 95% of slots gave a schema-valid item on the first
attempt, the distribution holds and the floor is met. It writes:

| File | Contents |
| --- | --- |
| `gate.jsonl` | One record per slot: every check's result, and why the item was dropped if it was |
| `retained.jsonl` | The items that go on to labeling |
| `gate_report.json` | Validity, pass rates, drops per check and per dimension, duplicates, category shares, and what each category still needs when the gate fails |

Thresholds and block-lists are in `config/gate.toml`. The report records that file's
SHA-256, so two runs can be shown to have passed the same gate. When a category is
short, extend the run and gate it again:

```bash
uv run mp1 generate --run-id baseline-001 --prompt prompts/generator_v1.md --per-category 20
uv run mp1 gate --run-id baseline-001
```

## Step 3: human labels

```bash
uv run mp1 label --run-id baseline-001             # label, or carry on where you stopped
uv run mp1 label --run-id baseline-001 --status    # progress so far
uv run mp1 label --run-id baseline-001 --redo baseline-001-017   # label one item again
```

The reviewer labels a fixed sample of the items that cleared the gate: five from each
category, 25 in all (the brief asks for at least 20). The sample is drawn by a hash of
the seed and the trace id, so it does not depend on the reviewer, and stopping early
leaves the categories even.

For each item the tool shows the item, the section it was written from and the page
context around that section. The context is part of the source for five of the six
dimensions, so it is printed without being asked for. The tool then asks for a pass
or a fail on each dimension, with that dimension's anchor from `config/rubric.toml`
on screen. A fail can carry a one-line reason. Each finished item is saved at once, so
a session can stop anywhere.

**How the baseline labels were made.** The reviewer labeled the 25 items of
`baseline-001` on 2026-12-04 and used ChatGPT (Astra High) as a verifier while doing
so. An LLM was accepted for this step of the exercise; it would not be acceptable
when preparing real training data. The labels are therefore
LLM-assisted, not unaided human judgments, and the agreement figures for this run
compare the judge with a reviewer who was assisted by a different model.

**Rubric versions.** rubric-v1 was approved on 2026-12-04. rubric-v2, approved on
2026-12-05, changes the D4 anchor only; rubric-v1 is kept unchanged as
`config/rubric_v1.toml`. `mp1 label --only D4` re-asks D4 on items labeled under the
earlier rubric and keeps the other five labels, after checking that their anchors, the
evidence rule and the hazard list are word for word the same. The baseline's D4 was
relabeled that way. The corrected runs were first labeled against the old D4 wording
by mistake; those labels are kept as `human_labels.old-criteria-20261207.jsonl` and both
runs were labeled again in full under rubric-v2.

**How D5 is read.** "States what must exist before step 1" is applied as *states or
clearly implies*: an answer that starts from an existing object ("select the wall")
passes, one that starts from nothing ("activate the wall tool") does not.

The tool refuses to start when:

- the rubric is not approved (`approved = true` in `config/rubric.toml`);
- the run has not passed the gate;
- the section packs are not the ones the run was generated from;
- the run already has labels and the rubric has changed since they were made.

| File | Contents |
| --- | --- |
| `human_labels.jsonl` | One record per item: trace id, labeler, six 0/1 labels, `overall_pass`, timestamp, rubric version, reasons |
| `labeling.json` | The sample, the seed, and the rubric version and hash |
| `human_labels_superseded.jsonl` | Earlier labels that `--redo` replaced |

## Step 4: LLM judge

```bash
uv run mp1 judge --run-id baseline-001 --prompt prompts/judge_v1.md                  # every gated item
uv run mp1 judge --run-id baseline-001 --prompt prompts/judge_v15.toml --only-labeled  # a calibration pass
```

The judge gets the item, the section it was written from, the page context and the
anchors from `config/rubric.toml`, word for word as the reviewer sees them. It answers
with a reason and a verdict for each dimension, as structured output (Instructor and
Pydantic), at the `[judge]` temperature, which must be lower than the generator's.
Like the reviewer, it does not run before the rubric is approved.

A judge prompt file has one of two shapes:

- A Markdown file (`judge_v1.md` to `judge_v3.md`) is one template that asks for all
  six verdicts in one call.
- A TOML file (from `judge_v4.toml`) asks about one dimension per call. Each call
  shows that dimension's anchor and check and nothing about the other five. D1 is
  judged against the section alone, so its call does not show the page context. The
  judge writes what the check found, as a list, before it gives the verdict, and the
  findings are kept with the reason. An item gets a label only when all six calls
  have answered.

Each judge prompt version writes to its own folder,
`runs/<run-id>/judge/<prompt-version>/`:

| File | Contents |
| --- | --- |
| `labels.jsonl` | One record per item in the shape of the human labels, with `labeler: "llm_judge"`, the judge prompt version and a reason for each dimension |
| `log.jsonl` | One record per item: every attempt's raw response and validation errors, the dimension it was about, timing |
| `run.json` | Prompt version and hash, rubric version and hash, model, temperature |
| `summary.json` | Coverage, failed calls and the pass rate for each dimension |

A call that gives no valid verdict leaves its item without a label, and the next call
of the same command asks for it again. A prompt file is not edited once it has been
used: a revision is a new file, and the run refuses a changed prompt under an old
name. `--only-labeled` judges only the items the reviewer has labeled, which is all a
calibration pass needs.

## Step 5: metrics and charts

```bash
uv sync --extra analysis        # Matplotlib, once
uv run mp1 analyze --baseline baseline-001
uv run mp1 analyze --baseline baseline-001 --corrected corrected-001 --judge judge_v15
```

Nothing here calls a model, so it can be rerun at any time. An item passes overall
when all six dimensions pass; the failure rate is the share of items that do not; the
improvement is the drop in the failure rate from the baseline run to the corrected
run, as a share of the baseline's.

`--judge` names the judge prompt version to trust for pass rates. It defaults to the
newest version that has labeled every gated item of the baseline run. A version that
has labeled only part of a run, as after a calibration pass with `--only-labeled`,
gives agreement figures but no pass rates: a rate over part of a run is not the run's
rate, so those checks stay open and the command says how far the version has got.

| File | Contents |
| --- | --- |
| `runs/<run-id>/traces.jsonl` | One record per generation slot: the prompt that produced it, its gate result, the human label and every judge label |
| `runs/<run-id>/disagreements.jsonl` | Every dimension on which a judge prompt version and the human differ, with both reasons: the work list for judge calibration |
| `runs/<run-id>/metrics.json` | Pass rates for the human and for each judge prompt version, overall and by category and source; how many gated items each judge prompt version has labeled; human/judge agreement for each dimension, with the direction of every disagreement; the gate figures |
| `analysis/comparison.json` | Baseline against corrected: failure rates, the improvement, and every threshold of the brief as pass, fail or open |

The command prints the same thresholds and draws the charts into `visualizations/`.
A chart whose data does not exist yet is skipped and named.

| Chart | Shows |
| --- | --- |
| `pass_rate_by_dimension.png` | The judge's pass rate on each dimension, before and after correction, against the brief's targets |
| `segment_heatmap.png` | The judge's pass rate for each run and category on each dimension |
| `human_llm_agreement.png` | Human/judge agreement on each dimension for each judge prompt version, against the 80% target |
| `category_distribution.png` | Items per category, generated and kept, against the benchmark's even split |
| `before_after_by_dimension.png` | Baseline against corrected on each dimension and overall, for the judge and for the human reviewer |

## Step 6: calibrate the judge, then correct the generator

**Phase A: the judge.** The reviewer's labels are the reference. `mp1 analyze` prints,
for each judge prompt version, how often the judge gives the reviewer's label on each
dimension, and writes every difference to `runs/<run-id>/disagreements.jsonl` with
the reason each side gave. A revision is a new prompt file, run on the labeled items
only:

```bash
uv run mp1 judge --run-id baseline-001 --prompt prompts/judge_v15.toml --only-labeled
uv run mp1 analyze --baseline baseline-001
```

This repeats until the judge gives the reviewer's label on at least 80% of the labeled
items on every dimension. The calibrated prompt then labels every gated item:

```bash
uv run mp1 judge --run-id baseline-001 --prompt prompts/judge_v15.toml
```

Three rules keep the calibration honest:

- The rubric does not change while the judge is calibrated. A changed anchor is a new
  rubric, and labels made under the old one no longer apply.
- A revision says how to read an anchor. It names no item, and a worked example in a
  judge prompt never comes from the items the prompt is scored on.
- The reviewer's labels on the corrected run are a second check, on items the judge
  prompt was never adjusted against.

**Phase B: the generator.** With a calibrated judge on every baseline item,
`metrics.json` and the heatmap show which dimension fails most and in which category.
The corrected prompt is a new file written against those failures. It runs on the same
slot plan, so each corrected item is written from the same section as the baseline item
in its slot:

```bash
uv run mp1 generate --run-id corrected-001 --prompt prompts/generator_v4.md --critic prompts/critic_v1.toml
uv run mp1 gate --run-id corrected-001
uv run mp1 judge --run-id corrected-001 --prompt prompts/judge_v15.toml
uv run mp1 label --run-id corrected-001
uv run mp1 analyze --baseline baseline-001 --corrected corrected-001
```

**The check-and-rewrite loop.** With `--critic`, every generated item is checked
before it is kept: the code runs the gate's per-item checks and looks up every tool in
the source, and a critic prompt (`critic_v1`, `critic_v2`) lists invented, contradicted
and missing content. The generator gets its item back with the problems listed and
writes it again, up to `--rounds` times. An item still wrong after the last round is
kept, with its open problems in `generation.jsonl`, so the run is not cleaned by
dropping what the loop could not fix. The critic is not the judge: its prompt is its
own and the judge never sees the loop.

```bash
uv run mp1 generate --run-id corrected-002 --prompt prompts/generator_v5.md \
    --critic prompts/critic_v2.toml --rounds 2 --critic-max-tokens 3000
```

The comparison reports the drop in the failure rate for the judge and for the
reviewer, and every threshold of the brief as met, missed or open. Each change to a
prompt, with what it was expected to do and what it did, is recorded in
`ITERATION_LOG.md`.

## Layout

| Path | Contents |
| --- | --- |
| `src/mp1/schemas.py` | The seven-field item, the six-dimension label record and the log records |
| `src/mp1/sections.py` | Cuts documentation pages into sections and attaches page context |
| `src/mp1/manual.py` | Cuts the PDF manual into sections |
| `src/mp1/llm.py` | One structured call through Instructor, with every attempt recorded |
| `src/mp1/generate.py` | Step 1 |
| `src/mp1/gate.py` | Step 2 |
| `src/mp1/rubric.py` | The six dimensions and their anchors, read by the reviewer and the judge |
| `src/mp1/label.py` | Step 3 |
| `src/mp1/judge.py` | Step 4 |
| `src/mp1/refine.py` | Phase B: the check-and-rewrite loop |
| `src/mp1/analyze.py` | Step 5: metrics, traces and the before/after comparison |
| `src/mp1/charts.py` | Step 5: the five charts |
| `src/mp1/runs.py` | Reading and writing a run directory |
| `prompts/` | Prompt versions, one file each |
| `ITERATION_LOG.md` | Each change to a prompt or a check: what changed, why, and what it did |
| `config/categories.toml` | The documentation source, the five categories and their pages |
| `config/manual.toml` | The manual source: chapters, categories and heading sizes |
| `config/gate.toml` | Gate thresholds and block-lists |
| `config/rubric.toml` | The rubric (rubric-v5): evidence rule, hazard list and one anchor per dimension |
| `config/rubric_v1.toml` to `rubric_v4.toml` | Earlier rubric versions, kept unchanged |
| `src/mp1/curate.py`, `src/mp1/taxonomy.py` | Curation of the book into labeled passages and section packs |
| `config/taxonomy.toml`, `config/categories_book_v1_3.toml` | The taxonomy, the book's editions, and the redo's five categories |
| `config/gate_v2.toml` | The redo's gate: 100 kept, 20 per category |
| `scripts/claude_cli_shim.py` | An OpenAI-compatible endpoint that answers with Claude Code (`claude -p`) |
| `scripts/judge_loop.py` | The redo's second correction stage: the judge as verifier |
| `tools/export_results.py`, `tools/make_manifest.py` | Export of `runs/` to `results/`, and the content-hash manifest |
| `prompts/judge_examples_v1.py`, `_v2.py` | The worked examples for `judge_v14` to `judge_v16`; each writes its prompt file and a review sheet in `docs/` |
