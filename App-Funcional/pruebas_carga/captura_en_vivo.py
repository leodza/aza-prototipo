"""Corre una simulación en vivo desde la interfaz y captura el antes/después."""
import base64
import json
import os
import sys
import time
import urllib.request

from websockets.sync.client import connect

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 9844
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidencias")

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
    raise SystemExit("no hay pestaña")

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
        return "EXC: " + str(r["exceptionDetails"].get("exception", {}).get("description", ""))[:200]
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
js("""(() => { document.getElementById('login-usuario').value='jmontero';
    document.getElementById('login-pin').value='1234';
    document.querySelector('.login-card').requestSubmit(); return 1; })()""")
time.sleep(7)

js("irA('en-vivo')")
time.sleep(2)
js("""
  (() => {
    const r = document.getElementById('live-receta');
    r.selectedIndex = 0;
    document.getElementById('live-lote').value = 'L-VIVO-01';
    document.getElementById('live-batch').value = '1';
    document.getElementById('live-duracion').value = '60';
    document.getElementById('live-intervalo').value = '2';
    const v = document.getElementById('live-velocidad');
    v.value = '22';                       // arranca demasiado rápido a propósito
    document.getElementById('live-velocidad-val').textContent = '22';
    return document.getElementById('live-receta').value;
  })()""")
time.sleep(1)
captura("74_en_vivo_config.png")

print("   iniciando corrida…")
js("iniciarCorrida()")
time.sleep(12)
print("   ángulo:", js("document.getElementById('live-angulo').textContent"))
print("   consejo:", js("document.getElementById('live-consejo').textContent")[:90])
captura("75_en_vivo_mal.png")

print("   corrigiendo velocidad…")
js("fijarVelocidad(11.5)")
time.sleep(14)
print("   ángulo:", js("document.getElementById('live-angulo').textContent"))
print("   consejo:", js("document.getElementById('live-consejo').textContent")[:90])
captura("76_en_vivo_corregido.png")

print("   terminando…")
js("terminarCorrida()")
time.sleep(6)
print("   veredicto:", js("document.getElementById('live-resumen-veredicto').innerText")[:130])
captura("77_en_vivo_resumen.png")
ws.close()
