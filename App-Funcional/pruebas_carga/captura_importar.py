"""Conecta a un Chrome ya abierto (CDP) y captura la vista de importación."""
import base64
import io
import json
import os
import sys
import time
import urllib.request

from openpyxl import Workbook
from websockets.sync.client import connect

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 9865
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidencias")

libro = Workbook()
hoja = libro.active
hoja.append(["Fecha y hora", "Receta", "Lote", "Batch", "Operador", "Angulo",
             "Material", "Observacion"])
hoja.append(["2026-12-13 08:15", "A-36", "L-2026-0410", 1, "jmontero", 78.5,
             "Acero SAE 1010", "Turno mañana"])
hoja.append(["2026-12-13 08:55", "A-36", "L-2026-0410", 1, "jmontero", 91.2,
             "Acero SAE 1010", "Se ajustó la velocidad del tren"])
hoja.append(["2026-12-13 09:30", "Roll 50", "L-2026-0412", 3, "ldaza", 99.4,
             "Acero Inoxidable 304", ""])
hoja.append(["2026-12-13 10:10", "Buje 25", "L-2026-0415", 1, "ldaza", 38.0,
             "Latón CW614N", ""])
buffer = io.BytesIO()
libro.save(buffer)
b64 = base64.b64encode(buffer.getvalue()).decode()

pagina = None
for _ in range(40):
    time.sleep(0.5)
    try:
        datos = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}/json", timeout=5))
        p = [t for t in datos if t.get("type") == "page"]
        if p:
            pagina = p[0]
            break
    except Exception:
        pass
if not pagina:
    raise SystemExit("no se encontró una pestaña para controlar")

ws = connect(pagina["webSocketDebuggerUrl"], max_size=80 * 1024 * 1024)
n = [0]


def cmd(metodo, params=None):
    n[0] += 1
    ws.send(json.dumps({"id": n[0], "method": metodo, "params": params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get("id") == n[0]:
            return m.get("result", {})


def js(exp):
    r = cmd("Runtime.evaluate", {"expression": exp, "returnByValue": True, "awaitPromise": True})
    if r.get("exceptionDetails"):
        return "EXC: " + str(r["exceptionDetails"].get("exception", {}).get("description", ""))[:160]
    return r.get("result", {}).get("value")


def captura(nombre):
    r = cmd("Page.captureScreenshot", {"format": "png"})
    with open(os.path.join(OUT, nombre), "wb") as fh:
        fh.write(base64.b64decode(r["data"]))
    print("   ok  ", nombre)


cmd("Page.enable")
cmd("Runtime.enable")
cmd("Page.navigate", {"url": "http://127.0.0.1:8000/"})
time.sleep(7)
js("""(() => { document.getElementById('login-usuario').value='dparedes';
    document.getElementById('login-pin').value='1234';
    document.querySelector('.login-card').requestSubmit(); return 1; })()""")
time.sleep(7)

js("irA('importar')")
time.sleep(2)
js("document.getElementById('imp-nota').value = 'Planilla del turno de prueba'")
captura("70_importar_formulario.png")

print("   archivo inyectado:", js(f"""
  (() => {{
    const bin = atob("{b64}");
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    const file = new File([arr], "planilla_demo.xlsx",
      {{type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}});
    const dt = new DataTransfer();
    dt.items.add(file);
    document.getElementById('imp-archivo').files = dt.files;
    return document.getElementById('imp-archivo').files.length === 1;
  }})()"""))
time.sleep(1)
js("analizarExcel()")
time.sleep(5)
print("   filas en la tabla:", js("document.querySelectorAll('#imp-tabla tr').length"))
captura("71_importar_vista_previa.png")

js("confirmarImportacion()")
time.sleep(6)
print("   mensaje:", js("document.getElementById('imp-msg').innerText"))
captura("72_importar_confirmado.png")
ws.close()
