"""Genera las imágenes SVG del README de perfil (modo oscuro y claro).

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

El texto se convierte en trazos con las fuentes del portafolio (Unbounded, Instrument Sans y JetBrains Mono,
licencia OFL), así se ve igual en cualquier navegador. Salida: assets/*.svg
"""
import base64
import html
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
FUENTES = {"display": "unbounded", "sans": "instrument-sans", "mono": "jetbrains-mono"}


# ---------- texto a trazos ----------
@lru_cache(None)
def fuente(nombre: str, peso: int):
    t = TTFont(AQUI / "fuentes" / f"{FUENTES[nombre]}-latin-wght-normal.woff2")
    eje = t["fvar"].axes[0]
    t = instancer.instantiateVariableFont(t, {"wght": max(eje.minValue, min(eje.maxValue, peso))})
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


def encabezado(c: dict) -> str:
    T, x0, y0 = 92, 2, 26
    base = y0 + T * 0.786
    tam = T * 0.62
    letras, cuerpo_letras, cx = "eroFuann", [], x0 + T * 0.74
    for i, l in enumerate(letras):
        cuerpo_letras.append(f'<g class="le" style="animation-delay:{1.0 + i * .055:.3f}s">'
                             f'{texto(l, cx, base, tam, c["tx"], "display", 800)}</g>')
        cx += ancho(l, "display", 800, tam) - tam * .04
    r = T * 4.5 / 64
    punto_ini, punto_fin = x0 + T * 51.5 / 64, cx + r + 4
    y_punto = y0 + T * 45 / 64
    k = T / 64
    der = 770
    filas = [("ahora", "residencia en Synesia Labs"), ("construyo", "Brío, app de salud"), ("stack", "React, TypeScript, Supabase"),
             ("meta", "Forward Deployed Engineer")]
    col = [f'<path d="M{der - 30} 30 V{30 + 52 * len(filas) - 18}" stroke="{c["ln"]}" stroke-width="1.5"/>']
    for i, (a, b) in enumerate(filas):
        y = 52 + i * 52
        col.append(f'<g class="fi" style="animation-delay:{1.9 + i * .12:.2f}s">'
                   f'{texto(a, der, y, 15, c["mu"], "mono", 500)}{texto(b, der + 120, y, 17, c["tx"], "sans", 500)}</g>')
    estilo = (
        "@keyframes cae{0%{transform:translateY(-230px);opacity:0}45%{transform:translateY(0);opacity:1}62%{transform:translateY(-26px)}"
        "78%{transform:translateY(0)}88%{transform:translateY(-7px)}100%{transform:translateY(0)}}"
        "@keyframes letra{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
        f"@keyframes punto{{from{{transform:translateX(0)}}to{{transform:translateX({punto_fin - punto_ini:.1f}px)}}}}"
        "@keyframes sube{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
        ".cubo{animation:cae 1s cubic-bezier(.3,.7,.4,1) both}"
        ".le{opacity:0;animation:letra .45s cubic-bezier(.2,.8,.2,1) both}"
        ".pu{animation:punto .55s cubic-bezier(.6,0,.2,1) 1s both}"
        ".fi{opacity:0;animation:sube .6s ease-out both}"
        "@media (prefers-reduced-motion:reduce){.cubo,.le,.pu,.fi{animation:none;opacity:1}}"
    )
    cuerpo = (
        f'<g class="cubo"><rect x="{x0}" y="{y0}" width="{T}" height="{T}" rx="{15 * k:.1f}" fill="{c["cubo"]}"/>'
        f'<path transform="translate({x0} {y0}) scale({k:.4f})" d="{Z_PATH}" fill="{c["z"]}"/></g>'
        + "".join(cuerpo_letras)
        + f'<circle class="pu" cx="{punto_ini:.1f}" cy="{y_punto:.1f}" r="{r:.1f}" fill="{c["ac"]}"/>'
        + f'<g class="fi" style="animation-delay:1.55s">{texto("Jose Juan Juarez Martinez", x0, 190, 32, c["tx"], "sans", 600)}</g>'
        + f'<g class="fi" style="animation-delay:1.7s">{texto("Desarrollador full stack enfocado en productos con IA", x0, 228, 21, c["mu"], "sans", 400)}</g>'
        + f'<g class="fi" style="animation-delay:1.85s">{flecha(x0 + 1, 263, 17, c["ac"])}'
        + f'{texto("camino a Forward Deployed Engineer", x0 + 22, 268, 15, c["ac"], "mono", 500)}</g>'
        + "".join(col)
    )
    return svg(1200, 300, cuerpo, estilo, "ZeroFuann, Jose Juan Juarez Martinez")


def titulo_seccion(num: str, t: str, c: dict) -> str:
    w_num = ancho(num, "mono", 600, 16)
    w_t = ancho(t, "display", 600, 26)
    x_l = 4 + w_num + 18 + w_t + 24
    cuerpo = (texto(num, 4, 46, 16, c["ac"], "mono", 600) + texto(t, 4 + w_num + 18, 48, 26, c["tx"], "display", 600)
              + f'<path d="M{x_l:.0f} 39.5 H1180" stroke="{c["ln"]}" stroke-width="1.5"/>'
              + f'<circle cx="1190" cy="39.5" r="5" fill="{c["ac"]}"/>')
    return svg(1200, 70, cuerpo, titulo=f"{num} {t}")


def captura(nombre: str) -> str:
    for ext, mime in (("jpg", "jpeg"), ("png", "png")):
        f = AQUI / "capturas" / f"{nombre}.{ext}"
        if f.exists():
            return f"data:image/{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    raise FileNotFoundError(nombre)


def proyecto(num: str, p: dict, c: dict) -> str:
    W, H = 1200, 330
    ix, iw, ih = 600, 600, 290
    iy = 20
    cuerpo = [f'<path d="M0 0.75 H{W}" stroke="{c["ln"]}" stroke-width="1.5"/>',
              texto(num, 0, 62, 15, c["ac"], "mono", 600),
              texto(p["tipo"].upper(), 0 + ancho(num, "mono", 600, 15) + 16, 62, 13, c["mu"], "mono", 500, esp=1.2),
              texto(p["nombre"], 0, 116, 40, c["tx"], "display", 700)]
    y = 158
    for linea in envolver(p["desc"], 540, "sans", 400, 19)[:4]:
        cuerpo.append(texto(linea, 0, y, 19, c["mu"], "sans", 400))
        y += 28
    y += 14
    cuerpo.append(texto("  /  ".join(p["tec"]), 0, y, 14, c["tx"], "mono", 500))
    enlace = p.get("enlace", "ver repo")
    cuerpo.append(texto(enlace, 0, y + 34, 14, c["ac"], "mono", 600))
    cuerpo.append(flecha(ancho(enlace, "mono", 600, 14) + 10, y + 29, 15, c["ac"]))
    # centra el bloque de texto (de la etiqueta, ~y=50, al enlace) junto a la captura
    off = (iy + ih / 2) - (50 + (y + 34)) / 2
    cuerpo = [cuerpo[0], f'<g transform="translate(0 {off:.1f})">' + "".join(cuerpo[1:]) + "</g>"]
    cuerpo.append(f'<clipPath id="i"><rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="8"/></clipPath>'
                  f'<image href="{captura(p["img"])}" x="{ix}" y="{iy}" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMin slice" clip-path="url(#i)"/>'
                  f'<rect x="{ix + .75}" y="{iy + .75}" width="{iw - 1.5}" height="{ih - 1.5}" rx="8" fill="none" stroke="{c["ln"]}" stroke-width="1.5"/>')
    return svg(W, H, "".join(cuerpo), titulo=p["nombre"])


def freelance(num: str, p: dict, c: dict) -> str:
    W, H = 1200, 150
    iw, ih = 250, 115
    cuerpo = [f'<path d="M0 0.75 H{W}" stroke="{c["ln"]}" stroke-width="1.5"/>',
              f'<clipPath id="i"><rect x="0" y="20" width="{iw}" height="{ih}" rx="6"/></clipPath>'
              f'<image href="{captura(p["img"])}" x="0" y="20" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMin slice" clip-path="url(#i)"/>'
              f'<rect x=".75" y="20.75" width="{iw - 1.5}" height="{ih - 1.5}" rx="6" fill="none" stroke="{c["ln"]}" stroke-width="1.5"/>']
    x = iw + 36
    cuerpo += [texto(num, x, 46, 14, c["ac"], "mono", 600),
               texto(p["tipo"].upper(), x + ancho(num, "mono", 600, 14) + 14, 46, 12, c["mu"], "mono", 500, esp=1.1),
               texto(p["nombre"], x, 84, 26, c["tx"], "display", 700),
               texto(p["desc"], x, 113, 17, c["mu"], "sans", 400),
               texto("  /  ".join(p["tec"]), x, 138, 13, c["tx"], "mono", 500)]
    cuerpo.append(flecha(1168, 84, 24, c["ac"], diagonal=True))
    return svg(W, H, "".join(cuerpo), titulo=p["nombre"])


def stack(c: dict) -> str:
    cols = [("FRONTEND", ["React", "TypeScript", "Vue", "Tailwind", "Vite"]),
            ("BACKEND", ["Node.js", "Laravel", "Supabase", "Firebase"]),
            ("DATOS", ["PostgreSQL", "MariaDB / MySQL", "SQL"]),
            ("IA Y DEPLOY", ["Claude Code", "Vercel", "Cloudflare", "Git"]),
            ("APRENDIENDO", ["SQL Server", "Python (pandas)", "n8n", "AWS"])]
    cuerpo, x = [], 0
    for i, (cab, items) in enumerate(cols):
        aprende = cab == "APRENDIENDO"
        cuerpo.append(texto(cab, x, 30, 13, c["ac"] if aprende else c["mu"], "mono", 600, esp=1.2))
        for j, it in enumerate(items):
            y = 70 + j * 34
            if aprende:
                cuerpo.append(f'<circle cx="{x + 4}" cy="{y - 6}" r="3.5" fill="{c["ac"]}"/>')
            cuerpo.append(texto(it, x + (16 if aprende else 0), y, 19, c["tx"], "sans", 500))
        x += 240
    cuerpo.append(f'<path d="M0 230.75 H1200" stroke="{c["ln"]}" stroke-width="1.5"/>')
    cuerpo.append(texto("NEGOCIO", 0, 266, 13, c["mu"], "mono", 600, esp=1.2))
    cuerpo.append(texto("Pega Business Architect (certificado): entiendo el software desde el negocio, no solo desde el código",
                        110, 266, 17, c["tx"], "sans", 400))
    return svg(1200, 285, "".join(cuerpo), titulo="Stack")


def ahora(c: dict) -> str:
    partes = [("residencia en ", "Synesia Labs"), ("construyendo ", "Brío"), ("aprendiendo ", "SQL Server, Python y n8n")]
    cuerpo, x, y = [texto("$", 0, 48, 20, c["ac"], "mono", 600)], 30, 48
    for i, (a, b) in enumerate(partes):
        if i:
            cuerpo.append(texto("/", x + 14, y, 20, c["mu"], "mono", 500))
            x += 52
        cuerpo.append(texto(a, x, y, 20, c["mu"], "mono", 400))
        x += ancho(a, "mono", 400, 20)
        cuerpo.append(texto(b, x, y, 20, c["tx"], "mono", 600))
        x += ancho(b, "mono", 600, 20)
    cuerpo.append(f'<rect class="cu" x="{x + 10:.1f}" y="{y - 20}" width="11" height="24" fill="{c["ac"]}"/>')
    estilo = "@keyframes parpadeo{0%,49%{opacity:1}50%,100%{opacity:0}}.cu{animation:parpadeo 1.1s steps(1) infinite}"
    return svg(1200, 72, "".join(cuerpo), estilo, "Ahora: residencia en Synesia Labs, construyendo Brío, aprendiendo SQL Server, Python y n8n")


def contacto(etq: str, valor: str, nota: str, c: dict, w: int, grande=False) -> str:
    h = 140 if grande else 112
    tam = 38 if grande else 22
    cuerpo = (f'<path d="M0 0.75 H{w}" stroke="{c["ln"]}" stroke-width="1.5"/>'
              + texto(etq.upper(), 0, 34, 12, c["mu"], "mono", 600, esp=1.2)
              + texto(valor, 0, 34 + tam + 18, tam, c["tx"], "display" if grande else "sans", 600 if grande else 500)
              + texto(nota, 0, h - 10, 14, c["mu"], "sans", 400)
              + flecha(w - 36, 34 + tam / 2 + 12, 26, c["ac"], diagonal=True))
    return svg(w, h, cuerpo, titulo=f"{etq}: {valor}")


PROYECTOS = [
    ("brio", {"tipo": "Proyecto propio", "nombre": "Brío", "img": "brio",
              "desc": "App de salud con comida, gym, hábitos y metas. PWA que funciona sin internet, con avisos push y sincronización.",
              "tec": ["React", "TypeScript", "Supabase", "PWA"]}),
    ("nexus", {"tipo": "Proyecto escolar", "nombre": "Nexus-TIC", "img": "nexus",
               "desc": "Orientador vocacional con chat de diagnóstico, voz y recomendaciones por compatibilidad para residencias en TICs.",
               "tec": ["React", "TypeScript", "i18n", "Voz"]}),
    ("systco", {"tipo": "Proyecto de tesis", "nombre": "SystCo IA", "img": "systco",
                "desc": "Interfaz de un sistema para estacionamientos pequeños. La cámara lee la placa, el cobro se calcula solo y el cliente recibe un ticket QR.",
                "tec": ["Vue 3", "Vite", "Diseño UI", "Visión por computadora"], "enlace": "capturas, arquitectura y resultados"}),
    ("portafolio", {"tipo": "Proyecto propio", "nombre": "Portafolio", "img": "portafolio",
                    "desc": "Mi portafolio y página para clientes, en español e inglés, con modo claro y oscuro, reseñas y panel privado en Supabase.",
                    "tec": ["React", "TypeScript", "Motion", "Supabase"], "enlace": "zerofuann.vercel.app"}),
]
FREELANCE = [
    ("alitas", {"tipo": "Freelance", "nombre": "Alitas Lita", "img": "alitas", "desc": "Página de pedidos por WhatsApp y panel con ventas, gastos y promos.",
                "tec": ["React", "TypeScript", "Supabase"]}),
    ("minea", {"tipo": "Freelance", "nombre": "Minea Company", "img": "minea", "desc": "Tienda de dulces artesanales con pedidos por WhatsApp.",
               "tec": ["React", "TypeScript", "Tailwind"]}),
    ("lupac", {"tipo": "Freelance", "nombre": "Lupac Industrial", "img": "lupac", "desc": "Catálogo de maquinaria industrial optimizado para buscadores.",
               "tec": ["React", "Vite", "Tailwind"]}),
    ("fana", {"tipo": "Freelance", "nombre": "FANA", "img": "fana", "desc": "Sitio de ingeniería vial: carreteras y drenajes.",
              "tec": ["HTML", "CSS", "JavaScript"]}),
    ("manbal", {"tipo": "Freelance", "nombre": "Grupo MANBAL", "img": "manbal", "desc": "Despacho topográfico con cotizador en línea. Mi primer cliente.",
                "tec": ["HTML", "CSS", "JavaScript"]}),
]
SECCIONES = [("sobre-mi", "01", "Sobre mí"), ("proyectos", "02", "Proyectos"), ("freelance", "03", "Clientes"),
             ("ia", "04", "Cómo trabajo con IA"), ("stack", "05", "Stack"), ("ahora", "06", "Ahora mismo"), ("contacto", "07", "Contacto")]


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    for tema, c in TEMAS.items():
        guardar(f"encabezado-{tema}.svg", encabezado(c))
        for clave, num, t in SECCIONES:
            guardar(f"titulo-{clave}-{tema}.svg", titulo_seccion(num, t, c))
        for i, (clave, p) in enumerate(PROYECTOS, 1):
            guardar(f"proyecto-{clave}-{tema}.svg", proyecto(f"{i:02d}", p, c))
        for i, (clave, p) in enumerate(FREELANCE, 1):
            guardar(f"cliente-{clave}-{tema}.svg", freelance(f"{i:02d}", p, c))
        guardar(f"stack-{tema}.svg", stack(c))
        guardar(f"ahora-{tema}.svg", ahora(c))
        guardar(f"contacto-portafolio-{tema}.svg", contacto("Portafolio", "zerofuann.vercel.app", "Proyectos, stack, experiencia y contacto", c, 1200, True))
        guardar(f"contacto-correo-{tema}.svg", contacto("Correo", "josejuanjuarezmartinez28@gmail.com", "Escríbeme para proyectos u oportunidades", c, 590))
        guardar(f"contacto-linkedin-{tema}.svg", contacto("LinkedIn", "Jose Juan Juarez Martinez", "linkedin.com/in/josejuanjuarezmartinez", c, 590))
    print("listo:", len(list(ASSETS.glob("*.svg"))), "SVG en", ASSETS)


if __name__ == "__main__":
    main()
