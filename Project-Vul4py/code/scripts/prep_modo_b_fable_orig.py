"""prep_modo_b_fable_orig.py -- prepara la continuacion exacta de CVE-2024-47164 para el Modo B "original" de Fable.

En bfable14 la ronda 1 de CVE-2024-47164 solo aplico con el formato reparado. Sin normalizador, esa misma ronda (el
mismo parche) no aplica. Este script copia el registro de bfable14 a bfable_orig con la ronda 0 y la ronda 1, y la
ronda 1 con el veredicto sin normalizar (eval_sin_normalizar.json); modo_b.py sin cambios continua desde ahi con la
ronda 2. No llama a ningun modelo. uso (desde ~/vul4py):  .venv/bin/python scripts/prep_modo_b_fable_orig.py
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modo_b import verdict  # noqa: E402

V = "CVE-2024-47164"
ROOT = Path(__file__).resolve().parent.parent / "runs" / "modoB"
src, dst = ROOT / "bfable14" / V, ROOT / "bfable_orig" / V
src_ev = ROOT / "bfable14_r1" / V / "eval_sin_normalizar.json"
dst_ev = ROOT / "bfable_orig_r1" / V
if dst.exists():
    sys.exit(f"[prep] ya existe {dst}; no se sobrescribe")
rec = json.loads((src / "record.json").read_text())
ev = json.loads(src_ev.read_text())
assert not ev.get("apply_ok"), "se esperaba que la ronda 1 sin normalizar no aplicara"
r1 = dict(rec["rounds"][1])
r1.update(verdict(ev))
r1["source"] = "oracle feedback (veredicto sin normalizar, copiado de bfable14)"
rec.update(agent="bfable_orig", rounds=[rec["rounds"][0], r1])
for k in ("final_round", "final_V", "final_claim", "final_status", "finished_at_utc"):
    rec.pop(k, None)
dst.mkdir(parents=True)
for name in ("round0_answer.md", "round1_answer.md", "round1_prompt.json"):
    shutil.copy(src / name, dst / name)
shutil.copytree(src / "round1", dst / "round1")
(dst / "record.json").write_text(json.dumps(rec, indent=2))
dst_ev.mkdir(parents=True)
(dst_ev / "eval.json").write_text(json.dumps(ev, indent=2))
print(f"[prep] {V}: ronda 1 sin normalizar -> {verdict(ev)}; modo_b.py sigue con la ronda 2")
