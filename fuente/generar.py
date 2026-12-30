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


def icono(nombre: str, x: float, y: float, tam: float, color=PLATA) -> str:
    k = f'transform="translate({x:.1f} {y:.1f}) scale({tam / 24:.4f})"'
    if nombre in DIBUJOS:
        return f'<path {k} d="{DIBUJOS[nombre]}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    d = re.search(r' d="([^"]+)"', (AQUI / "iconos" / f"{nombre}.svg").read_text()).group(1)
    return f'<path {k} d="{d}" fill="{color}"/>'


def flecha(x: float, y: float, a=17.0) -> str:
    return f'<path d="M{x} {y} l{a} {-a} M{x + a * .25} {y - a} h{a * .75} v{a * .75}" fill="none" stroke="{GRIS}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'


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


def titulo(t: str) -> str:
    fin = ancho(t, 32, "pesada") + 26
    return svg(1200, 76, texto(t, 0, 50, 32, BLANCO, "pesada") + raya(39, fin, 1180) + f'<circle cx="1193" cy="39" r="6" fill="{MORADO}"/>', titulo=t)


def acceso(i: int, clave: str, t: str, nota: str) -> str:
    return en_fila(i, 4, 92, 282, raya(1, 0, 282) + raya(91, 0, 282) + icono(clave, 2, 27, 38) + texto(t, 58, 43, 23, BLANCO, "media") + texto(nota, 58, 69, 18, GRIS), t)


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
    return f'<g fill="none" stroke="#c9c9cf" stroke-width="1.8">{"".join(atras + frente)}</g><circle class="or" cx="{cx}" cy="{cy}" r="7" fill="#a78bfa"/>', est


def sobre_mi() -> str:
    """Alix contesta quién soy. Es el único panel con fondo, igual en los dos modos."""
    platica = [("¿Quién es ZeroFuann?", "Jose Juan, desarrollador full stack de Veracruz. Estudia Ingeniería en TICs y terminó su residencia en Synesia Labs."),
               ("¿Qué hace?", "Aplicaciones web completas. Desde 2024 ha hecho sitios para 5 negocios, de la primera reunión a publicarlos."),
               ("¿Cómo trabaja?", "Primero entiende el problema y luego programa. Usa Claude Code para ir más rápido, pero él decide y revisa todo."),
               ("¿Y ahora?", "Está abierto a oportunidades. Construye Brío y aprende SQL Server, Python y n8n."),
               ("¿Algo más?", "Le gustan el gym, las finanzas personales y aprender algo nuevo cada semana.")]
    y, out = 78.0, []
    for i, (q, r) in enumerate(platica):
        s, fin = parrafo(r, 400, y + 36, 740, 25, "#f4f4f6", 1.36, "media")
        out.append(f'<g class="di" style="animation-delay:{.3 + i * .5:.1f}s">{texto(q, 400, y, 19, "#8e8e94")}{s}</g>')
        y = fin + 26
    H = round(y - 14)
    bola, est = esfera(200, H / 2 - 30, 96)
    est += "@keyframes di{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}.di{animation:di .7s ease-out both}"
    n1, n2 = "Alix", "mi asistente de voz"
    return svg(1200, H, f'<rect width="1200" height="{H}" rx="12" fill="#0a0a0c"/>' + bola + texto(n1, 200 - ancho(n1, 24, "media") / 2, H / 2 + 122, 24, "#f4f4f6", "media")
               + texto(n2, 200 - ancho(n2, 18) / 2, H / 2 + 150, 18, "#8e8e94") + "".join(out), est, "Sobre mí")


def proyecto(p: dict) -> str:
    """Texto a la izquierda y captura a la derecha, separados por una raya."""
    t, y = parrafo(p["desc"], 0, 176, 510, 23)
    ic = "".join(icono(n, j * 50, 262, 31) for j, n in enumerate(p["tec"]))
    return svg(1200, 348, raya(1) + texto(p["tipo"], 0, 62, 18, GRIS, "mono") + texto(p["nombre"], 0, 122, 48, BLANCO, "pesada") + t + ic
               + flecha(500, 288) + captura(p["img"], 590, 28, 609, 292), titulo=p["nombre"])


def stack() -> str:
    """Todo en una cuadrícula; el punto morado marca lo que estoy aprendiendo."""
    cosas = [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind"), ("supabase", "Supabase"), ("vercel", "Vercel"), ("claude", "Claude Code"),
             ("vuedotjs", "Vue"), ("vite", "Vite"), ("nodedotjs", "Node.js"), ("postgresql", "PostgreSQL"), ("laravel", "Laravel"), ("github", "GitHub"),
             ("python", "Python"), ("pandas", "pandas"), ("sqlserver", "SQL Server"), ("n8n", "n8n")]
    out = []
    for i, (n, nombre) in enumerate(cosas):
        cx, y = 62 + i % 8 * 153.7, 16 + i // 8 * 152
        out.append(icono(n, cx - 28, y, 56) + texto(nombre, cx - ancho(nombre, 19) / 2, y + 92, 19, GRIS))
        if i >= 12:
            out.append(f'<circle cx="{cx + 40:.1f}" cy="{y + 4}" r="5.5" fill="{MORADO}"/>')
    t = "lo que estoy aprendiendo"
    out.append(f'<circle cx="{1200 - ancho(t, 18) - 16:.1f}" cy="316" r="5.5" fill="{MORADO}"/>' + texto(t, 1200 - ancho(t, 18), 322, 18, GRIS))
    return svg(1200, 336, "".join(out), titulo="Stack")


def red(i: int, clave: str, t: str, nota: str) -> str:
    """Ícono grande, la red y la cuenta."""
    return en_fila(i, 3, 176, 384, icono(clave, 0, 14, 50) + texto(t, 0, 114, 27, BLANCO, "pesada") + texto(nota, 0, 146, 20, GRIS) + flecha(352, 44, 18), t)


ACCESOS = [("portafolio", "Portafolio", "todo mi trabajo"), ("cv", "CV", "PDF, 1 página"), ("linkedin", "LinkedIn", "conectemos"), ("correo", "Correo", "escríbeme")]
REDES = [("instagram", "Instagram", "@zerofuann.dev"), ("youtube", "YouTube", "@zerofuann-dev"), ("correo", "Correo", "josejuanjuarezmartinez28@gmail.com")]
TITULOS = {"proyectos": "Proyectos", "stack": "Con qué trabajo", "redes": "Sígueme o escríbeme"}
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
    piezas |= {f"red-{r[0]}": red(i, *r) for i, r in enumerate(REDES)}
    piezas |= {f"acceso-{a[0]}": acceso(i, *a) for i, a in enumerate(ACCESOS)}
    piezas |= {f"proyecto-{k}": proyecto(p) for k, p in PROYECTOS.items()}
    ASSETS.mkdir(exist_ok=True)
    for nombre, oscuro in piezas.items():
        (ASSETS / f"{nombre}-dark.svg").write_text(oscuro)
        (ASSETS / f"{nombre}-light.svg").write_text(re.sub("|".join(CLARO), lambda m: CLARO[m[0]], oscuro))
    print("listo:", len(piezas) * 2, "SVG en", ASSETS)


if __name__ == "__main__":
    main()
