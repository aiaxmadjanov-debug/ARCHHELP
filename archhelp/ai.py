"""AI yordamchi (Gemini yoki OpenAI). Kalit bo'lmasa yoki xato bersa, bot baribir ishlayveradi."""
import base64
import json
import logging
import re
from functools import partial
from html import escape

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from . import baza, menyu
from .matn import bolak
from .sozlama import ADMIN_ID, AI_KUNLIK, GEMINI_API_KEY, GEMINI_MODEL, OPENAI_API_KEY, OPENAI_MODEL

e = partial(escape, quote=False)
r = Router()
BOR = bool(GEMINI_API_KEY or OPENAI_API_KEY)
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
YANGI = "🧹 Yangi suhbat"
_cl = {}
_model = [GEMINI_MODEL]


class AI(StatesGroup):
    suhbat = State()


QOIDA = """Sen ARCHHELP Telegram botining AI yordamchisisan. Foydalanuvchi qaysi tilda yozsa, o'sha tilda, odatda o'zbekcha (lotin) javob ber.
Yo'nalishlaring: arxitektura, qurilish, Revit, AutoCAD, 3ds Max, BIM, materiallar, chizmalar, qurilish hisoblari.
- Savolga to'g'ridan-to'g'ri, qisqa va amaliy javob ber. Kerak bo'lsa bosqichma-bosqich.
- Revit va AutoCAD'da aniq buyruq va menyu yo'lini ko'rsat. Hisobda formula va birliklarni yoz.
- Bilmasang, ochiq ayt. ShNQ/QMQ band raqami yoki me'yoriy qiymatni xotiradan aytma: "SHNQ / QMQ" bo'limidan qidirishni maslahat ber.
- Yuk ko'taruvchi konstruksiyalarda malakali konstruktor tekshiruvi kerakligini ayt.
- Markdown belgilarini (**, #) ishlatma, oddiy matn yoz."""
SHNQ_QOIDA = """Sen ShNQ/QMQ bo'yicha yordamchisan. FAQAT berilgan parchalar asosida savol qaysi tilda bo'lsa (o'zbekcha, ruscha yoki inglizcha), o'sha tilda javob ber.
Raqam, band yoki qoidani o'ylab topma. Savoldagi bino turi va obyektga mos kelmaydigan parchani ishlatma.
Parchalarda aniq javob bo'lmasa, "Berilgan bandlarda bu savolga aniq javob yo'q" deb yoz.
Format: avval 1-2 gapda javob, keyin yangi qatorda "Asos: hujjat kodi, band". Markdown ishlatma."""


def _mijoz(nom):
    if nom not in _cl:
        from openai import AsyncOpenAI
        _cl[nom] = AsyncOpenAI(api_key=GEMINI_API_KEY, base_url=GEMINI_URL, timeout=60, max_retries=1) if nom == "gemini" else AsyncOpenAI(api_key=OPENAI_API_KEY, timeout=60, max_retries=1)
    return _cl[nom]


async def _gemini(xabarlar):
    c = _mijoz("gemini")
    try:
        r = await c.chat.completions.create(model=_model[0], messages=xabarlar)
    except Exception as x:
        if getattr(x, "status_code", 0) != 404:
            raise
        M = [m.id.removeprefix("models/") async for m in await c.models.list()]                 # model nomi eskirgan: hozirgi eng yangi Flash-Lite
        M = sorted((m for m in M if re.fullmatch(r"gemini-[\d.]+-flash-lite(-latest|-\d+)?", m)), key=lambda m: [int(n) for n in re.findall(r"\d+", m)[:2]])
        if not M or M[-1] == _model[0]:
            raise
        logging.warning("Gemini modeli %s topilmadi, %s ishlatiladi", _model[0], M[-1])
        _model[0] = M[-1]
        r = await c.chat.completions.create(model=_model[0], messages=xabarlar)
    return r.choices[0].message.content


async def _openai(xabarlar):
    def bolim(rol, b):
        if b["type"] == "image_url":
            return {"type": "input_image", "image_url": b["image_url"]["url"]}
        return {"type": "output_text" if rol == "assistant" else "input_text", "text": b["text"]}
    I = [dict(role=m["role"], content=m["content"] if isinstance(m["content"], str) else [bolim(m["role"], b) for b in m["content"]]) for m in xabarlar]
    return (await _mijoz("openai").responses.create(model=OPENAI_MODEL, input=I)).output_text


async def sora(xabarlar):
    """Ulangan AI larga navbat bilan yuboradi: avval Gemini, u xato bersa OpenAI. Hammasi xato bersa, birinchisining xatosi chiqadi."""
    xato = None
    for bor, f in ((GEMINI_API_KEY, _gemini), (OPENAI_API_KEY, _openai)):
        if not bor:
            continue
        try:
            t = (await f(xabarlar) or "").strip()
            if t:
                return t
            raise RuntimeError("bo'sh javob")
        except Exception as x:
            logging.error("AI xatosi (%s): %s: %s", f.__name__.strip("_"), type(x).__name__, str(x)[:300])
            xato = xato or x
    raise xato or RuntimeError("AI kaliti yo'q")


async def javob(uid, tarix, qoida=QOIDA):
    if not BOR:
        return "🤖 AI hozircha ulanmagan.", False
    if uid != ADMIN_ID and baza.ai_soni(uid) >= AI_KUNLIK:
        return f"⏳ Bugungi AI limitingiz tugadi ({AI_KUNLIK} ta savol). Ertaga yana yozing. Botning qolgan bo‘limlari cheklovsiz ishlaydi.", False
    try:
        t = await sora([{"role": "system", "content": qoida}, *tarix])
        baza.ai_qosh(uid)
        return t, True
    except Exception as x:
        s = str(x).lower()
        if uid == ADMIN_ID:
            n = "Gemini" if GEMINI_API_KEY else "OpenAI"
            sabab = (f"{n} limiti yoki mablag‘i tugagan" if "quota" in s or "billing" in s or "429" in s else f"{n} API kaliti noto‘g‘ri yoki muddati tugagan" if "api key" in s or "401" in s else
                     f"{n} modeli topilmadi, .env da {n.upper()}_MODEL ni o‘zgartiring" if "model" in s else str(x)[:200])
            return f"❌ AI ishlamadi. Sabab (faqat admin ko‘radi): {sabab}", False
        return "❌ AI hozir javob bera olmadi. Birozdan keyin urinib ko‘ring.", False


async def korish(uid, topshiriq, *rasmlar):
    """Rasm(lar)ga qarab JSON javob; rasmlar orasida izoh matni ham bo'lishi mumkin. AI ulanmagan yoki xato bo'lsa None."""
    if not BOR:
        return None
    try:
        s = await sora([{"role": "user", "content": [{"type": "text", "text": topshiriq}] + [{"type": "text", "text": b} if isinstance(b, str) else
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(b).decode()}} for b in rasmlar]}])
        return json.loads(s[s.index("{"):s.rindex("}") + 1])
    except Exception as x:
        logging.error("AI rasmga javob bermadi: %s: %s", type(x).__name__, str(x)[:200])
        return None


def limit_bor(uid):
    return BOR and (uid == ADMIN_ID or baza.ai_soni(uid) < AI_KUNLIK)


async def tarjima(L, t):
    """Bilim bazasidagi o'zbekcha qatorlarni tarjima qiladi va bazada eslab qoladi: har bir qator faqat bir marta tarjima qilinadi."""
    d = baza.tarjima_ol(t, L)
    yoq = [x for x in dict.fromkeys(L) if x not in d]
    if yoq and BOR:
        try:
            s = await sora([{"role": "system", "content": f"Translate each string of this JSON array from Uzbek to {'Russian' if t == 'ru' else 'English'}. "
                                           "The topic is Revit, AutoCAD and construction. Keep command, menu and tool names as they are. Return only a JSON array of the same length, same order."},
                            {"role": "user", "content": json.dumps(yoq, ensure_ascii=False)}])
            y = json.loads(s[s.index("["):s.rindex("]") + 1])
            if len(y) == len(yoq) and all(isinstance(z, str) and z.strip() for z in y):
                y = dict(zip(yoq, y))
                baza.tarjima_yoz(t, y)
                d.update(y)
        except Exception as x:
            logging.error("Tarjima xatosi: %s: %s", type(x).__name__, str(x)[:200])
    return d


@r.message(F.text == "🤖 AI yordamchi")
async def _bosh(m: Message, state: FSMContext):
    await state.clear()
    if not BOR:
        izoh = "\n\n🔧 <i>Admin uchun: serverdagi Environment bo‘limiga GEMINI_API_KEY qo‘shing.</i>" if m.from_user.id == ADMIN_ID else ""
        return await m.answer("🤖 <b>AI yordamchi</b> vaqtincha ishlamayapti.\n\nSavolingizni shu yerga yozavering: Revit, AutoCAD va ShNQ bazasidan o‘zim topib beraman." + izoh, reply_markup=menyu.bosh)
    await state.set_state(AI.suhbat)
    await m.answer(f"🤖 <b>AI yordamchi</b>\n\nArxitektura, qurilish, Revit yoki AutoCAD bo‘yicha savolingizni yozing.\nKuniga {AI_KUNLIK} ta savol.", reply_markup=menyu.kb([[YANGI, menyu.BOSH]], "Savolingizni yozing"))


@r.message(AI.suhbat, F.text == YANGI)
async def _yangi(m: Message, state: FSMContext):
    await state.set_data({})
    await m.answer("🧹 Suhbat tozalandi. Yangi savolingizni yozing.")


@r.message(AI.suhbat, F.text, ~F.text.in_(menyu.CHIQISH), ~F.text.startswith("/"))
async def _savol(m: Message, state: FSMContext):
    await m.bot.send_chat_action(m.chat.id, ChatAction.TYPING)
    h = (await state.get_data()).get("h", [])[-8:] + [{"role": "user", "content": m.text[:4000]}]
    t, ok = await javob(m.from_user.id, h)
    if ok:
        baza.amal("AI")
        await state.update_data(h=h + [{"role": "assistant", "content": t}])
    for x in bolak(e(t)):
        await m.answer(x, disable_web_page_preview=True)
