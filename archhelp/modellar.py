"""3D model topish: rasm barmoq izi (pHash) bo'yicha 132 mingta post ichidan qidiradi. Telegram akkaunt kerak emas."""
import asyncio
import io
import logging
import re
import sqlite3
from html import escape as e

import numpy as np
from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup, Message
from PIL import Image

from . import baza, menyu
from .matn import sodda
from .sozlama import MODEL_DB

r = Router()
_I = None


class Model(StatesGroup):
    rasm = State()


def _yukla():
    global _I
    if _I is None:
        c = sqlite3.connect(MODEL_DB.as_uri() + "?mode=ro&immutable=1", uri=True)
        R = c.execute("SELECT id,phash FROM models WHERE length(phash)=16").fetchall()
        c.close()
        _I = np.array([x[0] for x in R], dtype=np.int64), np.array([int(x[1], 16) for x in R], dtype=np.uint64)
        logging.info("3D indeks yuklandi: %s ta", len(R))
    return _I


_N = 32
_D = 2 * np.cos(np.pi * np.arange(_N)[:, None] * (2 * np.arange(_N)[None] + 1) / (2 * _N))


def phash(im):
    """imagehash.phash bilan bir xil natija (scipy'siz)."""
    a = np.asarray(im.convert("L").resize((_N, _N), Image.Resampling.LANCZOS), dtype=float)
    q = (_D @ a @ _D.T)[:8, :8]
    return int("".join("1" if x else "0" for x in (q > np.median(q)).ravel()), 2)


def qidir(data, n=5):
    I, H = _yukla()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((500, 500))
    w, h = im.size
    V = [im] + [im.crop((int(w * k), int(h * k), int(w * (1 - k)), int(h * (1 - k)))) for k in (.05, .1)]     # chetidagi ramka/ekran qoldig'i uchun
    d = np.full(len(H), 64, dtype=np.uint8)
    for v in V:
        d = np.minimum(d, np.bitwise_count(H ^ np.uint64(phash(v))))
    t = np.argsort(d, kind="stable")[:60]
    c = sqlite3.connect(MODEL_DB.as_uri() + "?mode=ro&immutable=1", uri=True)
    R, bor = [], set()
    for i in t:
        k, mid, nom = c.execute("SELECT channel,message_id,title FROM models WHERE id=?", (int(I[i]),)).fetchone()
        if (k, int(H[i])) in bor:
            continue
        bor.add((k, int(H[i])))
        R.append((round(100 * (1 - int(d[i]) / 64)), k, mid, nom or "3D Model"))
        if len(R) == n:
            break
    c.close()
    return R


# o'zbekcha/ruscha so'z -> baza sarlavhalaridagi inglizcha/ruscha so'zlar
LUGAT = {"divan": "sofa диван", "kreslo": "armchair кресло", "stul": "chair стул", "stol": "table стол", "kravat": "bed кровать", "karavot": "bed кровать", "shkaf": "wardrobe cabinet шкаф", "lyustra": "chandelier люстра", "chiroq": "lamp light лампа",
         "lampa": "lamp лампа", "bra": "sconce бра", "oshxona": "kitchen кухня", "vanna": "bath ванна", "hammom": "bathroom ванная", "hojatxona": "toilet унитаз", "unitaz": "toilet унитаз", "rakovina": "washbasin sink раковина", "oyna": "mirror зеркало",
         "kozgu": "mirror зеркало", "eshik": "door дверь", "deraza": "window окно", "parda": "curtain штора", "gilam": "carpet rug ковер", "daraxt": "tree дерево", "gul": "flower цветок", "osimlik": "plant растение", "buta": "bush куст", "mashina": "car машина",
         "avtomobil": "car авто", "odam": "people human человек", "odamlar": "people люди", "zina": "stair лестница", "devor": "wall стена", "panel": "panel панель", "kamin": "fireplace камин", "televizor": "tv телевизор", "komod": "chest комод", "tumba": "nightstand sideboard тумба",
         "soyabon": "umbrella parasol зонт", "favvora": "fountain фонтан", "skameyka": "bench скамейка", "orindiq": "bench скамья", "pol": "floor пол", "tosh": "stone камень", "yogoch": "wood дерево", "ofis": "office офис", "bolalar": "kids детская", "vaza": "vase ваза",
         "rasm": "picture painting картина", "kitob": "book книг", "idish": "dishes посуда", "sport": "sport gym спорт", "fasad": "facade фасад", "uy": "house дом", "bino": "building здание", "svetofor": "traffic светофор", "fonar": "street_light lantern фонарь"}
_NOM = None


def tozala_nom(t):
    t = re.sub(r"https?://\S+|^[\d.a-f_\-]{6,}\s*|[#_]", " ", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t if re.search(r"[^\W\d]{3,}", t) and t != "3D Model" else ""


def nom_qidir(savol, n=8):
    """Post sarlavhasi bo'yicha qidiruv."""
    global _NOM
    if _NOM is None:
        c = sqlite3.connect(MODEL_DB.as_uri() + "?mode=ro&immutable=1", uri=True)
        _NOM = [(t, t.lower(), k, mid) for k, mid, x in c.execute("SELECT channel,message_id,title FROM models WHERE title IS NOT NULL AND title!='3D Model' ORDER BY id DESC") if (t := tozala_nom(x))]
        c.close()
    G = []
    for w in re.findall(r"\w+", sodda(savol).replace("'", "")):
        if len(w) > 2 and w not in ("model", "modeli", "uchun", "kerak", "3d", "top"):
            w0 = next((k for k in (w, w[:-1], w[:-2], w[:-3]) if k in LUGAT), None)
            G.append(re.compile(r"(?<![^\W_])(?:" + "|".join(map(re.escape, [w] + LUGAT.get(w0, "").split())) + ")"))
    xom = [w.lower() for w in re.findall(r"[а-яё]{3,}", savol.lower())]          # ruscha yozilgan bo'lsa
    if xom:
        G = [re.compile(r"(?<![^\W_])" + re.escape(w[:max(4, len(w) - 1)])) for w in xom]
    if not G:
        return []
    R, bor = [], set()
    for t, q, k, mid in _NOM:
        b = sum(bool(g.search(q)) for g in G)
        if b and q[:60] not in bor:
            bor.add(q[:60])
            R.append((-b, len(t), t, k, mid))
    if not R:
        return []
    eng = min(x[0] for x in R)
    return [x[2:] for x in sorted(x for x in R if x[0] == eng)[:n]]


@r.message(F.text == "🔎 3D MODEL TOPISH")
async def _bosh(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Model.rasm)
    await m.answer("🔎 <b>3D model topish</b>\n\nIkki usul bor:\n📷 <b>Rasm yuboring.</b> Model rasmi bazada bo‘lsa, o‘sha postni topaman.\n⌨️ <b>Nomini yozing.</b> Masalan: <i>divan</i>, <i>lyustra</i>, <i>daraxt</i>, <i>office chair</i>\n\nBazada 132 000 dan ortiq post bor.", reply_markup=menyu.kb([[menyu.BOSH]], "Rasm yuboring yoki nomini yozing"))


@r.message(Model.rasm, F.text, ~F.text.in_(menyu.CHIQISH), ~F.text.startswith("/"))
async def _nom(m: Message):
    R = await asyncio.to_thread(nom_qidir, m.text)
    baza.amal("3D model (nom)")
    if not R:
        return await m.answer("❌ Bu nom bilan topilmadi. Boshqacharoq yozing yoki inglizcha nomini kiriting (sofa, lamp, tree) yoki rasmini yuboring.")
    await m.answer(f"🔎 <b>«{e(m.text[:60])}» bo‘yicha topildi:</b>\n\n" + "\n".join(f"{i}. {e(t[:80])}  📢 @{k}" for i, (t, k, _) in enumerate(R, 1)), disable_web_page_preview=True,
                   reply_markup=InlineKeyboardMarkup(inline_keyboard=[[IB(text=f"{i}. {t[:40]}", url=f"https://t.me/{k}/{mid}")] for i, (t, k, mid) in enumerate(R, 1)]))


@r.message(F.photo | F.document)
async def _rasm(m: Message, state: FSMContext):
    f = m.photo[-1] if m.photo else m.document
    if m.document and not (m.document.mime_type or "").startswith("image/"):
        return await m.answer("📷 Menga rasm yuboring (JPG yoki PNG).")
    if (f.file_size or 0) > 20 * 1024 * 1024:
        return await m.answer("❌ Fayl juda katta. 20 MB dan kichik rasm yuboring.")
    await m.bot.send_chat_action(m.chat.id, ChatAction.TYPING)
    try:
        b = await m.bot.download(f)
        R = await asyncio.to_thread(qidir, b.read())
    except Exception as x:
        logging.exception("3D qidiruv: %s", x)
        return await m.answer("❌ Rasmni o‘qib bo‘lmadi. Boshqa rasm yuborib ko‘ring.")
    baza.amal("3D model")
    R = [x for x in R if x[0] >= 80]                       # bundan pasti tasodifiy o'xshashlik
    if not R:
        return await m.answer("❌ <b>Bu model bazada topilmadi.</b>\n\n• Rasmni faqat model qoladigan qilib kesib yuboring\n• Yoki nomini yozing: <i>divan</i>, <i>lyustra</i>, <i>office chair</i>")
    aniq = R[0][0] >= 84
    t = ["✅ <b>Model topildi</b>" if aniq else "🔎 <b>Aynan o‘zi topilmadi.</b> Ko‘rinishi eng yaqin postlar:"]
    for i, (p, k, mid, nom) in enumerate(R, 1):
        t.append(f"{i}. {e(tozala_nom(nom)[:80] or '3D model')}\n📊 O‘xshashlik: {p}%  |  📢 @{k}")
    await state.set_state(Model.rasm)
    await m.answer("\n\n".join(t), disable_web_page_preview=True, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[IB(text=f"{i}. Postni ochish ({p}%)", url=f"https://t.me/{k}/{mid}")] for i, (p, k, mid, _) in enumerate(R, 1)]))
