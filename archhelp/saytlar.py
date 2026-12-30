"""3ds Max modellarini internetdan qidirish: Telegram kanallarining ochiq sahifalari va Poly Haven (FBX + tekstura). Kalit ham, akkaunt ham kerak emas.

Boshqa saytlar ataylab yo'q: BlenderKit faqat .blend beradi (Max ochmaydi), Sketchfab esa avtomatik so'rovlarni to'sadi."""
import asyncio
import html
import io
import logging
import re
import time
from urllib.parse import quote_plus

import aiohttp
from PIL import Image, ImageDraw, ImageFont

from . import moslik
from .sozlama import BOT_DIR, MODEL_KANALLAR

BOSH = {"User-Agent": "Mozilla/5.0 (compatible; ArchHelpBot)"}
_ph = [0, {}]
_BOSHQA = re.compile(r"\b(skp|sketch ?up|blender?|revit|rfa|rvt|c4d|cinema ?4d|archicad|gsm|lumion)\b", re.I)


def sessiya(sekund=12):
    """Ulanishlar birin-ketin ochiladi: bir vaqtda ko'pi ochilsa, ba'zi tarmoqlar ularni tashlab yuboradi va qidiruv osilib qoladi. Ochilgani qayta ishlatiladi."""
    navbat = asyncio.Lock()

    async def kut(*_):
        async with navbat:
            await asyncio.sleep(.12)

    t = aiohttp.TraceConfig()
    t.on_connection_create_start.append(kut)
    return aiohttp.ClientSession(headers=BOSH, trace_configs=[t], timeout=aiohttp.ClientTimeout(sock_connect=min(4, sekund), sock_read=sekund, total=sekund * 2),
                                 connector=aiohttp.TCPConnector(limit=12, limit_per_host=4, ttl_dns_cache=600))


async def ol(s, url, tur="bytes", eng=4_000_000):
    for urinish in (1, 2):                                                            # ulanish osilib qolsa, bir marta qayta uriniladi
        try:
            async with s.get(url) as r:
                if r.status != 200:
                    return None
                if tur == "json":
                    return await r.json(content_type=None)
                b = bytearray()
                async for x in r.content.iter_chunked(65536):
                    b += x
                    if len(b) > eng:
                        return None
                return b.decode("utf-8", "ignore") if tur == "text" else bytes(b)
        except Exception as x:
            logging.info("Sayt javob bermadi (%s, %s-urinish): %s", url.split("/")[2], urinish, type(x).__name__)
    return None


_RASM = re.compile(r"(?:photo_wrap|video_thumb)[^>]*?background-image:url\('([^']+)'\)")


async def post_rasmi(s, kanal, mid):
    """Kanal postidagi rasm. Post o'chgan yoki sahifa ochilmasa None."""
    h = await ol(s, f"https://t.me/{kanal}/{mid}?embed=1&mode=tme", "text")
    m = h and _RASM.search(h)
    return await ol(s, m[1]) if m else None


def nom_tozala(t):
    t = re.sub(r"<br\s*/?>", " ", t or "")
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"https?://\S+|\b\d{4,}\.[\da-f]{8,}\b|@\w+|[#_]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def postlar(h):
    """t.me/s/... sahifasidagi postlar: [(kanal, raqam, matn, rasm havolasi, sana)]"""
    R = []
    for q in h.split('<div class="tgme_widget_message_wrap')[1:]:
        p = re.search(r'data-post="([^"/]+)/(\d+)"', q)
        if not p:
            continue
        r = _RASM.search(q)
        t = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', q, re.S)
        f = re.search(r'tgme_widget_message_document_title[^>]*>(.*?)</div>', q, re.S)
        d = re.search(r'<time[^>]*datetime="([^"]+)"', q)
        R.append((p[1], int(p[2]), (t or f or ["", ""])[1], r and r[1], d and d[1]))
    return R


def maxmi(t):
    """Posti boshqa dastur (SketchUp, Blender, Revit...) uchun deb yozilgan bo'lsa False."""
    t = re.sub(r"<[^>]+>", " ", t or "")
    return not _BOSHQA.search(t) or bool(re.search(r"max\b", t, re.I))


async def _kanal(s, k, q):
    h = await ol(s, f"https://t.me/s/{k}?q={quote_plus(q)}", "text")
    return [dict(nom=nom_tozala(t)[:60] or "3D model", url=f"https://t.me/{k}/{m}", rasm=r, manba="@" + k) for k, m, t, r, _ in reversed(postlar(h or "")) if r and maxmi(t)][:10]


async def _polyhaven(s, q, n=3):
    if time.time() - _ph[0] > 86400:
        d = await ol(s, "https://api.polyhaven.com/assets?t=models", "json")
        if d:
            _ph[:] = [time.time(), {k: (v["name"], set(re.findall(r"[a-z]+", " ".join([v["name"], *v.get("tags", []), *v.get("categories", [])]).lower()))) for k, v in d.items()}]
    W = set(re.findall(r"[a-z]{3,}", q.lower()))
    if not W:
        return []
    asos = re.findall(r"[a-z]{3,}", q.lower())[-1]                                    # inglizchada asosiy so'z oxirida: "modern floor lamp"
    R = sorted(((len(W & t), k, m) for k, (m, t) in _ph[1].items() if asos in t), reverse=True)
    return [dict(nom=m, url=f"https://polyhaven.com/a/{k}", rasm=f"https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?width=256&height=256", manba="Poly Haven FBX") for _, k, m in R[:n]]


async def vaqt(ish, sekund, bosh):
    """Sekin sayt qolganlarini kuttirib qo'ymasin."""
    try:
        return await asyncio.wait_for(ish, sekund)
    except Exception:
        return bosh


RASMSIZ = {"promodel_3dsky"}                                       # fayl postida rasm yo'q: faqat o'zimizning bazadan topiladi
KICHIK = {"Exterior_3dmax_modellar", "Uzbekcha_3d_modellar"}       # postlari oz: faqat umumiy so'z bilan qidiriladi


async def qidir(aniq, umumiy="", ru="", baza=(), n=48, yana=()):
    """aniq: 'curved boucle sofa', umumiy: 'sofa', ru: 'диван', baza: [(nom, kanal, raqam)] o'zimizning ro'yxatdan, yana: AI bergan qo'shimcha qidiruv so'zlari. Natija rasmlari bilan qaytadi (x['b'])."""
    async with sessiya() as s:
        umumiy = umumiy or aniq
        B = [dict(nom=t[:60], url=f"https://t.me/{k}/{m}", rasm=None, post=(k, m), manba="@" + k) for t, k, m in baza]
        J = [f"{w} {umumiy}" for w in aniq.split()[:2] if w not in umumiy.split()] if umumiy != aniq else []      # "curved sofa", "boucle sofa"
        S = list(dict.fromkeys(x for x in (*(yana or J or [aniq]), umumiy, ru) if x))
        G = await asyncio.gather(vaqt(_polyhaven(s, f"{aniq} {umumiy}", 4), 9, []), *(vaqt(_kanal(s, k, x), 9, []) for x in S for k in MODEL_KANALLAR if k not in RASMSIZ and (x in (umumiy, ru) or k not in KICHIK)))
        G = [B[::2], B[1::2], *G]
        R, bor = [], set()
        for i in range(max(map(len, G), default=0)):                                  # har manbadan navbat bilan
            for g in G:
                if i < len(g) and g[i]["url"] not in bor:
                    bor.add(g[i]["url"])
                    R.append(g[i])
        R = R[:n]
        for x, b in zip(R, await asyncio.gather(*(vaqt(ol(s, x["rasm"]) if x["rasm"] else post_rasmi(s, *x["post"]), 14, None) for x in R))):
            x["b"] = b
    K, bor = [], set()                                                                # bitta rasm bir necha kanalda bo'lsa, bir marta
    for x in R:
        try:
            h = moslik.phash(moslik.och(x["b"], 200)) if x["b"] else None
        except Exception:
            h = None
        if h is not None and h not in bor:
            bor.add(h)
            K.append(x)
    return K


def varaq(R, ustun, n=300, bosh=0):
    """Natijalar bitta rasmda, har birining burchagida raqami (bosh + 1 dan boshlab)."""
    qator = -(-len(R) // ustun)
    v = Image.new("RGB", (ustun * n, qator * n), "#e9edf3")
    d = ImageDraw.Draw(v)
    f = ImageFont.truetype(str(BOT_DIR / "sert" / "Montserrat_700Bold.ttf"), n // 7)
    for i, x in enumerate(R):
        X, Y = i % ustun * n, i // ustun * n
        try:
            im = Image.open(io.BytesIO(x["b"]))
            im.draft("RGB", (n, n))
            im = im.convert("RGBA")
            im.thumbnail((n - 8, n - 8))
            v.paste(im, (X + (n - im.width) // 2, Y + (n - im.height) // 2), im)
        except Exception:
            pass
        r = n // 8
        d.ellipse((X + 8, Y + 8, X + 8 + 2 * r, Y + 8 + 2 * r), fill="#16263D")
        d.text((X + 8 + r, Y + 8 + r), str(bosh + i + 1), font=f, fill="#FFD23F", anchor="mm")
    b = io.BytesIO()
    v.save(b, "JPEG", quality=86)
    return b.getvalue()
