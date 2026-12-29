"""Qal'a jangi, Qulflangan xona va Xazina ovi rasmlari."""
import io
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .chizma import RANG
from .rasm import QALIN, _F, toza

_P = Path(__file__).parent
_kesh = {}
_f = lambda n: ImageFont.truetype(str(_F / QALIN), n)
XONA = json.loads((_P / "xona" / "xona.json").read_text(encoding="utf-8"))


def _r(yol, n=None):
    k = (yol, n)
    if k not in _kesh:
        im = Image.open(_P / yol)
        im = im.convert("RGB" if yol.endswith("jpg") else "RGBA")
        if n:
            im.thumbnail((n, n), Image.LANCZOS)
        _kesh[k] = im
    return _kesh[k]


def _q(im, t, x, y):
    im.paste(t, (int(x - t.width / 2), int(y - t.height / 2)), t)


def _bayt(im):
    o = io.BytesIO()
    im.save(o, "JPEG", quality=85)
    return o.getvalue()


# ================================================================ QAL'A
QX = {"chap": (62, 235), "darvoza": (210, 345), "ong": (358, 235), "saroy": (210, 175)}


def qala(S, eff, nomlar):
    """S: [{qism: (jon, to'liq)}, ...] ikki tomon; eff: [(tomon, qism, belgi)]; nomlar: ikki jamoa nomi."""
    im = _r("qala/maydon.jpg").copy()
    d = ImageDraw.Draw(im)
    for k in (0, 1):
        x0 = 14 if k == 0 else 526
        for q in ("saroy", "chap", "ong", "darvoza"):
            a, b = S[k][q]
            h = 2 if a <= 0 else 1 if a < b * .6 else 0
            fayl = q if k == 0 or q in ("saroy", "darvoza") else {"chap": "ong", "ong": "chap"}[q]      # ko'k qal'a teskari qaragan
            s = _r(f"qala/{k}{fayl}{h}.png")
            im.paste(s, (x0, 150), s)
        d.rounded_rectangle([x0 + 60, 14, x0 + 360, 56], 21, fill=RANG[k], outline=(255, 255, 255), width=3)
        d.text((x0 + 210, 35), toza(nomlar[k], 18), font=_f(24), fill="white", anchor="mm")
        for i, (q, t) in enumerate((("chap", "CHAP"), ("darvoza", "DARVOZA"), ("ong", "O‘NG"), ("saroy", "SAROY"))):
            a, b = S[k][q]
            x = x0 + 4 + i * 104
            d.rounded_rectangle([x, 562, x + 98, 612], 9, fill=(24, 28, 40))
            d.text((x + 49, 575), t, font=_f(14), fill=(255, 214, 96) if q == "saroy" else (224, 228, 238), anchor="mm")
            d.rounded_rectangle([x + 7, 586, x + 91, 604], 6, fill=(64, 70, 88))
            z = max(a, 0) / b
            if z > 0:
                d.rounded_rectangle([x + 7, 586, x + 7 + max(84 * z, 8), 604], 6, fill=(84, 196, 96) if z > .6 else (244, 176, 52) if z > .3 else (230, 72, 72))
            d.text((x + 49, 595), str(max(round(a), 0)) if a > 0 else "—", font=_f(13), fill="white", anchor="mm")
    for k, q, b in eff:
        x, y = QX[q]
        _q(im, _r(f"qala/{b}.png", {"portlash": 84, "olov": 66}.get(b, 58)), (14 if k == 0 else 526) + x + {"qalqon": -30, "olov": 26, "tamir": 0, "xato": 40}.get(b, 0), y + {"qalqon": 34, "olov": -30, "xato": -46}.get(b, 0))
    return _bayt(im)


# ================================================================ QULFLANGAN XONA
SLOT = [(86, 500), (228, 530), (372, 500), (512, 530), (642, 500), (772, 536)]
RRANG = [("🔴", (226, 60, 66)), ("🔵", (56, 118, 236)), ("🟢", (46, 170, 86)), ("🟡", (246, 196, 40)), ("🟣", (146, 84, 222)), ("🟠", (244, 140, 40))]
SIY = (70, 52, 38)


def soat(d, x, y, r, h, m, c):
    d.ellipse([x - r - 9, y - r - 9, x + r + 9, y + r + 9], fill=c)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 253, 246))
    for i in range(12):
        a = i * math.pi / 6
        d.text((x + (r - 17) * math.sin(a), y - (r - 17) * math.cos(a)), str(i or 12), font=_f(17), fill=SIY, anchor="mm")
    for a, u, w in (((h % 12 + m / 60) * math.pi / 6, r * .48, 8), (m * math.pi / 30, r * .72, 5)):
        d.line([x, y, x + u * math.sin(a), y - u * math.cos(a)], fill=(40, 34, 30), width=w)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c)


def xona(k, buyum, tur, m, qulf, jami):
    """k - xona raqami, buyum - ko'rinadigan 6 buyum, tur/m - doskadagi jumboq."""
    im = _r(f"xona/{k}.jpg").copy()
    d = ImageDraw.Draw(im)
    matn = lambda x, y, t, n=30, c=SIY: d.text((x, y), t, font=_f(n), fill=c, anchor="mm")
    if tur == "rang":
        matn(400, 88, "KOD", 34)
        for i, r in enumerate(m):
            x = 400 + (i - (len(m) - 1) / 2) * 130
            d.ellipse([x - 48, 160, x + 48, 256], fill=RRANG[r][1], outline=SIY, width=5)
            matn(x, 300, "?", 44)
    elif tur == "sanash":
        r = random.Random(str(m))
        G = [(78 + 71 * a + r.uniform(-9, 9), 84 + 61 * b + r.uniform(-7, 7)) for a in range(10) for b in range(5)]
        r.shuffle(G)
        for s, n in m:
            for _ in range(n):
                x, y = G.pop()
                _q(im, _r(f"xona/s{s}.png", 50), x, y)
    elif tur == "tenglama":
        for i, (a, amal, b, j) in enumerate(m["Q"]):
            y = 88 + i * 72
            _q(im, _r(f"xona/s{a}.png", 54), 230, y)
            matn(305, y, amal, 40)
            _q(im, _r(f"xona/s{b}.png", 54), 380, y)
            matn(450, y, "=", 40)
            matn(535, y, str(j), 40, (200, 60, 50) if j == "?" else SIY)
        d.line([70, 296, 730, 296], fill=(190, 172, 138), width=3)
        matn(200, 328, "KOD:", 30)
        for i, s in enumerate(m["K"]):
            _q(im, _r(f"xona/s{s}.png", 48), 320 + i * 90, 328)
    elif tur == "soat":
        for i, (h, mi, r) in enumerate(m):
            soat(d, 160 + i * 240, 176, 88, h, mi, RRANG[r][1])
        matn(400, 322, "KOD: soat va daqiqa. 07:05 bo‘lsa, 0705", 24)
    elif tur == "mantiq":
        for i in range(3):
            x = 400 + (i - 1) * 150
            d.rounded_rectangle([x - 58, 120, x + 58, 260], 14, fill=(255, 253, 246), outline=SIY, width=5)
            matn(x, 190, "?", 80, (200, 60, 50))
        matn(400, 316, "Ishoralarni yig‘ib, kodni toping", 26)
    elif tur == "kozgu":
        t = Image.new("L", (560, 170), 0)
        ImageDraw.Draw(t).text((280, 85), m, font=_f(130), fill=255, anchor="mm")
        t = ImageOps.mirror(t)
        im.paste(Image.new("RGB", t.size, (120, 60, 160)), (120, 100), t)
        matn(400, 312, "Ko‘zguga qarang...", 26)
    elif tur == "sim":
        for i, r in enumerate(m):
            y = 84 + i * 58
            P = [(70 + j * 11, y + 9 * math.sin(j / 5 + i)) for j in range(61)]
            d.line(P, fill=SIY, width=20, joint="curve")
            d.line(P, fill=RRANG[r][1], width=14, joint="curve")
            d.ellipse([34, y - 18, 70, y + 18], fill=(255, 253, 246), outline=SIY, width=3)
            matn(52, y, str(i + 1), 22)
    for i, (x, y) in enumerate(SLOT):
        t = _r(f"xona/{k}_{buyum[i]}.png")
        _q(im, t, x, y - 10)
        d.ellipse([x - 62, y + 26, x - 28, y + 60], fill=(255, 214, 96), outline=(60, 40, 20), width=3)
        d.text((x - 45, y + 43), str(i + 1), font=_f(20), fill=(60, 40, 20), anchor="mm")
    for i in range(jami):
        x = 874 + (i - (jami - 1) / 2) * min(26, 130 / jami)
        d.ellipse([x - 9, 118, x + 9, 136], fill=(84, 196, 96) if i < qulf else (255, 206, 90) if i == qulf else (90, 90, 100), outline=(20, 20, 26), width=2)
    d.text((874, 148), f"{qulf + 1} / {jami}", font=_f(18), fill=(255, 240, 210), anchor="mm")
    return _bayt(im)


# ================================================================ XAZINA
IZ = [None, (226, 54, 48), (244, 124, 36), (240, 184, 40), (92, 176, 96), (70, 150, 210), (90, 110, 190)]


def orol(n, Q, oxirgi):
    """Q: {(qator, ustun): (tur, son, rang)} - ochilgan kataklar."""
    im = _r(f"xazina/{n}.jpg").copy()
    d = ImageDraw.Draw(im)
    K = 720 / n
    for (a, b), (tur, s, r) in Q.items():
        x, y = 136 + (b + .5) * K, 150 + (a + .5) * K
        d.rounded_rectangle([x - K / 2 + 4, y - K / 2 + 4, x + K / 2 - 4, y + K / 2 - 4], 13, fill=(150, 108, 66), outline=(255, 240, 120) if (a, b) == oxirgi else RANG[r % 6], width=6 if (a, b) == oxirgi else 4)
        if tur in ("xazina", "toj", "bomba", "tanga", "kompas", "xarita", "toti"):
            _q(im, _r(f"xazina/{tur}.png", int(K * .66)), x, y - (6 if s else 0))
        if s:
            c = IZ[min(s, 6)]
            if tur == "bosh":
                d.ellipse([x - K * .28, y - K * .28, x + K * .28, y + K * .28], fill=c)
                d.text((x, y), str(s), font=_f(int(K * .34)), fill="white", anchor="mm")
            else:
                d.ellipse([x + K * .14, y + K * .12, x + K * .42, y + K * .40], fill=c, outline="white", width=2)
                d.text((x + K * .28, y + K * .26), str(s), font=_f(int(K * .18)), fill="white", anchor="mm")
    return _bayt(im)
