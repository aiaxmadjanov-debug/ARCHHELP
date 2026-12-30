"""O'yinlar botining tokeni bo'lmagan paytda o'yinlarni ARCHHELP orqali ochib turadi.
O'yinlar boti ishga tushgach, bu yerda faqat o'sha botga yo'l ko'rsatiladi: ARCHHELP faqat arxitekturaga."""
import asyncio
import re

from aiogram import F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message

from archhelp.sozlama import ADMIN_ID

from . import ombor
from .asos import FAOL, KB, MEN, OYIN, T, XONA, yubor
from .changalzor import Changalzor
from .jonli import TUR, Jonli, sahna_tugma, tugma

r = Router()
_TUGMA = r"^(gx:|o:|(b|d|m|g):(menyu|jang|qoch|qor|tqq|fut|chz)$)"      # ARCHHELP ning o'z "d:KOD" tugmalariga tegmaydi
MATN = ("🎮 <b>Do‘stlar bilan o‘yinlar</b>\n\n🔫 <b>Otishma</b>: ikki baza, uylar, pritsel\n⚽ <b>Ko‘cha futboli</b>: ikki jamoa, haqiqiy to‘p\n🐏 <b>Qo‘chqor jangi</b>: raqiblarni kallalab tog‘dan tushiring\n❄️ <b>Qor jangi</b>: qor otib raqiblarni qorboboga aylantiring\n✊ <b>Tosh-Qaychi-Qog‘oz</b>: 3 jon, oxirgi qolgan yutadi\n"
        "🌴 <b>Changalzor</b>: zar tashlab, xavfli yo‘ldan ibodatxonagacha\n\n👥 16 kishigacha birga, yakka yoki jamoa bo‘lib! 😂 tugmasi bilan reaksiya yuborsa bo‘ladi.\nChapdagi tugma: botlarga qarshi, o‘ngdagi: do‘stlar bilan 👇")
kb = lambda: KB(*([tugma(OYIN[k], yakka=True, tur=k), T("👥 Do‘stlar bilan", f"gx:{k}")] for k in TUR), [T(OYIN["chz"], "b:chz"), T("👥 Do‘stlar bilan", "gx:chz")])


async def _kochdi(m):
    """O'yinlar boti ishlayotgan bo'lsa, odamni o'sha yerga yuboradi."""
    if not MEN["tirik"]:
        return False
    await m.answer(f"🎮 O‘yinlar alohida botga ko‘chdi: <b>@{MEN['username']}</b>\nBu bot esa faqat arxitektura va qurilish uchun.", reply_markup=KB([InlineKeyboardButton(text="🎮 O‘yinlar botini ochish", url=f"https://t.me/{MEN['username']}?start=menyu")]))
    return True


def bizniki(ev):
    """Shu xabarlar til va obuna so'ralmasdan o'tadi."""
    if isinstance(ev, CallbackQuery):
        return bool(re.match(_TUGMA, ev.data or ""))
    return bool(re.match(r"/oyin|/stop|/start (jang|qoch|qor|tqq|fut|chz)_", ev.text or "")) or ev.chat.id in FAOL


async def _taniqli(u):
    """O'yinchi bazasiga yozadi (ism, tanga, daraja shu yerda turadi)."""
    ombor.saqla(u)


@r.message(CommandStart(deep_link=True, magic=F.args.regexp(r"^(jang|qoch|qor|tqq|fut|chz|ovz)_")), F.chat.type == "private")
async def _kir(m: Message, command: CommandObject):
    tur, k = command.args.split("_", 1)
    o = XONA.get(k)
    if (not o or not getattr(o, "mehmon", "")) and await _kochdi(m):
        return
    if o and tur == "ovz":
        return await m.answer("🌴 <b>Changalzor: gaplashib o‘ynash</b>", reply_markup=KB([sahna_tugma(k)]))
    if not o or o.tur != tur:
        return await m.answer("⌛ Bu maydon yopilgan. Yangisini oching 👇", reply_markup=kb())
    if tur == "chz":
        await _taniqli(m.from_user)
        x = await o.qoshil(m.from_user.id, m.chat.id)
        return await m.answer(f"ℹ️ {x}") if x else None
    await m.answer(f"<b>{OYIN[tur]}</b>\n\nMaydon tayyor, sizni kutishyapti!", reply_markup=KB([tugma(TUR[tur][2] + " Maydonga kirish", k, tur=tur)]))


@r.message(Command("oyin"), F.chat.type == "private")
async def _oyin(m: Message):
    if await _kochdi(m):
        return
    await m.answer(MATN, reply_markup=kb())


@r.message(Command("stop"), F.chat.type == "private")
async def _stop(m: Message):
    o = FAOL.get(m.chat.id)
    if not o:
        return await m.answer("Hozir o‘yin yo‘q. O‘yinlar: /oyin")
    if len(o.C) > 1 and o.egasi != m.from_user.id:
        return await m.answer("Bu xonani uni ochgan odam to‘xtata oladi.")
    for x in o.C:
        await yubor(m.bot, x, "🛑 O‘yin to‘xtatildi.")
    o.v.cancel()


@r.callback_query(F.data.startswith("o:"))
async def _tugma(c: CallbackQuery):
    _, k, x = c.data.split(":", 2)
    o = XONA.get(k)
    if not o:
        return await c.answer("Bu o‘yin tugagan. Yangisi: /oyin", show_alert=True)
    await o.tugma(c, x)


@r.callback_query(F.data.regexp(_TUGMA))
async def _yangi(c: CallbackQuery):
    a, k = c.data.split(":", 1)
    await c.answer()
    if await _kochdi(c.message):
        return
    k = "qoch" if k == "yangi" else k
    await _taniqli(c.from_user)
    n = (await c.bot.me()).username
    if k == "chz" and a in ("gx", "b", "d"):
        o = Changalzor(c.bot, [c.message.chat.id], c.from_user.id, botlar=2 if a == "b" else 0, havolali=a != "b")
        o.mehmon = n
        return o.boshla()
    if k in TUR and a in ("gx", "d"):
        return Jonli(c.bot, c.message.chat.id, c.from_user.id, mehmon=n, tur=k).boshla()
    await c.message.answer(MATN, reply_markup=kb())


@r.message(F.text, F.chat.type == "private", F.func(lambda m: m.chat.id in FAOL))
async def _matn(m: Message):
    """Changalzordagi emoji jazosi uchun. Xabar odatdagidek ARCHHELP bo'limlariga ham o'tadi."""
    if not m.text.startswith("/"):
        await FAOL[m.chat.id].matn(m)
    raise SkipHandler


async def taklif(bot):
    """Yangi o'yin qo'shilganda adminga bir marta sinov tugmasini yuboradi."""
    await asyncio.sleep(60)                                  # o'yinlar boti ulanib olsin
    if MEN["tirik"] or ombor.holat("mehmon_taklif") == "5":
        return
    try:
        await bot.send_message(ADMIN_ID, "🆕 <b>Yangi o‘yinlar qo‘shildi, shu yerning o‘zida o‘ynang!</b>\n\n" + MATN, reply_markup=kb())
        ombor.holat("mehmon_taklif", "5")
    except Exception:
        pass
