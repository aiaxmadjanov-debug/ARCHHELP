"""Faqat admin uchun: /stats va /xabar (hammaga xabar)."""
import asyncio
from html import escape as e

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import baza
from .sozlama import ADMIN_ID

r = Router()


@r.message(Command("stats"), F.from_user.id == ADMIN_ID)
async def _st(m: Message):
    h = baza.hisobot()
    await m.answer(f"📊 <b>ARCHHELP statistikasi</b>\n\n👥 Jami: {h['jami']} ta\n🆕 Bugun qo‘shilgan: {h['yangi']} ta\n🔥 Bugun faol: {h['bugun']} ta\n📅 7 kunda faol: {h['hafta']} ta"
                   + ("\n\n<b>7 kunda eng ko‘p ishlatilgan:</b>\n" + "\n".join(f"• {e(b)}: {s}" for b, s in h["bolim"]) if h["bolim"] else ""))


@r.message(Command("xabar"), F.from_user.id == ADMIN_ID)
async def _x(m: Message):
    if not m.reply_to_message:
        return await m.answer("📣 Hammaga yuboriladigan xabarni shu yerga yozing (rasm yoki video ham bo‘ladi), keyin o‘sha xabarga javob qilib /xabar deb yozing.")
    await m.reply_to_message.reply(f"📣 Shu xabar {len(baza.idlar())} ta odamga yuborilsinmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
        IB(text="✅ Yuborish", callback_data=f"xabar:{m.reply_to_message.message_id}"), IB(text="❌ Bekor", callback_data="xabar:0")]]))


@r.callback_query(F.data.startswith("xabar:"), F.from_user.id == ADMIN_ID)
async def _y(c: CallbackQuery):
    mid = int(c.data.split(":")[1])
    await c.answer()
    if not mid:
        return await c.message.edit_text("❌ Bekor qilindi.")
    await c.message.edit_text("⏳ Yuborilmoqda...")
    ok = yoq = 0
    for u in baza.idlar():
        for _ in range(2):
            try:
                await c.bot.copy_message(u, c.message.chat.id, mid)
                ok += 1
            except TelegramRetryAfter as x:
                await asyncio.sleep(x.retry_after + 1)
                continue
            except TelegramForbiddenError:
                baza.ochir(u)
                yoq += 1
            except Exception:
                yoq += 1
            break
        await asyncio.sleep(.05)
    await c.message.answer(f"✅ Yuborildi: {ok} ta\n🚫 Yetib bormadi: {yoq} ta")
