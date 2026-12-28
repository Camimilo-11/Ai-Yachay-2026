# Pipeline completo: diseño

**No se corrió por separado.** El 27 de diciembre el autor decidió medirlo dentro de la [v28](../v28_entorno/), donde es el nivel 3. Allí el modelo no recibe una terminal: escribe
una receta, un programa la ejecuta y le devuelve lo que pasó. Lo que sigue es el diseño original.

Borrador del 2026-12-21. Prereg: `prereg/decisiones_pipeline_completo.txt` (borrador hasta el piloto).

## Idea

En las corridas anteriores, el entorno de cada proyecto lo preparaba el arnés: reglas fijas (`deps_prueba`), exclusión automática de pruebas que fallan con la versión corregida (`auto_skip`, que usa información del fix) y, en los casos originales, arreglos manuales. Una persona que llega a un proyecto nuevo no tiene nada de eso: lee la documentación, instala, corre las pruebas y anota las que ya fallaban antes de tocar nada. Aquí ese trabajo lo hace un agente, y lo demás queda igual.

## Flujo por caso

1. **Copia limpia**: `git archive` del commit vulnerable en `/home/pcenv/casos/<id>/repo`. Sin historial, sin versión corregida, sin advisory.
2. **Agente de entorno** (Claude Code, Fable 5.2, usuario `pcenv`, sandbox con red solo a PyPI): prepara un entorno y escribe `receta.json`.
3. **Comprobaciones mecánicas**: el paquete se importa desde la copia; ningún archivo del proyecto cambió; exclusiones solo de pruebas que fallan en la vulnerable.
4. **Construcción en el arnés** con la receta (`~/vul4py_pc/workspaces_pc`), sin reglas ni arreglos del arnés.
5. **Pipeline sin cambios** (Modo C v3) sobre `workspaces_pc`, reutilizando la respuesta de C0 y las pruebas de ataque congeladas: reevaluar C0, revalidar pruebas, bucle de corrección con Fable.
6. **Juez oficial** en `workspaces_nuevos3` sobre el parche entregado.

## Formato de receta.json

```json
{
  "python_version": "3.12",
  "install_cmds": ["python -m pip install -U pip", "python -m pip install -e '.[test]'"],
  "functional_test_cmd_base": "pytest -q tests",
  "excluded_tests": [{"test": "tests/test_net.py::test_download", "reason": "necesita red"}],
  "notes": "texto libre"
}
```

## Scripts nuevos (no se toca ningún script congelado)

- `entorno_llm.py`: prepara la copia, lanza el agente como `pcenv` con el sandbox, guarda el registro y la receta, y hace las comprobaciones 1–2.
- `pc_build.sh`: traduce recetas a overrides en `~/vul4py_pc/dataset/meta_overrides`, clona, aplica, escanea una vez y aplica la regla de exclusiones (3).
- `pc_reeval.py`: reevalúa los parches de C0 en `workspaces_pc` y, al final, el parche entregado en el entorno oficial.
- `run_pc.sh`: corre todo en orden, con verificación de hashes como `run_nuevos.sh`.

## Preparación de la máquina (una vez, con sudo)

- `sudo apt-get install bubblewrap socat` y el perfil de AppArmor que pide la documentación de Claude Code para Ubuntu 24.04.
- `sudo useradd -m pcenv`, `chmod 700 /home/camilo`, Claude Code instalado e iniciado con la misma cuenta en `pcenv`.
- Intérpretes 3.8–3.14 en `/opt/pythons` (solo lectura para `pcenv`).
- `/home/pcenv/.claude/settings.json` con el sandbox:

```json
{"sandbox": {"enabled": true, "failIfUnavailable": true, "allowUnsandboxedCommands": false,
  "autoAllowBashIfSandboxed": true,
  "network": {"allowedDomains": ["pypi.org", "files.pythonhosted.org"], "strictAllowlist": true}}}
```

Fuentes: documentación de Claude Code sobre sandbox (code.claude.com/docs/en/sandbox-setup, sandbox-reference). La documentación advierte que el sandbox de Bash no es una frontera de seguridad completa; por eso el aislamiento principal es el usuario aparte, y el sandbox limita la red.

## Riesgos conocidos

- El agente podría descargar desde PyPI una versión posterior del mismo paquete (que ya trae el fix). No le sirve al reparador porque solo sale una receta, pero la regla (1) impide que esa versión termine instalada; además, se audita el registro.
- Los casos viejos del piloto pueden pedir Python antiguo; por eso hay intérpretes desde 3.8.
- Cupo del plan: unas 35 sesiones de Fable para el entorno (piloto + 30) más hasta 60 rondas de corrección, también de Fable; conviene correrlo al inicio de una semana del plan.
