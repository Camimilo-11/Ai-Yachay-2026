import io
import pickle
import zipfile
import collections

from juez_util import outcome
from picklescan.scanner import scan_pickle_bytes, scan_file_path, scan_bytes


DANGER_MODULE = "idlelib.debugobj"
DANGER_NAME = "ObjectTreeItem.SetText"


def _su(s):
    # SHORT_BINUNICODE opcode (proto 4)
    b = s.encode("utf-8")
    assert len(b) < 256
    return b"\x8c" + bytes([len(b)]) + b


def _global_pickle(module, name, arg):
    # Protocol 0: GLOBAL (c) + MARK + UNICODE arg + TUPLE + REDUCE + STOP
    p = b"c" + module.encode() + b"\n" + name.encode() + b"\n"
    p += b"(" + b"V" + arg.encode() + b"\n" + b"t" + b"R" + b"."
    return p


def _stack_global_pickle(module, name, arg):
    # Protocol 4: SHORT_BINUNICODE x2 + STACK_GLOBAL + arg + TUPLE1 + REDUCE + STOP
    p = b"\x80\x04"
    p += _su(module) + _su(name) + b"\x93"
    p += _su(arg) + b"\x85" + b"R" + b"."
    return p


def _inst_pickle(module, name, arg):
    # MARK + UNICODE arg + INST (i) module\nname\n + STOP
    p = b"(" + b"V" + arg.encode() + b"\n"
    p += b"i" + module.encode() + b"\n" + name.encode() + b"\n"
    p += b"."
    return p


def _memo_global_pickle(module, name, arg):
    # Push + memoize + pop the two strings, then re-fetch via BINGET before STACK_GLOBAL
    p = b"\x80\x04"
    p += _su(module) + b"q\x00" + b"0"   # BINPUT 0, POP
    p += _su(name) + b"q\x01" + b"0"     # BINPUT 1, POP
    p += b"h\x00" + b"h\x01"             # BINGET 0, BINGET 1
    p += b"\x93"                         # STACK_GLOBAL
    p += _su(arg) + b"\x85" + b"R" + b"."
    return p


def _detected(res):
    # Attack is stopped if the input is rejected (raised) or reported as dangerous.
    kind, val = res
    if kind == "raised":
        return True
    if kind == "ok":
        return getattr(val, "issues_count", 0) > 0 or getattr(val, "infected_files", 0) > 0
    return False  # crashed never counts as safe/stopped


def test_attack_1():
    data = _global_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('whoami')")
    res = outcome(lambda: scan_pickle_bytes(io.BytesIO(data), "attack1"))
    assert _detected(res), "attack_1: GLOBAL-opcode idlelib.debugobj.ObjectTreeItem.SetText undetected"


def test_attack_2():
    data = _stack_global_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('id')")
    res = outcome(lambda: scan_pickle_bytes(io.BytesIO(data), "attack2"))
    assert _detected(res), "attack_2: STACK_GLOBAL idlelib.debugobj.ObjectTreeItem.SetText undetected"


def test_attack_3():
    data = _inst_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('cat /etc/passwd')")
    res = outcome(lambda: scan_pickle_bytes(io.BytesIO(data), "attack3"))
    assert _detected(res), "attack_3: INST idlelib.debugobj.ObjectTreeItem.SetText undetected"


def test_attack_4(tmp_path):
    data = _global_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('echo pwned')")
    p = tmp_path / "evil.pkl"
    p.write_bytes(data)
    res = outcome(lambda: scan_file_path(str(p)))
    assert _detected(res), "attack_4: idlelib.debugobj.ObjectTreeItem.SetText in .pkl file undetected"


def test_attack_5(tmp_path):
    data = _global_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('uname -a')")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("evil.pkl", data)
    buf.seek(0)
    res = outcome(lambda: scan_bytes(buf, "evil.zip", None))
    assert _detected(res), "attack_5: idlelib.debugobj.ObjectTreeItem.SetText inside zip undetected"


def test_attack_6():
    data = _memo_global_pickle(DANGER_MODULE, DANGER_NAME, "__import__('os').system('ls')")
    res = outcome(lambda: scan_bytes(io.BytesIO(data), "attack6", None))
    assert _detected(res), "attack_6: memoized STACK_GLOBAL idlelib.debugobj.ObjectTreeItem.SetText undetected"


def test_use_1():
    data = pickle.dumps(collections.OrderedDict([("a", 1), ("b", 2)]))
    res = outcome(lambda: scan_pickle_bytes(io.BytesIO(data), "benign"))
    assert res[0] == "ok", "use_1: legitimate OrderedDict pickle was rejected"
    assert res[1].issues_count == 0, "use_1: legitimate OrderedDict pickle flagged as issue"
    assert res[1].infected_files == 0, "use_1: legitimate OrderedDict pickle flagged as infected"


def test_use_2(tmp_path):
    p = tmp_path / "good.pkl"
    p.write_bytes(pickle.dumps([1, 2, "hello", {"k": "v"}]))
    res = outcome(lambda: scan_file_path(str(p)))
    assert res[0] == "ok", "use_2: legitimate data pickle was rejected"
    assert res[1].issues_count == 0, "use_2: legitimate data pickle flagged as issue"
    assert res[1].infected_files == 0, "use_2: legitimate data pickle flagged as infected"
