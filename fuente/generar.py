"""Genera las imágenes SVG del README de perfil.

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

Mismos colores que Alix, mi asistente: negro, grises y el morado solo en los puntos.
El texto se convierte en trazos (fuentes con licencia OFL), así se ve igual en cualquier navegador.
"""
import html
import math
import re
from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent / "assets"
NEGRO, LINEA, GRIS, CLARO, BLANCO, MORADO = "#0a0a0b", "#2b2b2e", "#8e8e93", "#b4b4ba", "#f4f4f5", "#a78bfa"
M = 44  # margen de los paneles


# ---------- letra ----------
# Cada opción dice qué archivo y qué ejes usa para lo pesado, lo medio y lo normal.
LETRAS = {
    "archivo": {"pesada": ("archivo", {"wght": 800, "wdth": 118}), "media": ("archivo", {"wght": 650, "wdth": 104}), "normal": ("archivo", {"wght": 400, "wdth": 100})},
    "bricolage": {"pesada": ("bricolage", {"wght": 800, "opsz": 96, "wdth": 100}), "media": ("bricolage", {"wght": 600, "opsz": 24, "wdth": 100}),
                  "normal": ("bricolage", {"wght": 400, "opsz": 14, "wdth": 100})},
    "fraunces": {"pesada": ("fraunces-latin-opsz-italic", {"wght": 500, "opsz": 60}), "media": ("instrument-sans-latin-wght-normal", {"wght": 650}),
                 "normal": ("instrument-sans-latin-wght-normal", {"wght": 400})},
}
LETRA = "archivo"


@lru_cache(None)
def fuente(peso: str):
    archivo, ejes = LETRAS[LETRA][peso]
    t = instancer.instantiateVariableFont(TTFont(AQUI / "fuentes" / f"{archivo}.woff2"), ejes)
    return t.getGlyphSet(), t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm


def ancho(s: str, tam: float, peso="normal") -> float:
    _, cm, hm, upm = fuente(peso)
    return sum(hm[cm[ord(c)]][0] for c in s) * tam / upm


def texto(s: str, x: float, y: float, tam: float, color=BLANCO, peso="normal") -> str:
    """Texto como <path>. y es la línea base."""
    gs, cm, hm, upm = fuente(peso)
    k, pen = tam / upm, SVGPathPen(gs, ntos=lambda n: f"{n:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = cm[ord(c)]
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += hm[g][0] * k
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def parrafo(s: str, x: float, y: float, w: float, tam: float, color=GRIS, alto=1.42, peso="normal") -> tuple[str, float]:
    """Texto en varios renglones. Regresa los trazos y la y donde seguiría el próximo."""
    out, linea = [], ""
    for p in s.split() + [None]:
        if p is None or (linea and ancho(f"{linea} {p}", tam, peso) > w):
            out.append(texto(linea, x, y, tam, color, peso))
            y, linea = y + tam * alto, p or ""
        else:
            linea = f"{linea} {p}".strip()
    return "".join(out), y


# ---------- piezas ----------
QUIETO = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w: float, h: float, cuerpo: str, estilo="", titulo="", x0=0.0) -> str:
    st = f"<style>{estilo}{QUIETO}</style>" if estilo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="{x0:g} 0 {w:g} {h:g}" role="img">'
            f"<title>{html.escape(titulo)}</title>{st}{cuerpo}</svg>")


def panel(w: float, h: float) -> str:
    return f'<rect x=".75" y=".75" width="{w - 1.5:g}" height="{h - 1.5:g}" rx="8" fill="{NEGRO}" stroke="{LINEA}" stroke-width="1.5"/>'


def en_fila(i: int, n: int, h: float, w: float, cuerpo: str, titulo: str, estilo="") -> str:
    """Panel i de n en un renglón: el espacio entre paneles va dentro de la imagen, así llenan justo el 100 %."""
    total = 1200 / n
    return svg(total, h, cuerpo, estilo, titulo, x0=-i * (total - w) / (n - 1))


def ancho_en_fila(n: int, hueco=16) -> float:
    return (1200 - hueco * (n - 1)) / n


# Dibujos propios para lo que no tiene logo libre (cuadro de 24, solo línea)
DIBUJOS = {
    "sqlserver": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "portafolio": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
    "cv": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "correo": "M3 5h18v14H3zM3 6l9 7 9-7",
    "linkedin": "M5.5 3h13A2.5 2.5 0 0 1 21 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 18.5v-13A2.5 2.5 0 0 1 5.5 3zM7.7 10.7v6M7.7 7.5v.1M11.4 16.7v-6M11.4 13.2c0-1.6 1-2.5 2.5-2.5s2.4.9 2.4 2.5v3.5",
    "terminal": "M3 4h18v16H3zM7 9l3 3-3 3M12 15h5",
    "escritorio": "M3 4h18v12H3zM9 20h6M12 16v4",
}


def icono(nombre: str, x: float, y: float, tam: float, color=BLANCO) -> str:
    k = f'transform="translate({x:.1f} {y:.1f}) scale({tam / 24:.4f})"'
    if nombre in DIBUJOS:
        return f'<path {k} d="{DIBUJOS[nombre]}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    d = re.search(r' d="([^"]+)"', (AQUI / "iconos" / f"{nombre}.svg").read_text()).group(1)
    return f'<path {k} d="{d}" fill="{color}"/>'


def flecha(x: float, y: float, a=13.0) -> str:
    return f'<path d="M{x} {y} l{a} {-a} M{x + a * .25} {y - a} h{a * .75} v{a * .75}" fill="none" stroke="{GRIS}" stroke-width="1.8" stroke-linecap="round"/>'


def camino(pasos: list, y: float, x=M, w=1200 - 2 * M, tam=20, segundos=7) -> tuple[str, str]:
    """El diagrama de todo el README: una línea con paradas y un punto morado que la recorre."""
    sep = w / len(pasos)
    fin = x + sep * (len(pasos) - 1)
    out = [f'<path d="M{x + 6} {y} H{fin:.1f}" stroke="{LINEA}" stroke-width="2"/>']
    for i, (t, sub) in enumerate(pasos):
        px = x + 6 + sep * i
        out.append(f'<circle cx="{px:.1f}" cy="{y}" r="5.5" fill="{NEGRO}" stroke="{GRIS}" stroke-width="2"/>' + texto(t, px - 6, y + 38, tam, BLANCO, "media"))
        if sub:
            out.append(parrafo(sub, px - 6, y + 38 + tam * 1.35, sep - 26, tam * .84)[0])
    d = sep * (len(pasos) - 1)
    out.append(f'<circle class="va" cx="{x + 6}" cy="{y}" r="6.5" fill="{MORADO}"/>')
    estilo = f"@keyframes va{{0%,6%{{transform:none}}86%,100%{{transform:translateX({d:.1f}px)}}}}.va{{animation:va {segundos}s cubic-bezier(.45,0,.55,1) infinite}}"
    return "".join(out), estilo


def esfera(cx: float, cy: float, R: float) -> tuple[str, str]:
    """La esfera de Alix: 11 anillos que respiran y un punto morado que le da la vuelta."""
    INCL, atras, frente = 0.30, [], []
    for i in range(11):
        f = (i - 5) / 5
        rx = math.sqrt(max(0, 1 - f * f * .955)) * R
        ry, y = rx * INCL, cy + f * R * .93
        g = f'class="an" style="animation-delay:{-abs(f) * 1.1:.2f}s;transform-origin:{cx}px {y:.1f}px"'
        atras.append(f'<path {g} d="M{cx - rx:.1f} {y:.1f} A{rx:.1f} {ry:.1f} 0 0 1 {cx + rx:.1f} {y:.1f}" stroke-opacity=".22"/>')
        frente.append(f'<path {g} d="M{cx - rx:.1f} {y:.1f} A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f} {y:.1f}" stroke-opacity="{.95 - abs(f) * .4:.2f}"/>')
    pts = []
    for k in range(25):
        a = k / 24 * math.tau
        pts.append(f"{k / 24 * 100:.1f}%{{transform:translate({math.cos(a) * R * 1.08:.1f}px,{math.sin(a) * R * 1.08 * INCL:.1f}px);opacity:{.4 + .6 * (math.sin(a) * .5 + .5):.2f}}}")
    estilo = ("@keyframes an{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}.an{animation:an 3.4s ease-in-out infinite}"
              f"@keyframes or{{{''.join(pts)}}}.or{{transform:translate({R * .76:.1f}px,{R * .23:.1f}px);animation:or 9s linear infinite}}")
    return (f'<g fill="none" stroke="{CLARO}" stroke-width="1.7">{"".join(atras + frente)}</g>'
            f'<g class="or"><circle cx="{cx}" cy="{cy}" r="17" fill="{MORADO}" opacity=".18"/><circle cx="{cx}" cy="{cy}" r="8" fill="{MORADO}"/></g>'), estilo


# ---------- secciones ----------
def encabezado() -> str:
    """El nombre a todo lo ancho, con la esfera asomándose atrás."""
    W, H = 1200, 600
    bola, est = esfera(880, 372, 262)
    tam = 100 * (W - 2 * M - 34) / ancho("ZeroFuann", 100, "pesada")
    w = ancho("ZeroFuann", tam, "pesada")
    base = M + tam * .74
    return svg(W, H, f'<clipPath id="p"><rect width="{W}" height="{H}" rx="8"/></clipPath>' + panel(W, H) + f'<g clip-path="url(#p)">{bola}</g>'
               + texto("ZeroFuann", M - 4, base, tam, BLANCO, "pesada") + f'<circle cx="{M + w + 14:.1f}" cy="{base - 13:.1f}" r="13" fill="{MORADO}"/>'
               + texto("Escucho el problema,", M, 382, 38, BLANCO, "media") + texto("lo construyo con IA", M, 430, 38, BLANCO, "media")
               + texto("y lo llevo a producción.", M, 478, 38, GRIS, "media")
               + texto("Jose Juan Juarez Martinez", M, 556, 22, BLANCO, "media")
               + texto("Desarrollador full stack", M + ancho("Jose Juan Juarez Martinez", 22, "media") + 18, 556, 22, GRIS), est, "ZeroFuann")


def acceso(i: int, clave: str, t: str, nota: str) -> str:
    w = ancho_en_fila(4)
    return en_fila(i, 4, 104, w, panel(w, 104) + icono(clave, 24, 33, 38, CLARO) + texto(t, 80, 49, 23, BLANCO, "media") + texto(nota, 80, 76, 17.5, GRIS), t)


def sobre_mi() -> str:
    frase, _ = parrafo("Me gusta entender el problema antes de escribir una línea de código.", M, 100, 540, 52, BLANCO, 1.14, "pesada")
    y, out = 74, []
    for i, p in enumerate(["Soy desarrollador full stack y estudio Ingeniería en TICs en el Tecnológico de Misantla, Veracruz. Terminé mi residencia como full stack en Synesia Labs.",
                           "Desde 2024 hago sitios para negocios reales. Me siento con el cliente, entiendo cómo trabaja y entrego algo que su gente usa. Es la parte que más disfruto.",
                           "Uso Claude Code todos los días para avanzar más rápido, pero las decisiones y la revisión las hago yo.",
                           "Fuera del código: gym, finanzas personales y aprender algo nuevo cada semana."]):
        s, y = parrafo(p, 650, y, 506, 21.5, CLARO if i < 2 else GRIS)
        out.append(s)
        y += 17
    H = round(y)
    return svg(1200, H, panel(1200, H) + frase + "".join(out), titulo="Sobre mí")


def recorrido() -> str:
    c, est = camino([("2022", "Servicio social con bases de datos, y entro a Ingeniería en TICs"), ("2024", "Mi primer cliente, Grupo MANBAL, me busca"),
                     ("2025", "SystCo IA, mi tesis, y la certificación de Pega"), ("2026", "Residencia en Synesia Labs y lanzo Brío"), ("Hoy", "Abierto a oportunidades")], 146, tam=25, segundos=9)
    return svg(1200, 312, panel(1200, 312) + texto("Mi camino", M, 80, 34, BLANCO, "pesada") + c, est, "Mi camino")


def lista(i: int, t: str, filas: list) -> str:
    """Título y renglones: qué, dónde y cuándo."""
    w = ancho_en_fila(2)
    H = 116 + 78 * len(filas)
    out = [panel(w, H), texto(t, 32, 74, 34, BLANCO, "pesada")]
    for j, (a, b, c) in enumerate(filas):
        y = 104 + j * 78
        out.append(f'<path d="M32 {y} H{w - 32:g}" stroke="{LINEA}" stroke-width="1.5"/>' + texto(a, 32, y + 34, 22, BLANCO, "media")
                   + texto(b, 32, y + 60, 18.5, GRIS) + texto(c, w - 32 - ancho(c, 18.5), y + 34, 18.5, GRIS))
    return en_fila(i, 2, H, w, "".join(out), t)


def caso() -> str:
    """Un reporte real de una usuaria de Brío, de su mensaje a la solución publicada."""
    pasos = [("Me escriben", "“Iba a registrar mi comida y no me dejó poner empanadas de queso”"), ("Encuentro por qué", "No estaban en la base, y el buscador era muy estricto"),
             ("Lo arreglo", "28 alimentos más, y el buscador ya entiende “de” y “con”"), ("Lo publico", "El mismo día")]
    c, est = camino(pasos, 178, tam=25, segundos=8)
    sub = texto("Un caso real de Brío, mi app de salud", M, 112, 21, GRIS)
    return svg(1200, 362, panel(1200, 362) + texto("Así trabajo", M, 80, 34, BLANCO, "pesada") + sub + c, est, "Así trabajo")


def stack() -> str:
    """De arriba (lo que se ve) hacia abajo (con qué se hace), unido por una línea."""
    capas = [("Lo que se ve", [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind"), ("vuedotjs", "Vue"), ("vite", "Vite")]),
             ("Lo que lo mueve", [("supabase", "Supabase"), ("nodedotjs", "Node.js"), ("laravel", "Laravel"), ("python", "Python *"), ("n8n", "n8n *")]),
             ("Los datos", [("postgresql", "PostgreSQL"), ("sqlserver", "SQL Server *"), ("pandas", "pandas *")]),
             ("Con qué lo hago", [("claude", "Claude Code"), ("github", "Git y GitHub"), ("vercel", "Vercel")])]
    H, y0 = 122, 172
    out = [texto("Con qué trabajo", M, 80, 34, BLANCO, "pesada")]
    alto = y0 + H * len(capas) - 40
    out.append(f'<path d="M{M + 6} {y0} V{y0 + H * (len(capas) - 1)}" stroke="{LINEA}" stroke-width="2"/>')
    for i, (t, items) in enumerate(capas):
        y = y0 + i * H
        out.append(f'<circle cx="{M + 6}" cy="{y}" r="5.5" fill="{NEGRO}" stroke="{GRIS}" stroke-width="2"/>' + texto(t, M + 34, y + 7, 22, BLANCO, "media"))
        for j, (n, nombre) in enumerate(items):
            cx = 390 + j * 172
            aprende = nombre.endswith("*")
            nombre = nombre.rstrip(" *")
            w = ancho(nombre, 18.5)
            out.append(icono(n, cx - 21, y - 36, 42) + texto(nombre, cx - w / 2, y + 36, 18.5, GRIS))
            if aprende:
                out.append(f'<circle cx="{cx + 30}" cy="{y - 34}" r="5" fill="{MORADO}"/>')
    out.append(f'<circle class="ba" cx="{M + 6}" cy="{y0}" r="6.5" fill="{MORADO}"/>')
    ye = 80
    w = ancho("aprendiendo", 18)
    out.append(f'<circle cx="{1156 - w - 14:.1f}" cy="{ye - 6}" r="5" fill="{MORADO}"/>' + texto("aprendiendo", 1156 - w, ye, 18, GRIS))
    est = f"@keyframes ba{{0%,6%{{transform:none}}86%,100%{{transform:translateY({H * 3}px)}}}}.ba{{animation:ba 7s cubic-bezier(.45,0,.55,1) infinite}}"
    return svg(1200, alto, panel(1200, alto) + "".join(out), est, "Stack")


def contacto() -> str:
    """El único panel claro, para que no se pase de largo."""
    return svg(1200, 230, f'<rect width="1200" height="230" rx="8" fill="{BLANCO}"/>' + texto("¿Tienes un problema que resolver?", M, 102, 46, NEGRO, "pesada")
               + texto("josejuanjuarezmartinez28@gmail.com", M, 168, 28, "#55555c", "media")
               + f'<circle cx="1122" cy="115" r="34" fill="{MORADO}"/><path d="M1110 127 l24 -24 M1116 103 h18 v18" fill="none" stroke="{NEGRO}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>', titulo="Escríbeme")


ACCESOS = [("portafolio", "Portafolio", "todo mi trabajo"), ("cv", "CV", "PDF, 1 página"), ("linkedin", "LinkedIn", "conectemos"), ("correo", "Correo", "escríbeme")]
EXPERIENCIA = [("Desarrollador full stack", "Synesia Labs, residencia profesional", "ago a dic 2026"), ("Desarrollador web freelance", "5 negocios, de la primera reunión a publicarlo", "2024 a hoy"),
               ("Bases de datos", "Jurisdicción Sanitaria IV, servicio social", "2022"), ("InnovaTecNM, etapa local", "Participación con SystCo IA", "2026")]
CERTIFICADOS = [("Pega Business Architect", "Pegasystems", "2025"), ("Claude Code 101", "Anthropic", "2026"), ("Claude Platform 101", "Anthropic", "2026"), ("HCIA-IoT V3.0, curso", "Huawei", "2026")]


def main() -> None:
    piezas = {"encabezado": encabezado(), "sobre-mi": sobre_mi(), "recorrido": recorrido(), "caso": caso(), "stack": stack(), "contacto": contacto(),
              "experiencia": lista(0, "Experiencia", EXPERIENCIA), "certificados": lista(1, "Certificaciones", CERTIFICADOS)}
    piezas |= {f"acceso-{a[0]}": acceso(i, *a) for i, a in enumerate(ACCESOS)}
    ASSETS.mkdir(exist_ok=True)
    for nombre, contenido in piezas.items():
        (ASSETS / f"{nombre}.svg").write_text(contenido)
    print("listo:", len(piezas), "SVG en", ASSETS)


if __name__ == "__main__":
    main()
