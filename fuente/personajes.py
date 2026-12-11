"""Un personaje propio para cada proyecto, dibujado píxel por píxel.

Toro (UFC): torito peleador con guantes, aro en la nariz y protector bucal; resopla vapor entre combos.
Gato (Velo): el gato de Juan, un tuxedo, con audífonos rojos y cascabel; la cola y las orejas siguen el ritmo.
Pingüino (Teatro La Divine): pingüino de Humboldt, el de la costa de Antofagasta, con humita y binoculares de ópera.
Vizcacha (Rocas): la vizcacha de las rocas del Atacama, con chaleco de geóloga y la cola enrollada.
Pelícano (VoyBus): pelícano de la costanera con mochila; espera la micro y pide la parada desde el teléfono.

Todos reciben los pies en (x, suelo) y `t` para lo que se mueve solo (cola, orejas, respiración), y devuelven
puntos de referencia para que la escena enganche cosas (manos, cabeza, pico).
"""
import math
from pixel import lerp, clamp, suave, INK, BLANCO

TAU = math.tau


# ---------------------------------------------------------------- piezas comunes
def ojo(L, x, y, w, h, cara, mira=(0, 0), lado=0, blanco='#f7fbff', piel=None, ceja=None, pupila=INK):
    """Ojo con esclerótica y pupila que mira. lado: 0 izquierdo, 1 derecho (para cejas y gestos)."""
    x, y = round(x), round(y)
    pw, ph = max(2, round(w * .55)), max(2, round(h * .6))
    qx = x + (w - pw) // 2 + int(clamp(round(mira[0] / 2), -1, 1))
    qy = y + (h - ph) // 2 + 1 + int(clamp(round(mira[1] / 2), -2, 1))
    if cara in ('normal', 'decidido', 'cansado', 'esfuerzo_abierto'):
        L.rect(x, y, w, h, blanco)
        L.rect(qx, qy, pw, ph, pupila)
        L.px(qx, qy, '#ffffff', .9)
        if cara == 'decidido' and piel:
            for j in range(w + 2):
                yb = y - 1 + (j if lado == 0 else w + 1 - j) * .6
                L.rect(x - 1 + j, y - 1, 1, max(0, yb - y + 1), piel)
                L.px(x - 1 + j, yb, ceja or INK)
        if cara == 'cansado' and piel:
            L.rect(x, y, w, h // 2, piel)
            L.rect(x - 1, y + h // 2 - 1, w + 2, 1, ceja or INK)
    elif cara == 'parpadeo':
        L.rect(x, y + h // 2, w, 1 if h < 5 else 2, INK)
    elif cara in ('feliz',):
        L.rect(x, y + h // 2, 1, 2, INK)
        L.rect(x + 1, y + h // 2 - 1, w - 2, 1 if h < 5 else 2, INK)
        L.rect(x + w - 1, y + h // 2, 1, 2, INK)
    elif cara == 'dormido':
        L.rect(x, y + h // 2 - 1, 1, 2, INK)
        L.rect(x + 1, y + h // 2, w - 2, 1 if h < 5 else 2, INK)
        L.rect(x + w - 1, y + h // 2 - 1, 1, 2, INK)
    elif cara == 'esfuerzo':
        for j, d in enumerate((0, 2, 0) if lado == 0 else (2, 0, 2)):
            L.rect(x + d * w / 5, y + j * h / 3, 2, max(1, round(h / 3)), INK)
    elif cara == 'sorpresa':
        L.rect(x - 1, y - 1, w + 2, h + 2, blanco)
        L.rect(x + (w - 2) // 2 + int(clamp(mira[0], -1, 1)), y + (h - 2) // 2, 2, 2, pupila)
    elif cara == 'estrellas':
        L.rect(x - 1, y + h // 2 - 1, w + 2, 2, '#ffd65a')
        L.rect(x + w // 2 - 1, y, 2, h, '#ffd65a')
        L.rect(x + w // 2 - 1, y + h // 2 - 1, 2, 2, '#ffffff')
        L.brillo(x + w / 2, y + h / 2, 5, '#ffd65a', .35)
    elif cara == 'corazon':
        L.rect(x - 1, y, 2, 3, '#e0323c')
        L.rect(x + 2, y, 2, 3, '#e0323c')
        L.rect(x - 1, y + 1, 5, 2, '#e0323c')
        L.rect(x, y + 3, 3, 1, '#e0323c')
        L.rect(x + 1, y + 4, 1, 1, '#e0323c')
        L.px(x - 1, y, '#ff9aa0')


def boca_de(L, bx, by, boca, roja='#e0323c'):
    if boca == 'o':
        L.rect(bx - 1, by, 3, 3, INK)
        L.px(bx, by + 1, '#7a1218')
    elif boca == 'abierta':
        L.rect(bx - 2, by, 5, 3, INK)
        L.rect(bx - 1, by + 2, 3, 1, roja)
    elif boca == 'linea':
        L.rect(bx - 3, by + 1, 6, 1, INK)
    elif boca == 'sonrisa':
        L.rect(bx - 2, by, 1, 1, INK)
        L.rect(bx - 1, by + 1, 3, 1, INK)
        L.rect(bx + 2, by, 1, 1, INK)
    elif boca == 'ondulada':
        for j in range(5):
            L.px(bx - 2 + j, by + 1 + (j % 2), INK)


def sombra_pies(L, x, suelo, ancho, h=0):
    sw = ancho * (1 - min(h, 30) / 45)
    L.rect(x - sw / 2, suelo - 1, sw, 2, '#000000', .38)
    L.rect(x - sw / 2 + 3, suelo + 1, sw - 6, 1, '#000000', .2)


def guante(L, x, y, lado=1, grande=True):
    w = 10 if grande else 8
    L.rect(x - w / 2, y - 4, w + 1, 9, '#5a0c12')
    L.rect(x - w / 2, y - 4, w, 8, '#d0202c')
    L.rect(x - w / 2 + 1, y - 4, w / 2, 1, '#ff8a8a')
    L.rect(x - w / 2, y - 3, 1, 3, '#ff5a64')
    L.rect(x + lado * 2, y - 1, 2, 2, '#8a1018')
    L.rect(x - w / 2, y + 3, w, 2, BLANCO)
    L.rect(x - w / 2, y + 4, w, 1, '#c8c4d0')


# ---------------------------------------------------------------- Toro (UFC)
T_PIEL, T_LUZ, T_SOMBRA, T_OSC = '#8a4a2a', '#b8703e', '#5e301a', '#2e160c'
T_HOCICO, T_HOCICO_S = '#eab48e', '#c08462'
T_CUERNO, T_CUERNO_S = '#f6ead0', '#c8b48a'


def toro(L, x, suelo, t, *, h=0.0, sq=0.0, lean=0, der=(6, 2), izq=(10, 0), cara='decidido', mira=(2, 0),
         boca=None, protector=False, sudor=0.0, sombra=True):
    """Torito peleador de perfil tres cuartos, mirando a la derecha.

    der / izq: guantes (dx, dy) desde cada hombro; protector: muestra el protector bucal azul (al pegar).
    """
    y0 = suelo - h
    s_y = 1 - sq
    if sombra:
        sombra_pies(L, x, suelo, 34, h)
    # cola que se mece detrás, con el mechón al final
    cx0, cy0 = x - 11, y0 - 15 * s_y
    prev = (cx0, cy0)
    for j in range(1, 9):
        u = j / 8
        a = math.sin(t * 5.5 - u * 2.2) * .9 * u
        p = (cx0 - 4 * u - math.sin(a) * 6, cy0 + 9 * u + (1 - math.cos(a)) * 3)
        L.linea(prev[0], prev[1], p[0], p[1], T_SOMBRA, 2)
        prev = p
    L.rect(prev[0] - 2, prev[1] - 1, 4, 5, T_OSC)
    L.rect(prev[0] - 1, prev[1] + 3, 2, 2, T_OSC)
    # patas con pezuñas
    for lx in (x - 9, x + 4):
        L.rect(lx, y0 - 8, 6, 8, T_SOMBRA)
        L.rect(lx, y0 - 8, 2, 6, T_PIEL)
        L.rect(lx - 1, y0 - 2, 8, 2, T_OSC)
        L.rect(lx + 3, y0 - 2, 1, 2, '#000000')
    # short rojo de la esquina roja, con cinturón y franja
    sb = y0 - 7 * s_y
    st = sb - 10 * s_y
    L.rect(x - 13, st, 27, sb - st, '#d0202c')
    L.rect(x - 13, st, 27, 2, BLANCO)
    L.rect(x - 13, st + 2, 27, 1, '#c8c4d0')
    L.rect(x + 10, st + 3, 1, sb - st - 3, BLANCO)
    L.rect(x + 12, st + 2, 2, sb - st - 2, '#8a1018')
    L.rect(x - 1, sb - 3, 3, 3, '#5a0c12')
    L.rect(x - 9, st + 4, 4, 1, '#ff6774')
    # torso: hombros anchos, pecho más claro
    tt = st - 17 * s_y
    L.trapecio(tt, st, x - 17 + lean * .5, x + 17 + lean * .5, x - 12, x + 13, T_PIEL)
    L.trapecio(tt, tt + 2, x - 16 + lean * .5, x + 16 + lean * .5, x - 16 + lean * .5, x + 16 + lean * .5, T_LUZ)
    L.rect(x - 16 + lean * .5, tt + 1, 2, 9, T_LUZ)
    L.trapecio(tt + 1, st, x + 14 + lean * .5, x + 17 + lean * .5, x + 11, x + 13, T_SOMBRA)
    for k in (-1, 1):  # pectorales y abdominales
        L.rect(x + k * 6 - 4 + lean * .4, tt + 4, 8, 6, '#a05a32')
        L.rect(x + k * 6 - 4 + lean * .4, tt + 9, 8, 1, T_SOMBRA)
    for j in range(2):
        L.rect(x - 4 + lean * .3, tt + 12 + j * 2, 3, 1, T_SOMBRA)
        L.rect(x + 2 + lean * .3, tt + 12 + j * 2, 3, 1, T_SOMBRA)
    hd, hi = (x + 14 + lean * .5, tt + 4), (x - 13 + lean * .5, tt + 4)
    # brazo de atrás (izquierdo) primero
    gi = (hi[0] + izq[0], hi[1] + izq[1])
    L.linea(hi[0], hi[1], gi[0], gi[1], T_SOMBRA, 5)
    # cabeza
    hx_, hy_ = x + 4 + lean, tt - 9 * s_y
    for lado, sx in ((-1, hx_ - 10), (1, hx_ + 10)):  # cuernos
        bx_, by_ = sx, hy_ - 5
        pts = [(bx_, by_), (bx_ + lado * 4, by_ - 3), (bx_ + lado * 6, by_ - 8), (bx_ + lado * 5, by_ - 12)]
        for (a0, b0), (a1, b1), g in zip(pts, pts[1:], (3, 3, 2)):
            L.linea(a0, b0, a1, b1, T_CUERNO_S, g + 1)
            L.linea(a0, b0, a1, b1, T_CUERNO, g)
        L.px(pts[-1][0], pts[-1][1] - 1, '#ffffff')
    for lado in (-1, 1):  # orejas
        ox = hx_ + lado * 13 - (4 if lado > 0 else 0)
        L.rect(ox, hy_ - 1, 5, 3, T_SOMBRA)
        L.rect(ox + 1, hy_, 3, 1, '#d88a8a')
    L.rect(hx_ - 10, hy_ - 7, 21, 15, T_PIEL)
    L.rect(hx_ - 9, hy_ - 8, 19, 1, T_PIEL)
    L.rect(hx_ - 9, hy_ - 7, 18, 1, T_LUZ)
    L.rect(hx_ - 10, hy_ - 6, 1, 8, T_LUZ)
    L.rect(hx_ + 10, hy_ - 6, 1, 13, T_SOMBRA)
    for k in range(4):  # mechón de la frente
        L.rect(hx_ - 5 + k * 3, hy_ - 10 + (k % 2), 3, 4, T_OSC)
    # hocico, narices y aro
    mx_ = hx_ + 2 + round(mira[0] * .5)
    L.rect(mx_ - 7, hy_ + 2, 15, 8, T_HOCICO)
    L.rect(mx_ - 6, hy_ + 10, 13, 1, T_HOCICO)
    L.rect(mx_ - 7, hy_ + 2, 15, 1, '#ffd8b8')
    L.rect(mx_ + 7, hy_ + 3, 1, 7, T_HOCICO_S)
    for k in (-3, 3):
        L.rect(mx_ + k - 1, hy_ + 4, 2, 2, '#4a1e10')
    L.rect(mx_ - 2, hy_ + 6, 1, 2, '#ffd65a')
    L.rect(mx_ + 2, hy_ + 6, 1, 2, '#ffd65a')
    L.rect(mx_ - 1, hy_ + 8, 3, 1, '#ffd65a')
    L.px(mx_ - 1, hy_ + 8, '#fff1b0')
    if protector:
        L.rect(mx_ - 3, hy_ + 9, 7, 2, '#2a7dff')
        L.rect(mx_ - 3, hy_ + 9, 7, 1, '#8fc0ff')
    elif boca:
        boca_de(L, mx_, hy_ + 9 if boca != 'linea' else hy_ + 8, boca)
    # ojos con cejas de pelea
    for i, ex in enumerate((hx_ - 7, hx_ + 3)):
        ojo(L, ex + round(mira[0] * .3), hy_ - 4, 4, 5, cara, mira, i, piel=T_PIEL, ceja=T_OSC)
    if sudor > 0:
        L.rect(hx_ - 11, hy_ - 4, 2, 3, '#8fd3ff', sudor)
        L.px(hx_ - 11, hy_ - 4, '#ffffff', sudor)
    # brazo derecho y guantes
    gd = (hd[0] + der[0], hd[1] + der[1])
    guante(L, gi[0], gi[1], -1)
    L.linea(hd[0], hd[1], gd[0], gd[1], T_PIEL, 5)
    L.linea(hd[0], hd[1] + 2, gd[0], gd[1] + 2, T_SOMBRA, 1)
    guante(L, gd[0], gd[1], 1)
    return {'guante_d': gd, 'guante_i': gi, 'nariz': (mx_, hy_ + 5), 'cabeza': (hx_, hy_ - 10)}


def vapor(L, x, y, edad, dir_=1):
    """Dos chorros de vapor que salen de las narices y se deshacen."""
    if not 0 <= edad < .7:
        return
    k = edad / .7
    for j, dy in enumerate((0, 3)):
        for i in range(4):
            u = k - i * .08
            if u <= 0:
                continue
            L.disco(x + dir_ * (4 + u * 26), y + dy + u * 6 - u * u * 10, 1.5 + u * 4, '#e8e4f0', .55 * (1 - k))


# ---------------------------------------------------------------- Gata (Velo)
G_BLANCO, G_SOMBRA, G_ROSA = '#f6f3ee', '#c9c2d2', '#ff9aa8'
G_NEGRO, G_NEGRO_L, G_NEGRO_S, G_RIM, G_OJO = '#17151d', '#3a3648', '#0b0a0f', '#6a5a8a', '#d8e87a'


def gata(L, x, suelo, t, *, h=0.0, sq=0.0, lean=0, der=None, izq=None, cara='feliz', boca='sonrisa', pie=-1, oreja=0.0,
         cola=0.0, cascabel=0.0, sombra=True):
    """El gato de Juan, un tuxedo: negro con hocico, mentón, pechera y patitas blancas, una franja blanca entre los
    ojos, nariz rosada y ojos verde amarillento. Lleva los audífonos rojos de Velo y un cascabel.
    pie: 0 levanta el izquierdo, 1 el derecho; oreja: aleteo (0..1); cola: fase del vaivén; cascabel: ángulo."""
    N, NL, NS, BO, BS, RIM = G_NEGRO, G_NEGRO_L, G_NEGRO_S, G_BLANCO, G_SOMBRA, G_RIM
    s_y = 1 - sq
    s_x = 1 + sq * .5
    if sombra:
        sombra_pies(L, x, suelo, 30, h)
    suelo = suelo - h
    # cola negra en S, detrás, con borde de luz del escenario
    bx, by = x - 9, suelo - 8
    puntos = [(bx, by)]
    for j in range(1, 13):
        u = j / 12
        puntos.append((bx - 7 * math.sin(u * 2.2) - math.sin(cola * TAU - u * 2.6) * 5 * u,
                       by - 26 * u + math.cos(cola * TAU - u * 2) * 2 * u))
    for (a0, b0), (a1, b1) in zip(puntos, puntos[1:]):
        L.linea(a0, b0, a1, b1, RIM, 5)
    for j, ((a0, b0), (a1, b1)) in enumerate(zip(puntos, puntos[1:])):
        L.linea(a0, b0, a1, b1, N, 4 if j < 9 else 3)
    L.disco(puntos[-1][0], puntos[-1][1], 2, N)
    # patas de atrás: blancas, con almohadillas rosadas
    for i, lx in enumerate((x - 8, x + 3)):
        up = 3 if pie == i else 0
        L.rect(lx - 1, suelo - 7 - up, 8, 7, RIM)
        L.rect(lx, suelo - 6 - up, 6, 6, N)
        L.rect(lx, suelo - 4 - up, 6, 4, BO)
        L.rect(lx + 5, suelo - 4 - up, 1, 4, BS)
        L.rect(lx, suelo - 1 - up, 6, 1, BS)
        for k in range(2):
            L.px(lx + 1 + k * 2, suelo - 1 - up, G_ROSA)
    # cuerpo en pera, negro con pechera blanca
    top = suelo - 6 - 18 * s_y
    L.trapecio(top - 1, suelo - 4, x - 9 * s_x + lean * .4, x + 9 * s_x + lean * .4, x - 12 * s_x, x + 12 * s_x, RIM)
    L.trapecio(top, suelo - 5, x - 8 * s_x + lean * .4, x + 8 * s_x + lean * .4, x - 11 * s_x, x + 11 * s_x, N)
    L.trapecio(top + 1, suelo - 8, x - 7 * s_x + lean * .4, x - 4 * s_x + lean * .4, x - 10 * s_x, x - 7 * s_x, NL)
    L.trapecio(top, suelo - 5, x + 6 * s_x + lean * .4, x + 8 * s_x + lean * .4, x + 9 * s_x, x + 11 * s_x, NS)
    L.trapecio(top + 1, top + 9, x - 3 + lean * .4, x + 4 + lean * .4, x - 1 + lean * .3, x + 2 + lean * .3, BO)
    L.rect(x - 1 + lean * .3, top + 9, 3, 2, BO)
    hombro_d, hombro_i = (x + 8 * s_x + lean * .4, top + 4), (x - 8 * s_x + lean * .4, top + 4)
    # collar rojo con cascabel
    L.rect(x - 7 + lean * .5, top - 1, 15, 2, '#d0202c')
    cbx, cby = x + 1 + lean * .5 + math.sin(cascabel) * 2, top + 2 + abs(math.cos(cascabel)) * .5
    L.disco(cbx, cby + 1, 2.2, '#d4a72c')
    L.px(cbx - 1, cby, '#fff1b0')
    L.px(cbx, cby + 2, '#6a4a10')
    # cabeza
    hx_, hy_ = x + 1 + lean, top - 11 * s_y
    for lado in (-1, 1):  # orejas negras, grandes, con el interior rosado
        ox = hx_ + lado * 8
        flick = oreja * (lado > 0) * 3
        tip = (ox + lado * (3 + flick), hy_ - 17 + flick)
        L.trapecio(tip[1] - 1, hy_ - 5, tip[0] - 2, tip[0] + 2, ox - 6, ox + 6, RIM)
        L.trapecio(tip[1], hy_ - 6, tip[0] - 1, tip[0] + 1, ox - 5, ox + 5, N)
        L.trapecio(tip[1] + 3, hy_ - 6, tip[0] - .5, tip[0] + .5, ox - 3, ox + 3, G_ROSA)
        L.trapecio(tip[1] + 6, hy_ - 6, tip[0] - .5, tip[0] + .5, ox - 2, ox + 2, '#ffc4cc')
    L.elipse(hx_, hy_, 14, 11, RIM)
    L.elipse(hx_, hy_, 13, 10, N)
    L.elipse(hx_ - 5, hy_ - 5, 5, 3, NL, .8)
    # la franja blanca entre los ojos que baja al hocico, y el hocico y el mentón blancos
    L.rect(hx_ - 1, hy_ - 8, 2, 4, BO)
    L.trapecio(hy_ - 4, hy_ + 1, hx_ - 1, hx_ + 2, hx_ - 3, hx_ + 4, BO)
    L.elipse(hx_ + .5, hy_ + 4, 6, 4.5, BO)
    L.rect(hx_ - 5, hy_ + 6, 11, 2, BO)
    L.rect(hx_ - 5, hy_ + 7, 11, 1, BS)
    L.rect(hx_ - 12, hy_ + 1, 1, 4, NS)
    L.rect(hx_ + 12, hy_ - 2, 1, 6, NS)
    # audífonos rojos de Velo
    L.linea(hx_ - 12, hy_ - 2, hx_ - 9, hy_ - 12, '#3a3550', 2)
    L.linea(hx_ + 12, hy_ - 2, hx_ + 9, hy_ - 12, '#3a3550', 2)
    L.linea(hx_ - 9, hy_ - 13, hx_ + 9, hy_ - 13, '#3a3550', 2)
    L.linea(hx_ - 8, hy_ - 13, hx_ + 8, hy_ - 13, '#6a6488', 1)
    for lado in (-1, 1):
        cx_ = hx_ + lado * 13 - 3
        L.rect(cx_ - 1, hy_ - 5, 8, 11, '#1d1a28')
        L.rect(cx_, hy_ - 4, 6, 9, '#ff3b44')
        L.rect(cx_, hy_ - 4, 1, 9, '#ff8a8a')
        L.rect(cx_ + 2, hy_ - 2, 2, 5, '#b8102a')
    # ojos verde amarillento
    for i, ex in enumerate((hx_ - 8, hx_ + 4)):
        ojo(L, ex, hy_ - 4, 5, 5, cara, (1, 0), i, blanco=G_OJO, pupila='#141018', piel=N, ceja=NL)
    if cara in ('feliz', 'dormido', 'parpadeo'):
        for i, ex in enumerate((hx_ - 8, hx_ + 4)):
            y_ = hy_ - 2
            if cara == 'feliz':
                L.rect(ex, y_, 1, 2, G_OJO)
                L.rect(ex + 1, y_ - 1, 3, 1, G_OJO)
                L.rect(ex + 4, y_, 1, 2, G_OJO)
            elif cara == 'dormido':
                L.rect(ex, y_ - 1, 1, 2, G_OJO)
                L.rect(ex + 1, y_ + 1, 3, 1, G_OJO)
                L.rect(ex + 4, y_ - 1, 1, 2, G_OJO)
            else:
                L.rect(ex, y_, 5, 1, G_OJO)
    L.rect(hx_ - 1, hy_ + 1, 3, 2, G_ROSA)  # nariz rosada
    L.px(hx_, hy_ + 3, '#c86a78')
    if boca == 'sonrisa':  # boquita de gato
        L.px(hx_ - 2, hy_ + 4, '#6a5a6a')
        L.px(hx_ - 1, hy_ + 5, '#6a5a6a')
        L.px(hx_ + 1, hy_ + 5, '#6a5a6a')
        L.px(hx_ + 2, hy_ + 4, '#6a5a6a')
    else:
        boca_de(L, hx_ + .5, hy_ + 4, boca)
    for lado in (-1, 1):  # bigotes blancos
        for k in (-1, 1):
            L.linea(hx_ + lado * 5, hy_ + 3 + k, hx_ + lado * 13, hy_ + 2 + k * 2, '#e8e4f0', 1)
    if cara in ('feliz', 'dormido'):
        for ex in (hx_ - 7, hx_ + 5):
            L.rect(ex, hy_ + 3, 3, 1, G_ROSA, .6)

    # brazos negros con calcetines blancos
    pts = {'cabeza': (hx_, hy_ - 14)}
    for nombre, hom, d in (('mano_der', hombro_d, der or (5, 8)), ('mano_izq', hombro_i, izq or (-5, 8))):
        px_, py_ = hom[0] + d[0], hom[1] + d[1]
        L.linea(hom[0], hom[1], px_, py_, RIM, 6)
        L.linea(hom[0], hom[1], px_, py_, N, 4)
        L.disco(px_, py_, 3.6, RIM)
        L.disco(px_, py_, 3, BO)
        L.px(px_ - 1, py_ + 1, G_ROSA)
        L.px(px_ + 1, py_ + 1, G_ROSA)
        pts[nombre] = (px_, py_)
    return pts


# ---------------------------------------------------------------- Pingüino de Humboldt (Teatro)
P_NEGRO, P_NEGRO_L, P_BLANCO, P_ROSA, P_PICO = '#1d2230', '#3a4258', '#f4f2ee', '#ff8f9a', '#2a2a30'


def pinguino(L, x, base, t, *, cara='normal', mira=(2, -1), boca=None, aletas=None, binoculares=0.0, sq=0.0,
             vaiven=0.0):
    """Pingüino sentado; `base` es donde se apoya en el cojín. aletas: (izq, der) en ángulos, None = en reposo;
    binoculares: 0 guardados, 1 frente a los ojos; vaiven: se mece de lado (px)."""
    s_y = 1 - sq
    cx = x + vaiven
    top = base - 34 * s_y
    # cuerpo
    L.elipse(cx, base - 14 * s_y, 16, 22 * s_y, P_NEGRO)
    L.elipse(cx - 4, base - 20 * s_y, 6, 10 * s_y, P_NEGRO_L, .5)
    L.elipse(cx + 1, base - 9 * s_y, 11, 15 * s_y, P_BLANCO)
    # la franja negra en herradura del pecho, propia del Humboldt
    for j in range(19):
        a = math.pi * (.1 + .8 * j / 18)
        L.rect(cx + 1 + math.cos(a) * 10 - 1, base - 26 * s_y + math.sin(a) * 6, 2, 2, P_NEGRO)
    for px_, py_ in ((-3, 8), (3, 11), (-1, 14)):  # pintitas del pecho
        L.px(cx + px_, base - 22 * s_y + py_, P_NEGRO)
    # humita roja
    hy_ = top + 14
    L.trapecio(hy_ - 3, hy_ + 3, cx - 7, cx - 6, cx - 7, cx - 6, '#d0202c')
    L.rect(cx - 7, hy_ - 3, 5, 7, '#d0202c')
    L.rect(cx + 2, hy_ - 3, 5, 7, '#d0202c')
    L.rect(cx - 2, hy_ - 1, 4, 3, '#8a1018')
    L.rect(cx - 7, hy_ - 3, 5, 1, '#ff6774')
    # cabeza negra; la banda blanca baja desde la frente, rodea la cara y cierra bajo el pico
    hx_, hyc = cx + 1, top + 2
    L.elipse(hx_, hyc, 12, 10, P_NEGRO)
    L.elipse(hx_, hyc + 1, 10, 8.5, P_BLANCO)
    L.elipse(hx_, hyc + 0.5, 8, 7, P_NEGRO)
    L.rect(hx_ - 5, hyc - 10, 11, 5, P_NEGRO)  # la frente queda negra: la banda nace sobre cada ojo
    L.rect(hx_ - 12, hyc - 4, 4, 5, P_NEGRO)
    L.rect(hx_ + 9, hyc - 4, 4, 5, P_NEGRO)
    L.elipse(hx_ - 4, hyc - 6, 4, 2, P_NEGRO_L, .6)
    for ex in (hx_ - 4, hx_ + 4):  # piel rosada junto al pico
        L.rect(ex - 1, hyc + 3, 3, 2, P_ROSA)
    pts = {'cabeza': (hx_, hyc - 10)}
    if binoculares < .5:
        for i, ex in enumerate((hx_ - 6, hx_ + 2)):
            ojo(L, ex, hyc - 3, 4, 5, cara, mira, i, piel=P_NEGRO, ceja=P_NEGRO_L)
    # pico
    L.rect(hx_ - 2, hyc + 3, 5, 5, '#0c0c12')
    L.rect(hx_ - 1, hyc + 8, 3, 1, '#0c0c12')
    L.rect(hx_ - 2, hyc + 5, 5, 1, '#c8c0b0')
    L.px(hx_ - 2, hyc + 3, '#5a5a66')
    if boca in ('abierta', 'o'):
        L.rect(hx_ - 2, hyc + 6, 5, 2, '#e0323c')
    if cara in ('feliz', 'corazon', 'estrellas'):
        for ex in (hx_ - 10, hx_ + 7):
            L.rect(ex, hyc + 4, 3, 1, '#ff6774', .8)
    # aletas
    for i, lado in enumerate((-1, 1)):
        ang = (aletas[i] if aletas else None)
        sx_, sy_ = cx + lado * 14, top + 18
        if ang is None:
            L.trapecio(sy_, sy_ + 18, sx_ - 2, sx_ + 2, sx_ - 3 + lado * 2, sx_ + 3 + lado * 2, P_NEGRO)
            L.rect(sx_ - 2 + (lado > 0) * 3, sy_ + 2, 1, 14, P_NEGRO_L)
        else:
            ex_, ey_ = sx_ + math.cos(ang) * 15, sy_ + math.sin(ang) * 15
            L.linea(sx_, sy_, ex_, ey_, '#5a6480', 6)
            L.linea(sx_, sy_, ex_, ey_, P_NEGRO, 4)
            L.linea(sx_, sy_ - 1, lerp(sx_, ex_, .85), lerp(sy_, ey_, .85) - 1, P_NEGRO_L, 1)
            pts['aleta%d' % i] = (ex_, ey_)
    # binoculares de ópera dorados, con mango
    if binoculares > 0:
        by_ = lerp(top + 26, hyc + 1, suave(binoculares))
        bxc = lerp(cx + 10, hx_ + 1, suave(binoculares))
        L.linea(bxc + 6, by_ + 4, bxc + 9, by_ + 14, '#b8892a', 1)
        for k in (-4, 4):
            L.disco(bxc + k, by_ + 2, 3.5, '#d4a72c')
            L.disco(bxc + k, by_ + 2, 2, '#1a3a58')
            L.px(bxc + k - 1, by_ + 1, '#8fd3ff')
        L.rect(bxc - 1, by_ + 1, 2, 2, '#b8892a')
        L.brillo(bxc, by_ + 2, 8, '#ffd27a', .2 * binoculares)
    return pts


# ---------------------------------------------------------------- Vizcacha (Rocas)
V_PIEL, V_LUZ, V_SOMBRA, V_OSC, V_PANZA = '#b9ab9c', '#d9cdbf', '#8a7b6c', '#4a3f36', '#ece2d4'
V_CHALECO, V_CHALECO_S = '#1f9e8f', '#137266'


def vizcacha(L, x, suelo, t, *, h=0.0, sq=0.0, der=None, izq=None, mano_der='puno', mano_izq='puno',
             cara='normal', mira=(2, 0), boca=None, orejas=0.0, cola=0.0, golpe_pata=0.0, sombra=True):
    """Vizcacha erguida. orejas: 0 normales, 1 paradas de sorpresa, -1 gachas; cola: resorte de la cola;
    golpe_pata: 0..1, la pata de atrás golpea el suelo (lo hacen cuando avisan algo)."""
    y0 = suelo - h
    s_y = 1 - sq
    if sombra:
        sombra_pies(L, x, suelo, 34, h)
    # cola larga enrollada hacia arriba, con el mechón oscuro
    bx, by = x - 10, y0 - 8
    prev = (bx, by)
    for j in range(1, 15):
        u = j / 14
        a = u * 3.6 + cola * .6
        p = (bx - 6 - math.sin(a) * 9 * u - 4 * u, by - 3 - (1 - math.cos(a)) * 9 * u + cola * 3 * u)
        L.linea(prev[0], prev[1], p[0], p[1], V_SOMBRA, 3 if j < 11 else 4)
        if j >= 10:
            L.linea(prev[0], prev[1], p[0], p[1], V_OSC, 4)
        prev = p
    L.disco(prev[0], prev[1], 2.5, V_OSC)
    # patas grandes de atrás
    for i, lx in enumerate((x - 11, x + 3)):
        lev = golpe_pata * 4 if i == 1 else 0
        L.elipse(lx + 4, y0 - 5 - lev, 6, 5, V_PIEL)
        L.rect(lx - 1, y0 - 2 - lev, 12, 2, V_SOMBRA)
        L.rect(lx + 7, y0 - 2 - lev, 4, 1, V_OSC)
    # cuerpo y chaleco de geóloga
    top = y0 - 8 - 20 * s_y
    L.elipse(x, top + 13, 12, 14 * s_y, V_PIEL)
    L.elipse(x + 1, top + 15, 7, 10 * s_y, V_PANZA)
    L.trapecio(top + 2, top + 22, x - 12, x - 4, x - 12, x - 5, V_CHALECO)
    L.trapecio(top + 2, top + 22, x + 6, x + 12, x + 6, x + 12, V_CHALECO)
    L.rect(x - 11, top + 14, 5, 4, V_CHALECO_S)
    L.rect(x + 7, top + 14, 5, 4, V_CHALECO_S)
    L.rect(x - 11, top + 14, 5, 1, '#5ad8c4')
    L.rect(x + 7, top + 14, 5, 1, '#5ad8c4')
    L.rect(x - 12, top + 9, 8, 1, '#ffd65a')  # cinta reflectante
    L.rect(x + 5, top + 9, 8, 1, '#ffd65a')
    L.rect(x + 9, top + 3, 2, 3, '#e0323c')  # lápiz en el bolsillo
    hombro_d, hombro_i = (x + 10, top + 6), (x - 10, top + 6)
    # cabeza con la franja oscura del lomo
    hx_, hy_ = x + 2, top - 6 * s_y
    for lado in (-1, 1):  # orejas largas
        ox = hx_ + lado * 5
        alto = 10 + orejas * 5
        inc = lado * (3 - orejas * 2) + math.sin(t * 3 + lado) * .6
        L.trapecio(hy_ - 6 - alto, hy_ - 4, ox + inc - 2, ox + inc + 2, ox - 3, ox + 3, V_PIEL)
        L.trapecio(hy_ - 4 - alto, hy_ - 5, ox + inc - 1, ox + inc + 1, ox - 1.5, ox + 1.5, '#c99a94')
    L.elipse(hx_, hy_, 11, 9, V_PIEL)
    L.elipse(hx_ - 2, hy_ - 5, 6, 3, V_LUZ)
    L.rect(hx_ - 1, hy_ - 9, 3, 6, V_OSC)  # franja
    L.elipse(hx_ + 4, hy_ + 4, 6, 4, V_PANZA)  # hocico
    L.rect(hx_ + 7, hy_ + 2, 3, 2, '#5a3a3a')
    for k in (-1, 1):  # bigotes largos
        L.linea(hx_ + 8, hy_ + 3 + k, hx_ + 18, hy_ + 1 + k * 3, V_OSC, 1)
        L.linea(hx_ + 1, hy_ + 3 + k, hx_ - 8, hy_ + 2 + k * 3, V_OSC, 1)
    for i, ex in enumerate((hx_ - 6, hx_ + 2)):  # ojos grandes y oscuros
        ojo(L, ex, hy_ - 3, 4, 5, cara, mira, i, blanco='#2a201a' if cara == 'normal' else '#f4f0ea',
            pupila='#0c0a12' if cara != 'normal' else '#000000', piel=V_PIEL, ceja=V_OSC)
        if cara == 'normal':
            L.px(ex + 1 + clamp(mira[0], 0, 1), hy_ - 2, '#ffffff')
            L.px(ex + 2, hy_ + 1, '#8a7b6c')
    if boca:
        boca_de(L, hx_ + 5, hy_ + 5, boca)
    else:
        L.px(hx_ + 5, hy_ + 5, V_OSC)
        L.px(hx_ + 6, hy_ + 6, V_OSC)
    if cara in ('feliz', 'estrellas'):
        L.rect(hx_ - 9, hy_ + 2, 3, 1, '#ff8fa8', .8)
    pts = {'cabeza': (hx_, hy_ - 20)}

    def mano(hom, d, tipo, nombre):
        px_, py_ = hom[0] + d[0], hom[1] + d[1]
        L.linea(hom[0], hom[1], px_, py_, V_SOMBRA, 4)
        L.linea(hom[0], hom[1], px_, py_, V_PIEL, 3)
        if tipo == 'telefono':
            L.rect(px_ - 3, py_ - 9, 7, 12, INK)
            L.rect(px_ - 2, py_ - 8, 5, 8, '#1a3a58')
            L.rect(px_ - 2, py_ - 8, 5, 1, '#6fd3ff')
            L.rect(px_ - 1, py_ - 6, 3, 3, '#6fd3ff', .7)
            L.brillo(px_ + .5, py_ - 4, 7, '#6fd3ff', .3)
        L.disco(px_, py_, 2.5, V_LUZ)
        if tipo == 'abierta':
            for k in (-2, 0, 2):
                L.rect(px_ + k, py_ - 4, 1, 2, V_LUZ)
        pts[nombre] = (px_, py_)
    mano(hombro_i, izq or (-3, 9), mano_izq, 'mano_izq')
    mano(hombro_d, der or (3, 9), mano_der, 'mano_der')
    return pts


# ---------------------------------------------------------------- Pelícano (VoyBus)
PE_CUERPO, PE_CUERPO_S, PE_CUERPO_L = '#7d7f8f', '#555766', '#a3a5b5'
PE_CABEZA, PE_CORONA, PE_PICO, PE_PICO_S, PE_BOLSA = '#f4f1ea', '#f2d27a', '#f2a23a', '#b8761a', '#e07a5a'
PE_PATA = '#3a3d4a'


def pelicano(L, x, suelo, t, *, h=0.0, sq=0.0, paso=-1, ala=None, telefono=False, cara='normal', mira=(2, 0),
             bolsa=0.0, pico_abre=0.0, mochila=True, sombra=True):
    """Pelícano de pie. ala: (dx, dy) de la punta del ala derecha (None = plegada); bolsa: la bolsa del pico se
    infla (0..1); pico_abre: abre el pico (0..1)."""
    y0 = suelo - h
    s_y = 1 - sq
    bob = -1 if paso in (1, 3) else 0
    y0 += bob
    if sombra:
        sombra_pies(L, x, suelo, 30, h)
    # patas palmeadas
    for i, lx in enumerate((x - 6, x + 3)):
        lev = 3 if (paso == 0 and i == 0) or (paso == 2 and i == 1) else 0
        L.rect(lx + 1, y0 - 9 - lev, 2, 8, PE_PATA)
        L.rect(lx - 1, y0 - 2 - lev, 7, 2, PE_PATA)
        L.px(lx + 5, y0 - 1 - lev, '#22242e')
    # cuerpo ovalado e inclinado, cola corta
    cy = y0 - 21 * s_y
    L.trapecio(cy + 2, cy + 8, x - 18, x - 12, x - 20, x - 12, PE_CUERPO_S)
    L.elipse(x, cy, 14, 13 * s_y, PE_CUERPO)
    L.elipse(x - 3, cy - 5, 8, 5, PE_CUERPO_L, .7)
    for k in range(4):  # plumas del ala
        L.rect(x - 9 + k * 3, cy + 2 + k, 8, 1, PE_CUERPO_S)
    L.elipse(x + 5, cy + 3, 6, 9 * s_y, '#e8e4dc')  # pecho claro
    if mochila:
        L.rect(x - 17, cy - 8, 9, 13, '#2b6cb0')
        L.rect(x - 17, cy - 8, 9, 1, '#6aafff')
        L.rect(x - 16, cy - 2, 7, 4, '#1d4f8a')
        L.rect(x - 13, cy - 1, 2, 1, '#ffd65a')
        L.rect(x - 9, cy - 8, 2, 12, '#1d4f8a')  # tirante
    # cuello largo y cabeza blanca con corona amarilla
    nx, ny = x + 6, cy - 9
    hx_, hy_ = x + 8, cy - 25 * s_y
    L.linea(nx, ny, hx_ - 1, hy_ + 4, PE_CABEZA, 6)
    L.linea(nx - 2, ny, hx_ - 3, hy_ + 4, '#6a5a4a', 2)
    L.elipse(hx_, hy_, 7, 6, PE_CABEZA)
    L.rect(hx_ - 5, hy_ - 6, 9, 2, PE_CORONA)
    L.rect(hx_ - 3, hy_ - 7, 5, 1, PE_CORONA)
    ojo(L, hx_ + 1, hy_ - 3, 3, 4, cara, mira, 1, blanco='#fffbe8', piel=PE_CABEZA, ceja='#6a5a4a')
    if cara in ('feliz',):
        L.rect(hx_ - 2, hy_ + 1, 3, 1, '#ff8fa8', .8)
    # pico largo con bolsa
    abre = pico_abre * 4
    px0, py0 = hx_ + 5, hy_ - 1
    L.rect(px0, py0 - 1, 20, 3, PE_PICO)
    L.rect(px0, py0 - 1, 20, 1, '#ffd27a')
    L.rect(px0 + 19, py0 - 1, 2, 4, '#d0602a')
    L.px(px0 + 21, py0 + 2, '#d0602a')
    by_ = py0 + 2 + abre
    L.rect(px0, by_, 18, 1, PE_PICO_S)
    prof = 2 + bolsa * 6
    for k in range(17):
        u = k / 16
        d = math.sin(u * math.pi) ** .7 * prof
        L.rect(px0 + 1 + k, by_ + 1, 1, d, PE_BOLSA)
        L.px(px0 + 1 + k, by_ + d, '#a84a32')
    if abre > 1:
        L.rect(px0 + 1, py0 + 2, 16, abre - 1, '#5a1a1a')
    pts = {'cabeza': (hx_, hy_ - 8), 'pico': (px0 + 20, py0)}
    # ala derecha: plegada o levantada (saluda, sostiene el teléfono)
    sx_, sy_ = x + 2, cy - 4
    if ala is None:
        L.trapecio(cy - 4, cy + 7, x - 6, x + 6, x - 10, x + 2, PE_CUERPO_S)
        L.trapecio(cy - 4, cy + 5, x - 5, x + 5, x - 8, x + 1, PE_CUERPO)
    else:
        ex_, ey_ = sx_ + ala[0], sy_ + ala[1]
        L.linea(sx_, sy_, ex_, ey_, PE_CUERPO_S, 6)
        L.linea(sx_, sy_ - 1, ex_, ey_ - 1, PE_CUERPO, 4)
        for k in range(3):  # plumas de la punta
            L.linea(ex_, ey_, ex_ + 4 - k * 3, ey_ - 4 + k, '#3a3c48', 1)
        if telefono:
            L.rect(ex_ - 2, ey_ - 10, 7, 12, INK)
            L.rect(ex_ - 1, ey_ - 9, 5, 8, '#1a3a58')
            L.rect(ex_ - 1, ey_ - 9, 5, 1, '#6fd3ff')
            L.rect(ex_, ey_ - 7, 3, 3, '#6fd3ff', .7)
            L.brillo(ex_ + 1.5, ey_ - 5, 7, '#6fd3ff', .3)
        pts['ala'] = (ex_, ey_)
    return pts


def pelicano_ventana(L, x, y, t, saluda=True):
    """Medio pelícano asomado en la ventana de la micro (lienzo chico)."""
    L.elipse(x, y + 10, 7, 6, PE_CUERPO)
    L.linea(x + 1, y + 6, x + 2, y, PE_CABEZA, 3)
    L.elipse(x + 2, y - 1, 4, 3, PE_CABEZA)
    L.rect(x - 1, y - 4, 5, 1, PE_CORONA)
    L.px(x + 3, y - 2, INK)
    L.rect(x + 5, y - 1, 8, 2, PE_PICO)
    L.rect(x + 5, y + 1, 7, 2, PE_BOLSA)
    if saluda:
        a = -1.2 + .45 * math.sin(t * 14)
        L.linea(x - 4, y + 8, x - 4 + math.cos(a) * 7, y + 8 + math.sin(a) * 7, PE_CUERPO_S, 3)


# ---------------------------------------------------------------- Juan (caja de herramientas)
J_PIEL, J_PIEL_S, J_PIEL_L = '#e2ab7e', '#bf8459', '#f2c49c'
J_PELO, J_PELO_L, J_PELO_S = '#17141f', '#3d4566', '#0b0a10'
J_POLERA, J_POLERA_L, J_POLERA_S = '#243461', '#34498a', '#18223f'
J_JEANS, J_JEANS_S = '#2d3247', '#1d2132'
J_NEGRO, J_OJO, J_BARBA = '#121018', '#3b2418', '#2a2026'
J_TINTA = '#0c0a12'
_MAGENTA = (255.0, 0.0, 255.0)


def _capa(L, dibujar):
    """Dibuja en una capa aparte y la pega con un contorno oscuro de 1 px, como un sprite de anime."""
    import numpy as np
    from pixel import Lienzo
    C = Lienzo(L.w, L.h, '#ff00ff')
    pts = dibujar(C)
    m = np.all(C.c == _MAGENTA, axis=2) == False
    borde = np.zeros_like(m)
    borde[1:] |= m[:-1]
    borde[:-1] |= m[1:]
    borde[:, 1:] |= m[:, :-1]
    borde[:, :-1] |= m[:, 1:]
    borde &= ~m
    L.c[borde] = (12, 10, 18)
    L.c[m] = C.c[m]
    return pts


def _mano(L, x, y, tipo, lado=1):
    x, y = round(x), round(y)
    if tipo == 'pulgar':  # puño con el pulgar arriba, hacia adelante (se ve grande, viene hacia la cámara)
        L.rect(x - 3, y - 2, 7, 6, J_PIEL)
        L.rect(x - 3, y + 3, 7, 1, J_PIEL_S)
        for k in range(3):
            L.px(x - 2 + k * 2, y, J_PIEL_S)
        L.rect(x - 1 + lado, y - 6, 3, 5, J_PIEL)
        L.px(x - 1 + lado, y - 6, J_PIEL_L)
        L.rect(x + 1 + lado, y - 5, 1, 4, J_PIEL_S)
    elif tipo == 'puno':
        L.rect(x - 2, y - 2, 5, 5, J_PIEL)
        L.rect(x - 2, y + 2, 5, 1, J_PIEL_S)
    else:  # abierta
        L.rect(x - 2, y - 2, 5, 4, J_PIEL)
        for k in range(3):
            L.rect(x - 2 + k * 2, y - 4, 1, 2, J_PIEL)
        L.rect(x - 2, y + 1, 5, 1, J_PIEL_S)


def _brazo(L, hombro, mano, tipo, lado):
    hx_, hy_ = hombro
    mx, my = mano
    kx, ky = lerp(hx_, mx, .38), lerp(hy_, my, .38)
    L.linea(hx_, hy_, mx, my, J_PIEL, 3)
    L.linea(hx_, hy_, kx, ky, J_POLERA, 5)
    L.linea(hx_ + 1, hy_ - 1, kx + 1, ky - 1, J_POLERA_L, 1)
    _mano(L, mx, my, tipo, lado)


def _cabeza(L, x, hy, t, cara, boca, mira, pelo, sudor):
    """Cabeza grande de anime: pelo negro con volumen y flequillo disparejo hasta las cejas, cejas gruesas,
    ojos café con brillo, barbita en el mentón y audífonos con cable."""
    mx = int(clamp(round(mira[0] / 2), -1, 1))
    my = int(clamp(round(mira[1] / 2), -1, 1))
    # pelo de atrás (cae a los lados de la cara)
    L.elipse(x, hy - 3, 13, 11, J_PELO)
    L.rect(x - 13, hy - 3, 4, 9, J_PELO)
    L.rect(x + 10, hy - 3, 4, 9, J_PELO)
    # orejas con el audífono negro
    for lado in (-1, 1):
        L.rect(x + lado * 10 - (2 if lado < 0 else 0), hy + 1, 3, 5, J_PIEL)
        L.rect(x + lado * 10 - (1 if lado < 0 else -1), hy + 2, 2, 2, J_NEGRO)
    # cara
    L.rect(x - 9, hy - 4, 19, 12, J_PIEL)
    L.trapecio(hy + 8, hy + 13, x - 9, x + 10, x - 4, x + 5, J_PIEL)
    L.rect(x - 9, hy + 6, 2, 3, J_PIEL_S)
    L.rect(x + 8, hy + 6, 2, 3, J_PIEL_S)
    L.rect(x - 9, hy - 4, 19, 2, J_PIEL_S)  # sombra del flequillo
    # cejas gruesas
    cej = {'enojado': (1, -1), 'cansado': (-1, 1), 'feliz': (0, 0)}.get(cara, (0, 0))
    for lado, ex in ((-1, x - 7), (1, x + 3)):
        a, b = cej if lado < 0 else cej[::-1]
        L.rect(ex, hy - 1 + a, 2, 2, J_PELO)
        L.rect(ex + 2, hy - 1, 1, 2, J_PELO)
        L.rect(ex + 3, hy - 1 + b, 2, 2, J_PELO)
    # ojos
    for lado, ex in ((-1, x - 7), (1, x + 3)):
        ey = hy + 2
        if cara in ('feliz', 'risa'):  # ojos cerrados de felicidad: ^ ^
            L.px(ex, ey + 2, J_TINTA)
            L.rect(ex + 1, ey + 1, 3, 1, J_TINTA)
            L.px(ex + 4, ey + 2, J_TINTA)
        elif cara == 'parpadeo':
            L.rect(ex, ey + 2, 5, 1, J_TINTA)
        elif cara == 'espiral':  # mareado al salir del bolso
            L.rect(ex + 1, ey, 3, 1, J_TINTA)
            L.rect(ex + 3, ey + 1, 1, 2, J_TINTA)
            L.rect(ex + 1, ey + 3, 3, 1, J_TINTA)
            L.rect(ex + 1, ey + 1, 1, 2, J_TINTA)
            L.px(ex + 2, ey + 2, J_TINTA)
        else:
            L.rect(ex, ey, 5, 4, '#f7fbff')
            L.rect(ex + 1 + mx, ey + my, 3, 4, J_OJO)
            L.rect(ex + 1 + mx, ey + 2 + my, 3, 2, '#1a0f0a')
            L.px(ex + 1 + mx, ey + my, '#ffffff')
            L.rect(ex - 1, ey - 1, 6, 1, J_TINTA)  # pestañas de anime
            L.px(ex + (5 if lado > 0 else -1), ey, J_TINTA)
            if cara == 'cansado':
                L.rect(ex, ey, 5, 2, J_PIEL_S)
                L.rect(ex - 1, ey + 1, 6, 1, J_TINTA)
    # nariz, boca y barbita
    L.px(x + 1, hy + 6, J_PIEL_S)
    L.px(x, hy + 7, J_PIEL_S)
    if boca == 'abierta':
        L.rect(x - 2, hy + 9, 5, 3, '#5a1a20')
        L.rect(x - 1, hy + 11, 3, 1, '#e0606a')
        L.rect(x - 2, hy + 9, 5, 1, '#f7fbff')
    elif boca == 'sonrisa':
        L.px(x - 2, hy + 9, '#7a3a30')
        L.rect(x - 1, hy + 10, 3, 1, '#7a3a30')
        L.px(x + 2, hy + 9, '#7a3a30')
    elif boca == 'jadeo':
        L.rect(x - 1, hy + 9, 3, 2 + (int(t * 12) % 2), '#5a1a20')
    else:
        L.rect(x - 1, hy + 10, 3, 1, '#8a4a3a')
    L.rect(x - 2, hy + 12, 5, 1, J_BARBA)
    L.rect(x - 1, hy + 13, 3, 1, J_BARBA)
    L.px(x - 3, hy + 11, J_BARBA)
    L.px(x + 3, hy + 11, J_BARBA)
    if cara in ('feliz', 'risa'):
        L.rect(x - 8, hy + 6, 3, 1, '#f08a8a')
        L.rect(x + 6, hy + 6, 3, 1, '#f08a8a')
    # flequillo disparejo hasta las cejas y mechas arriba (más locas con `pelo`)
    L.elipse(x, hy - 6, 12, 7, J_PELO)
    dientes = (-10, -7, -4, -1, 2, 5, 8)
    largo = (4, 3, 5, 3, 4, 3, 4)
    for dx, lg in zip(dientes, largo):
        L.trapecio(hy - 4, hy - 4 + lg, x + dx, x + dx + 4, x + dx + 1.5, x + dx + 2.5, J_PELO)
    L.rect(x - 12, hy - 4, 3, 6, J_PELO)
    L.rect(x + 10, hy - 4, 3, 6, J_PELO)
    mechas = ((-7, -14, -3), (-2, -16, 0), (3, -15, 2), (8, -12, 3))
    for k, (dx, dy, inc) in enumerate(mechas):
        loco = pelo * (2 + k % 2 * 2) * math.sin(t * 25 + k * 2)
        L.trapecio(hy + dy - pelo * 3, hy - 7, x + dx + inc + loco - .5, x + dx + inc + loco + .5, x + dx - 3, x + dx + 3,
                   J_PELO)
    if pelo > .3:  # pelos parados después de meter la cabeza en el bolso
        for k, (dx, dy) in enumerate(((-11, -9), (12, -8), (-4, -18), (6, -17))):
            L.linea(x + dx * .7, hy - 6, x + dx, hy + dy - pelo * 2, J_PELO, 2)
    L.rect(x - 7, hy - 11, 4, 1, J_PELO_L)  # brillo del pelo
    L.rect(x - 8, hy - 10, 2, 1, J_PELO_L)
    L.rect(x + 2, hy - 12, 5, 1, J_PELO_L)
    L.px(x + 8, hy - 10, J_PELO_L)
    if sudor > 0:
        for k, (dx, dy) in enumerate(((13, -6), (-14, -2))):
            ph = (t * 3 + k * .5) % 1
            L.rect(x + dx, hy + dy + ph * 5, 2, 3, '#8fd3ff')
            L.px(x + dx, hy + dy + ph * 5, '#ffffff')


def juan(L, x, suelo, t, *, h=0.0, sq=0.0, lean=0, cara='normal', boca=None, mira=(0, 0), der=None, izq=None,
         mano_der='abierta', mano_izq='abierta', pelo=0.0, sudor=0.0, sombra=True):
    """Juan en chibi de anime, de frente: polera azul marino con la camiseta negra asomando en el cuello, el
    bolso cruzado, audífonos con cable y jeans. der/izq: dónde va cada mano respecto del hombro."""
    if sombra:
        sombra_pies(L, x, suelo, 24, h)
    s = suelo - h

    def dib(C):
        top = s - 31 + sq * 8
        hx_ = x + lean
        # piernas y zapatillas
        for lado in (-1, 1):
            lx = x + (1 if lado > 0 else -6)
            C.rect(lx, s - 15 + sq * 4, 5, 13 - sq * 4, J_JEANS)
            C.rect(lx + (4 if lado > 0 else 0), s - 15 + sq * 4, 1, 13 - sq * 4, J_JEANS_S)
            C.rect(lx - (1 if lado < 0 else 0), s - 3, 6, 3, '#e8e6f0')
            C.rect(lx - (1 if lado < 0 else 0), s - 3, 6, 1, '#3a3f58')
            C.rect(lx - (1 if lado < 0 else 0), s - 1, 6, 1, '#b0aec0')
        # torso: polera azul marino
        C.trapecio(top, s - 13, hx_ - 8, hx_ + 9, x - 7, x + 8, J_POLERA)
        C.trapecio(top + 1, s - 13, hx_ + 6, hx_ + 9, x + 5, x + 8, J_POLERA_S)
        C.trapecio(top + 1, s - 14, hx_ - 7, hx_ - 5, x - 6, x - 4, J_POLERA_L)
        C.rect(x - 7, s - 14, 15, 1, J_POLERA_S)
        C.rect(hx_ - 3, top, 7, 2, J_NEGRO)  # la camiseta negra de abajo
        C.rect(hx_ - 2, top - 2, 5, 3, J_PIEL_S)  # cuello
        # el bolso cruzado: correa del hombro izquierdo a la cadera derecha
        C.linea(hx_ + 7, top + 1, x - 6, s - 17, J_NEGRO, 2)
        C.linea(hx_ + 6, top + 2, x - 6, s - 16, '#3a3648', 1)
        C.rect(x - 11, s - 21, 8, 6, J_NEGRO)
        C.rect(x - 10, s - 20, 6, 1, '#4a4660')
        C.px(x - 5, s - 19, '#8c95a8')
        # cables de los audífonos
        hy = top - 13
        C.linea(hx_ - 9, hy + 5, hx_ - 3, top + 1, J_NEGRO)
        C.linea(hx_ + 10, hy + 5, hx_ + 4, top + 1, J_NEGRO)
        # brazos: el de atrás primero
        hd, hi = (hx_ + 8, top + 3), (hx_ - 8, top + 3)
        md = (hd[0] + (der or (3, 12))[0], hd[1] + (der or (3, 12))[1])
        mi = (hi[0] + (izq or (-3, 12))[0], hi[1] + (izq or (-3, 12))[1])
        _cabeza(C, hx_, hy, t, cara, boca, mira, pelo, sudor)
        _brazo(C, hi, mi, mano_izq, -1)
        _brazo(C, hd, md, mano_der, 1)
        return {'cabeza': (hx_, hy - 16), 'mano_der': md, 'mano_izq': mi}

    return _capa(L, dib)


def juan_cavando(L, x, suelo, t, *, manos=((-14, 8), (-14, 8)), patada=0.0, pelo=0.0):
    """Juan agachado de perfil (mira a la izquierda) con la cabeza metida en el bolso, el poto arriba y una pierna
    pataleando; `manos` son las dos manos respecto del hombro (la de atrás primero)."""
    sombra_pies(L, x - 4, suelo, 26)

    def dib(C):
        cx, cy = x, suelo - 15  # cadera
        sx, sy = x - 15, suelo - 21  # hombros
        # pierna de atrás pataleando
        fx, fy = x + 5 + patada * 7, suelo - patada * 9
        C.linea(cx + 1, cy, fx, fy - 3, J_JEANS_S, 5)
        C.rect(fx - 3, fy - 3, 6, 3, '#e8e6f0')
        C.rect(fx - 3, fy - 3, 6, 1, '#3a3f58')
        # mano de atrás
        m0 = (sx + manos[0][0], sy + manos[0][1])
        C.linea(sx, sy, m0[0], m0[1], J_PIEL_S, 3)
        C.linea(sx, sy, lerp(sx, m0[0], .38), lerp(sy, m0[1], .38), J_POLERA_S, 5)
        _mano(C, m0[0], m0[1], 'abierta')
        # pierna firme
        C.linea(cx - 2, cy, x - 3, suelo - 3, J_JEANS, 5)
        C.rect(x - 7, suelo - 3, 7, 3, '#e8e6f0')
        C.rect(x - 7, suelo - 3, 7, 1, '#3a3f58')
        C.rect(x - 7, suelo - 1, 7, 1, '#b0aec0')
        # poto y torso inclinado
        C.elipse(cx + 1, cy - 1, 6, 5, J_JEANS)
        C.rect(cx + 3, cy - 3, 2, 2, J_JEANS_S)
        C.linea(cx, cy - 3, sx, sy, J_POLERA, 11)
        C.linea(cx, cy - 8, sx, sy - 5, J_POLERA_L, 1)
        C.linea(cx + 1, cy + 1, sx + 2, sy + 4, J_POLERA_S, 2)
        # el bolso cruzado colgando
        C.linea(sx + 2, sy - 3, cx - 4, cy + 3, J_NEGRO, 2)
        C.rect(cx - 9, cy + 1, 7, 6, J_NEGRO)
        C.rect(cx - 8, cy + 2, 5, 1, '#4a4660')
        # nuca: pelo negro (el resto de la cabeza está dentro del bolso)
        C.elipse(sx - 9, sy + 3, 10, 9, J_PELO)
        C.rect(sx - 12, sy - 4, 6, 1, J_PELO_L)
        for k, (dx, dy) in enumerate(((-14, -8), (-8, -11), (-2, -9))):
            loco = (1 + pelo) * math.sin(t * 30 + k * 2)
            C.linea(sx - 9 + dx * .4, sy, sx - 9 + dx * .6 + loco, sy + dy - 2, J_PELO, 2)
        # mano de adelante
        m1 = (sx + manos[1][0], sy + manos[1][1])
        C.linea(sx, sy, m1[0], m1[1], J_PIEL, 3)
        C.linea(sx, sy, lerp(sx, m1[0], .38), lerp(sy, m1[1], .38), J_POLERA, 5)
        _mano(C, m1[0], m1[1], 'abierta')
        return {'mano_atras': m0, 'mano': m1}

    return _capa(L, dib)
