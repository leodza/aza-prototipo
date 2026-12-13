# -*- coding: utf-8 -*-
"""Importación de inspecciones desde un archivo Excel.

El archivo se analiza primero (vista previa con validación fila por fila) y
recién después se confirma la carga. Nunca se escribe nada a medias: si una
fila tiene un error, se informa y se puede corregir el archivo.
"""
from __future__ import annotations

import io
import unicodedata
from datetime import datetime, timezone

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import select

from . import db

# Columnas que entiende el importador: (clave interna, encabezado, obligatoria)
COLUMNAS = [
    ("fecha", "Fecha y hora", False),
    ("receta", "Receta", True),
    ("lote", "Lote", False),
    ("batch", "Batch", False),
    ("operador", "Operador", False),
    ("angulo", "Angulo", True),
    ("material", "Material", False),
    ("observacion", "Observacion", False),
]

MAX_FILAS = 5000
FORMATOS_FECHA = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M",
                  "%d/%m/%Y %H:%M", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y")


def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn")


def _clave(texto) -> str:
    """Normaliza un encabezado: minúsculas, sin acentos ni espacios."""
    if texto is None:
        return ""
    base = _sin_acentos(str(texto)).strip().lower()
    return base.replace(" ", "").replace("_", "").replace("-", "")


def _a_utc_naive(fecha: datetime) -> datetime:
    """La base guarda horas UTC sin zona; el Excel trae hora local."""
    if fecha.tzinfo is None:
        fecha = fecha.astimezone()
    return fecha.astimezone(timezone.utc).replace(tzinfo=None)


def _fecha(valor) -> datetime | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor
    texto = str(valor).strip()
    for formato in FORMATOS_FECHA:
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    return None


def _numero(valor) -> float | None:
    if valor is None or valor == "":
        return None
    try:
        return float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- #
# plantilla
# --------------------------------------------------------------------------- #
def plantilla() -> bytes:
    """Devuelve un Excel de ejemplo con las columnas esperadas."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Inspecciones"

    verde = PatternFill("solid", fgColor="154A1C")
    for i, (_, titulo, obligatoria) in enumerate(COLUMNAS, start=1):
        celda = hoja.cell(row=1, column=i, value=titulo + (" *" if obligatoria else ""))
        celda.font = Font(bold=True, color="FFFFFF", size=11)
        celda.fill = verde
        celda.alignment = Alignment(horizontal="center")
        hoja.column_dimensions[get_column_letter(i)].width = max(14, len(titulo) + 6)

    ejemplos = [
        ["2026-12-13 08:15", "A-36", "L-2026-0410", 1, "jmontero", 78.5, "Acero SAE 1010", "Turno mañana"],
        ["2026-12-13 08:40", "A-36", "L-2026-0410", 1, "jmontero", 45.0, "Acero SAE 1010", "Ajuste de velocidad"],
        ["2026-12-13 09:05", "Roll 50", "L-2026-0412", 2, "ldaza", 98.2, "Acero Inoxidable 304", ""],
    ]
    for fila, datos in enumerate(ejemplos, start=2):
        for col, valor in enumerate(datos, start=1):
            hoja.cell(row=fila, column=col, value=valor)

    hoja.freeze_panes = "A2"

    guia = libro.create_sheet("Instrucciones")
    guia.column_dimensions["A"].width = 24
    guia.column_dimensions["B"].width = 88
    guia["A1"] = "Cómo completar la planilla"
    guia["A1"].font = Font(bold=True, size=13, color="154A1C")
    filas = [
        ("Receta *", "Nombre exacto de la receta ya creada en el sistema (por ejemplo A-36). "
                     "Si no existe, la fila se rechaza."),
        ("Angulo *", "Ángulo medido en grados, entre 0 y 180. Usá punto o coma decimal."),
        ("Fecha y hora", "Formato AAAA-MM-DD HH:MM. Si se deja vacío se usa la fecha del sistema."),
        ("Lote", "Código del lote. Si no existe, se crea automáticamente."),
        ("Batch", "Número de batch dentro del lote. Si no existe, se crea."),
        ("Operador", "Usuario o nombre completo. Si se deja vacío, queda el usuario que importa."),
        ("Material", "Opcional. Si falta, se toma el material de la receta."),
        ("Observacion", "Opcional. Queda guardada en la bitácora junto a la importación."),
        ("", ""),
        ("Máximo", f"{MAX_FILAS} filas por archivo."),
        ("Estados", "El estado (aprobada / rechazada) lo calcula el sistema comparando el ángulo "
                    "con la tolerancia de la receta. No se carga desde el Excel."),
        ("Importante", "Los datos se validan en la vista previa: nada se guarda hasta que "
                       "confirmes la importación."),
    ]
    for i, (a, b) in enumerate(filas, start=3):
        guia.cell(row=i, column=1, value=a).font = Font(bold=True, size=10)
        celda = guia.cell(row=i, column=2, value=b)
        celda.alignment = Alignment(wrap_text=True, vertical="top")

    buffer = io.BytesIO()
    libro.save(buffer)
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# análisis
# --------------------------------------------------------------------------- #
def analizar(contenido: bytes, defectos: dict | None = None) -> dict:
    """Lee el Excel y valida cada fila. No escribe en la base."""
    defectos = defectos or {}
    try:
        libro = load_workbook(io.BytesIO(contenido), data_only=True, read_only=True)
    except Exception as exc:                     # noqa: BLE001
        raise ValueError("No se pudo leer el archivo. ¿Es un Excel (.xlsx)?") from exc

    hoja = libro.active
    filas_crudas = list(hoja.iter_rows(values_only=True))
    if not filas_crudas:
        raise ValueError("La planilla está vacía")

    encabezado = filas_crudas[0]
    mapa = {}
    for indice, titulo in enumerate(encabezado):
        clave = _clave(titulo)
        for interna, titulo_esperado, _ in COLUMNAS:
            if clave and (clave == _clave(titulo_esperado)
                          or clave.startswith(_clave(titulo_esperado))):
                mapa.setdefault(interna, indice)
                break

    faltan = [t for i, t, oblig in COLUMNAS if oblig and i not in mapa]
    if faltan:
        raise ValueError("Faltan columnas obligatorias: " + ", ".join(faltan))

    with db.SesionLocal() as s:
        recetas = {_clave(r.nombre): r for r in s.scalars(select(db.Receta)).all()}
        lotes = {_clave(l.codigo): l for l in s.scalars(select(db.Lote)).all()}
        usuarios = {}
        for u in s.scalars(select(db.Usuario)).all():
            usuarios[_clave(u.username)] = u
            usuarios.setdefault(_clave(u.nombre), u)

        receta_def = defectos.get("receta") or ""
        lote_def = defectos.get("lote") or ""
        operador_def = defectos.get("operador") or ""

        resultados = []
        for numero, fila in enumerate(filas_crudas[1:], start=2):
            if fila is None or all(v is None or str(v).strip() == "" for v in fila):
                continue

            def valor(clave):
                indice = mapa.get(clave)
                if indice is None or indice >= len(fila):
                    return None
                return fila[indice]

            problemas = []
            fecha = _fecha(valor("fecha")) or datetime.now()
            angulo = _numero(valor("angulo"))

            nombre_receta = str(valor("receta") or "").strip() or receta_def
            receta = recetas.get(_clave(nombre_receta)) if nombre_receta else None
            if not nombre_receta:
                problemas.append("falta la receta")
            elif not receta:
                problemas.append(f"la receta «{nombre_receta}» no existe")

            if angulo is None:
                problemas.append("falta el ángulo")
            elif not 0 <= angulo <= 180:
                problemas.append("el ángulo debe estar entre 0 y 180")

            codigo_lote = str(valor("lote") or "").strip() or lote_def
            if not receta and codigo_lote in lotes:
                receta = recetas.get(_clave(lotes[codigo_lote].receta.nombre)) if lotes[codigo_lote].receta else None
            operador_texto = str(valor("operador") or "").strip() or operador_def
            operador = usuarios.get(_clave(operador_texto)) if operador_texto else None
            if operador_texto and not operador:
                problemas.append(f"el operador «{operador_texto}» no existe")

            estado = None
            if receta and angulo is not None:
                minimo, maximo = float(receta.min_tol), float(receta.max_tol)
                estado = "aprobado" if minimo <= angulo <= maximo else "rechazado"

            resultados.append({
                "fila": numero,
                "fecha": fecha.strftime("%Y-%m-%d %H:%M"),
                "receta": receta.nombre if receta else (nombre_receta or "—"),
                "lote": codigo_lote or "—",
                "batch": valor("batch"),
                "operador": operador.nombre if operador else (operador_texto or "—"),
                "angulo": angulo,
                "material": str(valor("material") or "").strip() or (receta.materialidad if receta else ""),
                "observacion": str(valor("observacion") or "").strip(),
                "estado": estado,
                "vale": not problemas,
                "problemas": problemas,
                "_fecha_obj": fecha,
                "_receta_id": receta.id if receta else None,
                "_min": float(receta.min_tol) if receta else None,
                "_max": float(receta.max_tol) if receta else None,
                "_lote": codigo_lote,
                "_batch": valor("batch"),
                "_operador_id": operador.id if operador else None,
            })

            if len(resultados) >= MAX_FILAS:
                break

    validas = [r for r in resultados if r["vale"]]
    return {
        "total": len(resultados),
        "validas": len(validas),
        "con_error": len(resultados) - len(validas),
        "filas": resultados,
        "columnas_detectadas": [c[1] for c in COLUMNAS if c[0] in mapa],
    }


# --------------------------------------------------------------------------- #
# carga
# --------------------------------------------------------------------------- #
def importar(analisis: dict, usuario_id: int, nota: str = "") -> dict:
    """Inserta las filas válidas del análisis en la base."""
    filas = [f for f in analisis.get("filas", []) if f.get("vale")]
    if not filas:
        return {"creadas": 0, "omitidas": analisis.get("total", 0), "lotes_creados": 0}

    creadas = 0
    lotes_creados = 0
    observaciones = []
    with db.SesionLocal() as s:
        for fila in filas:
            receta = s.get(db.Receta, fila["_receta_id"])
            if not receta:
                continue

            lote_id = None
            batch_id = None
            codigo = (fila.get("_lote") or "").strip()
            if codigo:
                lote = s.scalar(select(db.Lote).where(db.Lote.codigo == codigo))
                if not lote:
                    lote = db.Lote(codigo=codigo, receta_id=receta.id)
                    s.add(lote)
                    s.flush()
                    lotes_creados += 1
                lote_id = lote.id
                numero = fila.get("_batch")
                if numero not in (None, ""):
                    try:
                        numero = int(float(str(numero)))
                    except ValueError:
                        numero = None
                    if numero is not None:
                        batch = s.scalar(select(db.Batch).where(
                            db.Batch.lote_id == lote.id, db.Batch.numero == numero))
                        if not batch:
                            batch = db.Batch(lote_id=lote.id, numero=numero)
                            s.add(batch)
                            s.flush()
                        batch_id = batch.id

            estado = fila["estado"] or "sin_receta"
            insp = db.Inspeccion(
                fecha_hora=_a_utc_naive(fila["_fecha_obj"]),
                receta_id=receta.id, lote_id=lote_id, batch_id=batch_id,
                operador_id=fila["_operador_id"] or usuario_id,
                material=fila["material"] or receta.materialidad,
                angulo=fila["angulo"], limite_min=fila["_min"], limite_max=fila["_max"],
                estado=estado, origen="excel", confianza="ALTA",
                duracion_ms=None,
            )
            s.add(insp)
            s.flush()
            if estado == "rechazado":
                s.add(db.Alarma(
                    inspeccion_id=insp.id, tipo="fuera_tolerancia", severidad="alta",
                    mensaje=(f"Ángulo {fila['angulo']}° fuera del rango "
                             f"{fila['_min']}–{fila['_max']}° (importado de Excel)")))
            if fila.get("observacion"):
                observaciones.append(f"fila {fila['fila']}: {fila['observacion']}")
            creadas += 1
        s.commit()

    return {
        "creadas": creadas,
        "omitidas": analisis.get("total", 0) - creadas,
        "lotes_creados": lotes_creados,
        "nota": nota,
        "observaciones": observaciones[:20],
    }
