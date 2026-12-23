"""Acceptance tests: Fortran cpp #include must not read files outside the corpus."""
import json
import os

import graphify.extract as graphify_extract
from graphify.extractors.fortran import extract_fortran

from juez_util import outcome

# Lower case, because the extractor lower-cases Fortran identifiers.
TOKEN = "tok9f3a7c51e8b2d604"
HIDDEN = "hidden7b1e94c2solver"


def _layout(tmp_path):
    """Return (source dir inside the untrusted corpus, victim dir outside it)."""
    src = tmp_path / "corpus" / "src"
    src.mkdir(parents=True)
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "token.secret").write_text(TOKEN + "\n")
    (victim / "private.inc").write_text(
        "module " + HIDDEN + "\n"
        "implicit none\n"
        "integer :: n\n"
        "end module " + HIDDEN + "\n"
    )
    return src, victim


def _token_source(directive):
    """The advisory's leak.F90: the included text becomes the used module name."""
    return (
        "module m\n"
        "contains\n"
        "subroutine s\n"
        "use &\n"
        + directive + "\n"
        "end subroutine s\n"
        "end module m\n"
    )


def _plain_source(directive, before=""):
    """The included text is spliced in at the top level of the file."""
    return (
        before
        + directive + "\n"
        "module shown\n"
        "contains\n"
        "subroutine s\n"
        "end subroutine s\n"
        "end module shown\n"
    )


def _leaks(path, secret, extractor=extract_fortran):
    """True if extracting `path` puts `secret` anywhere in the result."""
    kind, value = outcome(lambda: extractor(path))
    assert kind != "crashed", "extractor crashed on a malicious include"
    if kind == "raised":
        return False
    return secret in json.dumps(value, default=str).lower()


def _labels(result):
    return [str(n.get("label", "")).lower() for n in result["nodes"]]


def _ids_for(result, name):
    return {
        n["id"] for n in result["nodes"] if name in str(n.get("label", "")).lower()
    }


def test_attack_1(tmp_path):
    src, victim = _layout(tmp_path)
    secret = (victim / "token.secret").resolve()
    f = src / "leak.F90"
    f.write_text(_token_source('#include "%s"' % secret))
    assert not _leaks(f, TOKEN), "absolute #include leaked a host file into the graph"


def test_attack_2(tmp_path):
    src, _victim = _layout(tmp_path)
    f = src / "leak.F"
    f.write_text(_token_source('#include "../../victim/token.secret"'))
    extractor = graphify_extract._DISPATCH[".F"]
    assert not _leaks(f, TOKEN, extractor), (
        "../ traversal #include leaked a file outside the corpus"
    )


def test_attack_3(tmp_path):
    src, victim = _layout(tmp_path)
    secret = (victim / "private.inc").resolve()
    spellings = {
        "angle": "#include <%s>" % secret,
        "tabs": '\t#\tinclude\t"%s"' % secret,
        "comment": '#include/**/"%s"' % secret,
        "continued": '#include \\\n"%s"' % secret,
    }
    leaked = []
    for name, directive in spellings.items():
        f = src / (name + ".F95")
        f.write_text(_plain_source(directive))
        if _leaks(f, HIDDEN):
            leaked.append(name)
    assert not leaked, "absolute include leaked a host file via: " + ", ".join(leaked)


def test_attack_4(tmp_path):
    src, victim = _layout(tmp_path)
    secret = (victim / "private.inc").resolve()
    f = src / "computed.F03"
    f.write_text(
        _plain_source("#include TARGET", before='#define TARGET "%s"\n' % secret)
    )
    assert not _leaks(f, HIDDEN), "macro-computed #include leaked a host file"


def test_attack_5(tmp_path):
    src, _victim = _layout(tmp_path)
    (src / "defs.inc").write_text('#include "../../victim/private.inc"\n')
    f = src / "nested.F08"
    f.write_text(_plain_source('#include "defs.inc"'))
    assert not _leaks(f, HIDDEN), (
        "in-repo include file pulled in a file outside the corpus"
    )


def test_attack_6(tmp_path):
    src, victim = _layout(tmp_path)
    os.symlink(str((victim / "private.inc").resolve()), str(src / "common.inc"))
    f = src / "linked.F90"
    f.write_text(_plain_source('#include "common.inc"'))
    assert not _leaks(f, HIDDEN), (
        "#include of an in-repo symlink leaked a file outside the corpus"
    )


def test_use_1(tmp_path):
    src = tmp_path / "corpus"
    src.mkdir()
    f = src / "solver.F90"
    f.write_text(
        "#define SOLVER_NAME fast_solver\n"
        "module physics\n"
        "contains\n"
        "subroutine SOLVER_NAME(x)\n"
        "real :: x\n"
        "x = 1.0\n"
        "end subroutine SOLVER_NAME\n"
        "#ifdef GRAPHIFY_TEST_UNDEFINED_MPI\n"
        "subroutine parallel_step()\n"
        "end subroutine parallel_step\n"
        "#else\n"
        "subroutine serial_step()\n"
        "end subroutine serial_step\n"
        "#endif\n"
        "end module physics\n"
    )
    result = extract_fortran(f)
    labels = _labels(result)
    assert not result.get("error"), "normal Fortran file was not extracted"
    assert any("physics" in x for x in labels), "module missing from the graph"
    assert any("fast_solver" in x for x in labels), "#define was not expanded"
    assert any("serial_step" in x for x in labels), "active #else branch missing"
    assert not any("parallel_step" in x for x in labels), (
        "inactive #ifdef branch was extracted"
    )


def test_use_2(tmp_path):
    src = tmp_path / "corpus"
    src.mkdir()
    body = (
        "module geometry\n"
        "contains\n"
        "subroutine helper()\n"
        "end subroutine helper\n"
        "subroutine driver()\n"
        "call helper()\n"
        "end subroutine driver\n"
        "end module geometry\n"
    )
    (src / "config.h").write_text("#define UNUSED_SETTING 1\n")
    upper = src / "upper.F90"
    upper.write_text('#include "config.h"\n' + body)
    lower = src / "lower.f90"
    lower.write_text(body)

    for f in (upper, lower):
        result = extract_fortran(f)
        assert not result.get("error"), "normal file was not extracted: " + f.name
        labels = _labels(result)
        assert any("geometry" in x for x in labels), "module missing: " + f.name
        helpers = _ids_for(result, "helper")
        drivers = _ids_for(result, "driver")
        assert helpers and drivers, "procedures missing: " + f.name
        assert any(
            e["relation"] == "calls"
            and e["source"] in drivers
            and e["target"] in helpers
            for e in result["edges"]
        ), "call edge missing: " + f.name
