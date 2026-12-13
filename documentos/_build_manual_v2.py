# -*- coding: utf-8 -*-
"""Genera el Manual de Uso v2 del prototipo AZA Analyzer (DOCX).

Reescribe el manual con el rediseño de noviembre de 2026: login con logo
oficial, alarmas, estadísticas, ficha de operador, informe de gestión,
permisos granulares y respaldos.
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(RAIZ, "App-Funcional", "evidencias")
IMG = os.path.join(RAIZ, "App-Funcional", "web", "img")
SALIDA = os.path.join(RAIZ, "documentos", "Manual_de_Uso_AZA.docx")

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
    return st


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
    elif align == "r":
        par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if antes is not None:
        par.paragraph_format.space_before = Pt(antes)
    if despues is not None:
        par.paragraph_format.space_after = Pt(despues)
    return par


def vinetas(items, style="List Bullet"):
    for it in items:
        par = doc.add_paragraph(style=style)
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


def _borde_tabla(tabla_, color="C9D4CE"):
    tbl = tabla_._tbl
    borders = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), color)
        borders.append(el)
    tbl.tblPr.append(borders)


def tabla(encabezados, filas, anchos=None, fuente=9, cabecera="154A1C"):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _borde_tabla(t)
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


def _no_partir(tabla_):
    tr = tabla_.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def codigo(texto, titulo=None):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _no_partir(t)
    celda = t.rows[0].cells[0]
    celda.text = ""
    _sombrear(celda, GRIS_CODIGO)
    _borde_tabla(t, "D8E0DB")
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
    return t


figuras = [0]


def figura(nombre, leyenda, ancho=15.6):
    ruta = os.path.join(EVID, nombre)
    if not os.path.exists(ruta):
        return
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(3)
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(ruta, width=Cm(ancho))
    figuras[0] += 1
    pie = doc.add_paragraph()
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = pie.add_run(f"Figura {figuras[0]}. {leyenda}")
    run.italic = True
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRIS_TEXTO
    pie.paragraph_format.space_after = Pt(10)


def nota(texto, titulo="Nota"):
    t = doc.add_table(rows=1, cols=1)
    _no_partir(t)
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


# ---------------------------------------------------------- pie de página ---
pie = sec.footer.paragraphs[0]
pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = pie.add_run("Manual de Uso · AZA Analyzer · Aceros AZA ")
run.font.size = Pt(8)
run.font.color.rgb = RGBColor(0x78, 0x90, 0x9C)
campo = OxmlElement("w:fldSimple")
campo.set(qn("w:instr"), "PAGE")
pie._p.append(campo)

# ================================================================= PORTADA ==
p("PROYECTO INTEGRADO · INACAP SANTIAGO CENTRO", size=9, bold=True,
  color=GRIS_TEXTO, antes=46, despues=2)

logo = os.path.join(IMG, "aza_portada.png")
if os.path.exists(logo):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(10)
    par.add_run().add_picture(logo, height=Cm(2.5))

p("Sistema Web de Monitoreo y", size=26, bold=True, color=VERDE, despues=0, antes=4)
p("Trazabilidad del Trefilado", size=26, bold=True, color=VERDE, despues=10)
p("Manual de uso y guía de la base de datos", size=13,
  color=RGBColor(0x33, 0x4A, 0x3A), despues=20)

tabla(["Dato", "Detalle"],
      [["Cliente", "Aceros AZA · Robotic Systems Chile"],
       ["Producto", "AZA Analyzer — prototipo funcional (ES3)"],
       ["Equipo", "Leonardo Daza (Product Owner)\nJosé Sarabia (Scrum Master · backend)\n"
                  "Daniel Paredes (frontend · QA)"],
       ["Docente", "Armin Vladimir Brun Rüth"],
       ["Aplicación local", "http://127.0.0.1:8000"],
       ["Publicado en AWS", "http://100.31.65.159:8000 (aplicación)\n"
                            "http://100.31.65.159:8081 (visor de la base)"],
       ["Repositorio", "https://github.com/leodza/aza-prototipo"],
       ["Versión del manual", "2.0 — diciembre de 2026"]],
      anchos=[4.6, 11.6], fuente=9.5)

nota("Este manual explica qué hace el sistema, cómo se usa pantalla por pantalla, dónde "
     "queda guardada la información y qué medidas de seguridad tiene implementadas. La "
     "versión 2.0 incorpora el rediseño de la interfaz, las alarmas, las estadísticas por "
     "operador, el informe de gestión, los permisos granulares y los respaldos.", "Qué cambió")

salto()

# =============================================================== CONTENIDO ==
doc.add_heading("Contenido", level=1)
for titulo in [
    "1. Qué es el sistema y cómo se usa",
    "2. Cómo está montado (arquitectura)",
    "3. Acceso, contraseña y sesión",
    "4. Dashboard",
    "5. Histórico y exportación",
    "6. Detalle de una inspección",
    "7. Simulador",
    "8. Recetas y materiales",
    "9. Alarmas",
    "10. Estadísticas y ficha del operador",
    "11. Informe de gestión",
    "12. Usuarios, roles y permisos",
    "13. Respaldos",
    "14. Auditoría",
    "15. Dónde está guardada la información",
    "16. Seguridad implementada",
    "17. Despliegue en AWS",
    "Anexo A. Matriz de roles y permisos",
    "Anexo B. Solución de problemas",
]:
    par = doc.add_paragraph(titulo)
    par.paragraph_format.space_after = Pt(3)

salto()

# ============================================== 1. QUÉ ES Y CÓMO SE USA ======
doc.add_heading("1. Qué es el sistema y cómo se usa", level=1)
p("AZA Analyzer mide el ángulo de salida del trefilado a partir de una ráfaga de dieciséis "
  "imágenes que captura el pipeline de visión (APP-AZA) y deja cada medición registrada con "
  "su receta, lote, batch, material y operador. El objetivo es que ninguna pieza quede sin "
  "trazabilidad: si algo sale fuera de tolerancia, se puede saber cuándo, en qué lote y quién "
  "lo midió.", align="j")
p("La aplicación se usa desde el navegador, sin instalar nada. El operador entra con su "
  "usuario y contraseña, y ve solo lo que necesita para su trabajo; el supervisor y el "
  "administrador tienen vistas adicionales de análisis y configuración.", align="j")

doc.add_heading("Requisitos", level=2)
vinetas([
    ("Navegador actualizado. ", "Chrome, Edge o Firefox recientes; no requiere plugins."),
    ("Pantalla de 1366 × 768 o superior. ", "La interfaz es adaptable y funciona en notebooks."),
    ("Red local. ", "Si el sistema está desplegado en la nube, alcanza con acceso a internet."),
])

doc.add_heading("Cómo se entra", level=2)
vinetas([
    ("Local. ", "Ejecutar INICIAR.bat y abrir http://127.0.0.1:8000."),
    ("Nube. ", "Abrir la dirección de la instancia (por ejemplo http://IP:8000)."),
    ("Credenciales iniciales de demostración. ", "ldaza / jsarabia / dparedes con la "
     "contraseña 1234. En producción cada cuenta usa su propia contraseña."),
])

# ================================================== 2. ARQUITECTURA =========
doc.add_heading("2. Cómo está montado (arquitectura)", level=1)
p("El sistema tiene cuatro piezas que trabajan juntas. Cada una se puede reemplazar sin "
  "tocar las demás, que es lo que permite pasar de una demostración local a un despliegue "
  "en la nube sin reescribir código.", align="j")

tabla(["Capa", "Tecnología", "Responsabilidad"],
      [["Interfaz", "HTML, CSS y JavaScript sin framework",
        "Pantallas, formularios y gráficos; se sirve desde el mismo servidor"],
       ["API", "FastAPI + Pydantic",
        "Autenticación, reglas de negocio, validación y bitácora"],
       ["Datos", "SQLAlchemy 2 con SQLite o PostgreSQL",
        "Persistencia de inspecciones, recetas, usuarios y auditoría"],
       ["Visión", "Pipeline APP-AZA (OpenCV)",
        "Mide el ángulo sobre la ráfaga de imágenes y devuelve el resultado"]],
      anchos=[2.8, 4.9, 8.5], fuente=9)

p("En local la base es un archivo SQLite (data/aza.db). En la nube es PostgreSQL 16 dentro "
  "de un contenedor Docker, y las imágenes se guardan en un bucket de S3. El código elige "
  "una u otra configuración con variables de entorno, sin cambios en el código.", align="j")

nota("La aplicación no guarda imágenes dentro de la base de datos: guarda solo la clave del "
     "objeto (por ejemplo capturas/INSP-000123/frame-01.bmp). Las imágenes viven en el "
     "sistema de archivos local o en el bucket de S3.", "Dónde van las imágenes")

# ================================================ 3. ACCESO Y SEGURIDAD ======
doc.add_heading("3. Acceso, contraseña y sesión", level=1)
figura("61_login_logo_aza.png", "Pantalla de acceso con la identidad de Aceros AZA. El campo "
       "acepta usuario, correo o nombre completo.")

p("El ingreso se hace con un único campo de identificación, que acepta el nombre de usuario, "
  "el correo corporativo o el nombre completo. El servidor resuelve las tres formas y, si el "
  "usuario está bloqueado o inactivo, lo informa sin revelar si la cuenta existe.", align="j")

doc.add_heading("Contraseñas", level=2)
p("Toda contraseña debe tener al menos ocho caracteres e incluir una mayúscula, una minúscula "
  "y un número. Las cuentas de demostración conservan el PIN corto por compatibilidad, pero "
  "cualquier cuenta nueva se valida contra esa política.", align="j")
vinetas([
    ("Almacenamiento. ", "Se guarda un hash PBKDF2-HMAC-SHA256 con 200 000 iteraciones y sal "
     "única; nunca la contraseña en claro."),
    ("Error de tipeo. ", "Tras cinco intentos fallidos la cuenta se bloquea quince minutos "
     "(valores configurables por el administrador)."),
    ("Olvido de contraseña. ", "El enlace «¿Olvidaste tu contraseña?» envía una solicitud al "
     "administrador, que la restablece desde Configuración."),
])

doc.add_heading("Sesión", level=2)
vinetas([
    ("Token firmado. ", "El acceso usa un JWT HS256 de quince minutos, con refresh opaco "
     "guardado como hash en la base."),
    ("Sesión única. ", "Al iniciar sesión se revocan las sesiones anteriores del mismo usuario "
     "(configurable)."),
    ("Cierre por inactividad. ", "Si no hay actividad durante el tiempo configurado (veinte "
     "minutos por omisión), la sesión se cierra y se pide la contraseña otra vez."),
    ("Sin usuario recordado. ", "El navegador no completa el usuario ni la contraseña: los "
     "campos vienen vacíos para que nadie pueda entrar con la sesión de otro."),
])

# ======================================================== 4. DASHBOARD ======
doc.add_heading("4. Dashboard", level=1)
figura("42_dashboard_oscuro.png", "Dashboard del turno: indicadores, última inspección, "
       "tendencia del ángulo y últimos registros.")

p("Es la pantalla de entrada. Resume el turno en cuatro indicadores —inspecciones, aprobadas, "
  "rechazadas y sin receta— y muestra la última medición con su medidor de ángulo, la "
  "tolerancia vigente y el origen del dato.", align="j")
vinetas([
    ("Banner superior. ", "Última inspección con fecha, lote, receta y estado."),
    ("Medidor. ", "Ángulo medido sobre un arco de 0° a 180°, con la aguja y la zona de "
     "tolerancia marcada en la barra inferior."),
    ("Tendencia. ", "Últimas veinte inspecciones: verde si aprobaron, rojo si no."),
    ("Últimos registros. ", "Tabla con los movimientos más recientes; cada fila abre el detalle."),
])

nota("La información técnica del motor y del almacenamiento se oculta al rol operador: ve "
     "solo lo que necesita para operar.", "Vista por rol")

# ======================================================== 5. HISTÓRICO ======
doc.add_heading("5. Histórico y exportación", level=1)
figura("56_historico_centrado.png", "Consulta histórica con filtros combinables y resultados "
       "paginados, ordenados por lote y batch.")

p("Permite buscar cualquier medición por rango de fechas, receta, lote, estado u operador, y "
  "ordenar por lote y batch o por fecha. Los filtros se combinan y el resultado se pagina de "
  "a veinte registros.", align="j")
vinetas([
    ("Filtro por operador. ", "Aísla el trabajo de una persona en el período consultado."),
    ("Exportar CSV. ", "Descarga los resultados con diecisiete columnas separadas: "
     "identificador, fecha, receta y su código, lote, batch, material, operador, ángulo, "
     "límites, estado, origen, velocidad, desviación e imagen."),
    ("Limpiar. ", "Pide confirmación antes de restablecer los filtros, para no perder la "
     "consulta por un clic accidental."),
])

doc.add_heading("Importar mediciones desde Excel", level=2)
figura("71_importar_vista_previa.png", "Importación desde Excel: la vista previa valida cada "
       "fila y marca los errores antes de guardar nada.")

p("Además de medir en línea, el sistema puede incorporar mediciones hechas en otra parte: "
  "una planilla del turno, un respaldo de la balanza o datos de un ensayo. El flujo tiene "
  "tres pasos y nada se guarda hasta el final.", align="j")
vinetas([
    ("Descargar la plantilla. ", "Trae las columnas correctas, tres filas de ejemplo y una "
     "hoja de instrucciones."),
    ("Subir el archivo. ", "Se aceptan planillas de hasta 5.000 filas con fecha, receta, lote, "
     "batch, operador, ángulo, material y observación."),
    ("Revisar y confirmar. ", "La vista previa muestra cada fila con su estado calculado y, "
     "si algo falta, explica el motivo: «la receta no existe», «falta el ángulo»."),
])

p("Junto al archivo se puede agregar información adicional que completa las filas "
  "incompletas: una nota para la bitácora, y una receta, un lote o un operador por defecto. "
  "Si el archivo trae un lote que no existe, se crea automáticamente; si una fila queda "
  "fuera de tolerancia, se registra la alarma correspondiente igual que en una medición real.",
  align="j")

nota("Esta pantalla funciona igual en local y en la nube: lo que se importa queda en la base "
     "de datos del servidor donde estés trabajando, con su registro en la auditoría.",
     "Mismo comportamiento en los dos entornos")

# ========================================================= 6. DETALLE ======
doc.add_heading("6. Detalle de una inspección", level=1)
figura("52_detalle_ancho.png", "Detalle: datos de la medición, imagen del diagnóstico y "
       "trazabilidad técnica en dos columnas.")

p("Cada registro guarda una copia de los límites con los que fue evaluado. Si mañana cambia "
  "la tolerancia de la receta, la inspección antigua sigue mostrando el rango original: el "
  "registro es inmutable.", align="j")
vinetas([
    ("Datos de la medición. ", "Ángulo, estado, receta aplicada, material, lote, batch, "
     "operador, velocidad y desviación respecto del centro."),
    ("Imagen. ", "La captura del frame de salida, si el pipeline la guardó."),
    ("Trazabilidad técnica. ", "Confianza del análisis, tiempo de proceso, círculo detectado "
     "y frame de salida."),
])

# ======================================================= 7. SIMULADOR =======
doc.add_heading("7. Simulador", level=1)
figura("65_simulador.png", "Simulador: receta, lote y batch, modo de disparo y control manual "
       "de la velocidad del tren.")

p("El simulador permite disparar una inspección de prueba sin esperar al tren real. Se elige "
  "la receta, el lote y el batch, y el modo puede ser normal (dentro de tolerancia), fuera "
  "(rechazo) o aleatorio.", align="j")
vinetas([
    ("Velocidad del tren. ", "Se ajusta con la barra o escribiendo el valor directamente en "
     "el campo numérico; ambos quedan sincronizados."),
    ("Efecto sobre el ángulo. ", "La pantalla indica cuántos grados debería mover la velocidad "
     "respecto de la nominal."),
    ("Resultado. ", "Al disparar se muestra el ángulo medido, el estado y la desviación contra "
     "el centro de tolerancia."),
])

doc.add_heading("Corrida de trefilado en vivo", level=2)
figura("76_en_vivo_corregido.png", "Corrida en vivo: el ángulo arrancó fuera de rango, el "
       "sistema indicó cuánto bajar la velocidad y la medición volvió a la tolerancia.")

p("Una sola captura no alcanza para decidir: en la planta el material pasa durante minutos y "
  "el operador corrige sobre la marcha. Esta pantalla reproduce ese ciclo completo. Se elige "
  "la receta y la duración (de 30 segundos a 4 minutos) y la aplicación toma una captura real "
  "cada dos, tres o cinco segundos.", align="j")

vinetas([
    ("Mientras corre. ", "Se ve el ángulo de la última captura, la franja de tolerancia, el "
     "tiempo restante y un consejo concreto: «bajá la velocidad unos 4 m/min»."),
    ("Ajuste inmediato. ", "Los botones −2, −1, +1 y +2 o la barra cambian la velocidad al "
     "instante; el cambio tarda unos segundos en notarse en el material, como en la realidad."),
    ("Evolución. ", "El gráfico muestra cada captura como un punto: verde si quedó dentro de "
     "tolerancia, rojo si no. La franja verde es el rango de la receta."),
    ("Imagen de cada captura. ", "Cada medición guarda su imagen de diagnóstico: se ve en la "
     "tarjeta y queda almacenada con la inspección, en S3 cuando corre en la nube."),
    ("Al terminar. ", "El resumen indica capturas, aprobadas, rechazadas, metros de material "
     "perdidos, mejor racha y un veredicto sobre la ejecución."),
])

nota("Cada captura se guarda como una inspección más, con origen «corrida», y las que salen "
     "fuera de rango generan su alarma. El registro queda en el histórico igual que una "
     "medición de planta.", "Todo queda registrado")

# =================================================== 8. RECETAS Y MATERIALES
doc.add_heading("8. Recetas y materiales", level=1)
figura("58_recetas_ok.png", "Recetas configuradas con sus tolerancias, espesor, material, "
       "cantidad de registros y estado.")

p("Una receta define el rango de ángulo aceptable para un producto. Solo el administrador "
  "puede crear o editar recetas y materiales; el resto de los roles las consulta.", align="j")
p("Los botones «+ Nueva receta» y «+ Material» abren una ventana emergente con el formulario, "
  "sin salir de la pantalla.")

figura("44_modal_receta.png", "Ventana de alta de receta: nombre, tolerancia, espesor y "
       "material.", ancho=13.5)

nota("Cambiar una tolerancia no altera los registros ya evaluados. Cada inspección conserva "
     "los límites con los que fue juzgada, y así la trazabilidad no se rompe.", "Registro inmutable")

# ========================================================= 9. ALARMAS ======
doc.add_heading("9. Alarmas", level=1)
figura("45_alarmas.png", "Alarmas de tolerancia con severidad, estado y acceso a la revisión.")

p("Cuando una inspección sale del rango de su receta, el sistema genera una alarma. La "
  "pantalla permite filtrarlas por estado y revisarlas una por una.", align="j")
tabla(["Estado", "Qué significa", "Qué se puede hacer"],
      [["Pendiente", "Nadie la ha revisado todavía", "Marcarla en revisión o solucionarla"],
       ["En revisión", "Alguien la está analizando", "Dejarla así o cerrarla con la solución"],
       ["Solucionada", "Se corrigió la causa", "Solo consultar el detalle de la solución"]],
      anchos=[3.2, 6.4, 6.6], fuente=9)

p("Para cerrar una alarma es obligatorio escribir el detalle de la solución. Sin ese texto el "
  "sistema no la marca como solucionada, de modo que siempre queda registro de qué se hizo.",
  align="j")

# ============================================== 10. ESTADÍSTICAS Y FICHA ====
doc.add_heading("10. Estadísticas y ficha del operador", level=1)
figura("48_estadisticas.png", "Rendimiento por operador con gráfico de barras apiladas y "
       "nivel de desempeño.")

p("Compara el trabajo de cada persona en el período elegido: cuántas inspecciones hizo, qué "
  "proporción aprobó, el ángulo medio y el tiempo medio de análisis. El semáforo de desempeño "
  "es una ayuda visual, no una sanción: alto desde 90 %, medio desde 75 %, a revisar por "
  "debajo.", align="j")

doc.add_heading("Comparador por pares", level=2)
figura("50_comparador_pares.png", "Comparación entre dos operadores: recetas trabajadas, "
       "métricas enfrentadas y veredicto por volumen, calidad y velocidad.")

p("Se eligen dos operadores y el sistema los enfrenta métrica por métrica, resaltando en "
  "verde al que gana cada una. Abajo indica qué recetas trabajó cada uno, cuáles tienen en "
  "común y cuáles son exclusivas. El botón «Informe» descarga la comparación en HTML, lista "
  "para imprimir o adjuntar.", align="j")

doc.add_heading("Ficha individual", level=2)
figura("63_ficha_operador.png", "Ficha del operador: métricas, evolución semanal, recetas que "
       "trabajó y últimas inspecciones.")

p("Al hacer clic en cualquier fila de la tabla de estadísticas se abre la ficha de esa "
  "persona: sus indicadores, su evolución en las últimas doce semanas, las recetas que "
  "trabajó, sus últimas diez inspecciones (clicables hacia el detalle) y su puesto en el "
  "ranking general.", align="j")

# ================================================ 11. INFORME DE GESTIÓN ====
doc.add_heading("11. Informe de gestión", level=1)
figura("53_informe_periodos.png", "Informe de gestión semanal con la producción por período y "
       "la variación frente al período anterior.")

p("Agrupa la producción por semana o por mes y la compara con el período anterior equivalente. "
  "Sirve para responder preguntas de gestión: ¿mejoramos o empeoramos?, ¿cuánto creció el "
  "volumen?, ¿la calidad se mantuvo?", align="j")
vinetas([
    ("Indicadores del período. ", "Inspecciones, aprobadas, rechazadas y la variación "
     "porcentual contra el período anterior."),
    ("Gráfico. ", "Barras por semana o mes, con las aprobadas en verde y las rechazadas en rojo."),
    ("Tabla. ", "Detalle por período: desde, hasta, total, aprobadas, rechazadas, porcentaje "
     "de aprobación y ángulo medio."),
    ("Descargar. ", "Genera un informe en HTML con los mismos datos, listo para presentar."),
])

# =========================================== 12. USUARIOS Y PERMISOS ========
doc.add_heading("12. Usuarios, roles y permisos", level=1)
figura("59_usuarios_aireado.png", "Gestión de usuarios: alta, estado, permisos y borrado.")

p("Solo el administrador administra cuentas. Al crear un usuario se define nombre, rol y "
  "contraseña, que debe cumplir la política. Las cuentas se pueden desactivar (sin borrar su "
  "historial) y volver a activar cuando sea necesario.", align="j")

doc.add_heading("Permisos granulares", level=2)
figura("51_permisos_usuario.png", "Ventana de permisos: además del rol, se pueden conceder "
       "accesos puntuales a un usuario.", ancho=13.5)

p("Además del rol, cada usuario puede recibir permisos puntuales. Esto sirve cuando alguien "
  "necesita una capacidad concreta sin cambiarle el rol completo.", align="j")
tabla(["Permiso", "Habilita"],
      [["simular", "Disparar inspecciones en el simulador"],
       ["ver_historico", "Consultar el histórico completo"],
       ["ver_auditoria", "Ver la bitácora de auditoría"],
       ["ver_estadisticas", "Ver estadísticas y comparar operadores"],
       ["editar_alarmas", "Revisar y cerrar alarmas"],
       ["gestionar_recetas", "Crear recetas y materiales"],
       ["gestionar_usuarios", "Crear, editar y dar de baja usuarios"],
       ["gestionar_respaldos", "Crear, restaurar y comparar respaldos"],
       ["gestionar_configuracion", "Cambiar los parámetros del sistema"]],
      anchos=[5.2, 11.0], fuente=9)

nota("Los permisos viajan firmados dentro del token de sesión y el servidor los verifica en "
     "cada llamada, no solo en el menú. Al cambiar los permisos, el usuario los recibe al "
     "volver a iniciar sesión.", "Se validan en el servidor")

# ======================================================== 13. RESPALDOS ====
doc.add_heading("13. Respaldos", level=1)
figura("49_respaldos.png", "Respaldos disponibles con su tamaño, origen y acciones.")

p("Un respaldo es un archivo con el contenido completo de la base y una huella de "
  "verificación. Se puede crear a mano, se crea automáticamente cada cierto número de horas "
  "(veinticuatro por omisión) y se conservan las últimas copias configuradas.", align="j")
vinetas([
    ("Crear ahora. ", "Genera una copia inmediata y la deja disponible en la lista."),
    ("Descargar. ", "Baja el archivo JSON para guardarlo fuera del servidor."),
    ("Restaurar. ", "Reemplaza el contenido actual por el de la copia, con doble confirmación."),
    ("Comparar. ", "Enfrenta dos copias tabla por tabla e indica qué creció y qué disminuyó."),
])

figura("60_importar_respaldo.png", "Importación de un respaldo traído de otro equipo.")

p("La importación permite subir una copia hecha en otro computador. El sistema valida el "
  "formato, la versión y que estén todas las tablas; si algo falta, rechaza el archivo con un "
  "mensaje claro en lugar de dejar la base a medias.", align="j")

nota("Cada respaldo lleva una huella SHA-256 de sus datos. Si alguien edita el archivo a mano, "
     "la restauración lo detecta y se niega a aplicarlo.", "Integridad")

# ======================================================== 14. AUDITORÍA =====
doc.add_heading("14. Auditoría", level=1)
figura("66_auditoria.png", "Bitácora de auditoría con el detalle de cada evento en texto legible.")

p("Cada inicio de sesión, creación, cambio, baja, revisión de alarma o respaldo queda "
  "registrado con fecha, usuario, acción, entidad y un detalle legible. La bitácora es de solo "
  "lectura: no se puede editar desde la aplicación.", align="j")

# ============================================ 15. DÓNDE ESTÁ LA INFORMACIÓN =
doc.add_heading("15. Dónde está guardada la información", level=1)
p("La base tiene doce tablas. Estas son las que importan para entender el sistema:", align="j")

tabla(["Tabla", "Qué guarda", "Clave para…"],
      [["inspecciones", "Cada medición: ángulo, estado, límites aplicados, operador y fechas",
        "la trazabilidad del producto"],
       ["recetas", "Tolerancias por producto (mínimo, máximo, espesor, material)",
        "saber contra qué se evaluó"],
       ["lotes / batches", "Agrupación física del material y su secuencia",
        "rastrear de dónde salió la pieza"],
       ["materiales", "Familias y tipos (acero, cobre, latón, aluminio…)",
        "el catálogo de materia prima"],
       ["alarmas", "Desvíos detectados, su estado y la solución aplicada",
        "la gestión de la calidad"],
       ["usuarios / roles", "Cuentas, contraseñas cifradas, rol y permisos",
        "quién puede hacer qué"],
       ["auditoria", "Bitácora de todo lo que ocurre en el sistema", "la evidencia"],
       ["configuracion", "Parámetros: intentos, bloqueo, inactividad, respaldos",
        "ajustar el comportamiento"],
       ["sesiones", "Tokens de refresh activos y revocados", "controlar el acceso"],
       ["solicitudes_clave", "Pedidos de restablecimiento de contraseña",
        "atender al usuario"]],
      anchos=[3.4, 7.6, 5.2], fuente=8.5)

doc.add_heading("Cómo consultarla", level=2)
p("En local, la base es un archivo SQLite en App-Funcional/data/aza.db y se puede abrir con "
  "cualquier visor. En la nube, PostgreSQL se consulta con pgweb en el puerto 8081 o por "
  "terminal con psql. Algunas consultas útiles:", align="j")

codigo("""-- Producción de la semana por operador
SELECT u.nombre, COUNT(*) AS total,
       SUM(CASE WHEN i.estado = 'aprobado' THEN 1 ELSE 0 END) AS aprobadas
FROM inspecciones i
JOIN usuarios u ON u.id = i.operador_id
WHERE i.fecha_hora >= date_trunc('week', now())
GROUP BY u.nombre
ORDER BY total DESC;""", "SQL 1 · producción por operador")

codigo("""-- Inspecciones fuera de tolerancia con su lote
SELECT i.id, i.fecha_hora, r.nombre AS receta, l.codigo AS lote,
       i.angulo, i.limite_min, i.limite_max
FROM inspecciones i
LEFT JOIN recetas r ON r.id = i.receta_id
LEFT JOIN lotes   l ON l.id = i.lote_id
WHERE i.estado = 'rechazado'
ORDER BY i.fecha_hora DESC
LIMIT 20;""", "SQL 2 · rechazos recientes")

# ================================================ 16. SEGURIDAD ============
doc.add_heading("16. Seguridad implementada", level=1)
p("La seguridad del prototipo se apoya en capas: cada una cubre un riesgo distinto y ninguna "
  "depende de otra para funcionar.", align="j")

tabla(["Capa", "Qué hace", "Riesgo que cubre"],
      [["Autenticación", "Usuario, correo o nombre + contraseña con hash PBKDF2",
        "suplantación de identidad"],
       ["Autorización", "Roles más permisos granulares, verificados en cada endpoint",
        "acceso a funciones ajenas"],
       ["Sesión", "JWT de quince minutos, refresh revocable, sesión única",
        "robo de token y sesiones olvidadas"],
       ["Bloqueo", "Intentos fallidos y tiempo de bloqueo configurables",
        "ataques de fuerza bruta"],
       ["Inactividad", "Cierre automático tras un tiempo sin actividad",
        "equipos desatendidos"],
       ["Auditoría", "Registro inmutable de cada acción sensible", "falta de evidencia"],
       ["Respaldos", "Copias con huella de integridad, manuales y automáticas",
        "pérdida de datos"],
       ["Sin credenciales en pantalla", "El login no recuerda usuario ni contraseña",
        "que otro use la sesión de un administrador"]],
      anchos=[3.4, 8.0, 4.8], fuente=8.5)

# ================================================ 17. DESPLIEGUE AWS =======
doc.add_heading("17. Despliegue en AWS", level=1)
p("El sistema se publicó en una instancia EC2 t3.micro con Ubuntu 24.04. La aplicación corre "
  "con Uvicorn, la base PostgreSQL 16 en Docker y las imágenes en un bucket de S3. El "
  "despliegue completo está automatizado en deploy/desplegar_aws.py.", align="j")

codigo("""# 1) credenciales del laboratorio (caducan cada pocas horas)
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_SESSION_TOKEN=...

# 2) crear la instancia y su grupo de seguridad
python deploy/desplegar_aws.py crear --si

# 3) consultar estado y dirección pública
python deploy/desplegar_aws.py estado""", "Pasos del despliegue")

tabla(["Puerto", "Servicio", "Acceso"],
      [["8000", "Aplicación (API + interfaz)", "Abierto a internet"],
       ["8081", "pgweb (visor de la base)", "Abierto a internet"],
       ["22", "SSH con la llave aza-llave.pem", "Restringido"]],
      anchos=[2.2, 8.0, 6.0], fuente=9)

nota("Las credenciales de AWS Academy caducan cada pocas horas y la instancia se detiene al "
     "terminar el laboratorio. Para volver a publicar, se repiten los pasos con credenciales "
     "nuevas.", "Ojo con el laboratorio")

# ============================================ ANEXO A · ROLES =============
salto()
doc.add_heading("Anexo A. Matriz de roles y permisos", level=1)
p("Los cuatro roles del sistema y lo que puede hacer cada uno. Un permiso granular puede "
  "ampliar esta matriz para un usuario concreto.", align="j")

tabla(["Acción", "Operador", "Supervisor", "Administrador", "Integrador"],
      [["Ver dashboard", "Sí", "Sí", "Sí", "Sí"],
       ["Consultar histórico", "Solo el turno", "Sí", "Sí", "Sí"],
       ["Disparar inspección", "Sí", "Sí", "Sí", "Sí"],
       ["Ver auditoría", "No", "Sí", "Sí", "Sí"],
       ["Crear recetas", "No", "No", "Sí", "No"],
       ["Revisar alarmas", "Sí", "Sí", "Sí", "No"],
       ["Estadísticas y fichas", "No", "Sí", "Sí", "No"],
       ["Informe de gestión", "No", "Sí", "Sí", "No"],
       ["Gestionar usuarios", "No", "No", "Sí", "No"],
       ["Gestionar respaldos", "No", "No", "Sí", "No"],
       ["Cambiar configuración", "No", "No", "Sí", "No"]],
      anchos=[5.0, 2.6, 2.6, 3.0, 2.6], fuente=9)

# ============================================ ANEXO B · PROBLEMAS =========
doc.add_heading("Anexo B. Solución de problemas", level=1)

tabla(["Síntoma", "Causa probable", "Qué hacer"],
      [["No abre la página", "El servidor no está corriendo",
        "Ejecutar INICIAR.bat y esperar el mensaje de escucha en el puerto 8000"],
       ["«Dirección en uso» al arrancar", "Otra instancia del servidor quedó abierta",
        "Cerrar la ventana anterior o finalizar el proceso python"],
       ["No me deja entrar", "Cuenta bloqueada por intentos fallidos",
        "Esperar el tiempo de bloqueo o pedir al administrador que la desbloquee"],
       ["Olvidé la contraseña", "—",
        "Usar «¿Olvidaste tu contraseña?» y esperar a que el administrador la restablezca"],
       ["La sesión se cerró sola", "Inactividad", "Volver a iniciar sesión"],
       ["No veo una sección del menú", "El rol o los permisos no la incluyen",
        "Pedir el permiso correspondiente al administrador"],
       ["El histórico no muestra nada", "Filtro de fecha en hoy y sin registros",
        "Ampliar el rango de fechas o limpiar los filtros"],
       ["La imagen del detalle no aparece", "La captura no se guardó",
        "Es normal en registros históricos de demostración"]],
      anchos=[4.6, 5.4, 6.2], fuente=8.5)

p("Manual elaborado por el equipo del proyecto · Diciembre de 2026",
  size=8.5, italic=True, align="c", color=GRIS_TEXTO, antes=18)

doc.save(SALIDA)
print("Manual generado:", SALIDA)
print("Figuras insertadas:", figuras[0])
