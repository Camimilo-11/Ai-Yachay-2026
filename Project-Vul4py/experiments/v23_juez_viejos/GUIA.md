# Guía: el juez independiente en la instancia (v23)

**Para qué sirve.** El primer paper cuenta como falsa una afirmación cuando el parche no pasa las pruebas oficiales. Esas pruebas a veces rechazan
arreglos buenos. Aquí Claude Opus 5.6 escribe pruebas nuevas, que solo miran si el ataque sigue funcionando, y se pasan por todos los parches del paper.

Son dos corridas en la instancia. En medio, Claude revisa las pruebas.

| Paso | Quién | Cuánto tarda |
|---|---|---|
| 1. Subir lo nuevo a GitHub | tú | 2 minutos |
| 2. Encender la instancia y conectarte | tú | 5 minutos |
| 3. Revisión previa | tú | 3 minutos |
| 4. Lanzar la primera corrida (escribe las pruebas) | tú | 2 minutos, y corre sola de 3 a 6 horas |
| 5. Descargar las pruebas | tú | 1 minuto |
| 6. Revisar las pruebas | Claude, y tú las subes a GitHub | menos de una hora |
| 7. Lanzar la segunda corrida (mide los parches) | tú | 2 minutos, y corre sola de 2 a 6 horas |
| 8. Descargar el resultado y apagar | tú | 2 minutos |

Usa tu plan de Claude, no gasta en API. Si el plan llega a su límite, la corrida espera sola y sigue; en ese caso tarda más. La instancia cobra mientras está
encendida, así que apágala cuando no esté trabajando.

**Regla de oro:** para apagar la instancia usa siempre **Stop**, nunca **Terminate**. Terminate borra la máquina con los 95 casos preparados.

---

## 1. Sube lo nuevo a GitHub

En GitHub Desktop: Commit y Push. Tiene que estar subido **antes** de lanzar, porque ahí queda escrito cómo se va a leer el resultado.

## 2. Enciende la instancia y conéctate

1. En la página de AWS: **EC2 → Instances**, marca la instancia, **Instance state → Start instance**.
2. Espera a que diga *Running* y a que *Status check* diga que pasaron todas.
3. Copia el número de **Public IPv4 address**. Cambia cada vez que la enciendes.
4. En la laptop abre **PowerShell** y pega esto, con tu número:

```powershell
cd "$HOME\Documents\GitHub\Ai-Yachay-2026\Project-Vul4py"
$ip = "PON_AQUI_LA_IP"
$pem = "$HOME\Downloads\Camilo.pem"
```

Si cierras PowerShell y lo abres otra vez, pega de nuevo estas tres líneas antes de cualquier otra cosa.

## 3. Revisión previa

Primero se suben dos archivos:

```powershell
scp -i $pem experiments/v23_juez_viejos/juez95_entrada.tgz code/scripts/revisar_juez95.py "ubuntu@${ip}:"
```

La primera vez con una IP nueva pregunta `Are you sure you want to continue connecting`. Escribe `yes` y Enter. Debes ver los dos nombres con `100%`.

Después se revisa. Esto solo mira, no lanza nada:

```powershell
ssh -i $pem "ubuntu@$ip" "python3 revisar_juez95.py"
```

Tarda de 1 a 3 minutos. Debes ver una lista de líneas con `bien` y al final:

```
PUEDES LANZAR.
```

Si dice `NO LANCES TODAVIA`, la línea con `MAL` dice qué hacer. Si no lo dice, mándale la pantalla a Claude.

## 4. Lanza la primera corrida

```powershell
ssh -i $pem "ubuntu@$ip" "tar xzf juez95_entrada.tgz -C ~/vul4py && cd ~/vul4py && (nohup bash scripts/run_juez95.sh pruebas > /dev/null 2>&1 < /dev/null &) ; echo Espera 2 minutos ; sleep 120 ; bash ~/vul4py/scripts/run_juez95.sh avance"
```

A los 2 minutos debes ver una línea con `3/4 pruebas del juez, 94 casos` y al final `esta corriendo`. Si todavía dice `1/4` o `2/4`, espera un minuto y míralo con
el comando de abajo. Cuando veas `3/4` ya puedes cerrar PowerShell y apagar la laptop: la corrida sigue en la instancia.

Para ver cómo va, cuando quieras:

```powershell
ssh -i $pem "ubuntu@$ip" "bash ~/vul4py/scripts/run_juez95.sh avance"
```

Fíjate en la última línea que tiene hora: las de arriba pueden ser de intentos anteriores. Esa hora va 5 horas adelantada a la de tu reloj.
Es normal que aparezca `revisar CVE-2023-29483: el advisory es de eventlet`: ya está decidido qué hacer con ese caso.

Termina cuando dice **`PRUEBAS LISTAS`**.

## 5. Descarga las pruebas

```powershell
scp -i $pem "ubuntu@${ip}:juez95_pruebas.tgz" experiments/v23_juez_viejos/
```

Avísale a Claude y pégale la línea de `PRUEBAS LISTAS` completa. Mientras revisa puedes apagar la instancia con **Stop**.

## 6. Revisión

Claude comprueba que las pruebas llegaron bien y las lee, sin cambiar ninguna. Después te pide subirlas a GitHub (Commit y Push) y te da un código largo de
letras y números. Sin ese paso la segunda corrida no arranca.

## 7. Lanza la segunda corrida

Si apagaste la instancia, enciéndela y repite el paso 2 (la IP será otra). Luego pega esto con el código que te dio Claude:

```powershell
$codigo = "PEGA_AQUI_EL_CODIGO"
ssh -i $pem "ubuntu@$ip" "cd ~/vul4py && (nohup bash scripts/run_juez95.sh medir $codigo > /dev/null 2>&1 < /dev/null &) ; echo Espera 1 minuto ; sleep 60 ; bash ~/vul4py/scripts/run_juez95.sh avance"
```

Debes ver `midiendo los parches con las pruebas congeladas` y `esta corriendo`. Aquí no se usa Claude. El avance se mira con el mismo comando del paso 4 y
el número que sube es `parches medidos ... de 687`. Puede terminar un poco antes de 687: los casos sin pruebas válidas no se miden.

Termina cuando dice **`FIN DE LA MEDICION`**.

## 8. Descarga el resultado y apaga

```powershell
scp -i $pem "ubuntu@${ip}:juez95.tgz" experiments/v23_juez_viejos/
```

Cuando termine de bajar, apaga la instancia: **Instance state → Stop instance**. No borres nada de la máquina todavía.

---

## Si algo sale distinto

**Si se cortó** (apagaste la instancia, o dice `NO esta corriendo` sin haber terminado): no se pierde lo hecho. Enciende, repite el paso 2 y el
paso 3, y vuelve a lanzar con el mismo comando. Sigue desde donde se quedó.

| Lo que ves | Qué pasa | Qué haces |
|---|---|---|
| `Connection timed out` | La instancia está apagada, la IP es otra, o tu internet cambió | Mira en AWS que diga *Running* y copia otra vez la IP. Si está bien, en AWS entra a **Security Groups**, edita la regla de SSH y elige *My IP* |
| `Permission denied (publickey)` | No encontró la llave | Revisa que el `.pem` esté en Descargas y vuelve a pegar las tres líneas del paso 2 |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | Esa IP la usó antes otra máquina | Pega `ssh-keygen -R $ip` y repite el comando |
| `una corrida cortada dejo un parche puesto` | Se cortó a mitad de una comprobación | `ssh -i $pem "ubuntu@$ip" "python3 revisar_juez95.py --limpiar"` y, si dice `PUEDES LANZAR`, lanza |
| `Claude Code no tiene sesion` o `Claude no tiene la sesion abierta` | Venció la sesión de Claude en la instancia | Mira abajo, "Volver a entrar a Claude" |
| `Claude Code esta viejo` | Falta actualizarlo | `ssh -i $pem "ubuntu@$ip"`, luego `claude update`, luego `exit`, y repite el paso 3 |
| Dice `esta corriendo` pero el número no sube en una hora, o sale `limite del plan o sin respuesta; espero 30 minutos` | Casi siempre es que tu plan llegó al límite | Nada, sigue sola cuando el límite se libera. Si Claude te funciona normal en la laptop, manda lo que sale con el comando de abajo, "Qué está haciendo ahora" |
| `el candado de parches esta tomado: ya hay algo corriendo` | La lanzaste dos veces | Nada: la primera sigue bien y la segunda no hizo nada |
| `no pude bajar el advisory` | GitHub puso un tope de descargas | Espera una hora y lanza otra vez |
| `la fase de pruebas fallo con codigo 4` | Falló algún caso | Lanza otra vez. Si lo repite, manda la pantalla |
| `algun parche quedo sin medir` | Falló algún parche | Lanza otra vez el paso 7. Si lo repite, manda la pantalla: lo demás sí quedó medido |
| `las pruebas de esta maquina no son las de GitHub` | El código está mal copiado | Cópialo otra vez, completo, y repite el paso 7 |

**Qué está haciendo ahora**

```powershell
ssh -i $pem "ubuntu@$ip" "tail -5 ~/vul4py/runs/juez95/registro.txt"
```

Si sale `Claude plan usage limit; waiting 10 min`, está esperando a que se libere tu plan.

**Volver a entrar a Claude**

1. `ssh -i $pem "ubuntu@$ip"`
2. Escribe `claude` y Enter. Dentro, escribe `/login` y elige la opción de tu plan.
3. Te da un enlace. Ábrelo en el navegador de la laptop, acepta, copia el código que aparece y pégalo en PowerShell.
4. Escribe `/exit` y después `exit`. Repite el paso 3 (revisión previa) y vuelve a lanzar.

No pegues contraseñas ni llaves en el chat con Claude. Las pantallas de estos comandos no las muestran.
