"""Jonli o'yinlarni ARCHHELP boti orqali ham ochish: /oyin buyrug'i va do'st havolasi."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from archhelp.sozlama import ADMIN_ID

from .asos import KB, OYIN, T, XONA
from .jonli import TUR, Jonli, tugma

r = Router()
MATN = "🎮 <b>Do‘stlar bilan jonli 3D o‘yinlar</b>\n\n🐏 <b>Qo‘chqor jangi</b>: raqiblarni kallalab tog‘dan tushiring.\n❄️ <b>Qor jangi</b>: qor otib raqiblarni qorboboga aylantiring.\n\n👆 Barmoqni suring: yuguradi\n💥 Qo‘yib yuboring: zarba beradi"
kb = lambda: KB(*([tugma(f"{TUR[k][2]} Botlarga qarshi", yakka=True, tur=k), T(f"{TUR[k][2]} Do‘stlar bilan", f"gx:{k}")] for k in TUR))


def bizniki(ev):
    """Shu xabarlar til va obuna so'ralmasdan o'tadi."""
    if isinstance(ev, CallbackQuery):
        return (ev.data or "").startswith("gx:")
    return (ev.text or "").startswith(("/start qoch_", "/start qor_", "/oyin"))


@r.message(CommandStart(deep_link=True, magic=F.args.regexp(r"^(qoch|qor)_")), F.chat.type == "private")
async def _kir(m: Message, command: CommandObject):
    tur, k = command.args.split("_", 1)
    if not isinstance(XONA.get(k), Jonli):
        return await m.answer("⌛ Bu maydon yopilgan. Yangisini oching 👇", reply_markup=kb())
    await m.answer(f"<b>{OYIN[tur]}</b>\n\nMaydon tayyor, sizni kutishyapti!", reply_markup=KB([tugma(TUR[tur][2] + " Maydonga kirish", k, tur=tur)]))


@r.message(Command("oyin"), F.chat.type == "private")
async def _oyin(m: Message):
    await m.answer(MATN, reply_markup=kb())


@r.callback_query(F.data.in_({f"gx:{k}" for k in (*TUR, "yangi")}))
async def _yangi(c: CallbackQuery):
    await c.answer()
    Jonli(c.bot, c.message.chat.id, c.from_user.id, mehmon=(await c.bot.me()).username, tur=c.data[3:] if c.data[3:] in TUR else "qoch").boshla()


async def taklif(bot):
    """Yangi o'yin qo'shilganda adminga bir marta sinov tugmasini yuboradi."""
    from . import ombor
    if ombor.holat("mehmon_taklif") == "2":
        return
    try:
        await bot.send_message(ADMIN_ID, "🎮 <b>O‘yin tayyor, shu yerning o‘zida o‘ynab ko‘ring!</b>\n\n" + MATN, reply_markup=kb())
        ombor.holat("mehmon_taklif", "2")
    except Exception:
        pass
