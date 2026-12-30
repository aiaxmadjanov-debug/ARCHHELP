"""ARCHHELP Telegram boti. Ishga tushirish: python main.py"""
import asyncio
import logging
import sys
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.types import BotCommand, BotCommandScopeChat, ErrorEvent

from archhelp import admin, ai, baza, bilim, hisob, loyiha, modellar, oyin, server, shnq, sinov, til, umumiy
from archhelp.sozlama import ADMIN_ID, BOT_TOKEN, DATA_DIR, PORT
import oyinlar
from oyinlar import jonli, mehmon

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[
    logging.StreamHandler(sys.stdout), RotatingFileHandler(DATA_DIR / "bot.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")])


def yigish():
    dp = Dispatcher()
    for x in (til.Til(), umumiy.Obuna()):
        dp.message.outer_middleware(x)
        dp.callback_query.outer_middleware(x)
    dp.include_routers(mehmon.r, til.r, umumiy.r, admin.r, sinov.r, oyin.r, loyiha.r, bilim.r, shnq.r, ai.r, modellar.r, hisob.r, umumiy.oxirgi)

    @dp.errors()
    async def xato(ev: ErrorEvent):
        logging.exception("Kutilmagan xato: %s", ev.exception, exc_info=ev.exception)
        m = ev.update.message or (ev.update.callback_query and ev.update.callback_query.message)
        if m:
            try:
                await m.answer("⚠️ Xatolik yuz berdi. /start ni bosib, qayta urinib ko‘ring.")
            except Exception:
                pass
        return True
    return dp


async def main():
    if not BOT_TOKEN:
        sys.exit("BOT_TOKEN topilmadi: .env faylini tekshiring.")
    baza.eski_json()
    if PORT:
        await jonli.server(int(PORT))
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    bot.session.middleware(til.chiqish)
    dp = yigish()
    while True:
        try:
            u = await bot.get_me()
            break
        except TelegramUnauthorizedError:
            sys.exit("BOT_TOKEN noto'g'ri yoki bekor qilingan. @BotFather dan yangisini oling va .env ga yozing.")
        except Exception as x:
            logging.warning("Telegramga ulanib bo'lmadi (%s). 10 soniyadan keyin qayta urinaman.", x)
            await asyncio.sleep(10)
    if PORT and not await server.navbat(bot):
        await asyncio.Event().wait()                         # port ochiq turadi, lekin bot xabarlarini olmaydi
    await bot.delete_webhook()
    B = [BotCommand(command="start", description="Botni ishga tushirish"), BotCommand(command="til", description="Til / Язык / Language"), BotCommand(command="yordam", description="Yordam")]
    await bot.set_my_commands(B)
    try:
        await bot.set_my_commands(B + [BotCommand(command="admin", description="👑 Admin panel")], scope=BotCommandScopeChat(chat_id=ADMIN_ID))
    except Exception as x:
        logging.warning("Admin buyrug'i qo'shilmadi: %s", x)
    logging.info("ARCHHELP ishga tushdi: @%s", u.username)
    fon = [asyncio.create_task(admin.xabarchi(bot))]
    dp.shutdown.register(admin.tushir)
    if PORT:                                                 # faqat serverda
        await server.tikla(bot)
        fon.append(asyncio.create_task(server.zaxirachi(bot)))
        if server.MANZIL:
            fon.append(asyncio.create_task(server.uygoq()))
        dp.shutdown.register(oyinlar.toxta)                  # avval o'yinlar, keyin umumiy zaxira
        dp.shutdown.register(server.saqla)
    try:
        await bot.send_message(ADMIN_ID, "✅ ARCHHELP ishga tushdi" + (f" (server, 24/7: {server.NOMI})" if PORT else " (kompyuter)"), disable_notification=True)
    except Exception:
        pass
    oyin.BOT[0] = u.username
    jonli.ulash(BOT_TOKEN)
    if PORT:
        fon.append(asyncio.create_task(mehmon.taklif(bot)))
    fon.append(asyncio.create_task(oyin.soat(bot)))
    fon.append(asyncio.create_task(oyinlar.ishga(bot)))      # ikkinchi bot: o'yinlar (OYIN_TOKEN bo'lsa)
    if not PORT:
        dp.shutdown.register(oyinlar.toxta)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
