"""Caja de herramientas: Juan, en chibi de anime, mete la cabeza en su bolso del gimnasio y saca a la desesperada
cada tecnología (que vuela a su categoría) revuelta con los guantes, el bucal, las espinilleras, el gi y la cinta.
Cuando no queda nada sale despeinado, se arregla el pelo y levanta el pulgar: ¡LISTO!

Uso: python fuente/caja.py [--hoja]  -> img/caja-juan.gif (y fuente/hojas/caja.png para revisar)
"""
import math
import sys
from pathlib import Path
from PIL import Image
from pixel import (Lienzo, Azar, destello, globo, gota, polvo, guardar_gif, ancho_texto, lerp, clamp, sale, suave, rebota,
                   resorte, mezcla, INK, BLANCO)
from personajes import juan, juan_cavando
from escenas import placa, viga, motas

RAIZ = Path(__file__).resolve().parent.parent
W, H, PISO, FPS, D = 414, 160, 148, 20, 6.6
CATEGORIAS = [
    ('LENGUAJES', '#d97757', ['PYTHON', 'JAVA', 'C++', 'TYPESCRIPT', 'SQL']),
    ('WEB', '#6aafff', ['REACT', 'TAILWIND', 'ASP.NET CORE', 'FASTAPI', 'EXPRESS', 'JWT']),
    ('MÓVIL', '#c792ea', ['REACT NATIVE', 'EXPO', 'TANSTACK QUERY', 'REANIMATED']),
    ('DATOS', '#7be09a', ['POSTGRESQL', 'SQLITE', 'PL/SQL', 'SCRAPING', 'XGBOOST', 'MONTE CARLO']),
    ('IA Y AGENTES', '#f2c14e', ['CLAUDE CODE', 'CODEX', 'ANTIGRAVITY', 'SKILLS', 'HOOKS']),
    ('HERRAMIENTAS', '#89ddff', ['GIT', 'DOCKER', 'LINUX', 'POSTMAN', 'PLAYWRIGHT']),
]
X_ETIQUETA, X_CHIPS, X_FIN, Y0 = 110, 168, 408, 20
BOCA = (28, PISO - 26)  # boca del bolso
X_JUAN, PASO = 64, .075
# el equipo sale mezclado con las tecnologías: (qué, en qué lanzamiento, dónde cae)
EQUIPO = [('guante', 1, 84), ('bucal', 6, 99), ('espinillera', 11, 90), ('guante', 16, 101), ('gi', 21, 93),
          ('cinta', 26, 88), ('espinillera', 31, 97)]
TIROS_EQUIPO = {i for _, i, _ in EQUIPO}


def distribuir():
    """Posición de cada chip: fila por categoría, con salto de línea si no cabe."""
    chips, y = [], Y0
    for c, (nom, col, items) in enumerate(CATEGORIAS):
        x, y_cat = X_CHIPS, y
        for it in items:
            w = ancho_texto(it) + 8
            if x + w > X_FIN:
                x, y = X_CHIPS, y + 14
            chips.append((c, it, x, y, w))
            x += w + 3
        y += 17
        CATEGORIAS[c] = (nom, col, items, y_cat)
    return chips


CHIPS = distribuir()
TIRO = [j for j in range(len(CHIPS) + 7) if j not in {1, 6, 11, 16, 21, 26, 31}][:len(CHIPS)]


def chip(L, x, y, w, texto, col, k=1.0, foco=0.0):
    if k <= 0:
        return
    s = rebota(k)
    ww, hh = w * s, 11 * s
    X, Y = x + (w - ww) / 2, y + (11 - hh) / 2 - foco * 2
    L.rect(X - 1, Y - 1, ww + 2, hh + 2, mezcla(col, INK, .55 - .4 * foco))
    L.rect(X, Y, ww, hh, mezcla('#1b1826', col, .08 + .22 * foco))
    L.rect(X, Y, 2, hh, col)
    L.rect(X + 2, Y, ww - 2, 1, mezcla(col, '#ffffff', .2), .25 + .4 * foco)
    if s > .9:
        L.texto(texto, X + 5, Y + 3, BLANCO if foco < .5 else '#ffffff')
    if foco > 0:
        L.brillo(X + ww / 2, Y + hh / 2, ww * .7, col, .25 * foco)


def escena(t):
    L = Lienzo(W, H)
    L.degradado(0, 0, W, PISO, ['#0c0a14', '#120f1e', '#1a1528'])
    for x in range(6, W, 10):  # panel perforado del taller
        for y in range(18, PISO - 4, 10):
            L.px(x, y, '#221d32')
    L.rect(0, 14, W, 2, '#1d1a28')
    # lámpara del taller
    L.linea(40, 0, 40, 18, '#4a4560')
    L.trapecio(18, 24, 35, 45, 31, 49, '#3a3550')
    L.rect(37, 24, 6, 1, '#fff1c0')
    L.foco(40, 24, 14, 50, PISO, 90, '#ffe2b0', .14)
    viga(L, PISO, franja=False)
    placa(L, 'CAJA DE HERRAMIENTAS', '#f2c14e')
    motas(L, t, D, 14, 6, 26, PISO - 6)

    fin_lanzar = .35 + (len(CHIPS) + len(EQUIPO)) * PASO
    foco_cat = int((t - fin_lanzar - .2) / .42) if fin_lanzar + .2 < t < fin_lanzar + .2 + .42 * 6 else -1
    se_van = clamp((t - (D - .45)) / .3, 0, 1)

    # etiquetas de categoría
    for c, (nom, col, items, yc) in enumerate(CATEGORIAS):
        on = clamp((t - .2 - c * .08) / .2, 0, 1) * (1 - se_van)
        if on <= 0:
            continue
        foco = c == foco_cat
        L.rect(X_ETIQUETA - 4, yc + 2, 2, 7, col, on)
        L.texto(nom, X_ETIQUETA, yc + 3, col if foco else mezcla(col, '#8c95a8', .45), 1, 'izq', on)
        if foco:
            L.texto('>', X_ETIQUETA - 10 + math.sin(t * 16) * 1.5, yc + 3, col)
    # chips: vuelan desde la caja y aterrizan en su lugar
    for i, (c, it, x, y, w) in enumerate(CHIPS):
        col = CATEGORIAS[c][1]
        sale_t = .35 + TIRO[i] * PASO
        e = t - sale_t
        if e < 0:
            continue
        if e < .32:
            u = e / .32
            fx, fy = lerp(BOCA[0], x + w / 2, sale(u)), lerp(BOCA[1], y + 5, u) - math.sin(u * math.pi) * 40
            for j in range(4):
                uu = max(0, u - j * .07)
                L.rect(lerp(BOCA[0], x + w / 2, sale(uu)) - 2, lerp(BOCA[1], y + 5, uu) - math.sin(uu * math.pi) * 40 - 1,
                       4, 3, col, .7 - j * .17)
            L.rect(fx - 3, fy - 2, 6, 4, mezcla(col, '#ffffff', .3))
            continue
        k = clamp((e - .32) / .18, 0, 1)
        foco = 0.0
        if c == foco_cat:
            idx = [j for j, ch in enumerate(CHIPS) if ch[0] == c].index(i)
            fase = (t - fin_lanzar - .2) % .42 / .42
            foco = max(0, 1 - abs(fase * (len(CATEGORIAS[c][2]) + 1) - idx - .5) * .6)
        if se_van:
            k = 1 - se_van
            y = y + se_van * 8
        chip(L, x, y, w, it, col, k, foco)
        if e - .32 < .18:
            destello(L, int(x + w), int(y), 3 * (1 - (e - .32) / .18), col)

    # el bolso del gimnasio: primero el fondo, después Juan, después el frente (así la cabeza queda adentro)
    sacudon = math.sin(t * 40) * .8 if .35 < t < fin_lanzar else 0
    bolso(L, 'atras', sacudon, t < fin_lanzar and t > .35)
    p = None
    if t < .3 or t >= D - .3:  # parado mirando el bolso (igual al principio y al final, para que el bucle cierre)
        u = clamp(t / .3, 0, 1) if t < .3 else 0
        juan(L, X_JUAN, PISO, t, sq=.12 * suave(u), cara='decidido' if u > .4 else 'normal', mira=(-2, 1),
             der=(3, 12), izq=(-6, 8 - 6 * u))
        if u > .5:
            linea_rapida(L, X_JUAN, PISO - 50, t)
    elif t < fin_lanzar:
        i = int((t - .35) / PASO)
        f = ((t - .35) / PASO) % 1
        arriba = (lerp(-12, 8, sale(f)), lerp(8, -26, sale(f)))
        abajo = (-14 + math.sin(t * 50) * 2, 9)
        manos = (arriba, abajo) if i % 2 else (abajo, arriba)
        p = juan_cavando(L, X_JUAN + 2, PISO, t, manos=manos, patada=abs(math.sin(t * 14)), pelo=1)
    bolso(L, 'frente', sacudon, t < fin_lanzar and t > .35)
    if .35 < t < fin_lanzar:
        R = Azar(int(t * FPS) * 3 + 1)
        for _ in range(3):  # rayas de apuro y gotas que saltan
            a = R() * math.pi - math.pi
            L.linea(BOCA[0] + math.cos(a) * 18, BOCA[1] + math.sin(a) * 10, BOCA[0] + math.cos(a) * 26,
                    BOCA[1] + math.sin(a) * 15, '#f6f1ea', 1, .7)
        gota(L, X_JUAN - 16, PISO - 28, (t - .35) % .5, 40)
        gota(L, X_JUAN - 20, PISO - 26, (t - .6) % .5, -30)
        polvo(L, BOCA[0], BOCA[1], (t - .35) % .4, int(t / .4), 4, '#5a5068', .4, .8)
    if fin_lanzar <= t < D - .3:
        e = t - fin_lanzar
        mira = (0, 0)
        if e < .4:  # sale disparado del bolso, despeinado y mareado
            u = e / .4
            hh = 12 * math.sin(math.pi * u)
            p = juan(L, X_JUAN, PISO, t, h=hh, sq=-.1 * math.sin(math.pi * u), cara='espiral', boca='abierta', pelo=1,
                     sudor=1, der=(6, -14), izq=(-6, -14))
        elif e < .85:  # jadea y se pasa la mano por el pelo
            u = (e - .4) / .45
            p = juan(L, X_JUAN, PISO, t, sq=resorte(e - .4, .15, 24, 8), cara='cansado', boca='jadeo',
                     pelo=1 - u, sudor=1, izq=(-2, lerp(-18, -24, math.sin(u * math.pi))), der=(3, 12))
        else:  # pulgar arriba hacia adelante, ojos cerrados y sonrisa: ¡LISTO!
            k = sale(clamp((e - .85) / .15, 0, 1))
            bob = math.sin((e - .85) * 6) * .5
            p = juan(L, X_JUAN, PISO, t, sq=resorte(e - .85, .12, 26, 9) + bob * .02, cara='feliz',
                     boca='abierta' if e < 1.6 else 'sonrisa', der=(lerp(3, 7, k), lerp(12, -5, k)),
                     mano_der='pulgar' if k > .5 else 'abierta')
            if k > .5:
                destello(L, X_JUAN + 16, PISO - 42, 2 + (int(t * 8) % 2), '#ffffff')
            if t < D - .5:
                globo(L, X_JUAN - 34, PISO - 82, '¡LISTO!', k=(e - .9) / .2, cola=24)
        if e < .3:
            polvo(L, X_JUAN, PISO - 1, e, 21, 7, '#5a5068', .5, 1.2)

    # el equipo del gimnasio vuela y cae amontonado; al final vuelve solo al bolso
    for j, (tipo, idx, lx) in enumerate(EQUIPO):
        sale_t = .35 + idx * PASO
        e = t - sale_t
        if e < 0:
            continue
        vuelta = clamp((t - (D - .7 + j * .04)) / .35, 0, 1)
        if e < .5:
            u = e / .5
            ex, ey = lerp(BOCA[0], lx, u), lerp(BOCA[1], PISO - 3, u * u) - math.sin(u * math.pi) * 52
            equipo(L, tipo, ex, ey, int(e * 14) % 4)
        elif vuelta > 0:
            u = suave(vuelta)
            if u < 1:
                ex, ey = lerp(lx, BOCA[0], u), lerp(PISO - 3, BOCA[1], u) - math.sin(u * math.pi) * 30
                equipo(L, tipo, ex, ey, int(u * 6) % 4)
        else:
            caida = e - .5
            ey = PISO - 3 - abs(math.sin(caida * 18)) * 5 * math.exp(-caida * 8)
            equipo(L, tipo, lx, ey, 0)

    L.vineta(.25)
    return L


def linea_rapida(L, x, y, t):
    L.texto('!', x + 10, y - 4 - abs(math.sin(t * 20)) * 2, '#f2c14e')


def bolso(L, parte, dx, abierto):
    """Bolso de gimnasio de lado: negro con franja roja, manillas arriba y el cierre abierto."""
    x0, x1, y0 = 4 + dx, 52 + dx, PISO - 24
    if parte == 'atras':
        for hx_ in (x0 + 14, x1 - 14):  # manillas caídas hacia atrás
            L.linea(hx_ - 5, y0 + 2, hx_ - 3, y0 - 6, '#0c0b12', 3)
            L.linea(hx_ - 3, y0 - 6, hx_ + 3, y0 - 6, '#0c0b12', 3)
            L.linea(hx_ + 3, y0 - 6, hx_ + 5, y0 + 2, '#0c0b12', 3)
        L.elipse((x0 + x1) / 2, y0 + 1, (x1 - x0) / 2 - 4, 4, '#07060a')  # la boca abierta, oscura
        L.rect(x0 + 8, y0 - 2, x1 - x0 - 16, 1, '#8c95a8')  # cierre abierto: dientes
        if not abierto:
            L.rect(x0 + 12, y0 - 2, 8, 3, '#f6f3ee')  # asoma el gi
        return
    L.rect(x0 + 5, y0 + 1, x1 - x0 - 10, PISO - y0 - 1, '#25232f')
    L.elipse(x0 + 6, y0 + 12, 6, 11.5, '#25232f')
    L.elipse(x1 - 6, y0 + 12, 6, 11.5, '#1b1a24')
    L.elipse(x1 - 6, y0 + 12, 4, 8, '#14131b')
    L.elipse(x1 - 6, y0 + 12, 2, 4, '#d0202c')
    L.rect(x0 + 3, y0 + 4, 2, 14, '#34313f')
    L.rect(x0 + 6, y0 + 1, x1 - x0 - 12, 2, '#34313f')  # labio del cierre
    L.rect(x0 + 6, y0 + 3, x1 - x0 - 12, 1, '#8c95a8')
    L.rect(x0 + 2, y0 + 11, x1 - x0 - 10, 3, '#d0202c')  # franja roja
    L.rect(x0 + 2, y0 + 11, x1 - x0 - 10, 1, '#ff5a64')
    L.rect(x0 + 10, y0 + 6, 3, 3, '#34313f')  # bolsillo lateral con cierre
    L.rect(x0 + 10, y0 + 5, 24, 1, '#3a3748')
    L.texto('UCN', (x0 + x1) / 2 - 3, y0 + 16, '#8c95a8', 1, 'centro')
    L.rect(x0 + 6, PISO - 2, x1 - x0 - 12, 2, '#121018')
    L.rect(x0 - 2, PISO - 1, x1 - x0 + 4, 1, '#000000', .45)


def equipo(L, tipo, x, y, giro=0):
    """Lo que sale del bolso: guantes de box, bucal, espinilleras, el gi y la cinta (y = suelo del objeto)."""
    x, y = round(x), round(y)
    voltea = giro in (1, 2)
    if tipo == 'guante':
        L.elipse(x, y - 5, 5, 5, '#d0202c')
        L.rect(x - 4, y - 9, 4, 2, '#ff6a70')
        L.rect(x + (3 if voltea else -6), y - 6, 3, 3, '#a80f1c')  # el pulgar
        L.rect(x - 3, y - 1, 7, 2, BLANCO)
    elif tipo == 'bucal':
        L.rect(x - 4, y - 4, 8, 2, '#4ab8ff')
        L.rect(x - 4, y - 3, 1, 3, '#4ab8ff')
        L.rect(x + 3, y - 3, 1, 3, '#4ab8ff')
        L.rect(x - 3, y - 4, 3, 1, '#c8ecff')
    elif tipo == 'espinillera':
        if voltea:
            L.rect(x - 7, y - 5, 14, 5, '#f6f3ee')
            L.rect(x - 7, y - 5, 14, 1, '#ffffff')
            L.rect(x - 4, y - 5, 2, 5, '#1d1b27')
            L.rect(x + 2, y - 5, 2, 5, '#1d1b27')
        else:
            L.rect(x - 3, y - 13, 6, 13, '#f6f3ee')
            L.rect(x - 3, y - 13, 1, 13, '#ffffff')
            L.rect(x - 3, y - 10, 6, 2, '#1d1b27')
            L.rect(x - 3, y - 4, 6, 2, '#1d1b27')
            L.rect(x - 1, y - 7, 2, 1, '#d0202c')
    elif tipo == 'gi':
        w = 9 if voltea else 12
        L.rect(x - w / 2 - 3, y - 9, w + 6, 4, '#f6f3ee')  # mangas
        L.rect(x - w / 2, y - 10, w, 10, '#f6f3ee')
        L.rect(x - w / 2, y - 1, w, 1, '#c9c2d2')
        L.linea(x - 2, y - 10, x, y - 5, '#c9c2d2')
        L.linea(x + 2, y - 10, x, y - 5, '#c9c2d2')
        L.rect(x - w / 2, y - 5, w, 1, '#2a5ad8')
    elif tipo == 'cinta':
        for k in range(14):
            yy = y - 2 - math.sin(k * .7 + giro * 1.5) * (2 if voltea else 1)
            L.rect(x - 7 + k, yy, 1, 2, '#2a5ad8' if k < 10 else '#121018')
        L.rect(x - 7, y - 3, 1, 2, '#7aa0ff')


def main(hoja=False):
    n = round(D * FPS)
    cuadros = [escena(i / FPS).imagen(2) for i in range(n)]
    guardar_gif(cuadros, RAIZ / 'img' / 'caja-juan.gif', FPS)
    if hoja:
        sel = cuadros[::n // 9][:9]
        w, h = sel[0].size
        s = Image.new('RGB', (w * 3, h * 3))
        for i, c in enumerate(sel):
            s.paste(c, ((i % 3) * w, (i // 3) * h))
        s.save(RAIZ / 'fuente' / 'hojas' / 'caja.png')
    print('caja', n, 'cuadros')


if __name__ == '__main__':
    main('--hoja' in sys.argv)
