# -*- coding: utf-8 -*-
"""Genera el Plan de Mantención del proyecto AZA Analyzer (DOCX)."""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(RAIZ, "App-Funcional", "web", "img")
SALIDA = os.path.join(RAIZ, "documentos", "Plan_de_Mantencion_AZA.docx")

VERDE = RGBColor(0x15, 0x4A, 0x1C)
VERDE_CLARO = "E3EFE5"
GRIS_CODIGO = "F2F4F3"
GRIS_TABLA = "EDF1F2"
TINTA = RGBColor(0x1C, 0x24, 0x27)
GRIS_TEXTO = RGBColor(0x60, 0x7D, 0x8B)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.1)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(1.9)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.font.color.rgb = TINTA
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.12
rpr = normal.element.get_or_add_rPr()
rfonts = rpr.find(qn("w:rFonts"))
if rfonts is None:
    rfonts = OxmlElement("w:rFonts")
    rpr.append(rfonts)
rfonts.set(qn("w:eastAsia"), "Calibri")


def _estilo(nombre, tam, color, antes, despues, negrita=True):
    st = doc.styles[nombre]
    st.font.name = "Calibri"
    st.font.size = Pt(tam)
    st.font.bold = negrita
    st.font.color.rgb = color
    st.paragraph_format.space_before = Pt(antes)
    st.paragraph_format.space_after = Pt(despues)
    st.paragraph_format.keep_with_next = True


_estilo("Heading 1", 15, VERDE, 16, 7)
_estilo("Heading 2", 12, RGBColor(0x1F, 0x3A, 0x28), 12, 5)
_estilo("Heading 3", 11, RGBColor(0x33, 0x4A, 0x3A), 9, 4)


def p(texto="", style=None, size=None, bold=False, italic=False, align=None,
      antes=None, despues=None, color=None):
    par = doc.add_paragraph(style=style)
    run = par.add_run(texto)
    if size:
        run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    if align == "c":
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "j":
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if antes is not None:
        par.paragraph_format.space_before = Pt(antes)
    if despues is not None:
        par.paragraph_format.space_after = Pt(despues)
    return par


def vinetas(items):
    for it in items:
        par = doc.add_paragraph(style="List Bullet")
        par.paragraph_format.space_after = Pt(2)
        if isinstance(it, tuple):
            run = par.add_run(it[0])
            run.bold = True
            par.add_run(it[1])
        else:
            par.add_run(it)


def _sombrear(celda, color):
    tcpr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def _borde(tabla_, color="C9D4CE"):
    borders = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), color)
        borders.append(el)
    tabla_._tbl.tblPr.append(borders)


def tabla(encabezados, filas, anchos=None, fuente=8.8, cabecera="154A1C"):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _borde(t)
    hdr = t.rows[0].cells
    for i, texto in enumerate(encabezados):
        hdr[i].text = ""
        par = hdr[i].paragraphs[0]
        run = par.add_run(texto)
        run.bold = True
        run.font.size = Pt(fuente)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        par.paragraph_format.space_after = Pt(2)
        par.paragraph_format.space_before = Pt(2)
        _sombrear(hdr[i], cabecera)
    for n, fila in enumerate(filas):
        celdas = t.add_row().cells
        for i, valor in enumerate(fila):
            celdas[i].text = ""
            par = celdas[i].paragraphs[0]
            run = par.add_run(str(valor))
            run.font.size = Pt(fuente)
            par.paragraph_format.space_after = Pt(2)
            par.paragraph_format.space_before = Pt(2)
            if n % 2 == 1:
                _sombrear(celdas[i], GRIS_TABLA)
    if anchos:
        for fila in t.rows:
            for i, ancho in enumerate(anchos):
                fila.cells[i].width = Cm(ancho)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def codigo(texto, titulo=None):
    t = doc.add_table(rows=1, cols=1)
    celda = t.rows[0].cells[0]
    celda.text = ""
    _sombrear(celda, GRIS_CODIGO)
    _borde(t, "D8E0DB")
    par = celda.paragraphs[0]
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(4)
    if titulo:
        rt = par.add_run(titulo + "\n")
        rt.bold = True
        rt.font.size = Pt(8.5)
        rt.font.color.rgb = VERDE
    run = par.add_run(texto)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def nota(texto, titulo="Nota"):
    t = doc.add_table(rows=1, cols=1)
    celda = t.rows[0].cells[0]
    celda.text = ""
    _sombrear(celda, VERDE_CLARO)
    par = celda.paragraphs[0]
    par.paragraph_format.space_before = Pt(3)
    par.paragraph_format.space_after = Pt(3)
    run = par.add_run(f"{titulo}. ")
    run.bold = True
    run.font.size = Pt(9)
    run.font.color.rgb = VERDE
    run2 = par.add_run(texto)
    run2.font.size = Pt(9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def salto():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


pie = sec.footer.paragraphs[0]
pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = pie.add_run("Plan de Mantención · AZA Analyzer · Aceros AZA ")
run.font.size = Pt(8)
run.font.color.rgb = RGBColor(0x78, 0x90, 0x9C)
campo = OxmlElement("w:fldSimple")
campo.set(qn("w:instr"), "PAGE")
pie._p.append(campo)

# ================================================================= PORTADA ==
p("PROYECTO INTEGRADO · INACAP SANTIAGO CENTRO", size=9, bold=True,
  color=GRIS_TEXTO, antes=40, despues=2)
logo = os.path.join(IMG, "aza_portada.png")
if os.path.exists(logo):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(8)
    par.add_run().add_picture(logo, height=Cm(2.4))

p("Plan de Mantención", size=27, bold=True, color=VERDE, despues=2, antes=6)
p("Sostenibilidad, evolución y continuidad del sistema", size=13,
  color=RGBColor(0x33, 0x4A, 0x3A), despues=22)

tabla(["Dato", "Detalle"],
      [["Cliente", "Aceros AZA · Robotic Systems Chile"],
       ["Producto", "AZA Analyzer — Sistema Web de Monitoreo y Trazabilidad del Trefilado"],
       ["Equipo", "Leonardo Daza (Product Owner)\nJosé Sarabia (Scrum Master · backend)\n"
                  "Daniel Paredes (frontend · QA)"],
       ["Docente", "Armin Vladimir Brun Rüth"],
       ["Versión", "1.0 — diciembre de 2026"],
       ["Alcance", "Aplicación, API, base de datos, almacenamiento de imágenes, "
                   "pipeline de visión e infraestructura"]],
      anchos=[3.6, 12.6], fuente=9.2)

nota("Este plan define cómo se mantiene vivo el sistema después de la entrega: qué se revisa, "
     "cada cuánto, quién lo hace, con qué herramientas y cómo se responde ante una falla.",
     "Para qué sirve")

salto()

# =============================================================== CONTENIDO ==
doc.add_heading("Contenido", level=1)
for titulo in [
    "1. Objetivo y alcance",
    "2. Inventario de componentes",
    "3. Tipos de mantenimiento",
    "4. Roles y responsabilidades",
    "5. Calendario y frecuencias",
    "6. Procedimientos operativos",
    "7. Herramientas",
    "8. Escalabilidad y evolución",
    "9. Indicadores de salud del servicio",
    "10. Riesgos y mitigación",
    "11. Estimación de esfuerzo",
    "12. Versionado y registro de cambios",
    "Anexo. Lista de verificación mensual",
]:
    par = doc.add_paragraph(titulo)
    par.paragraph_format.space_after = Pt(3)

salto()

# ============================================================ 1. OBJETIVO ==
doc.add_heading("1. Objetivo y alcance", level=1)
p("El objetivo del plan es asegurar que AZA Analyzer siga funcionando, siga siendo confiable y "
  "pueda evolucionar durante toda su vida útil, con un costo de operación acotado para una "
  "planta de trefilado.", align="j")
p("El alcance cubre los seis componentes del sistema:", align="j")
vinetas([
    ("Aplicación web. ", "Interfaz de operador, supervisor y administrador."),
    ("API. ", "Servicio FastAPI con las reglas de negocio, autenticación y auditoría."),
    ("Base de datos. ", "SQLite en local y PostgreSQL 16 en la nube."),
    ("Almacenamiento de imágenes. ", "Sistema de archivos local o bucket S3."),
    ("Pipeline de visión. ", "Medición del ángulo sobre la ráfaga de imágenes."),
    ("Infraestructura. ", "Instancia EC2, contenedores Docker, red y respaldos."),
])
p("Queda fuera del alcance el mantenimiento del hardware de planta (cámara, iluminación, "
  "mecánica del tren), que se rige por el plan de mantenimiento industrial de AZA; el sistema "
  "solo consume su señal.", align="j")

# ========================================================= 2. INVENTARIO ====
doc.add_heading("2. Inventario de componentes", level=1)
p("Cada componente tiene un responsable, una forma de verificarse y un procedimiento asociado.",
  align="j")
tabla(["Componente", "Tecnología", "Cómo se verifica", "Criticidad"],
      [["Interfaz web", "HTML, CSS, JS sin framework", "Prueba manual de cada vista; consola del navegador sin errores", "Media"],
       ["API", "FastAPI + Pydantic", "Suite de 64 pruebas automáticas; /api/health", "Alta"],
       ["Base de datos", "PostgreSQL 16 / SQLite", "Consulta de conteos, integridad y respaldos", "Alta"],
       ["Almacenamiento", "S3 / disco local", "Objetos del bucket, lectura de una imagen", "Media"],
       ["Pipeline de visión", "OpenCV (APP-AZA)", "Medición de una ráfaga conocida; confianza del resultado", "Alta"],
       ["Infraestructura", "EC2 t3.micro + Docker", "Estado del contenedor, disco, CPU y memoria", "Alta"],
       ["Documentación", "Manual, arquitectura, pruebas", "Revisión tras cada versión funcional", "Baja"]],
      anchos=[3.2, 3.8, 6.4, 2.2], fuente=8.6)

# ============================================================ 3. TIPOS ======
doc.add_heading("3. Tipos de mantenimiento", level=1)
tabla(["Tipo", "Qué incluye", "Ejemplo en este sistema", "Frecuencia"],
      [["Correctivo", "Corregir un defecto reportado",
        "Un usuario no puede reactivarse desde la interfaz", "Según incidente"],
       ["Preventivo", "Evitar fallas antes de que ocurran",
        "Revisar espacio en disco y purgar imágenes antiguas", "Semanal / mensual"],
       ["Adaptativo", "Ajustarse a cambios del entorno",
        "Actualizar dependencias o migrar a otra versión de PostgreSQL", "Trimestral"],
       ["Perfectivo", "Mejorar lo que ya funciona",
        "Acelerar el histórico agregando índices", "Trimestral"],
       ["Evolutivo", "Agregar funcionalidad nueva",
        "Importación desde Excel, corrida de trefilado en vivo", "Por sprint"]],
      anchos=[2.8, 4.4, 6.4, 2.5], fuente=8.8)

nota("Todo cambio, sea correctivo o evolutivo, sigue el mismo circuito: rama en Git, pruebas "
     "automáticas, revisión y despliegue con respaldo previo.", "Un solo circuito de cambio")

# ============================================================ 4. ROLES ======
doc.add_heading("4. Roles y responsabilidades", level=1)
tabla(["Actividad", "Product Owner", "Backend", "Frontend / QA", "Administrador AZA"],
      [["Priorizar cambios y aprobar alcance", "R", "C", "C", "C"],
       ["Desarrollar API y modelo de datos", "I", "R", "C", "I"],
       ["Desarrollar interfaz y pruebas de UI", "I", "C", "R", "I"],
       ["Ejecutar la suite de pruebas", "I", "C", "R", "I"],
       ["Aprobar y ejecutar despliegues", "A", "R", "C", "C"],
       ["Gestionar usuarios y permisos", "I", "I", "I", "R"],
       ["Revisar respaldos y restaurar", "I", "C", "I", "R"],
       ["Atender alarmas de calidad", "I", "I", "I", "R"]],
      anchos=[6.6, 2.4, 2.2, 2.6, 2.6], fuente=8.6)
p("R = responsable de ejecutar · A = aprueba · C = consultado · I = informado.", size=8.5,
  italic=True, color=GRIS_TEXTO)

# ======================================================== 5. CALENDARIO =====
doc.add_heading("5. Calendario y frecuencias", level=1)
tabla(["Frecuencia", "Actividad", "Responsable", "Evidencia"],
      [["Diario", "Verificar /api/health y el estado de los contenedores", "Backend",
        "Captura del panel de estado"],
       ["Diario", "Revisar que el respaldo automático se haya generado", "Administrador",
        "Listado de respaldos"],
       ["Semanal", "Revisar alarmas pendientes y cerrarlas con su solución", "Supervisor",
        "Bitácora de alarmas"],
       ["Semanal", "Revisar espacio en disco y purgar capturas antiguas", "Backend", "df -h"],
       ["Mensual", "Restaurar un respaldo en un entorno de prueba", "Backend",
        "Informe de restauración"],
       ["Mensual", "Revisar la bitácora de auditoría por accesos anómalos", "Administrador",
        "Exportación de auditoría"],
       ["Mensual", "Actualizar la documentación con los cambios del mes", "Product Owner",
        "Versión del manual"],
       ["Trimestral", "Actualizar dependencias y aplicar parches de seguridad", "Backend",
        "Pull request + pruebas en verde"],
       ["Trimestral", "Revisar índices y planes de consulta de la base", "Backend",
        "Comparación de tiempos"],
       ["Semestral", "Prueba de carga y revisión de escalabilidad", "QA",
        "Informe de pruebas de carga"],
       ["Anual", "Revisión completa del plan y de la arquitectura", "Equipo", "Acta de revisión"]],
      anchos=[2.4, 7.4, 3.0, 3.3], fuente=8.4)

# ====================================================== 6. PROCEDIMIENTOS ===
doc.add_heading("6. Procedimientos operativos", level=1)

doc.add_heading("6.1 Respaldo y restauración", level=2)
p("La aplicación genera un respaldo automático cada 24 horas y conserva los últimos diez. "
  "Además, el administrador puede crear uno manual antes de cualquier cambio riesgoso.", align="j")
codigo("""# respaldo manual desde la interfaz:  Respaldos -> Crear respaldo ahora
# o por API, con la sesión del administrador
curl -X POST http://SERVIDOR:8000/api/respaldos \\
     -H "Authorization: Bearer $TOKEN"

# restaurar una copia (pide doble confirmación en la interfaz)
curl -X POST http://SERVIDOR:8000/api/respaldos/restaurar \\
     -H "Authorization: Bearer $TOKEN" \\
     -H "Content-Type: application/json" \\
     -d '{"archivo": "respaldo-20261213-030000-automatico.json"}'""",
       "Respaldo y restauración")
p("Cada respaldo lleva una huella SHA-256: si el archivo se altera, la restauración se rechaza. "
  "La prueba mensual consiste en restaurar la copia más reciente en un entorno aislado y "
  "comparar los conteos con el respaldo usando la función «Comparar».", align="j")

doc.add_heading("6.2 Actualización de dependencias y parches", level=2)
vinetas([
    ("Revisión. ", "Cada trimestre se listan las versiones disponibles de FastAPI, SQLAlchemy, "
     "psycopg, boto3, OpenCV y python-docx."),
    ("Prueba. ", "Se actualiza en una rama, se ejecuta la suite completa (64 pruebas) y se "
     "verifica el pipeline con una ráfaga conocida."),
    ("Despliegue. ", "Se reconstruye la imagen Docker y se reinicia el contenedor."),
    ("Reversión. ", "Si falla, se vuelve a la imagen anterior, que queda etiquetada por versión."),
])

doc.add_heading("6.3 Despliegue de una nueva versión", level=2)
codigo("""# 1) respaldo previo
#    (Respaldos -> Crear respaldo ahora, o POST /api/respaldos)

# 2) subir el código al servidor y reconstruir la imagen
tar -czf app.tar.gz app web vision_aza requirements.txt
scp app.tar.gz ubuntu@SERVIDOR:/tmp/
ssh ubuntu@SERVIDOR "sudo tar -xzf /tmp/app.tar.gz -C /opt/aza && \\
                     cd /opt/aza && sudo docker compose up -d --build app"

# 3) verificar
curl -s http://SERVIDOR:8000/api/health""", "Despliegue estándar")

doc.add_heading("6.4 Monitoreo", level=2)
tabla(["Qué se mide", "Umbral de alerta", "Acción"],
      [["/api/health responde 200", "2 fallos seguidos", "Revisar contenedor y reiniciar"],
       ["Uso de disco", "más de 85 %", "Purgar capturas y reconstruir caché de Docker"],
       ["Uso de memoria del contenedor", "más de 80 %", "Reiniciar y revisar consultas"],
       ["Errores 5xx en la API", "más de 1 % de las solicitudes", "Revisar el log y la última versión"],
       ["Respaldos generados", "ninguno en 26 h", "Revisar el hilo de respaldo y el disco"],
       ["Alarmas sin cerrar", "más de 10 pendientes", "Escalar al supervisor de turno"]],
      anchos=[5.6, 5.4, 5.2], fuente=8.8)

doc.add_heading("6.5 Gestión de incidentes", level=2)
tabla(["Severidad", "Ejemplo", "Tiempo de respuesta", "Tiempo de solución"],
      [["Crítica", "La aplicación no responde o la base no está disponible", "15 minutos", "4 horas"],
       ["Alta", "Una función principal falla (login, simulación, historial)", "1 hora", "8 horas"],
       ["Media", "Una función secundaria falla o da resultados dudosos", "8 horas", "3 días"],
       ["Baja", "Detalle visual o mejora menor", "3 días", "Próxima versión"]],
      anchos=[2.6, 7.4, 2.8, 3.3], fuente=8.8)
p("Todo incidente se registra en la bitácora de auditoría con su causa y su solución, de modo "
  "que el historial sirva para evitar que se repita.", align="j")

doc.add_heading("6.6 Rotación de secretos", level=2)
vinetas([
    ("Clave de la base. ", "Se cambia cada seis meses o ante cualquier sospecha, actualizando "
     "el archivo .env del servidor y reiniciando el contenedor."),
    ("AZA_SECRETO. ", "Firma los tokens; rotarla invalida todas las sesiones activas, lo que "
     "obliga a los usuarios a volver a ingresar."),
    ("Credenciales de nube. ", "Las del laboratorio caducan solas; en producción se usan roles "
     "de IAM con permisos mínimos y rotación automática."),
    ("Llave SSH. ", "Se reemplaza por una nueva cuando cambia el equipo responsable del "
     "servidor, y se guarda fuera del repositorio."),
])

# ========================================================== 7. HERRAMIENTAS =
doc.add_heading("7. Herramientas", level=1)
tabla(["Herramienta", "Para qué se usa", "Frecuencia"],
      [["Git + GitHub", "Versionado, revisión de cambios e historial del proyecto", "Continuo"],
       ["pytest", "Suite de 64 pruebas de API y reglas de negocio", "Cada cambio"],
       ["Docker Compose", "Levantar la aplicación, PostgreSQL y el visor de base", "Cada despliegue"],
       ["pgweb / psql", "Consultar la base y verificar datos", "Diario / semanal"],
       ["Panel de Respaldos", "Crear, comparar y restaurar copias", "Semanal"],
       ["Bitácora de auditoría", "Revisar accesos y acciones sensibles", "Mensual"],
       ["Prometheus + Grafana (recomendado)", "Métricas de disponibilidad y latencia", "Al escalar"],
       ["Sentry (recomendado)", "Captura de errores en producción", "Al escalar"]],
      anchos=[4.6, 8.4, 3.2], fuente=8.8)

# ======================================================== 8. ESCALABILIDAD ==
doc.add_heading("8. Escalabilidad y evolución", level=1)
p("El sistema está dimensionado para una planta con un tren de trefilado. Estas son las "
  "fronteras conocidas y lo que corresponde hacer al acercarse a ellas.", align="j")

tabla(["Dimensión", "Situación actual", "Umbral", "Qué hacer al llegar"],
      [["Inspecciones", "Cientos de registros", "1 millón de filas",
        "Particionar por año y archivar lo anterior a 24 meses"],
       ["Usuarios", "5 cuentas", "50 simultáneas",
        "Subir la instancia a t3.small y usar varias réplicas de la API"],
       ["Imágenes", "600 objetos en S3", "Ciclo de vida a 12 meses",
        "Regla de ciclo de vida: pasar a Glacier las ráfagas de más de un año"],
       ["Conexiones a la base", "Una instancia", "100 conexiones",
        "Pool de conexiones y réplica de lectura para reportes"],
       ["Cálculo de visión", "3 segundos por ráfaga", "Un turno completo",
        "Cola de trabajos con un proceso dedicado por cámara"]],
      anchos=[2.8, 4.0, 4.0, 5.4], fuente=8.6)

p("La arquitectura ya separa interfaz, API, datos y visión, de modo que cada dimensión se "
  "escala por separado sin reescribir el sistema.", align="j")

# ========================================================== 9. INDICADORES ==
doc.add_heading("9. Indicadores de salud del servicio", level=1)
tabla(["Indicador", "Meta", "Cómo se calcula"],
      [["Disponibilidad", "99 % en horario de planta", "Minutos con /api/health en 200 sobre el total"],
       ["Latencia del dashboard", "menos de 500 ms (p95)", "Tiempo de respuesta de /api/dashboard"],
       ["Latencia del histórico", "menos de 1 s (p95)", "Tiempo de /api/inspecciones con filtros"],
       ["Tiempo de medición", "menos de 4 s por ráfaga", "Duración registrada en cada inspección"],
       ["Cobertura de pruebas", "100 % de las reglas críticas", "Suite ejecutada en cada cambio"],
       ["Respaldos exitosos", "100 % de los programados", "Conteo de archivos contra el calendario"]],
      anchos=[4.6, 4.4, 7.2], fuente=8.8)

# ============================================================== 10. RIESGOS =
doc.add_heading("10. Riesgos y mitigación", level=1)
tabla(["Riesgo", "Impacto", "Probabilidad", "Mitigación"],
      [["Pérdida de la base de datos", "Alto", "Baja", "Respaldo diario + prueba mensual de restauración"],
       ["Falla del pipeline de visión", "Alto", "Media", "Medidor interno de respaldo y verificador de ráfaga"],
       ["Disco lleno por imágenes", "Medio", "Alta", "Purga automática y alerta al 85 %"],
       ["Dependencia del laboratorio AWS", "Medio", "Alta", "Despliegue reproducible en cualquier cuenta"],
       ["Cambio de personal del equipo", "Medio", "Media", "Documentación y repositorio actualizados"],
       ["Acceso indebido a una cuenta", "Alto", "Baja", "Bloqueo por intentos, sesión única y auditoría"]],
      anchos=[4.6, 2.2, 2.4, 7.0], fuente=8.8)

# ============================================================ 11. ESFUERZO =
doc.add_heading("11. Estimación de esfuerzo", level=1)
tabla(["Rol", "Horas por mes", "Actividades"],
      [["Backend", "6", "Revisión de logs, respaldos, parches y correcciones"],
       ["Frontend / QA", "4", "Pruebas de interfaz, regresión y ajustes visuales"],
       ["Product Owner", "2", "Priorización, documentación y coordinación con AZA"],
       ["Administrador AZA", "3", "Usuarios, permisos, alarmas y respaldos manuales"],
       ["Total", "15", "Equivalente a medio día por semana"]],
      anchos=[4.0, 3.4, 8.8], fuente=8.8)
p("Con ese esfuerzo se sostiene la operación y se reserva capacidad para una mejora evolutiva "
  "por trimestre.", align="j")

# ======================================================== 12. VERSIONADO ====
doc.add_heading("12. Versionado y registro de cambios", level=1)
p("El proyecto usa versionado semántico (MAYOR.MENOR.CORRECCIÓN) y cada entrega queda "
  "registrada en el historial de Git con un mensaje que describe el cambio.", align="j")
tabla(["Versión", "Contenido", "Estado"],
      [["1.0", "Prototipo funcional: dashboard, histórico, simulador, recetas y auditoría", "Entregada"],
       ["1.1", "Seguridad: bloqueo de cuentas, sesión única, cierre por inactividad", "Entregada"],
       ["1.2", "Alarmas con revisión, permisos por usuario y configuración", "Entregada"],
       ["1.3", "Estadísticas, comparador de operadores e informe de gestión", "Entregada"],
       ["1.4", "Respaldos, importación desde Excel y trefilado en vivo", "Entregada"]],
      anchos=[1.8, 11.4, 3.0], fuente=8.8)

# ============================================================== ANEXO =======
salto()
doc.add_heading("Anexo. Lista de verificación mensual", level=1)
p("Se imprime y se completa cada mes; queda archivada como evidencia del mantenimiento.",
  align="j")
tabla(["#", "Verificación", "Resultado", "Responsable", "Fecha"],
      [["1", "La aplicación responde y el panel de estado está en verde", "☐ ok  ☐ falla", "", ""],
       ["2", "Los respaldos del mes están completos", "☐ ok  ☐ falla", "", ""],
       ["3", "Se restauró un respaldo de prueba con éxito", "☐ ok  ☐ falla", "", ""],
       ["4", "No hay alarmas sin cerrar de más de 30 días", "☐ ok  ☐ falla", "", ""],
       ["5", "La bitácora no muestra accesos anómalos", "☐ ok  ☐ falla", "", ""],
       ["6", "El disco está por debajo del 80 %", "☐ ok  ☐ falla", "", ""],
       ["7", "La suite de pruebas está en verde", "☐ ok  ☐ falla", "", ""],
       ["8", "La documentación refleja los cambios del mes", "☐ ok  ☐ falla", "", ""]],
      anchos=[0.8, 8.6, 3.0, 2.6, 1.8], fuente=8.6)

p("Plan elaborado por el equipo del proyecto · Diciembre de 2026", size=8.5, italic=True,
  align="c", color=GRIS_TEXTO, antes=16)

doc.save(SALIDA)
print("Plan de mantención generado:", SALIDA)
