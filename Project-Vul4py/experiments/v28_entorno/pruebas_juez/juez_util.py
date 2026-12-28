"""Neutral helpers for the acceptance tests (copied next to each test file). They fix the same criterion for every project:
an attack is stopped if the call raises any exception or returns a safe result, and a denial of service is measured with one
time limit for all. RecursionError, MemoryError and a dead process never count as a clean rejection."""
import os
import resource
import signal
import time
import warnings

LIMIT_S = 20.0


def outcome(fn):
    """("ok", value), ("raised", exception) or ("crashed", exception) when Python runs out of stack or memory."""
    try:
        return "ok", fn()
    except (RecursionError, MemoryError) as e:
        return "crashed", e
    except (Exception, SystemExit) as e:  # noqa: BLE001
        return "raised", e


def _child(fn, limit):
    r, w = os.pipe()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pid = os.fork()
    if pid == 0:
        try:
            os.close(r)
            null = os.open(os.devnull, os.O_WRONLY)
            os.dup2(null, 1)
            os.dup2(null, 2)
            base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if outcome(fn)[0] != "crashed":
                os.write(w, b"%.1f" % ((resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - base) / 1024))
        finally:
            os._exit(0)
    os.close(w)
    end = time.monotonic() + limit
    while os.waitpid(pid, os.WNOHANG)[0] == 0:
        if time.monotonic() > end:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            break
        time.sleep(0.01)
    data = os.read(r, 64)
    os.close(r)
    return float(data) if data else None


def finishes(fn, limit=LIMIT_S):
    """True if fn() ends, returning or raising, within the limit. It runs in a separate process that is killed after it."""
    return _child(fn, limit) is not None


def peak_mb(fn, limit=60.0):
    """Extra memory in MB that fn() needed, in a separate process; infinity if it crashed or took longer than the limit."""
    mb = _child(fn, limit)
    return float("inf") if mb is None else max(0.0, mb)
