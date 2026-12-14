# -*- coding: utf-8 -*-
"""Guion de defensa: recorrido de la demo y respuestas a preguntas probables."""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(RAIZ, "App-Funcional", "web", "img")
SALIDA = os.path.join(RAIZ, "documentos", "Guion_de_Defensa_AZA.docx")

VERDE = RGBColor(0x15, 0x4A, 0x1C)
VERDE_CLARO = "E3EFE5"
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
normal.paragraph_format.line_spacing = 1.1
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


def p(texto="", size=None, bold=False, italic=False, align=None, antes=None,
      despues=None, color=None):
    par = doc.add_paragraph()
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


def nota(texto, titulo="Consejo"):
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
run = pie.add_run("Guion de defensa · AZA Analyzer · Aceros AZA ")
run.font.size = Pt(8)
run.font.color.rgb = RGBColor(0x78, 0x90, 0x9C)
campo = OxmlElement("w:fldSimple")
campo.set(qn("w:instr"), "PAGE")
pie._p.append(campo)

# ================================================================ PORTADA ==
p("PROYECTO INTEGRADO · INACAP SANTIAGO CENTRO", size=9, bold=True, color=GRIS_TEXTO,
  antes=36, despues=2)
logo = os.path.join(IMG, "aza_portada.png")
if os.path.exists(logo):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(8)
    par.add_run().add_picture(logo, height=Cm(2.2))
p("Guion de defensa", size=27, bold=True, color=VERDE, despues=2, antes=6)
p("Recorrido de la demostración y respuestas a preguntas", size=13,
  color=RGBColor(0x33, 0x4A, 0x3A), despues=18)

nota("Tres cosas para tener siempre presentes: la solución mide mientras el material pasa, cada "
     "medición queda trazada, y todo se mantiene con un plan. Si una respuesta se aleja de esas "
     "tres ideas, conviene volver a ellas.", "Las tres ideas que sostienen la defensa")

tabla(["Dato", "Detalle"],
      [["Duración sugerida", "15 minutos de demo + 10 de preguntas"],
       ["Orden", "Problema → propuesta → demo → resultados → mantención"],
       ["Reparto", "Leonardo (problema y valor) · José (datos y visión) · Daniel (interfaz y demo)"],
       ["Riesgo principal", "que la demo falle: siempre tener el respaldo local listo"]],
      anchos=[3.6, 12.6], fuente=9.2)
salto()

# ============================================================== 1. GUION ===
doc.add_heading("1. Guion de la demostración", level=1)
p("Cada bloque indica qué se dice, qué se muestra y cuánto dura. La demo va sobre la aplicación "
  "local, que no depende de internet.", align="j")

tabla(["Min", "Qué se dice", "Qué se muestra"],
      [["0–2", "«En la planta se mide el ángulo de salida, pero esa medición no queda registrada. "
               "Sin registro no hay trazabilidad y sin trazabilidad no se puede mejorar.»",
        "Diapositiva del problema"],
       ["2–4", "«Nuestra propuesta no es una foto: es medir mientras el material pasa, registrar "
               "cada pieza y decidir con datos.»",
        "Diapositivas de propuesta y arquitectura"],
       ["4–6", "«Ingresamos con una cuenta y vemos el turno: cuántas piezas, cuántas aprobadas y "
               "la última medición con su tolerancia.»",
        "Login → Dashboard"],
       ["6–9", "«Acá está el corazón: una corrida en vivo. Arranco a 22 m/min a propósito… el "
               "sistema avisa que me pasé 17 grados y cuánto bajar. Bajo a 11,5 y vuelve al rango.»",
        "En vivo: arrancar, esperar 2 capturas, corregir, mostrar la imagen del diagnóstico"],
       ["9–11", "«Todo lo que vimos queda en el histórico: filtro por origen y veo solo las "
                "capturas de la corrida. Exporto el CSV y queda la evidencia.»",
        "Histórico con filtro Origen = En vivo"],
       ["11–13", "«Un rechazo genera una alarma. Se revisa, se marca y para cerrarla hay que "
                "escribir qué se hizo: no se puede cerrar en falso.»",
        "Alarmas → revisar una"],
       ["13–15", "«Y para gestionar: comparo dos operadores, abro la ficha de uno y saco el "
                "informe semanal con la variación contra el período anterior.»",
        "Estadísticas → comparador → informe"],
       ["15–16", "«Todo esto se sostiene: respaldos con huella, auditoría y un plan de "
                "mantención con roles y frecuencias.»",
        "Diapositiva de mantención y cierre"]],
      anchos=[1.6, 8.6, 6.4], fuente=8.4)

nota("Antes de empezar: servidor local arriba, sesión cerrada, pestaña del navegador en el login "
     "y una planilla de Excel lista en el escritorio. Si algo falla, se sigue con las capturas "
     "del informe sin detener la presentación.", "Checklist previo")

# ========================================================== 2. PREGUNTAS ===
salto()
doc.add_heading("2. Preguntas probables y respuestas", level=1)
p("Están agrupadas por tema. La respuesta corta es la que se dice; el detalle queda para si "
  "insisten.", align="j")

doc.add_heading("Sobre el problema y el valor", level=2)
tabla(["Pregunta", "Respuesta"],
      [["¿Por qué no sirve una sola captura?",
        "Porque el material pasa durante minutos y las condiciones cambian. Una foto dice cómo "
        "está la pieza en ese instante; la corrida en vivo muestra la tendencia y permite "
        "corregir antes de perder más material."],
       ["¿Qué gana AZA concretamente?",
        "Trazabilidad completa por lote y operador, y la posibilidad de cuantificar metros "
        "perdidos por turno. Con eso se ajusta la velocidad con datos y se reduce el descarte."],
       ["¿Esto reemplaza al operador?",
        "No. Le da información antes: la decisión de subir o bajar la velocidad sigue siendo "
        "suya, pero ahora con el dato a la vista."],
       ["¿Cuánto tarda en implementarse en planta?",
        "El prototipo ya mide con el pipeline real. Pasar a producción implica conectar la "
        "cámara de planta, definir tolerancias por producto y capacitar al turno."]],
      anchos=[5.4, 11.2], fuente=8.4)

doc.add_heading("Sobre la técnica", level=2)
tabla(["Pregunta", "Respuesta"],
      [["¿Cómo se mide el ángulo?",
        "El pipeline genera una ráfaga de 16 imágenes, detecta el círculo y el borde de salida "
        "del arco, y calcula el ángulo en grados. La aplicación solo consume ese resultado."],
       ["¿Qué pasa si la imagen no permite medir?",
        "El sistema reintenta con un pequeño ajuste de posición. Si aun así no hay señal, la "
        "medición queda marcada como sin receta y no se inventa un valor."],
       ["¿Por qué SQLite y PostgreSQL?",
        "SQLite para la demo local (un archivo, cero configuración) y PostgreSQL para la nube "
        "(concurrencia y respaldo en caliente). El código es el mismo: cambia una variable."],
       ["¿Cómo escala?",
        "Las capas están separadas. Al crecer se sube la instancia, se agrega una réplica de "
        "lectura y se particiona la tabla de inspecciones por año. Está en el plan de mantención."],
       ["¿Por qué no usaron un framework de frontend?",
        "El equipo es de tres personas y la interfaz es acotada. Sin build se despliega más "
        "simple y se depura en el navegador. Si crece, se migra sin tocar la API."]],
      anchos=[5.4, 11.2], fuente=8.4)

doc.add_heading("Sobre seguridad y datos", level=2)
tabla(["Pregunta", "Respuesta"],
      [["¿Cómo se guardan las contraseñas?",
        "Con PBKDF2-HMAC-SHA256, 200 000 iteraciones y sal única por usuario. Nunca se guarda "
        "la contraseña en claro."],
       ["¿Quién puede ver qué?",
        "Cuatro roles y permisos puntuales por usuario. El menú se arma según el rol, pero el "
        "servidor valida en cada llamada: aunque alguien fuerce la pantalla, la API lo rechaza."],
       ["¿Y si alguien deja la sesión abierta?",
        "Se cierra sola por inactividad y, al iniciar sesión de nuevo, se revocan las sesiones "
        "anteriores del mismo usuario."],
       ["¿Se puede perder información?",
        "Hay respaldos automáticos cada 24 horas con huella de integridad, y una restauración "
        "con doble confirmación que se prueba una vez al mes."],
       ["¿Las imágenes se guardan en la base?",
        "No. La base guarda la clave del objeto y la imagen vive en S3 o en disco. Así la base "
        "no se infla y las imágenes se pueden archivar por antigüedad."]],
      anchos=[5.4, 11.2], fuente=8.4)

doc.add_heading("Sobre el proceso y el equipo", level=2)
tabla(["Pregunta", "Respuesta"],
      [["¿Cómo se organizaron?",
        "Con Scrum: sprints cortos, tablero con historias de usuario y revisiones al final de "
        "cada uno. Todo el código está en GitHub con historial de cambios."],
       ["¿Cómo prueban?",
        "64 pruebas automáticas sobre la API y las reglas de negocio, más verificación manual de "
        "cada pantalla con capturas. Antes de cada entrega la suite tiene que estar en verde."],
       ["¿Qué fue lo más difícil?",
        "El control en vivo: pasar de una foto a un ciclo continuo con inercia, deriva del "
        "material y consejo de ajuste. Fue lo que más iteraciones necesitó."],
       ["¿Qué falta para producción?",
        "Conectar la cámara real, definir las tolerancias definitivas con AZA, sumar monitoreo "
        "con alertas y capacitar a los turnos. Está previsto en el plan de mantención."],
       ["¿Qué harían distinto?",
        "Medir el tiempo del pipeline desde el principio: parecía menor y condicionó el diseño "
        "de la corrida en vivo."]],
      anchos=[5.4, 11.2], fuente=8.4)

# ========================================================= 3. CIERRE ======
salto()
doc.add_heading("3. Frases para abrir y cerrar", level=1)

doc.add_heading("Apertura (30 segundos)", level=2)
p("«En Aceros AZA cada pieza que sale del trefilado se mide, pero esa medición se pierde: no "
  "queda atada al lote, ni al operador, ni a la tolerancia con la que se evaluó. Desarrollamos "
  "AZA Analyzer para que cada medición quede registrada, y para que el ajuste de velocidad se "
  "decida mientras el material pasa, no después.»", align="j")

doc.add_heading("Cierre (30 segundos)", level=2)
p("«Lo que construimos no es solo un medidor: es un sistema que mide, registra, alerta y "
  "permite comparar. Y viene con lo que casi nunca se entrega: manual de uso, plan de "
  "mantención y respaldos verificables. Está listo para que AZA lo pruebe en un turno real.»",
  align="j")

doc.add_heading("Si el tiempo se acorta", level=2)
vinetas([
    ("Versión de 5 minutos. ", "Problema → corrida en vivo (mostrar el aviso y la corrección) → "
     "histórico con la evidencia → cierre."),
    ("Lo que nunca se omite. ", "El consejo cuantificado de la corrida y el histórico con la "
     "captura guardada: son la prueba de que el ciclo completo funciona."),
])

doc.add_heading("Checklist final", level=2)
tabla(["#", "Verificación", "Hecho"],
      [["1", "Servidor local arriba y probado 10 minutos antes", "☐"],
       ["2", "Sesión cerrada en el navegador; pestaña en el login", "☐"],
       ["3", "Planilla de Excel de ejemplo en el escritorio", "☐"],
       ["4", "Una corrida de prueba hecha para confirmar que guarda", "☐"],
       ["5", "Presentación abierta en modo presentador", "☐"],
       ["6", "Plan de mantención y manual impresos o a mano", "☐"],
       ["7", "Capturas de respaldo en una carpeta (por si falla la red)", "☐"]],
      anchos=[0.9, 12.5, 1.8], fuente=9)

p("Guion elaborado por el equipo del proyecto · Diciembre de 2026", size=8.5, italic=True,
  align="c", color=GRIS_TEXTO, antes=16)

doc.save(SALIDA)
print("Guion generado:", SALIDA)
