"""El muro de Clawd: las contribuciones de las últimas semanas, ladrillo por ladrillo.

Cada día es un ladrillo (más claro cuanto más trabajo hubo). Los ladrillos caen columna por columna, Clawd clava
el de hoy y saluda. Si no hubo contribuciones ni hoy ni ayer, se queda dormido arriba del muro.
Lo corre .github/workflows/muro.yml una vez al día. Localmente: GH_TOKEN=$(gh auth token) python fuente/muro.py
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path
from pixel import Lienzo, clawd, golpe, chispas, globo, guardar_gif, sale
from escenas import cielo, estrellas, andamio, piso_viga, titulo

RAIZ = Path(__file__).resolve().parent.parent
USUARIO = os.environ.get('USUARIO', 'SinLeeke')
SEMANAS, FPS, D = 30, 20, 4.4
TONOS = {'FIRST_QUARTILE': '#7a3220', 'SECOND_QUARTILE': '#b25d42', 'THIRD_QUARTILE': '#d97757', 'FOURTH_QUARTILE': '#f2c14e'}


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


def escena(t, semanas, total, seguidos, dormido, hoy):
    L = Lienzo(207, 93)
    piso = 78
    cielo(L, piso)
    estrellas(L, t, D, 24, 40, semilla=8)
    andamio(L, [4, 104, 201], [16], 0, piso)
    piso_viga(L, piso)
    titulo(L, 'MURO DE CONTRIBUCIONES')
    L.texto(f'{total} EN EL AÑO · RACHA {seguidos} {"DÍA" if seguidos == 1 else "DÍAS"}', 4, 86, '#f2c14e')
    L.texto('AL ' + hoy, 203, 86, '#8a90a2', 1, 'der')
    # el muro: una columna por semana, domingo arriba como en GitHub; se apoya en la viga
    x0, top = 14, piso - 28
    n = len(semanas)
    fin_obra = 2.0  # en este tiempo terminan de caer los ladrillos de antes de hoy
    golpes = (fin_obra + .06, fin_obra + .66)  # cuando el martillo toca el muro
    desvanece = max(0, (t - (D - .35)) / .35)  # al final se vacía para que el bucle cierre
    for i, semana in enumerate(semanas):
        for dia in semana:
            j = dt.date.fromisoformat(dia['date']).isoweekday() % 7
            x, y = x0 + i * 6, top + j * 4
            L.rect(x, y, 5, 3, '#1c1928')
            L.rect(x, y, 5, 1, '#262234')
            tono = TONOS.get(dia['contributionLevel'])
            if not tono:
                continue
            es_hoy = dia is semanas[-1][-1]
            llega = golpes[0] - .2 if es_hoy else (i + j / 7) / n * fin_obra
            k = sale((t - llega) / (.2 if es_hoy else .25))
            if k <= 0:
                continue
            a = k * (1 - desvanece)
            L.rect(x, y - (1 - k) * 6, 5, 3, tono, a)
            L.rect(x, y - (1 - k) * 6, 5, 1, '#ffffff', .18 * a)
            if es_hoy and golpes[0] <= t < golpes[1] + .5:
                L.brillo(x + 2, y + 1, 6, '#ffd65a', .6 * (1 - (t - golpes[0]) / 1.1))
    # Clawd arriba del muro, sobre la columna de esta semana; el martillo cae en lo alto de esa columna
    suelo, cx = top - 1, x0 + (n - 1) * 6 + 2 - 20
    if dormido:
        clawd(L, cx + 8, suelo, sentado=True, ojos='cerrados')
        for k in range(3):
            u = (t / D * 2 + k / 3) % 1
            L.texto('Z', cx + 16 + k * 3 + u * 5, suelo - 18 - u * 12, '#c9d0ff', 1, a=1 - u)
    elif t < fin_obra:
        clawd(L, cx, suelo, martillo='idle', mira=1, ojos='normal' if int(t * 3) % 5 else 'parpadeo')
    elif t < fin_obra + 1.2:
        ph = ((t - fin_obra) / .6 + .5) % 1
        clawd(L, cx, suelo, martillo=golpe(ph), ojos='esfuerzo', mira=1)
        for g in golpes:
            chispas(L, cx + 20, suelo - 1, t - g, int(g * 10))
    else:
        clawd(L, cx, suelo, brazo=(13 + math.sin(t * 13) * 1.3, -1), ojos='feliz')
        if t < D - .3:
            globo(L, cx - 34, suelo - 30, '¡A SEGUIR!')
    return L


def main():
    total, semanas = contribuciones()
    semanas = semanas[-SEMANAS:]
    dias = [d for s in semanas for d in s]
    dormido = all(d['contributionCount'] == 0 for d in dias[-2:])
    hoy = dt.date.fromisoformat(dias[-1]['date']).strftime('%d-%m-%Y')
    seguidos = racha(dias)
    cuadros = [escena(i / FPS, semanas, total, seguidos, dormido, hoy).imagen(4) for i in range(round(D * FPS))]
    guardar_gif(cuadros, RAIZ / 'img' / 'muro.gif', FPS)
    print(f'muro: {total} contribuciones, racha {seguidos}, {"durmiendo" if dormido else "trabajando"}')


if __name__ == '__main__':
    main()
