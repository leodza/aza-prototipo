# Batería de pruebas ejecutables

Adapta `$root` al directorio del espacio de trabajo y usa credenciales autorizadas. No pegues tokens ni claves en el informe.
Windows + PowerShell 7 (`pwsh`). La app escucha en `http://127.0.0.1:8000`.

```powershell
$root = 'C:\Users\rootg\Desktop\Proyecto Robotic Systems Chile'
$py   = "$root\APP-AZA\.venv\Scripts\python.exe"
$base = 'http://127.0.0.1:8000'
```

## 0. Línea base

```powershell
cd "$root\App-Funcional"
& $py -m pytest tests -q
New-Item -ItemType Directory -Force "$root\informes", "$root\informes\historial", "$root\informes\anexos" | Out-Null
git -C $root status --porcelain
git -C $root log -1 --format='%h %ad %s'
```

## 1. Host, puertos y Docker

```powershell
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 8 HotFixID, InstalledOn
Get-MpComputerStatus | Select-Object AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated
Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction
Get-NetTCPConnection -State Listen | Sort-Object LocalPort | Select-Object LocalAddress, LocalPort, OwningProcess
foreach ($p in 8000, 8081, 5432) { "{0}: {1}" -f $p, (Test-NetConnection 127.0.0.1 -Port $p -InformationLevel Quiet) }
cd "$root\App-Funcional"; docker compose ps; docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}"
docker compose config | Select-String -Pattern 'PASSWORD|SECRET|POSTGRES|ports' -Context 0,2
```

## 2. Levantar la app local en segundo plano

```powershell
cd "$root\App-Funcional"
# En tu shell, en segundo plano (o con el job del arnés):
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Comprobación: `Invoke-RestMethod "$base/api/health"` debe responder `estado=ok`.

## 3. Autenticación, bloqueo y tokens

```python
# guarda como informes/anexos/auth_check.py y ejecuta con $py
import os, time, httpx
base = os.environ.get("AZA_BASE", "http://127.0.0.1:8000")
user, pin = os.environ["AZA_USER"], os.environ["AZA_PIN"]   # cuenta de prueba, no admin
s = httpx.Client(base_url=base, timeout=10)

r = s.post("/api/auth/login", json={"username": user, "pin": "incorrecta"})
print("login malo:", r.status_code)                      # 401 esperado
for i in range(4):
    s.post("/api/auth/login", json={"username": user, "pin": "incorrecta"})
r = s.post("/api/auth/login", json={"username": user, "pin": "incorrecta"})
print("bloqueo:", r.status_code, r.text[:80])            # 423 esperado

# con credenciales buenas (otra cuenta, no la bloqueada)
r = s.post("/api/auth/login", json={"username": os.environ["AZA_ADMIN_USER"],
                                    "pin": os.environ["AZA_ADMIN_PIN"]})
tok, ref = r.json()["access"], r.json()["refresh"]
h = {"Authorization": f"Bearer {tok}"}
print("me:", s.get("/api/auth/me", headers=h).status_code)

# rotación: el refresh anterior no debe volver a servir
r2 = s.post("/api/auth/refresh", json={"refresh": ref}); print("refresh:", r2.status_code)
r3 = s.post("/api/auth/refresh", json={"refresh": ref}); print("reuso refresh:", r3.status_code)  # 401

# manipulación de firma / payload
partes = tok.split("."); import base64, json
payload = json.loads(base64.urlsafe_b64decode(partes[1] + "=="))
payload["rol"] = "administrador"
falso = partes[0] + "." + base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=") + "." + partes[2]
print("token alterado:", s.get("/api/auth/me", headers={"Authorization": f"Bearer {falso}"}).status_code)  # 401

# logout revoca
print("logout:", s.post("/api/auth/logout", headers=h).status_code)
print("me tras logout:", s.get("/api/auth/me", headers=h).status_code)  # 401
```

Advertencia: **no bloquees la cuenta administradora**. Usa una cuenta `audit_` para el bloqueo y deja constancia de su desbloqueo/limpieza.

## 4. Matriz RBAC (rol × endpoint)

```python
import os, httpx
base = "http://127.0.0.1:8000"
cuentas = {"operador": (os.environ["OP_USER"], os.environ["OP_PIN"]),
           "supervisor": (os.environ["SUP_USER"], os.environ["SUP_PIN"]),
           "administrador": (os.environ["ADM_USER"], os.environ["ADM_PIN"])}
rutas = [("GET", "/api/usuarios"), ("GET", "/api/configuracion"), ("GET", "/api/respaldos"),
         ("GET", "/api/auditoria"), ("POST", "/api/usuarios"), ("GET", "/api/inspecciones"),
         ("GET", "/api/inspecciones/1"), ("GET", "/api/inspecciones/1/imagen")]
for rol, (u, p) in cuentas.items():
    r = httpx.post(f"{base}/api/auth/login", json={"username": u, "pin": p})
    if r.status_code != 200: print(rol, "login", r.status_code); continue
    h = {"Authorization": f"Bearer {r.json()['access']}"}
    for metodo, ruta in rutas:
        rr = httpx.request(metodo, f"{base}{ruta}", headers=h,
                           json={"username": "audit_probe"} if metodo == "POST" else None)
        print(f"{rol:14} {metodo:5} {ruta:32} -> {rr.status_code}")
```

Sin token, prueba también: `/api/health`, `/`, `/docs`, `/openapi.json`, `/web/`, `/api/inspecciones/1/imagen`, `/api/inspecciones`.

## 5. CRUD de usuarios con verificación en base de datos

```python
import os, sqlite3, httpx
base = "http://127.0.0.1:8000"
admin = httpx.post(f"{base}/api/auth/login", json={"username": os.environ["ADM_USER"],
                                                   "pin": os.environ["ADM_PIN"]}).json()
H = {"Authorization": f"Bearer {admin['access']}"}
nuevo = {"username": "audit_prueba", "nombre": "Auditoría Prueba", "rol": "operador",
         "pin": "Audit2026x", "email": "audit_prueba@aza.cl"}
r = httpx.post(f"{base}/api/usuarios", headers=H, json=nuevo)
print("crear:", r.status_code, r.text[:120]); uid = r.json()["id"]

con = sqlite3.connect(r"App-Funcional\data\aza.db")
print("fila:", con.execute("select username, activo, substr(pin_hash,1,7) from usuarios where id=?", (uid,)).fetchone())

r = httpx.post(f"{base}/api/auth/login", json={"username": "audit_prueba", "pin": "Audit2026x"})
tok = r.json()["access"]; Ha = {"Authorization": f"Bearer {tok}"}
print("login audit:", r.status_code)
print("RBAC admin endpoint:", httpx.get(f"{base}/api/usuarios", headers=Ha).status_code)  # 403

print("desactivar:", httpx.patch(f"{base}/api/usuarios/{uid}", headers=H, json={"activo": False}).status_code)
print("token tras baja:", httpx.get(f"{base}/api/auth/me", headers=Ha).status_code)        # 401
print("login tras baja:", httpx.post(f"{base}/api/auth/login",
      json={"username": "audit_prueba", "pin": "Audit2026x"}).status_code)                 # 401
print("historial:", con.execute("select count(*) from usuarios where id=?", (uid,)).fetchone())  # 1 (baja lógica)
```

Repite contra PostgreSQL (contenedor o nube) con la consulta equivalente y anota motor/host.

## 6. Inyección

```python
import os, httpx
base = "http://127.0.0.1:8000"
tok = httpx.post(f"{base}/api/auth/login", json={"username": os.environ["ADM_USER"],
                                                 "pin": os.environ["ADM_PIN"]}).json()["access"]
H = {"Authorization": f"Bearer {tok}"}
payloads = ["'", "''", "' OR 1=1--", "' UNION SELECT NULL--", "1;SELECT pg_sleep(1)--",
            "\" OR \"1\"=\"1", "../../../etc/passwd"]
for campo in ("receta", "lote", "estado", "operador", "orden"):
    for p in payloads:
        r = httpx.get(f"{base}/api/inspecciones", params={campo: p}, headers=H, timeout=10)
        malo = "Traceback" in r.text or "SQL" in r.text or "syntax" in r.text.lower() or r.status_code >= 500
        print(f"{campo:9} {p[:22]:22} -> {r.status_code} {'REVISAR' if malo else 'ok'}")
```

Esperado: 200 con 0 resultados o 422 de validación; nunca 500 ni trazas.

## 7. XSS almacenado

```python
# como admin: nombre con payload; como integrador/operador: observación con payload
xss = '<img src=x onerror=alert(1)>'
# POST /api/usuarios  {"nombre": xss, ...}  (username/email válidos)
# POST /api/inspecciones {"angulo": 90, "id_receta": <id>, "observacion": xss}
```

Luego localiza el sink real, no supongas:

```powershell
Select-String -Path "$root\App-Funcional\web\*.js" -Pattern 'innerHTML|insertAdjacentHTML|outerHTML|document\.write' -Context 2,2
```

Si el dato de la API llega a un sink sin escapar → XSS almacenado confirmado. Si todo usa `textContent`, no hay XSS (documenta el resultado negativo).

## 8. Malware / higiene (EICAR)

```powershell
$eicar = 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'
$f = Join-Path $env:TEMP 'eicar.com'
Set-Content -Path $f -Value $eicar -Encoding ascii -NoNewline
Start-Sleep -Seconds 3
"archivo presente: " + (Test-Path $f)     # si desapareció, el AV lo detectó
Get-MpThreatDetection | Sort-Object InitialDetectionTime -Descending | Select-Object -First 3
Remove-Item $f -ErrorAction SilentlyContinue
```

Además: `Select-String` sobre el repo buscando `eval(`, `exec(`, `pickle.load`, `shell=True`, `subprocess` con entrada externa; revisa binarios en `AZA/_internal` y políticas del bucket S3. La app no tiene endpoint de subida: documéntalo como superficie inexistente, no como prueba superada.

## 9. Dependencias y secretos

```powershell
$venv = Join-Path $env:TEMP 'aza-audit-venv'
& $py -m venv $venv
& "$venv\Scripts\python.exe" -m pip install -q pip-audit bandit
& "$venv\Scripts\python.exe" -m pip_audit -r "$root\App-Funcional\requirements.txt"
& "$venv\Scripts\python.exe" -m bandit -q -r "$root\App-Funcional\app"

git -C $root ls-files | Select-String -Pattern '\.(pem|key|env)$|id_rsa|\.p12$'
git -C $root grep -n -I -E '(password|passwd|secret|api[_-]?key|BEGIN .*PRIVATE KEY)' -- ':!*.png' ':!*.pyc'
git -C $root log --oneline --all -S 'azaclave2026'
icacls "$root\App-Funcional\deploy\aza-llave.pem"
```

## 10. Nube (laboratorio del curso, opcional)

```powershell
Test-NetConnection 13.223.49.56 -Port 8000 -InformationLevel Quiet
curl.exe -s -m 8 -o NUL -w "app %{http_code}`n"      http://13.223.49.56:8000/
curl.exe -s -m 8 -o NUL -w "health %{http_code}`n"   http://13.223.49.56:8000/api/health
curl.exe -s -m 8 -o NUL -w "pgweb %{http_code}`n"    http://13.223.49.56:8081/
ssh -i "$root\App-Funcional\deploy\aza-llave.pem" -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new `
    ubuntu@13.223.49.56 "cd /opt/aza && sudo docker compose ps && sudo docker compose exec -T db psql -U aza -d aza -c 'select count(*) from usuarios;'"
```

Si el laboratorio está apagado, regístralo como limitación y no inventes resultados. Si el usuario y la base difieren, ajústalos a los de `.env` (sin imprimirlo).

## 11. Cierre y limpieza

- Guarda salidas extensas en `informes/anexos/`.
- Desactiva los usuarios `audit_*` (borrado lógico) y confirma en SQL.
- Borra el EICAR y el venv temporal.
- Actualiza `informes/hallazgos.json`, el informe y el bloque de traspaso.
- Si tocaste la app para probar algo, revierte y dilo.
