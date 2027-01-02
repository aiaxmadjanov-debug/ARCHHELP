"""Majburiy obuna: shaxsiy chatda botdan foydalanish uchun guruhga a'zo bo'lish shart.
Guruhdan CHEK marta chiqqan yoki admin chiqarib yuborgan odam botda ham, guruhda ham bloklanadi; faqat admin ochadi.

Ishlashi uchun bot guruhda admin bo'lib, "foydalanuvchini bloklash" huquqiga ega bo'lishi kerak. OYIN_GURUH bo'sh qo'yilsa, obuna o'chadi."""
import logging
import os
import time

from aiogram import F, Router
from aiogram.filters import CommandObject
from aiogram.types import CallbackQuery, ChatMemberUpdated, Message

from archhelp.sozlama import ADMIN_ID, PORT

from . import ombor
from .asos import IB, KB, MEN, T, e, yubor

r = Router()
GURUH = os.getenv("OYIN_GURUH", "@GameTimeGr").strip()
CHEK, KESH = 3, 600                                          # necha marta chiqsa bloklanadi; a'zolik necha soniya eslab qolinadi
TEKSHIR = "azo:tek"
_kesh, _ogoh, _start = {}, [0.0], {}                         # _start: havola bilan kelgan odam obunadan keyin o'sha joydan davom etadi

OGOH = (f"⚠️ <b>Ogohlantirish</b>\nGuruhdan chiqib ketmang! <b>{CHEK} marta</b> chiqsangiz yoki admin sizni chiqarib yuborsa, botda ham, guruhda ham <b>bloklanasiz</b>. "
        "Blokni faqat admin ocha oladi.")
SORA = f"🔒 <b>Botdan foydalanish uchun guruhimizga a’zo bo‘ling</b>\n\n1. {e(GURUH)} guruhiga qo‘shiling.\n2. «✅ Tekshirish» tugmasini bosing.\n\n{OGOH}"
BLOK = "⛔ Siz bloklangansiz. Botga ham, guruhga ham kira olmaysiz. Blokni faqat admin ocha oladi."


def tugma():
    return KB([IB(text="👥 Guruhga qo‘shilish", url="https://t.me/" + GURUH.lstrip("@"))], [T("✅ Tekshirish", TEKSHIR)])


def soni(uid):
    x = ombor.q("SELECT chiqdi FROM azo WHERE id=?", uid)
    return x[0][0] if x else 0


def _ichida(a):
    return a.status in ("creator", "administrator", "member") or a.status == "restricted" and bool(a.is_member)


def _kirdi(uid):
    ombor.y("INSERT INTO azo(id,holat,chiqdi,oxirgi) VALUES(?,1,0,?) ON CONFLICT(id) DO UPDATE SET holat=1", uid, ombor.hozir())


async def _adminga(bot, t, kb=None):
    """Sozlash xatosini kuniga bir marta bildiradi: odamlar qulflanib qolmaydi."""
    if time.time() - _ogoh[0] > 86400:
        _ogoh[0] = time.time()
        await yubor(bot, ADMIN_ID, t, kb)


async def azomi(bot, u, yangi=False):
    """True - kirsa bo'ladi. Tekshirib bo'lmasa ham True: bot huquqsiz qolsa, o'yinchilar qulflanmaydi."""
    if not GURUH or u.id == ADMIN_ID or not yangi and _kesh.get(u.id, 0) > time.time():
        return True
    try:
        a = await bot.get_chat_member(GURUH, u.id)
    except Exception as x:
        logging.warning("Guruh tekshiruvi ishlamadi: %s", x)
        await _adminga(bot, f"⚠️ {GURUH} obunasini tekshira olmayapman. Meni guruhga <b>admin</b> qiling. Hozircha hamma obunasiz kira oladi.")
        return True
    if _ichida(a):
        if not ombor.q("SELECT 1 FROM azo WHERE id=? AND holat=1", u.id):
            _kirdi(u.id)
        _kesh[u.id] = time.time() + KESH
        return True
    _kesh.pop(u.id, None)
    if ombor.q("SELECT 1 FROM azo WHERE id=? AND holat=1", u.id):      # chiqqani haqidagi xabar yetib kelmagan
        await chiqdi(bot, u)
    return False


# ================================================================ CHIQISH HISOBI VA BLOK
async def chiqdi(bot, u, chiqarildi=False):
    """Guruhdan chiqishni sanaydi. Bitta chiqish ikki marta sanalmaydi."""
    _kesh.pop(u.id, None)
    if not ombor.y("UPDATE azo SET holat=0,chiqdi=chiqdi+1,oxirgi=? WHERE id=? AND holat=1", ombor.hozir(), u.id):
        return
    n = soni(u.id)
    if chiqarildi or n >= CHEK:
        return await blokla(bot, u, "admin guruhdan chiqarib yubordi" if chiqarildi else f"guruhdan {n} marta chiqdi")
    await yubor(bot, u.id, f"⚠️ <b>Siz guruhdan chiqdingiz</b>\n\n{'🟥' * n}{'⬜' * (CHEK - n)}  <b>{n} / {CHEK}</b>\n"
                + (f"Yana {CHEK - n} marta chiqsangiz, " if n < CHEK - 1 else "Bu oxirgi ogohlantirish! Yana bir marta chiqsangiz, ")
                + "botda ham, guruhda ham bloklanasiz. Blokni faqat admin ocha oladi.\n\nBotdan foydalanish uchun guruhga qayting 👇", tugma())


async def guruhdan_yop(bot, uid):
    """Guruhga qayta kira olmasin. Muvaffaqiyatli bo'lsa True."""
    try:
        return bool(await bot.ban_chat_member(GURUH, uid)) if GURUH else False
    except Exception as x:
        logging.warning("Guruhda bloklanmadi %s: %s", uid, x)
        return False


async def blokla(bot, u, sabab):
    if u.id == ADMIN_ID:
        return
    if not ombor.odam(u.id):
        ombor.saqla(u)
    ombor.y("UPDATE odam SET ban=1 WHERE id=?", u.id)
    ok = await guruhdan_yop(bot, u.id)
    await yubor(bot, u.id, BLOK + f"\n\nSabab: {sabab}.")
    from . import panel
    await yubor(bot, ADMIN_ID, f"⛔ <b>Bloklandi</b>\n\n{panel.kim(u.id, u.full_name, u.username)}\n📍 Sabab: {sabab}\n" + ("🔒 Botda va guruhda bloklandi." if ok else f"⚠️ Botda bloklandi, lekin guruhda bloklay olmadim. Menga {e(GURUH)} da «foydalanuvchini bloklash» huquqini bering."),
                KB([panel.A("✅ Blokdan chiqarish", f"ban:{u.id}:0"), panel.A("👤 Sahifasi", f"kim:{u.id}")]))
    if PORT:                                                 # server to'satdan o'chsa ham blok yo'qolmasin
        from . import saqla
        await saqla(bot)


async def och(bot, uid):
    """Admin blokni ochdi: hisob noldan boshlanadi. Guruhda ham ochilsa True."""
    ombor.y("UPDATE odam SET ban=0 WHERE id=?", uid)
    ombor.y("UPDATE azo SET chiqdi=0 WHERE id=?", uid)
    _kesh.pop(uid, None)
    try:
        ok = bool(await bot.unban_chat_member(GURUH, uid, only_if_banned=True)) if GURUH else True
    except Exception as x:
        logging.warning("Guruhda ochilmadi %s: %s", uid, x)
        ok = False
    await yubor(bot, uid, "✅ <b>Admin sizni blokdan chiqardi.</b>\n\n" + (f"Guruhga qayta qo‘shilib, botdan foydalanavering.\n\n{OGOH}" if GURUH else "Botdan foydalanavering."), tugma() if GURUH else None)
    return ok


@r.chat_member(F.chat.username.func(lambda x: bool(GURUH) and (x or "").lower() == GURUH.lstrip("@").lower()))
async def _ozgardi(ev: ChatMemberUpdated):
    u, kim = ev.new_chat_member.user, ev.from_user
    if u.is_bot or u.id == ADMIN_ID or kim.id == MEN["id"]:    # botning o'zi bloklagan yoki ochgan
        return
    oldin, hozir = _ichida(ev.old_chat_member), _ichida(ev.new_chat_member)
    odam, yopiq = kim.id != u.id and not kim.is_bot, ev.new_chat_member.status == "kicked"
    if hozir:
        o = ombor.odam(u.id)
        if o and o["ban"]:
            if not odam or ev.old_chat_member.status != "kicked":      # bloklangan odam qaytib kirib oldi
                await guruhdan_yop(ev.bot, u.id)
                return
            await och(ev.bot, u.id)                          # guruh admini qo'lda qaytardi
        return _kirdi(u.id)
    if oldin:
        if not ombor.q("SELECT 1 FROM azo WHERE id=?", u.id):      # obunadan oldingi a'zo; yozuvi borida chiqish allaqachon sanalgan bo'lishi mumkin
            _kirdi(u.id)
        if yopiq and odam:
            _kirdi(u.id)
        return await chiqdi(ev.bot, u, yopiq and odam)
    if yopiq and odam:                                       # chiqib ketgan odamni admin guruhning qora ro'yxatiga qo'shdi
        return await blokla(ev.bot, u, "admin guruhda blokladi")
    o = ombor.odam(u.id)
    if ev.old_chat_member.status == "kicked" and odam and o and o["ban"]:      # admin guruh sozlamasidan ochdi
        await och(ev.bot, u.id)


# ================================================================ TEKSHIRISH
async def darvoza(ev, bot):
    """Shaxsiy chatdagi xabar yoki tugma: a'zo bo'lmasa, so'rov chiqaradi va False qaytaradi."""
    if isinstance(ev, CallbackQuery) and ev.data == TEKSHIR or await azomi(bot, ev.from_user):
        return True
    o = ombor.odam(ev.from_user.id)
    if o and o["ban"]:                                       # shu tekshiruvning o'zida bloklandi
        return False
    if isinstance(ev, CallbackQuery):
        await ev.answer("🔒 Avval guruhga a’zo bo‘ling!", show_alert=True)
        return False
    if (ev.text or "").startswith("/start "):
        _start[ev.from_user.id] = ev.text[7:].strip()
    await ev.answer(SORA, reply_markup=tugma(), disable_web_page_preview=True)
    return False


@r.callback_query(F.data == TEKSHIR)
async def _tekshir(c: CallbackQuery):
    if not await azomi(c.bot, c.from_user, True):
        return await c.answer("❌ Siz hali guruhda yo‘qsiz. Avval qo‘shiling, keyin tekshiring.", show_alert=True)
    await c.answer("✅ Rahmat!")
    p = _start.pop(c.from_user.id, "")
    if isinstance(c.message, Message):
        from .umumiy import _start as boshla
        try:
            await c.message.edit_text(f"✅ <b>A’zolik tasdiqlandi!</b>\n\n{OGOH}")
        except Exception:
            pass
        await boshla(c.message.model_copy(update={"from_user": c.from_user}).as_(c.bot), CommandObject(command="start", args=p or None))


async def holat_matni(bot):
    """Admin uchun: bot guruhda kerakli huquqlarga egami."""
    if not GURUH:
        return False, "Majburiy obuna o‘chirilgan."
    try:
        a = await bot.get_chat_member(GURUH, MEN["id"])
    except Exception:
        a = None
    if a is None or a.status != "administrator":
        return False, f"⚠️ Bot {GURUH} guruhida <b>admin emas</b>. Guruh → Adminlar → botni qo‘shing va «foydalanuvchini bloklash» huquqini bering. Shunsiz chiqib ketganlarni sanay olmayman."
    if not a.can_restrict_members:
        return False, f"⚠️ Bot {GURUH} guruhida admin, lekin «foydalanuvchini bloklash» huquqi yo‘q. Shu huquqni yoqing."
    return True, "✅ Bot guruhda admin, hamma huquqlari joyida."
