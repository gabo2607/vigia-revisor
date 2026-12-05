"""Revisor de alertas de Vigía. Desde el 05-dic-2026 NO usa los avisos del SENAMHI (esos ya los envía el SENAMHI): puede correr fuera del Perú
(probado desde GitHub: satélite NOAA, Open-Meteo, GloFAS, ríos medidos idesep, noticias y CENEPRED sí dejan entrar).

Cada vez que corre (cada 15 min):
  1) pide al servidor los lugares de cada celular suscrito (solo lugares redondeados, sin nombres de personas);
  2) abre Vigía en un navegador sin pantalla (la MISMA página que ve la gente: satélite, lluvia, ríos medidos, GloFAS, noticias, CENEPRED)
     y calcula las alertas de cada lugar con window.vigiaEvaluar();
  3) manda las alertas al servidor, que las envía (sin repetir, máximo 3 al día salvo rojas, de noche solo rojas y ríos).

Uso:  python revisor.py                       -> Vigía local (http://localhost:8771)
      python revisor.py https://vigia-pe.vercel.app
      python revisor.py URL --simular         -> calcula y muestra, NO envía
      python revisor.py URL --probar          -> lugares de ejemplo (Piura, Tumbes, Ayabaca), NO envía
Claves: claves_locales.json (revisor_clave). Registro: revisor_log.txt
"""
import asyncio, datetime, json, os, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
# la clave del revisor: variable REVISOR_CLAVE (GitHub: secreto del repositorio) o, en la PC, claves_locales.json
C = {"revisor_clave": os.environ["REVISOR_CLAVE"]} if os.environ.get("REVISOR_CLAVE") else json.load(open(os.path.join(AQUI, "claves_locales.json"), encoding="utf-8"))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = (args[0] if args else "http://localhost:8771").rstrip("/")
PROBAR = "--probar" in sys.argv   # calcula para lugares de ejemplo, sin suscripciones y sin enviar
SIMULAR = "--simular" in sys.argv or PROBAR
LOG = os.path.join(AQUI, "revisor_log.txt")


def api(o):
    req = urllib.request.Request(BASE + "/api/alertas", data=json.dumps(o).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "x-revisor": C["revisor_clave"]})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def anotar(t):
    linea = datetime.datetime.now().strftime("%Y-%m-%d %H:%M") + " · " + t
    print(linea, flush=True)
    open(LOG, "a", encoding="utf-8").write(linea + "\n")


async def evaluar(lugares):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={"width": 1280, "height": 900}, locale="es-PE", timezone_id="America/Lima")).new_page()
        await pg.goto(BASE + "/?revisor=1", wait_until="domcontentloaded", timeout=90000)
        await pg.wait_for_function("window.vigiaListo", timeout=60000)
        try:
            await pg.wait_for_function("window.vigiaListo().todo", timeout=90000)
        except Exception:
            pass
        res = await pg.evaluate("ls => window.vigiaEvaluar(ls)", lugares)
        listo = await pg.evaluate("window.vigiaListo()")
        await b.close()
        return listo, res


def main():
    subs = api({"accion": "lista"})["subs"]
    if PROBAR:
        subs = [{"id": "ejemplo", "lugares": [{"lat": -5.2, "lon": -80.63, "nombre": "Piura"}, {"lat": -3.57, "lon": -80.45, "nombre": "Tumbes"},
                                              {"lat": -4.58, "lon": -79.71, "nombre": "Ayabaca"}]}]
    if not subs:
        return anotar("sin celulares suscritos con lugares: nada que revisar")
    unicos = {}
    for s in subs:
        for l in s["lugares"]:
            unicos.setdefault((l["lat"], l["lon"]), l)
    listo, res = asyncio.run(evaluar(list(unicos.values())))
    faltan = [k for k in ("satelite", "glofas") if not listo.get(k)]
    por = {(r["lat"], r["lon"]): r["alertas"] for r in res}
    alertas = [{"id": s["id"], **a} for s in subs for l in s["lugares"] for a in por.get((l["lat"], l["lon"]), [])]
    tipos = {}
    for a in alertas:
        tipos[a["tipo"]] = tipos.get(a["tipo"], 0) + 1
    eq = {}
    for s in subs:
        eq[s.get("equipo") or "sin tipo"] = eq.get(s.get("equipo") or "sin tipo", 0) + 1
    resumen = f"{len(subs)} equipos {eq} · {len(unicos)} lugares · alertas calculadas: {len(alertas)} {tipos or ''}" + (f" · SIN DATOS DE: {', '.join(faltan)}" if faltan else "")
    if SIMULAR:
        anotar("SIMULACIÓN (no se envía) · " + resumen)
        for a in alertas:
            print("  -", a["titulo"], "|", a["cuerpo"])
        return
    r = api({"accion": "enviar", "alertas": alertas}) if alertas else {}
    anotar(resumen + (" · envío: " + json.dumps({k: v for k, v in r.items() if k != "ok"}, ensure_ascii=False) if r else ""))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        anotar("FALLA: " + str(e)[:300])
        sys.exit(1)
