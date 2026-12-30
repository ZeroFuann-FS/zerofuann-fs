"""Genera las imágenes SVG del README de perfil.

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

Mismos colores y letra que Alix, mi asistente: negro, grises y el morado solo en los puntos.
El texto se convierte en trazos (Inter Display, licencia OFL), así se ve igual en cualquier navegador.
"""
import base64
import html
import math
import re
from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent / "assets"
NEGRO, LINEA, GRIS, CLARO, BLANCO, MORADO = "#0a0a0b", "#2b2b2e", "#8e8e93", "#b4b4ba", "#f4f4f5", "#a78bfa"
M = 44  # margen de los paneles


# ---------- texto a trazos ----------
@lru_cache(None)
def fuente(peso: str):
    t = TTFont(AQUI / "fuentes" / f"inter-display-{peso}.woff2")
    return t.getGlyphSet(), t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm


def ancho(s: str, tam: float, peso="regular") -> float:
    _, cm, hm, upm = fuente(peso)
    return sum(hm[cm[ord(c)]][0] for c in s) * tam / upm


def texto(s: str, x: float, y: float, tam: float, color=BLANCO, peso="regular") -> str:
    """Texto como <path>. y es la línea base."""
    gs, cm, hm, upm = fuente(peso)
    k, pen = tam / upm, SVGPathPen(gs, ntos=lambda n: f"{n:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = cm[ord(c)]
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += hm[g][0] * k
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def parrafo(s: str, x: float, y: float, w: float, tam: float, color=GRIS, alto=1.42) -> tuple[str, float]:
    """Texto en varios renglones. Regresa los trazos y la y donde seguiría el próximo."""
    out, linea = [], ""
    for p in s.split() + [None]:
        if p is None or (linea and ancho(f"{linea} {p}", tam) > w):
            out.append(texto(linea, x, y, tam, color))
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


def captura(nombre: str, x: float, y: float, w: float, h: float) -> str:
    dato = base64.b64encode((AQUI / "capturas" / f"{nombre}.jpg").read_bytes()).decode()
    return (f'<clipPath id="i"><rect x="{x}" y="{y}" width="{w:g}" height="{h:g}" rx="5"/></clipPath>'
            f'<image href="data:image/jpeg;base64,{dato}" x="{x}" y="{y}" width="{w:g}" height="{h:g}" preserveAspectRatio="xMidYMin slice" clip-path="url(#i)"/>'
            f'<rect x="{x}" y="{y}" width="{w:g}" height="{h:g}" rx="5" fill="none" stroke="{LINEA}" stroke-width="1.5"/>')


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
        out.append(f'<circle cx="{px:.1f}" cy="{y}" r="5.5" fill="{NEGRO}" stroke="{GRIS}" stroke-width="2"/>' + texto(t, px - 6, y + 38, tam, BLANCO, "medium"))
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
    bola, est = esfera(965, 210, 138)
    w = ancho("ZeroFuann", 92, "light")
    return svg(1200, 420, panel(1200, 420) + bola + texto("ZeroFuann", M, 162, 92, BLANCO, "light")
               + f'<circle cx="{M + w + 13:.1f}" cy="155" r="8" fill="{MORADO}"/>'
               + texto("Escucho el problema, lo construyo con IA", M + 3, 226, 29, BLANCO, "light")
               + texto("y lo llevo a producción.", M + 3, 264, 29, CLARO, "light")
               + texto("Jose Juan Juarez Martinez", M + 3, 342, 21, BLANCO, "medium")
               + texto("Desarrollador full stack, abierto a oportunidades", M + 3, 371, 21, GRIS), est, "ZeroFuann")


def titulo(t: str, color: str) -> str:
    return svg(1200, 56, texto(t, 0, 40, 34, color, "medium"), titulo=t)


def acceso(i: int, clave: str, t: str, nota: str) -> str:
    w = ancho_en_fila(4)
    return en_fila(i, 4, 104, w, panel(w, 104) + icono(clave, 24, 33, 38, CLARO) + texto(t, 80, 49, 23, BLANCO, "medium") + texto(nota, 80, 76, 17.5, GRIS), t)


def sobre_mi() -> str:
    c, est = camino([("2022", "Entro a Ingeniería en TICs"), ("2024", "Me busca mi primer cliente, Grupo MANBAL"), ("2025", "Entrego su sitio, con cotizador en línea"),
                     ("Ago a dic 2026", "Full stack en Synesia Labs, mi residencia"), ("Hoy", "Abierto a oportunidades")], 214)
    datos = [("5", "negocios como clientes freelance"), ("De punta a punta", "diseño, código, datos y publicarlo"), ("Pega", "Business Architect certificado")]
    pie = f'<path d="M{M} 344 H{1200 - M}" stroke="{LINEA}" stroke-width="1.5"/>'
    for i, (a, b) in enumerate(datos):
        x = M + i * 371
        pie += texto(a, x, 400, 34, BLANCO, "light") + texto(b, x, 432, 19, GRIS)
    intro, _ = parrafo("Me gusta tomar un problema real, entenderlo con quien lo vive y convertirlo en software que se usa todos los días.", M, 74, 1040, 29, BLANCO, 1.35)
    return svg(1200, 470, panel(1200, 470) + intro + c + pie, est, "Sobre mí")


def como_trabajo() -> str:
    pasos = [("Escucho", "a quien vive el problema"), ("Defino", "la arquitectura y las decisiones"), ("Construyo", "más rápido, con Claude Code"),
             ("Reviso", "todo lo que se sube"), ("Publico", "y le doy mantenimiento")]
    c, est = camino(pasos, 76, tam=24)
    fin = M + 6 + 1112 / 5 * 4
    vuelta = (f'<path d="M{fin:.1f} 196 V228 a14 14 0 0 1 -14 14 H{M + 20} a14 14 0 0 1 -14 -14 V202" fill="none" stroke="{LINEA}" stroke-width="2" stroke-dasharray="3 7" stroke-linecap="round"/>'
              f'<path d="M{M} 208 l6 -8 6 8" fill="none" stroke="{GRIS}" stroke-width="2" stroke-linecap="round"/>')
    t = "y vuelvo a escuchar a quien lo usa"
    w = ancho(t, 19)
    mx = (M + fin) / 2
    vuelta += f'<rect x="{mx - w / 2 - 16:.1f}" y="230" width="{w + 32:.1f}" height="26" fill="{NEGRO}"/>' + texto(t, mx - w / 2, 248, 19, CLARO)
    return svg(1200, 284, panel(1200, 284) + c + vuelta, est, "Cómo trabajo")


def proyecto(p: dict) -> str:
    t, y = parrafo(p["desc"], M, 142, 486, 22)
    c, est = camino(p["pasos"], 366, tam=20)
    ic = "".join(icono(n, M + j * 46, 250, 28, CLARO) for j, n in enumerate(p["tec"]))
    return svg(1200, 436, panel(1200, 436) + texto(p["nombre"], M, 96, 48, BLANCO, "light") + t + ic + captura(p["img"], 596, 40, 560, 268)
               + c + flecha(1140, 402), est, p["nombre"])


def cliente(i: int, n: int, p: tuple) -> str:
    w = ancho_en_fila(n)
    h = (w - 32) * .47
    _, nombre, desc = p
    k = 1 if n == 2 else .9
    alto = h + 16 + 92
    return en_fila(i, n, alto, w, panel(w, alto) + captura(p[0], 16, 16, w - 32, h) + texto(nombre, 20, h + 56, 25 * k, BLANCO, "medium")
                   + texto(desc, 20, h + 84, 18.5 * k + .6, GRIS) + flecha(w - 36, h + 54), nombre)


def stack() -> str:
    """De arriba (lo que se ve) hacia abajo (con qué se hace), unido por una línea."""
    capas = [("Lo que se ve", [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind"), ("vuedotjs", "Vue"), ("vite", "Vite")]),
             ("Lo que lo mueve", [("supabase", "Supabase"), ("nodedotjs", "Node.js"), ("laravel", "Laravel"), ("python", "Python *"), ("n8n", "n8n *")]),
             ("Los datos", [("postgresql", "PostgreSQL"), ("sqlserver", "SQL Server *"), ("pandas", "pandas *")]),
             ("Con qué lo hago", [("claude", "Claude Code"), ("github", "Git y GitHub"), ("vercel", "Vercel")])]
    H, out = 122, []
    alto = M + H * len(capas) + 40
    out.append(f'<path d="M{M + 6} 92 V{92 + H * (len(capas) - 1)}" stroke="{LINEA}" stroke-width="2"/>')
    for i, (t, items) in enumerate(capas):
        y = 92 + i * H
        out.append(f'<circle cx="{M + 6}" cy="{y}" r="5.5" fill="{NEGRO}" stroke="{GRIS}" stroke-width="2"/>' + texto(t, M + 34, y + 7, 22, BLANCO, "medium"))
        for j, (n, nombre) in enumerate(items):
            cx = 390 + j * 172
            aprende = nombre.endswith("*")
            nombre = nombre.rstrip(" *")
            w = ancho(nombre, 18.5)
            out.append(icono(n, cx - 21, y - 36, 42) + texto(nombre, cx - w / 2, y + 36, 18.5, GRIS))
            if aprende:
                out.append(f'<circle cx="{cx + 30}" cy="{y - 34}" r="5" fill="{MORADO}"/>')
    out.append(f'<circle class="ba" cx="{M + 6}" cy="92" r="6.5" fill="{MORADO}"/>')
    ye = alto - 26
    w = ancho("aprendiendo", 18)
    out.append(f'<circle cx="{1156 - w - 14:.1f}" cy="{ye - 6}" r="5" fill="{MORADO}"/>' + texto("aprendiendo", 1156 - w, ye, 18, GRIS))
    est = f"@keyframes ba{{0%,6%{{transform:none}}86%,100%{{transform:translateY({H * 3}px)}}}}.ba{{animation:ba 7s cubic-bezier(.45,0,.55,1) infinite}}"
    return svg(1200, alto, panel(1200, alto) + "".join(out), est, "Stack")


def recurso(i: int, ic: str, t: str, desc: str) -> str:
    w = ancho_en_fila(4)
    return en_fila(i, 4, 190, w, panel(w, 190) + icono(ic, 24, 28, 36, CLARO) + texto(t, 24, 110, 23, BLANCO, "medium")
                   + parrafo(desc, 24, 141, w - 46, 18)[0] + flecha(w - 40, 44), t)


ACCESOS = [("portafolio", "Portafolio", "todo mi trabajo"), ("cv", "CV", "PDF, 1 página"), ("linkedin", "LinkedIn", "conectemos"), ("correo", "Correo", "escríbeme")]
PROYECTOS = {
    "brio": {"nombre": "Brío", "img": "brio-laptop", "tec": ["react", "typescript", "supabase"],
             "desc": "Comida, gym, hábitos y metas en una sola app. La hice para mí y la uso todos los días.",
             "pasos": [("Registras", ""), ("Se guarda sin internet", ""), ("Se sincroniza", ""), ("Te avisa", "")]},
    "conciliador": {"nombre": "Conciliador", "img": "conciliador", "tec": ["python", "pandas", "sqlserver", "n8n"],
                    "desc": "Compara los papeles de una importación contra lo que llegó al almacén y avisa qué no cuadra.",
                    "pasos": [("3 documentos", ""), ("4 reglas", ""), ("Diferencias", ""), ("Reporte en Excel", "")]},
    "systco": {"nombre": "SystCo IA", "img": "systco", "tec": ["vuedotjs", "vite", "laravel"],
               "desc": "Cobro automático para estacionamientos pequeños. Es mi proyecto de tesis, en equipo.",
               "pasos": [("La cámara ve el auto", ""), ("Lee la placa", ""), ("Calcula el cobro", ""), ("Ticket con QR", "")]},
    "nexus": {"nombre": "Nexus-TIC", "img": "nexus", "tec": ["react", "typescript"],
              "desc": "Ayuda a estudiantes a encontrar empresa para su residencia, con chat y voz.",
              "pasos": [("Respondes el chat", ""), ("Compara tu perfil", ""), ("Empresas para ti", "")]},
}
CLIENTES = [[("alitas", "Alitas Lita", "Pedidos por WhatsApp y panel de ventas"), ("lupac", "Lupac Industrial", "Catálogo de maquinaria")],
            [("minea", "Minea Company", "Tienda de dulces artesanales"), ("fana", "FANA", "Ingeniería vial"), ("manbal", "Grupo MANBAL", "Topografía con cotizador")]]
RECURSOS = [("react", "react", "Portafolio React", "Plantilla gratis, en dos idiomas"), ("html", "html5", "Portafolio HTML", "Plantilla gratis, sin frameworks"),
            ("terminal", "terminal", "Mi terminal", "kitty y scripts en Python"), ("escritorio", "escritorio", "Mi escritorio", "Widgets y fondo para KDE Plasma")]
TITULOS = {"sobre-mi": "Sobre mí", "proyectos": "Proyectos", "clientes": "Clientes", "trabajo": "Cómo trabajo", "stack": "Stack", "recursos": "Repos que puedes usar"}


def main() -> None:
    piezas = {"encabezado": encabezado(), "sobre-mi": sobre_mi(), "trabajo": como_trabajo(), "stack": stack()}
    piezas |= {f"titulo-{k}-{tema}": titulo(t, color) for k, t in TITULOS.items() for tema, color in (("dark", BLANCO), ("light", NEGRO))}
    piezas |= {f"acceso-{a[0]}": acceso(i, *a) for i, a in enumerate(ACCESOS)}
    piezas |= {f"proyecto-{k}": proyecto(p) for k, p in PROYECTOS.items()}
    piezas |= {f"cliente-{p[0]}": cliente(i, len(fila), p) for fila in CLIENTES for i, p in enumerate(fila)}
    piezas |= {f"recurso-{r[0]}": recurso(i, *r[1:]) for i, r in enumerate(RECURSOS)}
    ASSETS.mkdir(exist_ok=True)
    for nombre, contenido in piezas.items():
        (ASSETS / f"{nombre}.svg").write_text(contenido)
    print("listo:", len(piezas), "SVG en", ASSETS)


if __name__ == "__main__":
    main()
