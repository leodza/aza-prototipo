# Informes de auditoría

Convención que usa el agente `auditoria` (skill `auditoria-seguridad`):

| Archivo | Contenido |
|---|---|
| `ultima-auditoria.md` | Ruta estable del informe más reciente; la lee el agente principal. |
| `auditoria-AAAA-MM-DD.md` | Informe fechado de cada corrida. |
| `hallazgos.json` | Hallazgos en formato máquina (esquema en la plantilla del skill). |
| `historial/` | Copias de `hallazgos.json` de corridas anteriores (para el informe de cambios). |
| `anexos/` | Salidas largas, scripts de prueba y evidencia adicional. |

Estados de un hallazgo: `abierto`, `corregido`, `verificado`, `sospecha`, `aceptado`.

Notas:

- Los informes pueden contener rutas internas y hallazgos sensibles. Decide tú si se
  versionan; si el repo se publica, considera excluir `informes/` en `.gitignore`.
- Nunca deben contener secretos completos: se redactan.
- Un hallazgo sin evidencia reproducible no es un hallazgo confirmado.
