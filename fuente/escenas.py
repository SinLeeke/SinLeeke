"""Escenas del perfil: Clawd con casco hace cada uno de los proyectos.

Uso: python fuente/escenas.py            -> escribe img/*.gif e img/btn-*.png
     python fuente/escenas.py --hoja     -> además, hojas de contacto en fuente/hojas/ para revisar
"""
import math
import sys
from pathlib import Path
from PIL import Image
from pixel import (Lienzo, Azar, clawd, golpe, chispas, globo, guardar_gif, ancho_texto, lerp, suave, sale,
                   INK, TAU)

RAIZ = Path(__file__).resolve().parent.parent
FPS = 20


# ---------------------------------------------------------------- piezas comunes
def piso_viga(L, y, x0=0, x1=None):
    x1 = L.w if x1 is None else x1
    L.rect(x0, y, x1 - x0, 6, '#4c5466')
    L.rect(x0, y, x1 - x0, 1, '#7d879c')
    L.rect(x0, y + 5, x1 - x0, 1, '#2b2f3a')
    for x in range(x0 + 4, x1, 12):
        L.px(x, y + 3, '#a9b3c8')
    L.rect(x0, y + 6, x1 - x0, L.h - y - 6, '#08070c')


def cielo(L, y1, arriba='#0c0a12', abajo='#1a1530', pasos=5):
    for i in range(pasos):
        a, b = i * y1 // pasos, (i + 1) * y1 // pasos
        k = i / (pasos - 1)
        col = '#%02x%02x%02x' % tuple(int(lerp(int(arriba[j:j + 2], 16), int(abajo[j:j + 2], 16), k)) for j in (1, 3, 5))
        L.rect(0, a, L.w, b - a, col)


def estrellas(L, t, D, n, y1, semilla=3):
    R = Azar(semilla)
    for i in range(n):
        x, y, f = R() * L.w, R() * y1, R()
        k = .5 + .5 * math.sin((t / D + f) * TAU * (1 + i % 2))
        L.px(x, y, '#f3f0ec', .25 + .6 * k)
        if k > .92 and i % 5 == 0:
            L.brillo(x + .5, y + .5, 3, '#ffffff', .3)


def andamio(L, xs, ys, y0, y1, col='#1d1a28', hi='#29253c'):
    for x in xs:
        L.rect(x, y0, 2, y1 - y0, col)
        L.rect(x, y0, 1, y1 - y0, hi)
    for y in ys:
        L.rect(xs[0], y, xs[-1] - xs[0] + 2, 2, col)
        L.rect(xs[0], y, xs[-1] - xs[0] + 2, 1, hi)


def gancho(L, x, t, D, y1=22):
    hx_ = x + math.sin(t / D * TAU) * 2.5
    L.linea(x, 0, hx_, y1, '#5c6478')
    L.rect(hx_ - 2, y1, 5, 3, '#7d879c')
    L.linea(hx_, y1 + 3, hx_, y1 + 7, '#9aa3b5')
    L.linea(hx_, y1 + 7, hx_ + 3, y1 + 6, '#9aa3b5')


def pasos_de(dist):
    return int(dist / 3) % 4


def titulo(L, texto, col='#f2c14e'):
    """Etiqueta de la escena arriba a la izquierda, como una placa de obra."""
    w = ancho_texto(texto) + 6
    L.rect(3, 3, w, 9, '#16141e', .9)
    L.rect(3, 3, 2, 9, col)
    L.texto(texto, 7, 5, '#f3f0ec')


# ---------------------------------------------------------------- portada
def portada(t):
    D = 5.0
    L = Lienzo(207, 72)
    cielo(L, 62)
    estrellas(L, t, D, 30, 40)
    andamio(L, [4, 62, 140, 201], [14, 40], 0, 62)
    # grúa a la derecha con luz roja que parpadea
    on = (t * 1.6) % 1 < .5
    L.rect(203, 1, 2, 2, '#ff3b44' if on else '#5a1a1d')
    if on:
        L.brillo(204, 2, 7, '#ff3b44', .6)
    # letrero con el nombre
    sx, sy, sw, sh = 66, 6, 136, 40
    for px_ in (sx + 14, sx + sw - 16):
        L.rect(px_, sy + sh, 3, 62 - sy - sh, '#3a3f4e')
        L.rect(px_, sy + sh, 1, 62 - sy - sh, '#5a6072')
    L.rect(sx - 1, sy - 1, sw + 2, sh + 2, INK)
    L.rect(sx, sy, sw, sh, '#1a1f2e')
    L.rect(sx, sy, sw, 3, '#d97757')
    L.rect(sx, sy + sh - 2, sw, 2, '#2d344a')
    L.texto('JUAN JOSÉ GÓMEZ', sx + sw / 2, sy + 11, '#f3f0ec', 2, 'centro', sombra='#0c0a12')
    L.texto('DESARROLLO · DATOS · AGENTES IA', sx + sw / 2, sy + 26, '#f2c14e', 1, 'centro')
    L.texto('UCN · ANTOFAGASTA, CHILE', sx + sw / 2, sy + 33, '#8c95a8', 1, 'centro')
    piso_viga(L, 62)
    # Clawd: entra, clava el letrero dos veces, saluda y se va
    suelo, xs = 62, sx + 14
    golpes = [1.9, 2.5]
    if t < 1.6:
        x = lerp(-16, xs - 20, sale(t / 1.6))
        clawd(L, x, suelo, paso=pasos_de(x + 16), mira=1, martillo='idle')
    elif t < 3.0:
        ph = ((t - 1.6) / .6 + .5) % 1 if t < 2.8 else .95
        clawd(L, xs - 20, suelo, martillo=golpe(ph) if t < 2.8 else 'idle', ojos='esfuerzo' if t < 2.8 else 'normal', mira=1)
    elif t < 4.3:
        clawd(L, xs - 20, suelo, brazo=(13 + math.sin(t * 13) * 1.3, -1), ojos='feliz')
        if t < 4.1:
            globo(L, xs - 44, 26, '¡HOLA!')
    else:
        x = lerp(xs - 20, -18, suave((t - 4.3) / .7))
        clawd(L, x, suelo, paso=pasos_de(x), mira=-1, martillo='idle')
    for i, g in enumerate(golpes):
        chispas(L, xs, suelo - 3, t - g, 40 + i)
        if t > g:  # remache encendido en el poste
            L.rect(sx + 14, sy + sh + 6 + i * 8, 3, 2, '#f2c14e')
            L.brillo(sx + 15.5, sy + sh + 7 + i * 8, 4, '#f2c14e', .4 * max(0, 1 - (t - g) / .8) + .1)
    return L, D


# ---------------------------------------------------------------- foreman
def foreman(t):
    D, PER = 2.4, .8
    L = Lienzo(132, 76)
    cielo(L, 66, '#0c0a12', '#15122a', 4)
    andamio(L, [4, 66, 126], [16, 40], 0, 66)
    gancho(L, 44, t, D, 14)
    titulo(L, 'FOREMAN')
    # barra de cuota que baja con cada golpe
    golpes = int(t / PER)
    pct = 82 - golpes * 9
    L.rect(84, 3, 45, 15, '#16141e', .9)
    for i in range(10):
        L.rect(86 + i * 4, 12, 3, 3, '#10a37f' if i < round(pct / 10) else '#3a3350')
    L.texto('CUOTA %d%%' % pct, 106, 5, '#9af0d4', 1, 'centro')
    piso_viga(L, 66)
    # bloque de código que crece con cada golpe
    x = 54
    bx, bw, bh = x + 21, 34, 22
    by = 66 - bh
    L.rect(bx - 1, by - 1, bw + 2, bh + 2, INK)
    L.rect(bx, by, bw, bh, '#1e2433')
    L.rect(bx, by, bw, 2, '#3a4258')
    L.rect(bx, by + 2, 3, bh - 2, '#151a26')
    R = Azar(9)
    SINT = ['#c792ea', '#82aaff', '#c3e88d', '#f78c6c', '#89ddff', '#ffcb6b']
    for i in range(min(3 + golpes, 8)):
        cx = bx + 5 + (2 if i % 3 == 1 else 0)
        for _ in range(3):
            largo = min(bx + bw - 3 - cx, 3 + int(R() * 7))
            if largo > 0:
                L.rect(cx, by + 4 + i * 2, largo, 1, SINT[int(R() * 6)])
            cx += largo + 2
    ph = (t / PER) % 1
    edad = ((ph - .6) % 1) * PER
    if edad < .08:
        L.rect(bx, by, bw, bh, '#ffffff', .5 * (1 - edad / .08))
    clawd(L, x, 66, martillo=golpe(ph), ojos='esfuerzo' if .45 < ph < .8 else 'normal', mira=1)
    chispas(L, x + 20, 62, edad, int(t / PER) + 3)
    return L, D


# ---------------------------------------------------------------- UFC
def ufc(t):
    D, PER = 2.4, .8
    L = Lienzo(132, 76)
    L.rect(0, 0, 132, 76, '#0e0d0c')
    # foco desde arriba
    for i in range(6):
        L.rect(46 - i * 6, 0 + 0, 40 + i * 12, 66, '#ffffff', .012)
    L.brillo(66, 0, 60, '#fff1c0', .18)
    # reja del octágono: malla en diamante
    for k in range(-80, 140, 8):
        L.linea(k, 14, k + 46, 60, '#2a2f3d')
        L.linea(k + 46, 14, k, 60, '#2a2f3d')
    L.rect(0, 12, 132, 2, '#36312b')
    L.rect(0, 60, 132, 2, '#36312b')
    for x in (2, 64, 126):
        L.rect(x, 12, 4, 54, '#1d1a28')
        L.rect(x, 12, 1, 54, '#3a3f4e')
    L.rect(0, 66, 132, 10, '#221f1c')
    L.rect(0, 66, 132, 1, '#36312b')
    titulo(L, 'UFC PREDICTOR', '#ff6774')
    # saco que se mece con cada golpe
    golpes = int(t / PER)
    ph = (t / PER) % 1
    impacto = ((ph - .45) % 1) * PER
    giro = math.sin(impacto * 14) * math.exp(-impacto * 5) * 5 if ph >= .45 or golpes else 0
    bx, by = 98 + giro, 26
    L.linea(98, 14, bx, by, '#7d879c')
    L.rect(bx - 6, by, 12, 30, '#7a1218')
    L.rect(bx - 6, by, 12, 30, '#b8102a', .9)
    L.rect(bx - 6, by, 3, 30, '#e0323c')
    L.rect(bx - 6, by + 4, 12, 2, '#111')
    L.rect(bx - 6, by + 24, 12, 2, '#111')
    # golpe: guardia, sale el derecho, vuelve
    if ph < .3:
        br, ojos = (12, 3), 'normal'
    elif ph < .45:
        br, ojos = (lerp(12, 20, (ph - .3) / .15), 3), 'esfuerzo'
    elif ph < .65:
        br, ojos = (20, 3), 'esfuerzo'
    else:
        br, ojos = (lerp(20, 12, (ph - .65) / .35), 3), 'normal'
    clawd(L, 62, 66, brazo=br, izq=(-1, 3), mano='guante', ojos=ojos, mira=1, dy=-1 if ph < .45 else 0)
    if impacto < .12 and (ph >= .45 or golpes):
        L.brillo(bx - 6, 36, 10, '#ffffff', .7 * (1 - impacto / .12))
        for a in (-1, 0, 1):
            L.linea(bx - 9, 35 + a * 4, bx - 13, 35 + a * 6, '#ffffff', 1, 1 - impacto / .12)
    # pronóstico que se llena: 66 % para el rojo
    p = min(66, 22 * (golpes + (1 if ph >= .45 else 0)))
    L.rect(84, 3, 45, 15, '#181614', .95)
    L.texto('ROJO %d%%' % p, 87, 5, '#ff6774')
    L.rect(87, 12, 39, 3, '#6aafff')
    L.rect(87, 12, 39 * p / 100, 3, '#ff6774')
    return L, D


# ---------------------------------------------------------------- Velo
def velo(t):
    D = 2.4
    BPM = 100  # 4 pulsos en 2.4 s: el bucle cierra justo
    L = Lienzo(132, 76)
    cielo(L, 66, '#0b0910', '#1a0f1c', 4)
    titulo(L, 'VELO', '#ff3b44')
    pulso = (t * BPM / 60) % 1
    golpe_ = math.exp(-pulso * 6)
    # ecualizador estilo Velo: barras con degradado rojo
    for i in range(12):
        f = i / 11
        h = 6 + 26 * (.55 + .45 * math.sin(t / D * TAU * (1 + i % 3) + i * 1.7)) * (1 - f * .45) * (.6 + .4 * golpe_)
        x = 74 + i * 4.6
        for j in range(int(h)):
            k = j / 32
            col = '#ff3b44' if k > .5 else '#d81b24' if k > .25 else '#7a1218'
            L.rect(x, 64 - j, 3, 1, col)
        L.rect(x, 64 - h, 3, 1, '#ffb0b4')
    L.brillo(100, 50, 34, '#ff3b44', .12 + .1 * golpe_)
    # parlante
    L.rect(6, 34, 18, 32, '#16141e')
    L.disco(15, 44, 5, '#2a2638')
    L.disco(15, 44, 2 + golpe_ * 1.2, '#4a4560')
    L.disco(15, 58, 3, '#2a2638')
    L.rect(0, 66, 132, 10, '#120e16')
    L.rect(0, 66, 132, 1, '#2a2132')
    # Clawd con audífonos: cabecea al ritmo y marca el pie
    dy = -round(golpe_ * 2)
    clawd(L, 46, 66, dy=dy, ojos='cerrados' if (t * 0.8) % 1 < .7 else 'feliz', cascos_musica=True,
          brazo=(13, 5 - golpe_ * 2), paso=0 if pulso < .3 else -1)
    # notas que suben
    for i in range(3):
        u = (t / D + i / 3) % 1
        nx, ny = 40 + i * 9 + math.sin(u * TAU) * 3, 40 - u * 30
        a = 1 - u
        L.rect(nx, ny, 2, 2, '#f3f0ec', a)
        L.rect(nx + 1, ny - 5, 1, 5, '#f3f0ec', a)
        L.rect(nx + 2, ny - 5, 2, 1, '#f3f0ec', a)
    return L, D


# ---------------------------------------------------------------- Teatro La Divine
def teatro(t):
    D = 3.2
    L = Lienzo(132, 76)
    L.rect(0, 0, 132, 76, '#0a0609')
    # escenario con telón y foco
    L.rect(14, 6, 104, 34, '#1b1012')
    L.rect(14, 38, 104, 4, '#3a2418')
    L.rect(14, 38, 104, 1, '#6a4428')
    L.brillo(66, 30, 30, '#fff1c0', .35 + .05 * math.sin(t * 3))
    for k in range(10):
        L.rect(56 - k, 6 + k * 3, 20 + k * 2, 3, '#fff1c0', .05)
    L.texto('OBRA 1', 66, 26, '#f2c14e', 1, 'centro')
    for lado in (0, 1):
        for i in range(7):
            x = 14 + i * 4 if lado == 0 else 114 - i * 4
            col = '#8a1020' if i % 2 else '#b8102a'
            L.rect(x, 6, 4, 34 - i, col)
        L.rect(14 if lado == 0 else 90, 4, 28, 3, '#d4a72c')
    L.rect(10, 2, 112, 3, '#d4a72c')
    # Clawd sentado en la fila de adelante
    aplaude = t > 2.2
    br = (12, 0 if int(t * 8) % 2 else 2) if aplaude else None
    iz = (1, 0 if int(t * 8) % 2 else 2) if aplaude else None
    def fila_butacas(fila, y, n):
        w = 12
        x0 = 66 - n * w / 2
        for i in range(n):
            x = x0 + i * w
            mio = fila == 0 and i == n // 2
            ocupada = (i * 7 + fila * 3) % 5 == 0
            col = '#1d6a35' if mio else '#b8102a' if ocupada else '#3a3f4e'
            L.rect(x + 1, y, w - 2, 12, col)
            L.rect(x + 1, y, w - 2, 1, '#ffffff', .25)
    fila_butacas(0, 56, 9)  # la butaca verde, detrás de Clawd, está reservada a su nombre
    clawd(L, 66, 66, sentado=True, ojos='feliz' if aplaude else 'normal', brazo=br, izq=iz)
    fila_butacas(1, 66, 11)
    # panel de la reserva: el asiento queda bloqueado 10 minutos
    seg = 600 - int(t)
    L.rect(92, 44, 38, 11, '#16141e', .95)
    L.texto('D5 %d:%02d' % (seg // 60, seg % 60), 111, 47, '#7be09a', 1, 'centro')
    titulo(L, 'TEATRO LA DIVINE', '#d4a72c')
    return L, D


# ---------------------------------------------------------------- Rocas
def rocas(t):
    D = 3.6
    L = Lienzo(132, 76)
    cielo(L, 60, '#120c14', '#3a1f22', 5)
    # mesetas del desierto
    for x, w, h in ((10, 30, 10), (56, 44, 16), (104, 26, 8)):
        L.rect(x, 60 - h, w, h, '#2a1618')
        L.rect(x + 2, 60 - h - 2, w - 4, 2, '#2a1618')
    L.disco(110, 16, 6, '#f2c14e', .9)
    L.brillo(110, 16, 18, '#f2a14e', .25)
    L.rect(0, 60, 132, 16, '#5a3a2a')
    L.rect(0, 60, 132, 1, '#8a5a3a')
    for i in range(14):
        L.px((i * 37) % 132, 64 + (i * 5) % 10, '#7a4e36')
    titulo(L, 'ROCAS', '#c3e88d')
    # roca
    rx, ry = 96, 60
    L.disco(rx, ry - 7, 11, '#2b2b30')
    L.rect(rx - 12, ry - 2, 24, 3, '#1a1a1e')
    L.disco(rx - 3, ry - 11, 5, '#4a4a52')
    L.px(rx - 5, ry - 14, '#7a7a86')
    L.px(rx + 4, ry - 6, '#4a4a52')
    # escaneo: recuadro que se cierra, franja que pasa y etiqueta
    k = suave((t - .5) / .6)
    if .5 < t < 3.3:
        m = lerp(10, 0, k)
        x0, y0, x1, y1 = rx - 15 - m, ry - 22 - m, rx + 15 + m, ry + 2 + m
        col = '#7be09a' if t > 1.8 else '#f3f0ec'
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            L.rect(min(cx, cx + dx * 5), cy, 5, 1, col)
            L.rect(cx, min(cy, cy + dy * 5), 1, 5, col)
        if 1.0 < t < 1.8:
            y = lerp(y0, y1, (t - 1.0) / .8)
            L.rect(x0, y, x1 - x0, 1, '#ff3b44')
            L.rect(x0, y - 4, x1 - x0, 4, '#ff3b44', .15)
            L.linea(62, 40, x0, y, '#6fd3ff', 1, .35)
        if t > 1.8:
            globo(L, rx - 26, 20, 'BASALTO 91%', '#7be09a')
    feliz = 1.8 < t < 3.2
    clawd(L, 44, 60, brazo=(15, 3), mano='telefono', ojos='feliz' if feliz else 'normal', mira=1)
    return L, D


# ---------------------------------------------------------------- VoyBus
def voybus(t):
    D = 4.0
    L = Lienzo(132, 76)
    cielo(L, 52, '#0b0a14', '#1a1f3a', 4)
    R = Azar(5)
    x = 0
    while x < 132:  # edificios con ventanas encendidas
        w, h = 10 + int(R() * 14), 14 + int(R() * 22)
        L.rect(x, 52 - h, w - 1, h, '#141826')
        for wy in range(52 - h + 3, 50, 4):
            for wx in range(x + 2, x + w - 3, 4):
                if R() > .55:
                    L.rect(wx, wy, 2, 2, '#f2c14e', .8)
        x += w
    L.rect(0, 52, 132, 24, '#1c1f28')
    L.rect(0, 52, 132, 2, '#3a3f4e')
    for i in range(0, 132, 14):
        L.rect(i + 2, 66, 7, 1, '#f2c14e', .6)
    titulo(L, 'VOYBUS', '#6aafff')
    # paradero y campana de solicitud
    L.rect(98, 30, 2, 24, '#7d879c')
    L.rect(92, 26, 14, 8, '#2b6cb0')
    L.texto('P', 99, 28, '#ffffff', 1, 'centro')
    if .3 < t < 1.6:
        globo(L, 74, 12, '¡PARADA!', '#f2c14e')
    # el bus entra, para en el paradero, abre la puerta y sigue
    if t < 1.6:
        bx = lerp(-70, 30, sale(t / 1.6))
    elif t < 2.8:
        bx = 30
    else:
        bx = lerp(30, 150, ((t - 2.8) / 1.2) ** 2)
    by = 34
    L.rect(bx, by, 64, 22, INK)
    L.rect(bx + 1, by + 1, 62, 20, '#f2a23a')
    L.rect(bx + 1, by + 1, 62, 2, '#ffd27a')
    L.rect(bx + 1, by + 14, 62, 2, '#c0392b')
    for i in range(4):
        L.rect(bx + 4 + i * 11, by + 4, 9, 7, '#1d2a44')
        L.rect(bx + 4 + i * 11, by + 4, 9, 1, '#6aafff', .5)
    # cabina con Clawd al volante
    L.rect(bx + 50, by + 3, 12, 10, '#1d2a44')
    puerta = 2.0 < t < 2.6
    L.rect(bx + 46, by + 3, 3, 15, '#6aafff' if puerta else '#1d2a44')
    sub = Lienzo(30, 24, '#1d2a44')
    clawd(sub, 14, 26, sin_patas=True, ojos='feliz' if 1.6 < t < 2.8 else 'normal', mira=1)
    img = sub.c[6:16, 8:20]
    for yy in range(img.shape[0]):
        for xx in range(img.shape[1]):
            px_, py_ = int(bx + 50 + xx), by + 3 + yy
            if 0 <= px_ < L.w:
                L.c[py_, px_] = img[yy, xx]
    L.brillo(bx + 64, by + 16, 10, '#fff1c0', .5)
    for wx in (bx + 12, bx + 50):
        L.disco(wx, by + 22, 4, INK)
        L.disco(wx, by + 22, 2, '#7d879c')
        a = t * 12 if not (1.6 < t < 2.8) else 0
        L.px(wx + math.cos(a) * 2, by + 22 + math.sin(a) * 2, '#0c0a12')
    return L, D


ESCENAS = {
    'portada': (portada, 4), 'foreman': (foreman, 3), 'ufc': (ufc, 3), 'velo': (velo, 3),
    'teatro': (teatro, 3), 'rocas': (rocas, 3), 'voybus': (voybus, 3),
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


def render(nombre, hoja=False):
    fn, esc = ESCENAS[nombre]
    _, D = fn(0)
    n = round(D * FPS)
    cuadros = [fn(i / FPS)[0].imagen(esc) for i in range(n)]
    guardar_gif(cuadros, RAIZ / 'img' / f'{nombre}.gif', FPS)
    if hoja:
        (RAIZ / 'fuente' / 'hojas').mkdir(exist_ok=True)
        sel = cuadros[::max(1, n // 12)][:12]
        w, h = sel[0].size
        s = Image.new('RGB', (w * 4, h * 3))
        for i, c in enumerate(sel):
            s.paste(c, ((i % 4) * w, (i // 4) * h))
        s.save(RAIZ / 'fuente' / 'hojas' / f'{nombre}.png')
    return n


if __name__ == '__main__':
    hoja = '--hoja' in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith('--')]
    for nombre in solo or ESCENAS:
        print(nombre, render(nombre, hoja), 'cuadros')
    if not solo:
        for txt, col in (('PORTAFOLIO', '#d97757'), ('LINKEDIN', '#6aafff'), ('CV', '#f2c14e'), ('CORREO', '#7be09a')):
            boton(txt, col).save(RAIZ / 'img' / f'btn-{txt.lower()}.png')
