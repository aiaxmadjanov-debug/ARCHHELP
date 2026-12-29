"""3D model topish: rasm barmoq izi (pHash) bo'yicha 132 mingta post ichidan qidiradi. Telegram akkaunt kerak emas."""
import asyncio
import io
import logging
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


@r.message(F.text == "🔎 3D MODEL TOPISH")
async def _bosh(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Model.rasm)
    await m.answer("🔎 <b>3D model topish</b>\n\n📷 Model rasmini yuboring: oddiy rasm, screenshot yoki JPG/PNG fayl.\n\n132 000 dan ortiq post ichidan o‘xshashini topaman. Rasmda faqat modelning o‘zi bo‘lsa, natija aniqroq chiqadi.", reply_markup=menyu.kb([[menyu.BOSH]]))


@r.message(F.photo | F.document)
async def _rasm(m: Message):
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
    aniq = R and R[0][0] >= 84
    t = ["✅ <b>O‘xshash modellar topildi</b>" if aniq else "🔎 <b>Aynan o‘zi topilmadi.</b> Ko‘rinishi eng yaqin postlar:"]
    for i, (p, k, mid, nom) in enumerate(R, 1):
        t.append(f"{i}. {e(nom[:90])}\n📊 O‘xshashlik: {p}%  |  📢 @{k}")
    await m.answer("\n\n".join(t), disable_web_page_preview=True, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[IB(text=f"{i}. Postni ochish ({p}%)", url=f"https://t.me/{k}/{mid}")] for i, (p, k, mid, _) in enumerate(R, 1)]))
