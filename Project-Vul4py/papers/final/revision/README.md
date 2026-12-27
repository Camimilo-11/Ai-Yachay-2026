# Versión corregida del paper

Lista para cuando llegue la revisión. **No se ha enviado**: lo enviado el 3 de diciembre está en [`../paper/`](../paper/) y no se tocó.
Corrige los 24 hallazgos de la [auditoría](../auditoria/INFORME.md) (dos son posteriores) y otros 12 cambios que aparecieron al preparar la revisión. Además agrega lo
que se hizo después del envío, porque no habrá un segundo paper: el juez independiente ([v23](../../../experiments/v23_juez_viejos/)), los parches a medias ([v24](../../../experiments/v24_parches_a_medias/)),
los 24 casos nuevos con Fable 5.2 y un agente general ([v16](../../../experiments/v16_casos_nuevos/), [v21](../../../experiments/v21_juez/)), tres modelos más con un plan escrito antes
([v25](../../../experiments/v25_mas_modelos/)) y cuánto se le escapa al juez ([v26](../../../experiments/v26_juez_estricto/)).

| Archivo | Qué es |
|---|---|
| [`A_Claim_Is_Not_Evidence_revision.pdf`](A_Claim_Is_Not_Evidence_revision.pdf) | El paper corregido (33 páginas) |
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

## Cómo se aplicó lo escrito antes de correr

`regla_del_resumen` y la tabla "Qué frase del paper cambia" están en [`decisiones_juez_viejos.txt`](../../../prereg/decisiones_juez_viejos.txt), y las lecturas de los
parches a medias en [`decisiones_parches_a_medias.txt`](../../../prereg/decisiones_parches_a_medias.txt). Vale siempre la lectura más débil.

| Regla | Qué salió | Qué dice el paper |
|---|---|---|
| Resumen: "the flaw was still there" | 7.1 y 18.3 %, no 43 y 66 % | Las dos medidas, una al lado de la otra |
| Evidencia: ejecutar pruebas deja menos fallas en las dos muestras | Se cumple en las dos lecturas | La conclusión se mantiene |
| Frase 1: "so the tests, not the extra rounds, account for the fall" | 23 de 28 las retira la comprobación simple | Corregida: la mayor parte sale de ejecutar el parche |
| Frase 2: "What helped was demanding evidence" | No se puede decir (4 fallas) | "What helped was running the patch", con las pruebas de ataque y el control simple al lado |
| Frase 3: "must be checked with executed security tests" | En GPT-6.2 Sol la comprobación simple retira 3 de 13 | Vuelve la forma enviada |
| Frase 4 (nueva): el Modo C entrega más arreglos correctos | Sí contra el control simple; contra el formato arreglado, no | 4.10 dice las dos cosas |
| Casos nuevos: al menos 90 % de las afirmaciones del Modo C correctas ([plan](../../../prereg/decisiones_casos_nuevos.txt)) | 7 de 21 | 4.11 empieza por ahí: "The planned hypothesis was rejected" |
| Tres modelos más: si se cumplen H1 y H2 ([plan](../../../prereg/decisiones_mas_modelos.txt)) | p = 0.0003 y 0.0195 | "the two planned hypotheses hold", con los límites en el párrafo siguiente |
| Lo que nota el juez: 80 % o más de lo que el aviso nombra ([plan](../../../prereg/decisiones_juez_estricto.txt)) | 96 y 95 % | "notice nearly all of what the advisory names", con las otras cifras al lado |

## Compilar

`pdflatex main`, `bibtex main` y dos veces más `pdflatex main`, dentro de `paper/`. En Overleaf: subir el zip y elegir pdfLaTeX.
