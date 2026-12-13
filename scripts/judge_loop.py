"""Second correction stage: the judge as the verifier (Chad, 2026-12-12).

For every item of a corrected run that the judge fails, the judge's reasons for each
failing dimension go to the rewriter (the critic's model, Sonnet), which writes the
item again; the judge checks it again; up to --rounds times. Items the judge passes
are not touched. Of the versions an item went through, the one with the fewest
failing dimensions is kept (the latest on a tie).

The result is a new run directory (items and generation records with the corrected
items, every round in judge_loop.jsonl). It is then gated and judged afresh with the
ordinary commands: the in-loop verdicts are not the measurement.

Disclosed in the write-up: the evaluator's own prompt is the verifier here, so a
human check of corrected items is needed to show the items improved and the loop did
not just learn the judge.

Run: uv run python scripts/judge_loop.py --config config.claude.toml \
       --from-run book-corrected-001 --to-run book-corrected-002 --rounds 3
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import threading
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from string import Template

from mp1.config import load_config
from mp1.generate import render_prompt
from mp1.judge import SplitPrompt, _judge_by_dimension, checks_to_label
from mp1.llm import StructuredLLM
from mp1.refine import load_critic
from mp1.rubric import load_rubric
from mp1.runs import read_jsonl
from mp1.schemas import DIMENSIONS, QAItem
from mp1.sections import load_categories, read_packs

NAMES = {
    "answer_completeness": "D1 answer completeness",
    "safety_specificity": "D2 safety specificity",
    "tool_realism": "D3 tool realism",
    "scope_appropriateness": "D4 scope appropriateness",
    "context_clarity": "D5 context clarity",
    "tip_usefulness": "D6 tip usefulness",
}
LOCK = threading.Lock()


def failing(label: dict) -> list[str]:
    return [d for d in DIMENSIONS if not label[d]]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--from-run", required=True)
    p.add_argument("--to-run", required=True)
    p.add_argument("--generator-prompt", type=Path, default=Path("prompts/generator_v5.md"))
    p.add_argument("--critic", type=Path, default=Path("prompts/critic_v3.toml"))
    p.add_argument("--judge-prompt", type=Path, default=Path("prompts/judge_v20s.toml"))
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--limit", type=int, default=None, help="only the first N records (for a test)")
    args = p.parse_args()

    config = load_config(args.config)
    sections = {s.id: s for s in read_packs(config.run.sections_paths)}
    categories = {c.id: c for c in load_categories(config.run.categories_path)}
    rubric, _ = load_rubric(config.run.rubric_path)
    split = SplitPrompt(**tomllib.loads(args.judge_prompt.read_text(encoding="utf-8")))
    template = args.generator_prompt.read_text(encoding="utf-8")
    critic = load_critic(args.critic)
    judge_llm = StructuredLLM(config.judge)
    rewriter = StructuredLLM(config.judge.model_copy(update={"max_tokens": max(config.judge.max_tokens, config.generator.max_tokens)}))

    src = config.run.runs_dir / args.from_run
    dst = config.run.runs_dir / args.to_run
    dst.mkdir(parents=True, exist_ok=False)
    existing = {r["trace_id"]: r for r in read_jsonl(src / "judge" / args.judge_prompt.stem / "labels.jsonl")}
    records = read_jsonl(src / "generation.jsonl")[: args.limit]
    loop_log = dst / "judge_loop.jsonl"
    version = args.judge_prompt.stem

    def judge(section, item: dict) -> dict | None:
        checks, _attempts, error, _lat, _rep = _judge_by_dimension(judge_llm, split, rubric, section, item)
        if checks is None:
            return None
        return checks_to_label("loop", checks, rubric.version, version).model_dump()

    def work(record: dict) -> dict:
        if not record.get("valid") or not record.get("item"):
            return record
        started = time.monotonic()
        section = sections[record["section_id"]]
        item = record["item"]
        label = existing.get(record["trace_id"]) or judge(section, item)
        history = [{"round": 0, "item": item, "label": label}]
        best = (len(failing(label)) if label else 99, 0, item)
        first_prompt = render_prompt(template, categories[record["category"]], section, [])
        for number in range(1, args.rounds + 1):
            if label is None or not failing(label):
                break
            problems = "\n".join(f"- {NAMES[d]}: {label['reasons'].get(d, '')}" for d in failing(label))
            request = Template(critic.revise).substitute(problems=problems)
            result = rewriter.call(QAItem, [
                {"role": "user", "content": first_prompt},
                {"role": "assistant", "content": json.dumps(item, ensure_ascii=False)},
                {"role": "user", "content": request},
            ])
            if result.parsed is None:
                history.append({"round": number, "rewrite_error": result.error})
                break
            item = result.parsed.model_dump()
            label = judge(section, item)
            history.append({"round": number, "problems": problems, "item": item, "label": label})
            if label is not None:
                score = len(failing(label))
                if score <= best[0]:
                    best = (score, number, item)
        kept = best[2]
        out = {**record, "item": kept}
        with LOCK:
            with open(loop_log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"trace_id": record["trace_id"], "kept_round": best[1],
                                     "kept_failing": best[0], "seconds": round(time.monotonic() - started, 1),
                                     "history": history}, ensure_ascii=False) + "\n")
            print(f"{record['trace_id']}: start {len(failing(history[0]['label'])) if history[0]['label'] else '?'} failing -> kept round {best[1]} with {best[0]} failing", flush=True)
        return out

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        corrected = list(pool.map(work, records))

    for name in ("plan.json", "generation_summary.json"):
        if (src / name).exists():
            shutil.copy2(src / name, dst / name)
    run = json.loads((src / "run.json").read_text(encoding="utf-8"))
    run["run_id"] = args.to_run
    run["judge_loop"] = {"from_run": args.from_run, "judge_prompt": version, "rounds": args.rounds,
                         "rewriter_model": config.judge.model, "kept": "fewest failing dimensions, latest on a tie"}
    (dst / "run.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    with open(dst / "generation.jsonl", "w", encoding="utf-8") as g, open(dst / "items.jsonl", "w", encoding="utf-8") as it:
        src_items = {r["trace_id"]: r for r in read_jsonl(src / "items.jsonl")}
        for rec in corrected:
            g.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if rec["trace_id"] in src_items:
                it.write(json.dumps({**src_items[rec["trace_id"]], "item": rec["item"]}, ensure_ascii=False) + "\n")
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())