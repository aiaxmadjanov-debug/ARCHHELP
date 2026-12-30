"""O'yinlar boti. ARCHHELP bilan bitta serverda, lekin alohida token va alohida baza bilan ishlaydi.

Yoqish: serverda OYIN_TOKEN o'zgaruvchisiga @BotFather bergan token yoziladi. Token bo'lmasa, bu qism o'chiq turadi."""
import asyncio
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand, BotCommandScopeAllGroupChats, BotCommandScopeAllPrivateChats, BotCommandScopeChat, BufferedInputFile, ErrorEvent, FSInputFile, InputProfilePhotoStatic

from archhelp.sozlama import ADMIN_ID, BOT_TOKEN, PORT

TOKEN = (os.getenv("OYIN_TOKEN") or "").strip()
ZAXIRA = "oyin_zaxira.db"
_h = {"bot": None, "dp": None, "soni": -1, "fon": []}


def yigish():
    from . import panel, umumiy
    dp = Dispatcher()
    dp.message.outer_middleware(umumiy.Yoz())
    dp.callback_query.outer_middleware(umumiy.Yoz())
    dp.include_routers(panel.r, umumiy.r)

    @dp.errors()
    async def xato(ev: ErrorEvent):
        logging.exception("O'yin boti: %s", ev.exception, exc_info=ev.exception)
        return True
    return dp


async def tikla(bot):
    from archhelp.server import qadalgan
    from . import ombor
    p = await qadalgan(bot, ZAXIRA)
    if p:
        fd, yol = tempfile.mkstemp(suffix=".db")
        os.write(fd, (await bot.download(p.document)).read())
        os.close(fd)
        logging.info("O'yin bazasi tiklandi: %s odam", ombor.tikla(yol))
        os.unlink(yol)


async def saqla(bot):
    from . import ombor
    n = ombor.OZGARDI[0]
    if n == _h["soni"]:
        return
    try:
        eski = (await bot.get_chat(ADMIN_ID)).pinned_message
        m = await bot.send_document(ADMIN_ID, BufferedInputFile(ombor.nusxa(), ZAXIRA), caption="💾 O‘yinlar bazasi zaxirasi. Bu xabarni o‘chirmang.", disable_notification=True)
        await bot.pin_chat_message(ADMIN_ID, m.message_id, disable_notification=True)
        _h["soni"] = n
        if eski and eski.document and eski.document.file_name == ZAXIRA:
            await bot.delete_message(ADMIN_ID, eski.message_id)
    except Exception as x:
        logging.warning("O'yin zaxirasi yuborilmadi (admin botga /start bosganmi?): %s", x)


TAVSIF = ("🎮 Do‘stlar bilan jonli 3D o‘yinlar, 16 kishigacha birga!\n\n⚽ Ko‘cha futboli\n🐏 Qo‘chqor jangi\n❄️ Qor jangi\n✊ Tosh-Qaychi-Qog‘oz\n🌴 Changalzor\n\n👥 Yakka yoki jamoa bo‘lib\n😂 O‘yin ichida reaksiyalar\n🎁 Har o‘yinga tanga va sandiq\n\nBoshlash tugmasini bosing 👇")


async def _bezak(bot, u):
    """Tavsifi va rasmi (nomini egasi @BotFather da qo'ygan): faqat bir marta qo'yiladi, keyin @BotFather da o'zgartirilsa tegilmaydi."""
    from . import ombor
    from .asos import MEN
    belgi = f"{u.id}:5"                                      # har bir yangi botga alohida
    if ombor.holat("bezak") == belgi or not MEN["tirik"]:
        return
    soni = 0
    for ish in (lambda: bot.set_my_description(description=TAVSIF), lambda: bot.set_my_short_description(short_description="🎮 Do‘stlar bilan jonli 3D o‘yinlar: futbol, qo‘chqor jangi, qor jangi. 16 kishigacha!"),
                lambda: bot.set_my_profile_photo(photo=InputProfilePhotoStatic(photo=FSInputFile(Path(__file__).with_name("avatar.jpg"))))):
        try:
            await ish()
            soni += 1
        except Exception as x:
            logging.warning("Bot bezagi: %s", x)
    if soni == 3:
        ombor.holat("bezak", belgi)


async def _soat(bot):
    from . import ombor, panel, umumiy
    n = 0
    while True:
        await asyncio.sleep(4)
        n += 1
        try:
            await panel.tushir(bot)
            if n % 15 == 0:
                h = datetime.now(ombor.TZ)
                if h.weekday() == 0 and 10 <= h.hour < 21 and ombor.holat("chempion") != ombor.dushanba():
                    ombor.holat("chempion", ombor.dushanba())
                    await umumiy.chempionlar(bot)
                if h.hour >= panel.HISOBOT_SOAT and ombor.holat("hisobot") != ombor.bugun():
                    ombor.holat("hisobot", ombor.bugun())
                    if panel.yoqiq("kunlik"):
                        await bot.send_message(ADMIN_ID, panel.kunlik())
            if PORT and (n == 30 or n % 450 == 0):           # ishga tushgach 2 daqiqada, keyin har yarim soatda
                await saqla(bot)
        except Exception as x:
            logging.exception("O'yin soati: %s", x)


async def ishga(asosiy):
    """asosiy - ARCHHELP boti: token xato bo'lsa, admin shu orqali biladi."""
    if not TOKEN:
        return logging.info("OYIN_TOKEN yo'q, o'yinlar boti o'chiq")
    if TOKEN == BOT_TOKEN:
        return logging.error("OYIN_TOKEN ARCHHELP tokeni bilan bir xil. Yangi bot tokeni kerak.")
    if PORT:                                                 # yangilanishda eski nusxa zaxirani saqlab o'chib olsin
        await asyncio.sleep(25)
    from . import asos, jonli, ombor
    try:
        bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
        bot.session.middleware(asos.kutish)
        u = await bot.get_me()
    except Exception as x:
        logging.error("O'yinlar boti ulanmadi: %s", x)
        try:
            await asosiy.send_message(ADMIN_ID, "⚠️ O‘yinlar botining tokeni noto‘g‘ri yoki eskirgan. Serverdagi OYIN_TOKEN ni tekshiring.")
        except Exception:
            pass
        return
    asos.MEN.update(username=u.username, id=u.id, oqiydi=bool(u.can_read_all_group_messages), sahifa=bool(u.has_main_web_app))
    jonli.ulash(TOKEN)
    if PORT:
        try:
            await tikla(bot)
        except Exception as x:
            logging.warning("O'yin bazasini tiklab bo'lmadi: %s", x)
    _h["soni"] = ombor.OZGARDI[0]
    await bot.delete_webhook()
    G = [("oyin", "🎮 O‘yinlar"), ("futbol", "⚽ Ko‘cha futboli"), ("qochqor", "🐏 Qo‘chqor jangi"), ("qorjangi", "❄️ Qor jangi"), ("changalzor", "🌴 Changalzor"), ("tqq", "✊ Tosh-Qaychi-Qog‘oz"), ("reyting", "🏆 Reyting"), ("profil", "👤 Profilim"), ("stop", "🛑 O‘yinni to‘xtatish")]
    K = lambda L: [BotCommand(command=a, description=b) for a, b in L]
    muz = False                                              # Telegram muzlatgan bot: o'yinlar ARCHHELP da ochilaveradi
    try:
        await bot.set_my_commands(K(G), scope=BotCommandScopeAllGroupChats())
        await bot.set_my_commands(K([("start", "🎮 Boshlash")] + G + [("yordam", "❓ Yordam")]), scope=BotCommandScopeAllPrivateChats())
    except Exception as x:
        logging.warning("Buyruqlar ro'yxati: %s", x)
        muz = "FROZEN" in str(x).upper()
    asos.MEN["tirik"] = not muz
    await _bezak(bot, u)
    try:
        await bot.set_my_commands(K([("start", "🎮 Boshlash"), ("admin", "👑 Admin panel")] + G + [("yordam", "❓ Yordam")]), scope=BotCommandScopeChat(chat_id=ADMIN_ID))
    except Exception as x:
        logging.warning("Admin buyrug'i: %s", x)
    dp = yigish()
    _h.update(bot=bot, dp=dp)
    _h["fon"].append(asyncio.create_task(_soat(bot)))
    logging.info("O'yinlar boti ishga tushdi: @%s", u.username)
    try:
        await bot.send_message(ADMIN_ID, "✅ O‘yinlar boti ishga tushdi. O‘yinlar: /oyin, hisobot: /admin", disable_notification=True)
    except Exception:
        pass
    await dp.start_polling(bot, handle_signals=False)


async def toxta():
    """Server o'chayotganda: zaxira oladi."""
    if _h["bot"]:
        try:
            await _h["dp"].stop_polling()
        except Exception:
            pass
        if PORT:
            await saqla(_h["bot"])
        from . import asos
        await asyncio.gather(*(asos.yubor(_h["bot"], c, "🔄 Bot yangilanyapti, 1–2 daqiqada qaytadi. Bu o‘yin to‘xtadi, keyin qaytadan boshlang 🙏") for c in list(asos.FAOL)[:30]))
