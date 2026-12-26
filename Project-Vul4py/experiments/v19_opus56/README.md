# v19: Opus 5.6 como reparador, C0 y Modo C v3 en los 95 casos (exploratorio)

Prereg: `prereg/decisiones_opus56.txt`. Corrida el 21-22 de diciembre de 2026 (UTC) en la instancia. Datos: `opus56_95.tgz`
(sha256 1f43ae4fcb4d94cc77e753975c6f5203869506d8c641f17349a7652b296723b8). Tablas: `resultados_opus56.md` (`analisis_opus56.py`).

| 95 casos | VRR | Afirmaciones | Falsas | FAR |
|---|---|---|---|---|
| C0, Opus 5.6 | 66.3 % | 94 | 31 | 33.0 % |
| Modo C v3, Opus 5.6 | 67.4 % | 86 | 27 | 31.4 % |
| C0, Fable 5.2 | 71.6 % | 94 | 26 | 27.7 % |
| Modo C v3, Fable 5.2 | 77.9 % | 85 | 17 | 20.0 % |

- Principal (65): Modo C con Opus 5.6 VRR 66.2 %, FAR 32.2 %. Lo escrito antes era VRR 68-80 % y FAR 18-32 %: ambos quedan apenas fuera, por el lado malo.
- Pareado en los 95, Modo C: Fable verifica 13 que Opus 5.6 no, y Opus 5.6 verifica 3 que Fable no (p = 0.021). En los 65 solos, 9 contra 3 (p = 0.146).
  12 de esos 13 casos tienen senal de memoria en Fable; en los 41 sin senal verifican 31 y 32 (`../v20_memoria/modelos.md`).
- Frente a Opus 5.5 en los 65 no hay diferencia (6 contra 5).
- El pipeline casi no mejora a Opus 5.6: quita 4 afirmaciones falsas de C0 y no agrega ninguna (p = 0.125). 21 de sus 27 falsas ya pasan las pruebas de ataque en la ronda 0, asi que el bucle no tiene nada que corregir: el limite son las pruebas generadas.
- Con Fable, si a C0 tambien se le repara el formato del parche (el pipeline ya lo hace), el pipeline evita 5 afirmaciones falsas y agrega 1 (p = 0.219).
  Sin esa reparacion eran 10 contra 1 (p = 0.012, adenda 2, corregida en la 3): la mitad de la ventaja era formato.
- 14 de las 17 falsas de Fable las repite Opus 5.6 (10 de forma, 3 incompletas, 1 indecidible segun v15; esas etiquetas se corrigieron el 26 de diciembre, `../v15_revision_falsas/correccion.md`).
- Todas las respuestas fueron de claude-opus-5-6. Costo equivalente: 70.31 USD contra 185.51 de Fable (1.10 contra 2.51 por reparacion verificada).
- CVE-2025-5120 tiene el entorno danado en la instancia (ya visto el 20 de diciembre). Sin ese caso la FAR de Opus 5.6 es 26/85 = 30.6 %.
- El empaquetado aviso que falta runs/reeval/v56_c0opus56: no hubo ningun parche que reevaluar por formato.

## Senal de memoria en los casos viejos

En CVE-2019-10800 y CVE-2024-6866 el oraculo exige funciones con el nombre exacto del fix oficial (`sanitize_arg`, `try_match_pattern`).
Esos nombres no estan en el prompt, y Fable los escribio; Opus 5.6 no, y por eso falla ahi. En CVE-2022-29217 los dos escribieron
`is_pem_format` e `is_ssh_key`, que tampoco estan en el prompt. Es un indicio de que los modelos recuerdan fixes publicos, no una prueba.
Se vio al revisar los 13 casos en que solo falla Opus 5.6. La busqueda sistematica en los 95 esta en `../v20_memoria`: es memoria frecuente, sobre todo en Opus 5.5 y Fable.
Consecuencia: parte de la ventaja en los casos viejos puede ser memoria, y los casos nuevos (posteriores al corte) son la prueba que importa.
