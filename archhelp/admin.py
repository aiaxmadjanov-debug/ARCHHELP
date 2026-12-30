"""Admin panel. Faqat ADMIN_ID ko'radi: hisobot, odamlar, xabar yuborish, kelgan-ketganlar haqida xabarnoma."""
import asyncio
import csv
import io
import logging
import os
import time
from datetime import datetime, timedelta
from functools import partial
from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, ChatMemberUpdated, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import baza, menyu, til
from .sozlama import ADMIN_ID, GEMINI_API_KEY, KANAL, OPENAI_API_KEY

e = partial(escape, quote=False)
r = Router()
r.message.filter(F.from_user.id == ADMIN_ID)
r.callback_query.filter(F.from_user.id == ADMIN_ID)
HISOBOT_SOAT = 21                                            # kunlik hisobot vaqti (Toshkent)
BOSHLANDI = time.time()
BAYROQ = {"uz": "🇺🇿", "ru": "🇷🇺", "en": "🇬🇧"}
KB = lambda *q: InlineKeyboardMarkup(inline_keyboard=[x for x in q if x])
T = lambda t, d: IB(text=t, callback_data="ad:" + d)
ORQA = [T("⬅️ Admin panel", "bosh")]
BEKOR = KB([T("❌ Bekor qilish", "bekor")])
_kun = lambda k=0: (datetime.now(baza.TZ) - timedelta(days=k)).strftime("%Y-%m-%d")
_dm = lambda s: ".".join(reversed(s[5:10].split("-")))


class Ad(StatesGroup):
    xabar = State()
    qidir = State()
    yoz = State()


def yoqiq(k):
    return baza.holat("ad_" + k) != "0"


# ================================================================ KELDI / KETDI XABARNOMASI
_NAV = []


def kim(uid, ism, username=None):
    t = " ".join((ism or "").split())[:40]
    return f'<a href="tg://user?id={uid}">{e(t) or "Ismsiz"}</a>' + (f" (@{username})" if username else "")


def xabarla(tur, u, manba=None):
    """Navbatga qo'yadi, shuning uchun foydalanuvchiga javob kechikmaydi."""
    if tur and u.id != ADMIN_ID:
        _NAV.append((tur, u.id, u.full_name, u.username, manba, datetime.now(baza.TZ).strftime("%H:%M")))


_BELGI = {"keldi": "🟢 <b>Yangi odam qo‘shildi</b>", "qaytdi": "🔵 <b>Qaytib keldi</b>", "ketdi": "🔴 <b>Botdan chiqib ketdi</b>"}


def _xabar_matni(L):
    s, b = baza.umumiy_son(), baza.sonlar(_kun())
    ox = f"\n\n👥 Hozir botda: <b>{s['faol']}</b> ta\n📅 Bugun: +{b['keldi'] + b['qaytdi']} / −{b['ketdi']}"
    if len(L) == 1:
        tur, uid, ism, un, manba, v = L[0]
        t = f"{_BELGI[tur]}\n\n👤 {kim(uid, ism, un)}\n🕐 {v}"
        if manba:
            t += "\n🔗 " + ("Bellashuv havolasi orqali" if manba.startswith("d_") else "Sertifikat QR kodi orqali")
        o = baza.odam(uid)
        if tur == "ketdi" and o and o["kelgan"]:
            n = (datetime.now(baza.TZ).date() - datetime.strptime(o["kelgan"][:10], "%Y-%m-%d").date()).days
            t += f"\n⏳ Botda bo‘lgan vaqti: {f'{n} kun' if n else '1 kundan kam'}"
        return t + ox
    return "👥 <b>Kelgan va ketganlar</b>\n\n" + "\n".join(f"{_BELGI[x[0]][0]} {x[5]}  {kim(*x[1:4])}" for x in L) + "\n\n🟢 keldi  🔵 qaytdi  🔴 ketdi" + ox


async def tushir(bot):
    while _NAV:
        L = _NAV[:20]
        del _NAV[:20]
        if yoqiq("harakat"):
            til.TIL.set("uz")
            for _ in range(2):
                try:
                    await bot.send_message(ADMIN_ID, _xabar_matni(L), disable_web_page_preview=True)
                except TelegramRetryAfter as x:
                    await asyncio.sleep(x.retry_after + 1)
                    continue
                except Exception as x:
                    logging.warning("Adminga xabar bormadi: %s", x)
                break


async def xabarchi(bot):
    while True:                                              # birdaniga ko'p odam kelsa, bitta xabarga jamlanadi
        await asyncio.sleep(3)
        await tushir(bot)


@r.my_chat_member(F.chat.type == "private")
async def _holat(ev: ChatMemberUpdated):
    """Telegram odam botni to'xtatganda yoki qayta yoqqanda xabar beradi."""
    if ev.new_chat_member.status == "kicked":
        if baza.ochir(ev.from_user.id) or not baza.odam(ev.from_user.id):
            xabarla("ketdi", ev.from_user)
    elif ev.new_chat_member.status == "member" and baza.odam(ev.from_user.id):
        xabarla(baza.saqla(ev.from_user), ev.from_user)


# ================================================================ PANEL
def bosh():
    s, b = baza.umumiy_son(), baza.sonlar(_kun())
    return (f"👑 <b>Admin panel</b>\n\n👥 Botda: <b>{s['faol']}</b> ta\n🟢 Bugun qo‘shildi: {b['keldi']} ta\n🔴 Bugun chiqib ketdi: {b['ketdi']} ta\n🔥 Bugun ishlatdi: {b['kirdi']} ta",
            KB([T("📊 Hisobot", "hisob:0"), T("👥 Odamlar", "odam:0:0")], [T("📣 Xabar yuborish", "xabar"), T("🔎 Odam qidirish", "qidir")],
               [T("📝 Test va o‘yinlar", "test"), T("🔔 Xabarnomalar", "sozla")], [T("📄 Ro‘yxat (Excel)", "csv"), T("💾 Zaxira olish", "zaxira")], [T("🖥 Server holati", "server")]))


async def koz(c, t, k):
    try:
        await c.message.edit_text(t, reply_markup=k, disable_web_page_preview=True)
    except Exception as x:
        if "not modified" not in str(x):
            await c.message.answer(t, reply_markup=k, disable_web_page_preview=True)


@r.message(Command("admin"))
@r.message(F.text == "👑 Admin panel")
async def _panel(m: Message, state: FSMContext):
    await state.clear()
    t, k = bosh()
    await m.answer(t, reply_markup=k)


@r.callback_query(F.data.in_({"ad:bosh", "ad:bekor"}))
async def _bosh(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer("Bekor qilindi" if c.data == "ad:bekor" else None)
    await koz(c, *bosh())


# ---------------- hisobot
def hisobot(n):
    """n: 0 bugun, 7 yoki 30 kun."""
    dan = _kun(max(n - 1, 0))
    s, b = baza.umumiy_son(), baza.sonlar(dan)
    t = (f"📊 <b>Hisobot: {'bugun' if not n else f'oxirgi {n} kun'}</b>\n\n🟢 Qo‘shildi: <b>{b['keldi']}</b> ta\n🔵 Qaytib keldi: {b['qaytdi']} ta\n🔴 Chiqib ketdi: <b>{b['ketdi']}</b> ta\n🔥 Botni ishlatdi: {b['kirdi']} ta\n"
         f"📝 Ishlangan testlar: {b['test']} ta\n\n👥 Hozir botda: <b>{s['faol']}</b> ta\n📁 Shu paytgacha jami: {s['jami']} ta\n"
         + "🌐 " + "   ".join(f"{BAYROQ.get(k, '❔')} {v}" for k, v in sorted(s["til"].items(), key=lambda x: -x[1])))
    if n:
        W = [(_kun(i), baza.sonlar(_kun(i), _kun(i - 1) if i else "9999")) for i in range(min(n, 14) - 1, -1, -1)]
        m = max(max(x["keldi"] for _, x in W), 1)
        t += "\n\n<b>Kunlar bo‘yicha</b>" + (" (oxirgi 14 kun)" if n > 14 else "") + "\n<code>" + "\n".join(f"{_dm(k)} {'█' * round(8 * x['keldi'] / m):<8} +{x['keldi']} −{x['ketdi']}" for k, x in W) + "</code>"
    B = baza.bolimlar(dan)
    return t + ("\n\n<b>Eng ko‘p ochilgan bo‘limlar</b>\n" + "\n".join(f"• {e(x)}: {y}" for x, y in B) if B else "")


def kunlik(s):
    b = baza.sonlar(s)
    k = (datetime.strptime(s, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    o, j = baza.sonlar(k, s), baza.umumiy_son()
    Y = [x for x in baza.odamlar() if x[4][:10] == s]
    t = (f"📊 <b>Kunlik hisobot</b>  •  {_dm(s)}.{s[:4]}\n\n🟢 Qo‘shildi: <b>{b['keldi']}</b> ta (kecha {o['keldi']})\n🔵 Qaytib keldi: {b['qaytdi']} ta\n🔴 Chiqib ketdi: <b>{b['ketdi']}</b> ta (kecha {o['ketdi']})\n"
         f"🔥 Botni ishlatdi: {b['kirdi']} ta\n📝 Ishlangan testlar: {b['test']} ta\n\n👥 Hozir botda: <b>{j['faol']}</b> ta")
    if Y:
        t += "\n\n<b>Bugun kelganlar</b>\n" + "\n".join("• " + kim(x[0], x[1], x[2]) for x in Y[:15]) + (f"\n… va yana {len(Y) - 15} ta" if len(Y) > 15 else "")
    B = baza.bolimlar(s, 3)
    return t + ("\n\n<b>Eng ko‘p ochilgan bo‘limlar</b>\n" + "\n".join(f"• {e(x)}: {y}" for x, y in B) if B else "")


@r.message(Command("stats"))
async def _st(m: Message):
    await m.answer(hisobot(7), reply_markup=_hk(7))


def _hk(n):
    return KB([T(("• " if n == x else "") + y, f"hisob:{x}") for x, y in ((0, "Bugun"), (7, "7 kun"), (30, "30 kun"))], ORQA)


@r.callback_query(F.data.startswith("ad:hisob:"))
async def _hisob(c: CallbackQuery):
    await c.answer()
    n = int(c.data[9:])
    await koz(c, hisobot(n), _hk(n))


# ---------------- odamlar
SAHIFA = 8


@r.callback_query(F.data.startswith("ad:odam:"))
async def _odamlar(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    _, _, k, s = c.data.split(":")
    k = int(k)
    L = baza.odamlar(k == 1)
    b = max((len(L) - 1) // SAHIFA, 0)
    s = min(int(s), b)
    J = L[s * SAHIFA:(s + 1) * SAHIFA]
    t = f"👥 <b>{'Chiqib ketganlar' if k else 'Odamlar'}</b>: {len(L)} ta" + ("\n\nYangi kelganlar yuqorida. Batafsil ko‘rish uchun ismini bosing." if L and not k else "\n\nHali hech kim yo‘q." if not L else "")
    Q = [[T(f"{'🟢' if x[3] else '🔴'} {' '.join((x[1] or 'Ismsiz').split())[:26] or 'Ismsiz'}  {_dm(x[4]) if x[4] else ''}".strip(), f"kim:{x[0]}")] for x in J]
    nav = ([T("◀️", f"odam:{k}:{s - 1}")] if s else []) + ([T(f"{s + 1} / {b + 1}", f"odam:{k}:{s}")] if b else []) + ([T("▶️", f"odam:{k}:{s + 1}")] if s < b else [])
    await koz(c, t, KB(*Q, nav, [T("👥 Hammasi" if k else "🔴 Chiqib ketganlar", f"odam:{1 - k}:0"), T("🔎 Qidirish", "qidir")], ORQA))


def karta(uid):
    o = baza.odam(uid)
    if not o:
        return "Bu odam bazada topilmadi.", KB(ORQA)
    h, S = baza.test_hisob(uid), baza.sert_ol(uid=uid)
    f = lambda s: f"{_dm(s)}.{s[:4]}{s[10:]}" if s else "noma’lum"
    t = (f"👤 <b>{kim(uid, o['ism'], o['username'])}</b>\n\n🆔 <code>{uid}</code>\n🌐 {BAYROQ.get(o['til'], 'til tanlanmagan')}\n📅 Qo‘shilgan: {f(o['kelgan'])}\n🕐 Oxirgi marta: {f(o['oxirgi'])}\n"
         f"{'⛔ Bloklangan' if o['ban'] else '🟢 Botda' if o['faol'] else '🔴 Chiqib ketgan'}\n\n📝 Testlar: {f'''{h['soni']} ta, o‘rtacha {h['urta']}%''' if h else 'ishlamagan'}\n🎓 Sertifikatlar: {len(S)} ta")
    q = [] if uid == ADMIN_ID else ([T("✉️ Xabar yozish", f"yoz:{uid}")] if o["faol"] else []) + [T("✅ Blokdan chiqarish" if o["ban"] else "⛔ Bloklash", f"ban:{uid}:{0 if o['ban'] else 1}")]
    return t, KB(q, [T("👥 Odamlar", "odam:0:0")], ORQA)


@r.callback_query(F.data.startswith("ad:kim:"))
async def _kim(c: CallbackQuery):
    await c.answer()
    await koz(c, *karta(int(c.data[7:])))


@r.callback_query(F.data.startswith("ad:ban:"))
async def _ban(c: CallbackQuery):
    _, _, u, b = c.data.split(":")
    if int(u) == ADMIN_ID:
        return await c.answer("O‘zingizni bloklab bo‘lmaydi.", show_alert=True)
    baza.ban_yoz(int(u), b == "1")
    await c.answer("⛔ Bloklandi. Bot unga javob bermaydi." if b == "1" else "✅ Blokdan chiqarildi.", show_alert=True)
    await koz(c, *karta(int(u)))


@r.callback_query(F.data == "ad:qidir")
async def _qs(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Ad.qidir)
    await koz(c, "🔎 Odamning ismini, @username yoki ID raqamini yozing:", BEKOR)


_ERKIN = (~F.text.in_(menyu.CHIQISH), ~F.text.startswith("/"))


@r.message(Ad.qidir, F.text, *_ERKIN)
async def _qidir(m: Message, state: FSMContext):
    q = m.text.strip().lstrip("@").lower()
    L = [x for x in baza.odamlar() if q == str(x[0]) or q in (x[1] or "").lower() or q in (x[2] or "").lower()]
    if len(L) == 1:
        await state.clear()
        t, k = karta(L[0][0])
        return await m.answer(t, reply_markup=k, disable_web_page_preview=True)
    if not L:
        return await m.answer("Topilmadi. Boshqacha yozib ko‘ring.", reply_markup=BEKOR)
    await state.clear()
    await m.answer(f"🔎 Topildi: {len(L)} ta" + (" (birinchi 15 tasi)" if len(L) > 15 else ""), reply_markup=KB(*[[T(f"{'🟢' if x[3] else '🔴'} {(x[1] or 'Ismsiz')[:26]}" + (f"  @{x[2]}" if x[2] else ""), f"kim:{x[0]}")] for x in L[:15]], ORQA))


@r.callback_query(F.data.startswith("ad:yoz:"))
async def _yoz(c: CallbackQuery, state: FSMContext):
    await c.answer()
    u = int(c.data[7:])
    await state.set_state(Ad.yoz)
    await state.set_data({"u": u})
    o = baza.odam(u)
    await koz(c, f"✉️ {kim(u, o and o['ism'])} uchun xabarni yozing. Rasm, video yoki fayl ham bo‘ladi. Yozishingiz bilan yuboriladi.", BEKOR)


# ---------------- hammaga xabar
@r.callback_query(F.data == "ad:xabar")
async def _xs(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Ad.xabar)
    await koz(c, "📣 <b>Xabar yuborish</b>\n\nHammaga yuboriladigan xabarni yozing. Rasm, video yoki fayl ham bo‘ladi. Yuborishdan oldin sizdan tasdiq so‘rayman.", BEKOR)


async def _tasdiq(m, asl):
    n = {t: len([x for x in baza.idlar(t) if x != ADMIN_ID]) for t in (None, "uz", "ru", "en")}
    await asl.reply("👆 Shu xabar kimga yuborilsin?", reply_markup=KB([T(f"👥 Hammaga ({n[None]})", f"yub:{asl.message_id}:hamma")], [T(f"{BAYROQ[t]} {n[t]}", f"yub:{asl.message_id}:{t}") for t in BAYROQ if n[t]], [T("❌ Bekor qilish", "bekor")]))


@r.message(Command("xabar"))
async def _x(m: Message, state: FSMContext):
    if m.reply_to_message:
        return await _tasdiq(m, m.reply_to_message)
    await state.set_state(Ad.xabar)
    await m.answer("📣 Hammaga yuboriladigan xabarni yozing:", reply_markup=BEKOR)


def _boshqa(m):
    return not m.text or not (m.text in menyu.CHIQISH or m.text.startswith("/"))


@r.message(Ad.xabar, _boshqa)
async def _xabar(m: Message, state: FSMContext):
    await state.clear()
    await _tasdiq(m, m)


@r.message(Ad.yoz, _boshqa)
async def _yubor(m: Message, state: FSMContext):
    u = (await state.get_data())["u"]
    await state.clear()
    til.TIL.set(baza.til(u) or "uz")
    try:
        await m.bot.send_message(u, "📩 <b>ARCHHELP adminidan xabar:</b>")
        await m.bot.copy_message(u, m.chat.id, m.message_id)
        t = "✅ Yuborildi."
    except TelegramForbiddenError:
        baza.ochir(u)
        t = "🔴 Yetib bormadi: bu odam botni to‘xtatgan."
    except Exception as x:
        t = f"❌ Yuborilmadi: {e(str(x)[:200])}"
    til.TIL.set("uz")
    await m.answer(t, reply_markup=KB([T("👤 Odam sahifasi", f"kim:{u}")], ORQA))


_YUB = set()


@r.callback_query(F.data.startswith("ad:yub:"))
async def _y(c: CallbackQuery):
    _, _, mid, kimga = c.data.split(":")
    if mid in _YUB:                                          # tugma ikki marta bosilsa, xabar ikki marta ketmaydi
        return await c.answer("Bu xabar yuborilgan.", show_alert=True)
    _YUB.add(mid)
    await c.answer()
    U = [x for x in baza.idlar(None if kimga == "hamma" else kimga) if x != ADMIN_ID]
    await koz(c, f"⏳ Yuborilmoqda: 0 / {len(U)}", None)
    ok = yoq = 0
    for i, u in enumerate(U, 1):
        for urin in range(3):
            try:
                await c.bot.copy_message(u, c.message.chat.id, int(mid))
                ok += 1
            except TelegramRetryAfter as x:
                if urin < 2:
                    await asyncio.sleep(x.retry_after + 1)
                    continue
                yoq += 1
            except TelegramForbiddenError:
                baza.ochir(u)
                yoq += 1
            except Exception as x:
                logging.warning("Xabar bormadi %s: %s", u, x)
                yoq += 1
            break
        if i % 100 == 0:
            await koz(c, f"⏳ Yuborilmoqda: {i} / {len(U)}", None)
        await asyncio.sleep(.05)
    await koz(c, f"✅ Yuborildi: {ok} ta\n🔴 Yetib bormadi: {yoq} ta" + ("\n\nYetib bormaganlar botni to‘xtatgan odamlar, ular «chiqib ketganlar» ro‘yxatiga o‘tdi." if yoq else ""), KB(ORQA))


# ---------------- test, xabarnoma, fayl, server
@r.callback_query(F.data == "ad:test")
async def _test(c: CallbackQuery):
    await c.answer()
    s, M = baza.umumiy_son(), baza.test_mavzular()
    t = (f"📝 <b>Test va o‘yinlar</b>\n\nIshlangan testlar: <b>{s['test']}</b> ta, qatnashgan: {s['testchi']} kishi\n⚔️ Bellashuvlar: {s['duel']} ta, tugatgan: {s['duel_n']} kishi\n🎓 Berilgan sertifikatlar: {s['sert']} ta\n"
         f"🔔 Kun savoliga yozilganlar: {s['eslat']} kishi")
    if M:
        t += "\n\n<b>Mavzular</b> (test soni, o‘rtacha natija)\n" + "\n".join(f"• {e(x)}: {y} ta, {z:.0f}%" for x, y, z in M)
    R = baza.reyting(baza.hafta_boshi())
    if R:
        t += "\n\n🏅 <b>Shu hafta yetakchilari</b>\n" + "\n".join(f"{i}. {kim(x[0], x[1])}: {x[2]}" for i, x in enumerate(R[:5], 1))
    await koz(c, t, KB(ORQA))


def _soz():
    a, b = yoqiq("harakat"), yoqiq("kunlik")
    return (f"🔔 <b>Xabarnomalar</b>\n\n👤 Har bir kelgan va ketgan odam haqida darhol xabar: <b>{'yoqilgan' if a else 'o‘chirilgan'}</b>\n📊 Kunlik hisobot, har kuni {HISOBOT_SOAT}:00 da: <b>{'yoqilgan' if b else 'o‘chirilgan'}</b>",
            KB([T(("🔕 O‘chirish" if a else "🔔 Yoqish") + ": keldi / ketdi", "al:harakat")], [T(("🔕 O‘chirish" if b else "🔔 Yoqish") + ": kunlik hisobot", "al:kunlik")], ORQA))


@r.callback_query(F.data == "ad:sozla")
async def _sozla(c: CallbackQuery):
    await c.answer()
    await koz(c, *_soz())


@r.callback_query(F.data.in_({"ad:al:harakat", "ad:al:kunlik"}))
async def _al(c: CallbackQuery):
    k = c.data[6:]
    baza.holat("ad_" + k, "0" if yoqiq(k) else "1")
    await c.answer("✅")
    await koz(c, *_soz())


def ruyxat():
    f = io.StringIO()
    w = csv.writer(f, delimiter=";")
    w.writerow(["ID", "Ism", "Username", "Til", "Qo'shilgan", "Oxirgi marta", "Holati", "Testlar", "Sertifikatlar"])
    toza = lambda s: "'" + s if s[:1] in ("=", "+", "-", "@", "\t") else s           # Excel ismni formula deb o'qimasin
    for i, ism, un, t, k, o, faol, ban, te, se in baza.jadval():
        w.writerow([i, toza(ism or ""), un or "", t or "", k, o, "bloklangan" if ban else "botda" if faol else "chiqib ketgan", te, se])
    return f.getvalue().encode("utf-8-sig")


@r.callback_query(F.data == "ad:csv")
async def _csv(c: CallbackQuery):
    await c.answer("⏳")
    await c.message.answer_document(BufferedInputFile(ruyxat(), f"archhelp_odamlar_{_kun()}.csv"), caption="📄 Foydalanuvchilar ro‘yxati. Excel’da ochiladi. Ichida odamlarning ma’lumoti bor, boshqalarga bermang.")


@r.message(F.document.file_name.startswith("archhelp_zaxira"))
async def _fayldan(m: Message):
    """Bot boshqa akkauntga ko'chganda: eski botdagi zaxira faylini admin shu yerga yuboradi."""
    from . import server
    try:
        yol = await server.fayldan(m.bot, m.document)
        n = baza.qosh_fayldan(yol, True) if yol else None
        if yol:
            os.unlink(yol)
    except Exception as x:
        logging.exception("Zaxira faylidan tiklash: %s", x)
        n = None
    await m.answer("❌ Bu fayldan tiklab bo‘lmadi. <b>archhelp_zaxira.db</b> faylini o‘zgartirmasdan yuboring." if n is None else f"✅ Ma’lumotlar tiklandi. Foydalanuvchilar: <b>{len(baza.idlar(None))}</b> ta.")


@r.callback_query(F.data == "ad:zaxira")
async def _zaxira(c: CallbackQuery):
    from . import server
    if not server.MANZIL:
        return await c.answer("Zaxira faqat serverda olinadi.", show_alert=True)
    oldin = server._pin[0]
    await server.saqla(c.bot)
    await c.answer("✅ Zaxira olindi va qadab qo‘yildi." if server._pin[0] != oldin else "✅ Oxirgi zaxiradan beri o‘zgarish yo‘q." if server._oxirgi[0] == baza.belgi() else "❌ Zaxira olinmadi, birozdan keyin urinib ko‘ring.", show_alert=True)


@r.callback_query(F.data == "ad:server")
async def _server(c: CallbackQuery):
    from . import server
    await c.answer()
    n = int(time.time() - BOSHLANDI)
    try:
        a = await c.bot.get_chat_member(KANAL, c.bot.id)
        kanal = "✅ bot admin" + ("" if getattr(a, "can_post_messages", False) else ", lekin post joylash huquqi yo‘q") if a.status == "administrator" else "⚠️ bot admin emas"
    except Exception:
        kanal = "⚠️ tekshirib bo‘lmadi, botni kanalga admin qiling"
    await koz(c, f"🖥 <b>Server holati</b>\n\n✅ Bot ishlayapti: {f'{n // 86400} kun ' if n >= 86400 else ''}{n % 86400 // 3600} soat {n % 3600 // 60} daqiqa\n🌍 Joyi: {e(server.NOMI) if server.MANZIL else 'kompyuter'}\n"
                 f"🧩 Versiya: {e((os.getenv('RENDER_GIT_COMMIT') or 'mahalliy')[:7])}\n📢 {KANAL}: {kanal}\n🤖 AI: {'✅ Gemini' if GEMINI_API_KEY else '✅ OpenAI' if OPENAI_API_KEY else '⚠️ kalit qo‘yilmagan'}\n💾 Zaxira: {'✅ bor' if server._pin[0] else 'hali olinmagan'}", KB([T("🔄 Yangilash", "server")], ORQA))
