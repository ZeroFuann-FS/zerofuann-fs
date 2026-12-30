"""Genera las imágenes SVG del README de perfil (modo oscuro y claro).

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

El texto se convierte en trazos con las fuentes del portafolio (Unbounded, Instrument Sans y JetBrains Mono,
licencia OFL), así se ve igual en cualquier navegador. Salida: assets/*.svg
"""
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


def svg(w: int, h: int, cuerpo: str, estilo: str = "", titulo: str = "") -> str:
    st = f"<style>{estilo}</style>" if estilo else ""
    tt = f"<title>{html.escape(titulo)}</title>" if titulo else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">{tt}{st}{cuerpo}</svg>'


def guardar(nombre: str, contenido: str) -> None:
    (ASSETS / nombre).write_text(contenido)


# ---------- piezas ----------
Z_PATH = "M15 15h24.5a5.5 5.5 0 0 1 4.4 8.8L27.5 41H44v8H15v-5.5L32.7 23H15z"  # la Z del logo (cuadro de 64)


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


def encabezado(c: dict) -> str:
    """Logo animado y la frase, sin fondo para que se integre a GitHub."""
    T, x0, y0 = 92, 0, 20
    k, r, tam, base = T / 64, T * 4.5 / 64, T * 0.62, y0 + T * 0.786
    x0 -= 15 * k
    letras, cx = [], x0 + T * 0.74
    for i, l in enumerate("eroFuann"):
        letras.append(f'<g class="le" style="animation-delay:{1.0 + i * .055:.3f}s">{texto(l, cx, base, tam, c["tx"], "display", 800)}</g>')
        cx += ancho(l, "display", 800, tam) - tam * .04
    ini, fin = x0 + T * 51.5 / 64, cx + r + 4
    estilo = (
        "@keyframes cae{0%{transform:translateY(-230px);opacity:0}45%{transform:translateY(0);opacity:1}62%{transform:translateY(-20px)}"
        "78%{transform:translateY(0)}88%{transform:translateY(-6px)}100%{transform:translateY(0)}}"
        "@keyframes letra{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
        f"@keyframes punto{{from{{transform:translateX(0)}}to{{transform:translateX({fin - ini:.1f}px)}}}}"
        "@keyframes sube{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
        ".cubo{animation:cae 1s cubic-bezier(.3,.7,.4,1) both}"
        ".le{opacity:0;animation:letra .45s cubic-bezier(.2,.8,.2,1) both}"
        ".pu{animation:punto .55s cubic-bezier(.6,0,.2,1) 1s both}"
        ".fi{opacity:0;animation:sube .6s ease-out both}"
        "@media (prefers-reduced-motion:reduce){.cubo,.le,.pu,.fi{animation:none;opacity:1}"
        f".pu{{transform:translateX({fin - ini:.1f}px)}}}}"
    )
    a, b = "Escucho el problema, lo construyo con IA", " y lo llevo a producción."
    cuerpo = (
        f'<g class="cubo"><path transform="translate({x0:.1f} {y0}) scale({k:.4f})" d="{Z_PATH}" fill="{c["tx"]}"/></g>' + "".join(letras)
        + f'<circle class="pu" cx="{ini:.1f}" cy="{y0 + T * 45 / 64:.1f}" r="{r:.1f}" fill="{c["ac"]}"/>'
        + f'<g class="fi" style="animation-delay:1.6s">{texto(a, 0, 158, 34, c["tx"], "serif", 400)}'
        + f'{texto(b, ancho(a, "serif", 400, 34), 158, 34, c["ac"], "serif", 400)}</g>'
    )
    return svg(1200, 186, cuerpo, estilo, "ZeroFuann")


def columna(i: int, n: int, w: int, h: int, cuerpo: str, titulo: str) -> str:
    """Pieza i de n en un renglón: reparte el espacio para que las orillas queden al ras."""
    total = 1200 / n
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total:.0f}" height="{h}" viewBox="{-i * (total - w) / (n - 1):.1f} 0 {total:.0f} {h}" role="img">'
            f"<title>{html.escape(titulo)}</title>{cuerpo}</svg>")


def acceso(i: int, clave: str, t: str, nota: str, c: dict) -> str:
    """Un botón de enlace: ícono, nombre y para qué sirve."""
    return columna(i, 4, 282, 88, icono(clave, 4, 24, 40, c["ac"]) + texto(t, 62, 43, 23, c["tx"], "sans", 600)
               + texto(nota, 62, 68, 16.5, c["mu"]) + f'<path d="M0 87 H282" stroke="{c["ln"]}" stroke-width="1.5"/>', t)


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
# Tiras de íconos de las tablas del README (una imagen por fila, para que no se partan)
TIRAS = [
    ["react", "typescript", "supabase"],
    ["python", "pandas", "sqlserver", "n8n"],
    ["vuedotjs", "vite", "laravel"],
    ["react", "typescript"],
    ["react", "vite", "tailwindcss"],
    ["react", "typescript", "tailwindcss"],
    ["html5", "css", "javascript"],
]


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    for tema, c in TEMAS.items():
        guardar(f"encabezado-{tema}.svg", encabezado(c))
        for i, a in enumerate(ACCESOS):
            guardar(f"acceso-{a[0]}-{tema}.svg", acceso(i, *a, c))
        for tira in TIRAS:
            cuerpo = "".join(icono(n, i * 34, 0, 24, c["tx"]) for i, n in enumerate(tira))
            guardar(f"iconos-{'-'.join(tira)}-{tema}.svg", svg(len(tira) * 34 - 10, 24, cuerpo, titulo=", ".join(tira)))
        guardar(f"stack-{tema}.svg", stack(c))
    print("listo:", len(list(ASSETS.glob("*.svg"))), "SVG en", ASSETS)


if __name__ == "__main__":
    main()
