"""Draw the redo's iteration charts from results/iteration_log.jsonl.

visualizations/iteration_phase_a_agreement.png: the lowest human/judge agreement of
each judge version, on the labels it was tuned on and on the held-out labels.
visualizations/iteration_phase_b_failure.png: the overall failure rate (judge) after
each Phase B change, trials and full runs told apart.

    uv run python tools/iteration_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "visualizations"
FULL, TRIAL, HELD, TARGET = "#2b6cb0", "#a0aec0", "#dd6b20", "#2f855a"


def low(block: dict) -> int:
    return min(block["per_dimension"].values())


def phase_a(its: list[dict]) -> None:
    rows = []  # (label, tuned-or-all, held-out or None)
    by = {k: v for r in its if r["phase"] == "A" for part in ("before", "after")
          for k, v in r.get(part, {}).items()}
    rows.append(("judge_v17\nQwen3.5", low(by["judge_v17_tuning"]), None))
    rows.append(("judge_v18\nQwen3.5", low(by["judge_v18_tuning"]), None))
    rows.append(("judge_v20\nQwen3.5", low(by["judge_v20_all_40"]), low(by["judge_v20_held_out"])))
    rows.append(("judge_v20q38\nQwen3.8", low(by["judge_v20q38_all_40"]), low(by["judge_v20q38_held_out"])))
    rows.append(("judge_v20cs\nSonnet, checks on", low(by["judge_v20cs_all_40"]), None))
    rows.append(("judge_v20s\nSonnet, checks off", low(by["judge_v20s_all_40"]), low(by["judge_v20s_held_out"])))
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    x = range(len(rows))
    w = 0.38
    a = ax.bar([i - w / 2 for i in x], [r[1] for r in rows], w, color=FULL,
               label="Labeled items (25 tuning for v17/v18; all 40 after)")
    h = [r[2] if r[2] is not None else 0 for r in rows]
    b = ax.bar([i + w / 2 for i in x], h, w, color=HELD, label="15 held-out items")
    for bars, vals in ((a, [r[1] for r in rows]), (b, [r[2] for r in rows])):
        for bar, v in zip(bars, vals):
            if v is not None:
                ax.text(bar.get_x() + bar.get_width() / 2, v + 1, f"{v}%", ha="center", fontsize=9)
    ax.axhline(80, color=TARGET, linestyle="--", linewidth=1.5, label="Target: 80% on every dimension")
    ax.set_xticks(list(x), [r[0] for r in rows], fontsize=9)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Lowest agreement across D1–D6 (%)")
    ax.set_title("Phase A: lowest human/judge agreement of each judge version (iterations 17–20)")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "iteration_phase_a_agreement.png")
    plt.close(fig)


def phase_b(its: list[dict]) -> None:
    pick = [("Baseline\n(it. 16)", 16, "baseline", "before"),
            ("Critic loop,\nQwen, 2 rounds\n(it. 21)", 21, "trial_2_rounds", "after"),
            ("Critic loop,\nQwen, 4 rounds\n(it. 21)", 21, "trial_4_rounds", "after"),
            ("Stricter prompts\n(it. 22, reverted)", 22, "trial_v6_v4", "after"),
            ("Sonnet rewrites\n(it. 23)", 23, "trial_sonnet_rewrites", "after"),
            ("Sonnet rewrites,\nfull run (it. 23)", 23, "full_run", "after"),
            ("Judge as verifier\n(it. 24)", 24, "post_correction", "after")]
    by = {r["iteration"]: r for r in its}
    rows = []
    for label, n, key, part in pick:
        block = by[n].get(part, {}).get(key) or by[n].get("after", {}).get(key)
        rows.append((label, block["failure_rate"], block["items"]))
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    colors = [FULL if items >= 75 else TRIAL for _, _, items in rows]
    bars = ax.bar(range(len(rows)), [r[1] for r in rows], color=colors)
    for bar, (_, v, items) in zip(bars, rows):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, f"{v}%\n({items} items)", ha="center", fontsize=8)
    ax.axhline(19.4, color=TARGET, linestyle="--", linewidth=1.5,
               label="Target: at most 19.4% (an 80% reduction from 97%)")
    from matplotlib.patches import Patch
    handles, _ = ax.get_legend_handles_labels()
    handles += [Patch(color=FULL, label="Full run (75–100 items)"), Patch(color=TRIAL, label="Trial (9–10 items)")]
    ax.set_xticks(range(len(rows)), [r[0] for r in rows], fontsize=8)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Items failing at least one dimension (%)")
    ax.set_title("Phase B: overall failure rate (judge_v20s) after each change (iterations 16–24)")
    ax.legend(handles=handles, loc="upper right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "iteration_phase_b_failure.png")
    plt.close(fig)


def main() -> None:
    its = [json.loads(x) for x in (ROOT / "results/iteration_log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    phase_a(its)
    phase_b(its)
    print("wrote visualizations/iteration_phase_a_agreement.png, iteration_phase_b_failure.png")


if __name__ == "__main__":
    main()