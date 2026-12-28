#!/usr/bin/env python3
"""entorno_adenda3.py -- entorno_sistema.py sin cambios, con un borrado que no deja restos (prereg/decisiones_entorno_adenda3.txt).

Antes de ejecutar cada receta, entorno_sistema.py borra la carpeta personal del caso y la crea vacia. Si las pruebas del proyecto dejaron ahi algo que
el borrado no puede quitar (carpetas de solo lectura, o un proceso que todavia escribe), la carpeta sigue en su sitio y crearla falla: el script se cae.
Aqui, si despues de borrar queda algo, se anota que quedo, se da permiso y se borra otra vez; si aun asi queda la carpeta personal, se aparta con otro
nombre, y si un proceso la vuelve a crear en ese momento, se usa. Lo que recibe el modelo, lo que se ejecuta y lo que se guarda no cambia.

uso:  python entorno_adenda3.py armar ...     los mismos argumentos de entorno_sistema.py
      python entorno_adenda3.py --probar      comprueba el borrado"""
from __future__ import annotations

import os
import runpy
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
de_siempre, crear_de_siempre = shutil.rmtree, Path.mkdir


def abrir(d: str) -> None:
    """Permiso de escritura en la carpeta y en todas las de adentro, sin seguir enlaces."""
    try:
        os.chmod(d, 0o700)
        with os.scandir(d) as it:
            dentro = [x.path for x in it if x.is_dir(follow_symlinks=False)]
    except OSError:
        return
    for x in dentro:
        abrir(x)


def que_queda(p: Path) -> str:
    out = []
    for d, ds, fs in os.walk(p):
        for x in sorted(ds) + sorted(fs):
            q = Path(d, x)
            try:
                out.append(f"{oct(q.lstat().st_mode & 0o777)[2:]} {q.relative_to(p)}")
            except OSError:         # desaparecio mientras se miraba
                pass
    return f"{len(out)} entradas: " + "; ".join(out[:12])


def borrar(path, ignore_errors=False, *a, **k):
    if not ignore_errors:
        return de_siempre(path, ignore_errors, *a, **k)
    p = Path(path)
    for i in range(5):
        de_siempre(p, True, *a, **k)
        if p.is_symlink() or not p.is_dir():
            return None
        print(f"[adenda 3] {p.parent.name}/{p.name}: el borrado {i + 1} dejo {que_queda(p)}", flush=True)
        abrir(str(p))
        time.sleep(i)
    if p.name == "personal":
        p.rename(p.with_name(f"personal_resto_{int(time.time() * 1000)}"))
    return None


def crear(self, mode=0o777, parents=False, exist_ok=False):
    if self.name == "personal" and not exist_ok and self.is_dir():
        print(f"[adenda 3] {self.parent.name}/personal: ya existia al crearla, con {que_queda(self)}", flush=True)
        exist_ok = True
    return crear_de_siempre(self, mode, parents, exist_ok)


def probar() -> int:
    import subprocess
    import tempfile
    mal = 0
    def ver(que: str, x: bool) -> None:
        nonlocal mal
        print("bien" if x else "MAL ", que)
        mal += not x
    if os.geteuid() == 0:
        print("esta prueba no sirve como administrador: los permisos no le afectan")
        return 1
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        def arma(n: str) -> Path:
            p = t / n / "personal"
            (p / ".cache" / "x" / "y").mkdir(parents=True)
            (p / ".cache" / "x" / "y" / "f").write_text("a")
            (p / ".cache" / "x" / "otro").symlink_to(t / "fuera")
            os.chmod(p / ".cache" / "x" / "y", 0o500)
            os.chmod(p / ".cache" / "x", 0o000)
            return p
        (t / "fuera").mkdir()
        (t / "fuera" / "g").write_text("no se toca")
        p = arma("a")
        de_siempre(p, ignore_errors=True)
        ver("el borrado de siempre deja la carpeta, como en la corrida", p.is_dir())
        borrar(p, ignore_errors=True)
        ver("el nuevo la quita", not p.exists())
        p.mkdir()
        ver("y se puede crear vacia otra vez", list(p.iterdir()) == [])
        ver("no sigue enlaces hacia afuera", (t / "fuera" / "g").read_text() == "no se toca")
        borrar(t / "no_existe", ignore_errors=True)
        ver("una carpeta que no existe no es un problema", True)
        p = t / "b" / "personal"
        p.mkdir(parents=True)
        q = subprocess.Popen(["bash", "-c", f"while :; do mkdir -p '{p}/.cache/z'; : > '{p}/.cache/z/$RANDOM'; done"], stderr=subprocess.DEVNULL)
        time.sleep(.3)
        try:
            borrar(p, ignore_errors=True)
            time.sleep(.2)
            crear(p)
            ver("si un proceso sigue escribiendo, no se cae", p.is_dir())
        finally:
            q.kill()
            q.wait()
        try:
            crear(t / "b")
            ver("crear otra carpeta que ya existe sigue avisando", False)
        except FileExistsError:
            ver("crear otra carpeta que ya existe sigue avisando", True)
        try:
            borrar(t / "no_existe")
            ver("sin ignore_errors sigue avisando", False)
        except FileNotFoundError:
            ver("sin ignore_errors sigue avisando", True)
    print("PRUEBA", "BIEN" if not mal else f"MAL ({mal})")
    return 1 if mal else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--probar"]:
        sys.exit(probar())
    shutil.rmtree, Path.mkdir = borrar, crear
    sys.path.insert(0, str(AQUI))
    sys.argv[0] = str(AQUI / "entorno_sistema.py")
    runpy.run_path(sys.argv[0], run_name="__main__")
