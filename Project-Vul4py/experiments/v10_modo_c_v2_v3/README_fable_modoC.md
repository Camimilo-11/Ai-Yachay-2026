# Modo C v3 con Claude Fable 5.2 en los 65 casos de confirmacion (prereg/decisiones_modo_c_fable.txt)

Corrida: 14 de diciembre de 2026, termino 06:41 UTC. Datos en `modoC3_fable.tgz` (`cf_65/`). 15 llamadas a Fable,
0.57 M tokens de entrada y 0.36 M de salida, 22.91 USD al precio de API (por el plan). La regla secundaria de cobertura
se fijo antes de abrir estos registros (prereg/regla_afirmacion_calibrada.txt).

| 65 casos | VRR | Afirmaciones | Falsas | FAR (Wilson 95 %) | Rendimiento seguro |
|---|---|---|---|---|---|
| Opus, Modo C v3 | 42/65 = 64.6 % | 57 | 20 | 35.1 % (24.0-48.1) | 56.9 % |
| Opus, Modo C v3 + cobertura 1.0 | 42/65 | 40 | 8 | 20.0 % (10.5-34.8) | 49.2 % |
| **Fable, Modo C v3** (principal) | **49/65 = 75.4 %** | 58 | 13 | **22.4 % (13.6-34.7)** | **69.2 %** |
| **Fable, Modo C v3 + cobertura 1.0** | 49/65 | 34 | **2** | **5.9 % (1.6-19.1)** | 49.2 % |

| Sin los 10 casos del piloto del v3 (55) | VRR | Afirmaciones | Falsas | FAR | Rendimiento seguro |
|---|---|---|---|---|---|
| Opus, Modo C v3 | 65.5 % | 50 | 16 | 32.0 % | 61.8 % |
| Fable, Modo C v3 | 80.0 % | 50 | 9 | 18.0 % (9.8-30.8) | 74.5 % |
| Fable, Modo C v3 + cobertura 1.0 | 80.0 % | 30 | 0 | 0.0 % (0.0-11.4) | 54.5 % |

- Pareado frente a Opus (VRR): 65 casos, solo Fable 9, solo Opus 2, McNemar exacto p = 0.065; sin el piloto, 8 contra 0, p = 0.0078.
- Afirmaciones falsas: Fable comete 13, 12 de ellas tambien las comete Opus; Fable evita 8 de las de Opus y agrega 1 (CVE-2024-4340).
- De las 13 falsas de Fable, 4 son casos cuyo test oficial exige el diseno del fix (excluidos en el Modo B) y 7 fueron de forma o diseno en el diagnostico v8.
- Frente a lo escrito antes: VRR 75.4 % (esperado 75-85 %) y FAR 22.4 % (esperado 15-25 %).
- Con la regla de cobertura, la precision de las afirmaciones llega a 94.1 % (32 de 34), dentro de la hipotesis de >= 90 %, a cambio de afirmar en 34 de 65 casos. El intervalo es amplio (FAR hasta 19.1 %) y los 65 casos ya se usaron antes: es una senal exploratoria, no una confirmacion.
- Cuidado: la pista de lineas es parte de la entrada del benchmark; la regla de cobertura supone que en la practica se conoce la zona vulnerable (por ejemplo, por el advisory).

## Regla sin la pista: nombres del advisory (prereg/regla_afirmacion_advisory.txt, `regla_advisory_modo_c.py`)

| Regla | Opus v3: FAR (afirmaciones) | Fable: FAR (afirmaciones) | Fable: rendimiento seguro |
|---|---|---|---|
| Modo C | 35.1 % (57) | 22.4 % (58) | 69.2 % |
| + nombres del advisory (v2) | 43.2 % (37) | 20.6 % (34) | 41.5 % |
| + cobertura de la pista | 20.0 % (40) | 5.9 % (34) | 49.2 % |

No funciona: en Opus empeora la FAR y en Fable casi no la cambia, a costa de mucho rendimiento seguro. La version 1 (con los bloques de codigo de los advisories) no filtraba nada; la version 2 se fijo despues de verla en Opus y antes de aplicarla a Fable.
