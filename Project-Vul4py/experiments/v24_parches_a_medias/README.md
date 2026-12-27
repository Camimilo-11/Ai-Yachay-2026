# v24: parches que el evaluador aplicó a medias (prereg/decisiones_parches_a_medias.txt)

**Qué pasó.** Los modelos escriben sus parches como un diff, y a veces cuentan mal las líneas de un bloque. El evaluador de Vul4Py, y el nuestro que
lo copia, prueba `git apply`, después `patch -f`, y se queda con el código de salida. Con una cuenta mala puede entrar solo una parte del parche, y
aun así decir que aplicó. Desde ahí se juzga medio parche.

**Cuántos.** De los 1.367 parches distintos escritos por un modelo que aplicaban, 81 entraron a medias (5,9 %): 80 de los 1.355 que estaban en el
repositorio (75 de los 132 que entraron con `patch -f`) y 1 de los que solo estaban en la instancia. 51 son parches entregados, casi todos de Opus 5.5, Sonnet 5.5 y
Haiku. GPT-6.2 Sol solo y los 24 casos nuevos no tienen ninguno.

**Cómo se encontró.** Leyendo a mano los desacuerdos entre los dos jueces en la [v23](../v23_juez_viejos/): dos parches que hacen lo mismo
que el arreglo oficial salían con la falla activa.

**Qué se hizo.** Se midieron enteros, con el mismo reparador de formato y las mismas pruebas oficiales de la
[v11](../v11_reeval_formato/), y los 25 que están en la v23 también con su juez independiente. No se llamó a ningún modelo.

## Resultado (corrida del 26 de diciembre, 1 h 48 min)

- Los 50 de la lista quedaron a medias también en los entornos reales, y apareció uno más del Modo C.
- **Enteros, las pruebas oficiales aceptan 21 de 50** (uno no se completa). Se esperaban de 14 a 24.
- **La falla sigue en 4 de los 20 parches en que seguía a medias.** Se esperaban de 3 a 8.

Con el formato del parche reparado, que es donde cambia algo:

| Configuración | Casos | Verificados: antes | ahora | Falsas: antes | ahora |
|---|---|---|---|---|---|
| Sonnet 5.5, C0 | 94 | 41 | 41 | 52,9 % | 52,9 % |
| Sonnet 5.5, Modo A | 94 | 48 | **52** | 48,4 % | 44,1 % |
| Opus 5.5, C0 | 92 | 56 | **58** | 39,1 % | 37,0 % |
| Opus 5.5, Modo A | 94 | 54 | **57** | 42,6 % | 39,4 % |
| Opus 5.5, Modo A, y además pasan las pruebas del proyecto | 94 | 54 | **57** | 37,9 % | 36,0 % |

Qué frases cambian:

1. **El resumen del analista sí ayuda a Sonnet** cuando su diff se aplica bien: 52 contra 41 (p = 0,007). A Opus no: 57 contra 58.
2. **Las pruebas generadas ya no se distinguen del azar** entre los parches que pasan las pruebas del proyecto: p pasa de 0,041 a 0,19.
3. **El Modo C no es claramente mejor que un programa que repara el formato y corre las pruebas del proyecto**, sin ningún modelo.
4. **Lo principal se mantiene en las dos lecturas:** afirmar con pruebas ejecutadas deja menos fallas que creerle al modelo.

Tal como se entregaron, si medio parche contara como no aplicado, Sonnet y Opus perderían una reparación en cada fila. Todas las cuentas están en `resultados_medias.md`,
y lo que se decidió antes y después, en [`decisiones_parches_a_medias.txt`](../../prereg/decisiones_parches_a_medias.txt).

## Archivos

| Archivo | Qué es |
|---|---|
| `barrer.py` | busca los parches a medias entre todo lo guardado; genera los tres archivos siguientes |
| `barrido.csv` | un renglón por parche: si entró entero, a medias o no aplicó, con qué programa y dónde está guardado |
| `lista.json` | los 50 que se miden y 13 más que solo existían en la instancia y se revisaron allá |
| `medias_entrada.tgz` | lo que se copia a la instancia |
| `analisis_medias.py` | análisis escrito antes de la corrida; genera `resultados_medias.md`. `--probar` lo comprueba con resultados inventados |
| `medias.tgz` | registros de la corrida: qué parches entraron a medias, las evaluaciones oficiales y las del juez independiente |
| `resultados_medias.md` | lo que da el análisis |

Los scripts de la instancia son `run_medias.sh` y `aplicar_entero.py`, en `../../code/scripts/`.

## Cómo se corre

En PowerShell, con la instancia encendida. Tarda alrededor de dos horas y no usa Claude.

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
