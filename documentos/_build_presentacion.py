# -*- coding: utf-8 -*-
"""Genera la presentación final del proyecto (PPTX) con el diseño de la app."""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(RAIZ, "App-Funcional", "evidencias")
IMG = os.path.join(RAIZ, "App-Funcional", "web", "img")
SALIDA = os.path.join(RAIZ, "documentos", "Presentacion_Final_AZA.pptx")

NEGRO = RGBColor(0x0A, 0x10, 0x0C)
SUP = RGBColor(0x11, 0x1A, 0x13)
LIMA = RGBColor(0xB6, 0xF2, 0x4A)
VERDE = RGBColor(0x57, 0xD6, 0x7C)
TEXTO = RGBColor(0xE9, 0xF2, 0xEC)
TENUE = RGBColor(0x8F, 0xA8, 0x99)
AMBAR = RGBColor(0xF0, 0xB4, 0x29)

ALTO = Cm(19.05)
ANCHO = Cm(33.87)

prs = Presentation()
prs.slide_width = ANCHO
prs.slide_height = ALTO
BLANCO = prs.slide_layouts[6]


def slide(fondo=NEGRO):
    s = prs.slides.add_slide(BLANCO)
    relleno = s.background.fill
    relleno.solid()
    relleno.fore_color.rgb = fondo
    return s


def caja(s, x, y, ancho, alto, texto="", size=18, color=TEXTO, bold=False,
         align=PP_ALIGN.LEFT, fuente="Segoe UI", space=6, interlineado=1.1):
    tb = s.shapes.add_textbox(Cm(x), Cm(y), Cm(ancho), Cm(alto))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    par = tf.paragraphs[0]
    par.alignment = align
    run = par.add_run()
    run.text = texto
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = fuente
    par.space_after = Pt(space)
    par.line_spacing = interlineado
    return tb


def parrafos(s, x, y, ancho, alto, items, size=17, color=TEXTO, vineta="·  "):
    tb = s.shapes.add_textbox(Cm(x), Cm(y), Cm(ancho), Cm(alto))
    tf = tb.text_frame
    tf.word_wrap = True
    primero = True
    for it in items:
        par = tf.paragraphs[0] if primero else tf.add_paragraph()
        primero = False
        if isinstance(it, tuple):
            r1 = par.add_run()
            r1.text = vineta + it[0] + " "
            r1.font.bold = True
            r1.font.size = Pt(size)
            r1.font.color.rgb = LIMA
            r1.font.name = "Segoe UI"
            r2 = par.add_run()
            r2.text = it[1]
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
            r2.font.name = "Segoe UI"
        else:
            r = par.add_run()
            r.text = vineta + it
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.name = "Segoe UI"
        par.space_after = Pt(8)
    return tb


def imagen(s, archivo, x, y, ancho=None, alto=None):
    ruta = os.path.join(EVID, archivo)
    if not os.path.exists(ruta):
        return None
    if ancho:
        return s.shapes.add_picture(ruta, Cm(x), Cm(y), width=Cm(ancho))
    return s.shapes.add_picture(ruta, Cm(x), Cm(y), height=Cm(alto))


def barra(s, x, y, ancho, color=LIMA, alto=0.18):
    from pptx.enum.shapes import MSO_SHAPE
    forma = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(ancho), Cm(alto))
    forma.fill.solid()
    forma.fill.fore_color.rgb = color
    forma.line.fill.background()
    return forma


def cabecera(s, titulo, subtitulo=""):
    barra(s, 1.8, 1.5, 1.1)
    caja(s, 1.8, 1.8, 28, 1.6, titulo, size=32, bold=True)
    if subtitulo:
        caja(s, 1.8, 3.5, 29, 1.2, subtitulo, size=15, color=TENUE)
    barra(s, 1.8, 4.9, 30.2, color=SUP, alto=0.05)


def pie(s, numero):
    caja(s, 1.8, 17.9, 20, 0.8, "AZA Analyzer · Aceros AZA · Robotic Systems Chile",
         size=9, color=TENUE)
    caja(s, 30.5, 17.9, 2, 0.8, str(numero), size=9, color=TENUE, align=PP_ALIGN.RIGHT)


# ============================================================ 1 · PORTADA ==
s = slide()
if os.path.exists(os.path.join(IMG, "aza.png")):
    s.shapes.add_picture(os.path.join(IMG, "aza.png"), Cm(1.8), Cm(1.6), height=Cm(2.2))
caja(s, 1.8, 5.2, 26, 2.4, "Monitoreo y trazabilidad\ndel trefilado en tiempo real",
     size=42, bold=True)
barra(s, 1.8, 10.2, 2.4, alto=0.22)
caja(s, 1.8, 10.8, 26, 1.4, "AZA Analyzer · Prototipo funcional", size=20, color=LIMA)
caja(s, 1.8, 12.4, 29, 1.2,
     "Leonardo Daza · José Sarabia · Daniel Paredes", size=14, color=TENUE)
caja(s, 1.8, 13.2, 29, 1.2, "Proyecto Integrado · INACAP Santiago Centro · 2026",
     size=12, color=TENUE)
caja(s, 1.8, 15.6, 29, 1.0,
     "Aceros AZA · Robotic Systems Chile · Docente: Armin Vladimir Brun Rüth",
     size=11, color=TENUE)

# ========================================================= 2 · PROBLEMA ====
s = slide()
cabecera(s, "El problema", "Lo que hoy no se puede responder con certeza")
parrafos(s, 1.8, 5.4, 14.4, 9, [
    ("Medición manual.", "El ángulo de salida se mide con plantilla y ojo experto, pieza por pieza."),
    ("Sin trazabilidad.", "No queda registro de qué operador midió, con qué tolerancia ni en qué lote."),
    ("Decisiones tardías.", "El ajuste de velocidad llega cuando el material ya salió fuera de rango."),
    ("Pérdida invisible.", "No hay forma de cuantificar cuántos metros se perdieron por turno."),
], size=16)
imagen(s, "42_dashboard_oscuro.png", 17, 5.2, ancho=15)
caja(s, 17, 13.4, 15, 1.2,
     "La planta mide, pero no registra. Lo que no se registra no se puede mejorar.",
     size=13, color=AMBAR)
pie(s, 2)

# ==================================================== 3 · PROPUESTA VALOR ==
s = slide()
cabecera(s, "La propuesta de valor", "Una sola medición no sirve: el control es continuo")
parrafos(s, 1.8, 5.4, 30, 11, [
    ("Medir automáticamente.", "Una ráfaga de 16 imágenes y visión artificial devuelve el ángulo en ~2 segundos."),
    ("Trazar cada pieza.", "Cada medición queda atada a receta, lote, batch, material y operador."),
    ("Acompañar el proceso.", "La corrida en vivo mide mientras el material pasa y avisa cuánto ajustar la velocidad."),
    ("Convertirlo en decisiones.", "Alarmas, estadísticas por operador e informe de gestión semanal."),
    ("Sostenerlo en el tiempo.", "Respaldos verificables, auditoría y un plan de mantención definido."),
], size=17)
pie(s, 3)

# ===================================================== 4 · CÓMO FUNCIONA ==
s = slide()
cabecera(s, "Cómo funciona", "Cuatro capas que se pueden escalar por separado")
filas = [
    ("Interfaz", "HTML, CSS y JS sin framework", "Se usa desde el navegador, sin instalar nada"),
    ("API", "FastAPI + validación", "Reglas de negocio, permisos y auditoría"),
    ("Datos", "SQLite o PostgreSQL 16", "La misma base, local o en la nube"),
    ("Visión", "Pipeline APP-AZA (OpenCV)", "Mide el ángulo sobre la ráfaga de imágenes"),
]
for i, (a, b, c) in enumerate(filas):
    y = 5.6 + i * 2.9
    barra(s, 1.8, y + 0.2, 0.9, color=LIMA if i % 2 == 0 else VERDE, alto=1.4)
    caja(s, 3.1, y, 6, 1.2, a, size=19, bold=True, color=LIMA)
    caja(s, 9.2, y, 9.5, 1.2, b, size=15, color=TEXTO)
    caja(s, 19, y, 13, 1.2, c, size=14, color=TENUE)
pie(s, 4)

# ======================================================== 5 · SEGURIDAD ==
s = slide()
cabecera(s, "Seguridad en ocho capas", "Cada control cubre un riesgo distinto")
parrafos(s, 1.8, 5.4, 15, 11, [
    ("Contraseñas.", "PBKDF2-SHA256 con 200 000 iteraciones y sal única."),
    ("Acceso.", "Usuario, correo o nombre; bloqueo configurable por intentos."),
    ("Sesión.", "JWT de 15 minutos, sesión única y cierre por inactividad."),
    ("Permisos.", "Cuatro roles más permisos puntuales por usuario."),
], size=15)
parrafos(s, 17.5, 5.4, 15, 11, [
    ("Auditoría.", "Cada acción sensible queda registrada y es de solo lectura."),
    ("Respaldos.", "Copias con huella SHA-256, manuales y automáticas."),
    ("Red.", "Base no expuesta, solo la aplicación publicada."),
    ("Sin credenciales en pantalla.", "El login no recuerda usuario ni contraseña."),
], size=15)
pie(s, 5)

# ============================================================ 6 · DEMO ====
s = slide()
cabecera(s, "La aplicación", "Dashboard del turno: indicadores, última medición y tendencia")
imagen(s, "55_dashboard_ancho.png", 1.8, 5.3, ancho=30.2)
pie(s, 6)

# ==================================================== 7 · TRAZABILIDAD ====
s = slide()
cabecera(s, "Trazabilidad completa", "Del lote al operador, con la tolerancia aplicada")
imagen(s, "56_historico_centrado.png", 1.8, 5.3, ancho=18.6)
parrafos(s, 21.2, 5.6, 11, 10, [
    "Filtros por fecha, receta, lote, estado, operador y origen",
    "Exportación CSV con 17 columnas separadas",
    "Cada registro conserva la tolerancia con la que fue evaluado",
    "El detalle muestra la imagen y la trazabilidad técnica",
], size=13)
pie(s, 7)

# ====================================================== 8 · EN VIVO =======
s = slide()
cabecera(s, "Trefilado en vivo", "El corazón del proyecto: medir mientras el material pasa")
imagen(s, "76_en_vivo_corregido.png", 1.8, 5.2, ancho=19.4)
parrafos(s, 22, 5.4, 10.4, 11, [
    ("Capturas cada 2, 3 o 5 s", "cada una es una medición real"),
    ("Consejo cuantificado", "«bajá la velocidad unos 4 m/min»"),
    ("Ajuste inmediato", "el cambio tarda segundos, como en la planta"),
    ("Imagen por captura", "se guarda en S3 con la inspección"),
], size=12.5)
pie(s, 8)

# ==================================================== 9 · EXCEL ===========
s = slide()
cabecera(s, "Importación desde Excel", "Sumar mediciones externas sin perder validación")
imagen(s, "71_importar_vista_previa.png", 1.8, 5.2, ancho=19.4)
parrafos(s, 22, 5.4, 10.4, 11, [
    "Plantilla con instrucciones",
    "Vista previa fila por fila con los errores explicados",
    "Información adicional: nota, receta, lote y operador por defecto",
    "Los lotes faltantes se crean solos",
], size=13)
pie(s, 9)

# ================================================== 10 · CALIDAD ==========
s = slide()
cabecera(s, "Gestión de la calidad", "Alarmas que se revisan y se cierran con evidencia")
imagen(s, "45_alarmas.png", 1.8, 5.2, ancho=19.4)
parrafos(s, 22, 5.4, 10.4, 11, [
    ("Tres estados", "pendiente · en revisión · solucionada"),
    ("Solución obligatoria", "no se cierra sin dejar constancia de qué se hizo"),
    ("Origen automático", "cada rechazo genera su alarma"),
    ("Trazable", "queda en la auditoría con fecha y responsable"),
], size=13)
pie(s, 10)

# ============================================== 11 · ESTADÍSTICAS =========
s = slide()
cabecera(s, "Personas, no solo máquinas", "Comparación objetiva del desempeño del equipo")
imagen(s, "50_comparador_pares.png", 1.8, 5.2, ancho=19.4)
parrafos(s, 22, 5.4, 10.4, 11, [
    "Rendimiento por operador con semáforo",
    "Comparador por pares con veredicto",
    "Recetas trabajadas y exclusivas",
    "Ficha individual con evolución y ranking",
], size=13)
pie(s, 11)

# ================================================== 12 · INFORME =========
s = slide()
cabecera(s, "Informe de gestión", "Semanal o mensual, con variación frente al período anterior")
imagen(s, "53_informe_periodos.png", 1.8, 5.2, ancho=30.2)
pie(s, 12)

# ================================================== 13 · RESPALDOS =======
s = slide()
cabecera(s, "Continuidad", "Respaldos con huella de integridad y restauración verificable")
parrafos(s, 1.8, 5.4, 30, 10, [
    ("Automático cada 24 h", "se conservan las últimas diez copias"),
    ("Manual cuando se necesite", "antes de cualquier cambio riesgoso"),
    ("Huella SHA-256", "si el archivo se altera, la restauración se rechaza"),
    ("Comparación entre copias", "qué tablas crecieron o disminuyeron"),
    ("Importación desde otro equipo", "validando formato, versión y tablas"),
    ("Todo auditado", "cada respaldo, restauración o importación queda registrada"),
], size=16)
pie(s, 13)

# ==================================================== 14 · RESULTADOS =====
s = slide()
cabecera(s, "Resultados medidos", "Números de la versión entregada")
datos = [
    ("64", "pruebas automáticas\nen verde"),
    ("2 s", "por medición con\nvisión artificial"),
    ("8,6 ms", "p95 del dashboard\nen local"),
    ("0 %", "de errores en la\nprueba de carga"),
]
for i, (valor, etiqueta) in enumerate(datos):
    x = 1.8 + i * 7.7
    caja(s, x, 5.8, 7, 2.4, valor, size=40, bold=True, color=LIMA)
    caja(s, x, 8.2, 7, 1.6, etiqueta, size=12, color=TENUE)
parrafos(s, 1.8, 11, 30, 6, [
    "Concurencia probada con 1, 5, 10 y 20 clientes simultáneos",
    "PostgreSQL en Docker y capturas en S3 sobre una instancia EC2",
    "118 inspecciones de demostración y 6 recetas configuradas",
    "36 imágenes de evidencia del sistema en funcionamiento",
], size=13)
pie(s, 14)

# ================================================== 15 · MANTENCIÓN ======
s = slide()
cabecera(s, "Plan de mantención", "Cómo se sostiene la solución después de la entrega")
parrafos(s, 1.8, 5.4, 15, 11, [
    ("Diario", "estado del servicio y respaldos"),
    ("Semanal", "alarmas, disco y purga de capturas"),
    ("Mensual", "restauración de prueba y revisión de auditoría"),
], size=15)
parrafos(s, 17.5, 5.4, 15, 11, [
    ("Trimestral", "dependencias, parches y rendimiento de consultas"),
    ("Semestral", "prueba de carga y escalabilidad"),
    ("Anual", "revisión completa de arquitectura y plan"),
], size=15)
caja(s, 1.8, 13.4, 30, 1.4,
     "Un cambio por trimestre, con esfuerzo estimado de 15 horas al mes en total.",
     size=14, color=LIMA, bold=True)
pie(s, 15)

# ====================================================== 16 · CIERRE =======
s = slide()
caja(s, 1.8, 4.4, 30, 2.2, "Lo que cambia para AZA", size=34, bold=True, color=LIMA)
parrafos(s, 1.8, 7.4, 30, 8, [
    "Cada pieza trefilada queda medida, registrada y atribuida",
    "El ajuste de velocidad se decide con datos, no con intuición",
    "La pérdida de material se puede cuantificar y reducir",
    "Y todo eso se sostiene con un plan de mantención claro",
], size=18)
barra(s, 1.8, 14.6, 3, color=VERDE, alto=0.2)
caja(s, 1.8, 15.2, 30, 1.2, "Gracias.", size=26, bold=True)
pie(s, 16)

prs.save(SALIDA)
print("Presentación generada:", SALIDA)
print("Diapositivas:", len(prs.slides.__iter__.__self__._sldIdLst))
