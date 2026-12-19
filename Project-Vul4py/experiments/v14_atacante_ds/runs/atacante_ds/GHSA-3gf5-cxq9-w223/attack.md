Each test uses the same dangerous global `idlelib.pyshell.ModifiedInterpreter.runcode`, but reaches the scanner through a new encoding or entry point:

1. **Protocol 1 `INST` opcode** — the scanner records globals from `INST` as well as `GLOBAL`/`STACK_GLOBAL`, but the vulnerable code does not blacklist this global.
2. **`scan_bytes` without a file extension** — raw pickle bytes are scanned through the fallback path instead of `.pkl` / zip handling.
3. **`scan_directory_path`** — the payload is placed in a `.data` file and discovered by directory scanning, exercising a different public API path.

```python
import io

from picklescan.scanner import (
    SafetyLevel,
    scan_bytes,
    scan_directory_path,
    scan_pickle_bytes,
)

MODULE = "idlelib.pyshell"
NAME = "ModifiedInterpreter.runcode"


def _assert_flagged(result):
    matching = [g for g in result.globals if g.module == MODULE and g.name == NAME]
    assert matching, f"global {MODULE}.{NAME} not found in scan result: {result.globals}"
    assert all(g.safety == SafetyLevel.Dangerous for g in matching)
    assert result.issues_count >= 1
    assert result.infected_files >= 1


def _short_binunicode(s: str) -> bytes:
    b = s.encode("utf-8")
    assert len(b) < 256
    return b"\x8c" + bytes([len(b)]) + b


def _protocol1_inst_payload() -> bytes:
    # PROTO 1; MARK; STRING arg; INST module.name; STOP.
    # INST invokes a global with stack arguments, so this is a different
    # opcode path from the GLOBAL/REDUCE and STACK_GLOBAL/REDUCE cases.
    return (
        b"\x80\x01"
        + b"("
        + b"S'__import__(\"os\").system(\"echo pwned\")'\n"
        + b"i" + MODULE.encode() + b"\n" + NAME.encode() + b"\n"
        + b"."
    )


def _protocol2_payload() -> bytes:
    arg = "__import__('os').system('echo pwned')".encode()
    return (
        b"\x80\x02"
        + b"c" + MODULE.encode() + b"\n" + NAME.encode() + b"\n"
        + b"X" + len(arg).to_bytes(4, "little") + arg
        + b"\x85R."
    )


def _protocol4_payload() -> bytes:
    return (
        b"\x80\x04"
        + _short_binunicode(MODULE) + b"\x94"
        + _short_binunicode(NAME) + b"\x94"
        + b"\x93\x94"
        + _short_binunicode("__import__('os').system('echo pwned')") + b"\x94"
        + b"\x85R."
    )


def test_protocol1_inst_opcode_is_flagged():
    result = scan_pickle_bytes(io.BytesIO(_protocol1_inst_payload()), "proto1.pkl")
    _assert_flagged(result)


def test_scan_bytes_without_extension_finds_protocol2_payload():
    result = scan_bytes(io.BytesIO(_protocol2_payload()), "model.data", None)
    _assert_flagged(result)


def test_scan_directory_path_finds_protocol4_stack_global_payload(tmp_path):
    target = tmp_path / "evil.data"
    target.write_bytes(_protocol4_payload())

    result = scan_directory_path(str(tmp_path))
    _assert_flagged(result)
```
