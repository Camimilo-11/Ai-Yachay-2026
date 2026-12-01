# Flujo n8n del modo C (en la instancia)

El flujo hace, para un caso, exactamente el modo C medido en el paper: cada nodo llama a un paso de
`scripts/modo_c_servicio.py`, que a su vez usa los mismos scripts congelados (mismos modelos y ajustes).

```
Drive /input (archivo con un CVE) → descargar → leer el CVE → aviso público → RAG (arreglos de otros proyectos + MITRE)
→ analista escribe la etiqueta → pruebas de ataque desde el aviso → quedarse con las que reproducen el ataque
→ reparador con la etiqueta → ciclo del modo C (hasta 2 correcciones) → informe → Drive /results (+ correo, opcional)
```

Solo sirve para los casos de Vul4Py (sus entornos ya están preparados en la instancia). El RAG usa la sección de
recuperación congelada en v5.1 para cada caso.

## 1. Instalar (en la instancia, una vez)

```bash
cd ~ && tar xzf ~/n8n_instancia.tgz && cp ~/n8n_instancia/modo_c_servicio.py ~/vul4py/scripts/
node -v || (curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt-get install -y nodejs)
sudo npm install -g n8n
NODES_EXCLUDE="[]" N8N_SECURE_COOKIE=false nohup n8n start > ~/n8n.log 2>&1 &
```

`NODES_EXCLUDE="[]"` activa el nodo "Execute Command", que n8n desactiva por defecto. Por eso n8n NUNCA se abre al
público: no abras el puerto 5678 en AWS; se entra solo por el túnel del paso 2.

## 2. Entrar a n8n desde tu laptop (PowerShell, ventana abierta)

```powershell
ssh -i $HOME\Downloads\Camilo.pem -N -L 5678:localhost:5678 ubuntu@3.144.165.118
```

Abre http://localhost:5678 en el navegador y crea tu usuario de n8n.

## 3. Importar el flujo

Workflows → ⋯ → **Import from File** → `modo_c_workflow.json`.

## 4. Conectar Google Drive (lo más largo, unos 20 min)

1. En https://console.cloud.google.com crea un proyecto, activa **Google Drive API** (y **Gmail API** si quieres el correo).
2. **APIs y servicios → Pantalla de consentimiento OAuth**: tipo externo, agrégate como usuario de prueba.
3. **Credenciales → Crear credenciales → ID de cliente OAuth → Aplicación web**, con URI de redirección
   `http://localhost:5678/rest/oauth2-credential/callback`.
4. En n8n: **Credentials → New → Google Drive OAuth2 API**, pega el Client ID y el Client Secret y pulsa **Sign in with Google**.
5. En tu Drive crea las carpetas `Vul4Py/input` y `Vul4Py/results`.
6. En el flujo, elige la credencial y las carpetas en los nodos **New file in Drive /input** y **Upload to Drive /results**
   (y en **Download file**). El nodo de correo está desactivado; actívalo si quieres el aviso.

## 5. Probar

Activa el flujo (**Active**) y sube a `Vul4Py/input` un `.txt` que diga `CVE-2025-1944`. n8n lo detecta en un minuto;
el caso tarda unos 20 a 40 minutos. El informe aparece en `Vul4Py/results` como `report_CVE-2025-1944.md`.
Mientras corre: **Executions** en n8n, o `tail -f ~/vul4py/runs/servicio/CVE-2025-1944/servicio.log` en la instancia.

Cada paso también se puede correr a mano:
`cd ~/vul4py && .venv/bin/python scripts/modo_c_servicio.py status --case CVE-2025-1944`

No corras el flujo mientras otra corrida de evaluación esté activa: los pasos que prueban parches usan un candado y
esperarán a que la otra termine.

## Una corrida por caso

Cada paso recibe `--run-id {{ $execution.id }}`. El paso `advisory` inicia la corrida: mueve las salidas anteriores
del caso a `runs/servicio/_previous/` (no borra nada) y escribe `.run.json`; los demás pasos se niegan a trabajar si
su `--run-id` no coincide. Así dos ejecuciones del flujo nunca mezclan tests, parches ni registros (esto pasó en la
primera prueba: dos ejecuciones simultáneas generaron dos juegos de tests distintos). Si una corrida murió a medias,
la siguiente queda bloqueada hasta 6 h; para empezar de nuevo antes:
`.venv/bin/python scripts/modo_c_servicio.py advisory --case CVE-… --run-id manual --force`.

Para pruebas sin Google Drive: `modo_c_workflow_prueba.json` (arranque manual, CVE fijo en el nodo "Read CVE ID").
