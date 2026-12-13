"""Prueba el importador de Excel contra la instancia de AWS."""
import io

import httpx
from openpyxl import Workbook

IP = "100.31.65.159"
c = httpx.Client(base_url=f"http://{IP}:8000", timeout=120)
tok = c.post("/api/auth/login", json={"username": "dparedes", "pin": "1234"}).json()["access"]
h = {"Authorization": "Bearer " + tok}

print("=== plantilla desde la nube ===")
r = c.get("/api/importar/plantilla", headers=h)
print("  HTTP", r.status_code, "·", len(r.content), "bytes")

print("=== planilla de prueba ===")
libro = Workbook()
hoja = libro.active
hoja.append(["Fecha y hora", "Receta", "Lote", "Batch", "Operador", "Angulo",
             "Material", "Observacion"])
hoja.append(["2026-12-13 11:00", "A-36", "L-NUBE-001", 1, "jmontero", 75.0,
             "Acero SAE 1010", "Cargado desde Excel en la nube"])
hoja.append(["2026-12-13 11:20", "A-36", "L-NUBE-001", 1, "jmontero", 15.0,
             "Acero SAE 1010", "Fuera de rango"])
hoja.append(["2026-12-13 11:40", "Roll 50", "L-NUBE-002", 1, "", 95.0, "", ""])
buffer = io.BytesIO()
libro.save(buffer)
contenido = buffer.getvalue()

archivo = ("nube.xlsx", contenido,
           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

print("=== vista previa ===")
r = c.post("/api/importar/excel/vista-previa", headers=h, files={"archivo": archivo})
d = r.json()
print(f"  HTTP {r.status_code} · total={d['total']} validas={d['validas']} errores={d['con_error']}")
for f in d["filas"]:
    print(f"   fila {f['fila']}: {f['receta']} {f['angulo']}° -> {f['estado']}")

print("=== importación ===")
r = c.post("/api/importar/excel", headers=h, files={"archivo": archivo},
           data={"nota": "Prueba de importación en AWS"})
print("  HTTP", r.status_code, "·", r.json())

print("=== verificación en PostgreSQL ===")
lista = c.get("/api/inspecciones?tamano=50&lote=L-NUBE-001", headers=h).json()
print("  inspecciones del lote L-NUBE-001:", lista["total"])
salud = c.get("/api/health").json()
print("  total en la base:", salud["inspecciones"])
alarmas = c.get("/api/alarmas", headers=h).json()
print("  alarmas por Excel:", len([a for a in alarmas if "Excel" in (a.get("mensaje") or "")]))
