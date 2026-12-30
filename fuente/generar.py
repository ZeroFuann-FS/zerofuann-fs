"""Genera las imágenes SVG del README de perfil, en modo oscuro y claro.

Uso:  python fuente/generar.py        (necesita fonttools y brotli: pip install fonttools brotli)

Sin cajas: líneas finas, negro y grises, y el morado solo en los detalles.
El texto se convierte en trazos (Archivo y JetBrains Mono, licencia OFL), así se ve igual en cualquier navegador.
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
LINEA, GRIS, BLANCO, MORADO = "#2f2f34", "#97979f", "#f4f4f5", "#a78bfa"
CLARO = {LINEA: "#d8d8dc", GRIS: "#63636b", BLANCO: "#0a0a0b", MORADO: "#7c3aed"}  # los mismos papeles en modo claro


# ---------- letra ----------
LETRAS = {"pesada": ("archivo", {"wght": 800, "wdth": 118}), "media": ("archivo", {"wght": 650, "wdth": 104}),
          "normal": ("archivo", {"wght": 400, "wdth": 100}), "mono": ("jetbrains-mono", {"wght": 500})}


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
    "sqlserver": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "portafolio": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
    "cv": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "correo": "M3 5h18v14H3zM3 6l9 7 9-7",
    "linkedin": "M5.5 3h13A2.5 2.5 0 0 1 21 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 18.5v-13A2.5 2.5 0 0 1 5.5 3zM7.7 10.7v6M7.7 7.5v.1M11.4 16.7v-6M11.4 13.2c0-1.6 1-2.5 2.5-2.5s2.4.9 2.4 2.5v3.5",
}


def icono(nombre: str, x: float, y: float, tam: float, color=BLANCO) -> str:
    k = f'transform="translate({x:.1f} {y:.1f}) scale({tam / 24:.4f})"'
    if nombre in DIBUJOS:
        return f'<path {k} d="{DIBUJOS[nombre]}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    d = re.search(r' d="([^"]+)"', (AQUI / "iconos" / f"{nombre}.svg").read_text()).group(1)
    return f'<path {k} d="{d}" fill="{color}"/>'


def flecha(x: float, y: float, a=17.0) -> str:
    return f'<path d="M{x} {y} l{a} {-a} M{x + a * .25} {y - a} h{a * .75} v{a * .75}" fill="none" stroke="{MORADO}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'


# ---------- secciones ----------
def encabezado() -> str:
    """Solo el nombre a todo lo ancho: las letras suben una por una y el punto morado cae al final."""
    tam = 100 * 1156 / ancho("ZeroFuann", 100, "pesada")
    base, x, out = 34 + tam * .7, -5.0, []
    for i, l in enumerate("ZeroFuann"):
        out.append(f'<g class="le" style="animation-delay:{i * .06:.2f}s">{texto(l, x, base, tam, BLANCO, "pesada")}</g>')
        x += ancho(l, tam, "pesada")
    y = base + 74
    f1, f2 = "Escucho el problema, lo construyo con IA", "y lo llevo a producción."
    est = ("@keyframes le{from{opacity:0;transform:translateY(46px)}to{opacity:1;transform:none}}.le{animation:le .6s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes cae{0%{transform:translateY(-240px)}55%{transform:none}72%{transform:translateY(-22px)}86%{transform:none}94%{transform:translateY(-6px)}100%{transform:none}}"
           ".cae{animation:cae .9s cubic-bezier(.4,0,.6,1) .7s both}@keyframes en{from{opacity:0}to{opacity:1}}.en{animation:en .7s ease-out 1.2s both}")
    return svg(1200, round(y + 74), "".join(out) + f'<circle class="cae" cx="{x + 17:.1f}" cy="{base - 14:.1f}" r="14" fill="{MORADO}"/><g class="en">'
               + texto(f1, 0, y, 31, BLANCO, "media") + texto(f2, ancho(f1 + " ", 31, "media"), y, 31, GRIS, "media")
               + texto("Jose Juan Juarez Martinez, desarrollador full stack", 0, y + 42, 23, GRIS) + "</g>", est, "ZeroFuann")


def titulo(n: str, t: str) -> str:
    x = ancho(n, 17, "mono") + 20
    fin = x + ancho(t, 32, "pesada") + 26
    return svg(1200, 76, texto(n, 0, 49, 17, MORADO, "mono") + texto(t, x, 50, 32, BLANCO, "pesada") + raya(39, fin, 1180) + f'<circle cx="1193" cy="39" r="6" fill="{MORADO}"/>', titulo=t)


def acceso(i: int, clave: str, t: str, nota: str) -> str:
    return en_fila(i, 4, 92, 282, raya(1, 0, 282) + raya(91, 0, 282) + icono(clave, 2, 27, 38, MORADO) + texto(t, 58, 43, 23, BLANCO, "media") + texto(nota, 58, 69, 18, GRIS), t)


def sobre_mi() -> str:
    frase, y1 = parrafo("Me gusta entender el problema antes de escribir una línea de código.", 0, 52, 560, 50, BLANCO, 1.14, "pesada")
    y, out = 34, []
    for p in ["Estudio Ingeniería en TICs en el Tecnológico de Misantla, Veracruz, y terminé mi residencia como desarrollador full stack en Synesia Labs.",
              "Desde 2024 hago sitios para negocios reales. Me siento con el cliente, entiendo cómo trabaja y entrego algo que su gente usa. Es la parte que más disfruto.",
              "Uso Claude Code todos los días para avanzar más rápido, pero las decisiones y la revisión las hago yo.",
              "Fuera del código: gym, finanzas personales y aprender algo nuevo cada semana."]:
        s, y = parrafo(p, 640, y, 560, 22.5, GRIS, 1.45)
        out.append(s)
        y += 15
    return svg(1200, round(max(y, y1)) - 18, frase + "".join(out), titulo="Sobre mí")


def camino() -> str:
    """Línea de tiempo con un punto morado que la recorre."""
    pasos = [("2022", "Entro a Ingeniería en TICs"), ("2024", "Mi primer cliente: Grupo MANBAL"), ("2025", "SystCo IA, mi tesis en equipo"),
             ("2026", "Synesia Labs, y lanzo Brío"), ("Hoy", "Abierto a oportunidades")]
    sep, y, out = 240, 34, [raya(34, 6, 966)]
    for i, (a, b) in enumerate(pasos):
        out.append(f'<circle cx="{6 + sep * i}" cy="{y}" r="5" fill="{GRIS}"/>' + texto(a, sep * i, y + 46, 27, BLANCO, "media")
                   + parrafo(b, sep * i, y + 78, 205, 20.5)[0])
    out.append(f'<circle class="va" cx="6" cy="{y}" r="8" fill="{MORADO}"/>')
    est = "@keyframes va{0%,5%{transform:none}85%,100%{transform:translateX(960px)}}.va{animation:va 9s cubic-bezier(.45,0,.55,1) infinite}"
    return svg(1200, 158, "".join(out), est, "Mi camino")


def proyecto(p: dict) -> str:
    """Texto a la izquierda y captura a la derecha, separados por una raya."""
    t, y = parrafo(p["desc"], 0, 176, 510, 23)
    ic = "".join(icono(n, j * 50, 262, 31) for j, n in enumerate(p["tec"]))
    return svg(1200, 348, raya(1) + texto(p["tipo"], 0, 62, 18, GRIS, "mono") + texto(p["nombre"], 0, 122, 48, BLANCO, "pesada") + t + ic
               + flecha(500, 288) + captura(p["img"], 590, 28, 609, 292), titulo=p["nombre"])


def stack() -> str:
    filas = [("Lo que más uso", [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind"), ("supabase", "Supabase"), ("vercel", "Vercel"), ("claude", "Claude Code")]),
             ("También uso", [("vuedotjs", "Vue"), ("vite", "Vite"), ("nodedotjs", "Node.js"), ("postgresql", "PostgreSQL"), ("laravel", "Laravel"), ("github", "Git y GitHub")]),
             ("Aprendiendo", [("python", "Python"), ("pandas", "pandas"), ("sqlserver", "SQL Server"), ("n8n", "n8n")])]
    out = []
    for i, (t, items) in enumerate(filas):
        y, col = i * 136, MORADO if i == 2 else BLANCO
        out.append((raya(y) if i else "") + texto(t, 0, y + 76, 22, col, "media"))
        for j, (n, nombre) in enumerate(items):
            cx = 312 + j * 165
            out.append(icono(n, cx - 23, y + 26, 46, col) + texto(nombre, cx - ancho(nombre, 19) / 2, y + 104, 19, GRIS))
    return svg(1200, 404, "".join(out), titulo="Stack")


def ahora() -> str:
    x, y, out = 32.0, 40, [texto("$", 0, 40, 22, MORADO, "mono")]
    for i, (a, b) in enumerate([("abierto a ", "oportunidades"), ("construyendo ", "Brío"), ("aprendiendo ", "SQL Server, Python y n8n")]):
        if i:
            out.append(texto("/", x + 14, y, 22, GRIS, "mono"))
            x += 42
        out.append(texto(a, x, y, 22, GRIS, "mono") + texto(b, x + ancho(a, 22, "mono"), y, 22, BLANCO, "mono"))
        x += ancho(a + b, 22, "mono")
    out.append(f'<rect class="cu" x="{x + 8:.1f}" y="20" width="12" height="26" fill="{MORADO}"/>')
    return svg(1200, 62, "".join(out), "@keyframes cu{0%,49%{opacity:1}50%,100%{opacity:0}}.cu{animation:cu 1.1s steps(1) infinite}", "Ahora mismo")


def portafolio() -> str:
    return svg(1200, 138, raya(1) + texto("portafolio", 0, 38, 17, GRIS, "mono") + texto("zerofuann.vercel.app", 0, 100, 48, BLANCO, "pesada") + flecha(1172, 92, 24), titulo="Portafolio")


def contacto(i: int, etiqueta: str, valor: str) -> str:
    return en_fila(i, 2, 108, 584, raya(1, 0, 584) + texto(etiqueta, 0, 38, 17, GRIS, "mono") + texto(valor, 0, 78, 25, BLANCO, "media") + flecha(556, 72, 20), valor)


ACCESOS = [("portafolio", "Portafolio", "todo mi trabajo"), ("cv", "CV", "PDF, 1 página"), ("linkedin", "LinkedIn", "conectemos"), ("correo", "Correo", "escríbeme")]
TITULOS = {"sobre-mi": "Sobre mí", "proyectos": "Lo que más me representa", "stack": "Stack", "ahora": "Ahora mismo", "contacto": "Contacto"}
PROYECTOS = {
    "brio": {"nombre": "Brío", "tipo": "proyecto propio", "img": "brio-laptop", "tec": ["react", "typescript", "supabase"],
             "desc": "Comida, gym, hábitos y metas en una sola app. La hice para mí y la uso todos los días."},
    "conciliador": {"nombre": "Conciliador", "tipo": "datos y automatización", "img": "conciliador", "tec": ["python", "pandas", "sqlserver", "n8n"],
                    "desc": "Compara los papeles de una importación contra lo que llegó y avisa qué no cuadra."},
    "alitas": {"nombre": "Alitas Lita", "tipo": "cliente", "img": "alitas", "tec": ["react", "typescript", "supabase"],
               "desc": "Pedidos por WhatsApp y un panel con ventas, gastos y promos para su negocio."},
}


def main() -> None:
    piezas = {"encabezado": encabezado(), "sobre-mi": sobre_mi(), "camino": camino(), "stack": stack(), "ahora": ahora(), "contacto-portafolio": portafolio(),
              "contacto-correo": contacto(0, "correo", "josejuanjuarezmartinez28@gmail.com"), "contacto-linkedin": contacto(1, "linkedin", "Jose Juan Juarez Martinez")}
    piezas |= {f"titulo-{k}": titulo(f"{i:02d}", t) for i, (k, t) in enumerate(TITULOS.items(), 1)}
    piezas |= {f"acceso-{a[0]}": acceso(i, *a) for i, a in enumerate(ACCESOS)}
    piezas |= {f"proyecto-{k}": proyecto(p) for k, p in PROYECTOS.items()}
    ASSETS.mkdir(exist_ok=True)
    for nombre, oscuro in piezas.items():
        (ASSETS / f"{nombre}-dark.svg").write_text(oscuro)
        (ASSETS / f"{nombre}-light.svg").write_text(re.sub("|".join(CLARO), lambda m: CLARO[m[0]], oscuro))
    print("listo:", len(piezas) * 2, "SVG en", ASSETS)


if __name__ == "__main__":
    main()
