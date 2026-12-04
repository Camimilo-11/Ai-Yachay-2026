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
