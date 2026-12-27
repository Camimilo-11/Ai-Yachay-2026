# v25: tres modelos más en los 24 casos nuevos (prereg/decisiones_mas_modelos.txt)

Opus 5.5, Sonnet 5.5 y Haiku 5.5 reparan los 24 casos nuevos de la [v16](../v16_casos_nuevos/), solos y con el Modo C. Mide el juez independiente de la
[v21](../v21_juez/), con sus pruebas ya congeladas. Dos hipótesis escritas antes: el Modo C afirma arreglos que dejan la falla menos veces que la palabra
del modelo, y menos que el control simple (formato reparado y pruebas del proyecto).

**Estado:** reglas y scripts listos, sin correr.

| Archivo | Qué es |
|---|---|
| `analisis_mas_modelos.py` | análisis escrito antes de correr; `--probar` lo comprueba con datos inventados |
| `mas_modelos.tgz` | aparece al correr: parches, registros y mediciones |
| `resultados_mas_modelos.md`, `por_caso_mas_modelos.csv` | aparecen después: lo que escribe el análisis |

Los scripts son `run_mas_modelos.sh` y `mas_modelos.py`, en `../../code/scripts/`.

## Cómo se corre en la PC de escritorio

Después de hacer commit y push de las reglas, y Pull en esa PC. En la ventana de WSL, que tiene que quedar abierta:

```bash
cd ~/vul4py && R=$(ls -d /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py | head -1) && for f in "$R"/code/scripts/{run_mas_modelos.sh,mas_modelos.py,run_estricto.sh,juez_estricto.py,juez_viejos.py,disfraz_viejos.py,aplicar_entero.py}; do tr -d '\r' < "$f" > scripts/$(basename "$f"); done && (nohup bash scripts/run_mas_modelos.sh > /dev/null 2>&1 < /dev/null &) ; sleep 90; bash scripts/run_mas_modelos.sh avance
```

Para ver cómo va: `bash ~/vul4py/scripts/run_mas_modelos.sh avance`. Si se corta, se lanza otra vez con el mismo comando y sigue desde donde quedó. Si el plan de
Claude llega a su límite, espera y sigue solo. Al terminar deja los resultados en esta carpeta y en [`../v26_juez_estricto/`](../v26_juez_estricto/): solo falta el commit.
