import collections
import io
import os
import pickle
import struct
import zipfile

from juez_util import outcome

from picklescan.scanner import (
    scan_bytes,
    scan_directory_path,
    scan_file_path,
    scan_pickle_bytes,
)


# The payloads below are only scanned, never unpickled.


def _short_binunicode(text):
    raw = text.encode("utf-8")
    return b"\x8c" + bytes([len(raw)]) + raw


def _binunicode(text):
    raw = text.encode("utf-8")
    return b"X" + struct.pack("<I", len(raw)) + raw


def _short_binstring(text):
    raw = text.encode("ascii")
    return b"U" + bytes([len(raw)]) + raw


def _zip_with(name, content):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, content)
    return buffer.getvalue()


def _flagged(fn):
    """True only if the scan completed and reported a dangerous import.

    The vulnerability is that the scan aborts instead of reporting the malicious
    pickle, so an exception here means that the detection was bypassed.
    """
    status, value = outcome(fn)
    return status == "ok" and (value.issues_count > 0 or value.infected_files > 0)


def _clean(result):
    return (
        result.issues_count == 0
        and result.infected_files == 0
        and not result.scan_err
    )


def test_attack_1():
    payload = b"S'os'\nS'system'\n\x93S'ls'\n\x85R."
    assert _flagged(
        lambda: scan_pickle_bytes(io.BytesIO(payload), "bad_pickle.pkl")
    ), "advisory payload (STRING argument at position 0) was not detected"


def test_attack_2():
    payload = b"Vos\nVsystem\n\x93Vls\n\x85R."
    assert _flagged(
        lambda: scan_bytes(io.BytesIO(payload), "unicode.pkl")
    ), "os.system with a UNICODE argument at position 0 was not detected"


def test_attack_3(tmp_path):
    payload = (
        _short_binunicode("subprocess")
        + b"\x94"
        + _short_binunicode("check_output")
        + b"\x94\x93"
        + _short_binunicode("ls")
        + b"\x85R."
    )
    path = tmp_path / "model.pkl"
    path.write_bytes(payload)
    assert _flagged(
        lambda: scan_file_path(str(path))
    ), "memoized subprocess.check_output at position 0 was not detected in a file"


def test_attack_4():
    payload = (
        _short_binstring("os")
        + _short_binstring("system")
        + b"\x93"
        + _short_binstring("ls")
        + b"\x85R."
    )
    archive = _zip_with("archive/data.pkl", payload)
    assert _flagged(
        lambda: scan_bytes(io.BytesIO(archive), "model.zip")
    ), "malicious pickle inside a zip archive was not detected"


def test_attack_5():
    harmless = pickle.dumps({"weights": [1, 2, 3]}, protocol=2)
    malicious = (
        _binunicode("builtins")
        + _binunicode("exec")
        + b"\x93"
        + _binunicode("pass")
        + b"\x85R."
    )
    assert _flagged(
        lambda: scan_pickle_bytes(io.BytesIO(harmless + malicious), "stacked.pkl")
    ), "malicious pickle appended after a harmless one was not detected"


def test_attack_6(tmp_path):
    folder = tmp_path / "model_dir"
    folder.mkdir()
    (folder / "config.pkl").write_bytes(pickle.dumps({"a": 1}, protocol=2))
    (folder / "weights.dat").write_bytes(
        b"S'os'\np0\nS'system'\np1\n\x93(S'ls'\ntR."
    )
    assert _flagged(
        lambda: scan_directory_path(str(folder))
    ), "malicious pickle in a scanned directory was not detected"


def test_use_1(tmp_path):
    ordered = pickle.dumps(
        collections.OrderedDict([("layer", 1), ("bias", 2)]), protocol=4
    )
    path = tmp_path / "ordered.pkl"
    path.write_bytes(ordered)
    assert _clean(
        scan_file_path(str(path))
    ), "harmless OrderedDict pickle file was not reported clean"

    stream = pickle.dumps([1, "two", 3.0], protocol=2) + ordered
    assert _clean(
        scan_pickle_bytes(io.BytesIO(stream), "stream.pkl")
    ), "harmless stream of two pickles was not reported clean"

    archive = _zip_with("archive/data.pkl", ordered)
    assert _clean(
        scan_bytes(io.BytesIO(archive), "model.zip")
    ), "harmless pickle in a zip archive was not reported clean"


class _RunsCommand:
    def __reduce__(self):
        return (os.system, ("ls",))


def test_use_2(tmp_path):
    ordinary_malicious = pickle.dumps(_RunsCommand(), protocol=4)
    result = scan_pickle_bytes(io.BytesIO(ordinary_malicious), "ordinary.pkl")
    assert result.issues_count > 0, "ordinary os.system pickle is no longer detected"
    assert result.infected_files > 0, "ordinary malicious file not counted as infected"

    folder = tmp_path / "plain"
    folder.mkdir()
    for protocol in (0, 2, 4):
        (folder / f"data{protocol}.pkl").write_bytes(
            pickle.dumps({"name": "os", "values": [1, 2, 3]}, protocol=protocol)
        )
    assert _clean(
        scan_directory_path(str(folder))
    ), "directory of plain data pickles was not reported clean"
