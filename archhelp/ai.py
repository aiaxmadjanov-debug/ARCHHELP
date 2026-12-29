"""AI yordamchi (OpenAI). Kalit bo'lmasa yoki xato bersa, bot baribir ishlayveradi."""
import json
import logging
from functools import partial
from html import escape

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from . import baza, menyu
from .matn import bolak
from .sozlama import ADMIN_ID, AI_KUNLIK, OPENAI_API_KEY, OPENAI_MODEL

e = partial(escape, quote=False)
r = Router()
BOR = bool(OPENAI_API_KEY)
YANGI = "🧹 Yangi suhbat"
_cl = None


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


async def javob(uid, tarix, qoida=QOIDA):
    global _cl
    if not BOR:
        return "🤖 AI hozircha ulanmagan.", False
    if uid != ADMIN_ID and baza.ai_soni(uid) >= AI_KUNLIK:
        return f"⏳ Bugungi AI limitingiz tugadi ({AI_KUNLIK} ta savol). Ertaga yana yozing. Botning qolgan bo‘limlari cheklovsiz ishlaydi.", False
    try:
        if _cl is None:
            from openai import AsyncOpenAI
            _cl = AsyncOpenAI(api_key=OPENAI_API_KEY, timeout=60, max_retries=1)
        x = await _cl.responses.create(model=OPENAI_MODEL, instructions=qoida, input=tarix)
        t = (x.output_text or "").strip()
        if not t:
            raise RuntimeError("bo'sh javob")
        baza.ai_qosh(uid)
        return t, True
    except Exception as x:
        logging.error("AI xatosi: %s: %s", type(x).__name__, str(x)[:300])
        s = str(x).lower()
        if uid == ADMIN_ID:
            sabab = ("OpenAI hisobida mablag‘ tugagan" if "quota" in s or "billing" in s else "API kalit noto‘g‘ri yoki bekor qilingan" if "api key" in s or "401" in s else
                     f"«{OPENAI_MODEL}» modeli topilmadi, .env da OPENAI_MODEL ni o‘zgartiring" if "model" in s else str(x)[:200])
            return f"❌ AI ishlamadi. Sabab (faqat admin ko‘radi): {sabab}", False
        return "❌ AI hozir javob bera olmadi. Birozdan keyin urinib ko‘ring.", False


async def tarjima(L, t):
    """Bilim bazasidagi o'zbekcha qatorlarni tarjima qiladi va bazada eslab qoladi: har bir qator faqat bir marta tarjima qilinadi."""
    global _cl
    d = baza.tarjima_ol(t, L)
    yoq = [x for x in dict.fromkeys(L) if x not in d]
    if yoq and BOR:
        try:
            if _cl is None:
                from openai import AsyncOpenAI
                _cl = AsyncOpenAI(api_key=OPENAI_API_KEY, timeout=60, max_retries=1)
            x = await _cl.responses.create(model=OPENAI_MODEL, input=json.dumps(yoq, ensure_ascii=False), instructions=f"Translate each string of this JSON array from Uzbek to {'Russian' if t == 'ru' else 'English'}. "
                                           "The topic is Revit, AutoCAD and construction. Keep command, menu and tool names as they are. Return only a JSON array of the same length, same order.")
            s = x.output_text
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
        izoh = "\n\n🔧 <i>Admin uchun: serverdagi Environment bo‘limiga OPENAI_API_KEY qo‘shing.</i>" if m.from_user.id == ADMIN_ID else ""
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
