"""Regla de afirmacion con nombres del advisory (prereg/regla_afirmacion_advisory.txt). Sin llamadas a modelos."""
import glob, json, math, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402
sys.path.insert(0, str(H))
from regla_cobertura_modo_c import delivered_patch, wilson  # noqa: E402

ADV = H / "adv65" / "modoC_adv65"
VERSION = 2
GENERIC = {"self", "def", "class", "import", "return", "None", "True", "False", "str", "dict", "list", "int",
           "__init__", "__main__", "__name__", "init", "main", "print", "object", "type", "value", "values", "name",
           "path", "file", "data", "args", "kwargs", "key", "keys", "items", "get", "set", "test", "tests"}
TOK = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*(?:\(\))?")

def identifiers(vid):
    p = ADV / f"{vid}.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text())
    adv = data[0] if isinstance(data, list) else data
    text = (adv.get("summary") or "") + "\n" + (adv.get("description") or "")
    if VERSION == 2:
        text = re.sub(r"```.*?```", " ", text, flags=re.S)
        text = re.sub(r"https?://\S+", " ", text)
    repo = (adv.get("source_code_location") or "").rstrip("/").split("/")[-1].lower()
    pkgs = {repo}
    for v in adv.get("vulnerabilities") or []:
        n = ((v.get("package") or {}).get("name") or "").lower()
        pkgs |= {n, n.replace("-", "_"), n.replace("-", "")}
    raw = set(re.findall(r"`([^`]+)`", text)) if VERSION == 1 else set()
    for t in TOK.findall(text):
        core = t[:-2] if t.endswith("()") else t
        if ("_" in core or "." in core or t.endswith("()") or re.search(r"[a-z][A-Z]", core)
                or core.endswith(".py")):
            raw.add(t)
    out = set()
    stems = {t[:-3].split("/")[-1].split(".")[-1] for t in raw if t.endswith(".py")}
    for t in raw:
        t = t.strip().rstrip("()")
        if t.endswith(".py"):
            t = t[:-3]
        for part in re.split(r"[.\s/:()]+", t):
            if len(part) < 3 or re.fullmatch(r"(CVE|GHSA|cve|ghsa)\b.*|[\d_.-]+", part) or part.lower() in pkgs:
                continue
            if VERSION == 2 and (part in GENERIC or not (("_" in part.strip("_")) or re.search(r"[a-z][A-Z]", part)
                                                        or part in stems)):
                continue
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part):
                out.add(part)
    return out

def matches(ids, patch):
    if not ids:
        return True
    lines = []
    for ln in patch.splitlines():
        if ln.startswith(("+++ ", "--- ")):
            lines.append(ln[4:])
        elif ln.startswith("@@"):
            lines.append(ln)
        elif ln[:1] in "+-":
            lines.append(ln[1:])
    blob = "\n".join(lines)
    return any(re.search(rf"\b{re.escape(i)}\b", blob) for i in ids)

def run(name, base, agent, r0dir, hints):
    rows = []
    for f in sorted(glob.glob(str(base / agent / "*" / "record.json"))):
        r = json.loads(Path(f).read_text())
        if r.get("final_status") != "complete":
            continue
        patch = delivered_patch(base, agent, r) if r0dir is None else _deliv(base, agent, r, r0dir)
        ids = identifiers(r["vuln_id"])
        h = hints / r["vuln_id"] / "hint.txt"
        cov = hint_coverage(h.read_text() if h.exists() else "", patch)
        rows.append(dict(vid=r["vuln_id"], claim=r.get("system_claim") == 1, V=r.get("final_V") == 1,
                         ids=ids, adv=matches(ids, patch), cov=(cov or 0) >= 0.999))
    n = len(rows)
    out = [f"{name}: {n} casos; sin identificadores en el advisory: {sum(1 for x in rows if not x['ids'])}"]
    for label, keep in (("regla del Modo C", lambda x: True), ("+ nombres del advisory", lambda x: x["adv"]),
                        ("+ cobertura de la pista", lambda x: x["cov"])):
        cl = [x for x in rows if x["claim"] and keep(x)]
        fa = sum(1 for x in cl if not x["V"]); sy = len(cl) - fa
        out.append(f"  {label:26s} afirmaciones {len(cl):3d}, falsas {fa:3d}, FAR {100*fa/len(cl) if cl else 0:5.1f}% "
                   f"({wilson(fa, len(cl))}), rendimiento seguro {sy}/{n} = {100*sy/n:.1f}%")
    return "\n".join(out), rows

def _deliv(base, agent, r, r0dir):
    d = r["rounds"][r.get("delivered_index", -1)]
    i = d["round"]
    if str(i) == "0":
        p = (base / f"{agent}_r0n" / r["vuln_id"] / "patch.diff") if "normalized" in (r.get("delivered_kind") or "") \
            else (r0dir / r["vuln_id"] / "patch.diff")
    else:
        p = base / agent / r["vuln_id"] / f"round{i}" / "patch.diff"
    return p.read_text(errors="replace") if p.exists() else ""

if __name__ == "__main__":
    hints = H / "modoA_hints"
    quien = sys.argv[1] if len(sys.argv) > 1 else "opus"
    if "--v1" in sys.argv:
        VERSION = 1
    if quien in ("opus", "ids"):
        for nm, base, ag in (("Modo C v1 Opus", H / "c1_65" / "modoC65", "copus"),
                             ("Modo C v3 Opus", H / "c3_65" / "runs" / "modoC3", "copus3_65")):
            txt, rows = run(nm, base, ag, H / "modoA_hints", hints)
            print(txt)
        if quien == "ids":
            for x in rows:
                print(x["vid"], sorted(x["ids"] or []))
    if quien == "fable":
        txt, _ = run("Modo C v3 Fable", H / "cf_65" / "runs" / "modoC3", "cfable3_65",
                     H.parent / "v13_fable" / "completo" / "runs" / "v53" / "c0fable", hints)
        print(txt)
