"""El muro de Atacamito: las contribuciones de las últimas 30 semanas, ladrillo por ladrillo.

Cada día es un ladrillo (más claro cuanto más trabajo hubo). El muro se levanta columna por columna, la grúa baja el
ladrillo de hoy, Atacamito lo clava y celebra. Si no hubo contribuciones ni hoy ni ayer, se queda dormido arriba del muro.
Lo corre .github/workflows/muro.yml una vez al día. Localmente: GH_TOKEN=$(gh auth token) python fuente/muro.py
o, sin token, desde un JSON guardado: python fuente/muro.py --datos muro.json
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path
from pixel import (Lienzo, atacamito, pose_martillo, chispas, polvo, globo, guardar_gif, ancho_texto, lerp, sale, suave,
                   resorte, mezcla)
from escenas import cielo, estrellas, luna, ciudad, grua, viga, placa, panel, iris, motas

RAIZ = Path(__file__).resolve().parent.parent
USUARIO = os.environ.get('USUARIO', 'SinLeeke')
SEMANAS, FPS, D = 30, 20, 6.0
W, H, PISO = 414, 192, 160
TONOS = {'FIRST_QUARTILE': '#7a3220', 'SECOND_QUARTILE': '#b25d42', 'THIRD_QUARTILE': '#d97757',
         'FOURTH_QUARTILE': '#f2c14e'}
MESES = ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']


def contribuciones():
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        sys.exit('Falta GH_TOKEN (en local: GH_TOKEN=$(gh auth token) python fuente/muro.py)')
    q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions '
         'weeks{contributionDays{date contributionCount contributionLevel}}}}}}')
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q, 'variables': {'u': USUARIO}}).encode(),
                                 {'Authorization': f'bearer {token}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        datos = json.load(r)
    if 'errors' in datos:
        sys.exit(f'GitHub respondió con errores: {datos["errors"]}')
    cal = datos['data']['user']['contributionsCollection']['contributionCalendar']
    return cal['totalContributions'], [w['contributionDays'] for w in cal['weeks']]


def racha(dias):
    """Días seguidos con contribuciones, contando desde hoy (o desde ayer si hoy aún no hay)."""
    cuentas = [d['contributionCount'] for d in dias]
    if cuentas and cuentas[-1] == 0:
        cuentas = cuentas[:-1]
    n = 0
    for c in reversed(cuentas):
        if c == 0:
            break
        n += 1
    return n


def ladrillo(L, x, y, tono, a=1.0, luz=0.0):
    L.rect(x, y, 11, 7, tono, a)
    L.rect(x, y, 11, 1, mezcla(tono, '#ffffff', .35), a)
    L.rect(x, y + 6, 11, 1, mezcla(tono, '#000000', .35), a)
    L.rect(x + 10, y + 1, 1, 5, mezcla(tono, '#000000', .2), a)
    L.px(x + 3, y + 3, mezcla(tono, '#000000', .15), a)
    L.px(x + 7, y + 2, mezcla(tono, '#ffffff', .15), a)
    if luz > 0:
        L.rect(x, y, 11, 7, '#ffffff', .6 * luz)
        L.brillo(x + 5.5, y + 3.5, 14, '#ffd65a', .8 * luz)


def altura_gancho(t):
    """El gancho baja con el ladrillo de hoy, lo deja sobre el muro y vuelve a subir."""
    if t < 1.0:
        return 40
    if t < 2.3:
        return lerp(40, 82, suave((t - 1.0) / 1.3))
    if t < 2.8:
        return 82
    return lerp(82, 40, suave((t - 2.8) / 1.0))


def escena(t, semanas, total, seguidos, dormido, hoy):
    L = Lienzo(W, H)
    cielo(L, PISO, ['#06050c', '#0d0a1a', '#181230', '#2a1b3f'])
    luna(L, 40, 30, 9)
    estrellas(L, t, D, 60, 100, 8)
    ciudad(L, PISO, 5, '#120f22', t, (12, 50), .3)
    n = len(semanas)
    x0, top = 22, PISO - 56
    L.rect(x0 - 2, top - 2, n * 12 + 3, 58, '#0e0b16')
    xu = x0 + (n - 1) * 12  # columna de esta semana
    yg = altura_gancho(t) if not dormido else 40
    gx = grua(L, 392, PISO, t, gx=xu + 5, gy=yg)
    viga(L, PISO, franja=False)
    placa(L, 'MURO DE CONTRIBUCIONES', '#f2c14e')
    info = f'{total} EN EL AÑO · RACHA {seguidos} {"DÍA" if seguidos == 1 else "DÍAS"}'
    panel(L, W - ancho_texto(info) - 12, 4, ancho_texto(info) + 8, 9, '#f2c14e')
    L.texto(info, W - 8, 6, '#f2c14e', 1, 'der')

    hoy_dia = semanas[-1][-1]
    j_hoy = dt.date.fromisoformat(hoy_dia['date']).isoweekday() % 7
    tono_hoy = TONOS.get(hoy_dia['contributionLevel']) or '#7a3220'
    golpes = (2.75, 3.45)
    obra = 2.0

    # etiquetas: días a la izquierda, meses abajo
    for j, d in enumerate('DLMMJVS'):
        if j % 2 == 1:
            L.texto(d, x0 - 8, top + j * 8 + 1, '#5a6072')
    mes_ant = None
    for i, semana in enumerate(semanas):
        m = dt.date.fromisoformat(semana[0]['date']).month
        if m != mes_ant and i < n - 2:
            L.texto(MESES[m - 1], x0 + i * 12, PISO + 11, '#5a6072')
            mes_ant = m

    # el muro se levanta de abajo hacia arriba, semana por semana
    for i, semana in enumerate(semanas):
        for dia in semana:
            j = dt.date.fromisoformat(dia['date']).isoweekday() % 7
            x, y = x0 + i * 12, top + j * 8
            L.rect(x, y, 11, 7, '#241f34')
            L.rect(x, y, 11, 1, '#2e2842')
            L.rect(x, y + 6, 11, 1, '#1a1626')
            tono = TONOS.get(dia['contributionLevel'])
            if not tono or (dia is hoy_dia and not dormido):
                continue
            k = sale((t - (i + (6 - j) / 7) / n * obra) / .22)
            if k > 0:
                ladrillo(L, x, y - (1 - k) * 14, tono, min(1, k * 1.5))

    xc, suelo = xu + 5 - 41, top
    if dormido:
        atacamito(L, xu - 14, suelo, sentado=True, cara='dormido', casco=(0, 4))
        for k in range(3):
            u = (t / D * 3 + k / 3) % 1
            L.texto('Z', xu - 4 + k * 4 + u * 8, suelo - 26 - u * 18, '#c9d0ff', 1 + (u > .5), a=1 - u)
        L.texto('A DORMIR, MAÑANA SEGUIMOS', W / 2, 26, '#8c95a8', 1, 'centro')
    else:
        # el ladrillo de hoy: cuelga del gancho, queda arriba de la columna, Atacamito lo clava y baja a su lugar
        if t < 2.8:
            ladrillo(L, gx - 5.5, yg + 10, tono_hoy)
        elif t < 3.9:
            ladrillo(L, xu, top - 8, tono_hoy, luz=max(0, 1 - (t - golpes[0]) / .5) if t > golpes[0] else 0)
        else:
            k = suave((t - 3.9) / .3)
            ladrillo(L, xu, lerp(top - 8, top + j_hoy * 8, k), tono_hoy, luz=max(0, 1 - (t - 3.9) / .8))
        hombro = (xc + 20, suelo - 14)
        th = math.atan2(top - 6 - hombro[1], xu + 5 - hombro[0])
        if t < 2.4:
            atacamito(L, xc, suelo, martillo=pose_martillo(0, th), cara='parpadeo' if .8 < t < .9 else 'normal',
                  mira=(2, -2) if t > 1.2 else (0, 0))
        elif t < 3.8:
            ph = (t - 2.4) / .7
            e = min([t - g for g in golpes if t >= g] or [9])
            atacamito(L, xc, suelo, martillo=pose_martillo(min(ph, 2), th), estela=pose_martillo(min(ph, 2) - .07, th),
                  cara='esfuerzo' if .3 < ph % 1 < .75 else 'decidido', mira=(2, 0), sq=resorte(e, .1, 26, 8),
                  casco=(0, -max(0, resorte(e, 3, 24, 7))))
            for i, g in enumerate(golpes):
                chispas(L, xu + 5, top - 6, t - g, 21 + i)
                if 0 <= t - g < .1:
                    L.off = (0, 1)
        else:
            u = (t - 4.2) / .5
            h = 18 * math.sin(math.pi * u) if 0 < u < 1 else 0
            sq = .2 if 4.1 < t < 4.2 else -.12 if 0 < u < 1 else resorte(t - 4.7, .18, 24, 8)
            w = math.sin(t * 14)
            atacamito(L, xc, suelo, h=h, sq=sq, martillo=pose_martillo(0, th), cara='feliz', boca='abierta',
                  izq=(-12 + w * 3, -18), mano_izq='abierta', casco=(0, -max(0, h * .2)))
            polvo(L, xc, suelo - 2, t - 4.7, 4, 8)
            globo(L, xc - 76, suelo - 74, '¡A SEGUIR!', esc=2, k=(t - 4.25) / .2, cola=70)
    motas(L, t, D, 16, 9, 30, PISO - 4)
    # pie: leyenda y fecha
    L.texto('MENOS', 8, H - 12, '#5a6072')
    for k, c in enumerate(['#241f34'] + list(TONOS.values())):
        L.rect(34 + k * 9, H - 13, 7, 6, c)
    L.texto('MÁS', 82, H - 12, '#5a6072')
    L.texto('AL ' + hoy, W - 8, H - 12, '#8a90a2', 1, 'der')
    L.vineta(.28)
    iris(L, t, D, xu, top, .4, .4)
    return L


def main():
    # Sin token se puede dibujar desde un JSON guardado: python fuente/muro.py --datos muro.json
    # ({"total": n, "semanas": [[{"date", "contributionCount", "contributionLevel"}, ...], ...], "racha": n opcional})
    guardado = None
    if '--datos' in sys.argv:
        guardado = json.loads(Path(sys.argv[sys.argv.index('--datos') + 1]).read_text())
        total, semanas = guardado['total'], guardado['semanas']
    else:
        total, semanas = contribuciones()
    semanas = semanas[-SEMANAS:]
    dias = [d for s in semanas for d in s]
    dormido = all(d['contributionCount'] == 0 for d in dias[-2:])
    hoy = dt.date.fromisoformat(dias[-1]['date']).strftime('%d-%m-%Y')
    seguidos = (guardado or {}).get('racha') or racha(dias)
    cuadros = [escena(i / FPS, semanas, total, seguidos, dormido, hoy).imagen(2) for i in range(round(D * FPS))]
    guardar_gif(cuadros, RAIZ / 'img' / 'muro-atacamito.gif', FPS)
    print(f'muro: {total} contribuciones, racha {seguidos}, {"durmiendo" if dormido else "trabajando"}')


if __name__ == '__main__':
    main()
