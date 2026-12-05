"""Motor mínimo de pixel art para los GIF del perfil.

Clawd (la mascota de Claude Code) con casco, con el mismo sprite, paleta y martillo que
SinLeeke/foreman (docs/readme/fuente/_foreman.js). Coordenadas en píxeles lógicos; el GIF se
escala por un entero al final, así cada píxel queda nítido.
"""
import math
import numpy as np
from PIL import Image

TAU = math.tau


def hx(c):
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def lerp(a, b, k):
    return a + (b - a) * k


def suave(k):  # ease in-out
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def sale(k):  # ease out
    k = min(1, max(0, k))
    return 1 - (1 - k) ** 3


class Azar:  # random con semilla, nada de Math.random
    def __init__(self, semilla):
        self.s = (semilla * 2654435761) & 0xffffffff or 1

    def __call__(self):
        self.s ^= (self.s << 13) & 0xffffffff
        self.s ^= self.s >> 17
        self.s ^= (self.s << 5) & 0xffffffff
        return self.s / 0xffffffff


class Lienzo:
    def __init__(self, w, h, fondo='#0c0a12'):
        self.w, self.h = w, h
        self.c = np.empty((h, w, 3))
        self.c[:] = hx(fondo)
        self.luz = np.zeros((h, w, 3))

    def rect(self, x, y, w, h, col, a=1.0):
        x0, y0 = int(round(x)), int(round(y))
        x1, y1 = x0 + int(round(w)), y0 + int(round(h))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if x1 <= x0 or y1 <= y0 or a <= 0:
            return
        z = self.c[y0:y1, x0:x1]
        z[:] = z * (1 - a) + hx(col) * a

    def px(self, x, y, col, a=1.0):
        self.rect(x, y, 1, 1, col, a)

    def linea(self, x0, y0, x1, y1, col, g=1, a=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(n + 1):
            k = i / n
            self.rect(lerp(x0, x1, k) - (g - 1) / 2, lerp(y0, y1, k) - (g - 1) / 2, g, g, col, a)

    def disco(self, cx, cy, r, col, a=1.0):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                    self.px(x, y, col, a)

    def brillo(self, cx, cy, r, col, k):
        """Luz aditiva redonda: solo para lo que de verdad brilla (chispas, focos, pantallas)."""
        if k <= 0:
            return
        x0, x1 = max(0, int(cx - r)), min(self.w, int(cx + r) + 1)
        y0, y1 = max(0, int(cy - r)), min(self.h, int(cy + r) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2) / r
        f = np.clip(1 - d, 0, 1) ** 2 * k
        self.luz[y0:y1, x0:x1] += f[..., None] * hx(col)

    def texto(self, t, x, y, col, esc=1, alinear='izq', a=1.0, sombra=None):
        w = ancho_texto(t, esc)
        if alinear == 'centro':
            x -= w / 2
        elif alinear == 'der':
            x -= w
        x, y = round(x), round(y)
        if sombra:
            self.texto(t, x + esc, y + esc, sombra, esc, 'izq', a)
        for ch in t:
            base, acento = ACENTOS.get(ch, (ch, None))
            g = FUENTE.get(base, FUENTE['?'])
            for fy, fila in enumerate(g):
                for fx, b in enumerate(fila):
                    if b == '#':
                        self.rect(x + fx * esc, y + fy * esc, esc, esc, col, a)
            if acento == '´':
                cx = x + (len(g[0]) // 2) * esc
                self.rect(cx, y - 2 * esc, esc, esc, col, a)
                self.rect(cx + esc, y - 3 * esc, esc, esc, col, a)
            if acento == '~':
                self.rect(x, y - 2 * esc, len(g[0]) * esc, esc, col, a)
            x += (len(g[0]) + 1) * esc

    def imagen(self, esc):
        arr = np.clip(self.c + self.luz, 0, 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGB').resize((self.w * esc, self.h * esc), Image.NEAREST)


# Fuente pixel de 5 filas, ancho variable.
_F = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '.##'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['.##', '#..', '#.#', '#.#', '.##'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['###', '.#.', '.#.', '.#.', '###'], 'J': ['..#', '..#', '..#', '#.#', '.#.'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#'],
    'O': ['.#.', '#.#', '#.#', '#.#', '.#.'], 'P': ['##.', '#.#', '##.', '#..', '#..'],
    'Q': ['.#.', '#.#', '#.#', '#.#', '.##'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['.##', '#..', '.#.', '..#', '##.'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '.##.'], 'V': ['#.#', '#.#', '#.#', '.#.', '.#.'],
    'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    '0': ['###', '#.#', '#.#', '#.#', '###'], '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['##.', '..#', '.#.', '#..', '###'], '3': ['##.', '..#', '.#.', '..#', '##.'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '##.', '..#', '##.'],
    '6': ['.##', '#..', '###', '#.#', '###'], '7': ['###', '..#', '.#.', '.#.', '.#.'],
    '8': ['###', '#.#', '###', '#.#', '###'], '9': ['###', '#.#', '###', '..#', '##.'],
    ' ': ['..', '..', '..', '..', '..'], '.': ['.', '.', '.', '.', '#'], ',': ['.', '.', '.', '#', '#'],
    ':': ['.', '#', '.', '#', '.'], '!': ['#', '#', '#', '.', '#'], '¡': ['#', '.', '#', '#', '#'],
    '?': ['##.', '..#', '.#.', '...', '.#.'], '-': ['...', '...', '###', '...', '...'],
    '+': ['...', '.#.', '###', '.#.', '...'], '%': ['#.#', '..#', '.#.', '#..', '#.#'],
    '/': ['..#', '..#', '.#.', '#..', '#..'], '·': ['.', '.', '#', '.', '.'], "'": ['#', '#', '.', '.', '.'],
    '>': ['#..', '.#.', '..#', '.#.', '#..'], '<': ['..#', '.#.', '#..', '.#.', '..#'],
    '#': ['#.#', '###', '#.#', '###', '#.#'], '(': ['.#', '#.', '#.', '#.', '.#'], ')': ['#.', '.#', '.#', '.#', '#.'],
}
FUENTE = _F
ACENTOS = {'Á': ('A', '´'), 'É': ('E', '´'), 'Í': ('I', '´'), 'Ó': ('O', '´'), 'Ú': ('U', '´'), 'Ñ': ('N', '~')}


def ancho_texto(t, esc=1):
    return sum((len(FUENTE.get(ACENTOS.get(c, (c,))[0], FUENTE['?'])[0]) + 1) * esc for c in t) - esc


# ---------------------------------------------------------------- Clawd
INK = '#0c0a12'
CLAWD = ['....HHHH.....', '...HWHHHH....', '..BBBBBBBBB..', '..CCCCCCCCC..', '..CCeCCCeCC..',
         '..CCeCCCeCC..', 'AACCCCCCCCCAA', '..cCCCCCCCc..', '..C.C...C.C..', '..C.C...C.C..']
PAL = {'H': '#f2c14e', 'W': '#fff1b0', 'B': '#b8892a', 'C': '#d97757', 'e': '#d97757', 'c': '#7a3220', 'A': '#7a3220'}
PIEL, LUZ_PIEL, SOMBRA_PIEL = '#d97757', '#f0a385', '#b25d42'
K = 2
# Manos del martillo, en celdas, igual que foreman (golpe en la fase 0.6)
MARTILLO = {'up': ((8, -2), (6, -6)), 'mid': ((13, 2), (16, -1)), 'down': ((13, 6), (16, 8)), 'idle': ((12, 7), (13, 9))}


def golpe(ph):
    return 'up' if ph < .45 else 'mid' if ph < .6 else 'down' if ph < .8 else 'mid' if ph < .9 else 'up'


def clawd(L, x, suelo, *, dy=0, paso=-1, ojos='normal', mira=0, brazo=None, izq=None, mano=None,
          martillo=None, casco=True, sentado=False, cascos_musica=False, sin_patas=False):
    """Dibuja a Clawd con los pies en (x, suelo).

    brazo: punto (cx, cy) en celdas para la mano derecha; martillo: 'up'|'mid'|'down'|'idle' (pone brazo y cabeza);
    izq: punto en celdas para la mano izquierda (si no, muñón); mano: 'guante'|'telefono'|'abierta'|None.
    paso: 0..3 ciclo de caminata; ojos: normal|feliz|cerrados|esfuerzo|parpadeo.
    """
    x0, y0 = round(x) - 13, round(suelo) - 20 + round(dy) + (4 if sentado else 0)
    if paso in (1, 3):
        y0 -= 1
    P = lambda cx, cy: (x0 + cx * K, y0 + cy * K)
    L.rect(x - 7, suelo - 1, 14, 1, '#000000', .35)
    cabeza = None
    if martillo:
        brazo, cabeza = MARTILLO[martillo]

    def dibuja_brazo(origen, punto, cab=None):
        sx, sy = P(*origen)
        hx_, hy_ = P(*punto)
        L.linea(sx, sy, hx_, hy_, PIEL, 3)
        if cab:
            mx, my = P(*cab)
            L.linea(hx_, hy_, mx, my, '#8a5a32', 2)
            L.rect(mx - 3, my - 3, 6, 6, INK)
            L.rect(mx - 2, my - 2, 4, 4, '#9aa3b5')
            L.rect(mx - 2, my - 2, 4, 1, '#e8ecf5')
        if mano == 'guante':
            L.rect(hx_ - 3, hy_ - 3, 6, 6, '#7a1218')
            L.rect(hx_ - 3, hy_ - 3, 5, 5, '#e0323c')
            L.rect(hx_ - 2, hy_ - 3, 3, 1, '#ff8a8a')
        elif mano == 'telefono':
            L.rect(hx_ - 2, hy_ - 6, 5, 8, INK)
            L.rect(hx_ - 1, hy_ - 5, 3, 5, '#6fd3ff')
            L.brillo(hx_, hy_ - 3, 5, '#6fd3ff', .25)
        else:
            L.rect(hx_ - 1, hy_ - 1, 3, 3, PIEL)

    if martillo == 'up':
        dibuja_brazo((10, 6), brazo, cabeza)
    filas = CLAWD[:8] if (sentado or sin_patas) else CLAWD
    for cy, fila in enumerate(filas):
        for cx, ch in enumerate(fila):
            if ch == '.':
                continue
            if ch in 'HWB' and not casco:
                continue
            if ch == 'A' and ((cx > 6 and brazo) or (cx < 6 and izq)):
                continue
            if cy == 9 and paso == 0 and cx in (2, 8):
                continue
            if cy == 9 and paso == 2 and cx in (4, 10):
                continue
            L.rect(x0 + cx * K, y0 + cy * K, K, K, PAL[ch])
    L.rect(x0 + 2 * K, y0 + 3 * K, 9 * K, 1, LUZ_PIEL)
    for cy in range(3, 8):
        L.rect(x0 + 11 * K - 1, y0 + cy * K, 1, K, SOMBRA_PIEL)
    if casco:
        L.rect(x0 + 4 * K, y0 + 2 * K, 5 * K, 1, '#fff1b0', .5)
    if cascos_musica:
        for cx in (1, 11):
            L.rect(x0 + cx * K - 1, y0 + 3 * K, 4, 6, '#1d1a28')
            L.rect(x0 + cx * K, y0 + 4 * K, 2, 3, '#ff3b44')
        L.linea(x0 + 2 * K, y0 + 3 * K, x0 + 2 * K, y0 + 1, '#1d1a28', 2)
        L.linea(x0 + 11 * K, y0 + 3 * K, x0 + 11 * K, y0 + 1, '#1d1a28', 2)
        L.linea(x0 + 2 * K, y0, x0 + 11 * K, y0, '#1d1a28', 2)
    # ojos
    for cx in (4, 8):
        ex, ey = x0 + (cx + mira) * K, y0 + 4 * K
        if ojos == 'normal':
            L.rect(ex, ey, K, 2 * K, INK)
        elif ojos == 'parpadeo':
            L.rect(ex, ey + K, K, 1, INK)
        elif ojos == 'feliz':
            L.rect(ex - 1, ey + 1, 1, 2, INK)
            L.rect(ex, ey, K, 1, INK)
            L.rect(ex + K, ey + 1, 1, 2, INK)
        elif ojos == 'cerrados':
            L.rect(ex - 1, ey + 2, K + 2, 1, INK)
        elif ojos == 'esfuerzo':
            o = (0, 1, 0) if cx == 4 else (1, 0, 1)
            for j, d in enumerate(o):
                L.rect(ex + d, ey + j * 1.4, 1, 1, INK)
    if ojos in ('feliz', 'cerrados'):
        for cx in (3, 9):
            L.rect(x0 + cx * K, y0 + 6 * K, K, 1, LUZ_PIEL)
    if izq:
        sx, sy = P(2, 6)
        hx_, hy_ = P(*izq)
        L.linea(sx, sy, hx_, hy_, PIEL, 3)
        if mano == 'guante':
            L.rect(hx_ - 3, hy_ - 3, 6, 6, '#7a1218')
            L.rect(hx_ - 3, hy_ - 3, 5, 5, '#e0323c')
        else:
            L.rect(hx_ - 1, hy_ - 1, 3, 3, PIEL)
    if martillo != 'up' and brazo:
        dibuja_brazo((10, 6), brazo, cabeza)
    return P


def chispas(L, cx, cy, edad, semilla, color='#ffd65a', n=10):
    """Destello y chispas de un golpe durante 0.45 s, como impact() de foreman."""
    if edad < 0 or edad >= .45:
        return
    if edad < .1:
        L.brillo(cx, cy - 2, 14, '#fff1c0', .9 * (1 - edad / .1))
        L.rect(cx - 2, cy - 3, 5, 1, '#ffffff')
        L.rect(cx, cy - 5, 1, 5, '#ffffff')
    R = Azar(semilla)
    for _ in range(n):
        a = -math.pi / 2 + (R() - .5) * 2.4
        v, vida = 45 + R() * 70, .2 + R() * .22
        if edad > vida:
            continue
        k = edad / vida
        px, py = cx + math.cos(a) * v * edad, cy - 2 + math.sin(a) * v * edad + 260 * edad * edad
        if py > cy:
            continue
        c = '#ffffff' if k < .35 else color if k < .7 else '#ff8a2a'
        L.px(px, py, c)
        L.brillo(px, py, 3, c, .5 * (1 - k))


def globo(L, x, y, texto, col='#f3f0ec', tinta=INK):
    w = ancho_texto(texto) + 6
    L.rect(x, y, w, 9, col)
    L.rect(x + 1, y - 1, w - 2, 1, col)
    L.rect(x + 1, y + 9, w - 2, 1, col)
    L.rect(x + 3, y + 10, 3, 2, col)
    L.rect(x + 2, y + 12, 2, 1, col)
    L.texto(texto, x + 3, y + 2, tinta)


def guardar_gif(cuadros, ruta, fps=20):
    """GIF en bucle con una paleta común: los colores no saltan entre cuadros."""
    muestra = Image.new('RGB', (cuadros[0].width, cuadros[0].height * min(len(cuadros), 12)))
    paso = max(1, len(cuadros) // 12)
    for i, c in enumerate(cuadros[::paso][:12]):
        muestra.paste(c, (0, i * c.height))
    paleta = muestra.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [c.quantize(palette=paleta, dither=Image.Dither.NONE) for c in cuadros]
    q[0].save(ruta, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, optimize=True, disposal=1)
