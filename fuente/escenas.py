"""Escenas del perfil: cada proyecto con su personaje (Atacamito en la portada; Clawd solo en foreman).

Uso: python fuente/escenas.py            -> escribe img/*.gif e img/btn-*.png
     python fuente/escenas.py --hoja     -> además, hojas de contacto en fuente/hojas/ para revisar
     python fuente/escenas.py ufc velo   -> solo esas escenas
"""
import math
import sys
import numpy as np
from pathlib import Path
from PIL import Image
import sprites
from personajes import gata, pinguino, vizcacha, pelicano, pelicano_ventana
from pixel import (Lienzo, Azar, clawd, atacamito, pose_martillo, alcance_martillo, ciclo_paso, chispas, polvo, gota, destello,
                   nota, globo, guardar_gif, ancho_texto, lerp, clamp, suave, sale, entra, rebota, resorte, tramo,
                   mezcla, INK, BLANCO, TAU)

RAIZ = Path(__file__).resolve().parent.parent
FPS = 20
SW, SH = 200, 116  # escenas de proyecto: 200x116 píxeles, el GIF sale al doble


# ---------------------------------------------------------------- piezas comunes
def placa(L, texto, col, x=4, y=4):
    """Etiqueta de la escena, como una placa de obra."""
    w = ancho_texto(texto) + 12
    L.rect(x - 1, y - 1, w + 2, 11, INK)
    L.rect(x, y, w, 9, '#1b1826')
    L.rect(x, y, w, 1, '#2e2a40')
    L.rect(x, y, 3, 9, col)
    L.texto(texto, x + 7, y + 2, BLANCO)


def panel(L, x, y, w, h, borde='#2e2a40'):
    L.rect(x - 1, y - 1, w + 2, h + 2, INK)
    L.rect(x, y, w, h, '#15131f')
    L.rect(x, y, w, 1, borde)


def viga(L, y, x0=0, x1=None, franja=True):
    x1 = L.w if x1 is None else x1
    L.rect(x0, y, x1 - x0, 8, '#4c5466')
    L.rect(x0, y, x1 - x0, 1, '#a9b3c8')
    L.rect(x0, y + 1, x1 - x0, 1, '#6b7387')
    L.rect(x0, y + 7, x1 - x0, 1, '#2b2f3a')
    for x in range(x0 + 6, x1, 16):
        L.rect(x, y + 3, 2, 2, '#2b2f3a')
        L.px(x, y + 3, '#c3cad8')
    L.rect(x0, y + 8, x1 - x0, L.h - y - 8, '#0a0910')
    if franja:
        for x in range(x0 - 8, x1 + 8, 12):
            L.trapecio(y + 9, y + 13, x, x + 6, x - 4, x + 2, '#f2c14e', .22)


def cielo(L, y1, cols):
    L.degradado(0, 0, L.w, y1, cols)


def estrellas(L, t, D, n, y1, semilla=3):
    R = Azar(semilla)
    for i in range(n):
        x, y, f, g = R() * L.w, R() * y1, R(), R()
        k = .5 + .5 * math.sin((t / D * (1 + i % 3) + f) * TAU)
        L.px(x, y, '#f3f0ec', .2 + .55 * k * (.4 + g * .6))
        if g > .9 and k > .8:
            destello(L, int(x), int(y), 2, '#ffffff', (k - .8) * 4)


def luna(L, x, y, r):
    L.brillo(x, y, r * 3.5, '#c9d0ff', .22)
    L.disco(x, y, r, '#e8e4d8')
    L.disco(x + 3, y - 2, r * .9, '#f6f2e6')
    for dx, dy, rr in ((-4, 2, 2.5), (3, 4, 1.6), (-1, -5, 1.4)):
        L.disco(x + dx, y + dy, rr, '#cfc9ba')


def ciudad(L, base, semilla, col, t, alto=(16, 44), ventanas=.5, luz='#f2c14e'):
    R = Azar(semilla)
    x = -4
    while x < L.w:
        w, h = 10 + int(R() * 18), alto[0] + int(R() * (alto[1] - alto[0]))
        L.rect(x, base - h, w - 1, h, col)
        if R() > .7:
            L.rect(x + w // 2 - 1, base - h - 5, 1, 5, col)
            if (t * 1.3 + R()) % 1 < .5:
                L.px(x + w // 2 - 1, base - h - 6, '#ff3b44')
        for wy in range(base - h + 3, base - 3, 4):
            for wx in range(x + 2, x + w - 3, 3):
                r = R()
                if r < ventanas:
                    parp = (t * .5 + r * 7) % 1 < .04
                    L.px(wx, wy, luz, .25 if parp else .55 + r * .4)
        x += w


def andamio(L, xs, ys, y0, y1, col='#1d1a28', hi='#2c2840'):
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            L.linea(xs[i] + 2, ys[j], xs[i + 1], ys[j + 1], col)
    for x in xs:
        L.rect(x, y0, 3, y1 - y0, col)
        L.rect(x, y0, 1, y1 - y0, hi)
    for y in ys:
        L.rect(xs[0], y, xs[-1] - xs[0] + 3, 3, col)
        L.rect(xs[0], y, xs[-1] - xs[0] + 3, 1, hi)


def grua(L, x, suelo, t, gx=None, gy=46):
    """Torre de grúa de celosía con pluma, gancho que se mece y baliza roja."""
    top = 10
    for y in range(top, suelo, 8):
        L.linea(x, y, x + 8, y + 8, '#2a2638')
        L.linea(x + 8, y, x, y + 8, '#2a2638')
    L.rect(x, top, 1, suelo - top, '#3a3550')
    L.rect(x + 8, top, 1, suelo - top, '#3a3550')
    L.rect(x - 150, top, 180, 3, '#3a3550')
    for xx in range(x - 150, x + 30, 6):
        L.linea(xx, top + 3, xx + 3, top, '#2a2638')
    L.rect(x + 18, top + 3, 10, 8, '#2a2638')
    L.rect(x - 4, top - 4, 16, 6, '#3a3550')
    L.rect(x - 2, top - 3, 5, 3, '#f2c14e', .6)
    on = (t * 1.4) % 1 < .5
    L.rect(x + 3, top - 8, 3, 3, '#ff3b44' if on else '#5a1a1d')
    if on:
        L.brillo(x + 4.5, top - 6.5, 9, '#ff3b44', .7)
    gx = x - 90 if gx is None else gx
    hx_ = gx + math.sin(t * 1.7) * 3
    L.rect(gx - 4, top + 3, 9, 3, '#4a4560')
    L.linea(gx, top + 6, hx_, gy, '#5c6478')
    L.rect(hx_ - 3, gy, 7, 4, '#7d879c')
    L.linea(hx_, gy + 4, hx_, gy + 9, '#b0b8c8')
    L.linea(hx_, gy + 9, hx_ + 4, gy + 7, '#b0b8c8')
    L.px(hx_ + 4, gy + 6, '#b0b8c8')
    return hx_


def cono(L, x, suelo):
    for i in range(16):
        w = 2 + i * .6
        col = BLANCO if 4 < i < 8 or 10 < i < 13 else '#e8642a'
        L.rect(x - w / 2, suelo - 18 + i, w, 1, col)
        L.px(x - w / 2, suelo - 18 + i, '#ff9a5a')
    L.rect(x - 9, suelo - 3, 18, 3, '#9a3c1c')


def motas(L, t, D, n, semilla, y0, y1, col='#c9c3d8'):
    R = Azar(semilla)
    for i in range(n):
        x0, y, f = R() * L.w, y0 + R() * (y1 - y0), R()
        u = (t / D + f) % 1
        L.px((x0 + u * 30) % L.w, y + math.sin(u * TAU * 2 + i) * 3, col, .35 * math.sin(u * math.pi))


def iris(L, t, D, cx, cy, abre=.45, cierra=.45):
    rmax = math.hypot(L.w, L.h)
    if t < abre:
        L.iris(cx, cy, rmax * sale(t / abre))
    elif t > D - cierra:
        L.iris(cx, cy, rmax * (1 - entra((t - D + cierra) / cierra)))


def pop(L, texto, x, y, edad, col='#ffd65a', esc=2, dur=.5):
    """Texto de cómic que aparece con un rebote y se desvanece."""
    if not 0 <= edad < dur:
        return
    k = rebota(edad / .15)
    a = 1 if edad < dur - .15 else (dur - edad) / .15
    yy = y - (1 - k) * 6 - edad * 10
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (2, 2)):
        L.texto(texto, x + dx, yy + dy, INK, esc, 'centro', a)
    L.texto(texto, x, yy, col, esc, 'centro', a)


# ---------------------------------------------------------------- portada
def portada(t):
    D, W, H, FL = 7.2, 414, 144, 128
    L = Lienzo(W, H)
    cielo(L, FL, ['#06050c', '#0d0a1a', '#181230', '#2a1b3f', '#3d2347'])
    luna(L, 46, 26, 11)
    estrellas(L, t, D, 70, 96, 3)
    ciudad(L, FL, 11, '#120f22', t, (14, 46), .35)
    grua(L, 380, FL, t)
    andamio(L, [144, 268, 396], [36, 82], 0, FL)

    # el letrero: se enciende después de los martillazos
    golpes = (2.575, 3.325)
    sacude = sum(resorte(t - g, 1.6, 34, 9) for g in golpes if t >= g)
    if t < 3.7:
        enc = 0.0
    elif t < 4.3:
        enc = 1.0 if int((t - 3.7) * 20) in (0, 1, 3, 6, 7, 8, 10, 11) else .15
    else:
        enc = 1.0
    sx, sy, sw, sh = 150, 14 + round(sacude), 250, 68
    for px_ in (164, 380):
        L.rect(px_, sy + sh, 6, FL - sy - sh, '#3a3f4e')
        L.rect(px_, sy + sh, 1, FL - sy - sh, '#6b7387')
        L.rect(px_ + 5, sy + sh, 1, FL - sy - sh, '#22252f')
    for i, g in enumerate(golpes):  # remache: se pone al rojo y se enfría
        e = t - g
        if e >= 0:
            c = mezcla('#ffe08a', '#c3cad8', clamp(e / 1.2, 0, 1))
            L.rect(164, 109 + i * 2, 6, 2, c)
            L.brillo(167, 110 + i * 2, 8, '#ff9a3a', .6 * max(0, 1 - e / .9))
    L.rect(sx - 2, sy - 2, sw + 4, sh + 4, INK)
    L.rect(sx, sy, sw, sh, '#171a28')
    L.rect(sx + 3, sy + 3, sw - 6, sh - 6, '#1d2133')
    L.rect(sx, sy, sw, 4, '#d97757')
    L.rect(sx, sy, sw, 1, '#f0a385')
    L.rect(sx, sy + sh - 3, sw, 3, '#2d344a')
    for i, (bx, by) in enumerate([(sx + 6 + k * 10, sy + 8) for k in range(25)] +
                                 [(sx + 6 + k * 10, sy + sh - 8) for k in range(25)]):
        on = enc > .5 and (i + int(t * 10)) % 3 != 0
        L.rect(bx - 1, by - 1, 3, 3, '#ffd65a' if on else '#3a3328')
        if on:
            L.brillo(bx + .5, by + .5, 5, '#ffb84a', .45 * enc)
    blanco = mezcla('#3a3648', '#fff6ea', enc)
    L.texto('JUAN JOSÉ GÓMEZ', sx + sw / 2 + 2, sy + 22, '#090810', 3, 'centro')
    L.texto('JUAN JOSÉ GÓMEZ', sx + sw / 2, sy + 20, blanco, 3, 'centro')
    L.texto('DESARROLLO · DATOS · AGENTES IA', sx + sw / 2, sy + 43, mezcla('#3a3648', '#f2c14e', enc), 1, 'centro')
    L.texto('UCN · ANTOFAGASTA, CHILE', sx + sw / 2, sy + 51, mezcla('#2e2a3a', '#8c95a8', enc), 1, 'centro')
    if enc > .5:
        for k in range(9):
            L.brillo(sx + 40 + k * 21, sy + 27, 22, '#ffe2b0', .16)
        L.brillo(sx + sw / 2, FL, 120, '#ffb84a', .1)
        # una polilla que da vueltas a la luz
        a = t * 5
        L.px(sx + sw - 30 + math.cos(a) * 9, sy - 4 + math.sin(a * 1.7) * 4, '#c9c3d8')
    viga(L, FL)
    cono(L, 402, FL)
    L.rect(12, FL - 9, 22, 9, '#b8102a')  # caja de herramientas
    L.rect(12, FL - 9, 22, 2, '#e0323c')
    L.rect(19, FL - 12, 8, 3, '#4a4560')
    motas(L, t, D, 18, 4, 40, FL - 4)

    # Atacamito
    x0, objetivo = 118, (164, 112)
    if t < 1.8:
        x = lerp(-40, x0, t / 1.8)
        p = atacamito(L, x, FL, paso=ciclo_paso(x), martillo=-1.95 + .08 * math.sin(t * 9), mira=(2, 0),
                  cara='parpadeo' if 1.1 < t < 1.2 else 'normal')
        for i in range(2):
            u = (t * .9 + i * .5) % 1
            nota(L, p['cabeza'][0] + 12 + u * 10, p['cabeza'][1] - 18 - u * 14, '#f3f0ec', 1 - u, i % 2 == 1)
    elif t < 3.7:
        ph = (t - 2.2) / .75
        hombro = (x0 + 20, FL - 14)
        th = math.atan2(objetivo[1] - hombro[1], objetivo[0] - hombro[0])
        if t < 2.2:
            b, prev = lerp(-1.95, pose_martillo(0, th), suave((t - 1.8) / .4)), None
        else:
            b, prev = pose_martillo(min(ph, 2), th), pose_martillo(min(ph, 2) - .07, th)
        e = min([t - g for g in golpes if t >= g] or [9])
        cara = 'esfuerzo' if t > 2.3 and .3 < ph % 1 < .75 else 'normal'
        atacamito(L, x0, FL, martillo=b, estela=prev if t > 2.2 else None, cara=cara,
              mira=(1, -2) if t < 2.2 else (2, 0), sq=resorte(e, .1, 26, 8) + (resorte(t - 1.8, .18, 20, 7)),
              casco=(0, -max(0, resorte(e, 4, 24, 7))))
        if 1.85 < t < 2.3:
            globo(L, x0 - 30, 64, '?', k=(t - 1.85) / .15)
        for i, g in enumerate(golpes):
            chispas(L, *objetivo, t - g, 40 + i)
            if 0 <= t - g < .12:
                L.off = (round(resorte(t - g, 2, 60, 10)), 0)
    elif t < 6.2:
        # se enciende: mira, se emociona, salta y saluda
        b = pose_martillo(0, 0)
        if t < 4.6:
            cara = 'sorpresa' if t < 4.3 else 'estrellas'
            atacamito(L, x0, FL, martillo=b, cara=cara, mira=(2, -2), boca='o' if t < 4.3 else 'abierta',
                  casco=(0, -2 if t < 3.8 else 0))
        else:
            u = (t - 4.6) / .5
            h = 24 * math.sin(math.pi * u) if u < 1 else 0
            sq = .25 if t < 4.66 else (-.18 if u < .5 else -.05) if u < 1 else resorte(t - 5.1, .22, 24, 8)
            if t < 5.1:
                atacamito(L, x0, FL, h=h, sq=sq, martillo=b - .6, cara='estrellas', boca='abierta',
                      izq=(-10, -18), mano_izq='abierta', casco=(0, -max(0, h * .25 - 2)))
            else:
                w = math.sin((t - 5.1) * 14)
                atacamito(L, x0, FL, sq=sq, martillo=b, cara='feliz', boca='abierta', izq=(-12 + w * 4, -18 + abs(w) * 2),
                      mano_izq='abierta', casco=(0, -max(0, resorte(t - 5.1, 3, 22, 8))))
                globo(L, x0 - 62, 54, '¡HOLA!', esc=2, k=(t - 5.15) / .2, cola=40)
            polvo(L, x0 - 16, FL - 2, t - 4.64, 7, fuerza=.8)
            polvo(L, x0 + 16, FL - 2, t - 4.64, 8, fuerza=.8)
            polvo(L, x0 - 18, FL - 2, t - 5.1, 9, 8)
            polvo(L, x0 + 18, FL - 2, t - 5.1, 10, 8)
    else:
        x = x0 - (t - 6.2) * 160
        atacamito(L, x, FL, paso=ciclo_paso(-x), martillo=-1.95, mira=(-2, 0), lean=-1)
    L.vineta(.3)
    iris(L, t, D, 270, 60, .5, .45)
    return L, D


# ---------------------------------------------------------------- foreman
AGENTES = (('CLAUDE', '#d97757', 82), ('CODEX', '#10a37f', 64), ('GEMINI', '#6aafff', 47))


def foreman(t):
    D, T = 4.5, 1.5
    L = Lienzo(SW, SH)
    FL = 100
    cielo(L, FL, ['#0b0a12', '#12101e', '#191527'])
    for x in range(0, SW, 12):  # pared de bloques del taller
        for y in range(16 if x % 24 else 22, FL, 12):
            L.rect(x + 1, y, 10, 1, '#1b1828')
    andamio(L, [140, 198], [10, 40, 66, 92], 0, FL)
    # lámpara que se mece
    lx = 70 + math.sin(t / D * TAU) * 4
    L.linea(70, 0, lx, 16, '#4a4560')
    L.trapecio(16, 21, lx - 4, lx + 4, lx - 7, lx + 7, '#3a3550')
    L.rect(lx - 2, 21, 4, 1, '#fff1c0')
    L.foco(lx, 21, 12, lx + 6, FL, 70, '#ffe2b0', .16)
    viga(L, FL)
    placa(L, 'FOREMAN', '#f2c14e')
    tarea = int(t / T)
    u = (t % T) / T * T  # segundos dentro de la tarea

    # monitores de los agentes, con la cuota que les queda
    for i, (nom, col, base) in enumerate(AGENTES):
        mx, my = 146, 14 + i * 26
        recibidas = (tarea > i) + (tarea == i and u > 1.22)
        cuota = base - 12 * recibidas + 12 * t / D
        flash = max(0, 1 - (u - 1.22) / .3) if tarea == i and u > 1.22 else 0
        panel(L, mx, my, 48, 22, col)
        L.rect(mx + 2, my + 3, 44, 17, mezcla('#0e1420', col, .12 + .5 * flash))
        L.texto(nom, mx + 4, my + 5, col)
        L.texto('%d%%' % cuota, mx + 44, my + 5, BLANCO, 1, 'der')
        for k in range(10):
            on = k < round(cuota / 10)
            L.rect(mx + 4 + k * 4, my + 14, 3, 3, col if on else '#2a2638')
            if on and k == round(cuota / 10) - 1:
                L.rect(mx + 4 + k * 4, my + 14, 3, 1, '#ffffff', .5)
        L.brillo(mx + 24, my + 11, 22, col, .12 + .6 * flash)
        if flash:
            pop(L, '+1', mx - 6, my + 2, u - 1.22, col, 1, .5)

    # cinta transportadora
    L.rect(0, 86, 128, 4, '#3a3f4e')
    L.rect(0, 86, 128, 1, '#7d879c')
    for k in range(-1, 18):
        xr = k * 8 - (t * 40) % 8
        L.rect(xr, 87, 4, 2, '#2b2f3a')
    L.rect(0, 90, 128, 6, '#22252f')
    for k in range(8):
        L.disco(6 + k * 16, 93, 2.5, '#4c5466')
        a = t * 10
        L.px(6 + k * 16 + math.cos(a) * 1.5, 93 + math.sin(a) * 1.5, '#a9b3c8')
    L.rect(4, 96, 3, FL - 96, '#2b2f3a')
    L.rect(120, 96, 3, FL - 96, '#2b2f3a')

    # el bloque de código de esta tarea (y la de antes, que todavía vuela)
    SINT = ['#c792ea', '#82aaff', '#c3e88d', '#f78c6c', '#89ddff', '#ffcb6b']

    def bloque(x, y, semilla, sello, giro=0):
        L.rect(x - 1, y - 1, 24, 14, INK)
        L.rect(x, y, 22, 12, '#1e2433')
        L.rect(x, y, 22, 2, '#3a4258')
        for k, c in enumerate(('#ff5f56', '#ffbd2e', '#27c93f')):
            L.px(x + 2 + k * 2, y, c)
        R = Azar(semilla)
        for j in range(4):
            cx = x + 2 + (2 if j % 2 else 0) + giro
            for _ in range(2):
                largo = 2 + int(R() * 6)
                L.rect(cx, y + 4 + j * 2, min(largo, x + 20 - cx), 1, SINT[int(R() * 6)])
                cx += largo + 1
        if sello:
            L.rect(x + 13, y + 3, 8, 7, '#27c93f')
            L.texto('✓', x + 14, y + 4, INK)

    for k in (tarea - 1, tarea):
        if k < 0 and t > .1:
            k += 3
        uu = t - (k % 3) * T if k >= 0 else t + T
        uu %= D
        if uu < .55:
            bx = lerp(-24, 115, sale(uu / .55))
            bloque(bx, 74, k * 7 + 1, False)
        elif uu < .8:
            bloque(115, 74, k * 7 + 1, uu > .7)
        elif uu < 1.22:
            i = k % 3
            v = (uu - .8) / .42
            ex, ey = 146 + 13, 14 + i * 26 + 5
            bx, by = lerp(115, ex, v), lerp(74, ey, v) - math.sin(v * math.pi) * 26
            if v < .9:
                bloque(bx, by, k * 7 + 1, True)
            for j in range(1, 4):  # estela
                vv = max(0, v - j * .06)
                L.px(lerp(115, ex, vv) + 11, lerp(74, ey, vv) - math.sin(vv * math.pi) * 26 + 6, '#ffd65a', .5 - j * .12)

    # Clawd: espera el bloque, lo martilla y lo lanza al agente que tiene cuota
    x = 80
    th = math.atan2(78 - (FL - 14), 126 - (x + 20))
    ph = (u - .35) / .7
    i = tarea % 3
    if u < .35:
        b, prev, cara, mira = pose_martillo(0, th), None, 'decidido', (-2, 0)
    elif u < 1.05:
        b, prev = pose_martillo(ph, th), pose_martillo(ph - .07, th)
        cara, mira = ('esfuerzo' if .3 < ph < .75 else 'decidido'), (2, 0)
    else:
        b, prev = pose_martillo(0, th) - .3 * math.sin(min(1, (u - 1.05) / .3) * math.pi), None
        cara, mira = 'feliz', (2, -2 + i)
    e = u - .7
    clawd(L, x, FL, martillo=b, estela=prev, cara=cara, mira=mira, sq=resorte(e, .1, 26, 8),
          casco=(0, -max(0, resorte(e, 3, 24, 7))), izq=(-8, 4 + math.sin(t * 3)), mano_izq='abierta' if u > 1.05 else 'puno')
    chispas(L, 126, 78, e, tarea + 3, n=10)
    if 0 <= e < .1:
        L.off = (0, 1)
    # registro de la tarea
    L.texto('TAREA #%d > %s' % (12 + tarea, AGENTES[i][0]), 8, 106, mezcla('#5a6072', AGENTES[i][1], .7))
    L.vineta(.25)
    return L, D


# ---------------------------------------------------------------- UFC
def ufc(t):
    D = 4.0
    L = Lienzo(SW, SH, '#08070a')
    FL = 98
    # público con flashes de cámaras
    R = Azar(2)
    for fila in range(3):
        for k in range(26):
            x, y = k * 8 + (fila % 2) * 4 + R() * 3, 30 + fila * 9 + R() * 2
            col = ('#15121a', '#1b1720', '#221c26')[fila]
            L.disco(x, y, 3.2, col)
            L.rect(x - 4, y + 2, 8, 7, col)
    R = Azar(int(t * FPS) * 7 + 1)
    for _ in range(3):
        if R() > .45:
            fx, fy = R() * SW, 26 + R() * 20
            destello(L, int(fx), int(fy), 3, '#ffffff', .9)
            L.brillo(fx, fy, 10, '#ffffff', .4)
    # rig de luces arriba
    L.rect(0, 0, SW, 6, '#121016')
    for k in range(4):
        lx = 30 + k * 46
        L.rect(lx - 5, 4, 10, 5, '#2a2638')
        L.rect(lx - 3, 8, 6, 1, '#fff6dc')
        L.foco(lx, 9, 8, lx + (100 - lx) * .3, FL, 46, '#fff1d0', .1)
    # reja del octágono
    for k in range(-60, SW + 60, 7):
        L.linea(k, 22, k + 54, 76, '#2c303c')
        L.linea(k + 54, 22, k, 76, '#2c303c')
    for y, col in ((18, '#b8102a'), (74, '#1d4fa0')):
        L.rect(0, y, SW, 5, col)
        L.rect(0, y, SW, 1, '#ffffff', .25)
        L.rect(0, y + 4, SW, 1, '#000000', .4)
    for x in (8, 100, 192):
        L.rect(x - 3, 14, 6, 66, '#141218')
        L.rect(x - 3, 14, 1, 66, '#3a3f4e')
        L.rect(x - 4, 14, 8, 4, '#2a2638')
    # lona con el logo y perspectiva
    L.degradado(0, 79, SW, FL - 79, ['#2a2622', '#3a3530'])
    L.elipse(100, 90, 40, 6, '#4a1018')
    L.elipse(100, 90, 36, 5, '#3a3530')
    L.texto('UCN', 100, 88, '#5a1a20', 1, 'centro')
    L.rect(0, FL, SW, SH - FL, '#141210')
    L.rect(0, FL, SW, 1, '#4a4540')

    # el gato de Juan boxea en estilo anime: guardia que rebota, jab, jab, recto y gancho al saco, esquiva, provoca,
    # ráfaga de golpes y uppercut con ¡POW!, y celebra. Cada pose sale de la hoja de Gemini (sprites/gato-boxeador)
    golpes = [(.52, 'jab'), (.85, 'jab'), (1.15, 'recto'), (1.4, 'gancho'), (2.58, 'jab'), (2.66, 'jab'), (2.74, 'jab'),
              (2.82, 'jab'), (3.05, 'recto')]
    x = 92
    gx0 = 145
    giro = sum((.25 if k == 'recto' else .17 if k == 'gancho' else .09) * math.exp(-(t - g) * 3) * math.sin((t - g) * 9)
               for g, k in golpes if t >= g)
    giro += sum((.25 if k == 'recto' else .17 if k == 'gancho' else .09) * math.exp(-(t + D - g) * 3)
                * math.sin((t + D - g) * 9) for g, k in golpes)  # lo que quedaba meciéndose de la vuelta anterior
    # saco colgado de la cadena
    px_, py_ = gx0, 8
    for j in range(6):
        L.rect(px_ - 1 + math.sin(giro) * j * 3, py_ + j * 3, 2, 2, '#7d879c')
    top = py_ + 18
    for j in range(42):
        cx = px_ + math.sin(giro) * (18 + j)
        w = 20 if 2 < j < 39 else 16
        col = '#b8102a' if j not in (6, 7, 34, 35) else '#1a1416'
        L.rect(cx - w / 2, top + j * math.cos(giro), w, 2, col)
        L.rect(cx - w / 2, top + j * math.cos(giro), 3, 2, '#e0323c' if col != '#1a1416' else col)
        L.rect(cx + w / 2 - 3, top + j * math.cos(giro), 3, 2, '#7a0c18' if col != '#1a1416' else col)
    L.texto('UFC', px_ + math.sin(giro) * 36, top + 18, '#ffd65a', 1, 'centro')

    pose, desde, previa = GATO_SEC[0][1], 0.0, None
    for k, (tk, pk) in enumerate(GATO_SEC):
        if t >= tk:
            pose, desde, previa = pk, tk, GATO_SEC[k - 1][1] if k else GATO_SEC[-1][1]
    edad = t - desde
    dx, h = 0.0, 0.0
    if pose in (0, 1):  # guardia: rebota en la punta de los pies
        h = abs(math.sin(t * TAU * 2.5)) * 2
    if pose in (3, 5, 6, 10):  # el golpe empuja el cuerpo hacia el saco
        dx = 3 * math.exp(-edad * 10)
    if pose == 7:  # esquiva: se va atrás
        dx = -5 * suave(min(1, edad / .1))
    if pose == 9:  # provoca: se mece
        h = abs(math.sin(edad * 9)) * 1.5
    if pose == 8:  # uppercut: se mete bajo el saco y salta
        h = 14 * math.sin(math.pi * clamp(edad / .28, 0, 1))
        dx = 16 * sale(clamp(edad / .08, 0, 1)) * (1 - suave(clamp((edad - .2) / .1, 0, 1)))
    if pose == 11:  # celebra: saltitos
        h = 6 * abs(math.sin(edad * 11)) * (1 - clamp(edad / .55, 0, 1) * .5)
    estir = resorte(edad, .07, 30, 9)  # squash & stretch en cada cambio de pose
    sx, sy = 1 - estir * .5, 1 + estir
    if pose == 10:  # ráfaga: tiembla
        dx += math.sin(t * 90) * 1.2
    L.elipse(x + dx, FL, 15 * (1 - h / 40), 2.2, '#000000', .45)
    estela = previa if edad < .06 and previa != pose and pose in (3, 5, 6, 8, 10) else None

    def gato(cuadro_, esc, off):
        X, S = (x + dx) * esc + off[0], (FL - h) * esc + off[1]
        if estela is not None:
            sprites.pegar(cuadro_, 'gato-boxeador.webp', 4, 3, estela, X - 4 * esc, S, GATO_ESC, alfa=.35)
        sprites.pegar(cuadro_, 'gato-boxeador.webp', 4, 3, pose, X, S, GATO_ESC, sx=sx, sy=sy)

    L.capas = [gato]
    for g, k in golpes:  # gotas de sudor que saltan por detrás del gato
        gota(L, x + 14, FL - 54, t - g - .05, 30)
        gota(L, x - 2, FL - 56, t - g - .1, -25)
    marcar_frente(L)
    for g, k in golpes:
        e = t - g
        if 0 <= e < .12:
            hx_ = gx0 - 10
            L.brillo(hx_, 52, 16, '#ffffff', .9 * (1 - e / .12))
            for a in (-.6, 0, .6):
                L.linea(hx_ + 2, 52 + a * 8, hx_ + 10, 52 + a * 14, '#ffffff', 1, 1 - e / .12)
            if k == 'recto':
                L.off = (round(resorte(e, 2, 60, 10)), 0)
        if k == 'recto':
            pop(L, '¡POW!', gx0 - 20, 30, e - .02, '#ffd65a', 2, .55)

    # pronóstico y Monte Carlo
    panel(L, 4, 4, 84, 26, '#ff5a64')
    L.texto('ROJO 66%', 7, 7, '#ff6774')
    L.texto('34% AZUL', 85, 7, '#6aafff', 1, 'der')
    L.rect(7, 14, 78, 3, '#1d4fa0')
    lleno = 78 * .66 * suave(t / 1.5)
    L.rect(7, 14, lleno, 3, '#d0202c')
    L.rect(7, 14, lleno, 1, '#ff8a8a')
    L.texto('MONTE CARLO %d' % min(10000, int(t / (D - .5) * 10000)), 7, 21, '#8c95a8')
    panel(L, 150, 82, 46, 30, '#ffd65a')
    for j, (nom, p_, col) in enumerate((('KO', .58, '#ffd65a'), ('SUB', .08, '#c792ea'), ('DEC', .33, '#89ddff'))):
        hgt = 18 * p_ / .58 * min(1, t / (D - .5))
        L.rect(154 + j * 14, 104 - hgt, 10, hgt, col)
        L.rect(154 + j * 14, 104 - hgt, 10, 1, '#ffffff', .5)
        L.texto(nom, 159 + j * 14, 106, col, 1, 'centro')
    R = Azar(int(t * FPS) + 99)
    for _ in range(4):  # simulaciones que caen en su columna
        j = 0 if R() < .58 else 1 if R() < .2 else 2
        L.px(155 + j * 14 + R() * 8, 84 + R() * 6, ('#ffd65a', '#c792ea', '#89ddff')[j])
    cerrar_frente(L)
    L.vineta(.35)
    return L, D


GATO_ESC = .39
# (desde cuándo, qué pose de la hoja): 0 guardia, 1 guardia baja, 2 carga jab, 3 jab, 4 carga recto, 5 recto,
# 6 gancho, 7 esquiva, 8 uppercut, 9 provoca, 10 ráfaga, 11 celebra
GATO_SEC = [(0, 0), (.15, 1), (.3, 0), (.42, 2), (.5, 3), (.66, 0), (.74, 2), (.82, 3), (.98, 4), (1.12, 5), (1.36, 6),
            (1.55, 1), (1.7, 7), (2.0, 9), (2.45, 1), (2.55, 10), (2.92, 4), (3.02, 8), (3.3, 11), (3.85, 0)]


# ---------------------------------------------------------------- Velo
def velo(t):
    D, BPM = 4.8, 100  # 8 pulsos: el bucle cierra justo
    L = Lienzo(SW, SH)
    FL = 98
    beat = t * BPM / 60
    pulso = beat % 1
    g = math.exp(-pulso * 5)
    cielo(L, FL, ['#0a0810', '#140c1a', '#221022'])
    for k in range(5):  # luces de la pieza que barren
        a = math.sin(t / D * TAU * (1 + k % 2) + k) * .5
        L.foco(20 + k * 40, 0, 4, 20 + k * 40 + a * 60, FL, 30, ('#ff3b44', '#6a3aff')[k % 2], .05 + .04 * g)
    # ventana de Velo
    wx, wy, ww, wh = 94, 10, 102, 80
    panel(L, wx, wy, ww, wh, '#ff3b44')
    L.rect(wx, wy, ww, 7, '#1d1a28')
    for k, c in enumerate(('#ff5f56', '#ffbd2e', '#27c93f')):
        L.rect(wx + 3 + k * 4, wy + 2, 2, 2, c)
    L.texto('VELO 0.9.1', wx + ww / 2, wy + 1, '#8c95a8', 1, 'centro')
    # portada del disco con un vinilo que gira
    ax, ay = wx + 5, wy + 11
    L.degradado(ax, ay, 24, 24, ['#ff3b44', '#8a1020', '#2a0a18'])
    a = t * 4
    L.disco(ax + 12, ay + 12, 8, '#0c0a12')
    L.disco(ax + 12, ay + 12, 3, '#ff3b44')
    L.px(ax + 12 + math.cos(a) * 5, ay + 12 + math.sin(a) * 5, '#5a5068')
    L.px(ax + 12 + math.cos(a + 2) * 6, ay + 12 + math.sin(a + 2) * 6, '#3a3448')
    L.texto('EN VIVO', wx + 34, wy + 11, BLANCO)
    L.texto('SPOTIFY CONNECT', wx + 34, wy + 19, '#8c95a8')
    prog = t / D
    L.rect(wx + 34, wy + 29, 58, 2, '#2a2638')
    L.rect(wx + 34, wy + 29, 58 * prog, 2, '#ff3b44')
    L.rect(wx + 33 + 58 * prog, wy + 28, 2, 4, BLANCO)
    # letras sincronizadas: se llenan de color al ritmo
    lineas = ('LETRAS SINCRONIZADAS', 'COLA Y ECUALIZADOR', 'HECHO EN RUST Y QT')
    actual = int(beat / 2.67) % 3
    for k, txt in enumerate(lineas):
        y = wy + 40 + k * 9
        if k == actual:  # la línea que suena se pinta letra a letra y un cursor rojo la subraya
            frac = (beat / 2.67) % 1
            L.texto(txt, wx + 5, y, '#5a5068')
            w = ancho_texto(txt) * frac
            sub = L.c[int(y):int(y) + 6, int(wx + 5):int(wx + 5 + w)]
            m = sub.sum(axis=2) > 200
            sub[m] = (255, 236, 236)
            L.rect(wx + 5, y + 7, w, 1, '#ff3b44')
        else:
            L.texto(txt, wx + 5, y, '#4a4256' if k > actual else '#8a6a78')
    # ecualizador de 10 bandas
    for k in range(10):
        f = k / 9
        hgt = 1 + 5 * (.5 + .5 * math.sin(t / D * TAU * (2 + k % 3) + k * 1.3)) * (1 - f * .4) * (.5 + .5 * g)
        bx = wx + ww - 46 + k * 4
        for j in range(int(hgt)):
            L.rect(bx, wy + wh - 4 - j, 3, 1, '#ff3b44' if j > 4 else '#d81b24' if j > 2 else '#7a1218')
        L.rect(bx, wy + wh - 4 - hgt, 3, 1, '#ffb0b4')
    L.brillo(wx + ww / 2, wy + wh / 2, 70, '#ff3b44', .08 + .06 * g)

    # parlante que late
    px_, py_ = 2, 58
    L.rect(px_, py_, 26, 40, '#16141e')
    L.rect(px_, py_, 26, 1, '#2e2a40')
    for cy, r in ((py_ + 12, 8), (py_ + 30, 6)):
        L.disco(px_ + 13, cy, r, '#0c0a12')
        L.disco(px_ + 13, cy, r - 2 + g * 1.2, '#2a2638')
        L.disco(px_ + 13, cy, 2 + g, '#4a4560')
    for k in range(2):  # ondas del bajo
        rr = 10 + ((pulso + k * .5) % 1) * 20
        for j in range(20):
            aa = -1.2 + j / 19 * 2.4
            L.px(px_ + 13 + math.cos(aa) * rr, py_ + 12 + math.sin(aa) * rr, '#ff3b44', .5 * (1 - (pulso + k * .5) % 1))
    L.rect(0, FL, SW, SH - FL, '#120c14')
    for k in range(0, SW, 20):  # pista de baile con reflejos
        on = (k // 20 + int(beat)) % 3 == 0
        L.rect(k, FL, 19, SH - FL, '#2a1020' if on else '#170e18')
        L.rect(k, FL, 19, 1, '#ff3b44' if on else '#2a1a28', .7)

    # El gato: cabecea en cada pulso, alterna patitas arriba y marca el paso; la cola y el cascabel van al ritmo,
    # la oreja se sacude en el contratiempo y en el último compás salta con las dos patitas arriba
    nb = int(beat)
    lado = nb % 2
    sq = .12 * g - .03
    arriba = (13, -17 + 4 * pulso) if lado else (6, 6)
    arriba_i = (-6, 6) if lado else (-13, -17 + 4 * pulso)
    x = 60 + (2 if lado else -2) * suave(pulso * 3)
    cara = 'feliz' if (nb // 4) % 2 else 'dormido'
    boca = 'abierta' if pulso < .3 else 'sonrisa'
    hg = 0
    if nb == 6:  # anticipa: se agacha con las dos patitas arriba
        arriba, arriba_i = (13, -16), (-13, -16)
        sq = .18 * suave(pulso)
    if nb == 7:  # salta y cae justo al cerrar el bucle
        arriba, arriba_i = (14, -20), (-14, -20)
        hg = 12 * math.sin(math.pi * pulso)
        sq = -.1 * math.sin(math.pi * pulso)
        cara, boca = 'estrellas', 'abierta'
    p = gata(L, x, FL, t, h=hg, sq=sq, lean=(1 if lado else -1), der=arriba, izq=arriba_i, cara=cara, boca=boca,
             pie=(1 if lado else 0) if pulso < .25 and nb < 6 else -1, oreja=max(0, math.sin((beat + .5) * TAU)) ** 3,
             cola=beat / 2, cascabel=math.sin(beat * math.pi) * 1.2)
    if nb == 7:
        polvo(L, x, FL - 1, (pulso - .9) * .6, 4, 6, '#5a3a58', .4)
    for k in range(4):
        u = (t / D * 2 + k / 4) % 1
        nota(L, p['cabeza'][0] - 22 + k * 12 + math.sin(u * TAU + k) * 4, p['cabeza'][1] - 6 - u * 34,
             ('#ff3b44', BLANCO, '#ffb0b4', BLANCO)[k], 1 - u, k % 2 == 0)
    placa(L, 'VELO', '#ff3b44')
    L.vineta(.3)
    return L, D


# ---------------------------------------------------------------- Teatro La Divine
def teatro(t):
    D = 5.0
    L = Lienzo(SW, SH, '#0a0508')
    luces = tramo(t, [(0, 1, None), (1.0, 1, None), (1.5, .5, suave), (4.3, .5, None), (4.8, 1, suave), (5, 1, None)])
    telon = tramo(t, [(0, 0, None), (1.3, 0, None), (2.1, 1, suave), (4.2, 1, None), (4.9, 0, suave), (5, 0, None)])
    # sala: papel mural y apliques dorados
    L.degradado(0, 0, 112, SH, ['#2a0c14', '#1a070c', '#100408'])
    for x in range(4, 112, 12):
        for y in range(36, 80, 12):
            L.rect(x, y, 2, 2, '#3a1018')
    for x in (16, 56, 96):
        L.rect(x - 2, 30, 5, 6, '#d4a72c')
        L.rect(x - 1, 27, 3, 3, '#fff1c0')
        L.brillo(x, 28, 14, '#ffd27a', .35 * luces)
    # escenario a la derecha
    sx0, sx1, sy0, piso = 114, 198, 14, 78
    L.degradado(sx0, sy0, sx1 - sx0, piso - sy0, ['#1a0a10', '#2a1016', '#1a0a0e'])
    L.rect(sx0 - 4, piso, sx1 - sx0 + 8, 8, '#4a2a18')
    L.rect(sx0 - 4, piso, sx1 - sx0 + 8, 1, '#8a5a32')
    L.rect(sx0 - 4, piso + 8, sx1 - sx0 + 8, SH - piso - 8, '#140a0c')
    for k in range(8):
        on = telon > .5
        bx = sx0 + 4 + k * 11
        L.rect(bx, piso - 2, 3, 2, '#ffd27a' if on else '#5a4020')
        if on:
            L.brillo(bx + 1.5, piso - 2, 6, '#ffb84a', .45)
    # actor en el foco: baila con su bastón y al final hace la reverencia
    ax = 156
    if telon > .15:
        L.foco(ax, sy0 + 2, 6, ax, piso, 44, '#fff1d0', .5 * telon)
        L.elipse(ax, piso - 1, 18, 3, '#fff1d0', .25 * telon)
        rev = suave((t - 3.6) / .25) * (1 - suave((t - 4.15) / .25)) if 3.6 < t < 4.4 else 0
        sw_ = math.sin(t * 7) * 2 * (1 - rev)
        pie = abs(math.sin(t * 7)) * 2 * (1 - rev)
        L.rect(ax - 4, piso - 13, 3, 13 - pie, '#1a1424')
        L.rect(ax + 1, piso - 13 + pie, 3, 13 - pie, '#1a1424')
        L.rect(ax - 4, piso - 1, 4, 1, '#000000')
        cx_, cy_ = ax + sw_ * .4 + rev * 4, piso - 13
        L.trapecio(cy_ - 14 + rev * 5, cy_, cx_ - 5, cx_ + 5, cx_ - 6, cx_ + 6, '#3a2a5a')
        L.rect(cx_ - 1, cy_ - 13 + rev * 5, 2, 8, BLANCO)
        L.rect(cx_ - 1, cy_ - 12 + rev * 5, 2, 2, '#e0323c')
        hx_, hy_ = cx_ + sw_ * .3 + rev * 6, cy_ - 18 + rev * 7
        L.disco(hx_, hy_, 4, '#f0d8c0')
        L.px(hx_ + 1, hy_ - 1, INK)
        L.rect(hx_ - 4, hy_ - 4 - 7 * (1 - rev), 8, 7, '#141018')
        L.rect(hx_ - 4, hy_ - 5 - 7 * (1 - rev), 8, 1, '#e0323c')
        L.rect(hx_ - 6, hy_ - 4, 12, 2, '#141018')
        if rev > .3:  # el sombrero en la mano
            L.rect(cx_ + 8, cy_ - 6, 7, 6, '#141018')
        L.linea(cx_ + 5, cy_ - 10 + rev * 5, cx_ + 10 + sw_, cy_ - 16 + rev * 10, '#3a2a5a', 2)
        L.linea(cx_ + 10 + sw_, cy_ - 17 + rev * 10, cx_ + 10 + sw_, piso - 1, '#d4a72c', 1)
        L.rect(cx_ + 9 + sw_, cy_ - 19 + rev * 10, 3, 2, '#ffe08a')
    # telón de terciopelo: cada mitad se recoge hacia su lado
    mitad = (sx1 - sx0) / 2 * (1 - .82 * telon)
    for lado in (0, 1):
        x0 = sx0 if lado == 0 else sx1 - mitad
        n = 10
        for k in range(n):
            xx = x0 + k * mitad / n
            col = ('#8a1020', '#b8102a', '#d0202c', '#b8102a')[k % 4]
            L.rect(xx, sy0, mitad / n + 1, piso - sy0 + (1 if k % 2 else 0), col)
            L.rect(xx, sy0, 1, piso - sy0, '#ff5a64', .25)
        L.rect(x0 + (mitad - 3 if lado == 0 else 0), 40, 3, 4, '#d4a72c')  # cordón
    L.rect(sx0 - 2, 4, sx1 - sx0 + 4, 10, '#8a1020')
    for k in range(0, sx1 - sx0 + 2, 8):
        L.disco(sx0 + k + 3, 14, 4, '#8a1020')
        L.px(sx0 + k + 3, 16, '#d4a72c')
    L.rect(sx0 - 5, 2, 4, piso - 2, '#d4a72c')
    L.rect(sx0 - 5, 2, 1, piso - 2, '#ffe08a')
    L.rect(sx0 - 5, 2, sx1 - sx0 + 8, 3, '#d4a72c')
    L.rect(sx0 - 5, 2, sx1 - sx0 + 8, 1, '#ffe08a')
    L.texto('OBRA 1', (sx0 + sx1) / 2, 7, '#ffe08a' if telon > .5 else '#9a7a30', 1, 'centro')

    # público de atrás, en dos filas más pequeñas
    aplausos = 3.6 < t < 4.6
    for fila, (y, s) in enumerate(((70, 13), (84, 17))):
        for k in range(8):
            x = 2 + k * (s + 5) + fila * 6
            if x + s > 112:
                break
            L.rect(x, y - s, s, s + 4, '#6a0c16')
            L.rect(x, y - s, s, 1, '#d4a72c')
            if (k * 5 + fila * 3) % 4 != 1:
                hb = math.sin(t * 9 + k) if aplausos else 0
                col = ('#241c30', '#2c1f24', '#1c2430')[(k + fila) % 3]
                L.disco(x + s / 2, y - s - 1 + hb, s * .33, col)
                L.rect(x + s * .2, y - s + 2 + hb, s * .6, s * .5, col)
                if aplausos and int(t * 10 + k) % 2:
                    L.rect(x + s * .3, y - s - 2, 3, 2, mezcla(col, '#ffffff', .35))

    # la butaca D5 del pingüino, grande, adelante
    cx, base = 62, 100
    L.rect(cx - 33, 50, 66, 52, '#5a0a12')
    L.rect(cx - 32, 51, 64, 50, '#9a1222')
    L.rect(cx - 32, 51, 64, 2, '#d0202c')
    L.rect(cx - 33, 50, 66, 1, '#d4a72c')
    for k in range(4):
        L.rect(cx - 24 + k * 16, 51, 1, 48, '#7a0e1a')
    L.texto('D5', cx, 56, '#d4a72c', 1, 'centro')
    # Pingüino: espera mirando la sala, se pone los binoculares cuando se abre el telón, se enamora de la obra,
    # aplaude con las aletas y al final queda feliz
    bino, aletas, vaiven, boca, mira = 0.0, None, 0.0, None, (3, -2)
    if t < 1.5:
        cara = 'parpadeo' if .6 < t < .7 else 'normal'
        mira = (-2, -1) if t < .45 else (3, -2)
    elif t < 2.3:
        cara, boca = 'sorpresa', 'o'
        bino = suave((t - 1.6) / .3)
    elif t < 3.6:
        bino = 1 - suave((t - 2.3) / .25)
        cara = 'corazon' if bino < .5 else 'normal'
        vaiven = math.sin((t - 2.3) * 4.5) * 2
    elif t < 4.6:
        k = int(t * 10) % 2
        cara, boca = 'feliz', 'abierta'
        aletas = ((-.05, math.pi + .05) if k else (math.pi + .7, -.7))
    else:
        cara, boca = 'feliz', 'sonrisa'
    pp = pinguino(L, cx, base - 2, t, cara=cara, mira=mira, boca=boca, aletas=aletas, binoculares=bino,
                  vaiven=vaiven, sq=resorte(t - 3.6, .06, 30, 6) if aplausos else 0)
    if aletas and int(t * 10) % 2 and 'aleta0' in pp:  # el golpe del aplauso
        ax_, ay_ = (pp['aleta0'][0] + pp['aleta1'][0]) / 2, (pp['aleta0'][1] + pp['aleta1'][1]) / 2
        for dx_, dy_ in ((-5, -4), (0, -6), (5, -4)):
            L.linea(ax_ + dx_ * .5, ay_ + dy_ * .5, ax_ + dx_, ay_ + dy_, '#fff1c0', 1)
    for lado in (-1, 1):  # apoyabrazos por delante
        L.rect(cx + lado * 30 - 4, 84, 8, SH - 84, '#5a0a12')
        L.rect(cx + lado * 30 - 4, 84, 8, 2, '#d4a72c')
    L.rect(cx - 26, 96, 52, 6, '#b8102a')
    L.rect(cx - 26, 96, 52, 1, '#ff5a64')
    L.rect(cx - 26, 102, 52, SH - 102, '#3a0810')
    if 3.7 < t < 4.6:  # rosas al escenario
        for k in range(3):
            u = (t - 3.7 - k * .18) / .6
            if 0 < u < 1:
                rx, ry = lerp(80, 136 + k * 18, u), lerp(56, piso - 3, u) - math.sin(u * math.pi) * 30
                L.rect(rx, ry, 3, 3, '#e0323c')
                L.px(rx + 1, ry - 1, '#ff8a8a')
                L.rect(rx + 1, ry + 3, 1, 3, '#27c93f')
    if 2.3 < t < 3.6:
        for k in range(2):
            u = ((t - 2.3) / .9 + k * .5) % 1
            L.texto('♪', 86 + u * 6 + k * 6, 50 - u * 16, '#ff9aa0', 1, 'izq', 1 - u)

    L.oscurecer(1 - luces, '#05030a')
    if luces < .95:
        L.brillo(ax, 50, 40, '#fff1d0', .2 * telon)
        L.brillo(cx + 14, 74, 46, '#ffd8b0', .16 * telon)
    # panel de la reserva: el asiento queda bloqueado 10 minutos mientras se paga
    panel(L, 4, 4, 98, 24, '#7be09a')
    for k in range(8):
        for f in range(2):
            mio = k == 4 and f == 1
            col = ('#ffd65a' if t < .9 else '#7be09a') if mio else '#b8102a' if (k * 3 + f) % 5 == 0 else '#3a3f4e'
            L.rect(7 + k * 5, 7 + f * 5, 4, 4, col)
            if mio and t < .9 and int(t * 6) % 2:
                L.rect(7 + k * 5, 7 + f * 5, 4, 4, '#ffffff', .5)
    if t < .9:
        seg = 600 - int(t * 12)
        L.texto('D5 %d:%02d' % (seg // 60, seg % 60), 99, 7, '#ffd65a', 1, 'der')
        L.texto('BLOQUEADO', 99, 14, '#8c95a8', 1, 'der')
    else:
        k = clamp((t - .9) / .15, 0, 1)
        L.texto('D5', 99, 7, '#7be09a', 1, 'der')
        L.texto('✓ PAGADO', 99, 14 - (1 - rebota(k)) * 4, '#7be09a', 1, 'der')
    L.texto('TEATRO LA DIVINE', 7, 20, '#d4a72c')
    L.vineta(.3)
    return L, D



# ---------------------------------------------------------------- Rocas
def rocas(t):
    D = 5.0
    L = Lienzo(SW, SH)
    FL = 96
    cielo(L, 76, ['#1b1030', '#3a1a40', '#7a2a44', '#c2543e', '#f2a14e'])
    L.brillo(150, 70, 60, '#ffb060', .35)
    L.disco(150, 70, 14, '#ffd27a')
    for k in range(3):  # bandas del sol
        L.rect(136, 64 + k * 3, 28, 1, '#f2a14e')
    # cóndor que planea
    cx_, cy_ = lerp(-20, 220, t / D), 26 + math.sin(t * 1.5) * 3
    alas = math.sin(t * 4) * 2
    L.linea(cx_ - 7, cy_ - alas, cx_, cy_, '#1a0a14', 1)
    L.linea(cx_, cy_, cx_ + 7, cy_ - alas, '#1a0a14', 1)
    # cordillera en capas
    R = Azar(6)
    for capa, (col, base, amp) in enumerate((('#5a2440', 76, 18), ('#3a1630', 84, 12))):
        y = base - amp * R()
        for x in range(SW):
            if x % 6 == 0:
                y = clamp(y + (R() - .5) * amp * .9, base - amp, base)
            L.rect(x, y, 1, FL - y, col)
            L.px(x, y, mezcla(col, '#ffb060', .25))
    # suelo del desierto con trama
    L.degradado(0, FL - 10, SW, SH - FL + 10, ['#9a6a42', '#7a4e32', '#5a3624'])
    R = Azar(8)
    for _ in range(40):
        L.px(R() * SW, FL - 8 + R() * 28, ('#b07a4a', '#6a4028', '#c08a5a')[int(R() * 3)])
    for x in (16, 182):  # matorrales secos
        for k in range(5):
            L.linea(x, FL - 2, x - 5 + k * 2.5, FL - 8 - (k % 2) * 3, '#5a3a20')
    # roca de basalto
    rx, ry = 146, FL - 2
    L.elipse(rx, ry + 1, 20, 3, '#000000', .3)
    L.trapecio(ry - 24, ry - 14, rx - 8, rx + 6, rx - 16, rx + 14, '#3a3a44')
    L.trapecio(ry - 14, ry, rx - 16, rx + 14, rx - 19, rx + 17, '#2b2b33')
    L.trapecio(ry - 24, ry - 14, rx - 8, rx - 1, rx - 16, rx - 6, '#55556a')
    L.trapecio(ry - 24, ry - 21, rx + 2, rx + 6, rx + 6, rx + 11, '#f2a14e', .5)
    for px_, py_ in ((rx - 6, ry - 10), (rx + 4, ry - 6), (rx - 11, ry - 4), (rx + 8, ry - 14)):
        L.px(px_, py_, '#1a1a20')
        L.px(px_ + 1, py_ - 1, '#6a6a80')

    # Vizcacha: golpea el suelo con la pata (así avisan las vizcachas), levanta el teléfono, escanea con cara de
    # concentración, se le paran las orejas con el resultado, salta y la cola rebota al caer
    x = 88
    sube = suave((t - .6) / .4) * (1 - suave((t - 4.4) / .4))
    der = (lerp(3, 16, sube), lerp(9, -8, sube))
    salto = 3.6 < t < 4.2
    hs = 20 * math.sin(math.pi * (t - 3.6) / .6) if salto else 0
    if t < .6:
        cara = 'parpadeo' if .3 < t < .38 else 'normal'
    elif t < 2.6:
        cara = 'decidido'
    elif t < 3.6:
        cara = 'sorpresa'
    elif t < 4.4:
        cara = 'estrellas'
    else:
        cara = 'feliz'
    orejas = (resorte(t - 2.6, 1, 18, 5) + (1 if 2.6 < t < 3.6 else 0) * .6 if t > 2.6 else 0)
    golpe = max(clamp(1 - abs(t - .18) / .1, 0, 1), clamp(1 - abs(t - 2.75) / .1, 0, 1))
    p = vizcacha(L, x, FL, t, h=hs, sq=(-.12 if salto else resorte(t - 4.2, .2, 24, 8)), der=der,
                 mano_der='telefono', cara=cara, mira=(2, 0), boca='o' if 2.6 < t < 3.6 else 'abierta' if salto else None,
                 izq=(-4, 9) if not salto else (-10, -16), mano_izq='abierta' if salto else 'puno', orejas=orejas,
                 cola=resorte(t - 4.2, 1.4, 14, 5) + (-.8 if salto else 0), golpe_pata=golpe)
    hmano = (p['mano_der'][0] + .5, p['mano_der'][1] - 4)
    for g0 in (.25, 2.82):
        polvo(L, x + 9, FL - 1, t - g0, 5, 4, '#b07a4a', .35, .8)
    polvo(L, x, FL - 2, t - 4.2, 3, 8)
    # escaneo: haz, recuadro que se cierra, línea que barre y puntos sobre la roca
    if 1.0 < t < 2.7:
        k = suave((t - 1.0) / .5)
        L.foco(hmano[0], hmano[1], 2, rx, ry - 12, 30 * k, '#6fd3ff', .25 * k)
        m = lerp(12, 0, k)
        x0, y0, x1, y1 = rx - 22 - m, ry - 28 - m, rx + 22 + m, ry + 3 + m
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            L.rect(min(cx, cx + dx * 6), cy, 6, 1, '#6fd3ff')
            L.rect(cx, min(cy, cy + dy * 6), 1, 6, '#6fd3ff')
        if t > 1.5:
            yb = lerp(y0, y1, ((t - 1.5) / .6) % 1)
            L.rect(x0, yb, x1 - x0, 1, '#ff3b44')
            L.rect(x0, yb - 4, x1 - x0, 4, '#ff3b44', .15)
            R = Azar(3)
            for _ in range(int((t - 1.5) * 30)):
                L.px(rx - 15 + R() * 30, ry - 22 + R() * 20, '#6fd3ff')
            L.texto('ANALIZANDO' + '.' * (int(t * 4) % 4), rx - 22, ry - 40, '#6fd3ff')
    if 2.6 < t < 4.6:
        k = clamp((t - 2.6) / .2, 0, 1)
        panel(L, rx - 30, ry - 52, 60, 20, '#7be09a')
        if k > .5:
            L.texto('BASALTO', rx - 27, ry - 49, '#7be09a')
            L.texto('91%', rx + 27, ry - 49, BLANCO, 1, 'der')
            L.rect(rx - 27, ry - 41, 54, 3, '#2a2638')
            L.rect(rx - 27, ry - 41, 54 * .91 * sale((t - 2.7) / .5), 3, '#7be09a')
    # colección y logro
    panel(L, 132, 4, 64, 22, '#ffd65a')
    tiene = 3 + (t > 3.4)
    L.texto('COLECCIÓN %d/10' % tiene, 135, 7, '#ffd65a')
    for k in range(10):
        col = '#55556a' if k < 3 else '#3a3a44' if k == 3 and tiene > 3 else '#221f2c'
        L.rect(135 + k * 6, 15, 5, 7, col)
        if k == 3 and tiene > 3:
            L.rect(135 + k * 6, 15, 5, 7, '#ffffff', .6 * max(0, 1 - (t - 3.4) / .4))
    if 2.9 < t < 3.4:  # la tarjeta vuela a su casilla
        u = sale((t - 2.9) / .5)
        L.rect(lerp(rx - 4, 153, u), lerp(ry - 30, 15, u), 6, 8, '#55556a')
        L.rect(lerp(rx - 4, 153, u), lerp(ry - 30, 15, u), 6, 1, '#ffd65a')
    if 3.4 < t < 4.6:
        e = t - 3.4
        destello(L, 156, 30, 6 * (1 - e / 1.2), '#ffd65a')
        pop(L, '¡LOGRO!', 120, 34, e, '#ffd65a', 1, 1.1)
    placa(L, 'ROCAS', '#c3e88d')
    L.vineta(.3)
    return L, D


# ---------------------------------------------------------------- VoyBus
def voybus(t):
    D = 6.0
    L = Lienzo(SW, SH)
    cielo(L, 62, ['#070812', '#0c1022', '#141a36', '#1e2244'])
    estrellas(L, t, D, 30, 36, 5)
    L.brillo(168, 14, 22, '#c9d0ff', .2)
    L.disco(168, 14, 6, '#f6f2e6')
    L.disco(166, 13, 1.5, '#d8d2c2')
    L.disco(170, 17, 1, '#d8d2c2')
    # cerros de Antofagasta con las casas encendidas
    R = Azar(12)
    for x in range(SW):
        y = 34 + 10 * math.sin(x / 31) + 5 * math.sin(x / 13 + 1)
        L.rect(x, y, 1, 64 - y, '#121628')
        if x % 3 == 0:
            for yy in range(int(y) + 3, 62, 4):
                if R() > .62:
                    L.px(x + R() * 2, yy, '#f2c14e', .4 + R() * .5)
    ciudad(L, 64, 21, '#0d1020', t, (8, 22), .45)
    # calle atrás, vereda adelante
    L.degradado(0, 64, SW, 30, ['#1a1c24', '#101218'])
    for k in range(0, SW, 24):
        L.rect(k + 4, 79, 12, 1, '#f2c14e', .5)
    L.rect(0, 94, SW, 2, '#6b7387')
    L.rect(0, 96, SW, SH - 96, '#1c1f2a')
    for k in range(0, SW, 14):
        L.rect(k, 98, 1, SH - 98, '#151822')
    L.rect(0, 104, SW, 1, '#151822')
    placa(L, 'VOYBUS', '#6aafff')

    # el bus: entra desde la derecha, frena, abre, cierra y se va
    if t < 1.3:
        bx = None
    elif t < 2.6:
        bx = lerp(215, 47, sale((t - 1.3) / 1.3))
    elif t < 3.9:
        bx = 47
    else:
        bx = 47 - ((t - 3.9) / 1.4) ** 2 * 300
    by, bw = 34, 150
    puerta = (bx + 14, by + 8, 26, 42) if bx is not None else None
    abierta = 2.85 < t < 3.75
    if bx is not None:
        cab = round(resorte(t - 2.6, 1.6, 18, 6)) if 2.6 < t < 3.9 else 0
        if t < 2.6 or t > 3.9:  # los focos alumbran la calle
            for dy in range(-9, 10):
                L.rect(bx - 70 + abs(dy) * 3, by + 42 + dy * .7, 70 - abs(dy) * 3, 1, '#fff1c0', .06)
        L.rect(bx, by + cab, bw, 50, INK)
        L.rect(bx + 1, by + 1 + cab, bw - 2, 48, '#f2a23a')
        L.rect(bx + 1, by + 1 + cab, bw - 2, 2, '#ffd27a')
        L.rect(bx + 1, by + 38, bw - 2, 3, '#c0392b')
        L.rect(bx + 1, by + 43, bw - 2, 6, '#b8761a')
        L.rect(bx + 1, by + 4 + cab, 11, 26, '#1d2a44')
        L.linea(bx + 3, by + 8 + cab, bx + 9, by + 22 + cab, '#ffffff', 1, .3)
        L.rect(bx + 14, by + 1 + cab, 52, 6, '#1a1408')
        letrero = '102 CENTRO  '
        desp = int(t * 10) % (ancho_texto(letrero) + 6)
        sub = Lienzo(52, 6, '#1a1408')
        sub.texto(letrero, 52 - desp, 0, '#ffb020')
        sub.texto(letrero, 52 - desp + ancho_texto(letrero) + 6, 0, '#ffb020')
        x0 = int(round(bx + 14))
        a, b = max(0, x0), min(SW, x0 + 52)
        if b > a:
            L.c[by + 1 + cab:by + 7 + cab, a:b] = sub.c[:, a - x0:b - x0]
            L.brillo(bx + 40, by + 4, 20, '#ffb020', .12)
        px_, py_, pw, ph = puerta
        L.rect(px_, py_ + cab, pw, ph, '#3a2a10' if abierta else '#1d2a44')
        if abierta:
            L.rect(px_, py_ + cab, pw, ph, '#ffd27a', .25)
            L.rect(px_ + 2, py_ + ph - 6, pw - 4, 2, '#7d879c')  # escalón
            L.rect(px_, py_ + cab, 3, ph, '#5a6072')
            L.rect(px_ + pw - 3, py_ + cab, 3, ph, '#5a6072')
        else:
            L.rect(px_ + pw / 2, py_ + cab, 1, ph, '#f2a23a')
            L.linea(px_ + 3, py_ + 6, px_ + 9, py_ + 18, '#ffffff', 1, .2)
        for k in range(5):  # ventanas con pasajeros
            wx_ = bx + 46 + k * 20
            L.rect(wx_, by + 8 + cab, 16, 18, '#1d2a44')
            L.rect(wx_, by + 8 + cab, 16, 18, '#ffd27a', .14)
            if k in (2, 3):
                L.disco(wx_ + 8, by + 22 + cab, 4, '#0c0a12')
                L.rect(wx_ + 3, by + 25 + cab, 10, 1, '#0c0a12')
            L.linea(wx_ + 3, by + 22 + cab, wx_ + 11, by + 10 + cab, '#ffffff', 1, .16)
        if t > 3.75:  # el pelícano ya sentado saluda desde la primera ventana
            sub = Lienzo(16, 18, '#2c3448')
            sub.rect(0, 0, 16, 18, '#ffd27a', .14)
            pelicano_ventana(sub, 6, 8, t)
            x0 = int(round(bx + 46))
            a, b = max(0, x0), min(SW, x0 + 16)
            if b > a:
                L.c[by + 8 + cab:by + 26 + cab, a:b] = sub.c[:, a - x0:b - x0]
        L.rect(bx + bw - 3, by + 36, 3, 6, '#ff3b44')
        L.brillo(bx + bw - 2, by + 39, 7, '#ff3b44', .55)
        L.rect(bx - 1, by + 36, 3, 4, '#fff1c0')
        L.brillo(bx, by + 38, 12, '#fff1c0', .8)
        for wx_ in (bx + 28, bx + 120):
            L.disco(wx_, by + 52, 8, INK)
            L.disco(wx_, by + 52, 5, '#5a6072')
            a_ = -bx / 8
            for j in range(4):
                L.px(wx_ + math.cos(a_ + j * 1.57) * 3.5, by + 52 + math.sin(a_ + j * 1.57) * 3.5, '#a9b3c8')
            L.disco(wx_, by + 52, 1.5, '#c3cad8')
        if t > 3.9:
            for k in range(5):
                e = t - 3.9 - k * .12
                if 0 < e < .8:
                    L.disco(bx + bw + 4 + e * 30, by + 44 - e * 12, 2 + e * 7, '#6a6a7a', .5 * (1 - e / .8))
    # paradero en la vereda, poste de luz y señal
    L.rect(2, 52, 40, 3, '#2b6cb0')
    L.rect(2, 52, 40, 1, '#6aafff')
    L.rect(4, 55, 2, 41, '#5a6072')
    L.rect(38, 55, 2, 41, '#5a6072')
    L.rect(6, 58, 32, 26, '#6aafff', .12)
    L.linea(10, 60, 16, 70, '#ffffff', 1, .2)
    L.rect(8, 88, 28, 3, '#3a3f4e')
    L.rect(46, 40, 2, 56, '#7d879c')
    L.rect(40, 32, 14, 10, '#2b6cb0')
    L.rect(40, 32, 14, 1, '#6aafff')
    L.texto('P', 47, 35, BLANCO, 1, 'centro')
    L.rect(186, 30, 2, 66, '#3a3f4e')
    L.rect(176, 30, 12, 2, '#3a3f4e')
    L.rect(174, 32, 6, 2, '#fff1c0')
    L.foco(177, 34, 4, 170, 104, 50, '#ffe2b0', .2)

    # Pelícano: llega anadeando con su mochila, pide la parada desde el teléfono, se sorprende cuando llega la micro,
    # infla la bolsa del pico de contento, saluda con el ala y sube de un salto
    xc, suelo = 74, 108
    if t < 1.0:
        x = lerp(-30, xc, sale(t))
        pelicano(L, x, suelo, t, paso=ciclo_paso(x, 4), mira=(2, 0), bolsa=.3 + .3 * math.sin(t * 20))
    elif t < 2.95:
        tel = 1.1 < t < 2.1
        llega = 2.1 <= t < 2.45
        if t < 2.1:
            cara = 'parpadeo' if 1.6 < t < 1.68 else 'normal'
        else:
            cara = 'sorpresa' if llega else 'feliz'
        ala = (11, -16) if tel else (19, -9 + 5 * math.sin(t * 18)) if t > 2.5 else None
        bolsa = resorte(t - 2.45, 1, 16, 4) * .5 + .5 if t > 2.45 else resorte(t - 1.0, .4, 20, 6) + .1
        p = pelicano(L, xc, suelo, t, ala=ala, telefono=tel, cara=cara, mira=(2, -2) if tel else (-2, -1),
                     bolsa=clamp(bolsa, 0, 1.2), pico_abre=.6 if llega else 0,
                     sq=resorte(t - 2.1, .08, 28, 7) if t > 2.1 else 0)
        if tel:
            mx, my = p['ala']
            for k in range(3):
                u = ((t - 1.2) * 1.5 + k / 3) % 1
                for j in range(9):
                    a = -1.9 + j * .12
                    L.px(mx + 1 + math.cos(a) * u * 24, my - 10 + math.sin(a) * u * 24, '#6fd3ff', 1 - u)
            globo(L, xc - 10, 26, 'SOLICITAR PARADA', '#f2c14e', k=(t - 1.2) / .2)
        if 2.1 <= t < 2.95:
            globo(L, xc - 10, 26, '✓ ENVIADA', '#7be09a', k=(t - 2.1) / .2)
    elif t < 3.6:
        # se sube: salta al escalón y entra; por dentro de la puerta se ve hasta que se pierde
        u = (t - 2.95) / .65
        h = math.sin(min(u, .5) * math.pi) * 14 + max(0, u - .5) * 6
        sub = Lienzo(SW, SH, '#ff00ff')
        pelicano(sub, xc - 4, suelo - 4, t, h=h, sq=-.1 if u < .5 else 0, cara='feliz', mira=(-2, -2),
                 ala=(10, -14), bolsa=.8, sombra=False)
        m = (sub.c != (255, 0, 255)).any(axis=2)
        if u > .4 and puerta:
            px_, py_, pw, ph = puerta
            dentro = (L._xx >= px_) & (L._xx < px_ + pw) & (L._yy >= py_) & (L._yy < py_ + ph)
            m &= dentro
            osc = clamp((u - .4) / .6, 0, 1) * .8
            L.c[m] = sub.c[m] * (1 - osc) + osc * 20
        else:
            L.c[m] = sub.c[m]
    L.vineta(.3)
    return L, D


ESCENAS = {
    'portada': (portada, 2), 'foreman': (foreman, 2), 'ufc': (ufc, 2), 'velo': (velo, 2),
    'teatro': (teatro, 2), 'rocas': (rocas, 2), 'voybus': (voybus, 2),
}


def boton(texto, color):
    w = ancho_texto(texto) + 16
    L = Lienzo(w, 15, '#0c0a12')
    L.rect(0, 0, w, 15, INK)
    L.rect(1, 1, w - 2, 13, '#16141e')
    L.rect(1, 1, 4, 13, color)
    L.rect(1, 1, w - 2, 1, '#2a2638')
    L.texto(texto, 10, 5, '#f3f0ec')
    return L.imagen(3)


# Cada GIF lleva el nombre de su personaje: si el personaje cambia, cambia el nombre del archivo y GitHub no puede
# seguir mostrando la versión vieja desde su caché.
ARCHIVO = {'portada': 'portada-atacamito', 'foreman': 'foreman', 'ufc': 'ufc-gato', 'velo': 'velo-gato',
           'teatro': 'teatro-pinguino', 'rocas': 'rocas-vizcacha', 'voybus': 'voybus-pelicano'}


def marcar_frente(L):
    """Desde aquí lo que se dibuje queda delante de los sprites (golpes, ¡POW!, chispas)."""
    L._antes = L.c.copy()


def cerrar_frente(L):
    L.frente = np.any(L.c != L._antes, axis=2)


def cuadro(fn, t, esc):
    """Escala la escena pixel y pega encima los sprites anime (L.capas), dejando delante lo marcado como frente."""
    L, _ = fn(t)
    im = L.imagen(esc)
    capas = getattr(L, 'capas', None)
    if not capas:
        return im
    base = im.convert('RGBA')
    off = (round(L.off[0]) * esc, round(L.off[1]) * esc)
    for capa in capas:
        capa(base, esc, off)
    base = base.convert('RGB')
    frente = getattr(L, 'frente', None)
    if frente is not None:
        m = np.repeat(np.repeat(frente, esc, axis=0), esc, axis=1)
        m = np.roll(m, (off[1], off[0]), axis=(0, 1))
        a = np.asarray(base).copy()
        a[m] = np.asarray(im)[m]
        base = Image.fromarray(a, 'RGB')
    return base


CON_SPRITES = {'ufc': ('gato-boxeador.webp', 4, 3)}  # escenas con poses anime: más colores en la paleta


def render(nombre, hoja=False):
    fn, esc = ESCENAS[nombre]
    _, D = fn(0)
    n = round(D * FPS)
    cuadros = [cuadro(fn, i / FPS, esc) for i in range(n)]
    extra = [im for im, _ in sprites.poses(*CON_SPRITES[nombre])] if nombre in CON_SPRITES else None
    guardar_gif(cuadros, RAIZ / 'img' / f'{ARCHIVO[nombre]}.gif', FPS, 256 if extra else 200, extra)
    if hoja:
        (RAIZ / 'fuente' / 'hojas').mkdir(exist_ok=True)
        sel = cuadros[::max(1, n // 12)][:12]
        w, h = sel[0].size
        cols = 3 if w > 500 else 4
        s = Image.new('RGB', (w * cols, h * math.ceil(len(sel) / cols)))
        for i, c in enumerate(sel):
            s.paste(c, ((i % cols) * w, (i // cols) * h))
        s.save(RAIZ / 'fuente' / 'hojas' / f'{nombre}.png')
    return n


if __name__ == '__main__':
    hoja = '--hoja' in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith('--')]
    for nombre in solo or ESCENAS:
        print(nombre, render(nombre, hoja), 'cuadros', flush=True)
    if not solo:
        for txt, col in (('PORTAFOLIO', '#d97757'), ('LINKEDIN', '#6aafff'), ('CV', '#f2c14e'), ('CORREO', '#7be09a')):
            boton(txt, col).save(RAIZ / 'img' / f'btn-{txt.lower()}.png')
