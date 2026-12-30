"""Jonli o'yinlarni ARCHHELP boti orqali ham ochish: /oyin buyrug'i va do'st havolasi."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from archhelp.sozlama import ADMIN_ID

from .asos import KB, T, XONA
from .jonli import Jonli, tugma

r = Router()
MATN = ("🐏 <b>Qo‘chqor jangi</b>\n\nRaqiblarni kallalab tog‘dan tushiring, oxirgi qolgan yutadi!\n\n👆 Barmoqni suring: yuguradi\n💥 Qo‘yib yuboring: kalla uradi\n🥕 sabzi ulkan qiladi, 🔔 qo‘ng‘iroq hammani uloqtiradi")
kb = lambda: KB([tugma("🐏 Botlarga qarshi", yakka=True)], [T("👥 Do‘stlar bilan", "gx:yangi")])


def bizniki(ev):
    """Shu xabarlar til va obuna so'ralmasdan o'tadi."""
    if isinstance(ev, CallbackQuery):
        return (ev.data or "").startswith("gx:")
    return (ev.text or "").startswith(("/start qoch_", "/oyin"))


@r.message(CommandStart(deep_link=True, magic=F.args.startswith("qoch_")), F.chat.type == "private")
async def _kir(m: Message, command: CommandObject):
    k = command.args[5:]
    if not isinstance(XONA.get(k), Jonli):
        return await m.answer("⌛ Bu maydon yopilgan. Yangisini oching 👇", reply_markup=kb())
    await m.answer("🐏 <b>Qo‘chqor jangi</b>\n\nMaydon tayyor, sizni kutishyapti!", reply_markup=KB([tugma("🐏 Maydonga kirish", k)]))


@r.message(Command("oyin"), F.chat.type == "private")
async def _oyin(m: Message):
    await m.answer(MATN, reply_markup=kb())


@r.callback_query(F.data == "gx:yangi")
async def _yangi(c: CallbackQuery):
    await c.answer()
    Jonli(c.bot, c.message.chat.id, c.from_user.id, mehmon=(await c.bot.me()).username).boshla()


async def taklif(bot):
    """Yangi o'yin qo'shilganda adminga bir marta sinov tugmasini yuboradi."""
    from . import ombor
    if ombor.holat("mehmon_taklif") == "1":
        return
    try:
        await bot.send_message(ADMIN_ID, "🎮 <b>O‘yin tayyor, shu yerning o‘zida o‘ynab ko‘ring!</b>\n\n" + MATN, reply_markup=kb())
        ombor.holat("mehmon_taklif", "1")
    except Exception:
        pass
