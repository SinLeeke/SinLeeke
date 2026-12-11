"""Poses dibujadas en estilo anime (generadas con Gemini sobre fondo verde) para pegar sobre las escenas pixel.

Cada hoja es una grilla de poses del mismo personaje sobre verde croma. Se recorta cada celda, se quita el verde
(con bordes suaves y sin halo verde) y se guarda con su ancla: el punto entre los pies, para pararla en el suelo.
"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image

CARPETA = Path(__file__).resolve().parent / 'sprites'


def quitar_verde(arr):
    """RGB uint8 -> RGBA float: transparente donde domina el verde, y le saca el tinte verde a los bordes."""
    a = arr.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    verde = g - np.maximum(r, b)
    alfa = np.clip(1 - (verde - 40) / 90, 0, 1)
    g2 = np.where(verde > 0, np.minimum(g, np.maximum(r, b) + 12), g)
    out = np.dstack([r, g2, b, alfa * 255])
    return out


@lru_cache(maxsize=None)
def poses(nombre, cols, filas):
    """Lista de (imagen RGBA, (ax, ay)) por pose, en orden de lectura; el ancla es relativa a la imagen recortada."""
    hoja = np.asarray(Image.open(CARPETA / nombre).convert('RGB'))
    H, W = hoja.shape[:2]
    rgba = quitar_verde(hoja)
    res = []
    for f in range(filas):
        for c in range(cols):
            y0, y1, x0, x1 = H * f // filas, H * (f + 1) // filas, W * c // cols, W * (c + 1) // cols
            celda = rgba[y0:y1, x0:x1]
            m = celda[..., 3] > 40
            ys, xs = np.nonzero(m)
            cy0, cy1, cx0, cx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rec = celda[cy0:cy1, cx0:cx1]
            mm = m[cy0:cy1, cx0:cx1]
            pie = mm[-max(4, (cy1 - cy0) // 14):]  # la franja de los pies
            px = np.nonzero(pie.any(axis=0))[0]
            ax = (px.min() + px.max()) / 2
            img = Image.fromarray(np.clip(rec, 0, 255).astype(np.uint8), 'RGBA')
            res.append((img, (ax, cy1 - cy0)))
    return res


@lru_cache(maxsize=None)
def pose_escalada(nombre, cols, filas, i, escala, espejo=False):
    img, (ax, ay) = poses(nombre, cols, filas)[i]
    w, h = max(1, round(img.width * escala)), max(1, round(img.height * escala))
    im = img.resize((w, h), Image.LANCZOS)
    if espejo:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax = img.width - ax
    return im, (ax * escala, ay * escala)


def pegar(cuadro, nombre, cols, filas, i, x, suelo, escala, *, espejo=False, alfa=1.0, sx=1.0, sy=1.0, rot=0.0):
    """Pega la pose i con su ancla en (x, suelo), en píxeles del cuadro final. sx/sy estiran (squash & stretch)."""
    im, (ax, ay) = pose_escalada(nombre, cols, filas, i, escala, espejo)
    if sx != 1 or sy != 1:
        im = im.resize((max(1, round(im.width * sx)), max(1, round(im.height * sy))), Image.LANCZOS)
        ax, ay = ax * sx, ay * sy
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=False, center=(ax, ay))
    if alfa < 1:
        a = np.asarray(im).copy()
        a[..., 3] = (a[..., 3] * alfa).astype(np.uint8)
        im = Image.fromarray(a, 'RGBA')
    cuadro.alpha_composite(im, (round(x - ax), round(suelo - ay)))
