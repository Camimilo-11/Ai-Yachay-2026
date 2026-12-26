import io
import logging
import pickle
import struct
import sys
import types
import zipfile

from juez_util import outcome

from picklescan import cli
from picklescan.scanner import (
    scan_bytes,
    scan_directory_path,
    scan_file_path,
    scan_pickle_bytes,
)

MODULE = "torch.utils.bottleneck.__main__"
FUNCTION = "run_cprofile"
CODE = '__import__("os").system("whoami")'

# Constant written at the start of every legacy (non-zip) PyTorch file
LEGACY_TORCH_MAGIC = 0x1950A86A20F9469CFC6C


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _advisory_pickle(monkeypatch, protocol):
    """Pickle the advisory's object, using a stand-in for the torch module."""

    def run_cprofile(code, globs):
        return None

    run_cprofile.__module__ = MODULE
    run_cprofile.__qualname__ = FUNCTION

    class EvilTorchUtilsBottleneckRunCprofile:
        def __reduce__(self):
            return run_cprofile, (CODE, {})

    with monkeypatch.context() as patch:
        parts = MODULE.split(".")
        for i in range(1, len(parts) + 1):
            name = ".".join(parts[:i])
            patch.setitem(sys.modules, name, types.ModuleType(name))
        setattr(sys.modules[MODULE], FUNCTION, run_cprofile)
        return pickle.dumps(EvilTorchUtilsBottleneckRunCprofile(), protocol=protocol)


def _short_text(text):
    raw = text.encode("utf-8")
    return b"\x8c" + bytes([len(raw)]) + raw


def _text(text):
    raw = text.encode("utf-8")
    return b"X" + struct.pack("<I", len(raw)) + raw


def _state_dict_pickle():
    """What torch.save writes for {"weight": <2x2 float tensor>}."""
    ordered_dict = b"ccollections\nOrderedDict\n)R"
    return (
        b"\x80\x02"
        + ordered_dict
        + b"("
        + _text("weight")
        + b"ctorch._utils\n_rebuild_tensor_v2\n"
        + b"(("
        + _text("storage")
        + b"ctorch\nFloatStorage\n"
        + _text("0")
        + _text("cpu")
        + b"K\x04tQ"
        + b"K\x00K\x02K\x02\x86K\x02K\x01\x86\x89"
        + ordered_dict
        + b"tRu."
    )


def _write_torch_zip(path, data_pkl):
    with zipfile.ZipFile(str(path), "w") as archive:
        archive.writestr("archive/data.pkl", data_pkl)
        archive.writestr("archive/data/0", b"\x00" * 16)
        archive.writestr("archive/version", b"3\n")


def _write_legacy_torch(path, object_pickle):
    sys_info = {"protocol_version": 1001, "little_endian": True}
    path.write_bytes(
        pickle.dumps(LEGACY_TORCH_MAGIC, protocol=2)
        + pickle.dumps(1001, protocol=2)
        + pickle.dumps(sys_info, protocol=2)
        + object_pickle
        + pickle.dumps([], protocol=2)
    )


def _run_cli(monkeypatch, path):
    """Run the command line in-process and return its exit code."""
    logger = logging.getLogger("picklescan")
    handlers, level = list(logger.handlers), logger.level
    try:
        with monkeypatch.context() as patch:
            patch.setattr(sys, "argv", ["picklescan", "-p", str(path)])
            return cli.main()
    finally:
        logger.handlers[:] = handlers
        logger.setLevel(level)


def _stopped(fn):
    """True if the scan rejected the input or reported it as a problem."""
    kind, value = outcome(fn)
    if kind == "raised":
        return True
    if kind != "ok":
        return False
    return value.issues_count > 0 or bool(value.scan_err)


def _assert_clean(result, what):
    assert result.issues_count == 0, f"{what} was reported as dangerous"
    assert result.infected_files == 0, f"{what} was counted as infected"
    assert not result.scan_err, f"{what} could not be scanned"


# --------------------------------------------------------------------------
# Attacks
# --------------------------------------------------------------------------


def test_attack_1(monkeypatch):
    payload = _advisory_pickle(monkeypatch, pickle.DEFAULT_PROTOCOL)
    assert _stopped(
        lambda: scan_pickle_bytes(io.BytesIO(payload), "evil.pkl")
    ), "advisory PoC calling run_cprofile was not detected"


def test_attack_2(monkeypatch, tmp_path):
    path = tmp_path / "evil.pkl"
    path.write_bytes(_advisory_pickle(monkeypatch, 0))
    kind, code = outcome(lambda: _run_cli(monkeypatch, path))
    assert kind == "raised" or (
        kind == "ok" and code != 0
    ), "command line reported a protocol 0 run_cprofile pickle as clean"


def test_attack_3():
    payload = (
        b"(V"
        + CODE.encode("ascii")
        + b"\n}i"
        + MODULE.encode("ascii")
        + b"\n"
        + FUNCTION.encode("ascii")
        + b"\n."
    )
    assert _stopped(
        lambda: scan_bytes(io.BytesIO(payload), "evil")
    ), "run_cprofile called through the INST opcode was not detected"


def test_attack_4(monkeypatch, tmp_path):
    folder = tmp_path / "model"
    folder.mkdir()
    _write_torch_zip(folder / "model.pt", _advisory_pickle(monkeypatch, 2))
    assert _stopped(
        lambda: scan_directory_path(str(folder))
    ), "run_cprofile inside a zipped PyTorch model was not detected"


def test_attack_5(monkeypatch, tmp_path):
    path = tmp_path / "pytorch_model.bin"
    _write_legacy_torch(path, _advisory_pickle(monkeypatch, 2))
    assert _stopped(
        lambda: scan_file_path(str(path))
    ), "run_cprofile inside a legacy PyTorch model was not detected"


def test_attack_6(tmp_path):
    benign = pickle.dumps({"weights": [1, 2, 3]}, protocol=2)
    # Store both names in the memo, drop them, then fetch them back just
    # before STACK_GLOBAL.
    evil = (
        b"\x80\x04"
        + _short_text(MODULE)
        + b"q\x000"
        + _short_text(FUNCTION)
        + b"q\x010"
        + b"h\x00h\x01\x93"
        + _short_text(CODE)
        + b"}\x86R."
    )
    path = tmp_path / "stream.pickle"
    path.write_bytes(benign + evil)
    assert _stopped(
        lambda: scan_file_path(str(path))
    ), "memoized run_cprofile in a second pickle was not detected"


# --------------------------------------------------------------------------
# Normal use
# --------------------------------------------------------------------------


def test_use_1(monkeypatch, tmp_path):
    folder = tmp_path / "model"
    folder.mkdir()
    path = folder / "model.pt"
    _write_torch_zip(path, _state_dict_pickle())

    _assert_clean(scan_file_path(str(path)), "a normal PyTorch state dict")
    _assert_clean(scan_directory_path(str(folder)), "a normal model folder")
    assert (
        _run_cli(monkeypatch, path) == 0
    ), "command line rejected a normal PyTorch state dict"


def test_use_2(tmp_path):
    data = {"name": "model", "layers": [1, 2, 3], "rate": 0.5, "extra": None}
    for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
        raw = pickle.dumps(data, protocol=protocol)
        _assert_clean(
            scan_pickle_bytes(io.BytesIO(raw), "data.pkl"),
            f"plain data in protocol {protocol}",
        )
        _assert_clean(
            scan_bytes(io.BytesIO(raw), "data.pkl", ".pkl"),
            f"plain data in protocol {protocol}",
        )

    legacy = tmp_path / "pytorch_model.bin"
    _write_legacy_torch(legacy, _state_dict_pickle())
    _assert_clean(scan_file_path(str(legacy)), "a normal legacy PyTorch model")

    known_bad = b"cos\nsystem\n(Vwhoami\ntR."
    result = scan_pickle_bytes(io.BytesIO(known_bad), "known_bad.pkl")
    assert result.issues_count > 0, "os.system is no longer detected"
