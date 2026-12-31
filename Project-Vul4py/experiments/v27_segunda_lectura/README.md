# v27: segunda lectura de los 31 parches (prereg/decisiones_segunda_lectura.txt)

La sección 4.10 del paper corregido se apoya en la lectura a mano de 31 parches que hizo Claude ([v23](../v23_juez_viejos/)). Aquí la repite una persona, el autor, sin ver la
primera. No usa modelos y no cambia ninguna cifra de los jueces.

**Estado:** reglas, página y análisis listos. El autor leyó 1 con la página original. Sabe leer código, pero no conocía ciberseguridad. Desde la
[adenda 2](../../prereg/decisiones_segunda_lectura.txt) la página trae el código a la vista y explica la parte de seguridad. Faltan 30. La adenda 1 (cuentos sin código) no se llegó a usar.

> **Si vas a leer los parches, no abras todavía** `../v23_juez_viejos/lectura_desacuerdos.md`, `CAMBIOS.md` ni el paper corregido: ahí está la primera lectura.

De cada parche se responde si el ataque del aviso todavía funciona y, si ya no funciona, por qué lo rechaza la prueba oficial. La página enseña antes cómo se
lee un parche de seguridad, con cuatro ejemplos inventados y 9 lecciones, una por tipo de falla. De cada parche muestra el código entero, qué controla el atacante, dónde hace daño y cuándo queda cerrada la falla.
No dice qué modelo lo escribió, qué dijo el juez independiente ni qué dijo la primera lectura.

| Archivo | Qué es |
|---|---|
| `index.html`, `fallas.json`, `parches.json` | la página, las 9 lecciones con la guía de cada parche, y los 31 parches con su código. El autor la usa en claude.ai, donde guarda las respuestas sola; aquí queda la copia exacta |
| `cuentos.json` | los 31 parches contados sin código (adenda 1). No se usaron |
| `analisis_segunda_lectura.py` | análisis escrito antes de leer; `--probar` lo comprueba con respuestas inventadas |
| `respuestas.json` | aparece al terminar: la primera y la última respuesta de cada parche, la seguridad, el motivo y la hora |
| `resultados_segunda_lectura.md` | aparece después: acuerdo, kappa, tabla cruzada y las cifras del paper con cada lectura |

## Lo que hay que saber de esta lectura

- El autor juzga el código, pero las explicaciones y la guía de seguridad las escribió Claude, que también hizo la primera lectura. El acuerdo no es una validación del todo independiente, y el paper lo dirá.
- Cada explicación sale del aviso público, el arreglo oficial, el parche y la prueba que falla. Las pruebas oficiales se corrieron otra vez sobre 29 de los 31 parches y en los otros 2 se
  releyó el registro guardado.
- Al hacerlo se vio que la primera lectura tenía mal el motivo de uno de los 31. Se corrigió antes de empezar la segunda.

## Abrir la copia sin claude.ai

Con Python, desde esta carpeta: `python -m http.server 8000`, y en el navegador `http://localhost:8000`. Así las respuestas quedan solo en ese navegador; el botón «Copiar mis
respuestas», al final de la lección, las saca como texto.
