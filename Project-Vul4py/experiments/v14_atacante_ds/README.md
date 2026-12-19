# v14: atacante independiente (DeepSeek v4 Pro) como verificador de las afirmaciones de Fable

Prereg: prereg/decisiones_atacante.txt (+ Adenda 1: cambio de Opus a DeepSeek antes de generar tests).
Corrida: scripts/run_atacante_ds.sh, 2026-12-19 04:01-05:03 UTC, sin relanzar (se recargo saldo durante la corrida). Datos: runs/atacante_ds (de atacante_ds.tgz).
Analisis: analisis_atacante.py -> resultados_atacante.md. La cobertura reproduce el resultado previo (34 afirmaciones, 2 falsas).

Resultado (regla prerregistrada: rompe si algun test que reproduce falla con el parche):
- Sensibilidad: 5/13 falsas rotas = 38.5% (17.7-64.5).
- Falsas alarmas: 12/45 correctas rotas = 26.7% (16.0-41.0).
- Modo C + atacante: 41 afirmaciones, FAR 19.5% (vs 22.4%), rendimiento seguro 50.8% (vs 69.2%).
- Modo C + atacante + cobertura: 25 afirmaciones, 1 falsa, FAR 4.0% (0.7-19.5), rendimiento seguro 36.9% (vs 49.2% con solo cobertura).
- 11 de las 12 falsas alarmas tienen al menos un test que tambien falla con el fix oficial (tests demasiado estrictos). Diagnostico, no regla: en uso real no hay fix oficial para filtrarlos.
- Tests: 171; reproducen 163; estrictos con el fix oficial 52. Un caso sin tests (CVE-2024-34078).
- Tokens: entrada 961,475; salida 1,019,724. Costo real ~2.5 USD (horario fuera de pico).

Conclusion: el atacante, tal como se fijo, no sirve como verificador: detecta menos de la mitad de las falsas y rompe una de cada cuatro correctas. No se cumple la condicion de uso_siguiente; no se usa en el bucle de reparacion.
