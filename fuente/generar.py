"""Genera las imágenes SVG del README de perfil (modo oscuro y claro).

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

El texto se convierte en trazos con las fuentes del portafolio (Unbounded, Instrument Sans y JetBrains Mono,
licencia OFL), así se ve igual en cualquier navegador. Salida: assets/*.svg
"""
import base64
import html
import re
from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent / "assets"

TEMAS = {
    "dark": {"tx": "#f0f6fc", "mu": "#9198a1", "ln": "#30363d", "ac": "#a78bfa", "ac2": "#c4b5fd", "cubo": "#0b0a10", "z": "#f1eff8"},
    "light": {"tx": "#1f2328", "mu": "#59636e", "ln": "#d1d9e0", "ac": "#7c3aed", "ac2": "#6d28d9", "cubo": "#0b0a10", "z": "#f1eff8"},
}
FUENTES = {"display": "unbounded", "sans": "instrument-sans", "mono": "jetbrains-mono", "serif": "fraunces"}


# ---------- texto a trazos ----------
@lru_cache(None)
def fuente(nombre: str, peso: int):
    t = TTFont(next((AQUI / "fuentes").glob(f"{FUENTES[nombre]}-latin-*.woff2")))
    ejes = {e.axisTag: max(e.minValue, min(e.maxValue, peso)) if e.axisTag == "wght" else
            32 if e.axisTag == "opsz" else e.defaultValue for e in t["fvar"].axes}
    t = instancer.instantiateVariableFont(t, ejes)
    return t, t.getGlyphSet(), t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm


def ancho(s: str, nombre: str, peso: int, tam: float, esp: float = 0) -> float:
    t, gs, cm, hm, upm = fuente(nombre, peso)
    return sum(hm[cm.get(ord(c), cm[32])][0] for c in s) * tam / upm + esp * max(len(s) - 1, 0)


def texto(s: str, x: float, y: float, tam: float, color: str, nombre="sans", peso=400, esp=0.0, anclar="inicio", clase="") -> str:
    """Texto como <path>. y es la línea base. esp = espacio extra entre letras (px)."""
    t, gs, cm, hm, upm = fuente(nombre, peso)
    w = ancho(s, nombre, peso, tam, esp)
    x0 = x - w if anclar == "fin" else x - w / 2 if anclar == "centro" else x
    k = tam / upm
    pen = SVGPathPen(gs)
    cx = 0.0
    for c in s:
        g = cm.get(ord(c), cm[32])
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x0 + cx, y)))
        cx += hm[g][0] * k + esp
    d = pen.getCommands()
    cl = f' class="{clase}"' if clase else ""
    return f'<path{cl} fill="{color}" d="{d}"/>' if d else ""


def envolver(s: str, max_w: float, nombre: str, peso: int, tam: float) -> list[str]:
    lineas, actual = [], ""
    for p in s.split():
        prueba = f"{actual} {p}".strip()
        if ancho(prueba, nombre, peso, tam) > max_w and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def flecha(x: float, y: float, tam: float, color: str, diagonal=False) -> str:
    """Flecha → (o ↗) dibujada con líneas; (x, y) = inicio sobre la línea base media."""
    if diagonal:
        a = tam * 0.62
        return (f'<path d="M{x:.1f} {y:.1f} l{a:.1f} {-a:.1f} M{x + a * .25:.1f} {y - a:.1f} h{a * .75:.1f} v{a * .75:.1f}" '
                f'fill="none" stroke="{color}" stroke-width="{tam * .09:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
    a = tam * 0.7
    return (f'<path d="M{x:.1f} {y:.1f} h{a:.1f} M{x + a * .62:.1f} {y - a * .36:.1f} l{a * .38:.1f} {a * .36:.1f} l{-a * .38:.1f} {a * .36:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="{tam * .09:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')


def svg(w: int, h: int, cuerpo: str, estilo: str = "", titulo: str = "") -> str:
    st = f"<style>{estilo}</style>" if estilo else ""
    tt = f"<title>{html.escape(titulo)}</title>" if titulo else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">{tt}{st}{cuerpo}</svg>'


def guardar(nombre: str, contenido: str) -> None:
    (ASSETS / nombre).write_text(contenido)


# ---------- piezas ----------
Z_PATH = "M15 15h24.5a5.5 5.5 0 0 1 4.4 8.8L27.5 41H44v8H15v-5.5L32.7 23H15z"  # la Z del logo (cuadro de 64)


def imagen(nombre: str) -> str:
    f = AQUI / "capturas" / f"{nombre}.jpg"
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode()


def marco(nombre: str, x: float, y: float, w: float, h: float, c: dict, r=10, ident="i") -> str:
    """Captura recortada a su marco, con una línea fina alrededor."""
    return (f'<clipPath id="{ident}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<image href="{imagen(nombre)}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMin slice" clip-path="url(#{ident})"/>'
            f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" stroke="{c["ln"]}" stroke-width="1.5"/>')


# Dibujos propios para lo que no tiene logo libre (cuadro de 24, solo línea)
DIBUJOS = {
    "sqlserver": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "portafolio": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
    "cv": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "correo": "M3 5h18v14H3zM3 6l9 7 9-7",
    "linkedin": "M5.5 3h13A2.5 2.5 0 0 1 21 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 18.5v-13A2.5 2.5 0 0 1 5.5 3zM7.7 10.7v6M7.7 7.5v.1M11.4 16.7v-6M11.4 13.2c0-1.6 1-2.5 2.5-2.5s2.4.9 2.4 2.5v3.5",
}


def icono(nombre: str, x: float, y: float, tam: float, color: str) -> str:
    k = f'transform="translate({x:.1f} {y:.1f}) scale({tam / 24:.4f})"'
    if nombre in DIBUJOS:
        return f'<path {k} d="{DIBUJOS[nombre]}" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
    d = re.search(r' d="([^"]+)"', (AQUI / "iconos" / f"{nombre}.svg").read_text()).group(1)
    return f'<path {k} d="{d}" fill="{color}"/>'


def encabezado() -> str:
    """Panel oscuro en los dos temas: muro de capturas, logo animado y la frase."""
    c, W, H = TEMAS["dark"], 1200, 500
    T, x0, y0 = 104, 56, 92
    tam, base = T * 0.62, y0 + T * 0.786
    letras, cx = [], x0 + T * 0.74
    for i, l in enumerate("eroFuann"):
        letras.append(f'<g class="le" style="animation-delay:{1.0 + i * .055:.3f}s">{texto(l, cx, base, tam, c["tx"], "display", 800)}</g>')
        cx += ancho(l, "display", 800, tam) - tam * .04
    k, r = T / 64, T * 4.5 / 64
    ini, fin = x0 + T * 51.5 / 64, cx + r + 4
    estilo = (
        "@keyframes cae{0%{transform:translateY(-230px);opacity:0}45%{transform:translateY(0);opacity:1}62%{transform:translateY(-26px)}"
        "78%{transform:translateY(0)}88%{transform:translateY(-7px)}100%{transform:translateY(0)}}"
        "@keyframes letra{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
        f"@keyframes punto{{from{{transform:translateX(0)}}to{{transform:translateX({fin - ini:.1f}px)}}}}"
        "@keyframes sube{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
        "@keyframes muro{from{transform:translate(0,0)}to{transform:translate(-70px,-36px)}}"
        "@keyframes late{0%,100%{opacity:1}50%{opacity:.3}}"
        ".mu{animation:muro 24s ease-in-out infinite alternate}"
        ".cubo{animation:cae 1s cubic-bezier(.3,.7,.4,1) both}"
        ".le{opacity:0;animation:letra .45s cubic-bezier(.2,.8,.2,1) both}"
        ".pu{animation:punto .55s cubic-bezier(.6,0,.2,1) 1s both}"
        ".fi{opacity:0;animation:sube .6s ease-out both}.la{animation:late 2s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){.mu,.cubo,.le,.pu,.fi,.la{animation:none;opacity:1}"
        f".pu{{transform:translateX({fin - ini:.1f}px)}}}}"
    )
    cuerpo = (
        '<defs><linearGradient id="g"><stop offset="0" stop-color="#0b0a10"/><stop offset=".4" stop-color="#0b0a10" stop-opacity=".94"/>'
        '<stop offset=".72" stop-color="#0b0a10" stop-opacity=".5"/><stop offset="1" stop-color="#0b0a10" stop-opacity=".22"/></linearGradient>'
        f'<clipPath id="p"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs><g clip-path="url(#p)">'
        f'<rect width="{W}" height="{H}" fill="#0b0a10"/><image class="mu" href="{imagen("muro")}" width="1280" height="584"/>'
        f'<rect width="{W}" height="{H}" fill="url(#g)"/></g>'
        f'<g class="cubo"><path transform="translate({x0 - 15 * k:.1f} {y0}) scale({k:.4f})" d="{Z_PATH}" fill="{c["z"]}"/></g>'
        + f'<g transform="translate({-15 * k:.1f} 0)">' + "".join(letras)
        + f'<circle class="pu" cx="{ini:.1f}" cy="{y0 + T * 45 / 64:.1f}" r="{r:.1f}" fill="{c["ac"]}"/></g>'
        + f'<g class="fi" style="animation-delay:1.6s">{texto("Escucho el problema, lo construyo con IA", x0, 272, 39, c["tx"], "serif", 400)}</g>'
        + f'<g class="fi" style="animation-delay:1.8s">{texto("y lo llevo a producción.", x0, 322, 39, c["ac"], "serif", 400)}</g>'
        + f'<g class="fi" style="animation-delay:2s">{texto("Jose Juan Juarez Martinez", x0, 402, 23, c["tx"], "sans", 600)}'
        + f'{texto("Desarrollador full stack", x0 + ancho("Jose Juan Juarez Martinez", "sans", 600, 23) + 22, 402, 23, "#b4b0c4")}'
        + f'<circle class="la" cx="{x0 + 6}" cy="434" r="5.5" fill="{c["ac"]}"/>{texto("abierto a oportunidades", x0 + 24, 440, 18, c["ac2"], "mono", 500)}</g>'
    )
    return svg(W, H, cuerpo, estilo, "ZeroFuann, Jose Juan Juarez Martinez")


def titulo_seccion(t: str, c: dict) -> str:
    x = ancho(t, "display", 700, 30) + 26
    return svg(1200, 84, texto(t, 0, 56, 30, c["tx"], "display", 700)
               + f'<path d="M{x:.0f} 46.5 H1180" stroke="{c["ln"]}" stroke-width="1.5"/><circle cx="1190" cy="46.5" r="5.5" fill="{c["ac"]}"/>', titulo=t)


def acceso(i: int, clave: str, t: str, nota: str, c: dict) -> str:
    """Un botón de enlace: ícono, nombre y para qué sirve."""
    return columna(i, 4, 282, 88, icono(clave, 4, 24, 40, c["ac"]) + texto(t, 62, 43, 23, c["tx"], "sans", 600)
               + texto(nota, 62, 68, 16.5, c["mu"]) + f'<path d="M0 87 H282" stroke="{c["ln"]}" stroke-width="1.5"/>', t)


def destacado(c: dict) -> str:
    cuerpo = [texto("Brío", 0, 96, 66, c["tx"], "display", 800)]
    y = 146
    for l in envolver("Comida, gym, hábitos y metas en una sola app. Funciona sin internet y la uso todos los días.", 370, "sans", 400, 23):
        cuerpo.append(texto(l, 0, y, 23, c["mu"])); y += 33
    x = 0
    for n in ("react", "typescript", "supabase"):
        cuerpo.append(icono(n, x, y + 10, 30, c["tx"])); x += 50
    cuerpo += [texto("ver el código", 0, y + 92, 18, c["ac"], "mono", 600), flecha(ancho("ver el código", "mono", 600, 18) + 12, y + 86, 19, c["ac"]),
               marco("brio-laptop", 420, 14, 690, 431, c, 12, "a"), marco("brio-celular", 984, 60, 214, 420, c, 22, "b")]
    return svg(1200, 494, "".join(cuerpo), titulo="Brío")


def columna(i: int, n: int, w: int, h: int, cuerpo: str, titulo: str) -> str:
    """Tarjeta i de n en un renglón: reparte el espacio para que las orillas queden al ras."""
    total = 1200 / n
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total:.0f}" height="{h}" viewBox="{-i * (total - w) / (n - 1):.1f} 0 {total:.0f} {h}" role="img">'
            f"<title>{html.escape(titulo)}</title>{cuerpo}</svg>")


def proyecto(i: int, p: dict, c: dict) -> str:
    cuerpo = [marco(p["img"], 0, 10, 582, 276, c), texto(p["nombre"], 0, 340, 31, c["tx"], "display", 700),
              flecha(560, 342, 28, c["ac"], diagonal=True)]
    y = 378
    for l in envolver(p["desc"], 575, "sans", 400, 21):
        cuerpo.append(texto(l, 0, y, 21, c["mu"])); y += 29
    for j, n in enumerate(p["tec"]):
        cuerpo.append(icono(n, j * 44, 430, 27, c["tx"]))
    return columna(i, 2, 582, 492, "".join(cuerpo), p["nombre"])


def cliente(i: int, p: dict, c: dict) -> str:
    return columna(i, 4, 282, 226, marco(p["img"], 0, 8, 282, 138, c, 8) + texto(p["nombre"], 0, 182, 20, c["tx"], "display", 700)
               + texto(p["desc"], 0, 209, 17.5, c["mu"]), p["nombre"])


def stack(c: dict) -> str:
    filas = [("Lo que más uso", [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind"), ("supabase", "Supabase"), ("vercel", "Vercel"), ("claude", "Claude Code")]),
             ("También uso", [("vuedotjs", "Vue"), ("vite", "Vite"), ("nodedotjs", "Node.js"), ("postgresql", "PostgreSQL"), ("laravel", "Laravel"), ("github", "Git y GitHub")]),
             ("Aprendiendo", [("python", "Python"), ("pandas", "pandas"), ("sqlserver", "SQL Server"), ("n8n", "n8n")])]
    cuerpo = []
    for i, (t, items) in enumerate(filas):
        y = i * 142
        if i:
            cuerpo.append(f'<path d="M0 {y + .75} H1200" stroke="{c["ln"]}" stroke-width="1.5"/>')
        cuerpo.append(texto(t, 0, y + 78, 21, c["ac"] if i == 2 else c["tx"], "sans", 600))
        for j, (n, nombre) in enumerate(items):
            cx = 300 + j * 166
            cuerpo.append(icono(n, cx - 23, y + 28, 46, c["ac"] if i == 2 else c["tx"]))
            cuerpo.append(texto(nombre, cx, y + 108, 18, c["mu"], "sans", 500, anclar="centro"))
    return svg(1200, 426, "".join(cuerpo), titulo="Stack")


ACCESOS = [("portafolio", "Portafolio", "todo mi trabajo"), ("cv", "CV", "PDF, 1 página"),
           ("linkedin", "LinkedIn", "conectemos"), ("correo", "Correo", "escríbeme")]
PROYECTOS = [
    ("conciliador", {"nombre": "Conciliador", "img": "conciliador", "tec": ["python", "pandas", "sqlserver", "n8n"],
                     "desc": "Compara los papeles de una importación y avisa en Excel qué no cuadra."}),
    ("systco", {"nombre": "SystCo IA", "img": "systco", "tec": ["vuedotjs", "vite", "laravel"],
                "desc": "Estacionamientos: la cámara lee la placa y el cobro se calcula solo."}),
    ("nexus", {"nombre": "Nexus-TIC", "img": "nexus", "tec": ["react", "typescript"],
               "desc": "Ayuda a elegir empresa para la residencia, con chat y voz."}),
    ("alitas", {"nombre": "Alitas Lita", "img": "alitas", "tec": ["react", "typescript", "supabase"],
                "desc": "Página de pedidos por WhatsApp y panel de ventas."}),
]
CLIENTES = [
    ("lupac", {"nombre": "Lupac", "img": "lupac", "desc": "Maquinaria industrial"}),
    ("minea", {"nombre": "Minea", "img": "minea", "desc": "Dulces artesanales"}),
    ("fana", {"nombre": "FANA", "img": "fana", "desc": "Ingeniería vial"}),
    ("manbal", {"nombre": "MANBAL", "img": "manbal", "desc": "Topografía y cotizador"}),
]
SECCIONES = [("proyectos", "Proyectos"), ("clientes", "Más clientes"), ("stack", "Stack"), ("recursos", "Llévate algo")]


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    guardar("encabezado.svg", encabezado())
    for tema, c in TEMAS.items():
        for clave, t in SECCIONES:
            guardar(f"titulo-{clave}-{tema}.svg", titulo_seccion(t, c))
        for i, a in enumerate(ACCESOS):
            guardar(f"acceso-{a[0]}-{tema}.svg", acceso(i, *a, c))
        guardar(f"proyecto-brio-{tema}.svg", destacado(c))
        for i, (clave, p) in enumerate(PROYECTOS):
            guardar(f"proyecto-{clave}-{tema}.svg", proyecto(i % 2, p, c))
        for i, (clave, p) in enumerate(CLIENTES):
            guardar(f"cliente-{clave}-{tema}.svg", cliente(i, p, c))
        guardar(f"stack-{tema}.svg", stack(c))
    print("listo:", len(list(ASSETS.glob("*.svg"))), "SVG en", ASSETS)


if __name__ == "__main__":
    main()
