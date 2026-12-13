---
name: auditoria-seguridad
description: "Protocolo de auditoría crítica del sistema AZA (FastAPI/PostgreSQL/S3): sistema, app, CRUD con verificación en base de datos, inyección, XSS, malware (EICAR), secretos y dependencias; produce informe, informe de cambios y traspaso al agente principal."
whenToUse: "Cuando se pida auditar, buscar fallos o vulnerabilidades, probar CRUDs, inyección o malware, o generar un informe de cambios de este proyecto."
---

# Auditoría de seguridad y calidad — protocolo «Centinela»

Proyecto: **Sistema Web de Monitoreo y Trazabilidad del Trefilado** (Aceros AZA · Robotic Systems Chile).
Stack: FastAPI + SQLAlchemy, SQLite local / PostgreSQL 16 en Docker y en AWS Academy, S3 (boto3), interfaz web estática, simulador de cámara y pipeline de visión (`vision_aza/`).

## Reglas de oro

1. **Evidencia o no es hallazgo.** Cada afirmación lleva comando, salida y `archivo:línea`. Lo no comprobado se marca «sospecha», nunca «confirmado».
2. **Prueba la API, no el formulario.** Todo endpoint se prueba en tres estados: sin token, con rol insuficiente y con rol suficiente. Después, con payloads hostiles.
3. **Toda mutación CRUD se verifica en la base de datos.** El código HTTP 201 no prueba persistencia, integridad ni que el dato quedó donde corresponde.
4. **Prueba también lo aburrido:** credenciales por defecto, documentación abierta, puertos expuestos, versiones, dependencias, README, permisos de archivos, respaldos.
5. **No repitas sin re-verificar.** Un hallazgo antiguo puede estar corregido; una corrección puede haberlo reintroducido.
6. **No destruyas ni exfiltres.** Datos de prueba con prefijo `audit_`, sin DoS, sin borrar historiales, sin publicar secretos.
7. **Prioriza por explotabilidad e impacto real** en este entorno, no por catálogo teórico.

## Alcance autorizado y activos

| Activo | Dónde | Qué auditar |
|---|---|---|
| Aplicación local | `http://127.0.0.1:8000` | API, auth, CRUD, XSS, errores, cabeceras |
| App en la nube | `http://13.223.49.56:8000` (laboratorio AWS Academy) | misma batería, si está arriba |
| PostgreSQL local/cloud | contenedor `aza-db`, pgweb `http://13.223.49.56:8081` | credenciales, exposición, integridad, verificación de CRUD |
| Almacenamiento S3 | bucket `aza-capturas` (o `AZA_S3_ENDPOINT`) | políticas, objetos, credenciales |
| Código | `App-Funcional/`, `vision_aza/`, `tests/`, `deploy/` | authz, inyección, secretos, dependencias |
| Host | Windows local + instancia Ubuntu | parches, puertos, firewall, Docker, ACL |

Fuera de alcance: terceros, cuentas AWS ajenas al laboratorio, datos personales reales.

## Mapa del proyecto (verificar antes de confiar)

- `App-Funcional/app/main.py` — 40+ rutas; dependencia `requiere(...)` para RBAC; `usuario_actual` valida JWT y revocación de sesión.
- `App-Funcional/app/seguridad.py` — PBKDF2 200k, JWT HS256 casero, refresh opaco rotado, bloqueo tras 5 intentos.
- `App-Funcional/app/db.py` — tablas `roles`, `usuarios`, `sesiones`, `materiales`, `recetas`, `lotes`, `batches`, `inspecciones`, `alarmas`, `configuracion`, `solicitudes_clave`, `auditoria`.
- `App-Funcional/app/respaldos.py` — respaldos lógicos JSON; descarga por `basename`.
- `App-Funcional/app/almacenamiento.py` — S3/MinIO; claves de objeto.
- `App-Funcional/web/` — interfaz estática (buscar sinks XSS: `innerHTML`, `insertAdjacentHTML`).
- `App-Funcional/docker-compose.yml` — `db`, `pgweb` y `app`; revisar puertos, claves por defecto y `:latest`.
- `App-Funcional/deploy/` — `user-data.sh`, `aza-llave.pem`, SQL de despliegue.
- `App-Funcional/tests/test_api.py` — cobertura declarada; comparar con las rutas reales.
- `README.md` — credenciales/URLs publicadas.

Roles sembrados: `operador`, `supervisor`, `administrador`, `integrador` (cuenta de servicio). Rutas públicas: `/`, `/web/*`, `/api/health`, `/api/auth/login`, `/api/auth/refresh`, `/api/auth/olvido` y — verificar — `/api/inspecciones/{id}/imagen` y `/docs`.

## Fase 0 — Preparación y evidencia

Recursos: `references/bateria-pruebas.md` trae los comandos listos para copiar; `references/plantilla-informe.md` trae el esqueleto del informe y el JSON.

1. Anota fecha, rama, commit y entorno: `git status --porcelain`, `git log -1 --format='%h %s %ad'`.
2. Crea el TODO de fases y el informe desde `references/plantilla-informe.md`: `informes/auditoria-<AAAA-MM-DD>.md` y `informes/hallazgos.json`.
3. Registra versiones: `python --version`, `docker --version`, `docker compose version`, `Get-ComputerInfo`.
4. Toma línea base de pruebas: `cd App-Funcional; ..\APP-AZA\.venv\Scripts\python.exe -m pytest tests -q`. Si ya falla en la línea base, regístralo como hallazgo de entorno/calidad con su traza y no lo atribuyas a tus pruebas.
5. Define URL y credenciales de prueba. Si faltan, pídelas; jamás las escribas en el informe.

## Fase 1 — Sistema y despliegue

```powershell
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber, OsLastBootUpTime
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 10 HotFixID, InstalledOn
Get-MpComputerStatus | Select-Object AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated
Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction
Get-NetTCPConnection -State Listen | Sort-Object LocalPort | Select-Object LocalAddress, LocalPort, OwningProcess
Test-NetConnection 127.0.0.1 -Port 8000
Test-NetConnection 127.0.0.1 -Port 5432
Test-NetConnection 127.0.0.1 -Port 8081
```

Docker: `docker compose ps`, `docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}"`, `docker inspect aza-db --format '{{json .HostConfig.PortBindings}}'`. Revisa `restart`, `user`, `privileged`, imágenes `:latest` y `POSTGRES_PASSWORD` por defecto. No imprimas secretos completos: redige.

Nube (solo laboratorio del curso): `Test-NetConnection 13.223.49.56 -Port 8000`, `curl.exe -sI http://13.223.49.56:8000/`, `Invoke-RestMethod http://13.223.49.56:8000/api/health`. Comprueba HTTP sin TLS, `pgweb` público y si la instancia responde. Si no responde, anótalo como limitación; no insistas.

> El shell del arnés corre bajo un sandbox de archivos: `docker` (named pipe) y algunas operaciones fuera del workspace pueden denegarse. Si ocurre, pide aprobación para el comando exacto; no lo reintentes por otra vía ni desactives protecciones.

Archivos sensibles: `.env` (ausente/ignorado), `deploy/aza-llave.pem` (ACL con `icacls`), historial y `README.md`.

## Fase 2 — Aplicación: análisis estático

1. **Mapa de autorización.** Lista cada `@app.<método>` y su `Depends(requiere(...))`; busca rutas sin dependencia y compáralas con lo que declara el informe.
2. **Secretos y defaults.** `AZA_SECRETO` con valor por defecto en `seguridad.py`; claves de `docker-compose.yml`; credenciales del `README.md`; usuarios sembrados con PIN `1234`.
3. **SQL.** Busca `text(`, f-strings dentro de `execute`, `order_by(getattr(...))`, concatenación de filtros. SQLAlchemy parametriza por defecto: confirma con la prueba dinámica de la fase 5.
4. **XSS.** Revisa `web/*.js` y cualquier render con `innerHTML`, `insertAdjacentHTML`, `document.write` o plantillas que interpongan datos de la API (`nombre`, `observacion`, `mensaje`, `nota`).
5. **Errores.** Comprueba que un 500 no devuelva traza ni rutas; que los 422 de Pydantic no revelen el esquema interno.
6. **Exposición.** `/docs`, `/openapi.json`, `/api/health` (cuenta inspecciones, motor y almacén), montaje `/web`.
7. **Superficie de subida.** Hoy no hay endpoint de subida; documéntalo y evalúa el riesgo si se agrega.
8. **Auditoría.** Qué acciones dejan rastro en `auditoria` y cuáles no (login fallido, lecturas, cambios de permisos). `ip` se rellena con `None` si no se pasa.

## Fase 3 — Autenticación y autorización

Prueba, como mínimo:

- Login con usuario, correo y nombre; mensajes de error idénticos (no enumeración); diferencia de tiempos.
- Bloqueo tras N intentos (`max_intentos`), duración (`bloqueo_min`) y reinicio; ¿se puede eludir alternando identificador, mayúsculas o espacios?
- Token de acceso: expiración 15 min, firma alterada, `alg` cambiado, payload con `rol`/`perm` manipulado, `sid` revocado.
- Refresh: rotación, reutilización del token viejo, expiración, revocación por logout y por desactivación de usuario.
- Matriz RBAC por rol y endpoint: `operador` no debe gestionar usuarios/configuración/respaldos; `supervisor` no debe crear usuarios; `integrador` solo registro de inspecciones.
- IDOR: imagen de inspección sin token; detalle de otra inspección; estadísticas de otro operador; respaldo ajeno.
- `sesion_unica`, cambio de permisos en caliente (¿el JWT viejo conserva poderes?), desactivación y reingreso.
- `/api/auth/olvido`: ausencia de rate limit, enumeración en la respuesta y en la tabla `solicitudes_clave`.

## Fase 4 — CRUD con verificación en base de datos

Entidades: usuarios, recetas, materiales, lotes/batches, inspecciones, alarmas, configuración, respaldos, solicitudes.

Protocolo por entidad (evidencia doble: API + SQL):

1. **Crear** → código 201 + fila en la tabla + evento en `auditoria`.
2. **Leer** → listado y detalle devuelven lo persistido (no lo enviado).
3. **Actualizar** → la fila cambia y `auditoria.detalle` guarda `antes`/`despues`.
4. **Desactivar/eliminar** → baja lógica, sesiones revocadas, historial intacto.
5. **Aislar roles** → el rol insuficiente recibe 403 y no deja efectos.
6. **Limpiar** → borra/desactiva lo `audit_` y regístralo.

Prueba mínima obligatoria (repítela local y nube):

```text
crear usuario audit_x (admin) → SELECT en usuarios: pin_hash pbkdf2, activo=true
→ login audit_x → GET /api/auth/me: rol/permisos
→ intentar GET /api/usuarios con audit_x: 403
→ PATCH /api/usuarios/<id> {activo:false} (admin) → sesión audit_x revocada (401)
→ login audit_x: 401 → SELECT: activo=false, historial conservado
```

SQL local (SQLite): `App-Funcional/data/aza.db`, con `sqlite3` de Python:

```powershell
..\APP-AZA\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect(r'data\aza.db'); print(c.execute('select id,username,activo,substr(pin_hash,1,24) from usuarios').fetchall())"
```

PostgreSQL en Docker: lee primero `docker compose config` / `.env`; luego:

```powershell
docker compose exec -T db psql -U <usuario> -d <base> -c "select username, activo, pin_hash from usuarios;"
```

Nube: `ssh -i deploy/aza-llave.pem ubuntu@13.223.49.56` y el mismo `docker compose exec`; o evidencia por pgweb (`13.223.49.56:8081`). Indica motor, host y consulta. Compara SQLite vs PostgreSQL: booleanos, `JSONB`, zonas horarias y constraints.

## Fase 5 — Inyección, XSS, archivos y malware

- **SQLi**: payloads `'`, `' OR 1=1--`, `' UNION SELECT NULL--`, `1;SELECT pg_sleep(0)--` en `receta`, `lote`, `estado`, `operador`, `orden`, `pagina`, `tamano`, cuerpos JSON y cabeceras. Esperado: 200 con 0 resultados o 422; nunca 500 con mensaje SQL ni demora.
- **Path traversal**: `/api/respaldos/..%2f..%2fetc%2fpasswd`, `/api/inspecciones/1/imagen` con `id` extremo, rutas guardadas en `imagen`.
- **XSS**: crea usuario/observación/alarma con `<img src=x onerror=alert(1)>` y `"><script>alert(1)</script>`; verifica el render real (o el sink en JS) y que la API no lo interpreta.
- **CSRF**: confirma que la autenticación es Bearer (no cookies) y que no hay endpoints que acepten formularios de terceros.
- **Malware (higiene)**: no ejecutes malware real. Usa EICAR para comprobar que Defender lo detecta en el host, revisa que el repo y `AZA/_internal` no tengan binarios/scripts sospechosos, que no haya `eval`/`exec`/`pickle`/`shell=True` sobre datos externos, y que S3 no sirva objetos ejecutables. Registra si el antivirus bloquea la prueba (es evidencia).
- **Dependencias**: `pip-audit -r requirements.txt` (si no está, instálalo en un venv desechable, no en el del proyecto), `bandit -r app`, y contrasta CVEs con búsqueda web citando la fuente.

## Fase 6 — Secretos e historial

```powershell
git ls-files | Select-String -Pattern '\.env$|\.pem$|\.key$|id_rsa'
git grep -n -I -E "(password|passwd|secret|api[_-]?key|token|BEGIN .*PRIVATE KEY)"
git log --oneline --all -S "azaclave2026"
```

Revisa `.gitignore` (ignora `*.pem`, `.env`, `data/`, `*.db`) y confirma que esos archivos **no** estén versionados. Evalúa ACL de `aza-llave.pem` y del `.env`. En Docker, credenciales en `environment` visibles con `docker inspect` y en `docker compose config`.

## Fase 7 — Informe, cambios y traspaso

- Escribe `informes/auditoria-AAAA-MM-DD.md` con `references/plantilla-informe.md`.
- Mantén `informes/hallazgos.json` (esquema en la plantilla) y conserva el de la corrida anterior como `informes/historial/hallazgos-AAAA-MM-DD.json`.
- Al cerrar, copia el informe a `informes/ultima-auditoria.md`: es la ruta estable que lee el agente principal.
- **Informe de cambios**: compara ambos JSON por `id` y reporta `nuevo`, `corregido`, `regresionado` y `pendiente`; incluye evidencia nueva y qué archivos cambiaron (`git diff --stat`).
- **Traspaso al agente principal**: bloque final con hallazgos priorizados, `archivo:línea`, corrección propuesta y comando de verificación. Sin ese bloque el informe está incompleto.
- Presenta el informe con `present` cuando sea el entregable final.

## Severidad

| Nivel | Criterio | Ejemplos |
|---|---|---|
| Crítico | Compromiso total o datos sensibles sin autenticación | RCE, bypass de auth, secretos productivos, admin con PIN por defecto, IDOR masivo |
| Alto | Escalada o acceso no autorizado a datos | IDOR de inspecciones, inyección explotable, credenciales por defecto en servicio expuesto |
| Medio | Impacto acotado o requiere condiciones | XSS almacenado, CORS abierto, trazas de error, sin rate limit, sin TLS |
| Bajo | Endurecimiento | cabeceras, versiones, permisos de archivos, logs |
| Informativo | Deuda o buena práctica | documentación, cobertura de pruebas, `:latest` |

## Cómo invocar a este agente (para el agente principal)

Requiere una sesión nueva después de instalar el preset (el catálogo de herramientas se fija al crear la sesión):

```text
subagent(agent_preset: "auditoria", description: "Auditoría de seguridad",
         prompt: "Audita <alcance>. Autorización: <sí/no>. URL: <base>. Credenciales: <usar audit_>.")
```

El auditor devuelve `informes/ultima-auditoria.md` y `informes/hallazgos.json`. Para cerrar el ciclo: corrige lo priorizado, pídele re-verificación con `send_message` y exige que actualice el «informe de cambios».

## Candidatos a verificar en este proyecto (hipótesis, no hallazgos)

1. Credenciales y PIN por defecto: `README.md` publica `1234`; `sembrar()` crea cuatro cuentas con PIN `1234`, incluida una administradora.
2. `/api/inspecciones/{id}/imagen` sin `Depends(requiere(...))`: ¿imágenes accesibles sin token?
3. `/api/health` sin auth: cuenta inspecciones y revela motor/almacén.
4. `AZA_SECRETO` con valor por defecto en `seguridad.py`: si el despliegue no lo define, los JWT son forjables.
5. `docker-compose.yml`: `POSTGRES_PASSWORD`/`PGWEB_AUTH_PASS` por defecto y `pgweb` en `0.0.0.0:8081`; app en `0.0.0.0:8000` sin TLS.
6. `README.md` con usuario y clave de pgweb; `deploy/aza-llave.pem` en disco.
7. `/docs` y `/openapi.json` expuestos por FastAPI.
8. Ausencia de cabeceras de seguridad, CORS y rate limit fuera del login.
9. Bloqueo de cuenta: verifica que el contador no se reinicie antes de tiempo y que no se eluda por correo/nombre.
10. Refresh: ¿el token rotado se puede reutilizar? ¿El logout revoca de verdad?
11. `PUT /api/usuarios/{id}/permisos` y `solicitudes`: mass assignment, permisos arbitrarios y auditoría.
12. Respaldos: `restaurar`/`importar` pueden alterar datos; valida autorización, versión y FKs.
13. Diferencias SQLite/PostgreSQL (JSONB, timezone, booleanos) que oculten fallos en la nube.
14. Cobertura de `tests/test_api.py` vs rutas y roles reales.

## Cierre

No cierres la auditoría sin: matriz de endpoints probada, CRUD de usuarios verificado en DB (local y nube si está arriba), payloads de inyección ejecutados, informe con evidencias, informe de cambios y traspaso. Limpia los datos `audit_` y deja constancia.
