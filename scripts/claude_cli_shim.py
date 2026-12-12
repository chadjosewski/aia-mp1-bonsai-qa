"""OpenAI-compatible shim that answers chat completions with `claude -p`.

Lets the judge run on a Claude subscription (Claude Code's login) instead of
per-token API billing, with no change to the pipeline: point [judge].base_url
at this server. Each request becomes one non-interactive Claude Code call with
no tools, no MCP servers, no settings files and an empty working folder.

Limits worth stating in any write-up:
- `claude -p` has no temperature setting; the request's temperature is ignored.
- Usage counts against the plan's session and weekly limits.

Run:  uv run python scripts/claude_cli_shim.py --model sonnet --port 18090
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LOG_LOCK = threading.Lock()
FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def build_prompt(messages: list[dict]) -> tuple[str, str]:
    system = "\n\n".join(m["content"] for m in messages if m.get("role") == "system")
    rest = [m for m in messages if m.get("role") != "system"]
    if len(rest) == 1 and rest[0].get("role") == "user":
        user = rest[0]["content"]
    else:
        user = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in rest)
    return system, user


def run_claude(args, system: str, user: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="claude-judge-") as work:
        sys_file = Path(work) / "system.txt"
        sys_file.write_text(system or "You are a careful evaluator.", encoding="utf-8")
        cmd = [
            args.claude, "-p",
            "--model", args.model,
            "--output-format", "json",
            "--tools", "",
            "--strict-mcp-config",
            "--setting-sources", "",
            "--no-session-persistence",
            "--system-prompt-file", str(sys_file),
        ]
        if args.billing == "api":
            # Bare mode ignores the claude.ai login and bills ANTHROPIC_API_KEY (Console credit).
            cmd.insert(1, "--bare")
        if args.effort:
            cmd += ["--effort", args.effort]
        env = dict(os.environ)
        if args.billing == "api":
            env["ANTHROPIC_API_KEY"] = args.api_key
        else:
            env.pop("ANTHROPIC_API_KEY", None)  # keep subscription runs on the claude.ai login
        proc = subprocess.run(
            cmd, input=user, capture_output=True, text=True, encoding="utf-8",
            cwd=work, timeout=args.timeout, env=env,
        )
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude exit {proc.returncode}: {proc.stdout[:500]} {proc.stderr[:500]}")
    if out.get("is_error") or proc.returncode != 0:
        raise RuntimeError(f"claude error: {str(out.get('result'))[:500]}")
    return out


class Handler(BaseHTTPRequestHandler):
    args = None

    def log_message(self, *a):  # quiet
        pass

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, {"data": [{"id": self.args.model, "object": "model"}]})

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._send(404, {"error": {"message": "not found"}})
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        system, user = build_prompt(body.get("messages", []))
        started = time.time()
        try:
            out = run_claude(self.args, system, user)
        except Exception as error:  # noqa: BLE001
            self._log({"ok": False, "error": str(error)[:1000], "seconds": round(time.time() - started, 1)})
            return self._send(502, {"error": {"message": str(error)[:1000], "type": "server_error"}})
        text = out.get("result") or ""
        match = FENCE.match(text)
        if match:
            text = match.group(1)
        usage = out.get("usage") or {}
        prompt_tokens = sum(usage.get(k) or 0 for k in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        completion_tokens = usage.get("output_tokens") or 0
        model_ids = list((out.get("modelUsage") or {}).keys())
        model = model_ids[0] if len(model_ids) == 1 else (",".join(model_ids) or self.args.model)
        self._log({
            "ok": True, "model": model, "seconds": round(time.time() - started, 1),
            "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
            "usage": usage, "cost_estimate_usd": out.get("total_cost_usd"),
            "ignored_temperature": body.get("temperature"),
        })
        self._send(200, {
            "id": out.get("session_id", "claude-cli"),
            "object": "chat.completion",
            "created": int(started),
            "model": model,
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                      "total_tokens": prompt_tokens + completion_tokens},
        })

    def _log(self, record: dict) -> None:
        record["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with LOG_LOCK, open(self.args.log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="sonnet")
    p.add_argument("--port", type=int, default=18090)
    p.add_argument("--claude", default="claude")
    p.add_argument("--effort", default=None)
    p.add_argument("--billing", choices=["subscription", "api"], default="subscription",
                   help="api: run claude --bare with an API key, billed to the Console account")
    p.add_argument("--api-key-file", default=str(Path.home() / ".config" / "mp1" / "anthropic_api_key"),
                   help="file holding the API key (read only with --billing api); kept out of the global environment")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--log", default="logs/claude-shim.jsonl")
    Handler.args = p.parse_args()
    Handler.args.api_key = None
    if Handler.args.billing == "api":
        key_file = Path(Handler.args.api_key_file)
        if not key_file.is_file():
            raise SystemExit(f"--billing api needs the key in {key_file}")
        Handler.args.api_key = key_file.read_text(encoding="utf-8-sig").strip()
        if not Handler.args.api_key.startswith("sk-ant-"):
            raise SystemExit(f"{key_file} does not look like an Anthropic API key")
    Path(Handler.args.log).parent.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", Handler.args.port), Handler)
    print(f"claude shim on 127.0.0.1:{Handler.args.port}, model {Handler.args.model}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()