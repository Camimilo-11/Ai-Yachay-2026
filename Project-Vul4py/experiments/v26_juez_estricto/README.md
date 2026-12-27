# v26: qué tan estricto es el juez independiente (prereg/decisiones_juez_estricto.txt)

El juez independiente ([v21](../v21_juez/), [v23](../v23_juez_viejos/)) dice si la falla sigue ahí. Aquí se mide cuánto se le escapa: al arreglo oficial
de cada caso se le quita una pieza, y se cuenta cuántos de esos arreglos incompletos nota el juez y cuántos las pruebas oficiales. No usa modelos.

**Estado:** reglas y scripts listos, sin medir.

| Archivo | Qué es |
|---|---|
| `estricto_entrada.tgz` | lo que se copia a la instancia: los dos scripts y la lista de los 94 casos |
| `analisis_estricto.py` | análisis escrito antes de medir; `--probar` lo comprueba con datos inventados. Con `--nuevos`, los 24 casos nuevos |
| `estricto.tgz`, `estricto_nuevos.tgz` | aparecen al correr: registros de los 94 casos viejos (instancia) y de los 24 nuevos (PC) |
| `lectura_estricto.csv` | aparece después: la lectura a mano de los que solo rechazan las pruebas oficiales |

Los scripts son `juez_estricto.py` y `run_estricto.sh`, en `../../code/scripts/`.

## Cómo se corre en la instancia

En PowerShell, con la instancia encendida. Son unas horas, no usa Claude, y con `APAGAR=1` la instancia se apaga sola 15 minutos después de terminar.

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
