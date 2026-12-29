"""ARCHHELP Telegram boti. Ishga tushirish: python main.py"""
import asyncio
import logging
import sys
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.types import BotCommand, BotCommandScopeChat, ErrorEvent

from archhelp import admin, ai, baza, bilim, hisob, modellar, oyin, server, shnq, sinov, til, umumiy
from archhelp.sozlama import ADMIN_ID, BOT_TOKEN, DATA_DIR, PORT
import oyinlar

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[
    logging.StreamHandler(sys.stdout), RotatingFileHandler(DATA_DIR / "bot.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")])


def yigish():
    dp = Dispatcher()
    for x in (til.Til(), umumiy.Obuna()):
        dp.message.outer_middleware(x)
        dp.callback_query.outer_middleware(x)
    dp.include_routers(til.r, umumiy.r, admin.r, sinov.r, oyin.r, bilim.r, shnq.r, ai.r, modellar.r, hisob.r, umumiy.oxirgi)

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


async def tirik(port):
    """Server botning ishlab turganini shu manzil orqali tekshiradi."""
    async def j(rd, wr):
        try:
            await asyncio.wait_for(rd.read(1024), 5)
            wr.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%b" % (len(server.BELGI), server.BELGI))
            await wr.drain()
        except Exception:
            pass
        finally:
            wr.close()
    await asyncio.start_server(j, "0.0.0.0", port)
    logging.info("Server porti: %s", port)


async def main():
    if not BOT_TOKEN:
        sys.exit("BOT_TOKEN topilmadi: .env faylini tekshiring.")
    baza.eski_json()
    if PORT:
        await tirik(int(PORT))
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
        dp.shutdown.register(server.saqla)
    try:
        await bot.send_message(ADMIN_ID, "✅ ARCHHELP ishga tushdi" + (f" (server, 24/7: {server.NOMI})" if PORT else " (kompyuter)"), disable_notification=True)
    except Exception:
        pass
    oyin.BOT[0] = u.username
    fon.append(asyncio.create_task(oyin.soat(bot)))
    fon.append(asyncio.create_task(oyinlar.ishga(bot)))      # ikkinchi bot: o'yinlar (OYIN_TOKEN bo'lsa)
    dp.shutdown.register(oyinlar.toxta)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
