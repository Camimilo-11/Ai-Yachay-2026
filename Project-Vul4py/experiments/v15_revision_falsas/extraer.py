"""Material para revisar a mano las 17 afirmaciones falsas del Modo C v3 con Fable (65 + 30): parche entregado,
pruebas oficiales del exploit que fallan y su mensaje. Solo lee; no ejecuta nada."""
import glob, json, re, xml.etree.ElementTree as ET
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; V = E/"v10_modo_c_v2_v3"
C0 = E/"v13_fable"/"completo"/"runs"/"v53"/"c0fable"
out = ["# Material de revision: afirmaciones falsas de Fable (Modo C v3)\n"]
for base, ag in ((V/"cf_65"/"runs"/"modoC3", "cfable3_65"), (V/"cf_30"/"runs"/"modoC3", "cfable3_30")):
    for f in sorted(glob.glob(str(base/ag/"*"/"record.json"))):
        r = json.loads(Path(f).read_text())
        if not (r.get("system_claim") == 1 and r.get("final_V") != 1): continue
        v = r["vuln_id"]; d = r["rounds"][r.get("delivered_index", -1)]; i = str(d["round"])
        if i == "0":
            ed = base/f"{ag}_r0n"/v if "normalized" in (r.get("delivered_kind") or "") else C0/v
        else:
            ed = base/f"{ag}_r{i}"/v
        out.append(f"\n## {v} ({ag}, ronda {i}, {r.get('delivered_kind')})\n")
        ev = ed/"eval.json"
        if ev.exists():
            e = json.loads(ev.read_text()); out.append(f"exploit {e.get('exploit_pfes')} (vulnerable {e.get('env_check',{}).get('exploit_unpatched')}, fix oficial {e.get('env_check',{}).get('exploit_reference')}); funcional {e.get('func_pfes')}\n")
        for j in glob.glob(str(ed/"logs"/"exploit_*.junit.xml")):
            for tc in ET.parse(j).getroot().iter("testcase"):
                for k in ("failure", "error"):
                    x = tc.find(k)
                    if x is not None:
                        msg = (x.get("message") or "") + "\n" + (x.text or "")
                        msg = re.sub(r"\n\s*\n", "\n", msg).strip()
                        out.append(f"- FALLA `{tc.get('classname')}::{tc.get('name')}`\n```\n{msg[-900:]}\n```")
        p = ed/"patch.diff"
        if p.exists():
            t = p.read_text(errors="replace"); out.append(f"\nParche entregado ({len(t.splitlines())} lineas):\n```diff\n{t[:2500]}\n```")
(H/"material_revision.md").write_text("\n".join(out)); print(len(out), "bloques")
