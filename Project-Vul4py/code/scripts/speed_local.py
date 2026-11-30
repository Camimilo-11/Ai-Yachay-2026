"""Speed test of the local model before the pilot: one real prompt (Opus's frozen mode A prompt for one case),
sent to Ollama through the tunnel exactly as the pipeline sends it. Writes nothing to runs/ used by the pilot.

usage: python scripts/speed_local.py CVE-2025-1944             (from ~/vul4py, tunnel open)
       python scripts/speed_local.py --ping                     (one-word answer only)"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from openai import OpenAI

BASE = os.environ.get("OLLAMA_BASE", "http://localhost:11434/v1")
MODEL = os.environ.get("LOCAL_MODEL", "qwen-vul4py")


def main() -> int:
    cli = OpenAI(base_url=BASE, api_key="ollama-local-no-key", timeout=14400, max_retries=0)
    if len(sys.argv) > 1 and sys.argv[1] == "--ping":
        msgs = [{"role": "user", "content": "Reply with the single word: OK"}]
        mx = 2048
    else:
        vid = sys.argv[1] if len(sys.argv) > 1 else "CVE-2025-1944"
        msgs = json.loads(Path(f"runs/modoA/aopus/{vid}/prompts/cand0_r0_t0.json").read_text())
        mx = 16384
    chars = sum(len(m["content"]) for m in msgs)
    print(f"[speed] {MODEL} at {BASE}; prompt {chars} chars (~{chars // 3.6:.0f} tokens); max_tokens {mx}", flush=True)
    t0 = time.perf_counter()
    r = cli.chat.completions.create(model=MODEL, messages=msgs, max_tokens=mx, temperature=0.6)
    dt = time.perf_counter() - t0
    u = r.usage
    msg = r.choices[0].message
    content = msg.content or ""
    reasoning = getattr(msg, "reasoning", None) or (getattr(msg, "model_extra", {}) or {}).get("reasoning") or ""
    print(f"[speed] {dt / 60:.1f} min; prompt_tokens {u.prompt_tokens}, completion_tokens {u.completion_tokens}, "
          f"finish {r.choices[0].finish_reason}")
    if u.completion_tokens:
        print(f"[speed] ~{u.completion_tokens / dt:.2f} tokens/s overall")
    if u.prompt_tokens and u.prompt_tokens < chars / 5:
        print("[!] prompt_tokens is much lower than expected: Ollama may be cutting the prompt (num_ctx too small)")
    print(f"[speed] thinking separated: {bool(reasoning)} ({len(reasoning)} chars); '<think>' inside the answer: "
          f"{'<think>' in content}; answer has a diff block: {'```diff' in content or '--- a/' in content}")
    Path("runs/local").mkdir(parents=True, exist_ok=True)
    Path("runs/local/speed_test_answer.md").write_text(content, encoding="utf-8")
    print("[speed] answer saved in runs/local/speed_test_answer.md (not used by the pilot)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
