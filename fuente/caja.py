"""Caja de herramientas: Atacamito saca cada tecnología de la caja y la lanza a su categoría.

Uso: python fuente/caja.py [--hoja]  -> img/caja-atacamito.gif (y fuente/hojas/caja.png para revisar)
"""
import math
import sys
from pathlib import Path
from PIL import Image
from pixel import (Lienzo, atacamito, destello, globo, guardar_gif, ancho_texto, lerp, clamp, sale, suave, rebota, resorte,
                   mezcla, INK, BLANCO)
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
CAJA = (76, PISO - 20)  # boca de la caja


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

    fin_lanzar = .35 + len(CHIPS) * .075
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
        sale_t = .35 + i * .075
        e = t - sale_t
        if e < 0:
            continue
        if e < .32:
            u = e / .32
            fx, fy = lerp(CAJA[0], x + w / 2, sale(u)), lerp(CAJA[1], y + 5, u) - math.sin(u * math.pi) * 34
            for j in range(4):
                uu = max(0, u - j * .07)
                L.rect(lerp(CAJA[0], x + w / 2, sale(uu)) - 2, lerp(CAJA[1], y + 5, uu) - math.sin(uu * math.pi) * 34 - 1,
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

    # la caja de herramientas, con la tapa abierta
    bx, by = 56, PISO - 22
    L.trapecio(by - 14, by, bx + 4, bx + 44, bx - 2, bx + 46, '#7a0c18')  # tapa abierta hacia atrás
    L.rect(bx - 2, by - 14, 4, 14, '#5a0812')
    L.rect(bx + 10, by - 6, 3, 10, '#c3cad8')  # destornillador y llave asomando
    L.rect(bx + 9, by - 9, 5, 4, '#f2c14e')
    L.linea(bx + 26, by + 2, bx + 32, by - 8, '#9aa3b5', 2)
    L.disco(bx + 33, by - 9, 3, '#9aa3b5')
    L.disco(bx + 33, by - 9, 1, '#120f1e')
    if t < fin_lanzar:
        L.brillo(bx + 22, by, 20, '#ffd65a', .25 + .15 * math.sin(t * 20))
    L.rect(bx, by, 44, 22, '#b8102a')
    L.rect(bx, by, 44, 2, '#e0323c')
    L.rect(bx, by + 8, 44, 2, '#7a0c18')
    L.rect(bx + 18, by + 11, 8, 4, '#c3cad8')
    L.rect(bx + 42, by + 2, 2, 20, '#7a0c18')
    L.rect(bx - 3, PISO - 1, 50, 1, '#000000', .4)

    # Atacamito saca y lanza, después levanta el pulgar
    x = 30
    if t < .35:
        atacamito(L, x, PISO, cara='normal', mira=(2, 1), der=(6, 4))
    elif t < fin_lanzar:
        f = ((t - .35) / .075) % 1
        der = (lerp(18, 12, f), lerp(6, -18, sale(f))) if f < .6 else (lerp(12, 18, (f - .6) / .4), lerp(-18, 6, (f - .6) / .4))
        izq = (-6, 4 + math.sin(t * 9))
        atacamito(L, x, PISO, der=der, izq=izq, mano_der='puno' if f < .5 else 'abierta', cara='decidido' if f < .5 else 'feliz',
              mira=(3, -2), sq=.04 * math.sin(f * math.tau), casco=(0, -abs(math.sin(f * math.pi)) * 1.5))
    else:
        e = t - fin_lanzar
        if e < .45:
            u = e / .45
            h = 16 * math.sin(math.pi * u)
            atacamito(L, x, PISO, h=h, sq=-.12, cara='estrellas', boca='abierta', der=(10, -18), izq=(-10, -18),
                  mano_der='abierta', mano_izq='abierta', casco=(0, -h * .2))
        else:
            w = math.sin(t * 12)
            atacamito(L, x, PISO, sq=resorte(e - .45, .2, 24, 8), cara='feliz', boca='sonrisa',
                  der=(8 + w * 2, -16), mano_der='abierta', mira=(2, 0))
            if t < D - .5:
                globo(L, x - 24, PISO - 76, '¡TODO LISTO!', k=(e - .5) / .2, cola=26)
    L.vineta(.25)
    return L


def main(hoja=False):
    n = round(D * FPS)
    cuadros = [escena(i / FPS).imagen(2) for i in range(n)]
    guardar_gif(cuadros, RAIZ / 'img' / 'caja-atacamito.gif', FPS)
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
