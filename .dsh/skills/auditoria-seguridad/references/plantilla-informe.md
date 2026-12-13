# Plantilla de informe — Auditoría de seguridad AZA

Copia este esqueleto en `informes/auditoria-AAAA-MM-DD.md` y rellénalo con evidencia real.
Todo dato sin evidencia se marca **sospecha** y no se cuenta como hallazgo confirmado.

---

# Auditoría de seguridad — {fecha}

**Proyecto:** Sistema Web de Monitoreo y Trazabilidad del Trefilado (Aceros AZA · Robotic Systems Chile)
**Alcance:** {local | nube | ambos} · **Commit auditado:** `{hash}` · **Motor BD:** {SQLite | PostgreSQL}
**Auditor:** Centinela (agente `auditoria`) · **Duración:** {hh:mm}

## 1. Resumen ejecutivo

- {3 a 6 viñetas: estado general, riesgo principal, cantidad por severidad, bloqueadores.}
- Tabla: Crítico {n} · Alto {n} · Medio {n} · Bajo {n} · Informativo {n}.

## 2. Alcance, autorización y límites

- Autorizado por: {usuario/lead}. Entorno de laboratorio propio.
- URL(s): {…}. Credenciales: {rol usado, sin valores}.
- No probado / no disponible: {p. ej. nube caída, sin credenciales, sin Docker}.
- Fuera de alcance: terceros, AWS ajena, datos reales.

## 3. Metodología y evidencia

- Fases ejecutadas: 0 a 7 (ver skill `auditoria-seguridad`).
- Herramientas: pytest, httpx/curl, SQL, Docker, pip-audit/bandit, Defender.
- Convención de evidencia: `archivo:línea`, comando y salida recortada; secretos redactados.

## 4. Hallazgos

| ID | Sev. | Estado | Componente | Hallazgo | Evidencia |
|---|---|---|---|---|---|
| SEC-001 | Crítico | abierto | `app/main.py:519` | … | `GET /api/...` → 200 sin token |

Estados: `abierto`, `corregido`, `verificado`, `sospecha`, `aceptado` (riesgo asumido).

### SEC-001 — {título}

- **Severidad:** {nivel} — {justificación de impacto real}.
- **Componente:** `{archivo:línea}` / `{endpoint}`.
- **Evidencia:** {comando} → {salida recortada}. {captura o ruta si aplica}.
- **Reproducción:** 1) … 2) … 3) …
- **Impacto:** {qué obtiene un atacante o qué se rompe}.
- **Recomendación:** {corrección concreta, archivo y línea}.
- **Verificación tras corregir:** {comando que debe devolver 401/403/422 o el resultado esperado}.

{Repite por hallazgo, ordenado por severidad y explotabilidad.}

## 5. Pruebas ejecutadas (matriz)

| Área | Prueba | Resultado | Evidencia |
|---|---|---|---|
| Auth | login / bloqueo / refresh / logout | … | … |
| RBAC | matriz rol × endpoint | … | … |
| CRUD | usuarios (crear→DB→login→rol→desactivar) | … | … |
| Inyección | SQLi en filtros y bodies | … | … |
| XSS | campos almacenados | … | … |
| Malware | EICAR / higiene de repo | … | … |
| Dependencias | pip-audit / bandit | … | … |
| Nube | health, pgweb, DB | … | … |

## 6. Informe de cambios

Comparación contra `informes/historial/hallazgos-{fecha-anterior}.json`.

| ID | Antes | Después | Cambio en código | Evidencia nueva |
|---|---|---|---|---|
| SEC-00X | abierto | verificado | `archivo:línea` | {comando y salida} |

- **Nuevos:** {ids}
- **Corregidos y verificados:** {ids}
- **Regresionados:** {ids}
- **Pendientes:** {ids}
- **Archivos modificados por el lead:** `git diff --stat`

## 7. Traspaso al agente principal

Lista priorizada y accionable (sin explicaciones largas):

1. **[Crítico] SEC-001** — `{archivo:línea}`: {cambio exacto}. Verificar con: `{comando}`.
2. **[Alto] SEC-002** — …
3. **[Medio] SEC-003** — …

Al terminar: re-ejecutar `pytest`, `{prueba que fallaba}` y actualizar estados en este informe.

## 8. Anexos

- `informes/hallazgos.json` (máquina).
- Comandos completos y salidas extensas en `informes/anexos/`.
- Fuentes externas (CVE/avisos) con enlace.

---

## Esquema de `informes/hallazgos.json`

```json
{
  "version": 1,
  "fecha": "2026-12-11T00:00:00-03:00",
  "commit": "6f032f7",
  "alcance": ["local", "nube"],
  "autorizado_por": "usuario",
  "hallazgos": [
    {
      "id": "SEC-001",
      "severidad": "Crítico",
      "estado": "abierto",
      "titulo": "Descripción corta y concreta",
      "componente": "App-Funcional/app/main.py:519",
      "evidencia": ["GET /api/inspecciones/1/imagen -> HTTP 200 sin token"],
      "reproduccion": ["curl -s -o NUL -w '%{http_code}' http://127.0.0.1:8000/api/inspecciones/1/imagen"],
      "impacto": "Cualquiera con acceso a la red lee imágenes de inspección.",
      "recomendacion": "Agregar Depends(requiere('operador','supervisor','administrador')) a la ruta.",
      "verificacion": "Esperar 401/403 sin token y 200 con rol."
    }
  ]
}
```

Reglas del JSON: un objeto por hallazgo; `id` estable `SEC-###` (no reutilizar); `estado` solo los valores permitidos; `evidencia` y `reproduccion` con comandos ejecutables; nunca incluir secretos ni tokens completos.
