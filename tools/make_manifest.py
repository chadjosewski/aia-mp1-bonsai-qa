"""Write results/manifest.json: a content hash for every file a reported figure rests on.

Each run gets a SHA-256 of each file and one content hash of the data set itself (the
gate's retained.jsonl), so a score can name exactly the data it was measured on. Re-run
after exporting results (tools/export_results.py); a changed hash means changed data.

    uv run python tools/make_manifest.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
RUNS = {
    "book-baseline-003": "baseline",
    "book-corrected-002": "post-correction",
}
FILES = [
    "items.jsonl",
    "retained.jsonl",
    "gate_report.json",
    "human_labels.jsonl",
    "judge/judge_v20s/labels.jsonl",
    "metrics.json",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest = {
        "dataset": "Bonsai help Q&A, curated book v1.3 (Mini Project 1 redo)",
        "card": "docs/DATASET-CARD.md",
        "source": {"repository": "cjosewski/bonsai-book", "tag": "v1.3", "commit": "7d3c832"},
        "sections_pack": {
            "path": "curation/bonsai-book-v1.3/sections.jsonl",
            "sha256": sha256(ROOT / "curation/bonsai-book-v1.3/sections.jsonl"),
        },
        "runs": {},
    }
    for run, role in RUNS.items():
        folder = RESULTS / run
        files = {name: sha256(folder / name) for name in FILES if (folder / name).exists()}
        manifest["runs"][run] = {
            "role": role,
            "content_hash": files["retained.jsonl"][:8],
            "items": sum(1 for _ in open(folder / "retained.jsonl", encoding="utf-8")),
            "files": files,
        }
    out = RESULTS / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for run, entry in manifest["runs"].items():
        print(f"{run}: content hash {entry['content_hash']}, {entry['items']} items")


if __name__ == "__main__":
    main()