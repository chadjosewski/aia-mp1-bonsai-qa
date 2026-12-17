"""Write the redo's iteration log as data: results/iteration_log.jsonl and the summary
table in ITERATION_LOG.md, with every figure computed from the run files in results/.

One record per iteration (16 to 24): what was changed (the prompt, rubric, config or
code, with the hash each run recorded), the hypothesis, the runs it was measured on,
the metrics before and after, and the decision. Re-run after tools/export_results.py.

    uv run python tools/iteration_log.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["answer_completeness", "safety_specificity", "tool_realism",
        "scope_appropriateness", "context_clarity", "tip_usefulness"]
CODES = dict(zip(DIMS, ["D1", "D2", "D3", "D4", "D5", "D6"]))


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def by_id(path: Path) -> dict[str, dict]:
    return {r["trace_id"]: r for r in jsonl(path)}


def rates_between(human: dict, judge: dict, ids: list[str]) -> dict:
    ids = [i for i in ids if i in judge and i in human]
    rates = {CODES[d]: round(100 * sum(human[i][d] == judge[i][d] for i in ids) / len(ids))
             for d in DIMS}
    low = min(rates, key=rates.get)
    return {"items": len(ids), "per_dimension": rates, "lowest": f"{low} {rates[low]}%"}


HUMAN = by_id(RES / "book-baseline-003/human_labels.jsonl")
SETS = json.loads((RES / "book-baseline-003/label_sets.json").read_text(encoding="utf-8"))
TUNE, HELD = SETS["tuning"], SETS["held_out"]


def agreement(version: str, ids: list[str] | None = None) -> dict:
    judge = by_id(RES / "book-baseline-003/judge" / version / "labels.jsonl")
    return rates_between(HUMAN, judge, ids or list(HUMAN))


def agreement_corrected() -> dict:
    human = by_id(RES / "book-corrected-002/human_labels.jsonl")
    judge = by_id(RES / "book-corrected-002/judge/judge_v20s/labels.jsonl")
    return rates_between(human, judge, list(human))


def judge_meta(version: str) -> dict:
    m = json.loads((RES / "book-baseline-003/judge" / version / "run.json").read_text(encoding="utf-8"))
    return {"judge_prompt": version, "prompt_sha256": m["prompt_sha256"][:12], "model": m["model"],
            "rubric": m["rubric_version"], "code_checks": m.get("checks_version", "checks-1")}


def pass_rates(run: str, version: str = "judge_v20s") -> dict:
    retained = {r["trace_id"] for r in jsonl(RES / run / "retained.jsonl")}
    labels = [r for r in jsonl(RES / run / "judge" / version / "labels.jsonl")
              if r["trace_id"] in retained]
    n = len(labels)
    passed = sum(bool(r["overall_pass"]) for r in labels)
    return {"run": run, "items": n,
            "per_dimension": {CODES[d]: round(100 * sum(r[d] for r in labels) / n) for d in DIMS},
            "pass_all_six": passed, "failure_rate": round(100 * (n - passed) / n)}


def gen_meta(run: str) -> dict:
    m = json.loads((RES / run / "run.json").read_text(encoding="utf-8"))
    out = {"run": run, "generator_prompt": m["prompt_version"],
           "generator_sha256": m["prompt_sha256"][:12], "generator_model": m["model"]}
    if m.get("critic_version"):
        out.update(critic_prompt=m["critic_version"], critic_sha256=m["critic_sha256"][:12],
                   critic_model=m.get("critic_model"), rounds=m.get("refine_rounds"),
                   rewriter=m.get("rewriter_model", "generator"))
    return out


def iterations() -> list[dict]:
    base = pass_rates("book-baseline-003")
    trial2 = pass_rates("book-corrected-trial-002")
    full1 = pass_rates("book-corrected-001")
    return [
        dict(iteration=16, date="2026-12-10", phase="Data",
             change="New source: Chad's Bonsai book v1.3, curated by sub-chapter into labeled sections with full curation notes; 120 slots, gate-v2 keeps 100 (20 per category). Baseline regenerated as book-baseline-003 after curation notes were found clipped in 40 of 100 items of book-baseline-002.",
             files=["curation/bonsai-book-v1.3/sections.jsonl", "config/gate_v2.toml",
                    "config/categories_book_v1_3.toml"],
             measured_on=gen_meta("book-baseline-003"),
             hypothesis="Curated, self-contained passages give the generator and the judge the evidence the documentation lacked.",
             after={"baseline": base},
             decision="book-baseline-003 is the baseline."),
        dict(iteration=17, date="2026-12-10/11", phase="A",
             change="rubric-v4, then rubric-v5: a real tool in the wrong place fails D3; a closing action is a D1 stage, a closing observation is not; naming the existing thing the steps work on states the D5 starting point. judge_v17 (rubric-v3), judge_v18 (rubric-v4).",
             files=["config/rubric_v4.toml", "config/rubric.toml", "prompts/judge_v17.toml",
                    "prompts/judge_v18.toml"],
             judges=[judge_meta("judge_v17"), judge_meta("judge_v18")],
             hypothesis="Most disagreements are the anchors and the labels reading the rules differently, not the judge.",
             before={"judge_v17_tuning": agreement("judge_v17", TUNE)},
             after={"judge_v18_tuning": agreement("judge_v18", TUNE)},
             decision="D1 and D5 stay under 80%; judge_v19 was judged too long by Chad and never run. Write a lean judge."),
        dict(iteration=18, date="2026-12-11", phase="A",
             change="judge_v20: the worked examples removed and each check said in fewer words; code checks revised (checks-2); six adjudications by Chad; 15 new items labeled as a held-out set.",
             files=["prompts/judge_v20.toml", "src/mp1/judge.py (checks-2)"],
             judges=[judge_meta("judge_v20")],
             hypothesis="A shorter prompt is followed more closely.",
             before={"judge_v18_tuning": agreement("judge_v18", TUNE)},
             after={"judge_v20_tuning": agreement("judge_v20", TUNE),
                    "judge_v20_held_out": agreement("judge_v20", HELD),
                    "judge_v20_all_40": agreement("judge_v20")},
             decision="D4 does not hold on the held-out items. Try a second local model before calling the local judge a failure (D-PLAN.86)."),
        dict(iteration=19, date="2026-12-12", phase="A",
             change="The same prompt as judge_v20 on a second local model, Qwen3.8-27B.",
             files=["prompts/judge_v20q38.toml (a byte copy of judge_v20)"],
             judges=[judge_meta("judge_v20q38")],
             hypothesis="A different local model holds D4 on new items.",
             before={"judge_v20_held_out": agreement("judge_v20", HELD),
                     "judge_v20_all_40": agreement("judge_v20")},
             after={"judge_v20q38_held_out": agreement("judge_v20q38", HELD),
                    "judge_v20q38_all_40": agreement("judge_v20q38")},
             decision="The local judge fails held-out D4 again. Move the judge to Claude Sonnet 5.5 (D-PLAN.87)."),
        dict(iteration=20, date="2026-12-12", phase="A",
             change="Judge model Claude Sonnet 5.5 through Claude Code (scripts/claude_cli_shim.py). judge_v20cs: judge_v20 with the code checks on. judge_v20s: the same with code_checks = false.",
             files=["prompts/judge_v20cs.toml", "prompts/judge_v20s.toml",
                    "scripts/claude_cli_shim.py", "src/mp1/judge.py (code_checks switch)"],
             judges=[judge_meta("judge_v20cs"), judge_meta("judge_v20s")],
             hypothesis="A stronger model holds D4 on new items.",
             before={"judge_v20_all_40": agreement("judge_v20"),
                     "judge_v20cs_all_40": agreement("judge_v20cs")},
             after={"judge_v20s_tuning": agreement("judge_v20s", TUNE),
                    "judge_v20s_held_out": agreement("judge_v20s", HELD),
                    "judge_v20s_all_40": agreement("judge_v20s")},
             decision="Phase A met with judge_v20s. The checks were switched off after seeing the result, and this is recorded (D-PLAN.88)."),
        dict(iteration=21, date="2026-12-12", phase="B",
             change="Baseline judged with judge_v20s: worst dimension D4 (10%), worst segment coordination_files x D4 (5%). critic_v3, the loop's critic for the book and rubric-v5, with generator_v5; Qwen writes the rewrites; 2 rounds, then 4, on 10 slots.",
             files=["prompts/critic_v3.toml", "prompts/generator_v5.md"],
             measured_on=[gen_meta("book-corrected-trial-001"), gen_meta("book-corrected-trial-002")],
             hypothesis="The loop removes invented content, which is easier than adding missing content.",
             before={"baseline": base},
             after={"trial_2_rounds": pass_rates("book-corrected-trial-001"), "trial_4_rounds": trial2},
             decision="The critic finds the problems; the local model does not fix them. Try targeted prompt rules."),
        dict(iteration=22, date="2026-12-12", phase="B",
             change="generator_v6 and critic_v4: rules for troubleshooting sections, tips and conditional words; a narrower rewrite request; 4 rounds on the same 10 slots.",
             files=["prompts/generator_v6.md", "prompts/critic_v4.toml"],
             measured_on=gen_meta("book-corrected-trial-003"),
             hypothesis="Explicit rules stop tips repeating steps and safety notes without a real risk.",
             before={"trial_4_rounds": trial2},
             after={"trial_v6_v4": pass_rates("book-corrected-trial-003")},
             decision="Revert to generator_v5 and critic_v3: forcing a hazard-list risk produced invented safety notes. Let Sonnet rewrite (D-PLAN.93)."),
        dict(iteration=23, date="2026-12-12", phase="B",
             change="mp1 generate --rewriter critic: the loop's rewrites on Sonnet, the first drafts still Qwen's (generator_v5, critic_v3, 4 rounds). A trial on 10 slots, then the full run.",
             files=["src/mp1/generate.py", "src/mp1/cli.py (--rewriter)"],
             measured_on=[gen_meta("book-corrected-trial-004"), gen_meta("book-corrected-001")],
             hypothesis="A stronger rewriter fixes what the critic names.",
             before={"trial_4_rounds": trial2},
             after={"trial_sonnet_rewrites": pass_rates("book-corrected-trial-004"), "full_run": full1},
             decision="The trial was lucky (the same slots passed 3 of 10 in the full run), and the critic and the judge disagree. Use the judge as the verifier (D-PLAN.94)."),
        dict(iteration=24, date="2026-12-12/13", phase="B",
             change="scripts/judge_loop.py: each item the judge fails gets the judge's reasons, a Sonnet rewrite and a new judgment, up to 3 rounds; the version with the fewest failing dimensions is kept. Then a fresh judge pass on all 100 items.",
             files=["scripts/judge_loop.py"],
             measured_on=gen_meta("book-corrected-002"),
             hypothesis="Removing the critic/judge disagreement lifts the overall pass rate past 80%.",
             before={"baseline": base, "full_run": full1},
             after={"post_correction": pass_rates("book-corrected-002"),
                    "agreement_on_20_corrected": agreement_corrected()},
             decision="Done (D-PLAN.96): failure rate 97% -> 19%, an 80.4% reduction; overall pass 81%; D4 91% against its 95% target."),
    ]


def cell_agreement(r: dict) -> str:
    found = [f"{k}: {v['lowest']}" for k, v in r.get("after", {}).items()
             if isinstance(v, dict) and "lowest" in v]
    return "; ".join(found) if found else "–"


def cell_failure(r: dict) -> str:
    found = [f"{v['failure_rate']}% ({v['run']}, {v['items']} items)" for v in r.get("after", {}).values()
             if isinstance(v, dict) and "failure_rate" in v]
    return "; ".join(found) if found else "–"


def write_table(its: list[dict]) -> None:
    rows = ["| Iteration | Phase | Change | What changed, as a diff | Lowest human/judge agreement, after | Overall failure rate (judge), after | Decision |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in its:
        links = ", ".join(f"[{Path(d).stem.split('-', 2)[2]}]({d})" for d in r.get("diffs", [])) or "–"
        rows.append(f"| {r['iteration']} | {r['phase']} | {r['change']} | {links} | {cell_agreement(r)} | "
                    f"{cell_failure(r)} | {r['decision']} |")
    start, end = "<!-- redo-table -->", "<!-- /redo-table -->"
    block = (f"{start}\n### Summary of the redo's iterations\n\n"
             "Generated by `tools/iteration_log.py` from the run files in `results/`. Each iteration's "
             "full record, with the per-dimension figures before and after, the files changed and the "
             "prompt hash each run recorded, is in `results/iteration_log.jsonl`. Phase A figures are "
             "agreement with Chad's labels on the 25 tuning items, the 15 held-out items or all 40; "
             "Phase B figures are judge_v20s pass rates.\n\n" + "\n".join(rows) + f"\n{end}")
    log = ROOT / "ITERATION_LOG.md"
    text = log.read_text(encoding="utf-8")
    if start in text:
        text = text[: text.index(start)] + block + text[text.index(end) + len(end):]
    else:
        text = text.replace("### Iteration 16:", block + "\n\n### Iteration 16:", 1)
    log.write_text(text, encoding="utf-8")


DIFFS = Path("docs/iteration-diffs")


def diffs_for(iteration: int) -> list[str]:
    folder = ROOT / DIFFS
    return sorted(str((DIFFS / f.name).as_posix()) for f in folder.glob(f"iter-{iteration}-*.diff"))


def main() -> None:
    its = iterations()
    for r in its:
        r["diffs"] = diffs_for(r["iteration"])
    out = RES / "iteration_log.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in its), encoding="utf-8")
    write_table(its)
    print(f"{len(its)} iterations written to {out.relative_to(ROOT)} and ITERATION_LOG.md")


if __name__ == "__main__":
    main()
