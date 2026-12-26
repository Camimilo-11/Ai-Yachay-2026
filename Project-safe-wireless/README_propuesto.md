# Safe Wireless

> **Propuesta de README** (26-dic-2026). Si te parece bien, reemplaza con este archivo el `README.md` actual; las secciones de replicación y estructura del README actual se pueden pegar al final sin cambios.

**¿Se puede saber si hay una persona, y dónde está, usando solo señales de radio, sin cámaras y sin que lleve nada encima?**

Safe Wireless estudia una pieza de esa pregunta: si modelar el ruido de la señal con el algoritmo EM (*expectation–maximization*) ayuda a detectar y ubicar personas. La meta a largo plazo es buscar personas bajo escombros; este trabajo no simula escombros.

**Estado (26 de diciembre de 2026).** Hay diez versiones, de v0 a v9, entre septiembre y noviembre. A partir de ahora el proyecto sigue en dos líneas:

- **Línea A, datos públicos.** Sin hardware. Es donde EM dio una ganancia clara.
- **Línea B, capturas propias con un ESP32.** Depende de conseguir la placa y un espacio fijo.

## Empieza aquí

| Para... | Abre |
|---|---|
| ver qué se hizo en cada versión y sus resultados | [`experiments/README.md`](experiments/README.md) |
| ver qué se fijó antes de correr cada versión | [`prereg/`](prereg/README.md) |
| leer el paper anterior (simulación y piloto) | [`report/manuscrito_v3/`](report/manuscrito_v3) |
| correr la simulación de v0 o abrir la demo | las secciones de replicación del README actual |

## Resultados principales

| Hallazgo | Valor | Versión |
|---|---|---|
| En simulación, EM no mejora la ubicación: "siempre el centro" falla menos | 2,36 m frente a 3,53 m (6 nodos, una semilla) | v0 |
| En los datos públicos de DFLT, el aprendizaje EM explica casi todo el acierto del sistema | 113,2 → 37,8 cm; mejora en 18 de 18 casos | v2 |
| Lo mismo con una trayectoria que no se usó para aprender | 87,1 → 30,2 cm; mejora en 6 de 6 pliegues | v3 |
| Con 10 % de lecturas eliminadas, algunas corridas se quedan en una meseta | 4 de 4 siguen altas tras 40 pasadas (36,9–41,5 cm) | v4 |
| Un modelo físico del cuerpo registrado antes de capturar no predijo el efecto | magnitud 2,3–13,2 veces menor; signo contrario a 60 cm | v6 |
| Detector propio frente a tres métodos de las referencias, 7 sesiones | BA 0,859 frente a 0,766–0,797; **no establecido** (los IC incluyen 0) | v7 |
| En un enlace vacío, el ruido es una sola gaussiana | σ ≈ 1,5 dB, casi blanco | v6 |
| Costo del EM | Θ(N·I), unos 40 ns por residuo e iteración | v8 |

## Lo que sigue

1. **Línea A.** Confirmar v2–v3 en DFLT con reglas fijadas antes y explicar las mesetas de v4. Después, probar el detector de v7 en un conjunto público de CSI con ESP32.
   - Hay un candidato descargado: *Wi-Fi CSI Dataset for Person Presence Detection Using ESP32* (un cuarto; etiquetas vacío, presente, moviéndose y sin etiqueta).
   - [PENDIENTE: origen, autores y licencia del conjunto. Su README no los trae, y sin ellos no se puede usar en un paper.]
2. **Línea B.** Calcular cuántas sesiones harían falta para que v7 sea concluyente y dejar listo el diseño de v9 actualizado. Se captura solo si hay ESP32 y espacio fijo.

Cada versión nueva empieza con su `prereg/decisiones_vN.txt`, con commit antes de correr.

## Datos privados

Los CSV crudos del ESP32 contienen la MAC del equipo y no se publican. Tampoco se publican las fotos del cuarto, la geometría, las medidas corporales ni los archivos de firmware y configuración de red. `parameter_body = null`: ninguna versión estima todavía un parámetro corporal validado.
