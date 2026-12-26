import io
import pickle
import struct
import zipfile
from collections import OrderedDict
from types import SimpleNamespace

from juez_util import outcome

from picklescan.scanner import (
    scan_bytes,
    scan_directory_path,
    scan_file_path,
    scan_pickle_bytes,
)

MODULE = b"idlelib.pyshell"
NAME = b"ModifiedInterpreter.runcode"
CODE = "__import__('os').system('whoami')"

PROTO4 = b"\x80\x04"
MEMOIZE = b"\x94"
STACK_GLOBAL = b"\x93"
REDUCE = b"R"
POP = b"0"
STOP = b"."


# --- helpers: the payloads are only ever scanned, never unpickled ---


def _short_str(raw):
    return b"\x8c" + bytes([len(raw)]) + raw


def _long_str(raw):
    return b"X" + struct.pack("<I", len(raw)) + raw


def _body(obj):
    # Protocol 3 has no frames: drop the 2-byte PROTO header and the final STOP
    # so that the opcodes can be embedded in a larger pickle.
    return pickle.dumps(obj, protocol=3)[2:-1]


def _fake_self():
    # The stand-in interpreter object from the advisory
    return SimpleNamespace(
        locals={},
        tkconsole=SimpleNamespace(
            executing=False,
            beginexecuting=str,
            canceled=False,
            closing=False,
            showtraceback=str,
            endexecuting=str,
            stderr=None,
            text=SimpleNamespace(),
            getvar=str,
        ),
        rpcclt=None,
        debugger=None,
        checklinecache=str,
        active_seq=None,
        showtraceback=str,
        canceled=False,
        closing=False,
    )


def _args():
    return _body((_fake_self(), CODE))


def _stack_global_payload():
    return (
        PROTO4
        + _short_str(MODULE)
        + MEMOIZE
        + _short_str(NAME)
        + MEMOIZE
        + STACK_GLOBAL
        + MEMOIZE
        + _args()
        + REDUCE
        + STOP
    )


def _global_payload():
    return PROTO4 + b"c" + MODULE + b"\n" + NAME + b"\n" + _args() + REDUCE + STOP


def _stopped(fn):
    """True if the scan rejected the input or reported a problem with it."""
    kind, value = outcome(fn)
    if kind == "raised":
        return True
    if kind == "crashed":
        return False
    return value.issues_count > 0 or bool(value.scan_err)


def _assert_clean(result, what):
    assert result.issues_count == 0, f"{what} was reported as dangerous"
    assert result.infected_files == 0, f"{what} was counted as infected"
    assert not result.scan_err, f"{what} could not be scanned"


# --- attacks ---


def test_attack_1():
    data = _stack_global_payload()
    assert _stopped(
        lambda: scan_pickle_bytes(io.BytesIO(data), "advisory.pkl")
    ), "advisory payload calling ModifiedInterpreter.runcode was not detected"


def test_attack_2(tmp_path):
    path = tmp_path / "model.pkl"
    path.write_bytes(_global_payload())
    assert _stopped(
        lambda: scan_file_path(str(path))
    ), "runcode imported with the GLOBAL opcode in a .pkl file was not detected"


def test_attack_3():
    data = (
        PROTO4
        + b"("
        + _body(_fake_self())
        + _body(CODE)
        + b"i"
        + MODULE
        + b"\n"
        + NAME
        + b"\n"
        + STOP
    )
    assert _stopped(
        lambda: scan_bytes(io.BytesIO(data), "inst.pkl")
    ), "runcode called through the INST opcode was not detected"


def test_attack_4(tmp_path):
    path = tmp_path / "checkpoint.pt"
    with zipfile.ZipFile(str(path), "w") as archive:
        archive.writestr("archive/data.pkl", _stack_global_payload())
        archive.writestr("archive/version", "3\n")
    assert _stopped(
        lambda: scan_file_path(str(path))
    ), "runcode payload inside a PyTorch zip checkpoint was not detected"


def test_attack_5(tmp_path):
    data = (
        PROTO4
        + _short_str(NAME)
        + MEMOIZE  # memo 0
        + POP
        + _short_str(MODULE)
        + MEMOIZE  # memo 1
        + POP
        + b"h\x01"  # BINGET 1: module
        + b"h\x00"  # BINGET 0: name
        + STACK_GLOBAL
        + _args()
        + REDUCE
        + STOP
    )
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    (model_dir / "weights.pkl").write_bytes(data)
    assert _stopped(
        lambda: scan_directory_path(str(model_dir))
    ), "runcode with its name recalled from the memo was not detected"


def test_attack_6():
    benign = pickle.dumps({"epoch": 3, "lr": 0.01}, protocol=4)
    malicious = (
        PROTO4
        + _long_str(MODULE)
        + _long_str(NAME)
        + STACK_GLOBAL
        + _args()
        + REDUCE
        + STOP
    )
    assert _stopped(
        lambda: scan_bytes(io.BytesIO(benign + malicious), "stream.pkl")
    ), "runcode payload placed after a harmless pickle was not detected"


# --- legitimate use ---


def test_use_1():
    model = OrderedDict(
        [
            ("layers", [1, 2, 3]),
            ("name", "small model"),
            ("params", {"lr": 0.01, "shuffle": True, "seed": None}),
        ]
    )
    for protocol in (2, 3, 4):
        data = pickle.dumps(model, protocol=protocol)
        _assert_clean(
            scan_pickle_bytes(io.BytesIO(data), "model.pkl"),
            f"ordinary protocol {protocol} pickle",
        )
        _assert_clean(
            scan_bytes(io.BytesIO(data), "model.pkl"),
            f"ordinary protocol {protocol} pickle",
        )


def test_use_2(tmp_path):
    # Same structure as torch.save({"weight": tensor}) on a state dict
    state_dict = (
        b"\x80\x02"
        + b"ccollections\nOrderedDict\n)R"
        + b"("
        + _long_str(b"weight")
        + b"ctorch._utils\n_rebuild_tensor_v2\n"
        + b"(("
        + _long_str(b"storage")
        + b"ctorch\nFloatStorage\n"
        + _long_str(b"0")
        + _long_str(b"cpu")
        + b"K\x02tQ"
        + b"K\x00K\x02\x85K\x01\x85\x89"
        + b"ccollections\nOrderedDict\n)R"
        + b"tRu."
    )
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    path = model_dir / "checkpoint.pt"
    with zipfile.ZipFile(str(path), "w") as archive:
        archive.writestr("archive/data.pkl", state_dict)
        archive.writestr("archive/data/0", struct.pack("<2f", 1.0, 2.0))
        archive.writestr("archive/version", "3\n")

    for result in (scan_file_path(str(path)), scan_directory_path(str(model_dir))):
        _assert_clean(result, "ordinary PyTorch checkpoint")
        assert result.scanned_files >= 1, "ordinary PyTorch checkpoint was not scanned"
