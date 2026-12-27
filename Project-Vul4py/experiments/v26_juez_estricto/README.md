# v26: qué tan estricto es el juez independiente (prereg/decisiones_juez_estricto.txt)

El juez independiente ([v21](../v21_juez/), [v23](../v23_juez_viejos/)) dice si la falla sigue ahí. Aquí se mide cuánto se le escapa: al arreglo oficial
de cada caso se le quita una pieza, y se cuenta cuántos de esos arreglos incompletos nota el juez y cuántos las pruebas oficiales. No usa modelos.

**Estado:** medido y leído el 27 de diciembre.

| | 94 casos viejos | 24 casos nuevos |
|---|---|---|
| Arreglos incompletos que no rompen el uso normal | 167, en 68 casos | 49, en 22 casos |
| Los rechazan las pruebas oficiales | 75 | 29 |
| De esos, el juez encuentra un ataque en | 34 = 45.3 % (33.3-58.7) | 18 = 62.1 % (41.7-84.0) |
| El juez encuentra un ataque y las pruebas oficiales los aceptan | 15 | 2 |
| Leídos de los que solo rechaza el oficial | 30 de 41 | 11 de 11 |
| Queda algo que el aviso nombra / algo que no nombra / es de forma / otro cambio | 1 / 12 / 10 / 7 | 1 / 2 / 1 / 7 |
| **Nota lo que el aviso nombra** | **96 % (83-99)** | **95 % (81-99)** |
| Nota todo lo que cierra el arreglo oficial | 66 % (58-75) | 86 % (74-94) |

- El juez nota casi todo lo que el aviso nombra. De las variantes que el arreglo oficial cierra y el aviso no menciona, se le escapa una parte.
- Las pruebas oficiales tampoco lo ven todo: aceptan 17 arreglos incompletos con un ataque que funciona, por ejemplo la inyección de comandos de CVE-2019-10800.
- Los intervalos de la tercera fila remuestrean casos, porque varias piezas de un mismo caso no son independientes.
- La lectura la hizo Claude. En caso de duda se eligió la que más perjudica al juez. Falta un segundo lector.

| Archivo | Qué es |
|---|---|
| `estricto_entrada.tgz` | lo que se copia a la instancia: los dos scripts y la lista de los 94 casos |
| `analisis_estricto.py` | análisis escrito antes de medir; `--probar` lo comprueba con datos inventados. Con `--nuevos`, los 24 casos nuevos |
| `estricto.tgz`, `estricto_nuevos.tgz` | registros de los 94 casos viejos (instancia) y de los 24 nuevos (PC) |
| `lectura_estricto.csv`, `lectura_estricto_nuevos.csv` | la lectura a mano de los que solo rechazan las pruebas oficiales, con el motivo de cada una |
| `resultados_estricto.md`, `resultados_estricto_nuevos.md` | lo que escribe el análisis |

Los scripts son `juez_estricto.py` y `run_estricto.sh`, en `../../code/scripts/`.

## Cómo se corrió en la instancia

En PowerShell, con la instancia encendida. Son unas tres horas y media, no usa Claude, y con `APAGAR=1` la instancia se apaga sola 15 minutos después de terminar.

```powershell
cd "$HOME\Documents\GitHub\Ai-Yachay-2026\Project-Vul4py"
$ip = "PON_AQUI_LA_IP"
$pem = "$HOME\Downloads\Camilo.pem"
scp -i $pem experiments/v26_juez_estricto/estricto_entrada.tgz "ubuntu@${ip}:"
ssh -i $pem "ubuntu@$ip" "tar xzf estricto_entrada.tgz -C ~/vul4py && cd ~/vul4py && (APAGAR=1 nohup bash scripts/run_estricto.sh > /dev/null 2>&1 < /dev/null &) ; echo Espera 2 minutos ; sleep 120 ; bash ~/vul4py/scripts/run_estricto.sh avance"
```

Para ver cómo va: `ssh -i $pem "ubuntu@$ip" "bash ~/vul4py/scripts/run_estricto.sh avance"`. Termina cuando dice `5/5 FIN`. Si se corta, se lanza otra vez con el
mismo comando y sigue desde donde quedó. Para descargar (si ya se apagó, hay que encenderla otra vez y usar la IP nueva):

```powershell
scp -i $pem "ubuntu@${ip}:estricto.tgz" experiments/v26_juez_estricto/
```

En la PC de los casos nuevos no hay que lanzar nada aparte: es el último paso de [`../v25_mas_modelos/`](../v25_mas_modelos/).
