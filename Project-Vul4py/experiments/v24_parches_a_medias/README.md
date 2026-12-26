# v24: parches que el evaluador aplicó a medias (prereg/decisiones_parches_a_medias.txt)

**Qué pasó.** Los modelos escriben sus parches como un diff, y a veces cuentan mal las líneas de un bloque. El evaluador de Vul4Py, y el nuestro que
lo copia, prueba `git apply`, después `patch -f`, y se queda con el código de salida. Con una cuenta mala puede entrar solo una parte del parche, y
aun así decir que aplicó. Desde ahí se juzga medio parche.

**Cuántos.** De los 1.355 parches distintos escritos por un modelo que aplicaban, 80 entraron a medias (5,9 %). Entre los que entraron con `patch -f`
son 75 de 132. 50 de los 80 son parches entregados: casi todos de Opus 5.5, Sonnet 5.5 y Haiku. GPT-6.2 Sol solo y los 24 casos nuevos no tienen
ninguno.

**Cómo se encontró.** Leyendo a mano los desacuerdos entre los dos jueces en la [v23](../v23_juez_viejos/): dos parches que hacen lo mismo
que el arreglo oficial salían con la falla activa.

**Qué se hace.** Esos 50 parches se miden enteros, con el mismo reparador de formato y las mismas pruebas oficiales de la
[v11](../v11_reeval_formato/), y los 24 que están en la v23 también con su juez independiente. No se llama a ningún modelo.

| Archivo | Qué es |
|---|---|
| `barrer.py` | busca los parches a medias entre todo lo guardado; genera los tres archivos siguientes |
| `barrido.csv` | un renglón por parche: si entró entero, a medias o no aplicó, con qué programa y dónde está guardado |
| `lista.json` | los 50 que se miden y 13 más que solo existen en la instancia y se revisan allá |
| `medias_entrada.tgz` | lo que se copia a la instancia |
| `analisis_medias.py` | análisis escrito antes de la corrida; genera `resultados_medias.md`. `--probar` lo comprueba con resultados inventados |
| `medias.tgz`, `resultados_medias.md` | aparecen al correrlo |

Los scripts de la instancia son `run_medias.sh` y `aplicar_entero.py`, en `../../code/scripts/`.

## Cómo se corre

En PowerShell, con la instancia encendida. Tarda alrededor de una hora y no usa Claude.

```powershell
cd "$HOME\Documents\GitHub\Ai-Yachay-2026\Project-Vul4py"
$ip = "PON_AQUI_LA_IP"
$pem = "$HOME\Downloads\Camilo.pem"
scp -i $pem experiments/v24_parches_a_medias/medias_entrada.tgz "ubuntu@${ip}:"
ssh -i $pem "ubuntu@$ip" "tar xzf medias_entrada.tgz -C ~/vul4py && cd ~/vul4py && (nohup bash scripts/run_medias.sh > /dev/null 2>&1 < /dev/null &) ; echo Espera 1 minuto ; sleep 60 ; bash ~/vul4py/scripts/run_medias.sh avance"
```

Para ver cómo va: `ssh -i $pem "ubuntu@$ip" "bash ~/vul4py/scripts/run_medias.sh avance"`. Termina cuando dice `4/4 FIN`. Si se corta, se lanza otra vez
con el mismo comando y sigue desde donde quedó. Para descargar:

```powershell
scp -i $pem "ubuntu@${ip}:medias.tgz" experiments/v24_parches_a_medias/
```
