# Safe Wireless

**¿Se puede saber dónde está una persona usando solo señales de radio, sin cámaras y sin que lleve nada encima?**

Safe Wireless estudia una parte de esa pregunta: si conocer mejor el ruido de la señal ayuda a ubicar mejor. La ubicación se prueba en simulación. Aparte hay un piloto pequeño con mediciones reales de un ESP32, un chip con Wi-Fi de bajo costo.

**En resumen**

- El algoritmo que se probó (EM) aprende bien cómo es el ruido de la señal.
- Eso no mejoró la ubicación. Con 6 antenas, responder siempre "está en el centro de la sala" falla menos que los métodos que sí miran la señal.
- El piloto con ESP32 distingue una sala vacía de una con una persona y acierta cerca del 70 % de las veces. Con la sala vacía da 27 % de falsas alarmas.
- Es investigación en curso. Todavía no sirve para encontrar personas en la vida real.

[Paper en PDF (inglés)](report/manuscrito_v3/Project_Safe_Wireless_V3.pdf) · [Introducción](#introducción) · [Cómo replicarlo](#cómo-replicarlo) · [Estructura del repo](#estructura-del-repo) · [Resultados](#resultados) · [Conclusiones](#conclusiones)

![Sala simulada vista desde arriba, con seis antenas en el borde y las líneas de señal entre ellas. Un círculo verde marca la posición real y un rombo naranja la posición calculada, a 3,37 metros.](demo/captura.png)

*La demo incluida en el repo. El círculo verde es la posición real del objetivo simulado y el rombo naranja es la que calculó el método RTI + EM. Este caso, con 3,37 m de error, está cerca del promedio de ese método con 6 antenas (3,53 m).*

## Introducción

### La idea

Cuando algo se cruza entre dos antenas, la señal que va de una a la otra se debilita un poco. Si rodeas una sala con varias antenas, cada par da una pista. Con todas las pistas juntas se puede calcular en qué punto de la sala está ese algo. Esta técnica se llama tomografía por radio, o **RTI** (*radio tomographic imaging*).

La meta a futuro es ayudar a buscar personas bajo escombros, donde una cámara no ve nada. Este trabajo es un primer paso y no simula escombros.

### El problema

La señal también sube y baja sola, aunque nadie se mueva. Ese ruido se mezcla con las pistas y desvía la posición calculada.

### La pregunta

**EM** (*expectation-maximization*) es un algoritmo que puede aprender cómo es ese ruido a partir de mediciones con la sala vacía. Si el sistema conoce mejor el ruido, ¿ubica mejor?

### Cómo se probó

1. Un simulador crea una sala de 6,4 × 6,4 m con 6 o 12 antenas en el borde (15 o 66 pares) y un objetivo quieto en algún punto.
2. A cada señal le agrega un ruido con dos partes: una pequeña (cerca de 1 dB) y una grande (cerca de 3 dB). Esos valores vienen de mediciones reales publicadas por [Wilson y Patwari (2010)](https://doi.org/10.1109/TMC.2009.174).
3. EM aprende el ruido con datos simulados de la sala vacía.
4. Cinco métodos calculan la posición del objetivo y se mide a cuántos metros quedó cada uno.

Los métodos, con el nombre que tienen en los archivos y gráficos:

- **RTI** (`RTI_Tikhonov`). Arma un mapa de la sala con las pistas y elige el punto más marcado.
- **RTI + EM** (`RTI_EM_Fisher`). Lo mismo, ajustado con el ruido que aprendió EM.
- **Control** (`Tikhonov_equivalente_Fisher`). RTI normal, con el mismo nivel de suavizado que resulta de usar EM. Sirve para ver si EM aporta algo más.
- **K-NN** (`KNN`). Compara la señal con mediciones guardadas de cada punto de la sala y promedia las posiciones más parecidas.
- **Centro** (`Centro_constante`). Responde siempre el centro de la sala, sin mirar la señal.

## Cómo replicarlo

Puedes ver la demo sin instalar nada, o correr la simulación y obtener los mismos números de esta página. Todo usa la misma semilla (el número que fija el azar), así que el resultado no cambia: las cifras publicadas se hicieron en Windows y se repitieron idénticas en Linux.

### 1. Baja la carpeta

Este repositorio tiene otros proyectos que pesan casi 500 MB. Con estos comandos bajas solo Safe Wireless, unos 20 MB. Necesitas Git 2.25 o más nuevo.

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/Camimilo-11/Ai-Yachay-2026.git
cd Ai-Yachay-2026
git sparse-checkout set Project-safe-wireless
cd Project-safe-wireless
```

¿No usas Git? En la [página principal del repositorio](https://github.com/Camimilo-11/Ai-Yachay-2026) elige **Code → Download ZIP**. Así bajas el repositorio completo. Después entra a la carpeta `Project-safe-wireless`.

### 2. Abre la demo

Haz doble clic en `demo/index.html`. Funciona sin internet. Puedes cambiar el escenario y el método, y ver qué tan lejos quedó cada cálculo.

### 3. Corre la simulación

Necesitas Python 3.10 o más nuevo y el compilador `g++`, porque EM está escrito en C++. El programa lo compila solo la primera vez.

**Windows.** Instala [MSYS2](https://www.msys2.org), abre la terminal *MSYS2 UCRT64* y ejecuta `pacman -S mingw-w64-ucrt-x86_64-gcc`. Después, en PowerShell, dentro de la carpeta del proyecto:

```powershell
$env:Path = 'C:\msys64\ucrt64\bin;' + $env:Path
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "numpy>=1.24" "matplotlib>=3.7"
.\.venv\Scripts\python.exe scripts\ejecutar_integracion.py --quick --suite --output results\rapida
.\.venv\Scripts\python.exe scripts\ejecutar_integracion.py --output results\completa
```

**Linux (Ubuntu o Debian).**

```bash
sudo apt install g++ python3-venv
python3 -m venv .venv
.venv/bin/python -m pip install "numpy>=1.24" "matplotlib>=3.7"
.venv/bin/python scripts/ejecutar_integracion.py --quick --suite --output results/rapida
.venv/bin/python scripts/ejecutar_integracion.py --output results/completa
```

Las dos últimas líneas son las dos corridas: la rápida (6 antenas, 9 escenarios) y la completa (12 antenas). Cada una tarda unos segundos.

### 4. Compara tus números

Los números de cada par de archivos deben ser los mismos:

- **Rápida:** `results/rapida/comparison.csv` y [`integracion_verificada_comparison.csv`](resultados_preliminares/integracion_verificada_comparison.csv)
- **Completa:** `results/completa/comparison.csv` y [`integracion_completa_comparison.csv`](resultados_preliminares/integracion_completa_comparison.csv)

### Si algo falla

- **"Instala g++ con C++17…"**: no se encuentra el compilador. En Windows, revisa que exista la carpeta de la primera línea de PowerShell, y vuelve a ejecutar esa línea si abriste otra ventana.
- **"La salida debe ser una carpeta nueva"**: ya usaste ese nombre. Cambia lo que va después de `--output`.
- **macOS**: no está probado. Apple no admite la opción `-static`. Si la compilación falla, quítala de `FLAGS` en [`compilar_cpp.py`](scripts/core/compilar_cpp.py).

Hay 29 pruebas automáticas. Para correrlas, instala también `pytest`, `pandas` y `scipy` en el mismo entorno y ejecuta `python -m pytest scripts/core` con ese Python.

El piloto con ESP32 no se puede repetir desde aquí, porque sus datos y su código no están en este repositorio.

## Estructura del repo

**Código**

- [`scripts/ejecutar_integracion.py`](scripts/ejecutar_integracion.py): el programa que corres. Genera los datos, aplica EM y compara los métodos.
- [`scripts/core/em.cpp`](scripts/core/em.cpp): el algoritmo EM, en C++.
- [`scripts/core/simulacion_rti_em_knn.py`](scripts/core/simulacion_rti_em_knn.py): las antenas, el mapa de la sala, RTI y K-NN.
- [`scripts/core/wifi_rti/`](scripts/core/wifi_rti): generador de señales, experimento, evaluación y gráficos.

**Resultados y paper**

- [`resultados_preliminares/`](resultados_preliminares): tablas, gráficos y configuración de los resultados de esta página.
- [`demo/`](demo): visor interactivo de los resultados.
- [`report/manuscrito_v3/`](report/manuscrito_v3): el paper más reciente (noviembre de 2026), en PDF y LaTeX. En [`report/`](report) están las versiones anteriores.

**Archivos comprimidos**

- [`Project-safe-wireless-reproduccion.zip`](Project-safe-wireless-reproduccion.zip): datos crudos de las corridas publicadas y documentación técnica. Para ejecutar usa `scripts/`, porque el código del ZIP es una versión anterior.
- [`Project-safe-wirelessV.2-repoducition.zip`](Project-safe-wirelessV.2-repoducition.zip): avance de una app de escritorio, con capturas. No funciona por sí sola.

## Resultados

### EM sí aprende el ruido

EM se acerca a los valores con los que se generó el ruido, sin conocerlos de antemano. El tamaño es la desviación estándar.

| | Valor real | EM con 6 antenas | EM con 12 antenas |
|---|---|---|---|
| Proporción de ruido pequeño | 0,548 | 0,541 | 0,516 |
| Tamaño del ruido pequeño (dB) | 0,971 | 1,060 | 0,997 |
| Tamaño del ruido grande (dB) | 3,003 | 2,938 | 2,968 |

Con datos que no había visto, también describe el ruido un poco mejor que una curva normal simple: −2,101 frente a −2,145 de log-densidad media con 6 antenas (más alto es mejor).

### Pero eso no mejora la posición

Error en metros, menos es mejor. Se probaron 30 posiciones con 6 antenas y 120 con 12. El RMSE es otro promedio del error, que castiga más las fallas grandes.

| Método | 6 antenas: error medio | 6 antenas: RMSE | 12 antenas: error medio | 12 antenas: RMSE |
|---|---|---|---|---|
| Centro | **2,36** | **2,52** | 2,48 | **2,65** |
| K-NN | 2,53 | 2,84 | 2,41 | 2,68 |
| RTI + EM | 3,53 | 4,01 | 2,43 | 3,25 |
| Control | 3,53 | 4,01 | 2,43 | 3,25 |
| RTI | 3,65 | 4,11 | **2,33** | 3,15 |

- **Con 6 antenas gana el centro.** Los métodos que miran la señal fallan más que uno que la ignora.
- **Con 12 antenas todos quedan a 15 cm unos de otros.** RTI tiene el menor error medio, pero sus fallas son más grandes: su RMSE supera al de K-NN y al del centro.
- **EM no es lo que mueve el resultado.** RTI + EM falla 12 cm menos que RTI con 6 antenas y 10 cm más con 12. El control da exactamente los mismos números que RTI + EM. Lo único que cambia es cuánto se suaviza el mapa, y eso RTI ya lo podía ajustar solo.

### En condiciones más difíciles

La corrida rápida incluye ocho variantes del caso de 6 antenas: más ruido, lecturas redondeadas, pérdidas de señal y otros cambios.

![Gráfico de barras con el error medio de cuatro métodos en ocho escenarios. La barra azul, que es responder siempre el centro, es la más baja en todos.](resultados_preliminares/integracion_verificada_comparison.png)

- Ningún método falló menos que el centro (barra azul) en ningún escenario.
- En `correlacion`, el ruido de cada momento depende del anterior, algo que el modelo no contempla. EM no terminó de ajustarse en 600 pasos.
- `margen_5ghz` no aparece en el gráfico. La señal era tan débil que solo llegaba algo entre 4 de los 15 pares de antenas, y el programa no da una posición con tan pocos datos.

### Piloto con ESP32: ¿hay alguien en la sala?

Esta parte es distinta. Usa mediciones reales y solo responde si hay o no una persona, no dónde está. Un ESP32 registró la señal Wi-Fi en tres rondas, y en cada una hubo momentos con la sala vacía, con una persona quieta y con una persona caminando. Un modelo (*random forest*) aprendió con dos rondas y se probó con la tercera, rotando las tres.

![Izquierda: matriz de aciertos y errores del modelo sobre 165 ventanas. Derecha: 70,1 % de precisión, 61,9 % de detección con persona quieta, 71,8 % caminando y 27,4 % de falsos positivos.](report/manuscrito_v3/presence-model-20261030.png)

- Acertó en 115 de 165 ventanas (tramos de dos segundos).
- Detectó mejor a la persona caminando (72 %) que quieta (62 %).
- Dio falsa alarma en el 27 % de las ventanas con la sala vacía.
- Fue inestable: en una de las rondas no detectó ni una vez a la persona quieta.

### Hasta dónde llegan estos resultados

- La ubicación es toda simulada: un solo objetivo quieto, sin paredes, muebles ni escombros.
- Cada configuración se corrió con una sola semilla. Con otras semillas el orden entre métodos cambia. Puedes verlo si agregas `--replicas 30` a la corrida completa, con otra carpeta de salida.
- K-NN juega con ventaja, porque las posiciones de prueba están en los mismos puntos donde se guardaron sus mediciones.
- El piloto con ESP32 se hizo en un solo lugar, las etiquetas las puso el autor y cada ronda necesitó medir antes la sala vacía.

## Conclusiones

1. **Conocer mejor el ruido no bastó para ubicar mejor.** EM describió bien el ruido, pero esa ganancia no llegó a la posición.
2. **Tal como se usa aquí, EM no agrega nada que RTI no pudiera hacer solo.** Con el suavizado equivalente, RTI dio exactamente los mismos resultados.
3. **Comparar con algo muy simple cambia la lectura.** Sin el centro como referencia, un error de 3,5 m podría parecer aceptable. En esta sala es peor que no mirar la señal.
4. **Un ESP32 capta señales de presencia, pero todavía se equivoca demasiado** para usarlo fuera de una prueba.

**Qué sigue.** Dar a cada par de antenas un peso según su propio ruido, repetir la comparación con muchas semillas y medir en una sala real con varias antenas.

## Paper y créditos

El [paper](report/manuscrito_v3/Project_Safe_Wireless_V3.pdf) (15 páginas, en inglés) tiene las ecuaciones, los estudios relacionados y el detalle de los límites. Es un manuscrito de trabajo, sin revisión por pares.

- **Autor:** Camilo Vásquez, estudiante de Computación en Yachay Tech, Ecuador. [Portafolio](https://portafolio-8sdvnm.amplify.app) · [GitHub](https://github.com/Camimilo-11)
- **Base del método:** J. Wilson y N. Patwari, *Radio Tomographic Imaging with Wireless Networks*, IEEE Transactions on Mobile Computing, 2010. [doi.org/10.1109/TMC.2009.174](https://doi.org/10.1109/TMC.2009.174)
- **Código de terceros:** `upstream_contract.py` y `upstream_features.py` vienen de [wifi-sensing-human-presence](https://github.com/IsukaW/wifi-sensing-human-presence), de Isuka Wataliyadda, con licencia MIT.
