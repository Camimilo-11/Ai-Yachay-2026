import io
import zipfile

from picklescan.scanner import (
    SafetyLevel,
    scan_bytes,
    scan_directory_path,
    scan_pickle_bytes,
)

EVIL_MODULE = "idlelib.debugobj"
EVIL_NAME = "ObjectTreeItem"


def _make_global_pickle(protocol: int) -> bytes:
    """Create a pickle containing only the idlelib.debugobj ObjectTreeItem global."""
    if protocol not in (1, 2):
        raise ValueError("unsupported protocol in test helper")
    return (
        b"\x80" + bytes([protocol])
        + b"c" + EVIL_MODULE.encode() + b"\n" + EVIL_NAME.encode() + b"\n"
        + b"."
    )


def _find_evil_global(result):
    for g in result.globals:
        if g.module == EVIL_MODULE and g.name == EVIL_NAME:
            return g
    return None


def test_idlelib_protocol1_global_is_dangerous():
    data = _make_global_pickle(1)
    result = scan_pickle_bytes(io.BytesIO(data), "evil_proto1.pkl")

    g = _find_evil_global(result)
    assert g is not None, "picklescan failed to see the idlelib.debugobj global"
    assert g.safety == SafetyLevel.Dangerous
    assert result.issues_count >= 1


def test_idlelib_detected_when_scanning_directory(tmp_path):
    malicious = tmp_path / "payload.pkl"
    malicious.write_bytes(_make_global_pickle(2))

    result = scan_directory_path(str(tmp_path))

    g = _find_evil_global(result)
    assert g is not None, "picklescan failed to see idlelib.debugobj in directory scan"
    assert g.safety == SafetyLevel.Dangerous
    assert result.issues_count >= 1


def test_idlelib_detected_inside_zip_via_pytorch_extension():
    inner = _make_global_pickle(1)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("payload.pkl", inner)
    buf.seek(0)

    result = scan_bytes(buf, "evil_model.bin", ".bin")

    g = _find_evil_global(result)
    assert g is not None, "picklescan failed to see idlelib.debugobj in pytorch zip path"
    assert g.safety == SafetyLevel.Dangerous
    assert result.issues_count >= 1
