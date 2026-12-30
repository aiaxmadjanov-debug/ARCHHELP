"""Rasm solishtirish: skrinshotdan rasmni ajratish, barmoq izi (pHash) va ikki rasm bir xilligini tekshirish. Faqat numpy va Pillow."""
import io

import numpy as np
from PIL import Image

_N = 32
_D = 2 * np.cos(np.pi * np.arange(_N)[:, None] * (2 * np.arange(_N)[None] + 1) / (2 * _N))
_K = 64
CHET = [(0, 0, 0, 0)] + [(a, b, c, d) for a, b, c, d in (
    *[(k, k, k, k) for k in (.025, .05, .075, .1, .125, .15)], *[(0, k, 0, k) for k in (.05, .1, .15, .2)], *[(k, 0, k, 0) for k in (.05, .1, .15, .2)],
    *[(k, 0, 0, 0) for k in (.1, .2)], *[(0, k, 0, 0) for k in (.1, .2)], *[(0, 0, k, 0) for k in (.1, .2)], *[(0, 0, 0, k) for k in (.1, .2)])]


def och(data, n=700):
    im = Image.open(io.BytesIO(data))
    im.draft("RGB", (n * 2, n * 2))
    im = im.convert("RGB")
    im.thumbnail((n, n))
    return im


def phash(im):
    """imagehash.phash bilan bir xil natija (scipy'siz)."""
    a = np.asarray(im.convert("L").resize((_N, _N), Image.Resampling.LANCZOS), dtype=float)
    q = (_D @ a @ _D.T)[:8, :8]
    return int("".join("1" if x else "0" for x in (q > np.median(q)).ravel()), 2)


def _uzun(b):
    """True lar ketma-ketligining eng uzuni: (boshi, oxiri)."""
    eng, bosh = (0, 0), None
    for i, x in enumerate([*b, False]):
        if x and bosh is None:
            bosh = i
        elif not x and bosh is not None:
            if i - bosh > eng[1] - eng[0]:
                eng = (bosh, i)
            bosh = None
    return eng


def ajrat(im):
    """Skrinshot yoki ramka ichidagi rasm. Ajratib bo'lmasa None."""
    a = np.asarray(im, dtype=np.int16)
    h, w = a.shape[:2]
    chet = np.concatenate([a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3), a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3)])
    fon = np.median(chet, axis=0)
    if (np.abs(chet - fon).max(1) < 14).mean() < .45:                    # cheti bir xil rangda emas
        return None
    f = np.abs(a - fon).max(2) > 14
    q0, q1 = _uzun(f.mean(1) > .5)
    if q1 - q0 < h * .15:
        ys = np.flatnonzero(f.any(1))
        if not len(ys):
            return None
        q0, q1 = ys[0], ys[-1] + 1
    xs = np.flatnonzero(f[q0:q1].mean(0) > .08)
    if not len(xs):
        return None
    x0, x1 = xs[0], xs[-1] + 1
    if (x1 - x0) * (q1 - q0) > .97 * w * h or x1 - x0 < 60 or q1 - q0 < 60:
        return None
    return im.crop((int(x0), int(q0), int(x1), int(q1)))


def variantlar(im):
    """Qidiriladigan ko'rinishlar: rasmning o'zi va ichidan ajratilgani."""
    V = [im]
    x = ajrat(im)
    if x:
        V.append(x)
    return V


def kes(im, m):
    w, h = im.size
    return im.crop((int(w * m[0]), int(h * m[1]), int(w * (1 - m[2])), int(h * (1 - m[3]))))


def _v(im):
    a = np.asarray(im.resize((_K, _K), Image.Resampling.BILINEAR), dtype=np.float32).reshape(-1, 3)
    a = a - a.mean(0)
    return (a / (np.sqrt((a * a).sum()) + 1e-3)).ravel()


def oxshash(V, im):
    """V (foydalanuvchi rasmi ko'rinishlari) bilan im ning o'xshashligi, 0..1. Rasm ozroq kesilgan bo'lsa ham topadi."""
    im = im.copy()
    im.thumbnail((320, 320))
    A = np.stack([_v(x) for x in V])
    B = np.stack([_v(kes(im, m)) for m in CHET])
    return float((A @ B.T).max())
