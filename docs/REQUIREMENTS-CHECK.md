# Requirements check: the course checklist against this repository

Chad Josewski, December 13, 2026 (first version December 9, for the first attempt).

Each item on the course's final checklist for Mini Project 1 is listed with its result
in the redo on the curated Bonsai book (v1.3) and where the evidence is. The first
attempt's results are in the first version of this file (Git history) and in
[`MP1-FIRST-ATTEMPT.md`](MP1-FIRST-ATTEMPT.md). The items are paraphrased; the course
brief has the exact wording.

**Status key:** **Met**, **Met (reading)** (met under a stated reading of the item,
recorded as a decision), **Not met**.

**Runs:** `book-baseline-003` (baseline), `book-corrected-002` (post-correction). Their
files are in `results/<run>/`; the automatic check of every target is in
`results/book-comparison.json` (`mp1 analyze --baseline book-baseline-003 --corrected
book-corrected-002 --judge judge_v20s`).

## Step 1: Data generation

| Item | Redo | Evidence |
| --- | --- | --- |
| A data set of 100 Q&A pairs, without crashing | Met: 120 slots generated per run, gate-v2 keeps exactly 100 | `gate_report.json` |
| All 7 fields on every item | Met | `QAItem` in `src/mp1/schemas.py` |
| At least 95% pass Pydantic validation | Baseline: Met, 99.2% on the first attempt. Corrected: **Met (reading)**, 100% after the pipeline's retry, 85.8% on the first attempt (D-PLAN.95) | `generation_summary.json`, `gate_report.json` |
| All 5 categories represented | Met: 24 slots each, 20 kept each | `plan.json`, `gate_report.json` |
| Malformed responses handled without crashing | Met: Instructor retries and transport retries, each failure logged | `src/mp1/llm.py`, `attempts` in `generation.jsonl` |

## Step 2: Data quality gate

| Item | Redo | Evidence |
| --- | --- | --- |
| Pydantic validation per item; failures dropped | Met | `src/mp1/gate.py`, `gate.jsonl` |
| Per-dimension pre-checks on all 6 dimensions; failures dropped | Met | `config/gate_v2.toml`, `gate.jsonl` |
| Deduplication, with the count removed reported | Met | `gate_report.json` |
| Category distribution computed | Met | `gate_report.json`, `visualizations/category_distribution.png` |
| Each category at least 20% | Met: exactly 20% of the kept set | `gate_report.json` |
| Gate pass rate and drop counts per check reported | Met | `gate_report.json` |
| Only items that clear the gate go to labeling and judging | Every labeled and judged item cleared the per-item checks. **Not followed at batch level for the corrected run:** its batch failed the first-attempt schema rule, and it was labeled and judged anyway (`--allow-failed-gate`) rather than regenerated | `retained.jsonl`, `gate_report.json` |
| Gate passed | Baseline: Met. Corrected: fails only on the first-attempt schema rule above | `gate_report.json` |

## Step 3: Human labeling (CLI)

| Item | Redo | Evidence |
| --- | --- | --- |
| Python CLI collects pass/fail on all 6 dimensions | Met: `mp1 label` | `src/mp1/label.py` |
| At least 20 items labeled | Met: 40 baseline items (25 for tuning, 15 held out), 20 corrected items | `human_labels.jsonl` |
| Labels saved with a trace_id | Met; adjudications and re-stamps recorded | `human_labels.jsonl`, `label_history.json` |

## Step 4: LLM-as-judge

| Item | Redo | Evidence |
| --- | --- | --- |
| Judge scores all 6 dimensions for every item | Met: `judge_v20s` on all 100 items of both runs | `judge/judge_v20s/labels.jsonl` |
| Structured output (Instructor / Pydantic) | Met | `src/mp1/judge.py` |
| Lower temperature than the generator | **Not met.** The run records 0 against 0.7, but Claude Code's non-interactive mode cannot set temperature: the shim ignores it, and Sonnet runs at its default, which is not lower than the generator's 0.7 (D-PLAN.88) | `judge/*/run.json`, `scripts/claude_cli_shim.py` |
| Labels saved with a trace_id | Met | `judge/*/labels.jsonl` |

## Step 5: Analysis and visualization

| Item | Redo | Evidence |
| --- | --- | --- |
| Per-dimension pass rate per segment, for the reviewer and the judge | Met: by category, aspect, content type, difficulty and subject | `metrics.json`, `book-comparison.json` |
| Per-dimension agreement per segment and overall | Met | `metrics.json` |
| Segments by category and by prompt variant | Met: `by_prompt_version` in the comparison | `book-comparison.json` |
| All charts saved | Met | `visualizations/` (the first attempt's in `visualizations/first-attempt/`) |

## Step 6, Phase A: judge calibration

| Item | Redo | Evidence |
| --- | --- | --- |
| Worst-agreement dimension identified | Met | `ITERATION_LOG.md`, iterations 16 to 20 |
| Judge prompt revised with a documented reason | Met | `ITERATION_LOG.md` |
| Judge re-run and agreement recomputed | Met | `judge/*/summary.json` |
| **All 6 dimensions at 80% or more before Phase B** | **Met:** `judge_v20s` 85 / 92 / 88 / 90 / 85 / 90% on 40 labels; 87 / 87 / 80 / 93 / 80 / 87% on the 15 held-out items | `book-comparison.json`, `ITERATION_LOG.md` iteration 20 |

## Step 6, Phase B: generator correction

| Item | Redo | Evidence |
| --- | --- | --- |
| Worst segment × worst dimension identified with the calibrated judge | Met: D4 (10%), worst in coordination and files (5%) | `ITERATION_LOG.md` iteration 21 |
| Generator prompt revised with a documented reason (segment, dimension, pass rate) | **Partly met.** Each change is documented with the dimension and pass rate it targets, but the correction that reached the result is the loop (critic, Sonnet rewrites, the judge as verifier), not a generator-prompt change targeted at coordination and files. The final run uses `generator_v5`, from the first attempt; `generator_v6` was tried and reverted | `ITERATION_LOG.md` iterations 21 to 24 |
| Steps 1 to 5 re-run with the correction | Met | `results/book-corrected-002/` |
| Baseline overall failure rate at least 15% | Met: 97% (judge), 97.5% (reviewer) | `book-comparison.json` |
| Post-correction failure rate at most 20% of the baseline | Met: 19% against 97%, a reduction of 80.4% (judge); 94.9% (reviewer) | `book-comparison.json` |
| Post-correction overall pass rate at least 80% | Met: 81% (judge), 95% (reviewer, 20 items) | `book-comparison.json` |
| Per-dimension targets after correction (85 / 90 / 95 / 95 / 90 / 85%) | **Met on five; D4 not met:** 99 / 94 / 99 / **91** / 100 / 96% | `book-comparison.json` |
| Judge agreement on the corrected run | Met: 100 / 95 / 100 / 100 / 100 / 100% on 20 labels | `book-comparison.json` |
| Before/after comparison per dimension | Met | `visualizations/before_after_by_dimension.png` |

## Visualizations

| Item | Redo | Evidence |
| --- | --- | --- |
| Per-dimension pass rate, before and after | Met | `pass_rate_by_dimension.png`, `before_after_by_dimension.png` |
| Segment heatmap (segments × 6 dimensions) | Met | `segment_heatmap.png` |
| Human against judge agreement across judge versions | Met | `human_llm_agreement.png` |
| Category distribution against the benchmark | Met | `category_distribution.png` |
| All charts saved as PNG in `visualizations/` | Met | `visualizations/` |

## Logging and evidence

| Item | Redo | Evidence |
| --- | --- | --- |
| Step 1 log: prompt variant, category, timestamp, model, raw response | Met; loop rounds and the rewriter recorded | `generation.jsonl` |
| Step 2 log: per-item gate result; dedup and distribution outcome | Met | `gate.jsonl`, `gate_report.json` |
| Step 3 log: trace_id, labeler, 6 labels, timestamp | Met | `human_labels.jsonl` |
| Step 4 log: trace_id, judge prompt version, 6 labels, timestamp | Met | `judge/*/labels.jsonl` |
| Step 5 log: segment metrics JSON and chart PNGs | Met | `metrics.json`, `visualizations/` |
| Step 6 log: an iteration-log entry for every prompt change | Met: an entry for every change to a prompt, the rubric, the gate or the correction code, with the files changed, the hash each run recorded, and the metrics before and after | `ITERATION_LOG.md` (summary table and iterations 16 to 24), `results/iteration_log.jsonl` (`tools/iteration_log.py`) |
| Per-item trace across Steps 1 to 4 | Met; the judge-loop stage in `judge_loop.jsonl` | `traces.jsonl`, `judge_loop.jsonl` |

## Iteration log and code quality

| Item | Redo | Evidence |
| --- | --- | --- |
| Iteration log with structured entries; hypothesis, result and decision | Met | `ITERATION_LOG.md` |
| At least 4 entries | Met: 24 | `ITERATION_LOG.md` |
| Modular code, one module per step | Met | `src/mp1/` |
| Pydantic models for the Q&A schema and the label record | Met | `src/mp1/schemas.py` |
| Error handling for LLM calls | Met | `src/mp1/llm.py` |

## Summary

The README's "Reproduce the redo" section gives the commands behind every figure.

The redo meets every structural, logging and documentation item, the Phase A gate, the
baseline failure rate, the 80% failure reduction and the 80% overall pass rate. It does
not meet:
- **the D4 target after correction:** 91% against 95%;
- **schema validity on the first attempt in the corrected run:** 85.8%, reported at 100%
  after retry as a recorded reading (D-PLAN.95);
- **a judge at a lower temperature than the generator,** which Claude Code cannot set;
- **the gate before labeling, for the corrected run:** its batch failed the schema rule and
  was labeled and judged anyway;
- **a generator-prompt change targeted at the worst segment:** the result came from the
  correction loop, with the generator prompt unchanged from `generator_v5`.

How the result was reached, including a frontier model as judge, critic and rewriter and
the judge used as its own verifier, is set out in [`MP1-SUMMARY.md`](MP1-SUMMARY.md).