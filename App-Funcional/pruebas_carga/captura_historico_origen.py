"""Captura el histórico con el filtro de origen en 'En vivo'."""
import base64
import json
import os
import sys
import time
import urllib.request

from websockets.sync.client import connect

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 9852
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

js("irA('historico')")
time.sleep(2)
js("""(() => {
  const d = document.getElementById('f-desde');
  const h = document.getElementById('f-hasta');
  if (d) d.value = '2026-11-01';
  if (h) h.value = '2026-12-31';
  const o = document.getElementById('f-origen');
  o.value = 'corrida';
  o.dispatchEvent(new Event('change'));
  return o.value;
})()""")
time.sleep(3)
print("   filas:", js("document.querySelectorAll('#tabla-historico tr').length"))
captura("78_historico_origen.png")
ws.close()
