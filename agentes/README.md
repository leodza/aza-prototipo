# Agente «Auditoría y Seguridad» — Centinela

Dos bundles de perfil DSH, más una skill de proyecto. El agente audita el entorno
(sistema, app FastAPI, CRUDs, inyección, XSS, malware, secretos, dependencias,
PostgreSQL local y en la nube) y entrega un informe con evidencias y un traspaso
accionable para el agente principal.

## Qué hay aquí

| Ruta | Qué es |
|---|---|
| `auditoria-preset/` | Bundle que declara el preset `auditoria` («Auditoría y Seguridad»). |
| `auditoria-delegacion/` | Bundle que permite al preset Standard delegar en `auditoria` con `agent_preset`. |
| `../.dsh/skills/auditoria-seguridad/` | Protocolo, batería de pruebas y plantilla de informe (skill del proyecto). |
| `../informes/` | Donde el auditor deja informes y hallazgos. |

Instalados en el perfil `web` como enlaces (`link:`): el perfil apunta a estas
carpetas, así que **no muevas ni borres `agentes/`** mientras estén instalados.

## Uso recomendado (bucle con el agente principal)

1. Abre una **sesión nueva** (el catálogo de herramientas se fija al crear la sesión).
2. Pide la auditoría al agente principal, por ejemplo:
   `Audita el proyecto. Autorizado el entorno local y el laboratorio 13.223.49.56; usa datos audit_ y no destruyas nada.`
3. El agente principal delega con `agent_preset: "auditoria"`; el auditor investiga,
   prueba, escribe `informes/ultima-auditoria.md` + `informes/hallazgos.json` y le
   manda los hallazgos.
4. El agente principal corrige. Luego pide re-verificación: el auditor re-ejecuta la
   prueba que fallaba y actualiza el «informe de cambios» (abierto → corregido → verificado).

Alternativa: elige el preset **Auditoría y Seguridad** al crear una sesión nueva
(Settings → presets, o el selector de nueva tarea). Es el mismo agente, sin padre.

## Mantenimiento

- Editar `cordis.patch.yml` en estas carpetas y reinstalar con `plugin_manager`
  (`install_bundle`, misma ruta) para que el perfil recargue la composición.
- **`preset-standard` queda fijado** por `auditoria-delegacion`: es una copia del
  Standard de fábrica más `allowedAgentPresets`. Si actualizas DSH, revisa esta
  copia. Para volver al Standard de fábrica, desactiva ese bundle en Plugins.
- Desinstalar: Plugins → desactivar/quitar el bundle (no borres la carpeta antes).

## Límites

- El auditor no reemplaza una auditoría profesional ni un pentest con alcance formal.
- Solo debe ejecutarse contra el entorno del proyecto y su laboratorio del curso.
- El shell corre bajo el sandbox de archivos de DSH; Docker/SSH pueden pedir
  aprobación puntual. El auditor debe pedirla, no rodearla.
