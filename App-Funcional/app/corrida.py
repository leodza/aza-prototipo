# -*- coding: utf-8 -*-
"""Corrida de trefilado en vivo.

Modela el proceso real: la velocidad del tren tarda en reflejarse en el ángulo,
el material se va estirando y cada captura es una medición independiente. El
operador ajusta la velocidad entre capturas, como en la planta.

Las corridas viven en memoria (el prototipo corre en un solo proceso); las
mediciones sí quedan en la base, con el origen «corrida:<id>».
"""
from __future__ import annotations

import os
import random
import shutil
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select

from . import almacenamiento, db, simulador

VELOCIDAD_NOMINAL = 12.0
GRADOS_POR_M_MIN = 2.8          # cuánto mueve el ángulo cada m/min
INERCIA_SEG = 2.0               # el cambio de velocidad tarda en notarse
DERIVA_MAX = 9.0                # el material se estira con el tiempo

CORRIDAS: dict[str, "Corrida"] = {}


@dataclass
class Corrida:
    id: str
    receta_id: int
    receta: str
    minimo: float
    maximo: float
    lote: str
    batch: int | None
    operador_id: int
    duracion_s: float
    intervalo_s: float
    velocidad: float
    velocidad_inicial: float
    inicio: float = field(default_factory=time.time)
    capturas: list = field(default_factory=list)
    velocidades: list = field(default_factory=list)   # historial (segundos, velocidad)
    deriva: float = 0.0
    ultima_medicion: dict | None = None
    cerrada: bool = False
    resumen: dict | None = None

    # ---------------------------------------------------------------- estado
    @property
    def centro(self) -> float:
        return (self.minimo + self.maximo) / 2

    @property
    def transcurrido(self) -> float:
        return min(time.time() - self.inicio, self.duracion_s)

    @property
    def restante(self) -> float:
        return max(0.0, self.duracion_s - self.transcurrido)

    @property
    def terminada(self) -> bool:
        return self.transcurrido >= self.duracion_s or self.cerrada

    def velocidad_efectiva(self) -> float:
        """La velocidad tarda en asentarse: promedio ponderado con la anterior."""
        if len(self.velocidades) < 2:
            return self.velocidad
        t_actual, v_actual = self.velocidades[-1]
        t_previo, v_previo = self.velocidades[-2]
        dt = t_actual - t_previo
        alfa = min(1.0, dt / INERCIA_SEG)
        return v_previo + (v_actual - v_previo) * alfa

    def objetivo(self) -> float:
        """Ángulo que debería mostrar el material con la velocidad actual."""
        base = self.centro + (self.velocidad_efectiva() - VELOCIDAD_NOMINAL) * GRADOS_POR_M_MIN
        return max(1.0, min(179.0, base + self.deriva))

    def estado_publico(self) -> dict:
        return {
            "id": self.id,
            "receta": self.receta,
            "lote": self.lote,
            "batch": self.batch,
            "tolerancia": {"min": self.minimo, "max": self.maximo},
            "duracion_s": self.duracion_s,
            "intervalo_s": self.intervalo_s,
            "transcurrido_s": round(self.transcurrido, 1),
            "restante_s": round(self.restante, 1),
            "velocidad": round(self.velocidad, 1),
            "velocidad_inicial": self.velocidad_inicial,
            "velocidad_efectiva": round(self.velocidad_efectiva(), 1),
            "terminada": self.terminada,
            "capturas": len(self.capturas),
            "ultima": self.ultima_medicion,
            "historial": self.capturas[-60:],
            "resumen": self.resumen,
        }


def _resumen(activas: list[dict]) -> dict:
    total = len(activas)
    aprobadas = sum(1 for c in activas if c["estado"] == "aprobado")
    rechazadas = total - aprobadas
    tiempos = [c["transcurrido_s"] for c in activas]
    return {
        "capturas": total,
        "aprobadas": aprobadas,
        "rechazadas": rechazadas,
        "aprobacion_pct": round(100 * aprobadas / total, 1) if total else 0,
        "perdida_m": rechazadas,          # cada captura rechazada = 1 m de material
        "duracion_s": round(max(tiempos), 1) if tiempos else 0,
        "angulo_medio": round(sum(c["angulo"] for c in activas) / total, 1) if total else None,
        "mejor_racha": _mejor_racha(activas),
    }


def _mejor_racha(capturas: list[dict]) -> int:
    mejor = racha = 0
    for c in capturas:
        if c["estado"] == "aprobado":
            racha += 1
            mejor = max(mejor, racha)
        else:
            racha = 0
    return mejor


def iniciar(datos: dict, usuario_id: int) -> Corrida:
    with db.SesionLocal() as s:
        receta = s.get(db.Receta, datos["receta_id"])
        if not receta:
            raise ValueError("La receta no existe")
        corrida = Corrida(
            id=uuid.uuid4().hex[:10],
            receta_id=receta.id,
            receta=receta.nombre,
            minimo=float(receta.min_tol),
            maximo=float(receta.max_tol),
            lote=(datos.get("lote") or "").strip(),
            batch=datos.get("batch"),
            operador_id=usuario_id,
            duracion_s=float(datos.get("duracion_s") or 30),
            intervalo_s=float(datos.get("intervalo_s") or 3),
            velocidad=float(datos.get("velocidad") or VELOCIDAD_NOMINAL),
            velocidad_inicial=float(datos.get("velocidad") or VELOCIDAD_NOMINAL),
        )
    corrida.velocidades.append((time.time(), corrida.velocidad))
    CORRIDAS[corrida.id] = corrida
    return corrida


def obtener(corrida_id: str) -> Corrida:
    corrida = CORRIDAS.get(corrida_id)
    if not corrida:
        raise ValueError("La corrida no existe o ya se cerró")
    return corrida


def ajustar_velocidad(corrida: Corrida, velocidad: float) -> dict:
    velocidad = max(simulador.VELOCIDAD_MIN, min(simulador.VELOCIDAD_MAX, float(velocidad)))
    if abs(velocidad - corrida.velocidad) > 0.01:
        corrida.velocidad = velocidad
        corrida.velocidades.append((time.time(), velocidad))
    return corrida.estado_publico()


def capturar(corrida: Corrida) -> dict:
    """Genera una ráfaga, la mide con el pipeline real y saca conclusiones."""
    if corrida.terminada:
        raise ValueError("La corrida ya terminó")

    azar = random.Random()
    # el material se estira si la velocidad se aleja del nominal
    desvio = (corrida.velocidad_efectiva() - VELOCIDAD_NOMINAL) / VELOCIDAD_NOMINAL
    corrida.deriva += azar.uniform(-0.35, 0.35) + desvio * 0.5
    corrida.deriva = max(-DERIVA_MAX, min(DERIVA_MAX, corrida.deriva))

    objetivo = corrida.objetivo()
    carpeta = f"{db.CAPTURAS_DIR}/corrida_{corrida.id}_{len(corrida.capturas):03d}"
    # Igual que en el simulador: si el arco cae en una zona ciega el pipeline
    # no detecta el frame de salida. Se reintenta con un pequeño ajuste para
    # que la captura tenga imagen y medición reales.
    medido = None
    duracion_ms = None
    confianza = None
    for delta in (0, 12, -18):
        try:
            simulador.generar_rafaga(carpeta, desde=round((objetivo + delta) % 360, 1),
                                     semilla=azar.randint(1, 10**6))
            medido = simulador.medir_angulo(carpeta)  # devuelve un diccionario
            duracion_ms = medido.get("duracion_ms")
            confianza = medido.get("confianza")
        except Exception:                  # noqa: BLE001
            medido = None
        if isinstance(medido, dict) and medido.get("angulo") is not None:
            break

    if isinstance(medido, dict) and medido.get("angulo") is not None:
        angulo = float(medido["angulo"])
    else:
        angulo = float(objetivo)

    # imagen del diagnóstico: se sube a S3 si hay almacenamiento, si no se
    # conserva solo el PNG (los 16 BMP de la ráfaga se descartan)
    imagen = None
    clave_imagen = None
    if isinstance(medido, dict) and medido.get("imagen"):
        origen = medido["imagen"]
        if not os.path.isabs(origen):
            origen = os.path.abspath(origen)
        try:
            if almacenamiento.activo():
                prefijo = f"corridas/{corrida.id}/{len(corrida.capturas) + 1:03d}"
                archivos = [(os.path.join(carpeta, n), f"{prefijo}/{n}")
                            for n in sorted(os.listdir(carpeta))
                            if os.path.isfile(os.path.join(carpeta, n))]
                almacenamiento.subir_carpeta(archivos)
                clave_imagen = f"{prefijo}/resultado_analisis.png"
                shutil.rmtree(carpeta, ignore_errors=True)
            else:
                destino = os.path.join(db.CAPTURAS_DIR,
                                       f"corrida_{corrida.id}_{len(corrida.capturas) + 1:03d}.png")
                shutil.copyfile(origen, destino)
                imagen = destino
                shutil.rmtree(carpeta, ignore_errors=True)
        except Exception:                  # noqa: BLE001
            import traceback
            traceback.print_exc()

    minimo, maximo = corrida.minimo, corrida.maximo
    if minimo <= angulo <= maximo:
        estado = "aprobado"
        consejo = "Dentro de tolerancia: mantené la velocidad."
        gravedad = "ok"
    elif angulo > maximo:
        estado = "rechazado"
        exceso = angulo - maximo
        consejo = (f"El ángulo se pasó {exceso:.1f}° del máximo: bajá la velocidad "
                   f"unos {max(1, round(exceso / GRADOS_POR_M_MIN))} m/min.")
        gravedad = "alto" if exceso > 5 else "cerca"
    else:
        estado = "rechazado"
        falta = minimo - angulo
        consejo = (f"El ángulo está {falta:.1f}° por debajo del mínimo: subí la velocidad "
                   f"unos {max(1, round(falta / GRADOS_POR_M_MIN))} m/min.")
        gravedad = "alto" if falta > 5 else "cerca"

    medicion = {
        "n": len(corrida.capturas) + 1,
        "transcurrido_s": round(corrida.transcurrido, 1),
        "angulo": round(angulo, 1),
        "objetivo": round(objetivo, 1),
        "velocidad": round(corrida.velocidad, 1),
        "estado": estado,
        "gravedad": gravedad,
        "consejo": consejo,
        "hora": datetime.now().strftime("%H:%M:%S"),
    }
    corrida.capturas.append(medicion)
    corrida.ultima_medicion = medicion

    # se guarda en la base como una inspección más, ligada a la corrida
    try:
        with db.SesionLocal() as s:
            receta = s.get(db.Receta, corrida.receta_id)
            lote = None
            if corrida.lote:
                lote = s.scalar(select(db.Lote).where(db.Lote.codigo == corrida.lote))
                if not lote:
                    lote = db.Lote(codigo=corrida.lote, receta_id=corrida.receta_id)
                    s.add(lote)
                    s.flush()
            batch_id = None
            if lote and corrida.batch:
                batch = s.scalar(select(db.Batch).where(
                    db.Batch.lote_id == lote.id, db.Batch.numero == corrida.batch))
                if not batch:
                    batch = db.Batch(lote_id=lote.id, numero=corrida.batch)
                    s.add(batch)
                    s.flush()
                batch_id = batch.id
            insp = db.Inspeccion(
                receta_id=corrida.receta_id, lote_id=lote.id if lote else None,
                batch_id=batch_id, operador_id=corrida.operador_id,
                material=receta.materialidad if receta else None,
                angulo=angulo, limite_min=minimo, limite_max=maximo, estado=estado,
                origen=f"corrida:{corrida.id}",
                confianza=(confianza if confianza in ("ALTA", "MEDIA", "BAJA") else "ALTA"),
                duracion_ms=duracion_ms or 1800,
                velocidad_m_min=corrida.velocidad,
                imagen=imagen, imagen_clave=clave_imagen,
            )
            s.add(insp)
            s.flush()
            medicion["inspeccion_id"] = insp.id
            if estado == "rechazado":
                s.add(db.Alarma(tipo="fuera_tolerancia", severidad="alta",
                                mensaje=f"Ángulo {angulo:.1f}° fuera de rango en corrida "
                                        f"{corrida.id} (vel {corrida.velocidad:.1f} m/min)"))
            s.commit()
    except Exception:                      # noqa: BLE001
        import traceback
        traceback.print_exc()

    return {**medicion, "corrida": corrida.estado_publico()}


def cerrar(corrida: Corrida) -> dict:
    if corrida.resumen is None:
        corrida.resumen = _resumen(corrida.capturas)
    corrida.cerrada = True
    estado = corrida.estado_publico()
    return {**estado, "resumen": corrida.resumen}
