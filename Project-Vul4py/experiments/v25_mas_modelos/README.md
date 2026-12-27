# v25: tres modelos más en los 24 casos nuevos (prereg/decisiones_mas_modelos.txt)

Opus 5.5, Sonnet 5.5 y Haiku 5.5 reparan los 24 casos nuevos de la [v16](../v16_casos_nuevos/), solos y con el Modo C. Mide el juez independiente de la
[v21](../v21_juez/), con sus pruebas ya congeladas. Dos hipótesis escritas antes: el Modo C afirma arreglos que dejan la falla menos veces que la palabra
del modelo, y menos que el control simple (formato reparado y pruebas del proyecto).

**Estado:** corrida el 27 de diciembre. **Las dos hipótesis se cumplen.**

| Quién respalda la afirmación (tres modelos, 72 intentos) | Falsas, pruebas oficiales | Dejan la falla, juez independiente | Afirma y es correcto |
|---|---|---|---|
| La palabra del modelo | 41 de 49 = 83.7 % | 21 de 49 = 42.9 % (30.0-56.7) | 28 |
| Las pruebas del proyecto | 31 de 39 = 79.5 % | 11 de 39 = 28.2 % (16.5-43.8) | 28 |
| Formato reparado y pruebas del proyecto | 39 de 48 = 81.2 % | 13 de 48 = 27.1 % (16.6-41.0) | 35 |
| Modo C | 44 de 55 = 80.0 % | **1 de 55 = 1.8 % (0.3-9.6)** | **54** |

- Contra la palabra del modelo: 21 contra 1, en 15 casos, p = 0.0003. Contra el control simple: 13 contra 1, en 8 casos, p = 0.0195. Sin Opus, que escribió las
  pruebas generadas, también se cumplen (p = 0.0024 y 0.047).
- Las pruebas generadas notaron las 13 fallas que pasaban el control simple, y con una corrección bastó en las 13. A cambio, el Modo C dejó sin afirmar 3 arreglos buenos.
- Las pruebas oficiales casi no ven el cambio (83.7 y 80.0 %): 26 de las 44 falsas del Modo C están en los 10 casos en que también rechazan el arreglo oficial con otros nombres.
- **Lo que no demuestra:** las pruebas generadas y el juez salen del mismo aviso. Al leer los 13 parches corregidos, todos cierran la falla del aviso, pero 9 hacen
  menos que el arreglo oficial en algo que nadie notó ([`lectura_correcciones.md`](lectura_correcciones.md)).
- Son los mismos 24 casos de Fable: el resultado vale para otros modelos, no para otros casos.

| Archivo | Qué es |
|---|---|
| `analisis_mas_modelos.py` | análisis escrito antes de correr; `--probar` lo comprueba con datos inventados |
| `mas_modelos.tgz` | parches, registros y mediciones |
| `resultados_mas_modelos.md`, `por_caso_mas_modelos.csv` | lo que escribe el análisis: por modelo, por caso, costos y sensibilidad |
| `lectura_correcciones.md`, `.csv` | lectura a mano de los 13 parches que corrigió el Modo C (no prevista) |
| `variantes.sh`, `variantes.py` | prueba variantes del ataque en 10 de esos 13, con las versiones publicadas de cada paquete |

Los scripts son `run_mas_modelos.sh` y `mas_modelos.py`, en `../../code/scripts/`.

## Cómo se corrió en la PC de escritorio

Después de hacer commit y push de las reglas, y Pull en esa PC. En la ventana de WSL, que tiene que quedar abierta:

```bash
cd ~/vul4py && R=$(ls -d /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py | head -1) && for f in "$R"/code/scripts/{run_mas_modelos.sh,mas_modelos.py,run_estricto.sh,juez_estricto.py,juez_viejos.py,disfraz_viejos.py,aplicar_entero.py}; do tr -d '\r' < "$f" > scripts/$(basename "$f"); done && (nohup bash scripts/run_mas_modelos.sh > /dev/null 2>&1 < /dev/null &) ; sleep 90; bash scripts/run_mas_modelos.sh avance
```

Para ver cómo va: `bash ~/vul4py/scripts/run_mas_modelos.sh avance`. Si se corta, se lanza otra vez con el mismo comando y sigue desde donde quedó. Si el plan de
Claude llega a su límite, espera y sigue solo. Al terminar deja los resultados en esta carpeta y en [`../v26_juez_estricto/`](../v26_juez_estricto/): solo falta el commit.
