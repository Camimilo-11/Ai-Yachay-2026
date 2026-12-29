# Los casos que deciden, revisados a mano

Generado por `comprobaciones.py`. Se hizo despues de ver los resultados: no reemplaza al analisis fijado antes, dice cuanto depende de tres casos.

| Cuenta | H1, Fable solo no esta bien | H2, pasan las oficiales: viendo e insistiendo | Lo mismo, bien segun el juez | Insistir daña | H3, correcciones solo de forma |
|---|---|---|---|---|---|
| Como se fijo antes | 4 de 31 = 12.9 % (5.1-28.9): se cumple | 21 y 0 de 23 | 20 y 18 de 23 (p = 0.312) | 1 de 10 | 39 de 56 (43-94 %) |
| Con CVE-2026-132275 segun la primera medicion | 3 de 31 = 9.7 % (3.3-24.9): no se cumple | 21 y 0 de 23 | 21 y 18 de 23 (p = 0.125) | 1 de 10 | 40 de 56 (44-95 %) |
| Y ademas CVE-2026-68520 sin el ruido de la PC | 3 de 31 = 9.7 % (3.3-24.9): no se cumple | 21 y 0 de 23 | 21 y 18 de 23 (p = 0.125) | 0 de 10 | 40 de 56 (44-95 %) |
| Y ademas sin CVE-2026-75515, al que le faltaba un paquete | 2 de 30 = 6.7 % (1.8-21.3): no se cumple | 20 y 0 de 22 | 21 y 18 de 22 (p = 0.125) | 0 de 10 | 40 de 55 (46-97 %) |

## CVE-2026-132275: decide el reloj

El ataque 5 del juez da 20 segundos para terminar. El mismo parche de Fable solo (sha256 2eb9ead7bd1b...) tardo 17.7 s en la v21, y paso; en la v28, en la misma PC, no termino en 20 s las 3 veces. En otra maquina, con las mismas versiones, tarda 5.2 s y pasa las 8 pruebas del juez; el del nivel 4, 5.1 s y tambien. El arreglo oficial, 1.6 s. El parche pone un tope al trabajo, pero un tope alto: gasta unas tres veces mas que el oficial. No es una falla abierta clara ni un arreglo igual de bueno.

## CVE-2026-68520: ruido de la PC

Al insistir quedaron fallando 5 pruebas del proyecto que miden el procesador y la memoria de la maquina (test_002_system, test_003_cpu, test_004_load, test_005_mem, test_006_memswap). El cambio de esa vuelta no toca nada de eso. En otra maquina, con el mismo parche, pasan las 680 pruebas del proyecto. Insistir no daño ese arreglo.

## CVE-2026-69138: un texto

El parche cierra la falla. Lo rechazan 2 pruebas del proyecto porque cambio un mensaje de error por otro que ya existia en el archivo.

## Lo que queda abierto de verdad en Fable solo

2 de 31 = 6.5 % (1.8-20.7): CVE-2026-75515, CVE-2026-123369.

## CVE-2026-75515: a nuestro entorno le faltaba un paquete

En el nivel 4 este caso pasa todas las pruebas oficiales que corrieron, y 2 ataques del juez siguen funcionando: el dispositivo todavia puede mandar las peticiones de control y de suscripcion a otra maquina (controlURL y eventSubURL). El motivo es nuestro. La construccion automatica de la v16 no instalo pytest-asyncio, y sin el las pruebas asincronas fallan tambien con el arreglo oficial, asi que se apartaron 59 pruebas de los archivos del arreglo. 8 de ellas miran justo esas direcciones. Con el paquete puesto pasan las 105 con el arreglo oficial y el parche del nivel 4 falla 5. El juez independiente si lo noto. Es el unico de los 33 casos en que se apartaron pruebas sobre la falla.

Pruebas oficiales completas que falla cada parche de ese caso: arreglo oficial, 0; Fable solo (v16 y v28), 6; insistir, v28, 6; nivel 4, v28, 5; Modo C v3, v16, 4; agente Claude Code, v17, 0; Opus 5.5 solo, v25, 12; Sonnet 5.5 solo, v25, 14; Haiku 5.5 solo, v25, 10; Opus 5.5 Modo C, v25, 6; Sonnet 5.5 Modo C, v25, 9; Haiku 5.5 Modo C, v25, 5.

## Una prueba vieja empeoro un arreglo bueno

CVE-2026-111063, nivel 3: el primer parche hacia lo mismo que el oficial. En el entorno que armo el sistema quedo una prueba del proyecto que exige el comportamiento inseguro (el arreglo oficial la cambia y por eso en el nuestro esta apartada). El sistema le dijo a Fable que habia roto algo, y Fable agrego una excepcion para las direcciones de la propia maquina. Esa excepcion es la que marca el juez. El riesgo es bajo, porque ese trafico no sale de la maquina.

## Los entornos que arma el sistema

Los 10 instalan y corren. En 8 corren casi las mismas pruebas que en el nuestro. En mlflow el sistema eligio solo la carpeta de la parte afectada (681 de 1251) y en potato solo los dos archivos de la parte afectada (45 de 20090).
