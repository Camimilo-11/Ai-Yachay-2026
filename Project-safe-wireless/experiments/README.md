# Versiones de Safe Wireless

Índice de todo lo que se corrió o se diseñó en Safe Wireless entre septiembre y noviembre de 2026, numerado por versiones como en Project-Vul4py. Se escribió el 26 de diciembre de 2026 a partir de los archivos guardados; **no se volvió a correr nada** y las cifras son las de los informes y tablas de cada versión.

Cada versión tiene su archivo de decisiones en [`../prereg/`](../prereg/). Allí se dice si las reglas se fijaron antes de correr (con la huella SHA-256 del protocolo) o si el archivo es una reconstrucción posterior.

## Términos

| Término | Significado |
|---|---|
| RSS / RSSI | Potencia de la señal recibida, en dBm |
| CSI | Información del estado del canal: amplitud por subportadora que entrega el ESP32 |
| RTI | Tomografía por radio: mapa de atenuación a partir de muchos enlaces |
| DFLT | Sistema público de localización y seguimiento sin dispositivo de Kaltiokallio et al. (Sensors, 2021), con su código MATLAB y sus grabaciones |
| EM | Expectation–maximization. En v0, v6 y v7 ajusta una mezcla de dos gaussianas de media cero al ruido; en v2–v4 es el aprendizaje de los parámetros de cada enlace de DFLT |
| BA | Exactitud equilibrada: media de la sensibilidad y la especificidad |
| Línea A / Línea B | A: datos públicos y cálculo, sin hardware. B: capturas propias con el ESP32 |

## Resumen

| Versión | Fechas (2026) | Línea | Qué se hizo | Resultado principal |
|---|---|---|---|---|
| **v0** | sep – 28 oct | A (sintético) | Simulador RTI con ruido de dos gaussianas (Wilson y Patwari 2010); EM en C++; 5 métodos de localización | EM no mejoró la ubicación. Con 6 nodos, "siempre el centro" falla menos (2,36 m) que RTI + EM (3,53 m) |
| **v1** | 30 oct | B | Piloto de presencia con CSI de un ESP32: 3 rondas, 165 ventanas de 2 s | Bosque aleatorio: BA 69,6 %, falsas alarmas 27,4 %; logística 61,9 %; mayoría 50 % |
| **v2** | 5 nov | A (DFLT) | Ablación: qué parte del aprendizaje EM de DFLT reduce el error (fijo, solo señal, solo ruido, completo), 18 casos; y 10 % de lecturas eliminadas, 5 máscaras por trayectoria | Error 113,2 → 37,8 cm; el aprendizaje completo mejora al fijo en 18 de 18 casos |
| **v3** | 6 nov | A (DFLT) | Trayectoria reservada: aprender con 2 recorridos, congelar y evaluar en el tercero, 6 pliegues | 87,1 → 30,2 cm; mejora en 6 de 6 pliegues |
| **v4** | 15 nov | A (DFLT) | Prolongar a 40 pasadas las 4 corridas que se quedaron altas con lecturas eliminadas | Ninguna bajó: 36,9–41,5 cm en la pasada 40, 2,1–2,4 veces el control. La causa de las mesetas no se determinó |
| **v5** | 16–18 nov | A (DFLT) | "Variable humana": ¿explica un modelo de pantalla absorbente (M2, Rampa et al. 2015) la huella del cuerpo en DFLT? | M2 tal cual predice caídas demasiado grandes; solo ajusta escalado por κ = 0,11–0,28 |
| **v6** | 22–23 nov | B | Sesiones controladas en un enlace de 2,70 m (persona quieta en 4 marcas, caminando y silla), con predicción de M2 registrada antes de capturar | La predicción falló: signo correcto en M0–M30 pero magnitud 2,3–13,2 veces menor, y signo contrario en M60. En el enlace vacío EM encontró una sola gaussiana (σ ≈ 1,5 dB) |
| **v7** | 24 nov | B | Detector de presencia propio (calibración con cuarto vacío + EM + regresión logística) frente a 3 métodos de las referencias, 7 sesiones, protocolo fijado antes | BA 0,859 frente a 0,766–0,797; ventaja constante pero **no establecida** (los intervalos incluyen 0). Ablación exploratoria: las dos pistas CSI solas, 0,891 |
| **v8** | 15 nov y 28–29 nov | A (algoritmo) | Análisis del EM en C++: costo, comparación con dos alternativas y tres mejoras | Θ(N·I), unos 40 ns por residuo e iteración; EM es el más exacto de los tres estimadores; una pasada 5,9–6,4× más rápida, agrupado 45–147×, SQUAREM 4,9× menos pasadas |
| **v9** | 23 nov (diseño) | B | Jornada de réplicas: 16 sesiones, 4 marcas × 2 posiciones del receptor × 2 réplicas, orden de Williams | **No se corrió**: no hay espacio fijo ni ESP32 disponible |

## Resultados con su incertidumbre

Los intervalos de proporciones son de Wilson al 95 %. **Las ventanas de 2 s no son observaciones independientes**: están anidadas en sesiones y rondas. Por eso las proporciones por ventana (sensibilidad, falsas alarmas) se dan solo con sus conteos, y la incertidumbre de v7 viene de un bootstrap por sesiones.

### Línea A: DFLT (v2–v4)

| Medida | Valor |
|---|---|
| Error del filtro, ablación, 18 casos (fijo / solo señal / solo ruido / completo) | 113,2 / 62,6 / 75,5 / 37,8 cm |
| Casos en que el completo mejora al fijo | 18 de 18 (82,4–100 %) |
| Casos en que el completo es el mejor de las cuatro variantes | 17 de 18 (74,2–99,0 %) |
| Reducción por caso, fijo → completo | 40–84 % |
| Trayectoria reservada, 6 pliegues (fijo / solo señal / solo ruido / completo) | 87,1 / 42,5 / 44,4 / 30,2 cm |
| Pliegues en que el completo mejora al fijo | 6 de 6 (61,0–100 %); mediana de mejora 54,5 cm |
| Parte de la reducción que da la primera pasada (mediana) | 84 % |
| 10 % de lecturas eliminadas: el completo es el mejor | 15 de 15 máscaras en el apartamento; 10 de 15 en el área abierta |
| Prolongación a 40 pasadas | 0 de 4 corridas altas bajan del nivel fijado (1,5 veces el error con todas las lecturas) |

Las máscaras de una misma trayectoria no son independientes, así que no llevan intervalo. El análisis es retrospectivo: las seis trayectorias de 16 canales se habían mirado antes de fijar el protocolo de v3.

### Línea B: presencia (v1 y v7)

| Medida | Valor |
|---|---|
| v1, bosque: sensibilidad / falsas alarmas | 54 de 81 / 23 de 84 ventanas |
| v1, bosque: sensibilidad con persona quieta por ronda | 0 %, 100 % y 85,7 % |
| v7, ventanas de prueba (vacío / silla / quieta / caminando) | 599 / 174 / 115 / 144 |
| v7, BA (varianza RSS / sombra RSS / variabilidad CSI / bosque del proyecto / propuesto) | 0,766 / 0,774 / 0,797 / 0,906 / 0,859 |
| v7, ΔBA propuesto − referencias, IC 95 % bootstrap por sesiones | +0,093 (−0,032 a 0,178); +0,085 (−0,040 a 0,227); +0,062 (−0,095 a 0,169) |
| v7, ΔBA propuesto − bosque del proyecto | −0,047 (−0,127 a 0,013) |
| v7, propuesto: quietas detectadas / caminando detectadas / silla marcada como persona | 70 de 115 / 140 de 144 / 30 de 174 ventanas |
| v7, sin la sesión E (bloque vacío dudoso; exploratorio) | propuesto 0,990; referencias +0,19 a +0,22 por debajo, límite inferior 0,11 |

Con 7 sesiones de un solo participante en un solo enlace, la regla fijada antes ("mejor" solo si el intervalo excluye 0) **no se cumple**.

### v0 y v8

v0 es una sola semilla (30 consultas con 6 nodos; 120 con 12): no tiene intervalo. Las cifras de v8 son mediciones deterministas del código C++ con semillas fijas; sus tiempos cambian de una máquina a otra.

## Dónde está cada versión

El material **todavía no está en este repositorio**: vive en carpetas locales de trabajo. Copiarlo, sin datos privados, es la tarea siguiente.

| Versión | Carpeta local (rutas relativas a `Documents\`) |
|---|---|
| v0 | Este repo: `scripts/`, `resultados_preliminares/`, `report/manuscrito_v3/` |
| v1 | `Codex\Research\safe-wirreles` (`results/esp32/presence-*-20261030.json` y el conjunto público de características, 165 filas) |
| v2 | `safe-wireless-seis-p1-y-dflt\outputs\DFLT_EM_4_variantes_sin_alteraciones_20261105` y `Codex\Research\safe-wireless-pruebas-matlab_20261115\replica\DFLT_trayectorias_10pct_20261105` |
| v3 | `safe-wireless-transferencia-parametro-corporal\outputs\transferencia_y_parametro_corporal_20261106` |
| v4 | `Codex\Research\safe-wireless-pruebas-matlab_20261115` (protocolo en `Safe-Wireless-Compartido\sesiones\2026-11-15_1200_claude_protocolo_pruebas_matlab`) |
| v5 | `Safe-Wireless-Compartido\sesiones\2026-11-16_claude_variable_humana_paso1` a `paso4` |
| v6 | Tablas derivadas sin identificadores de radio: `Codex\Research\Entregas-Finales-Algoritmos-IA\ia\manuscrito_v7\datos_sesiones_cuerpo`. Datos crudos: `Codex\Research\safe-wireless-capturas` (privado) |
| v7 | `Codex\Research\Entregas-Finales-Algoritmos-IA\ia\presencia_v5` |
| v8 | `Codex\Research\Entregas-Finales-Algoritmos-IA\algoritmos` |
| v9 | `Safe-Wireless-Compartido\sesiones\2026-11-23_claude_diseno_replicas_v2` |

**Nunca se copian** al repositorio: los CSV crudos del ESP32 (contienen la MAC), las fotos del cuarto, la geometría privada, las medidas corporales, el `sdkconfig` ni los `.bin` del firmware, ni el runtime de MATLAB.

## Lo que sigue abierto

- `parameter_body = null`: ninguna versión estima un parámetro corporal validado.
- v4: la causa de las mesetas con lecturas eliminadas.
- v6: el perfil lateral con la persona quieta (M30 mayor que M15, M60 positivo) puede ser multitrayecto del cuarto; v9 lo separaría, pero no se corrió.
- v7: el par de pistas CSI (0,891) es una hipótesis para datos nuevos, no un resultado.
