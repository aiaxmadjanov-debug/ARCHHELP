"""Changalzor rasmlari: hudud taxtasi (figuralar bilan) va sardor kartasi."""
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .rasm import ORTA, QALIN, _F, toza

_P = Path(__file__).parent
_R = json.loads((_P / "taxta.json").read_text(encoding="utf-8"))
ZONA, KATAK = _R["zona"], _R["katak"]
HUD = 50                                                     # bitta hududdagi kataklar
RANG = [(232, 64, 74), (58, 120, 240), (44, 172, 88), (244, 150, 30), (150, 86, 226), (232, 80, 160)]
FIGURA = "🐯🤖🦊🐼👻🐸🦖👽"
_kesh = {}
_f = lambda nom, n: ImageFont.truetype(str(_F / nom), n)


def _toj(d, x, y, k=1.0):
    """Oltin toj. (x, y) - pastki o'rtasi."""
    P = [(-46, 0), (-54, -52), (-26, -26), (0, -64), (26, -26), (54, -52), (46, 0)]
    d.polygon([(x + a * k, y + b * k) for a, b in P], fill=(255, 206, 60, 255), outline=(120, 76, 10, 255), width=max(int(4 * k), 1))
    for a, b in ((-54, -54), (0, -66), (54, -54)):
        d.ellipse([x + (a - 7) * k, y + (b - 7) * k, x + (a + 7) * k, y + (b + 7) * k], fill=(255, 90, 100, 255))


def figura(rang, harf, emoji, faol, toj):
    k = (rang, harf, emoji, faol, toj)
    if k not in _kesh:
        t = Image.new("RGBA", (180, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(t)
        oq = (255, 226, 90, 255) if toj else (255, 255, 255, 255)
        d.ellipse([28, 256, 152, 296], fill=(20, 14, 20, 120))
        if faol:
            d.ellipse([10, 242, 170, 298], outline=(255, 236, 90, 255), width=10)
        d.polygon([(66, 170), (114, 170), (140, 266), (40, 266)], fill=oq)
        d.ellipse([36, 240, 144, 286], fill=oq)
        d.polygon([(72, 172), (108, 172), (131, 264), (49, 264)], fill=rang)
        d.ellipse([45, 244, 135, 278], fill=rang)
        d.ellipse([26, 66, 154, 194], fill=oq)
        d.ellipse([35, 75, 145, 185], fill=rang)
        if emoji and emoji in FIGURA:
            f = Image.open(_P / "figura" / f"{FIGURA.index(emoji)}.png").convert("RGBA")
            f.thumbnail((92, 92))
            t.alpha_composite(f, (90 - f.width // 2, 130 - f.height // 2))
        else:
            d.text((90, 130), harf, font=_f(QALIN, 70), fill=(255, 255, 255, 255), anchor="mm")
        if toj:
            _toj(d, 90, 80)
        _kesh[k] = t.resize((60, 100), Image.LANCZOS)
    return _kesh[k]


def taxta(F, n, zona):
    """F: [(katak, rang raqami, ism, emoji, navbatdami, sardormi)], n - yo'l uzunligi -> JPEG"""
    marra = zona == n // HUD - 1
    k = f"{zona}{'m' if marra else ''}"
    if k not in _kesh:
        _kesh[k] = Image.open(_P / "zona" / f"{k}.jpg").convert("RGB")
    im = _kesh[k].copy()
    d = ImageDraw.Draw(im)
    # yo'l chizig'i: hamma qayerda
    x0, x1, y = 60, 900, 262
    d.rounded_rectangle([x0 - 22, y - 13, x1 + 22, y + 13], 13, fill=(16, 18, 26))
    d.rounded_rectangle([x0, y - 4, x1, y + 4], 4, fill=(74, 80, 98))
    for i in range(n // HUD + 1):
        x = x0 + (x1 - x0) * i * HUD / n
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 214, 96) if i == n // HUD else (150, 156, 176))
    for joy, r, *_ in sorted(F, key=lambda x: x[4]):
        x = x0 + (x1 - x0) * joy / n
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(255, 255, 255))
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=RANG[r % 6])
    f, U = _f(QALIN, 17), {}
    for q in F:
        if (q[0] - 1) // HUD == zona:
            U.setdefault(q[0], []).append(q)
    for joy, L in sorted(U.items(), key=lambda q: (any(x[4] for x in q[1]), -KATAK[(q[0] - 1) % HUD][1] * -1)):
        a, b = KATAK[(joy - 1) % HUD]
        L.sort(key=lambda x: x[4])
        for i, (_, r, ism, em, faol, toj) in enumerate(L):
            x, y = a + (i - (len(L) - 1) / 2) * (34 if len(L) < 5 else 24), b - 26
            n_ = toza(ism, 12)
            s = figura(RANG[r % 6], n_[0].upper(), em, faol, toj)
            im.paste(s, (int(x - 30), int(y - 62)), s)
            if len(L) < 3 or faol:
                w = d.textlength(n_, font=f) / 2 + 8
                yy = y - (72 if toj else 56) - (23 if i == 0 and len(L) > 1 else 0)
                xx = min(max(x, w + 4), 956 - w)
                d.rounded_rectangle([xx - w, yy - 11, xx + w, yy + 11], 10, fill=(255, 226, 90) if faol else (22, 26, 34))
                d.text((xx, yy), n_, font=f, fill=(40, 30, 10) if faol else (255, 255, 255), anchor="mm")
    o = io.BytesIO()
    im.save(o, "JPEG", quality=84)
    return o.getvalue()


def sardor_kartasi(S):
    """S: [(ism, jamoa nomi, rang raqami, emoji)] - har jamoa sardori yonma-yon."""
    n, W, H = len(S), 420, 560
    im = Image.new("RGB", (W * n + 30 * (n + 1), H + 60), (14, 16, 26))
    d = ImageDraw.Draw(im)
    for i, (ism, jamoa, r, em) in enumerate(S):
        x, c = 30 + i * (W + 30), RANG[r % 6]
        d.rounded_rectangle([x, 30, x + W, 30 + H], 34, fill=(255, 206, 60))
        for y in range(H - 16):
            t = y / H
            d.line([(x + 8, 38 + y), (x + W - 8, 38 + y)], fill=tuple(int(v * (1 - .62 * t)) for v in c))
        d.rounded_rectangle([x, 30, x + W, 30 + H], 34, outline=(255, 206, 60), width=9)
        m = Image.new("L", im.size, 255)
        ImageDraw.Draw(m).rounded_rectangle([x, 30, x + W, 30 + H], 34, fill=0)
        ImageDraw.Draw(m).rectangle([0, 0, x - 1, H + 60], fill=0)
        ImageDraw.Draw(m).rectangle([x + W + 1, 0, im.width, H + 60], fill=0)
        im.paste((14, 16, 26), mask=m)
        cx = x + W // 2
        d.ellipse([cx - 98, 142, cx + 98, 338], fill=(255, 206, 60))
        d.ellipse([cx - 88, 152, cx + 88, 328], fill=c)
        nom = toza(ism, 16)
        if em and em in FIGURA:
            f = Image.open(_P / "figura" / f"{FIGURA.index(em)}.png").convert("RGBA").resize((130, 130), Image.LANCZOS)
            im.paste(f, (cx - 65, 175), f)
        else:
            d.text((cx, 240), nom[0].upper(), font=_f(QALIN, 110), fill=(255, 255, 255), anchor="mm")
        _toj(d, cx, 158, 1.5)
        d.text((cx, 386), "SARDOR", font=_f(QALIN, 34), fill=(255, 214, 96), anchor="mm")
        q = 54
        while d.textlength(nom, font=_f(QALIN, q)) > W - 60 and q > 24:
            q -= 2
        d.text((cx, 450), nom, font=_f(QALIN, q), fill=(255, 255, 255), anchor="mm")
        d.text((cx, 524), toza(jamoa, 24), font=_f(ORTA, 28), fill=(236, 232, 246), anchor="mm")
    o = io.BytesIO()
    im.save(o, "JPEG", quality=90)
    return o.getvalue()
