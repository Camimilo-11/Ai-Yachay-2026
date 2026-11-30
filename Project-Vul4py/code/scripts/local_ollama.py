"""Run a frozen Vul4Py script (modo_c_pocs.py, modo_a.py, modo_c_loop.py) with a local model served by Ollama.

Nothing frozen is edited. Before the script starts, this adds an "ollama" provider to multiagent (OpenAI-
compatible API at $OLLAMA_BASE, default http://localhost:11434/v1, reached from the instance through an SSH
reverse tunnel to the author's laptop) and changes only these defaults, because a laptop CPU is slow:
  timeout per call 4 h, 2 HTTP retries, one case and one call at a time, temperature 0.6 (Qwen's model card
  advises against greedy decoding in thinking mode). The context window (32768) and output cap (16384) come
  from models_local.json; the code budget follows from the context as in every other run (40 % of it).
The key is a placeholder: Ollama ignores it, and no real key is used.

usage: python scripts/local_ollama.py scripts/modo_c_pocs.py gen --model ollama:qwen-vul4py ...
"""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import multiagent as M  # noqa: E402

M.PROVIDERS["ollama"] = {"base_url": os.environ.get("OLLAMA_BASE", "http://localhost:11434/v1"),
                         "key_env": "OLLAMA_API_KEY", "rpm": 1000}
M.DEFAULT_CONTEXT["ollama"] = 32768
os.environ.setdefault("OLLAMA_API_KEY", "ollama-local-no-key")

_orig_build = M.build_parser


def build_parser():
    p = _orig_build()
    p.set_defaults(timeout=14400.0, max_http_retries=2, per_model_concurrency=1, max_active_cases=1,
                   temperature=0.6, claudecode_concurrency=1)
    return p


M.build_parser = build_parser

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    script = str(Path(sys.argv[1]).resolve())
    sys.argv = [script] + sys.argv[2:]
    runpy.run_path(script, run_name="__main__")
