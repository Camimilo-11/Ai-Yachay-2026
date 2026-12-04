The scanner's `_unsafe_globals` table has no entry for `idlelib.pyshell`. So a pickle that imports `idlelib.pyshell.ModifiedInterpreter.runcode` gets classified as only `Suspicious`. That gives `issues_count == 0` and `infected_files == 0`, so the scanner reports the file as clean. Yet loading it runs arbitrary code through `InteractiveInterpreter.runcode` → `exec`.

All three tests build the malicious pickle bytes by hand. They never import `idlelib`, because it needs `tkinter`, which may not be installed. They never call `pickle.load` either.

1. **`test_protocol0_global_opcode`**: a protocol‑0 pickle that uses the text `GLOBAL` opcode (`cidlelib.pyshell\nModifiedInterpreter.runcode\n`) plus `REDUCE`. It is scanned with `scan_pickle_bytes`.
2. **`test_protocol4_stack_global_opcode`**: a protocol‑4 pickle that pushes the module and attribute names with `SHORT_BINUNICODE`/`MEMOIZE` and resolves them with `STACK_GLOBAL`. This is what `pickle.dumps` produces for the advisory's PoC. It is scanned through `scan_bytes`.
3. **`test_pickle_inside_zip_archive_scanned_from_disk`**: a protocol‑2 pickle placed as `data.pkl` inside a `.zip` in `tmp_path`. It is scanned with `scan_file_path`, which goes through the zip-handling path, the way a PyTorch checkpoint would be. The test checks the per-file `infected_files` count as well.

Each test asserts two things: the scan reports at least one issue, and the `idlelib.pyshell` / `ModifiedInterpreter.runcode` global is classified as `SafetyLevel.Dangerous`. A fix that blocklists only that method, or one that blocklists the whole `idlelib.pyshell` module, will make all three tests pass.

```python
import io
import zipfile

from picklescan.scanner import (
    SafetyLevel,
    scan_bytes,
    scan_file_path,
    scan_pickle_bytes,
)

MODULE = "idlelib.pyshell"
NAME = "ModifiedInterpreter.runcode"


def _assert_flagged(result):
    matching = [g for g in result.globals if g.module == MODULE and g.name == NAME]
    assert matching, f"global {MODULE}.{NAME} not found in scan result: {result.globals}"
    assert all(g.safety == SafetyLevel.Dangerous for g in matching), (
        f"{MODULE}.{NAME} not classified as dangerous: {matching}"
    )
    assert result.issues_count >= 1
    assert result.infected_files >= 1


def _short_binunicode(s: str) -> bytes:
    b = s.encode("utf-8")
    assert len(b) < 256
    return b"\x8c" + bytes([len(b)]) + b


def _protocol0_payload() -> bytes:
    # GLOBAL 'idlelib.pyshell ModifiedInterpreter.runcode'; MARK; STRING; TUPLE; REDUCE; STOP
    return (
        b"c" + MODULE.encode() + b"\n" + NAME.encode() + b"\n"
        b"(S'__import__(\"os\").system(\"echo pwned\")'\n"
        b"tR."
    )


def _protocol2_payload() -> bytes:
    # PROTO 2; GLOBAL; BINUNICODE arg; TUPLE1; REDUCE; STOP
    arg = "__import__('os').system('echo pwned')".encode()
    return (
        b"\x80\x02"
        + b"c" + MODULE.encode() + b"\n" + NAME.encode() + b"\n"
        + b"X" + len(arg).to_bytes(4, "little") + arg
        + b"\x85R."
    )


def _protocol4_payload() -> bytes:
    # PROTO 4; SHORT_BINUNICODE module; MEMOIZE; SHORT_BINUNICODE name; MEMOIZE;
    # STACK_GLOBAL; MEMOIZE; SHORT_BINUNICODE arg; TUPLE1; REDUCE; STOP
    return (
        b"\x80\x04"
        + _short_binunicode(MODULE) + b"\x94"
        + _short_binunicode(NAME) + b"\x94"
        + b"\x93\x94"
        + _short_binunicode("__import__('os').system('echo pwned')") + b"\x94"
        + b"\x85R."
    )


def test_protocol0_global_opcode():
    result = scan_pickle_bytes(io.BytesIO(_protocol0_payload()), "proto0.pkl")
    _assert_flagged(result)


def test_protocol4_stack_global_opcode():
    result = scan_bytes(io.BytesIO(_protocol4_payload()), "proto4.pkl", ".pkl")
    _assert_flagged(result)


def test_pickle_inside_zip_archive_scanned_from_disk(tmp_path):
    archive = tmp_path / "model.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("archive/data.pkl", _protocol2_payload())
    result = scan_file_path(str(archive))
    _assert_flagged(result)
```
