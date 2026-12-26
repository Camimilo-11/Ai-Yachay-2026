#!/usr/bin/env python3
"""revisar_juez95.py -- revision previa del juez de los casos viejos (v23). Se corre en la instancia ANTES de lanzar run_juez95.sh.

Solo lee: no toca ~/vul4py, no lanza nada y no abre ningun resultado. Hace una sola llamada minima a Claude para ver si hay sesion.
La ultima linea dice si se puede lanzar. Hay que volver a correrlo despues de cualquier corte y antes de relanzar.

uso:  python3 revisar_juez95.py
      python3 revisar_juez95.py --limpiar     si un corte dejo un parche puesto a medias: deja esos casos como estaban y vuelve a revisar"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CASA = Path.home()
RAIZ, PAQUETE = CASA / "vul4py", CASA / "juez95_entrada.tgz"
PAQUETE_SHA = "e6e52c9d9a70dc77e08af28c36ed75c5afee07d3fb35ec1fa2da881e5f7e9a12"
DENTRO, SALIDA = "runs/juez95/entrada/", RAIZ / "runs/juez95"
CASOS, DISFRACES, MINIMO_GB = 94, 58, 3
CORRIDAS = r"multiagent|modo_b\.py|modo_c_loop|modo_c_pocs|eval_harness\.py|run_agent\.py|agente_cc\.py|disfraz_viejos\.py|juez_viejos\.py|test_vul4py_juez"
mal = []


def bien(t):
    print("  bien   " + t, flush=True)


def aviso(t):
    print("  AVISO  " + t, flush=True)


def falla(t):
    mal.append(t)
    print("  MAL    " + t, flush=True)


def sha(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    except OSError:
        return None


def orden(cmd, **k):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **k)


def fin():
    print()
    if mal:
        print(f"NO LANCES TODAVIA: hay {len(mal)} cosa(s) por arreglar, marcadas con MAL. Si no dice como, manda esta pantalla.")
    else:
        print("PUEDES LANZAR.")
    sys.exit(1 if mal else 0)


# ------------------------------------------------------------------ paquete, scripts y parches
def paquete():
    s = sha(PAQUETE)
    if s is None:
        falla("no esta el paquete juez95_entrada.tgz: repite el scp")
        fin()
    if s != PAQUETE_SHA and os.environ.get("ENSAYO") != "1":
        falla("el paquete juez95_entrada.tgz llego incompleto o no es el que esta en GitHub: repite el scp")
        fin()
    with tarfile.open(PAQUETE) as t:
        d = {m.name[2:] if m.name.startswith("./") else m.name: t.extractfile(m).read() for m in t if m.isfile()}
    bien("paquete juez95_entrada.tgz completo")
    return d


def scripts(d):
    """Los mismos hash que exige run_juez95.sh, leidos de el. Lo que viene en el paquete se mira en el paquete."""
    t, n = d["scripts/run_juez95.sh"].decode(), 0
    pide = re.findall(r"\bsha (\S+) ([0-9a-f]{64})", t)
    for f, h in pide:
        if f.startswith('"'):
            continue
        n += 1
        if (hashlib.sha256(d[f]).hexdigest() if f in d else sha(RAIZ / f)) != h:
            falla(f"{f} falta o no es el de siempre")
    m = re.search(r"md5sum (\S+) .*?= ([0-9a-f]{32}) ", t)
    f = RAIZ / m[1]
    if not f.exists() or hashlib.md5(f.read_bytes()).hexdigest() != m[2]:
        falla(f"{m[1]} falta o no es el de siempre")
    if not mal:
        bien(f"{n + 1} scripts y listas con el contenido esperado")


def parches(d):
    ps = [p for p in json.loads(d[DENTRO + "parches95.json"])["parches"] if "instancia" in p]
    no = [p for p in ps if sha(RAIZ / p["instancia"]) != p["sha256"]]
    for p in no:
        otra = re.sub(r"copus/([^/]+)/round(\d)/", r"copus_r\2/\1/", p["instancia"])
        copia = f"; hay una copia igual en {otra}" if sha(RAIZ / otra) == p["sha256"] else ""
        falla(f"falta la correccion del Modo C de {p['caso']} ({p['instancia']})" + copia)
    if not no:
        bien(f"las {len(ps)} correcciones del Modo C que solo estan en esta maquina")


# ------------------------------------------------------------------ entornos
def a_medias(caso):
    """True si el codigo que vera el modelo no es el vulnerable: algun archivo que toca el arreglo oficial no es el que git pondria, o quedo una prueba del
    juez. Compara contra  git cat-file --filters  para no confundir los finales de linea con un parche."""
    v, f = caso / "vulnerable", caso / "fixed"
    if any((v / x).exists() for x in ("test_vul4py_juez.py", "juez_util.py")):
        return True
    git = lambda d, *a: subprocess.run(["git", "--no-optional-locks", "-C", str(d), *a], capture_output=True)
    h = [git(d, "rev-parse", "HEAD").stdout.decode().strip() for d in (v, f)]
    for r in git(f, "diff", "--no-renames", "--name-only", "-z", *h).stdout.decode("utf-8", "surrogateescape").split("\0"):
        if r:
            q, x = git(v, "cat-file", "--filters", f"HEAD:{r}"), v / r
            if (q.returncode == 0) != x.is_file() or (x.is_file() and x.read_bytes() != q.stdout):
                return True
    return False


def entornos(ids, limpiar):
    ws = RAIZ / "workspaces"
    esta = lambda c: os.access(c / "vulnerable/.venv/bin/python", os.X_OK) and (c / "fixed/.git").is_dir() and (c / "meta.json").exists()
    faltan = [v for v in ids if not esta(ws / v)]
    if faltan or not (ws / ".vul4py_tools").is_dir():
        falla(f"faltan entornos: {', '.join(faltan) or '.vul4py_tools'}")
        return
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    def uno(v):
        c = ws / v / "vulnerable"
        p = orden([str(c / ".venv/bin/python"), "-m", "pytest", "--version"], cwd=tempfile.gettempdir(), env=env)
        g = orden(["git", "--no-optional-locks", "-C", str(c), "rev-parse", "HEAD"])
        return p.returncode == 0, g.returncode == 0, g.returncode == 0 and a_medias(ws / v)
    with ThreadPoolExecutor(2) as ex:
        r = dict(zip(ids, ex.map(uno, ids)))
    for k, t in ((0, "no arranca pytest en"), (1, "git no lee la carpeta de")):
        if q := [v for v in ids if not r[v][k]]:
            falla(f"{t} {', '.join(q)}")
    medias = [v for v in ids if r[v][2]]
    if medias and limpiar:
        sys.path.insert(0, str(RAIZ / "scripts"))
        sys.dont_write_bytecode = True
        import postinstall
        for v in medias:
            postinstall.restore(ws / v / "vulnerable")
        aviso(f"se dejaron como estaban {len(medias)} caso(s): {', '.join(medias)}")
        medias = [v for v in medias if a_medias(ws / v)]
    if medias:
        falla(f"una corrida cortada dejo un parche puesto en {', '.join(medias)}. Corre:  python3 revisar_juez95.py --limpiar")
    elif not mal:
        bien(f"los {len(ids)} entornos, sin parches puestos")


def disfraz():
    n = len(list((RAIZ / "runs/disfraz95/disfraz").glob("*.json")))
    if n == 0:
        falla("no estan los resultados del arreglo disfrazado (runs/disfraz95/disfraz)")
    elif n != DISFRACES:
        falla(f"hay {n} resultados del arreglo disfrazado y se esperaban {DISFRACES}")
    else:
        bien(f"los {n} resultados del arreglo disfrazado")


# ------------------------------------------------------------------ maquina
def maquina():
    yo, activos = os.getpid(), []
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            c = p.read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if int(p.parent.name) != yo and re.search(CORRIDAS, c) and "revisar_juez95" not in c:
            activos.append(c.strip()[:90])
    ocupado = False
    try:
        with open(RAIZ / "runs/servicio/.lock") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        ocupado = True
    except OSError:
        pass
    if activos or ocupado:
        falla("ya hay algo corriendo; no lances otra vez. Para ver como va:  bash ~/vul4py/scripts/run_juez95.sh avance")
        for c in activos[:3]:
            print("         " + c)
    else:
        bien("no hay nada corriendo")
    libre = shutil.disk_usage(RAIZ).free / 1e9
    (bien if libre >= MINIMO_GB else falla)(f"disco: {libre:.0f} GB libres" + ("" if libre >= MINIMO_GB else f"; hacen falta {MINIMO_GB}"))
    m = {k: int(v) / 1048576 for k, v in re.findall(r"^(\w+):\s+(\d+) kB", Path("/proc/meminfo").read_text(), re.M)}
    (bien if m["MemAvailable"] >= 4 else aviso)(f"memoria: {m['MemAvailable']:.1f} GB disponibles de {m['MemTotal']:.1f}, {os.cpu_count()} procesadores")


def advisories(d, ids):
    guardados = SALIDA / "adv"
    vacios = [v for v in ids if (guardados / f"{v}.json").exists() and (guardados / f"{v}.json").stat().st_size < 40]
    if vacios:
        falla("quedaron avisos vacios de un intento anterior. Borralos con:  rm " + " ".join(f"~/vul4py/runs/juez95/adv/{v}.json" for v in vacios))
    pedir = [v for v in ids if f"{DENTRO}adv/{v}.json" not in d and not (guardados / f"{v}.json").exists()]
    if not pedir:
        return bien("los avisos publicos ya estan bajados")
    cp = orden(["curl", "-sS", "--max-time", "30", "https://api.github.com/rate_limit"])
    try:
        q = json.loads(cp.stdout)["resources"]["core"]
    except (ValueError, KeyError):
        return falla(f"no hay conexion con GitHub para bajar {len(pedir)} avisos: {(cp.stderr or cp.stdout).strip()[:120]}")
    if q["remaining"] < len(pedir):
        espera = max(5, round((q["reset"] - time.time()) / 60) + 1)
        return falla(f"GitHub deja {q['remaining']} descargas y faltan {len(pedir)} avisos; espera unos {espera} minutos y vuelve a revisar")
    bien(f"GitHub responde; se bajaran {len(pedir)} avisos")


def claude():
    os.environ["PATH"] = ":".join([str(CASA / ".local/bin"), str(CASA / ".claude/local"), str(CASA / ".npm-global/bin"), os.environ.get("PATH", "")])
    if not shutil.which("claude"):
        r = orden(["bash", "-c", '[ -s ~/.nvm/nvm.sh ] && . ~/.nvm/nvm.sh; dirname "$(command -v claude)"'])
        os.environ["PATH"] += ":" + r.stdout.strip()
    if not shutil.which("claude"):
        return falla("no encuentro Claude Code en esta maquina")
    if not (RAIZ / "models_v53.json").exists():
        return      # ya se marco arriba
    m = json.loads((RAIZ / "models_v53.json").read_text())
    m["claudecode:claude-opus-5-6"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high", "price_in": 4.0, "price_out": 20.0}
    with tempfile.NamedTemporaryFile("w", suffix=".json") as fh:
        json.dump(m, fh)
        fh.flush()
        r = orden([str(RAIZ / ".venv/bin/python"), "-B", str(RAIZ / "scripts/multiagent_limite.py"), "--models-file", fh.name, "--ping", "claudecode:claude-opus-5-6"],
                  cwd=RAIZ, env={**os.environ, "DISABLE_AUTOUPDATER": "1"})
    x = next((ln for ln in r.stdout.splitlines() if ln.startswith("claudecode:")), (r.stderr or r.stdout).strip()[-200:])
    bajo = x.lower()
    if re.search(r" 200 .*answered by claude-opus-5-6;", x):
        return bien("Claude responde con Opus 5.6 (" + (re.search(r"; ([^\]]+)\]", x) or [0, "version desconocida"])[1] + ")")
    print("         Claude contesto: " + re.sub(r"^claudecode:\S+\s+\S+\s+[\d.]+\s+(\w+: )?", "", x)[:200])
    if re.search(r"log ?in|logged in|token|authentication", bajo):
        falla("Claude no tiene la sesion abierta: entra a la instancia, escribe  claude  y luego  /login")
    elif re.search(r"needs? an update|newer version|claude update|not installed", bajo):
        falla("Claude Code esta viejo: entra a la instancia y corre  claude update")
    elif re.search(r"limit|resets", bajo):
        falla("tu plan de Claude esta en su limite ahora; espera a la hora que dice arriba y vuelve a revisar")
    elif " 200 " in x:
        falla("responde otro modelo en vez de Opus 5.6")
    else:
        falla("Claude no responde como debe")


def antes(ids):
    n = len(list((SALIDA / "casos").glob("*/juez.json")))
    if (SALIDA / "congelado/congelado.json").exists():
        print("  nota   la primera corrida (pruebas) ya termino: no la lances otra vez, sigue con la descarga o con la segunda (medir)")
    elif n:
        print(f"  nota   ya hay pruebas escritas de {n} de {len(ids)} casos: al lanzar sigue desde ahi")


def main():
    limpiar = "--limpiar" in sys.argv[1:]
    print(f"Revision previa del juez de los casos viejos (v23), {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC. Tarda de 1 a 3 minutos.")
    if not (RAIZ / ".venv/bin/python").exists():
        falla("no esta ~/vul4py en esta maquina")
        fin()
    d = paquete()
    ids = d[DENTRO + "ids.txt"].decode().split()
    if len(ids) != CASOS:
        falla(f"la lista trae {len(ids)} casos y se esperaban {CASOS}")
    scripts(d)
    parches(d)
    maquina()
    if not any("corriendo" in x for x in mal):
        entornos(ids, limpiar)
    disfraz()
    advisories(d, ids)
    if not any("corriendo" in x for x in mal):
        claude()
    antes(ids)
    fin()


if __name__ == "__main__":
    main()
