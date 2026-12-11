"""Motor de pixel art para los GIF del perfil.

Primitivas (Lienzo, curvas, efectos, fuente, GIF) y dos personajes: Atacamito, el personaje del perfil, y Clawd, que
solo aparece en la escena de foreman porque foreman es sobre agentes de IA. Los personajes de cada proyecto están en
personajes.py. Coordenadas en píxeles lógicos; el GIF se escala por un entero al final.
"""
import math
import numpy as np
from PIL import Image

TAU = math.tau
_HX = {}


def hx(c):
    if c not in _HX:
        s = c.lstrip('#')
        if len(s) == 3:
            s = ''.join(ch * 2 for ch in s)
        _HX[c] = np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)
    return _HX[c]


def mezcla(a, b, k):
    v = hx(a) * (1 - k) + hx(b) * k
    return '#%02x%02x%02x' % tuple(int(round(x)) for x in v)


def lerp(a, b, k):
    return a + (b - a) * k


def clamp(v, a, b):
    return max(a, min(b, v))


def suave(k):  # entra y sale suave
    k = clamp(k, 0, 1)
    return k * k * (3 - 2 * k)


def sale(k):  # rápido al principio, frena al final
    k = clamp(k, 0, 1)
    return 1 - (1 - k) ** 3


def entra(k):  # lento al principio, acelera (golpes)
    k = clamp(k, 0, 1)
    return k * k * k


def rebota(k):  # pasa de largo y vuelve (aparecer con gracia)
    k = clamp(k, 0, 1)
    return 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2


def resorte(edad, amp=1.0, f=22.0, amort=7.0):
    """Oscilación amortiguada que empieza en `amp` a la edad 0: casco, saco, letreros."""
    return 0.0 if edad < 0 else amp * math.exp(-amort * edad) * math.cos(f * edad)


def tramo(t, claves):
    """Interpola entre claves [(t, valor, curva)]; la curva es la del tramo que llega a esa clave."""
    if t <= claves[0][0]:
        return claves[0][1]
    for (t0, v0, _), (t1, v1, f) in zip(claves, claves[1:]):
        if t <= t1:
            return lerp(v0, v1, (f or suave)((t - t0) / (t1 - t0)))
    return claves[-1][1]


class Azar:  # random con semilla: el GIF sale igual cada vez
    def __init__(self, semilla):
        self.s = (semilla * 2654435761 + 1013904223) & 0xffffffff or 1

    def __call__(self):
        self.s ^= (self.s << 13) & 0xffffffff
        self.s ^= self.s >> 17
        self.s ^= (self.s << 5) & 0xffffffff
        return self.s / 0xffffffff


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16


class Lienzo:
    def __init__(self, w, h, fondo='#0c0a12'):
        self.w, self.h = w, h
        self.c = np.empty((h, w, 3))
        self.c[:] = hx(fondo)
        self.luz = np.zeros((h, w, 3))
        self.off = (0, 0)
        yy, xx = np.mgrid[0:h, 0:w]
        self._yy, self._xx = yy, xx
        self._bayer = BAYER[yy % 4, xx % 4]

    # ------------------------------------------------ formas
    def rect(self, x, y, w, h, col, a=1.0):
        x0, y0 = int(round(x)), int(round(y))
        x1, y1 = int(round(x + w)), int(round(y + h))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if x1 <= x0 or y1 <= y0 or a <= 0:
            return
        z = self.c[y0:y1, x0:x1]
        if a >= 1:
            z[:] = hx(col)
        else:
            z[:] = z * (1 - a) + hx(col) * a

    def px(self, x, y, col, a=1.0):
        self.rect(math.floor(x), math.floor(y), 1, 1, col, a)

    def linea(self, x0, y0, x1, y1, col, g=1, a=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.2) or 1
        hecho = set()
        for i in range(n + 1):
            k = i / n
            p = (round(lerp(x0, x1, k) - (g - 1) / 2), round(lerp(y0, y1, k) - (g - 1) / 2))
            if p not in hecho:
                hecho.add(p)
                self.rect(p[0], p[1], g, g, col, a)

    def elipse(self, cx, cy, rx, ry, col, a=1.0):
        if rx <= 0 or ry <= 0 or a <= 0:
            return
        x0, x1 = max(0, int(cx - rx - 1)), min(self.w, int(cx + rx + 2))
        y0, y1 = max(0, int(cy - ry - 1)), min(self.h, int(cy + ry + 2))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = self._yy[y0:y1, x0:x1], self._xx[y0:y1, x0:x1]
        m = ((xx + .5 - cx) / rx) ** 2 + ((yy + .5 - cy) / ry) ** 2 <= 1
        sub = self.c[y0:y1, x0:x1]
        sub[m] = sub[m] * (1 - a) + hx(col) * a if a < 1 else hx(col)

    def disco(self, cx, cy, r, col, a=1.0):
        self.elipse(cx, cy, r, r, col, a)

    def trapecio(self, y0, y1, xa0, xb0, xa1, xb1, col, a=1.0):
        """Relleno entre dos bordes rectos: a la altura y0 va de xa0 a xb0, a la y1 de xa1 a xb1."""
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            k = (y - y0) / max(1, y1 - y0)
            self.rect(lerp(xa0, xa1, k), y, lerp(xb0, xb1, k) - lerp(xa0, xa1, k), 1, col, a)

    def trama(self, x, y, w, h, col, k, a=1.0):
        """Mezcla ordenada (Bayer 4x4): pinta `col` en la fracción k de los píxeles, sin colores intermedios."""
        x0, y0 = max(0, int(round(x))), max(0, int(round(y)))
        x1, y1 = min(self.w, int(round(x + w))), min(self.h, int(round(y + h)))
        if x1 <= x0 or y1 <= y0 or k <= 0:
            return
        m = self._bayer[y0:y1, x0:x1] < k
        sub = self.c[y0:y1, x0:x1]
        sub[m] = sub[m] * (1 - a) + hx(col) * a if a < 1 else hx(col)

    def degradado(self, x, y, w, h, cols):
        """Degradado vertical en bandas con trama entre una y otra: se ve pixel art, no vector."""
        n = len(cols) - 1
        for j in range(int(h)):
            u = j / max(1, h - 1) * n
            i = min(int(u), n - 1)
            f = u - i
            self.rect(x, y + j, w, 1, cols[i])
            self.trama(x, y + j, w, 1, cols[i + 1], f)

    # ------------------------------------------------ luz
    def brillo(self, cx, cy, r, col, k):
        """Luz aditiva redonda: solo para lo que de verdad brilla (chispas, focos, pantallas)."""
        if k <= 0 or r <= 0:
            return
        x0, x1 = max(0, int(cx - r)), min(self.w, int(cx + r) + 1)
        y0, y1 = max(0, int(cy - r)), min(self.h, int(cy + r) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = self._yy[y0:y1, x0:x1], self._xx[y0:y1, x0:x1]
        d = np.sqrt((xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2) / r
        f = np.clip(1 - d, 0, 1) ** 2 * k
        self.luz[y0:y1, x0:x1] += f[..., None] * hx(col)

    def foco(self, x0, y0, w0, x1, y1, w1, col, k):
        """Cono de luz aditivo de (x0,y0) a (x1,y1), ancho w0 arriba y w1 abajo, con bordes suaves."""
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            u = (y - y0) / max(1, y1 - y0)
            cx, hw = lerp(x0, x1, u), lerp(w0, w1, u) / 2
            xa, xb = max(0, int(cx - hw)), min(self.w, int(cx + hw) + 1)
            if xb <= xa:
                continue
            d = np.abs(np.arange(xa, xb) + .5 - cx) / max(hw, .5)
            f = np.clip(1 - d ** 2, 0, 1) * k * (1 - .45 * u)
            self.luz[y, xa:xb] += f[:, None] * hx(col)

    def oscurecer(self, k, col='#05040a'):
        if k > 0:
            self.c = self.c * (1 - k) + hx(col) * k
            self.luz *= 1 - k * .6

    def iris(self, cx, cy, r):
        """Cierre de caricatura: todo negro fuera del círculo."""
        m = (self._xx + .5 - cx) ** 2 + (self._yy + .5 - cy) ** 2 > max(r, 0) ** 2
        self.c[m] = hx('#05040a')
        self.luz[m] = 0

    def vineta(self, k=.35):
        u = (self._xx + .5) / self.w * 2 - 1
        v = (self._yy + .5) / self.h * 2 - 1
        f = np.clip(1 - k * (u * u * .6 + v * v * .8), 0, 1)
        self.c *= f[..., None]

    # ------------------------------------------------ texto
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
        if self.off != (0, 0):
            arr = np.roll(arr, (round(self.off[1]), round(self.off[0])), axis=(0, 1))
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
    '?': ['##.', '..#', '.#.', '...', '.#.'], '¿': ['.#.', '...', '.#.', '#..', '.##'],
    '-': ['...', '...', '###', '...', '...'],
    '+': ['...', '.#.', '###', '.#.', '...'], '%': ['#.#', '..#', '.#.', '#..', '#.#'],
    '/': ['..#', '..#', '.#.', '#..', '#..'], '·': ['.', '.', '#', '.', '.'], "'": ['#', '#', '.', '.', '.'],
    '>': ['#..', '.#.', '..#', '.#.', '#..'], '<': ['..#', '.#.', '#..', '.#.', '..#'],
    '#': ['#.#', '###', '#.#', '###', '#.#'], '(': ['.#', '#.', '#.', '#.', '.#'], ')': ['#.', '.#', '.#', '.#', '#.'],
    '✓': ['....#', '...#.', '#.#..', '.#...', '.....'], '♪': ['.##', '.#.', '.#.', '##.', '##.'],
    '×': ['...', '#.#', '.#.', '#.#', '...'], '*': ['#.#', '.#.', '###', '.#.', '#.#'],
}
FUENTE = _F
ACENTOS = {'Á': ('A', '´'), 'É': ('E', '´'), 'Í': ('I', '´'), 'Ó': ('O', '´'), 'Ú': ('U', '´'), 'Ñ': ('N', '~')}


def ancho_texto(t, esc=1):
    return sum((len(FUENTE.get(ACENTOS.get(c, (c,))[0], FUENTE['?'])[0]) + 1) * esc for c in t) - esc


# ---------------------------------------------------------------- Atacamito
# Atacamito es una piedrita de atacamita, el mineral verde de cobre que lleva el nombre del desierto de Atacama, con
# casco de minero. Cuerpo de roca con las esquinas de arriba gastadas, ojos blancos con pupila que mira, dos patas
# gruesas, bracitos que cuelgan y unas vetas de cristal que brillan.
INK = '#0c0a12'
BLANCO = '#f3f0ec'
SPRITE = ['....HHHH.....', '...HWHHHH....', '..BBBBBBBBB..', '...CCCCCC....', '..CCCCCCCCC..',
          '..CCCCCCCCC..', '..CCCCCCCCC..', '...CCCCCCCC..', '...LL...LL...', '...LL...LL...']
PIEL, LUZ_PIEL, SOMBRA_PIEL, OSCURO = '#3fb489', '#9ff0c8', '#24806a', '#123f36'
PAL = {'H': '#f2c14e', 'W': '#fff1b0', 'B': '#b8892a', 'C': PIEL, 'L': '#1d5a4b', 'A': '#33a07b'}
CRISTAL, OJO, RUBOR = '#d8fff0', '#f7fffb', '#ff8fa8'
MIRABLES = ('normal', 'sorpresa', 'decidido', 'cansado')

# Martillo: largo del brazo y del mango (en celdas) y el giro de la muñeca
_LA, _LH, _MU = 3.0, 3.6, .32


def _alcance(K):
    v = complex(_LA * K, 0) + complex(math.cos(_MU), math.sin(_MU)) * _LH * K
    return abs(v), math.atan2(v.imag, v.real)


def pose_martillo(ph, angulo, K=4):
    """Ángulo del brazo en la fase `ph` de un martillazo; la cabeza toca en ph=.5 en la dirección `angulo`.

    Sube despacio (anticipación), baja rapidísimo, se queda clavado un instante y vuelve.
    """
    _, giro = _alcance(K)
    golpe = angulo - giro
    reposo, arriba = golpe - .9, -2.5
    return tramo(ph % 1, [(0, reposo, None), (.38, arriba, suave), (.5, golpe, entra), (.62, golpe, None),
                          (1, reposo, suave)])


def alcance_martillo(K=4):
    return _alcance(K)[0]


def cabeza_martillo(x_hombro, y_hombro, b, K=4):
    m = complex(x_hombro, y_hombro) + complex(math.cos(b), math.sin(b)) * _LA * K
    m += complex(math.cos(b + _MU), math.sin(b + _MU)) * _LH * K
    return m.real, m.imag


def atacamito(L, x, suelo, *, K=4, h=0.0, sq=0.0, lean=0, paso=-1, cara='normal', mira=(0, 0), boca=None,
              rubor=False, der=None, izq=None, mano_der='puno', mano_izq='puno', martillo=None, estela=None,
              casco=(0, 0), sin_casco=False, sentado=False, sin_patas=False, audifonos=False, sombra=True, munones=0):
    """Dibuja a Atacamito con los pies en (x, suelo) y devuelve sus puntos de referencia.

    h: altura del salto; sq: aplastado (+) o estirado (-), desde los pies; lean: inclina la cabeza en píxeles;
    paso: 0..3 ciclo de caminata; cara: normal|parpadeo|feliz|esfuerzo|cansado|dormido|sorpresa|decidido|estrellas|corazon;
    mira: (dx, dy) de las pupilas; boca: None|o|abierta|linea|sonrisa|ondulada;
    der / izq: mano (dx, dy) desde el hombro; mano_*: puno|abierta|guante|telefono;
    martillo: ángulo del brazo derecho con el martillo (ver pose_martillo); estela: ángulo anterior, dibuja la estela;
    casco: (dx, dy) extra del casco suelto; munones: los bracitos sin pose suben o bajan (px).
    """
    sy, sx = 1 - sq, 1 + sq * .6
    cw, ch = K * sx, K * sy
    s = K / 4
    bob = -1 if paso in (1, 3) else 0
    bottom = suelo - h + bob + (2 * K if sentado else 0)
    left = x - 6.5 * cw

    def cX(c, r):
        return left + c * cw + (lean if r <= 5 else 0)

    def cY(r):
        return bottom - (10 - r) * ch

    def celda(c, r, col, dy=0):
        a, b = round(cX(c, r)), round(cY(r) + dy)
        L.rect(a, b, round(cX(c + 1, r)) - a, round(cY(r + 1) + dy) - b, col)

    if sombra and not sentado:
        sw = 13 * K * .7 * (1 - min(h, 30) / 45)
        L.rect(x - sw / 2, suelo - 1, sw, 2, '#000000', .38)
        L.rect(x - sw / 2 + 3, suelo + 1, sw - 6, 1, '#000000', .2)

    hombro_d = (cX(11, 6) + cw / 2, cY(6) + ch / 2)
    hombro_i = (cX(1, 6) + cw / 2, cY(6) + ch / 2)
    pts = {'hombro_d': hombro_d, 'hombro_i': hombro_i, 'cabeza': (x + lean, cY(3)), 'cara': (cX(6.5, 5), cY(5))}

    def mano(px_, py_, tipo, lado=1):
        if tipo == 'abierta':
            L.rect(px_ - 3, py_ - 2, 6, 4, PIEL)
            L.rect(px_ - 3, py_ - 4, 2, 2, PIEL)
            L.rect(px_ + 1, py_ - 4, 2, 2, PIEL)
            L.rect(px_ + 2, py_ - 1, 1, 3, SOMBRA_PIEL)
        elif tipo == 'guante':
            L.rect(px_ - 4, py_ - 4, 9, 8, '#5a0c12')
            L.rect(px_ - 4, py_ - 4, 8, 7, '#d0202c')
            L.rect(px_ - 3, py_ - 4, 4, 1, '#ff8a8a')
            L.rect(px_ - 4, py_ - 3, 1, 3, '#ff5a64')
            L.rect(px_ + lado * 2, py_ - 1, 2, 2, '#8a1018')
            L.rect(px_ - 4, py_ + 3, 8, 2, BLANCO)
        elif tipo == 'telefono':
            L.rect(px_ - 3, py_ - 9, 7, 12, INK)
            L.rect(px_ - 2, py_ - 8, 5, 8, '#1a3a58')
            L.rect(px_ - 2, py_ - 8, 5, 1, '#6fd3ff')
            L.rect(px_ - 1, py_ - 6, 3, 3, '#6fd3ff', .7)
            L.brillo(px_ + .5, py_ - 4, 7, '#6fd3ff', .3)
            L.rect(px_ - 3, py_ - 1, 3, 3, PIEL)
        else:
            L.rect(px_ - 2, py_ - 3, 5, 5, PIEL)
            L.rect(px_ - 2, py_ - 3, 5, 1, LUZ_PIEL)
            L.rect(px_ + 2, py_ - 2, 1, 4, SOMBRA_PIEL)

    def brazo(hombro, d, tipo, lado):
        ax, ay = hombro
        px_, py_ = ax + d[0], ay + d[1]
        L.linea(ax, ay, px_, py_, PAL['A'], 4)
        L.linea(ax + 1, ay + 2, px_ + 1, py_ + 2, SOMBRA_PIEL, 1)
        mano(px_, py_, tipo, lado)
        return px_, py_

    def con_martillo(b):
        ax, ay = hombro_d
        mx, my = ax + math.cos(b) * _LA * K, ay + math.sin(b) * _LA * K
        hx_, hy_ = cabeza_martillo(ax, ay, b, K)
        L.linea(ax, ay, mx, my, PAL['A'], 4)
        L.linea(ax + 1, ay + 2, mx + 1, my + 2, SOMBRA_PIEL, 1)
        L.linea(mx, my, hx_, hy_, '#6a3e1e', 2)
        L.linea(mx, my, lerp(mx, hx_, .8), lerp(my, hy_, .8), '#b07a44', 1)
        # cabeza de acero, perpendicular al mango
        ang = b + _MU
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        for s_ in range(-5, 6):
            for t_ in range(-2, 3):
                col = '#5a6072' if abs(s_) == 5 or t_ == 2 else '#e8ecf5' if t_ == -2 else '#9aa3b5'
                L.px(hx_ + vx * s_ + ux * t_, hy_ + vy * s_ + uy * t_, col)
        mano(mx, my, 'puno')
        pts['martillo'] = (hx_, hy_)

    # la estela del martillazo, detrás de todo
    if martillo is not None and estela is not None and abs(martillo - estela) > .35:
        prev = cabeza_martillo(*hombro_d, estela, K)
        for i in range(1, 7):
            cur = cabeza_martillo(*hombro_d, lerp(estela, martillo, i / 7), K)
            L.linea(prev[0], prev[1], cur[0], cur[1], '#fff6dc', 3, .12 + .3 * i / 7)
            prev = cur
    atras = martillo is not None and martillo < -1.75
    if atras:
        con_martillo(martillo)

    # patas: dos gruesas; al caminar se levanta una, al saltar se recogen
    if not (sentado or sin_patas):
        for r in (8, 9):
            for c, chr_ in enumerate(SPRITE[r]):
                if chr_ != 'L':
                    continue
                izquierda = c < 6
                if r == 9 and ((paso == 0 and izquierda) or (paso == 2 and not izquierda)):
                    continue
                if r == 9 and h > 0 and c in (3, 9):
                    continue
                celda(c, r, PAL['L'])
        for c in (3, 8):  # suela
            if not (h > 0):
                levantada = (paso == 0 and c == 3) or (paso == 2 and c == 8)
                r = 8 if levantada else 9
                L.rect(cX(c, r), cY(r + 1) - 1, 2 * cw, 1, OSCURO)

    # cuerpo de roca
    for r in range(3, 8):
        for c, chr_ in enumerate(SPRITE[r]):
            if chr_ == 'C':
                celda(c, r, PIEL)
    # bracitos que cuelgan a los lados cuando no hacen nada
    for c, lado_d in ((1, False), (11, True)):
        if (lado_d and (der is not None or martillo is not None)) or (not lado_d and izq is not None):
            continue
        dy = munones + ((((not lado_d) == (paso < 2)) * 2 - 1) if paso >= 0 else 0)
        a_ = round(cX(c, 6) + (cw * .35 if not lado_d else -cw * .35))
        L.rect(a_, cY(6) + dy, round(cw), round(ch * 1.6), PAL['A'])
        L.rect(a_, cY(6) + dy + round(ch * 1.6) - 1, round(cw), 1, SOMBRA_PIEL)
    # volumen: cara de arriba iluminada, la de la derecha en sombra, una arista que cruza la roca
    L.rect(cX(3, 3) + 1, cY(3), cX(9, 3) - cX(3, 3) - 1, 1, LUZ_PIEL)
    L.rect(cX(2, 4), cY(4), cw, 1, LUZ_PIEL)
    L.rect(cX(9, 3), cY(3) + 1, 1, 1, LUZ_PIEL)
    L.rect(cX(2, 4), cY(4) + 1, 1, ch * 2, LUZ_PIEL)
    L.rect(cX(9, 3), cY(4) - 1, cw, 1, SOMBRA_PIEL)
    for r in range(4, 8):
        L.rect(cX(11, r) - 1, cY(r), 1, ch, SOMBRA_PIEL)
    L.rect(cX(10, 6) - 1, cY(7), 1, ch, SOMBRA_PIEL)
    L.rect(cX(3, 7), cY(8) - 1, cX(11, 7) - cX(3, 7), 1, SOMBRA_PIEL)
    L.rect(cX(2, 6), cY(7) - 1, cw, 1, SOMBRA_PIEL)
    L.rect(cX(2, 6), cY(7) - 1, 1, 1, OSCURO)
    # cristales que le salen del lomo: la firma de Atacamito
    for (c0, r0, c1, r1, g) in ((10.4, 4.6, 12.3, 2.3, 3), (10.6, 5.6, 12.9, 4.4, 2), (10.0, 4.0, 10.9, 2.9, 2)):
        a0, b0, a1, b1 = cX(c0, 4), cY(r0), cX(c1, 4), cY(r1)
        g = max(1, round(g * s))
        L.linea(a0, b0, a1, b1, '#1f7f6a', g + 1)
        L.linea(a0, b0, a1, b1, '#6fe0c0', g)
        L.linea(a0, b0 - 1, lerp(a0, a1, .7), lerp(b0, b1, .7) - 1, CRISTAL, 1)
        L.px(a1, b1, '#ffffff')
    # vetas de cristal
    L.rect(cX(9.2, 6), cY(6.9), 2 * s, 2 * s, LUZ_PIEL)
    L.px(cX(9.2, 6), cY(6.9), CRISTAL)
    L.px(cX(9.2, 6) + 2 * s, cY(6.9) + 2 * s, SOMBRA_PIEL)
    L.rect(cX(3.6, 7), cY(7.3), max(1, s), max(1, s), LUZ_PIEL)
    L.px(cX(10.2, 5), cY(4.6), CRISTAL)

    # cara: ojos blancos y la pupila es la que mira
    lx, ly = mira
    ew, eh = max(3, int(5 * s + .5)), max(4, int(7 * s + .5))
    pw, ph = max(2, int(3 * s + .5)), max(2, int(4 * s + .5))
    for i, c in enumerate((4, 8)):
        ex = round(cX(c, 4) + cw / 2 - ew / 2)
        ey = round(cY(4) + (2 * ch - eh) / 2)
        qx = ex + (ew - pw) // 2 + int(clamp(round(lx / 2), -1, 1))
        qy = ey + (eh - ph) // 2 + 1 + int(clamp(round(ly / 2), -2, 1))
        if cara == 'normal':
            L.rect(ex, ey, ew, eh, OJO)
            L.rect(qx, qy, pw, ph, INK)
            L.px(qx, qy, '#ffffff', .9)
        elif cara == 'parpadeo':
            L.rect(ex, ey + eh // 2, ew, max(1, round(2 * s)), INK)
        elif cara == 'feliz':
            L.rect(ex, ey + 3 * s, max(1, s), 2 * s, INK)
            L.rect(ex + max(1, s), ey + 1 * s, ew - 2 * max(1, s), 2 * s, INK)
            L.rect(ex + ew - max(1, s), ey + 3 * s, max(1, s), 2 * s, INK)
        elif cara == 'esfuerzo':
            for j, d in enumerate((0, 2, 0) if i == 0 else (2, 0, 2)):
                L.rect(ex + d * s, ey + (1 + j * 2) * s, 2 * s, 2 * s, INK)
        elif cara == 'cansado':
            L.rect(ex, ey + 3 * s, ew, eh - 3 * s, OJO)
            L.rect(qx, max(qy, ey + 4 * s), pw, ph - 1, INK)
            L.rect(ex - 1, ey + 3 * s - 1, ew + 2, max(1, s), OSCURO)
        elif cara == 'dormido':
            L.rect(ex, ey + 4 * s, max(1, s), 2 * s, INK)
            L.rect(ex + max(1, s), ey + 5 * s, ew - 2 * max(1, s), 2 * s, INK)
            L.rect(ex + ew - max(1, s), ey + 4 * s, max(1, s), 2 * s, INK)
        elif cara == 'sorpresa':
            L.rect(ex - 1, ey - 1, ew + 2, eh + 2, OJO)
            L.rect(ex + (ew - 2) // 2 + int(clamp(lx, -1, 1)), ey + (eh - 2) // 2, 2, 2, INK)
        elif cara == 'decidido':
            L.rect(ex, ey, ew, eh, OJO)
            L.rect(qx, qy + 1, pw, ph - 1, INK)
            for j in range(ew + 2):
                yb = ey - 1 + (j if i == 0 else ew + 1 - j) * .6
                L.rect(ex - 1 + j, ey - 1, 1, max(0, yb - ey + 1), PIEL)
                L.px(ex - 1 + j, yb, OSCURO)
        elif cara == 'estrellas':
            L.rect(ex - 1, ey + 3 * s, ew + 2, 2 * s, '#ffd65a')
            L.rect(ex + 1 * s, ey + 1 * s, 2 * s, eh - 2 * s, '#ffd65a')
            L.rect(ex + 1 * s, ey + 3 * s, 2 * s, 2 * s, '#ffffff')
            L.brillo(ex + 2, ey + 4, 5, '#ffd65a', .35)
        elif cara == 'corazon':
            L.rect(ex - 1, ey + 1, 2, 3, '#e0323c')
            L.rect(ex + 2, ey + 1, 2, 3, '#e0323c')
            L.rect(ex - 1, ey + 2, 5, 2, '#e0323c')
            L.rect(ex, ey + 4, 3, 1, '#e0323c')
            L.rect(ex + 1, ey + 5, 1, 1, '#e0323c')
            L.px(ex - 1, ey + 1, '#ff9aa0')
    if rubor or cara in ('feliz', 'dormido', 'corazon', 'estrellas'):
        for c in (3, 9):
            L.rect(cX(c, 6) + (1 if c == 3 else -1), cY(6) + 1, cw, 2 * s, RUBOR, .6)
    bx, by = cX(6, 6) + cw / 2 + (lx if cara in MIRABLES else 0) * .5, cY(6) + 1
    if boca is None and cara == 'esfuerzo':
        boca = 'linea'
    if boca is None and cara == 'cansado':
        boca = 'ondulada'
    if boca == 'o':
        L.rect(bx - 1, by, 3, 3, INK)
        L.px(bx, by + 1, '#7a1218')
    elif boca == 'abierta':
        L.rect(bx - 2, by, 5, 3, INK)
        L.rect(bx - 1, by + 2, 3, 1, '#e0323c')
    elif boca == 'linea':
        L.rect(bx - 4, by + 1, cw * 2, 1, INK)
    elif boca == 'sonrisa':
        L.rect(bx - 2, by, 1, 1, INK)
        L.rect(bx - 1, by + 1, 3, 1, INK)
        L.rect(bx + 2, by, 1, 1, INK)
    elif boca == 'ondulada':
        for j in range(5):
            L.px(bx - 2 + j, by + 1 + (j % 2), INK)

    # casco de minero suelto, con su linterna
    if not sin_casco:
        hx0, hy0 = round(x - 6.5 * K + lean + casco[0]), round(cY(3) - 3 * K + casco[1])
        for r in range(3):
            for c, chr_ in enumerate(SPRITE[r]):
                if chr_ != '.':
                    L.rect(hx0 + c * K, hy0 + r * K, K, K, PAL[chr_])
        L.rect(hx0 + 3 * K, hy0 + 2 * K, 5 * K, 1, '#fff1b0', .55)
        L.rect(hx0 + 2 * K, hy0 + 3 * K - 1, 9 * K, 1, '#7a5a1a')
        L.rect(hx0 + 4 * K + 1, hy0 + 1, 2, K - 1, '#ffffff', .6)
        lx0, ly0 = hx0 + 8 * K, hy0 + K
        L.rect(lx0, ly0, round(2 * s) + 1, round(3 * s), '#4a4f5e')
        L.rect(lx0 + 1, ly0 + 1, round(2 * s), round(2 * s), '#fff6c8')
        L.brillo(lx0 + 1 + s, ly0 + 1 + s, 6 * s, '#fff1b0', .35)
        pts['casco'] = (hx0 + 6 * K, hy0)
    if audifonos:
        top = round(cY(3) - 3 * K + casco[1]) - 2
        for c in (1, 11):
            cx_ = cX(c, 4)
            L.rect(cx_ - 1, cY(3) + 2, cw + 2, ch * 2.6, '#1d1a28')
            L.rect(cx_, cY(3) + 3, cw, ch * 2.6 - 2, '#ff3b44')
            L.rect(cx_, cY(3) + 3, 1, ch * 2.6 - 2, '#ff8a8a')
        L.linea(cX(1.5, 3), cY(3) + 2, cX(2.5, 3), top + 2, '#3a3550', 2)
        L.linea(cX(11.5, 3), cY(3) + 2, cX(10.5, 3), top + 2, '#3a3550', 2)
        L.linea(cX(2.5, 3), top + 1, cX(10.5, 3), top + 1, '#3a3550', 2)
        L.linea(cX(3, 3), top + 1, cX(10, 3), top + 1, '#6a6488', 1)

    # brazos
    if izq is not None:
        pts['mano_izq'] = brazo(hombro_i, izq, mano_izq, -1)
    if der is not None:
        pts['mano_der'] = brazo(hombro_d, der, mano_der, 1)
    if martillo is not None and not atras:
        con_martillo(martillo)
    return pts


# ---------------------------------------------------------------- Clawd (solo en la escena de foreman, que es sobre agentes de IA)
CLAWD = ['....HHHH.....', '...HWHHHH....', '..BBBBBBBBB..', '..CCCCCCCCC..', '..CCeCCCeCC..',
         '..CCeCCCeCC..', 'AACCCCCCCCCAA', '..cCCCCCCCc..', '..C.C...C.C..', '..C.C...C.C..']
PAL_CLAWD = {'H': '#f2c14e', 'W': '#fff1b0', 'B': '#b8892a', 'C': '#d97757', 'e': '#d97757', 'c': '#7a3220', 'A': '#7a3220'}
C_PIEL, C_LUZ, C_SOMBRA, C_OSCURO = '#d97757', '#f0a385', '#b25d42', '#7a3220'

def clawd(L, x, suelo, *, K=4, h=0.0, sq=0.0, lean=0, paso=-1, cara='normal', mira=(0, 0), boca=None, rubor=False,
          der=None, izq=None, mano_der='puno', mano_izq='puno', martillo=None, estela=None, casco=(0, 0),
          sin_casco=False, sentado=False, sin_patas=False, audifonos=False, sombra=True, munones=0):
    """Dibuja a Clawd con los pies en (x, suelo) y devuelve sus puntos de referencia.

    h: altura del salto; sq: aplastado (+) o estirado (-), desde los pies; lean: inclina la cabeza en píxeles;
    paso: 0..3 ciclo de caminata; cara: normal|parpadeo|feliz|esfuerzo|cansado|dormido|sorpresa|decidido|estrellas|corazon;
    mira: (dx, dy) de las pupilas; boca: None|o|abierta|linea|sonrisa|ondulada;
    der / izq: mano (dx, dy) desde el hombro; mano_*: puno|abierta|guante|telefono;
    martillo: ángulo del brazo derecho con el martillo (ver pose_martillo); estela: ángulo anterior, dibuja la estela;
    casco: (dx, dy) extra del casco suelto; munones: los muñones sin brazo suben o bajan (px).
    """
    sy, sx = 1 - sq, 1 + sq * .6
    cw, ch = K * sx, K * sy
    bob = -1 if paso in (1, 3) else 0
    bottom = suelo - h + bob + (2 * K if sentado else 0)
    left = x - 6.5 * cw

    def cX(c, r):
        return left + c * cw + (lean if r <= 5 else 0)

    def cY(r):
        return bottom - (10 - r) * ch

    def celda(c, r, col, dy=0):
        a, b = round(cX(c, r)), round(cY(r) + dy)
        L.rect(a, b, round(cX(c + 1, r)) - a, round(cY(r + 1) + dy) - b, col)

    if sombra and not sentado:
        sw = 13 * K * .7 * (1 - min(h, 30) / 45)
        L.rect(x - sw / 2, suelo - 1, sw, 2, '#000000', .38)
        L.rect(x - sw / 2 + 3, suelo + 1, sw - 6, 1, '#000000', .2)

    hombro_d = (cX(11, 6) + cw / 2, cY(6) + ch / 2)
    hombro_i = (cX(1, 6) + cw / 2, cY(6) + ch / 2)
    pts = {'hombro_d': hombro_d, 'hombro_i': hombro_i, 'cabeza': (x + lean, cY(3)), 'cara': (cX(6.5, 5), cY(5))}

    def mano(px_, py_, tipo, lado=1):
        if tipo == 'abierta':
            L.rect(px_ - 3, py_ - 2, 6, 4, C_PIEL)
            L.rect(px_ - 3, py_ - 4, 2, 2, C_PIEL)
            L.rect(px_ + 1, py_ - 4, 2, 2, C_PIEL)
            L.rect(px_ + 2, py_ - 1, 1, 3, C_SOMBRA)
        elif tipo == 'guante':
            L.rect(px_ - 4, py_ - 4, 9, 8, '#5a0c12')
            L.rect(px_ - 4, py_ - 4, 8, 7, '#d0202c')
            L.rect(px_ - 3, py_ - 4, 4, 1, '#ff8a8a')
            L.rect(px_ - 4, py_ - 3, 1, 3, '#ff5a64')
            L.rect(px_ + lado * 2, py_ - 1, 2, 2, '#8a1018')
            L.rect(px_ - 4, py_ + 3, 8, 2, BLANCO)
        elif tipo == 'telefono':
            L.rect(px_ - 3, py_ - 9, 7, 12, INK)
            L.rect(px_ - 2, py_ - 8, 5, 8, '#1a3a58')
            L.rect(px_ - 2, py_ - 8, 5, 1, '#6fd3ff')
            L.rect(px_ - 1, py_ - 6, 3, 3, '#6fd3ff', .7)
            L.brillo(px_ + .5, py_ - 4, 7, '#6fd3ff', .3)
            L.rect(px_ - 3, py_ - 1, 3, 3, C_PIEL)
        else:
            L.rect(px_ - 2, py_ - 3, 5, 5, C_PIEL)
            L.rect(px_ - 2, py_ - 3, 5, 1, C_LUZ)
            L.rect(px_ + 2, py_ - 2, 1, 4, C_SOMBRA)

    def brazo(hombro, d, tipo, lado):
        ax, ay = hombro
        px_, py_ = ax + d[0], ay + d[1]
        L.linea(ax, ay, px_, py_, C_PIEL, 4)
        L.linea(ax + 1, ay + 2, px_ + 1, py_ + 2, C_SOMBRA, 1)
        mano(px_, py_, tipo, lado)
        return px_, py_

    def con_martillo(b):
        ax, ay = hombro_d
        mx, my = ax + math.cos(b) * _LA * K, ay + math.sin(b) * _LA * K
        hx_, hy_ = cabeza_martillo(ax, ay, b, K)
        L.linea(ax, ay, mx, my, C_PIEL, 4)
        L.linea(ax + 1, ay + 2, mx + 1, my + 2, C_SOMBRA, 1)
        L.linea(mx, my, hx_, hy_, '#6a3e1e', 2)
        L.linea(mx, my, lerp(mx, hx_, .8), lerp(my, hy_, .8), '#b07a44', 1)
        # cabeza de acero, perpendicular al mango
        ang = b + _MU
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        for s in range(-5, 6):
            for t_ in range(-2, 3):
                col = '#5a6072' if abs(s) == 5 or t_ == 2 else '#e8ecf5' if t_ == -2 else '#9aa3b5'
                L.px(hx_ + vx * s + ux * t_, hy_ + vy * s + uy * t_, col)
        mano(mx, my, 'puno')
        pts['martillo'] = (hx_, hy_)

    # la estela del martillazo, detrás de todo
    if martillo is not None and estela is not None and abs(martillo - estela) > .35:
        prev = cabeza_martillo(*hombro_d, estela, K)
        for i in range(1, 7):
            cur = cabeza_martillo(*hombro_d, lerp(estela, martillo, i / 7), K)
            L.linea(prev[0], prev[1], cur[0], cur[1], '#fff6dc', 3, .12 + .3 * i / 7)
            prev = cur
    atras = martillo is not None and martillo < -1.75
    if atras:
        con_martillo(martillo)

    # cuerpo
    for r in range(3, 10):
        if (sentado or sin_patas) and r >= 8:
            continue
        for c, chr_ in enumerate(CLAWD[r]):
            if chr_ == '.':
                continue
            if chr_ == 'A':
                if (c > 6 and (der is not None or martillo is not None)) or (c < 6 and izq is not None):
                    continue
                dy = munones + ((((c < 6) == (paso < 2)) * 2 - 1) if paso >= 0 else 0)
                celda(c, r, PAL_CLAWD['A'], dy)
                continue
            if r == 9 and paso >= 0 and ((paso == 0 and c in (2, 8)) or (paso == 2 and c in (4, 10))):
                continue
            if r == 9 and h > 0 and c in (4, 8):
                continue
            celda(c, r, PAL_CLAWD[chr_])
    # volumen: luz arriba y a la izquierda, sombra a la derecha y abajo
    L.rect(cX(2, 3) + 1, cY(3), cX(11, 3) - cX(2, 3) - 2, 1, C_LUZ)
    L.rect(cX(2, 3), cY(3) + 1, 1, ch * 2, C_LUZ)
    for r in range(3, 8):
        L.rect(cX(11, r) - 1, cY(r), 1, ch, C_SOMBRA)
    L.rect(cX(3, 7), cY(8) - 1, cX(10, 7) - cX(3, 7), 1, C_SOMBRA)

    # cara
    lx, ly = mira
    for i, c in enumerate((4, 8)):
        m = cara in MIRABLES
        ex, ey = round(cX(c, 4) + (lx if m else 0)), round(cY(4) + (ly if m else 0))
        ew, eh = max(3, round(cw)), round(2 * ch)
        if cara == 'normal':
            L.rect(ex, ey, ew, eh, INK)
            L.rect(ex + 1, ey + 1, 1, 2, '#ffffff', .85)
        elif cara == 'parpadeo':
            L.rect(ex, ey + eh // 2, ew, 2, INK)
        elif cara == 'feliz':
            L.rect(ex - 1, ey + 3, 2, 3, INK)
            L.rect(ex, ey + 1, ew, 2, INK)
            L.rect(ex + ew - 1, ey + 3, 2, 3, INK)
        elif cara == 'esfuerzo':
            for j, d in enumerate((0, 2, 0) if i == 0 else (2, 0, 2)):
                L.rect(ex + d, ey + 1 + j * 2, 2, 2, INK)
        elif cara == 'cansado':
            L.rect(ex, ey + 4, ew, eh - 4, INK)
            L.rect(ex - 1, ey + 3, ew + 2, 1, C_SOMBRA)
        elif cara == 'dormido':
            L.rect(ex - 1, ey + 4, 2, 2, INK)
            L.rect(ex, ey + 5, ew, 2, INK)
            L.rect(ex + ew - 1, ey + 4, 2, 2, INK)
        elif cara == 'sorpresa':
            L.rect(ex - 1, ey - 1, ew + 2, eh + 2, INK)
            L.rect(ex, ey, 2, 2, '#ffffff')
        elif cara == 'decidido':
            L.rect(ex, ey + 2, ew, eh - 2, INK)
            L.rect(ex + 1, ey + 3, 1, 2, '#ffffff', .85)
            for j in range(ew + 2):
                L.px(ex - 1 + j, ey - 1 + (j if i == 0 else ew + 1 - j) * .5, C_OSCURO)
        elif cara == 'estrellas':
            L.rect(ex - 1, ey + 3, ew + 2, 2, '#ffd65a')
            L.rect(ex + 1, ey + 1, 2, eh - 2, '#ffd65a')
            L.rect(ex + 1, ey + 3, 2, 2, '#ffffff')
            L.brillo(ex + 2, ey + 4, 5, '#ffd65a', .35)
        elif cara == 'corazon':
            L.rect(ex - 1, ey + 1, 2, 3, '#e0323c')
            L.rect(ex + 2, ey + 1, 2, 3, '#e0323c')
            L.rect(ex - 1, ey + 2, 5, 2, '#e0323c')
            L.rect(ex, ey + 4, 3, 1, '#e0323c')
            L.rect(ex + 1, ey + 5, 1, 1, '#e0323c')
            L.px(ex - 1, ey + 1, '#ff9aa0')
    if rubor or cara in ('feliz', 'dormido', 'corazon', 'estrellas'):
        for c in (3, 9):
            L.rect(cX(c, 6), cY(6) + 1, cw, 2, C_LUZ)
    bx, by = cX(6, 6) + cw / 2 + (lx if cara in MIRABLES else 0) * .5, cY(6) + 1
    if boca is None and cara == 'esfuerzo':
        boca = 'linea'
    if boca is None and cara == 'cansado':
        boca = 'ondulada'
    if boca == 'o':
        L.rect(bx - 1, by, 3, 3, INK)
        L.px(bx, by + 1, '#7a1218')
    elif boca == 'abierta':
        L.rect(bx - 2, by, 5, 3, INK)
        L.rect(bx - 1, by + 2, 3, 1, '#e0323c')
    elif boca == 'linea':
        L.rect(bx - 4, by + 1, cw * 2, 1, INK)
    elif boca == 'sonrisa':
        L.rect(bx - 2, by, 1, 1, INK)
        L.rect(bx - 1, by + 1, 3, 1, INK)
        L.rect(bx + 2, by, 1, 1, INK)
    elif boca == 'ondulada':
        for j in range(5):
            L.px(bx - 2 + j, by + 1 + (j % 2), INK)

    # casco suelto
    if not sin_casco:
        hx0, hy0 = round(x - 6.5 * K + lean + casco[0]), round(cY(3) - 3 * K + casco[1])
        for r in range(3):
            for c, chr_ in enumerate(CLAWD[r]):
                if chr_ != '.':
                    L.rect(hx0 + c * K, hy0 + r * K, K, K, PAL_CLAWD[chr_])
        L.rect(hx0 + 3 * K, hy0 + 2 * K, 5 * K, 1, '#fff1b0', .55)
        L.rect(hx0 + 2 * K, hy0 + 3 * K - 1, 9 * K, 1, '#7a5a1a')
        L.rect(hx0 + 4 * K + 1, hy0 + 1, 2, K - 1, '#ffffff', .6)
        pts['casco'] = (hx0 + 6 * K, hy0)
    if audifonos:
        top = round(cY(3) - 3 * K + casco[1]) - 2
        for c in (1, 11):
            cx_ = cX(c, 4)
            L.rect(cx_ - 1, cY(3) + 2, cw + 2, ch * 2.6, '#1d1a28')
            L.rect(cx_, cY(3) + 3, cw, ch * 2.6 - 2, '#ff3b44')
            L.rect(cx_, cY(3) + 3, 1, ch * 2.6 - 2, '#ff8a8a')
        L.linea(cX(1.5, 3), cY(3) + 2, cX(2.5, 3), top + 2, '#3a3550', 2)
        L.linea(cX(11.5, 3), cY(3) + 2, cX(10.5, 3), top + 2, '#3a3550', 2)
        L.linea(cX(2.5, 3), top + 1, cX(10.5, 3), top + 1, '#3a3550', 2)
        L.linea(cX(3, 3), top + 1, cX(10, 3), top + 1, '#6a6488', 1)

    # brazos
    if izq is not None:
        pts['mano_izq'] = brazo(hombro_i, izq, mano_izq, -1)
    if der is not None:
        pts['mano_der'] = brazo(hombro_d, der, mano_der, 1)
    if martillo is not None and not atras:
        con_martillo(martillo)
    return pts




def ciclo_paso(dist, zancada=5):
    return int(dist / zancada) % 4


# ---------------------------------------------------------------- efectos
def chispas(L, cx, cy, edad, semilla, color='#ffd65a', n=14, dur=.55):
    """Destello, onda y chispas con estela de un golpe."""
    if edad < 0 or edad >= dur:
        return
    if edad < .1:
        k = 1 - edad / .1
        L.brillo(cx, cy, 22, '#fff1c0', 1.1 * k)
        L.rect(cx - 6, cy, 13, 1, '#ffffff')
        L.rect(cx, cy - 6, 1, 13, '#ffffff')
        L.rect(cx - 2, cy - 2, 5, 5, '#ffffff', k)
    if edad < .25:
        r = 4 + edad * 70
        for i in range(28):
            a = i / 28 * TAU
            L.px(cx + math.cos(a) * r, cy + math.sin(a) * r * .55, '#fff1c0', .7 * (1 - edad / .25))
    R = Azar(semilla)
    for _ in range(n):
        a = -math.pi / 2 + (R() - .5) * 2.6
        v, vida = 60 + R() * 90, .22 + R() * .3
        if edad > vida:
            continue
        k = edad / vida
        for j in range(3):
            e = max(0, edad - j * .012)
            px_, py_ = cx + math.cos(a) * v * e, cy + math.sin(a) * v * e + 300 * e * e
            if py_ > cy + 3:
                break
            c = '#ffffff' if k < .3 else color if k < .65 else '#ff8a2a'
            L.px(px_, py_, c, 1 - j * .35)
        L.brillo(cx + math.cos(a) * v * edad, cy + math.sin(a) * v * edad + 300 * edad * edad, 3, color, .45 * (1 - k))


def polvo(L, x, y, edad, semilla, n=6, col='#9a92a8', dur=.6, fuerza=1.0):
    """Nubecitas translúcidas que se abren y suben al pisar o al caer."""
    if edad < 0 or edad >= dur:
        return
    R = Azar(semilla)
    for _ in range(n):
        vx, vy, r0 = (R() - .5) * 60 * fuerza, -8 - R() * 16, 1.5 + R() * 1.5
        k = edad / dur
        L.disco(x + vx * edad, y + vy * edad, r0 + k * 4, col, .5 * (1 - k))


def gota(L, x, y, edad, vx=20, col='#8fd3ff'):
    if 0 <= edad < .7:
        px_, py_ = x + vx * edad, y - 40 * edad + 150 * edad * edad
        L.rect(px_, py_, 2, 3, col, 1 - edad / .7)
        L.px(px_, py_, '#ffffff', 1 - edad / .7)


def destello(L, x, y, r, col='#ffffff', a=1.0):
    """Brillo de cuatro puntas."""
    r = int(round(r))
    if r <= 0 or a <= 0:
        return
    L.rect(x - r, y, 2 * r + 1, 1, col, a)
    L.rect(x, y - r, 1, 2 * r + 1, col, a)
    if r > 2:
        L.rect(x - 1, y - 1, 3, 3, col, a)
    L.brillo(x + .5, y + .5, r * 2, col, .3 * a)


def nota(L, x, y, col, a=1.0, doble=False):
    L.rect(x, y, 3, 2, col, a)
    L.rect(x + 2, y - 6, 1, 7, col, a)
    if doble:
        L.rect(x + 6, y - 1, 3, 2, col, a)
        L.rect(x + 8, y - 7, 1, 7, col, a)
        L.rect(x + 2, y - 7, 7, 2, col, a)
    else:
        L.rect(x + 3, y - 6, 2, 1, col, a)
        L.rect(x + 4, y - 5, 1, 2, col, a)


def globo(L, x, y, texto, col=BLANCO, tinta=INK, esc=1, k=1.0, cola=6):
    """Globo de diálogo con borde; con k<1 aparece de golpe con un rebote."""
    if k <= 0:
        return
    s = rebota(k)
    w, h = ancho_texto(texto, esc) + 8 * esc, 5 * esc + 6
    cx, cy = x + w / 2, y + h
    ww, hh = w * s, h * s
    X, Y = cx - ww / 2, cy - hh
    L.rect(X - 1, Y, ww + 2, hh, INK)
    L.rect(X, Y - 1, ww, hh + 2, INK)
    L.rect(X, Y, ww, hh, col)
    L.rect(X + 1, Y + hh - 2, ww - 2, 1, mezcla(col, '#000000', .18))
    L.rect(x + cola, cy, 5, 2, INK)
    L.rect(x + cola + 1, cy, 3, 2, col)
    L.rect(x + cola - 1, cy + 2, 4, 2, INK)
    L.rect(x + cola, cy + 2, 2, 1, col)
    if s > .9:
        L.texto(texto, X + 4 * esc, Y + 3, tinta, esc)


def guardar_gif(cuadros, ruta, fps=20, colores=200, extra=None):
    """GIF en bucle con una paleta común: los colores no saltan entre cuadros. `extra`: imágenes (los sprites
    anime) cuyos colores se reservan aparte en la paleta, para que no se pierdan detalles chicos como los ojos."""
    n = len(cuadros)
    sel = cuadros[::max(1, n // 24)][:24]
    w, h = sel[0].size
    muestra = Image.new('RGB', (w, h * len(sel)))
    for i, c in enumerate(sel):
        muestra.paste(c, (0, i * h))
    reserva = 48 if extra else 0
    paleta = muestra.quantize(colors=colores - reserva, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    if extra:
        alto = sum(e.height for e in extra)
        tira = Image.new('RGB', (max(e.width for e in extra), alto), (0, 0, 0))
        y = 0
        for e in extra:
            tira.paste(e.convert('RGB'), (0, y), e.split()[-1] if e.mode == 'RGBA' else None)
            y += e.height
        p2 = tira.quantize(colors=reserva - 16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        # los colores vivos que ocupan poco (los ojos, por ejemplo) se pierden en el promedio: van aparte,
        # sin el tono dominante (el rojo de los guantes)
        hsv = np.asarray(tira.convert('HSV')).reshape(-1, 3).astype(int)
        rgb = np.asarray(tira).reshape(-1, 3)
        vivo = (hsv[:, 1] > 90) & (hsv[:, 2] > 90)
        dominante = np.bincount(hsv[vivo, 0] // 8, minlength=32).argmax() * 8 + 4
        dist = np.minimum(abs(hsv[:, 0] - dominante), 256 - abs(hsv[:, 0] - dominante))
        raros = rgb[vivo & (dist > 20)]
        if len(raros) >= 16:
            p3 = Image.fromarray(raros.reshape(1, -1, 3).astype(np.uint8), 'RGB').quantize(
                colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:48]
        else:
            p3 = [0] * 48
        pal = paleta.getpalette()[:3 * (colores - reserva)] + p2.getpalette()[:3 * (reserva - 16)] + p3
        paleta = Image.new('P', (1, 1))
        paleta.putpalette(pal + [0] * (768 - len(pal)))
    q = [c.quantize(palette=paleta, dither=Image.Dither.NONE) for c in cuadros]
    q[0].save(ruta, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, disposal=1)
