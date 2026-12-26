# Versión corregida del paper

Lista para cuando llegue la revisión. **No se ha enviado**: lo enviado el 3 de diciembre está en [`../paper/`](../paper/) y no se tocó.
Corrige los 22 hallazgos de la [auditoría](../auditoria/INFORME.md) y otros 11 que aparecieron al preparar la revisión.

| Archivo | Qué es |
|---|---|
| [`A_Claim_Is_Not_Evidence_revision.pdf`](A_Claim_Is_Not_Evidence_revision.pdf) | El paper corregido (24 páginas) |
| [`cambios_marcados.pdf`](cambios_marcados.pdf) | Lo mismo con los cambios a la vista: rojo = quitado, azul = nuevo |
| [`CAMBIOS.md`](CAMBIOS.md) | Cada cambio: dónde, qué decía, qué dice y con qué evidencia. **La sección 7 es lo que falta confirmar** |
| [`respuesta_a_revisores.md`](respuesta_a_revisores.md) | Borrador en inglés, con notas en español. No tiene comentarios inventados |
| [`paper_revision_overleaf.zip`](paper_revision_overleaf.zip) | El LaTeX listo para subir a Overleaf |
| [`paper/`](paper/) | El mismo LaTeX, suelto |
| [`auditoria/`](auditoria/) | La auditoría adaptada a este texto |

## Comprobar las cifras

Desde la carpeta del proyecto, con Python 3.10 o más nuevo y sin instalar nada:

```
python papers/final/revision/auditoria/auditar_revision.py --autoprueba
```

Tarda unos segundos. Tiene que terminar con `"fallos": []`. Si cambias una cifra o una frase del paper, también hay que cambiarla en
`auditoria/paper_marcado.txt` o en la lista `FRASES` de `auditar_revision.py`; si no, la auditoría falla y dice en qué línea.

## Cuando termine el juez independiente

1. Busca `PENDING RESULT: INDEPENDENT JUDGE` en `paper/main.tex` (final de la sección 4.9). Ahí dice qué añadir y dónde.
2. Aplica lo que quedó escrito antes de correr, en [`decisiones_juez_viejos.txt`](../../../prereg/decisiones_juez_viejos.txt): `regla_del_resumen` y, en la adenda 1, la tabla
   "Qué frase del paper cambia". Sus citas son del paper enviado. Aquí el resumen ya usa la forma prudente de dos de ellas, y el resultado decide si se quedan así:

   | Frase de la adenda | Cómo está aquí | Puede volver a |
   |---|---|---|
   | frase 2: "What helped was demanding evidence" | "What helped was running the patch", con las pruebas de ataque y el control simple al lado | nombrar las pruebas de ataque como parte de lo que ayudó, si sale clara o débil la pregunta 2, o la 3 en fallas contra el control simple |
   | frase 3: "must be checked with executed security tests" | "must be checked by running it" | la forma enviada, si en GPT-6.2 Sol el control simple retira la mitad o menos |
   | frase 4 (nueva): el Modo C entrega más arreglos correctos que comprobar el parche | no está | añadirse en 4.8, solo si la pregunta 3 sale clara o débil contra los dos controles; si solo sale contra el simple, se queda lo que ya dice 4.8: reparar el formato da lo mismo |

3. Marca las cifras nuevas en `paper_marcado.txt` y vuelve a correr la auditoría.
4. Añade el resultado a la respuesta B3 de `respuesta_a_revisores.md`.
5. Compila y cambia los dos PDF y el zip.

## Compilar

`pdflatex main`, `bibtex main` y dos veces más `pdflatex main`, dentro de `paper/`. En Overleaf: subir el zip y elegir pdfLaTeX.
