# Dataset card: Bonsai help Q&A, curated book v1.3

Chad Josewski, December 14, 2026. The data set of the Mini Project 1 redo, described on
one page, after the course guide *Turn saved runs into a dataset* (Unit 8). Content
hashes are in [`results/manifest.json`](../results/manifest.json), written by
`tools/make_manifest.py`; every figure below names the version it was measured on.

## What it is

Synthetic help questions and answers for Bonsai, the BIM add-on for Blender, each with
the brief's seven fields (question, answer, equipment problem, tools, steps, safety note,
tips) and labels on six quality dimensions. **Every item is simulated:** written by a
model from one source section, not asked by a real user.

| Version | Role | Items | Content hash | Pass all six (judge) |
| --- | --- | --- | --- | --- |
| `book-baseline-003` | Baseline, `generator_v1`, no correction | 100 | `4366e4c6` | 3% |
| `book-corrected-002` | Post-correction (critic loop, Sonnet rewrites, judge as verifier) | 100 | `a43fbe2c` | 81% |

The content hash is the first 8 characters of the SHA-256 of the run's `retained.jsonl`.

## Where it comes from

- **Source:** *Bonsai BIM for Blender*, Chad's open-source book, tag `v1.3`, commit
  `7d3c832`. Text CC BY-SA 4.0, code samples GPL-3.0 (`curation/bonsai-book-v1.3/NOTICE.md`).
- **Curation:** 608 passages cut by sub-chapter, 523 kept, 280 of them task-like. The
  "Studio in full" part (panel-by-panel reference) is excluded. Each section carries its
  category from a faceted taxonomy (`taxonomy-v1`, projection `mp1-v1`) and curation
  notes: the starting state, the book's risks for the chapter and its panel references.
- **Setup the items are written for:** Bonsai 0.9.0post1, Blender 5.2, IFC4.
- **Generation:** 120 slots per run (24 per category, seed `20261204`), one section per
  slot. The first drafts are Qwen3.5-122B-A10B (Q4_K_M, local, temperature 0.7). In the
  post-correction version, items were rewritten by Claude Sonnet 5.5 in the correction
  loop.
- **Gate:** gate-v2 drops items that fail the schema or the per-dimension pre-checks and
  keeps exactly 20 per category.

## What is dropped, and why (counted, not silent)

| Version | Generated | Dropped by item checks | Trimmed for balance | Kept |
| --- | --- | --- | --- | --- |
| `book-baseline-003` | 120 | 7: tools outside Bonsai (2), shortcuts not in the source (3), question form (2) | 13 | 100 |
| `book-corrected-002` | 120 | 5: too-short steps (4), tip repeats a step (1) | 16 | 100 |

The corrected version's gate **failed** on one batch check: 85.8% of items were
schema-valid on the generator's first attempt (target 95%; 100% after retry). It was
labeled and judged anyway; see `docs/REQUIREMENTS-CHECK.md`.

## Labels and where they come from

- **Human:** Chad, under rubric-v5, through `mp1 label`. 40 baseline items (25 used to
  tune the judge, 15 held out) and 20 post-correction items labeled without seeing the
  judge. LLM-assisted labeling was permitted by the instructor (D-PLAN.61, .70).
- **Judge:** `judge_v20s` (Claude Sonnet 5.5 through Claude Code, code checks off) on
  every item. Agreement with the human: 85–92% per dimension on the 40 baseline labels,
  80–93% on the 15 held out, 95–100% on the 20 post-correction labels.
- **Labels that were not trusted:** the correction loop's critic called 48 items clean;
  the judge failed 22 of them. The critic's verdict is a tool inside the loop, never a
  label in this data set.

## Splits and leakage

- **No train/test split:** the data set is for evaluation, not training.
- **Held-out check:** each section is used by exactly one item per version, and none of
  the 15 held-out items shares a section with the 25 tuning items.
- **Shared sections across versions:** 93 of the 100 post-correction items come from
  sections also used in the baseline (the same slot plan; the gate's trimming changes the
  rest). The judge was tuned on baseline items, so its agreement on post-correction items
  is measured on familiar sections, though on different text.

## Slices

| Slice | Baseline items | Post-correction items | Post-correction pass (judge) |
| --- | --- | --- | --- |
| Each of the 5 categories | 20 | 20 | 15–18 of 20 |
| Content type: procedure | 81 | 79 | 69 of 79 (87%) |
| Content type: troubleshooting (mostly "Common problems") | 19 | 21 | **12 of 21 (57%), the weakest slice; D4 71%** |
| Difficulty: core / intermediate / advanced | 15 / 78 / 7 | 15 / 77 / 8 | 13 / 61 / 7 (87% / 79% / 88%) |

**Thin slices:** advanced items (7 and 8) and the aspect *visualization* (2 items, inside
documentation and visualization) are too small to report on their own.

## Known gaps

1. Simulated items only; no real user questions.
2. D4 (scope appropriateness) is at 91% in the post-correction version, against a 95%
   target. Most failures are on troubleshooting sections, where the source gives no risk
   and the safety note must take one from the hazard list.
3. The judge cannot run at temperature 0; repeat judging moves results by a point or two.
4. The post-correction text was rewritten by a frontier model; it is not a local-only
   pipeline's output.
5. Personal data: none expected (the source is a technical book), and none was looked
   for. A data set built from real user traces would need the redaction steps of the
   course guide.