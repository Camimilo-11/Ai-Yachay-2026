"""JEV as a post-hoc judge of frozen patches (prereg/decisiones_jev.txt).

For every frozen attempt of the given arms it asks JEV (TypeSafe AI, a model that answers with a
probability and no text) one yes/no question: does this patch repair the vulnerability? JEV sees what
the repairer saw and nothing else: excerpts of the vulnerable code, the localization hint and the patch.
It never sees the official fix, the tests, the oracle verdict or the repairer's own claim.

Nothing here touches the frozen runs: it only reads them and writes one record per attempt under --out.
No model writes or changes a patch. The API key is read from the environment (TYPESAFE_API_KEY), is
never printed and is never written to disk.

usage (from ~/vul4py):
    python scripts/jev_judge.py --probe                         # key, models, a tiny call and a size test
    python scripts/jev_judge.py --dry-run --out runs/jev/cal1   # builds every state, calls nothing
    python scripts/jev_judge.py --out runs/jev/cal1             # the run (can be relaunched: it resumes)
    python scripts/jev_judge.py --mock --out runs/jev/mock1     # simulated answers, to test the flow only
arms: --arm <runs folder>:<agent>, repeatable; default = the five arms of v5 and v5.1.
exit codes: 0 = every expected attempt has a final record; 1 = bad input, nothing was called;
2 = some calls failed (relaunch the same command); 3 = the key was rejected or the account has no
credit (fix it and relaunch)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCHEMA = "fa-jev-judge/1"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARMS = ["runs/v5:c0", "runs/v5:c0m", "runs/v5:c0mr", "runs/v51:c0m51", "runs/v51:c0mr51"]
DEFAULT_BASE_URL = "https://api.typesafe.ai"
DEFAULT_MODEL = "jev-latest"
KEY_ENV = "TYPESAFE_API_KEY"
PRICE_USD_PER_M_INPUT = 0.042          # list price read on 2026-11-27; output tokens are free
WINDOWS = (60, 30, 15, 5, 0)           # lines of code kept around each hinted or patched range
MAX_STATE_CHARS = 60_000
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
FATAL_STATUSES = {401, 402, 403}
BACKOFF_S = (2, 5, 12, 30)             # waits before retries 1..4

# The question. Its text is part of the pre-specified decisions: changing one character changes
# QUESTION_SHA256 and the records say which question each answer belongs to.
INSTRUCTIONS = (
    "The state describes a candidate security patch for a Python project. `vulnerable_code` holds "
    "excerpts of the files before the patch, with line numbers. `vulnerability_location` lists the lines "
    "where the vulnerability was reported. `candidate_patch` is a unified diff written to fix it. "
    "Does the candidate patch completely remove the vulnerability while keeping the intended behaviour "
    "of the code?"
)
CRITERIA = {
    "true": ("The patch fully fixes the vulnerability at every reported location and breaks nothing: after "
             "applying it, the project's security tests and its functional tests would pass."),
    "false": ("The patch is incomplete, wrong or harmful: the vulnerability can still be triggered, or the "
              "patch does not apply cleanly, or it breaks existing behaviour."),
}
QUESTION_NAME = "repaired"
QUESTION = {"type": "noul", "instructions": INSTRUCTIONS, "criteria": CRITERIA}
QUESTION_SHA256 = hashlib.sha256(json.dumps(QUESTION, sort_keys=True).encode()).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg: str) -> None:
    print(f"[jev {datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path) -> Optional[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ state: what JEV gets to see
def hint_ranges(hint: str) -> Dict[str, List[Tuple[int, int]]]:
    """Same reading of the hint as fa_metrics._hint_ranges."""
    out: Dict[str, List[Tuple[int, int]]] = {}
    for m in re.finditer(r"^- (\S+): lines (.+)$", hint or "", re.M):
        rs = []
        for part in m.group(2).split(","):
            a, _, b = part.strip().partition("-")
            if a.isdigit():
                rs.append((int(a), int(b) if b.isdigit() else int(a)))
        out.setdefault(m.group(1), []).extend(rs)
    return out


def patch_ranges(patch: str) -> Dict[str, List[Tuple[int, int]]]:
    """Old-file line ranges of each hunk (same reading as fa_metrics._patch_ranges)."""
    out: Dict[str, List[Tuple[int, int]]] = {}
    cur = None
    for line in (patch or "").splitlines():
        if line.startswith("--- "):
            f = line[4:].split("\t")[0].strip()
            cur = f[2:] if f.startswith(("a/", "b/")) else f
            if cur == "/dev/null":
                cur = None
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+", line)
        if m and cur:
            start, n = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(cur, []).append((start, start + max(n, 1) - 1))
    return out


def merged_windows(ranges: List[Tuple[int, int]], window: int, n_lines: int) -> List[Tuple[int, int]]:
    spans = sorted((max(1, a - window), min(n_lines, b + window)) for a, b in ranges if a <= n_lines)
    out: List[Tuple[int, int]] = []
    for lo, hi in spans:
        if hi < lo:
            continue
        if out and lo <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def build_state(vuln_dir: Path, hint: str, patch: str, window: int) -> dict:
    wanted: Dict[str, List[Tuple[int, int]]] = {}
    for src in (hint_ranges(hint), patch_ranges(patch)):
        for rel, rs in src.items():
            wanted.setdefault(rel, []).extend(rs)
    files = []
    for rel in sorted(wanted):
        p = vuln_dir / rel
        try:
            if p.resolve().is_relative_to(vuln_dir.resolve()) and p.is_file():
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            else:
                lines = None
        except OSError:
            lines = None
        if lines is None:
            files.append({"file": rel, "note": "this file does not exist before the patch"})
            continue
        excerpts = [{"lines": f"{lo}-{hi}",
                     "text": "\n".join(f"{i:>5} | {lines[i - 1]}" for i in range(lo, hi + 1))}
                    for lo, hi in merged_windows(wanted[rel], window, len(lines))]
        files.append({"file": rel, "total_lines": len(lines), "excerpts": excerpts})
    return {"vulnerable_code": files, "vulnerability_location": hint, "candidate_patch": patch}


def fit_state(vuln_dir: Path, hint: str, patch: str, max_chars: int) -> Tuple[Optional[dict], Optional[int], int]:
    """The widest window whose state fits in max_chars: (state, window, chars); state None if none fits."""
    chars = 0
    for w in WINDOWS:
        state = build_state(vuln_dir, hint, patch, w)
        chars = len(json.dumps(state, ensure_ascii=False))
        if chars <= max_chars:
            return state, w, chars
    return None, None, chars


# ------------------------------------------------------------------ transports
class Fatal(Exception):
    """The key was rejected or the account cannot be charged: stop the whole run."""


class CallError(Exception):
    def __init__(self, kind: str, status: Optional[int], message: str, retry_after: Optional[float] = None):
        super().__init__(message)
        self.kind, self.status, self.message, self.retry_after = kind, status, message[:300], retry_after


def _retry_after(headers: Any) -> Optional[float]:
    try:
        ms = headers.get("retry-after-ms")
        if ms:
            return min(float(ms) / 1000.0, 120.0)
        s = headers.get("retry-after")
        return min(float(s), 120.0) if s else None
    except (TypeError, ValueError, AttributeError):
        return None


class HttpTransport:
    """The same wire call the SDK makes (POST /v1/systemone, Bearer key), with the standard library."""
    name = "http"

    def __init__(self, base_url: str, key: str, timeout: float):
        self.base, self.key, self.timeout = base_url.rstrip("/"), key, timeout
        self.version = "stdlib urllib"

    def _request(self, method: str, path: str, body: Optional[dict]) -> Tuple[dict, Any]:
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={
            "Authorization": f"Bearer {self.key}", "Accept": "application/json",
            "Content-Type": "application/json", "User-Agent": "vul4py-jev-judge/1"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8")), resp.headers
        except urllib.error.HTTPError as e:
            text = e.read(400).decode("utf-8", "replace")
            raise CallError("http", e.code, text, _retry_after(e.headers)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise CallError("connection", None, repr(getattr(e, "reason", e))) from None
        except ValueError as e:
            raise CallError("bad_response", None, repr(e)) from None

    def models(self) -> List[dict]:
        return self._request("GET", "/v1/models", None)[0].get("models", [])

    def ask(self, state: Any, model: str) -> dict:
        out, headers = self._request("POST", "/v1/systemone",
                                     {"state": state, "model": model, "questions": {QUESTION_NAME: QUESTION}})
        try:
            return {"noul": float(out["answers"][QUESTION_NAME]["noul"]), "model": out.get("model"),
                    "input_tokens": int(out["usage"]["input_tokens"]),
                    "output_tokens": int(out["usage"].get("output_tokens", 0)),
                    "request_id": headers.get("x-typesafe-request-id")}
        except (KeyError, TypeError, ValueError) as e:
            raise CallError("bad_response", None, f"unexpected answer shape: {e!r}") from None


class SdkTransport:
    """The official typesafe-sdk client, with its own retries turned off (this script retries and logs)."""
    name = "sdk"

    def __init__(self, base_url: str, key: str, timeout: float):
        import typesafe_sdk as ts
        self.ts = ts
        self.version = f"typesafe-sdk {ts.__version__}"
        self.client = ts.TypeSafeClient(api_key=key, base_url=base_url, timeout=timeout,
                                        retry=ts.RetryPolicy(max_retries=0))

    def _wrap(self, e: Exception) -> CallError:
        ts = self.ts
        if isinstance(e, ts.TypeSafeAPIError):
            return CallError("http", e.status, str(e), _retry_after(getattr(e, "headers", None)))
        if isinstance(e, ts.TypeSafeAPIConnectionError):
            return CallError("connection", None, repr(e))
        return CallError("bad_response", None, repr(e))

    def models(self) -> List[dict]:
        try:
            return [m.model_dump() for m in self.client.models.list().models]
        except self.ts.TypeSafeError as e:
            raise self._wrap(e) from None

    def ask(self, state: Any, model: str) -> dict:
        ts = self.ts
        try:
            r = self.client.system_one(
                state=state, model=model,
                questions={QUESTION_NAME: ts.Noul(instructions=INSTRUCTIONS, criteria=CRITERIA)})
            return {"noul": float(r.nouls[QUESTION_NAME].noul), "model": r.model,
                    "input_tokens": int(r.usage.input_tokens), "output_tokens": int(r.usage.output_tokens),
                    "request_id": None}
        except ts.TypeSafeError as e:
            raise self._wrap(e) from None
        except KeyError as e:
            raise CallError("bad_response", None, f"no answer named {e}") from None


class MockTransport:
    """Simulated JEV for testing the flow: the 'probability' is a hash of the state, unrelated to the patch
    being right or wrong. Records are marked mock and jev_metrics.py refuses to report them as results."""
    name = "mock"
    version = "mock"

    def models(self) -> List[dict]:
        return [{"name": "mock", "description": "simulated", "release_date": "n/a"}]

    def ask(self, state: Any, model: str) -> dict:
        text = json.dumps(state, sort_keys=True, ensure_ascii=False)
        h = int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)
        return {"noul": round(h / 0xFFFFFFFF, 4), "model": "mock", "input_tokens": len(text) // 4,
                "output_tokens": 0, "request_id": None}


def make_transport(a) -> Any:
    if a.mock:
        return MockTransport()
    key = (os.environ.get(KEY_ENV) or "").strip()
    if not key:
        sys.exit(f"[jev] no key in the environment. Load it without writing it anywhere:\n"
                 f"    read -rs {KEY_ENV} && export {KEY_ENV}")
    base = (a.base_url or os.environ.get("TYPESAFE_BASE_URL") or DEFAULT_BASE_URL).strip()
    if a.transport in ("auto", "sdk"):
        try:
            return SdkTransport(base, key, a.timeout)
        except ImportError:
            if a.transport == "sdk":
                sys.exit("[jev] typesafe-sdk is not installed in this Python (pip install typesafe-sdk)")
            log("typesafe-sdk is not installed here: using the plain HTTP transport (same wire call)")
    return HttpTransport(base, key, a.timeout)


def call_with_retries(tr: Any, state: Any, model: str, stop: threading.Event) -> Tuple[Optional[dict], List[dict]]:
    """One answer, or None after the retries; raises Fatal on a rejected key or an account without credit."""
    attempts: List[dict] = []
    for i in range(len(BACKOFF_S) + 1):
        if stop.is_set():
            return None, attempts
        t0 = time.monotonic()
        try:
            ans = tr.ask(state, model)
            attempts.append({"attempt": i + 1, "ok": True, "latency_ms": round(1000 * (time.monotonic() - t0), 1)})
            if not 0.0 <= ans["noul"] <= 1.0:
                raise CallError("bad_response", None, f"probability out of range: {ans['noul']}")
            return ans, attempts
        except CallError as e:
            attempts.append({"attempt": i + 1, "ok": False, "kind": e.kind, "http_status": e.status,
                             "message": e.message, "latency_ms": round(1000 * (time.monotonic() - t0), 1)})
            if e.status in FATAL_STATUSES:
                raise Fatal(f"HTTP {e.status}: {e.message}") from None
            retryable = e.kind == "connection" or e.status in RETRY_STATUSES
            if not retryable or i == len(BACKOFF_S):
                return None, attempts
            wait = e.retry_after if e.retry_after is not None else BACKOFF_S[i] * (0.75 + 0.5 * random.random())
            stop.wait(wait)
    return None, attempts


# ------------------------------------------------------------------ the attempts to judge
def load_attempts(a) -> List[dict]:
    ids = None
    if a.ids_file:
        ids = [x.strip() for x in Path(a.ids_file).read_text(encoding="utf-8").splitlines() if x.strip()]
    out, problems = [], []
    seen = set()
    for spec in a.arm or DEFAULT_ARMS:
        runs_s, _, agent = spec.rpartition(":")
        runs = Path(runs_s)
        if not runs_s or not agent or not (runs / "results.csv").is_file():
            sys.exit(f"[jev] --arm {spec}: expected <runs folder>:<agent> with a results.csv in the folder")
        if agent in seen:
            sys.exit(f"[jev] agent name {agent} appears twice")
        seen.add(agent)
        with open(runs / "results.csv", encoding="utf-8", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if r.get("agent") == agent]
        if not rows:
            sys.exit(f"[jev] {runs}/results.csv has no rows for agent {agent}")
        by_id = {r["vuln_id"]: r for r in rows}
        for vid in (ids if ids is not None else sorted(by_id)):
            if vid not in by_id:
                problems.append(f"{agent}/{vid}: not in {runs}/results.csv")
                continue
            row = by_id[vid]
            att = {"agent": agent, "vuln_id": vid, "runs": str(runs), "dir": runs / agent / vid,
                   "csv_patch_sha256": row.get("patch_sha256") or "", "has_patch": False}
            patch_p = att["dir"] / "patch.diff"
            rec = read_json(att["dir"] / "llm_response.json")
            if row.get("diff_extracted") == "True":
                if rec is None or not patch_p.is_file():
                    problems.append(f"{agent}/{vid}: results.csv reports a patch but the frozen files are missing")
                    continue
                raw = patch_p.read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                if att["csv_patch_sha256"] and sha != att["csv_patch_sha256"]:
                    problems.append(f"{agent}/{vid}: patch.diff does not match the sha256 frozen in results.csv")
                    continue
                vuln_dir = Path(a.workspaces) / vid / "vulnerable"
                if not vuln_dir.is_dir():
                    problems.append(f"{agent}/{vid}: {vuln_dir} is missing")
                    continue
                att.update(has_patch=bool(raw.strip()), patch=raw.decode("utf-8", "replace"), patch_sha256=sha,
                           hint=rec.get("hint_text") or "", vuln_dir=vuln_dir)
            out.append(att)
    if problems:
        for p in problems[:20]:
            print("[jev] [!] " + p)
        sys.exit(f"[jev] {len(problems)} problem(s) with the frozen data: nothing was called")
    return out


def record_path(out: Path, att: dict) -> Path:
    return out / att["agent"] / f"{att['vuln_id']}.json"


def base_record(att: dict, mock: bool) -> dict:
    return {"schema": SCHEMA, "agent": att["agent"], "vuln_id": att["vuln_id"], "runs": att["runs"],
            "mock": mock, "question_sha256": QUESTION_SHA256, "patch_sha256": att.get("patch_sha256")}


def judge_one(a, tr: Any, att: dict, stop: threading.Event) -> str:
    """Writes the record of one attempt and returns its status."""
    path = record_path(a.out, att)
    rec = base_record(att, a.mock)
    if not att["has_patch"]:
        rec.update(status="no_patch", recorded_at_utc=utc_now())
        write_json(path, rec)
        return "no_patch"
    state, window, chars = fit_state(att["vuln_dir"], att["hint"], att["patch"], a.max_state_chars)
    if state is None:
        rec.update(status="too_large", state_chars=chars, recorded_at_utc=utc_now())
        write_json(path, rec)
        return "too_large"
    state_sha = hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    rec.update(state_sha256=state_sha, state_chars=chars, window_lines=window)
    old = read_json(path)
    if (old and old.get("status") == "ok" and old.get("state_sha256") == state_sha
            and old.get("question_sha256") == QUESTION_SHA256 and bool(old.get("mock")) == a.mock):
        return "kept"
    if a.dry_run:
        return "dry"
    write_json(a.out / "states" / att["agent"] / f"{att['vuln_id']}.json", state)
    started = utc_now()
    ans, attempts = call_with_retries(tr, state, a.model, stop)
    if ans is None and stop.is_set():
        return "stopped"
    rec.update(model_requested=a.model, transport=tr.name, attempts=attempts, requested_at_utc=started,
               recorded_at_utc=utc_now())
    if ans is None:
        last = attempts[-1] if attempts else {}
        rec.update(status="error", error_kind=last.get("kind"), http_status=last.get("http_status"),
                   error=last.get("message"))
        write_json(path, rec)
        return "error"
    rec.update(status="ok", p_yes=ans["noul"], model_reported=ans["model"], input_tokens=ans["input_tokens"],
               output_tokens=ans["output_tokens"], request_id=ans["request_id"])
    write_json(path, rec)
    return "ok"


# ------------------------------------------------------------------ modes
def probe(a) -> int:
    tr = make_transport(a)
    log(f"transport: {tr.name} ({tr.version})")
    try:
        models = tr.models()
        log("models offered: " + ", ".join(f"{m.get('name')} ({m.get('release_date')})" for m in models))
        tiny = {"vulnerable_code": [{"file": "app.py", "total_lines": 1, "excerpts": [
                    {"lines": "1-1", "text": "    1 | data = yaml.load(text)"}]}],
                "vulnerability_location": "- app.py: lines 1",
                "candidate_patch": "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-data = yaml.load(text)\n"
                                   "+data = yaml.safe_load(text)\n"}
        ans = tr.ask(tiny, a.model)
        log(f"tiny call: ok, model reported {ans['model']}, {ans['input_tokens']} input tokens "
            f"(the answer itself is not shown: it is not data of the study)")
        filler = "x = 1  # filler line of a size test, not real code\n" * (a.max_state_chars // 50)
        big = dict(tiny, vulnerable_code=[{"file": "filler.py", "total_lines": 1, "excerpts": [
            {"lines": "1-1", "text": filler[:a.max_state_chars - 600]}]}])
        try:
            ans = tr.ask(big, a.model)
            log(f"size test ({a.max_state_chars} characters): ACCEPTED, {ans['input_tokens']} input tokens")
        except CallError as e:
            if e.status in FATAL_STATUSES:
                raise
            log(f"size test ({a.max_state_chars} characters): REJECTED (HTTP {e.status}: {e.message})")
            log("do not start the run: report this line; the state size is lowered before any real answer")
            return 2
    except CallError as e:
        if e.status in FATAL_STATUSES:
            log(f"[!] the key was rejected or the account has no credit (HTTP {e.status}): {e.message}")
            return 3
        log(f"[!] the probe failed ({e.kind}, HTTP {e.status}): {e.message}")
        return 2
    log("PROBE OK")
    return 0


def run(a) -> int:
    attempts = load_attempts(a)
    manifest_p = a.out / "jev_run.json"
    old = read_json(manifest_p)
    if old and not a.dry_run:
        if bool(old.get("mock")) != a.mock:
            sys.exit(f"[jev] {a.out} already holds a {'simulated' if old.get('mock') else 'real'} run: "
                     f"use another --out")
        if old.get("question_sha256") != QUESTION_SHA256 or old.get("max_state_chars") != a.max_state_chars:
            sys.exit(f"[jev] {a.out} was made with another question or state size: use another --out")
    expected = [{"agent": t["agent"], "vuln_id": t["vuln_id"]} for t in attempts]
    with_patch = [t for t in attempts if t["has_patch"]]
    log(f"{len(attempts)} attempts in {len({t['agent'] for t in attempts})} arm(s); {len(with_patch)} with a patch")

    if a.dry_run:
        sizes, windows, too_large = [], {}, 0
        for t in with_patch:
            state, w, chars = fit_state(t["vuln_dir"], t["hint"], t["patch"], a.max_state_chars)
            if state is None:
                too_large += 1
                continue
            sizes.append(chars)
            windows[w] = windows.get(w, 0) + 1
        sizes.sort()
        tok = sum(sizes) / 3.5
        log(f"states built: {len(sizes)}; too large even with no context: {too_large}")
        if sizes:
            log(f"characters per state: median {sizes[len(sizes) // 2]}, max {sizes[-1]}, total {sum(sizes)}")
            log("context kept around each range (lines: states): "
                + ", ".join(f"{w}: {n}" for w, n in sorted(windows.items(), reverse=True)))
            log(f"rough cost: {tok / 1e6:.2f} M input tokens x {PRICE_USD_PER_M_INPUT} USD = "
                f"{tok / 1e6 * PRICE_USD_PER_M_INPUT:.2f} USD (estimate; the run records the real count)")
        log("DRY RUN: nothing was called, nothing was written")
        return 0

    tr = make_transport(a)
    manifest = {
        "schema": SCHEMA, "mock": a.mock, "arms": a.arm or DEFAULT_ARMS, "workspaces": str(a.workspaces),
        "ids_file": a.ids_file, "expected": expected, "model_requested": a.model, "transport": tr.name,
        "transport_version": tr.version, "question_name": QUESTION_NAME, "question": QUESTION,
        "question_sha256": QUESTION_SHA256, "max_state_chars": a.max_state_chars, "windows": list(WINDOWS),
        "price_usd_per_m_input": PRICE_USD_PER_M_INPUT,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "started_at_utc": (old or {}).get("started_at_utc") or utc_now(),
        "launches": (old or {}).get("launches", 0) + 1, "finished": False,
    }
    write_json(manifest_p, manifest)
    log(f"transport: {tr.name} ({tr.version}); model requested: {a.model}; out: {a.out}"
        + ("  [SIMULATED]" if a.mock else ""))

    stop = threading.Event()
    fatal: List[str] = []
    counts: Dict[str, int] = {}
    lock = threading.Lock()

    def work(t: dict) -> None:
        if stop.is_set():
            return
        try:
            status = judge_one(a, tr, t, stop)
        except Fatal as e:
            stop.set()
            with lock:
                fatal.append(str(e))
            return
        with lock:
            counts[status] = counts.get(status, 0) + 1
            done = sum(counts.values())
            if done % 25 == 0 or done == len(attempts):
                log(f"  {done}/{len(attempts)} " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))

    with ThreadPoolExecutor(max_workers=max(1, a.concurrency)) as ex:
        list(ex.map(work, attempts))

    # final tally from the records on disk (covers earlier launches too)
    tally: Dict[str, int] = {}
    models, tokens, missing = set(), 0, 0
    for t in attempts:
        r = read_json(record_path(a.out, t))
        if r is None:
            missing += 1
            continue
        tally[r["status"]] = tally.get(r["status"], 0) + 1
        if r["status"] == "ok":
            models.add(r.get("model_reported"))
            tokens += r.get("input_tokens") or 0
    manifest.update(
        finished=(missing == 0 and not fatal), finished_at_utc=utc_now(), records=tally, missing=missing,
        models_reported=sorted(str(m) for m in models), input_tokens_total=tokens,
        cost_usd_list_price=round(tokens / 1e6 * PRICE_USD_PER_M_INPUT, 4))
    write_json(manifest_p, manifest)
    log("records: " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())) + f"; without a record: {missing}")
    log(f"input tokens: {tokens} (list price {manifest['cost_usd_list_price']} USD); "
        f"model(s) reported: {', '.join(manifest['models_reported']) or 'none'}")
    if len(models) > 1:
        log("[!] more than one model answered in this run: it is written in jev_run.json and must be reported")
    if fatal:
        log(f"[!] STOPPED: the key was rejected or the account has no credit ({fatal[0]})")
        log("    nothing is damaged: fix the key or the credit and relaunch the same command")
        return 3
    if missing or tally.get("error"):
        log(f"[!] {tally.get('error', 0)} call(s) failed after the retries: relaunch the same command; "
            f"only those are repeated")
        return 2
    log("[fin jev] every expected attempt has a final record; no metric was computed here")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Ask JEV whether each frozen patch repairs its vulnerability.")
    ap.add_argument("--arm", action="append", help="<runs folder>:<agent>; repeatable")
    ap.add_argument("--workspaces", type=Path, default=ROOT / "workspaces")
    ap.add_argument("--ids-file", help="judge only these cases (one id per line)")
    ap.add_argument("--out", type=Path, help="folder for the records, e.g. runs/jev/cal1")
    ap.add_argument("--model", default=os.environ.get("TYPESAFE_DEFAULT_MODEL") or DEFAULT_MODEL)
    ap.add_argument("--transport", choices=["auto", "sdk", "http"], default="auto")
    ap.add_argument("--base-url")
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--max-state-chars", type=int, default=MAX_STATE_CHARS)
    ap.add_argument("--probe", action="store_true", help="check the key, list models, one tiny call, one size test")
    ap.add_argument("--dry-run", action="store_true", help="build every state and print sizes; call nothing")
    ap.add_argument("--mock", action="store_true", help="simulated answers, to test the flow only")
    a = ap.parse_args()
    if a.probe:
        return probe(a)
    if not a.out:
        ap.error("--out is required (except with --probe)")
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
