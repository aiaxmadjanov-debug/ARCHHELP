"""Bepul serverda 24/7 ishlash uchun: uyg'oq turish va foydalanuvchilar bazasini saqlab qolish.

Bepul serverning diski har qayta ishga tushganda tozalanadi. Shuning uchun baza nusxasi adminning bot bilan
chatida qadab (pin) qo'yiladi va bot ishga tushganda o'sha yerdan tiklanadi."""
import asyncio
import logging
import os
import sqlite3
import tempfile

import aiohttp
from aiogram.types import BufferedInputFile

from . import baza
from .sozlama import ADMIN_ID, ADMINLAR

NOM = "archhelp_zaxira.db"
MANZIL = os.getenv("RENDER_EXTERNAL_URL")
ASOSIY = os.getenv("ASOSIY_SERVER", "https://archhelp.onrender.com").rstrip("/")
BELGI = b"ARCHHELP bot ishlayapti"                       # serverning brauzerdagi javobi
NOMI = (MANZIL or os.getenv("RAILWAY_PUBLIC_DOMAIN") or os.uname().nodename if hasattr(os, "uname") else "").replace("https://", "")
_oxirgi = [None]
_pin = [None]


async def qadalgan(bot, nom):
    """Admin chatida qadab qo'yilgan zaxira xabari (topilmasa None)."""
    for a in ADMINLAR:
        try:
            p = (await bot.get_chat(a)).pinned_message
        except Exception as x:
            logging.warning("%s chati ochilmadi: %s", a, x)
            continue
        if p and p.document and p.document.file_name == nom:
            return p


async def fayldan(bot, hujjat):
    """Admin yuborgan zaxira faylining vaqtinchalik nusxasi. Fayl baza bo'lmasa None."""
    if (hujjat.file_size or 0) > 19_000_000:
        return None
    b = (await bot.download(hujjat)).read()
    if not b.startswith(b"SQLite format 3"):
        return None
    fd, yol = tempfile.mkstemp(suffix=".db")
    os.write(fd, b)
    os.close(fd)
    return yol


async def tikla(bot, birlashtir=False):
    try:
        p = await qadalgan(bot, NOM)
        if not p:
            return logging.info("Zaxira topilmadi, baza noldan boshlanadi")
        if birlashtir and p.message_id == _pin[0]:
            return
        b = (await bot.download(p.document)).read()
        fd, yol = tempfile.mkstemp(suffix=".db")
        os.write(fd, b); os.close(fd)
        n = baza.qosh_fayldan(yol, birlashtir)
        _pin[0] = p.message_id
        os.unlink(yol)
        if not birlashtir:
            _oxirgi[0] = baza.belgi()
        logging.info("Zaxiradan tiklandi: %s foydalanuvchi", n)
    except Exception as x:
        logging.warning("Zaxirani tiklab bo'lmadi: %s", x)


async def saqla(bot):
    if baza.belgi() == _oxirgi[0]:
        return
    try:
        b, h = baza.nusxa(), baza.belgi()
        eski = (await bot.get_chat(ADMIN_ID)).pinned_message
        m = await bot.send_document(ADMIN_ID, BufferedInputFile(b, NOM), caption="💾 Foydalanuvchilar bazasi zaxirasi. Bu xabarni o‘chirmang.", disable_notification=True)
        await bot.pin_chat_message(ADMIN_ID, m.message_id, disable_notification=True)
        _oxirgi[0], _pin[0] = h, m.message_id
        if eski and eski.document and eski.document.file_name == NOM:
            await bot.delete_message(ADMIN_ID, eski.message_id)
    except Exception as x:
        logging.warning("Zaxira yuborilmadi (admin botga /start bosganmi?): %s", x)


async def zaxirachi(bot):
    await asyncio.sleep(120)
    await tikla(bot, birlashtir=True)                        # yangilanish paytida eski nusxa o'chayotib yuborgan oxirgi zaxira
    while True:
        await saqla(bot)
        await asyncio.sleep(3600)


async def uygoq():
    """Render bepul xizmati 15 daqiqa so'rov kelmasa uxlaydi, shuning uchun o'z manzilini chaqirib turamiz."""
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as s:
        while True:
            await asyncio.sleep(600)
            try:
                async with s.get(MANZIL) as r:
                    await r.read()
            except Exception as x:
                logging.warning("Uyg'otish so'rovi: %s", x)


async def asosiy_tirikmi():
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as s, s.get(ASOSIY) as r:
            return BELGI in await r.read()
    except Exception:
        return False


async def navbat(bot, sinov=15, oraliq=20):
    """Bitta bot ikki serverda birga ishlasa, javoblar aralashib ketadi. Asosiysi ishlayotgan bo'lsa, bu nusxa botga ulanmaydi."""
    if not MANZIL or MANZIL.rstrip("/") == ASOSIY:
        return True
    for i in range(sinov):
        if await asosiy_tirikmi():
            logging.warning("Asosiy server ishlayapti (%s). Bu nusxa (%s) kutish holatida.", ASOSIY, NOMI)
            try:
                await bot.send_message(ADMIN_ID, f"ℹ️ Ikkinchi server topildi: {NOMI}\nU kutish holatiga o‘tdi, botga asosiy server javob beradi. Uni Render’da o‘chirib qo‘ysangiz bo‘ladi.", disable_notification=True)
            except Exception:
                pass
            return False
        await asyncio.sleep(oraliq)
    return True
