"""Genera las imágenes SVG del README de perfil, en modo oscuro y claro.

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

Sin cajas: líneas finas, negro y grises, y el morado solo en los puntos.
El texto se convierte en trazos (Archivo y JetBrains Mono, licencia OFL), así se ve igual en cualquier navegador.
"""
import base64
import math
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
LINEA, GRIS, BLANCO, MORADO = "#2f2f34", "#97979f", "#f4f4f5", "#a78bfa"
PLATA = "#b9b9c0"  # íconos
CLARO = {PLATA: "#4a4a52", LINEA: "#d8d8dc", GRIS: "#63636b", BLANCO: "#0a0a0b", MORADO: "#7c3aed"}  # los mismos papeles en modo claro


# ---------- letra ----------
LETRAS = {"pesada": ("archivo", {"wght": 800, "wdth": 118}), "media": ("archivo", {"wght": 650, "wdth": 104}),
          "normal": ("archivo", {"wght": 400, "wdth": 100}), "mono": ("jetbrains-mono", {"wght": 500}),
          "logo": ("unbounded", {"wght": 800})}


@lru_cache(None)
def fuente(peso: str):
    archivo, ejes = LETRAS[peso]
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


def en_fila(i: int, n: int, h: float, w: float, cuerpo: str, titulo: str) -> str:
    """Pieza i de n en un renglón: el espacio entre piezas va dentro de la imagen, así llenan justo el 100 %."""
    total = 1200 / n
    return svg(total, h, cuerpo, titulo=titulo, x0=-i * (total - w) / (n - 1))


def raya(y: float, x1=0.0, x2=1200.0) -> str:
    return f'<path d="M{x1:g} {y:g} H{x2:g}" stroke="{LINEA}" stroke-width="1.5"/>'


def captura(nombre: str, x: float, y: float, w: float, h: float) -> str:
    dato = base64.b64encode((AQUI / "capturas" / f"{nombre}.jpg").read_bytes()).decode()
    return (f'<clipPath id="i"><rect x="{x}" y="{y}" width="{w:g}" height="{h:g}" rx="8"/></clipPath>'
            f'<image href="data:image/jpeg;base64,{dato}" x="{x}" y="{y}" width="{w:g}" height="{h:g}" preserveAspectRatio="xMidYMin slice" clip-path="url(#i)"/>'
            f'<rect x="{x}" y="{y}" width="{w:g}" height="{h:g}" rx="8" fill="none" stroke="{LINEA}" stroke-width="1.5"/>')


# Dibujos propios para lo que no tiene logo libre (cuadro de 24, solo línea)
DIBUJOS = {
    "estudio": "M2 9l10-5 10 5-10 5zM6 11.2V16c0 1.6 2.7 3 6 3s6-1.4 6-3v-4.8M22 9v6",
    "clientes": "M4 10v10h16V10M3 10l2-6h14l2 6a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0M10 20v-5h4v5",
    "codigo": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
    "sqlserver": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "portafolio": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
    "cv": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "correo": "M3 5h18v14H3zM3 6l9 7 9-7",
    "linkedin": "M5.5 3h13A2.5 2.5 0 0 1 21 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 18.5v-13A2.5 2.5 0 0 1 5.5 3zM7.7 10.7v6M7.7 7.5v.1M11.4 16.7v-6M11.4 13.2c0-1.6 1-2.5 2.5-2.5s2.4.9 2.4 2.5v3.5",
}


def icono(nombre: str, x: float, y: float, tam: float, color=PLATA) -> str:
    k = f'transform="translate({x:.1f} {y:.1f}) scale({tam / 24:.4f})"'
    if nombre in DIBUJOS:
        return f'<path {k} d="{DIBUJOS[nombre]}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    d = re.search(r' d="([^"]+)"', (AQUI / "iconos" / f"{nombre}.svg").read_text()).group(1)
    return f'<path {k} d="{d}" fill="{color}"/>'


def flecha(x: float, y: float, a=17.0) -> str:
    return f'<path d="M{x} {y} l{a} {-a} M{x + a * .25} {y - a} h{a * .75} v{a * .75}" fill="none" stroke="{GRIS}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'


# ---------- secciones ----------
def esfera(cx: float, cy: float, R: float) -> tuple[str, str]:
    """Alix en chiquito: anillos que respiran y su punto morado dando la vuelta."""
    INCL, atras, frente = 0.30, [], []
    for i in range(9):
        f = (i - 4) / 4
        rx, y = math.sqrt(max(0, 1 - f * f * .95)) * R, cy + f * R * .92
        ry = rx * INCL
        g = f'class="an" style="animation-delay:{-abs(f) * 1.1:.2f}s;transform-origin:{cx}px {y:.1f}px"'
        atras.append(f'<path {g} d="M{cx - rx:.1f} {y:.1f} A{rx:.1f} {ry:.1f} 0 0 1 {cx + rx:.1f} {y:.1f}" stroke-opacity=".25"/>')
        frente.append(f'<path {g} d="M{cx - rx:.1f} {y:.1f} A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f} {y:.1f}"/>')
    pts = "".join(f"{k / .24:.1f}%{{transform:translate({math.cos(k / 24 * math.tau) * R * 1.12:.1f}px,{math.sin(k / 24 * math.tau) * R * 1.12 * INCL:.1f}px)}}" for k in range(25))
    est = ("@keyframes an{0%,100%{transform:scale(1)}50%{transform:scale(1.08)}}.an{animation:an 3.2s ease-in-out infinite}"
           f"@keyframes or{{{pts}}}.or{{transform:translate({R * .8:.1f}px,{R * .24:.1f}px);animation:or 8s linear infinite}}")
    return f'<g fill="none" stroke="{PLATA}" stroke-width="1.8">{"".join(atras + frente)}</g><circle class="or" cx="{cx}" cy="{cy}" r="7" fill="{MORADO}"/>', est


Z_LOGO = "M15 15h24.5a5.5 5.5 0 0 1 4.4 8.8L27.5 41H44v8H15v-5.5L32.7 23H15z"  # la Z del logo (cuadro de 64)


def encabezado() -> str:
    """El logo de siempre a la izquierda y Alix a la derecha, con lo que estoy haciendo."""
    T, x0, y0 = 104, 0, 30
    k, r, tam, base = T / 64, T * 4.5 / 64, T * .62, y0 + T * .786
    letras, cx = [], x0 + T * .74
    for i, l in enumerate("eroFuann"):
        letras.append(f'<g class="le" style="animation-delay:{1 + i * .055:.3f}s">{texto(l, cx, base, tam, BLANCO, "logo")}</g>')
        cx += ancho(l, tam, "logo") - tam * .04
    ini, fin = x0 + T * 51.5 / 64, cx + r + 4
    bola, est = esfera(798, 155, 92)
    est += ("@keyframes cae{0%{transform:translateY(-230px);opacity:0}45%{transform:none;opacity:1}62%{transform:translateY(-26px)}78%{transform:none}88%{transform:translateY(-7px)}100%{transform:none}}"
            "@keyframes le{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
            f"@keyframes pu{{from{{transform:translateX({ini - fin:.1f}px)}}to{{transform:none}}}}@keyframes en{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}"
            ".cubo{animation:cae 1s cubic-bezier(.3,.7,.4,1) both}.le{animation:le .45s cubic-bezier(.2,.8,.2,1) both}.pu{animation:pu .55s cubic-bezier(.6,0,.2,1) 1s both}.en{animation:en .6s ease-out both}")
    datos = "".join(f'<g class="en" style="animation-delay:{1.9 + i * .15:.2f}s">{texto(a, 936, 74 + i * 66, 16, GRIS, "mono")}{texto(b, 936, 100 + i * 66, 20.5, BLANCO, "media")}</g>'
                    for i, (a, b) in enumerate([("ahora", "abierto a oportunidades"), ("hago", "apps web completas"), ("me enfoco en", "productos con IA")]))
    return svg(1200, 306, f'<g class="cubo"><rect x="{x0}" y="{y0}" width="{T}" height="{T}" rx="{15 * k:.1f}" fill="#0b0a10"/>'
               f'<path transform="translate({x0} {y0}) scale({k:.4f})" d="{Z_LOGO}" fill="#f1eff8"/></g>' + "".join(letras)
               # lo que cae sobre el cuadro va siempre claro, para que se lea también en modo claro
               + f'<clipPath id="q"><rect x="{x0}" y="{y0}" width="{T}" height="{T}" rx="{15 * k:.1f}"/></clipPath><g clip-path="url(#q)">{letras[0].replace(BLANCO, "#f1eff8")}</g>'
               + f'<circle class="pu" cx="{fin:.1f}" cy="{y0 + T * 45 / 64:.1f}" r="{r:.1f}" fill="{MORADO}"/>'
               + f'<g class="en" style="animation-delay:1.5s">{texto("Jose Juan Juarez Martinez", 0, 204, 32, BLANCO, "media")}</g>'
               + f'<g class="en" style="animation-delay:1.65s">{texto("Escucho el problema, lo construyo con IA", 0, 246, 23, GRIS)}{texto("y lo llevo a producción.", 0, 277, 23, GRIS)}</g>'
               + f'<path d="M664 34 V276" stroke="{LINEA}" stroke-width="1.5"/>' + bola + datos, est, "ZeroFuann")


def titulo(t: str) -> str:
    fin = ancho(t, 32, "pesada") + 26
    return svg(1200, 76, texto(t, 0, 50, 32, BLANCO, "pesada") + raya(39, fin, 1180) + f'<circle cx="1193" cy="39" r="6" fill="{MORADO}"/>', titulo=t)


def enlace(i: int, clave: str, t: str, nota: str) -> str:
    """Medio renglón: ícono, nombre y a qué te lleva."""
    return en_fila(i, 2, 96, 576, raya(95, 0, 576) + icono(clave, 2, 27, 42) + texto(t, 66, 45, 25, BLANCO, "media") + texto(nota, 66, 73, 19, GRIS) + flecha(548, 57, 18), t)


def titulo_medio(i: int, t: str) -> str:
    return en_fila(i, 2, 84, 576, texto(t, 0, 52, 32, BLANCO, "pesada") + raya(83, 0, 576), t)


def mezcla(t: str, x0: float, y: float, w: float, tam: float) -> tuple[str, float]:
    """Párrafo en gris con lo importante en blanco: las palabras que empiezan con *."""
    x, out = x0, []
    for p in t.split():
        fuerte, p = p.startswith("*"), p.lstrip("*")
        peso = "media" if fuerte else "normal"
        a = ancho(p, tam, peso)
        if x + a > x0 + w:
            x, y = x0, y + tam * 1.5
        out.append(texto(p, x, y, tam, BLANCO if fuerte else GRIS, peso))
        x += a + tam * .27
    return "".join(out), y


def sobre_mi() -> str:
    """Tres columnas cortas con su ícono."""
    cols = [("estudio", "Estudio *Ingeniería *en *TICs en el Tecnológico de Misantla y terminé mi *residencia *full *stack en Synesia Labs."),
            ("clientes", "Desde 2024 hago sitios para *negocios *reales. Me siento con el cliente, entiendo cómo trabaja y entrego *algo *que *su *gente *usa."),
            ("codigo", "Trabajo con *herramientas *de *IA todos los días para ir más rápido, pero *las *decisiones *las *tomo *yo. Fuera del código: gym y finanzas personales.")]
    out, fin = [], 0
    for i, (n, t) in enumerate(cols):
        x = i * 420
        s, y = mezcla(t, x, 88, 360, 23)
        out.append(icono(n, x, 8, 38) + s)
        fin = max(fin, y)
    return svg(1200, round(fin + 24), "".join(out), titulo="Sobre mí")


def proyecto(p: dict, al_reves: bool) -> str:
    """Texto y captura; se intercalan de lado."""
    x, xi = (690, 1) if al_reves else (0, 590)
    t, _ = parrafo(p["desc"], x, 184, 500, 23)
    ic = "".join(icono(n, x + j * 50, 272, 31) for j, n in enumerate(p["tec"]))
    return svg(1200, 364, texto(p["tipo"], x, 70, 18, GRIS, "mono") + texto(p["nombre"], x, 130, 48, BLANCO, "pesada") + t + ic
               + flecha(x + 482, 298) + captura(p["img"], xi, 22, 609, 312), titulo=p["nombre"])


def stack() -> str:
    """Tres órbitas: al centro lo de diario, afuera lo que estoy aprendiendo."""
    cx, cy, W, H = 600, 262, 1200, 540
    orbitas = [("a diario", 240, 92, {140: ("react", "React"), 192: ("typescript", "TypeScript"), 243: ("tailwindcss", "Tailwind"), 297: ("supabase", "Supabase"), 348: ("vercel", "Vercel"), 40: ("claude", "Claude Code")}),
               ("seguido", 415, 164, {145: ("vuedotjs", "Vue"), 196: ("vite", "Vite"), 242: ("nodedotjs", "Node.js"), 298: ("postgresql", "PostgreSQL"), 344: ("laravel", "Laravel"), 35: ("github", "GitHub")}),
               ("aprendiendo", 556, 232, {158: ("python", "Python"), 214: ("pandas", "pandas"), 326: ("sqlserver", "SQL Server"), 22: ("n8n", "n8n")})]
    lineas, huecos, out, est = [], [], [], ""
    for i, (t, rx, ry, cosas) in enumerate(orbitas):
        lineas.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{LINEA}" stroke-width="1.8"/>')
        w = ancho(t, 18)
        huecos.append(f'<rect x="{cx - w / 2 - 14:.1f}" y="{cy + ry - 14}" width="{w + 28:.1f}" height="28"/>')
        out.append(texto(t, cx - w / 2, cy + ry + 6, 18, GRIS))
        for g, (n, nombre) in cosas.items():
            x, y = cx + rx * math.cos(math.radians(g)), cy + ry * math.sin(math.radians(g))
            wn = ancho(nombre, 17.5)
            huecos.append(f'<rect x="{x - max(wn, 48) / 2 - 9:.1f}" y="{y - 32:.1f}" width="{max(wn, 48) + 18:.1f}" height="74" rx="14"/>')
            out.append(icono(n, x - 21, y - 26, 42) + texto(nombre, x - wn / 2, y + 36, 17.5, GRIS))
        pts = "".join(f"{q / .36:.1f}%{{transform:translate({rx * math.cos(q / 36 * math.tau):.1f}px,{ry * math.sin(q / 36 * math.tau):.1f}px)}}" for q in range(37))
        est += f"@keyframes o{i}{{{pts}}}.o{i}{{transform:translate({rx * math.cos(1.1):.1f}px,{ry * math.sin(1.1):.1f}px);animation:o{i} {16 + i * 9}s linear infinite}}"
        lineas.append(f'<circle class="o{i}" cx="{cx}" cy="{cy}" r="{5 + i * .8}" fill="{MORADO}"/>')
    return svg(W, H, f'<mask id="m"><rect width="{W}" height="{H}" fill="#fff"/><g fill="#000">{"".join(huecos)}</g></mask><g mask="url(#m)">{"".join(lineas)}</g>' + "".join(out), est, "Stack")


ENLACES = [("portafolio", "Portafolio", "zerofuann.vercel.app"), ("cv", "CV", "PDF, una página"), ("linkedin", "LinkedIn", "Jose Juan Juarez Martinez"),
           ("instagram", "Instagram", "@zerofuann.dev"), ("correo", "Correo", "josejuanjuarezmartinez28@gmail.com"), ("youtube", "YouTube", "@zerofuann-dev")]
TITULOS = {"sobre-mi": "Sobre mí", "proyectos": "Proyectos", "stack": "Con qué trabajo"}
PROYECTOS = {
    "brio": {"nombre": "Brío", "tipo": "proyecto propio", "img": "brio-laptop", "tec": ["react", "typescript", "supabase"],
             "desc": "Comida, gym, hábitos y metas en una sola app. La hice para mí y la uso todos los días."},
    "conciliador": {"nombre": "Conciliador", "tipo": "datos y automatización", "img": "conciliador", "tec": ["python", "pandas", "sqlserver", "n8n"],
                    "desc": "Compara los papeles de una importación contra lo que llegó y avisa qué no cuadra."},
    "alitas": {"nombre": "Alitas Lita", "tipo": "cliente", "img": "alitas", "tec": ["react", "typescript", "supabase"],
               "desc": "Pedidos por WhatsApp y un panel con ventas, gastos y promos para su negocio."},
}


def main() -> None:
    piezas = {"encabezado": encabezado(), "sobre-mi": sobre_mi(), "stack": stack()}
    piezas |= {f"titulo-{k}": titulo(t) for k, t in TITULOS.items()}
    piezas |= {f"titulo-{k}": titulo_medio(i, t) for i, (k, t) in enumerate((("contacto", "Contáctame"), ("redes", "Sígueme")))}
    piezas |= {f"enlace-{e[0]}": enlace(i % 2, *e) for i, e in enumerate(ENLACES)}
    piezas |= {f"proyecto-{k}": proyecto(p, i % 2 == 1) for i, (k, p) in enumerate(PROYECTOS.items())}
    ASSETS.mkdir(exist_ok=True)
    for nombre, oscuro in piezas.items():
        (ASSETS / f"{nombre}-dark.svg").write_text(oscuro)
        (ASSETS / f"{nombre}-light.svg").write_text(re.sub("|".join(CLARO), lambda m: CLARO[m[0]], oscuro))
    print("listo:", len(piezas) * 2, "SVG en", ASSETS)


if __name__ == "__main__":
    main()
