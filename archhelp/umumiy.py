"""/start, majburiy obuna, bosh menyu va umumiy qidiruv."""
import logging
import re
import time
from html import escape as e

from aiogram import BaseMiddleware, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from . import admin, baza, bilim, menyu, shnq, til

KUTGAN = {}                                                  # havola bilan kelgan odam: til va obunadan keyin davom etadi
from .sozlama import ADMIN_ID, KANAL
from oyinlar.mehmon import bizniki

r, oxirgi = Router(), Router()
_kesh, _ogoh = {}, [0]


async def obunami(bot, uid):
    if uid == ADMIN_ID or _kesh.get(uid, 0) > time.time():
        return True
    try:
        a = await bot.get_chat_member(KANAL, uid)
        ok = a.status in ("creator", "administrator", "member") or (a.status == "restricted" and getattr(a, "is_member", False))
    except Exception as x:                                   # bot kanalda admin bo'lmasa: odamlarni qulflab qo'ymaymiz
        logging.warning("Kanal tekshiruvi ishlamadi: %s", x)
        if time.time() - _ogoh[0] > 86400:
            _ogoh[0] = time.time()
            try:
                await bot.send_message(ADMIN_ID, f"⚠️ {KANAL} obunasini tekshira olmayapman. Botni kanalga admin qiling. Hozircha hamma obunasiz kira oladi.")
            except Exception:
                pass
        return True
    if ok:
        _kesh[uid] = time.time() + 1800
    return ok


SORA = f"🔒 <b>ARCHHELP</b>\n\nBotdan foydalanish uchun kanalimizga a’zo bo‘ling.\n\n📢 Kanal: {KANAL}\n\n1️⃣ Kanalga a’zo bo‘ling\n2️⃣ «✅ Tekshirish» tugmasini bosing."


class Obuna(BaseMiddleware):
    async def __call__(self, handler, ev, data):
        u = ev.from_user
        if not u or u.is_bot:
            return
        if isinstance(ev, Message) and ev.chat.type != "private":
            return
        if baza.banmi(u.id):
            return await (ev.answer("⛔ Siz botdan foydalana olmaysiz.") if isinstance(ev, Message) else ev.answer("⛔ Siz botdan foydalana olmaysiz.", show_alert=True))
        if bizniki(ev):                                          # o'yin havolasi: til va obuna so'ralmaydi
            return await handler(ev, data)
        if isinstance(ev, CallbackQuery) and (ev.data == "obuna" or ev.data.startswith("til:")):
            return await handler(ev, data)
        if isinstance(ev, Message) and (ev.text or "").startswith("/start ") and re.fullmatch(r"/start [ds]_[A-Z0-9]{4,12}", ev.text):
            KUTGAN[u.id] = ev.text[7:]
        if isinstance(ev, Message) and (ev.text or "").startswith("/start") and not baza.til(u.id):      # birinchi kirishda avval til
            admin.xabarla(baza.saqla(u), u, KUTGAN.get(u.id))
            return await ev.answer(til.TANLA, reply_markup=til.tugma)
        if isinstance(ev, CallbackQuery) and ev.data == "obuna":
            return await handler(ev, data)
        if not await obunami(data["bot"], u.id):
            return await (ev.answer(SORA, reply_markup=menyu.obuna) if isinstance(ev, Message) else ev.answer("🔒 Avval kanalga a’zo bo‘ling!", show_alert=True))
        admin.xabarla(baza.saqla(u), u, KUTGAN.get(u.id))
        return await handler(ev, data)


SALOM = ("🏗 <b>ARCHHELP ga xush kelibsiz!</b>\n\nArxitektura, Revit va AutoCAD bo‘yicha yordamchingiz.\n\n• Revit va AutoCAD xatolari, buyruqlari\n• Qurilish hisoblagichlari\n• ShNQ / QMQ bandlarini qidirish\n"
         "• Loyihani (DWG, PDF) ShNQ bo‘yicha tekshirish va SWOT tahlil\n• ShNQ bo‘yicha arxitektura testi\n• Rasm yoki nom bo‘yicha 3D model topish\n\n💡 Tugma bosmasdan ham yozavering, o‘zim topib beraman. Masalan: <i>Revit sekin ishlayapti</i>")


async def salom(m, u):
    if not await obunami(m.bot, u.id):
        return await m.answer(SORA, reply_markup=menyu.obuna)
    await m.answer(SALOM, reply_markup=menyu.bosh)
    await havola(m, u)


async def havola(m, u):
    p = KUTGAN.pop(u.id, None)
    if p:
        from . import oyin
        await oyin.havoladan(m, u, p)


@r.message(CommandStart())
async def _start(m: Message, state: FSMContext):
    await state.clear()
    if m.from_user.id not in KUTGAN:
        await m.answer(SALOM, reply_markup=menyu.bosh)
    await havola(m, m.from_user)


@r.message(Command("yordam", "help"))
async def _help(m: Message):
    await m.answer(SALOM, reply_markup=menyu.bosh)


@r.message(Command("id"))
async def _id(m: Message):
    await m.answer(f"🆔 Telegram ID: <code>{m.from_user.id}</code>")


@r.message(F.text == menyu.BOSH)
async def _bosh(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("🏠 Bosh menyu", reply_markup=menyu.bosh)


@r.callback_query(F.data == "obuna")
async def _tek(c: CallbackQuery):
    if not await obunami(c.bot, c.from_user.id):
        return await c.answer("❌ Siz hali kanalga a’zo bo‘lmagansiz!", show_alert=True)
    admin.xabarla(baza.saqla(c.from_user), c.from_user)
    await c.answer("✅ Obuna tasdiqlandi!")
    await c.message.answer(SALOM, reply_markup=menyu.bosh)
    await havola(c.message, c.from_user)


@r.message(F.text.in_({"🎥 Videodarsliklar", "📚 Videodarsliklar"}))
async def _video(m: Message):
    await m.answer("🎥 <b>Videodarsliklar</b>\n\n⭐ belgili darslar kanalimizda, qolganlari YouTube qidiruvida ochiladi:", reply_markup=menyu.video)


@r.message(F.text == "📞 Admin bilan bog‘lanish")
async def _admin(m: Message):
    await m.answer("👨‍💻 <b>ARCHHELP admini</b>\n\nSavol, taklif, xatolik yoki hamkorlik bo‘yicha yozing:", reply_markup=menyu.admin)


# ---------------- hech bir bo'limga tushmagan matn
@oxirgi.message(F.text.startswith("/"))
async def _nomalum(m: Message):
    await m.answer("Bunday buyruq yo‘q. Bo‘limni tanlang:", reply_markup=menyu.bosh)


@oxirgi.message(F.text)
async def _qidiruv(m: Message, state: FSMContext):
    if m.text in (menyu.ORQAGA, "⬅️ Ortga", bilim.OLDIN, bilim.KEYIN, "🔄 Qayta hisoblash"):
        await state.clear()
        return await m.answer("🏠 Bosh menyu", reply_markup=menyu.bosh)
    q = til.savol(m.text)
    R = bilim.qidir(m.text, n=7) or (bilim.qidir(q, n=7) if q != m.text else [])
    S = shnq.qidir(q, 2) if len(m.text) > 5 else []
    if not R and not S:
        return await m.answer("🤔 Topa olmadim. Bo‘limni tanlang yoki boshqacha yozib ko‘ring.", reply_markup=menyu.bosh)
    if R:
        await m.answer("🔎 Shularni topdim, tanlang:", reply_markup=menyu.kb([[bilim.tugma(*x)] for x in R] + [[menyu.BOSH]]))
    if S:
        x = S[0]
        await m.answer(f"📚 ShNQ’da ham bor:\n\n{shnq.yozuv(x, q, 1)}\n\nTo‘liq qidirish: «📚 SHNQ / QMQ» bo‘limi.", disable_web_page_preview=True, reply_markup=None if R else menyu.bosh)


@oxirgi.message()
async def _boshqa(m: Message):
    await m.answer("Matn yoki 3D model rasmini yuboring.", reply_markup=menyu.bosh)
