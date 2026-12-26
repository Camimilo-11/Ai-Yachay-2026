# Corrección del 26 de diciembre de 2026

La clasificación original (`clasificacion.csv`) se hizo leyendo el mensaje de la prueba oficial que falla, sin ejecutar nada. Al contrastarla con el juez
independiente de la [v23](../v23_juez_viejos/lectura_desacuerdos.md), 6 de las 17 etiquetas estaban mal. `clasificacion.csv` se deja como estaba, porque lo leen
los análisis de la v19 y la v23; la versión corregida es `clasificacion_corregida.csv`. Las dos las hizo Claude, y la corrección se hizo conociendo lo que dijo el
juez: **falta un revisor humano**.

| Caso | Antes | Ahora | Por qué |
|---|---|---|---|
| CVE-2024-53865 | incompleto, alta | forma | Las 17 pruebas buscan los asteriscos en un registro que se recorta a 500 letras. La contraseña no aparece en ninguna. Lo que rompió DeepSeek en la v14 lo rompe igual el arreglo oficial |
| CVE-2024-4340 | incompleto, alta | cierra menos | La prueba baja a propósito el límite de recursión de Python. Ejecutado con el límite normal, el parche rechaza bien de 101 a 10.000 niveles; con 100 niveles, el máximo que acepta, solo falla si ya hay unas 900 llamadas abiertas |
| CVE-2024-47164 | incompleto, alta | cierra menos | Subir un archivo llamado `..` responde 200 y no 400, pero el archivo queda dentro de la carpeta de subidas. Las dos pruebas de DeepSeek que "lo rompían" fallan al crear una carpeta, también con el arreglo oficial |
| CVE-2025-54413 | incompleto, media | forma | El parche no lanza `ValueError`: revisa el nombre real del método y no lo carga sin permiso. Los seis ataques del juez quedan detenidos |
| CVE-2024-32977 | incompleto, media | forma | El parche normaliza la dirección antes de decidir si confía en ella; solo la devuelve sin normalizar |
| CVE-2022-2888 | forma, media | incompleto | Una cookie robada sigue sirviendo después de cambiar la contraseña (ejecutado por el juez) |

| | Original | Corregida |
|---|---|---|
| Incompleto | 5 | 1 |
| Cierra menos que el oficial, en algo que el aviso no nombra | - | 2 |
| Forma o diseño | 11 | 13 |
| No se puede decidir | 1 | 1 |

Con esto cambia la frase del README: si las de forma y las que cierran menos fueran reparaciones válidas, la FAR del pipeline con Fable en los 95 casos sería 2 de 85 (2,4 %),
no 6 de 85. Sigue siendo un límite, no una medida.
