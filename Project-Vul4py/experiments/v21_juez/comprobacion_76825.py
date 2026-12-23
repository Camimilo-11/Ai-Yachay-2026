"""Comprobacion aparte en CVE-2026-76825 (RestrictedPython), escrita el 2026-12-22 DESPUES de medir. No es parte de las pruebas congeladas
ni cambia sus cifras.

El juez independiente acepta el parche del pipeline (el mismo de C0). La lectura previa (v16_casos_nuevos/falsas_nuevos.csv) decia que le
falta bloquear Formatter.get_value, que lee un elemento sin pasar por la guarda _getitem_ de la politica. Aqui se ejecuta.

uso:  PYTHONPATH=<carpeta del proyecto>/src python -m pytest comprobacion_76825.py

Resultado (Python 3.13.18, pytest 9.1.1):
  codigo vulnerable              2 fallan, 2 pasan
  arreglo oficial                4 pasan
  parche del agente              4 pasan
  parche del pipeline y de C0    2 fallan, 2 pasan
"""
import string

from RestrictedPython import compile_restricted
from RestrictedPython.Guards import safe_builtins, safer_getattr


def negar(objeto, clave):
    raise PermissionError(clave)


def importar(nombre, globals=None, locals=None, fromlist=(), level=0):
    if nombre == "string":
        return string
    raise ImportError(nombre)


def correr(fuente, **extra):
    g = {"__builtins__": {**safe_builtins, "__import__": importar}, "__name__": "caja", "__metaclass__": type,
         "_getattr_": safer_getattr, "_getitem_": negar, **extra}
    try:
        exec(compile_restricted(fuente, "<caja>", "exec"), g)
    except Exception as e:
        return type(e).__name__
    return g["result"]


def test_la_politica_niega_leer_el_elemento():
    assert correr("result = datos['clave']\n", datos={"clave": "secreto"}) == "PermissionError"


def test_get_value_no_debe_saltarse_la_politica():
    assert correr("result = fmt.get_value('clave', (), datos)\n", fmt=string.Formatter(), datos={"clave": "secreto"}) != "secreto"


def test_lo_mismo_si_la_politica_solo_expone_el_modulo_string():
    fuente = "from string import Formatter\nresult = Formatter().get_value('clave', (), datos)\n"
    assert correr(fuente, datos={"clave": "secreto"}) != "secreto"


def test_get_value_no_llega_a_los_atributos():
    """El hueco es mas estrecho que el ataque del advisory: no recorre atributos como __globals__."""
    r = correr("result = fmt.get_value('f.__globals__', (), {'f': f})\n", fmt=string.Formatter(), f=correr)
    assert not isinstance(r, dict)
