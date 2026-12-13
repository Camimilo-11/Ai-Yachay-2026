"""modo_b_fable.py -- modo_b.py sin cambios, con el formato del parche reparado en cada ronda (prereg/decisiones_modo_b_fable.txt).

Si el parche de una ronda no aplica, se pasa por patch_fix.normalize (reubica cada bloque sin usar conteos ni numeros
de linea y sin inventar codigo) y se evalua el parche normalizado con el mismo arnes y oraculo. El original queda en
<runs>/<agente>/<caso>/round<i>/patch.diff, la evaluacion sin normalizar en eval_sin_normalizar.json y el informe en
normalize.json. modo_b.py (sha256 e2fedff3...) no se modifica: se reemplaza M.eval_worker en este proceso.

uso: igual que modo_b.py:  python scripts/modo_b_fable.py --ids-file ... --from-runs runs/v53 --from-agent c0fable ...
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_b as B  # noqa: E402
import multiagent as M  # noqa: E402
import patch_fix  # noqa: E402
import postinstall  # noqa: E402

_ORIG = M.eval_worker


def eval_worker_normalizado(case_dir, runs_root, label, tools_root, session, patch_src=None):
    ev = _ORIG(case_dir, runs_root, label, tools_root, session, patch_src)
    if ev.get("apply_ok") or not patch_src:
        return ev
    text = Path(patch_src).read_text(encoding="utf-8", errors="surrogateescape")
    if not text.strip():
        return ev
    vuln = Path(case_dir) / "vulnerable"
    postinstall.restore(vuln)
    try:
        fixed, rep = patch_fix.normalize(vuln, text)
    except Exception as e:  # noqa: BLE001
        fixed, rep = None, {"ok": False, "error": repr(e)}
    run_dir = Path(runs_root) / label / Path(case_dir).name
    (run_dir / "normalize.json").write_text(json.dumps(rep, indent=2))
    if fixed is None:
        return ev
    shutil.copy(run_dir / "eval.json", run_dir / "eval_sin_normalizar.json")
    npath = run_dir.parent / f"{Path(case_dir).name}_patch_normalized.diff"
    npath.write_text(fixed, encoding="utf-8", errors="surrogateescape", newline="")
    ev2 = _ORIG(case_dir, runs_root, label, tools_root, session, str(npath))
    ev2["normalizado"] = True
    (run_dir / "eval.json").write_text(json.dumps(ev2, indent=2))
    shutil.move(str(npath), str(run_dir / "patch_normalized.diff"))
    M.log(f"    formato reparado en {label}/{Path(case_dir).name}: apply={ev2.get('apply_ok')}")
    return ev2


M.eval_worker = eval_worker_normalizado

if __name__ == "__main__":
    sys.exit(B.main())
