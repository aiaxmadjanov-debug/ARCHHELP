"""Game Time admin paneli. Faqat ADMIN_ID ko'radi: hisobot, o'yinchilar, guruhlar, xabar yuborish, so'kinish nazorati."""
import asyncio
import csv
import io
import logging
import os
import re
import time
from datetime import datetime

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from archhelp.sozlama import ADMIN_ID, PORT

from . import azo, odob, ombor
from .asos import KB, MEN, OYIN, T, XONA, daraja, e, ism, orin, yubor

r = Router()
r.message.filter(F.from_user.id == ADMIN_ID, F.chat.type == "private")
r.callback_query.filter(F.from_user.id == ADMIN_ID)
HISOBOT_SOAT, BOSHLANDI, SAHIFA = 21, time.time(), 8
A = lambda t, d: T(t, "ad:" + d)
ORQA = [A("⬅️ Admin panel", "bosh")]
BEKOR = KB([A("❌ Bekor qilish", "bosh")])
_dm = lambda s: ".".join(reversed(s[5:10].split("-")))
son = lambda s, *a: ombor.q(s, *a)[0][0] or 0


class Ad(StatesGroup):
    xabar = State()
    qidir = State()
    yoz = State()
    soz = State()


XABARNOMA = {"harakat": "👤 Har bir kelgan va ketgan o‘yinchi", "guruh": "💬 Guruhga qo‘shilish va chiqarilish", "sokinish": "🤬 3-ogohlantirish olganlar", "kunlik": f"📊 Kunlik hisobot, {HISOBOT_SOAT}:00 da"}
yoqiq = lambda k: ombor.holat("ad_" + k) != "0"
_TUR = {"keldi": ("🟢", "Yangi o‘yinchi qo‘shildi", "harakat"), "qaytdi": ("🔵", "Qaytib keldi", "harakat"), "ketdi": ("🔴", "Botdan chiqib ketdi", "harakat"), "guruh": ("🟣", "Yangi guruhga qo‘shildi", "guruh"),
        "guruhdan": ("⚫", "Guruhdan chiqarildi", "guruh"), "sokinish": ("🤬", "3 marta so‘kindi, 1 soatga cheklandi", "sokinish")}
_NAV = []


def kim(i, nom, un=None):
    t = " ".join((nom or "").split())[:40]
    return (f'<a href="tg://user?id={i}">{e(t) or "Ismsiz"}</a>' if i > 0 else f"<b>{e(t) or 'Guruh'}</b>") + (f" (@{un})" if un else "")


def navbat(tur, i, nom, un=None, izoh=None):
    if i != ADMIN_ID and yoqiq(_TUR[tur][2]):
        _NAV.append((tur, i, nom, un, izoh, datetime.now(ombor.TZ).strftime("%H:%M")))


async def tushir(bot):
    """Xabarnomalarni adminga yuboradi; ko'p bo'lsa, bittaga jamlaydi."""
    while _NAV:
        L = _NAV[:20]
        del _NAV[:20]
        b = sonlar(ombor.bugun())
        ox = f"\n\n👥 O‘yinchilar: <b>{son('SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1')}</b>   💬 Guruhlar: <b>{son('SELECT COUNT(*) FROM guruh WHERE faol=1')}</b>\n📅 Bugun: +{b['keldi'] + b['qaytdi']} / −{b['ketdi']}"
        qator = lambda x: kim(*x[1:4]) + (f"\n📍 {e(x[4])}" if x[4] else "")
        if len(L) == 1:
            x = L[0]
            t = f"{_TUR[x[0]][0]} <b>{_TUR[x[0]][1]}</b>\n\n{qator(x)}\n🕐 {x[5]}"
        else:
            t = "🔔 <b>Yangiliklar</b>\n\n" + "\n".join(f"{_TUR[x[0]][0]} {x[5]}  {kim(*x[1:4])}" for x in L) + "\n\n🟢 keldi  🔵 qaytdi  🔴 ketdi  🟣 guruh  ⚫ guruhdan  🤬 so‘kindi"
        await yubor(bot, ADMIN_ID, t + ox)


# ================================================================ HISOBOT
def sonlar(dan, gacha="9999"):
    H = dict(ombor.q("SELECT tur,COUNT(*) FROM harakat WHERE vaqt>=? AND vaqt<? GROUP BY 1", dan, gacha))
    K = dict(ombor.q("SELECT tur,SUM(soni) FROM kunlik WHERE sana>=? AND sana<? GROUP BY 1", dan, gacha))
    return {k: H.get(k, 0) for k in ("keldi", "qaytdi", "ketdi", "guruh", "guruhdan")} | dict(oynadi=son("SELECT COUNT(DISTINCT id) FROM vazifa WHERE sana>=? AND sana<?", dan, gacha), sok=K.get("sokinish", 0), oyin={k: K.get(k, 0) for k in OYIN})


def _oyinlar(b):
    return "\n".join(f"{OYIN[k]}: {n} ishtirok" for k, n in b["oyin"].items())


def hisobot(n):
    dan = ombor.bugun(max(n - 1, 0))
    b = sonlar(dan)
    t = (f"📊 <b>Hisobot: {'bugun' if not n else f'oxirgi {n} kun'}</b>\n\n🟢 Qo‘shildi: <b>{b['keldi']}</b> ta\n🔵 Qaytib keldi: {b['qaytdi']} ta\n🔴 Chiqib ketdi: <b>{b['ketdi']}</b> ta\n🔥 O‘ynadi: {b['oynadi']} kishi\n"
         f"🟣 Yangi guruhlar: {b['guruh']} ta   ⚫ chiqarildi: {b['guruhdan']} ta\n🤬 So‘kinish: {b['sok']} marta\n\n🎮 <b>O‘yinlar</b>\n{_oyinlar(b)}\n\n"
         f"👥 Hozir o‘yinchilar: <b>{son('SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1')}</b> ta\n💬 Hozir guruhlar: <b>{son('SELECT COUNT(*) FROM guruh WHERE faol=1')}</b> ta\n🎲 Hozir ketayotgan o‘yinlar: {len(XONA)} ta")
    if n:
        W = [(ombor.bugun(i), sonlar(ombor.bugun(i), ombor.bugun(i - 1) if i else "9999")) for i in range(min(n, 14) - 1, -1, -1)]
        m = max(max(x["keldi"] for _, x in W), 1)
        t += "\n\n<b>Kunlar bo‘yicha</b>" + (" (oxirgi 14 kun)" if n > 14 else "") + "\n<code>" + "\n".join(f"{_dm(k)} {'█' * round(8 * x['keldi'] / m):<8} +{x['keldi']} −{x['ketdi']}" for k, x in W) + "</code>"
    return t


def kunlik():
    s, b, o = ombor.bugun(), sonlar(ombor.bugun()), sonlar(ombor.bugun(1), ombor.bugun())
    Y = ombor.q("SELECT o.id,o.ism,o.username FROM harakat h JOIN odam o ON o.id=h.id WHERE h.tur='keldi' AND h.vaqt>=? AND o.id<>? ORDER BY h.vaqt DESC", s, ADMIN_ID)
    R = ombor.q("SELECT id,ball FROM hafta WHERE chat=0 AND hafta=? ORDER BY ball DESC LIMIT 3", ombor.dushanba())
    return (f"📊 <b>O‘yinlar: kunlik hisobot</b>  •  {_dm(s)}.{s[:4]}\n\n🟢 Qo‘shildi: <b>{b['keldi']}</b> ta (kecha {o['keldi']})\n🔵 Qaytib keldi: {b['qaytdi']} ta\n🔴 Chiqib ketdi: <b>{b['ketdi']}</b> ta (kecha {o['ketdi']})\n🔥 O‘ynadi: {b['oynadi']} kishi (kecha {o['oynadi']})\n"
            f"🟣 Yangi guruhlar: {b['guruh']} ta\n🤬 So‘kinish: {b['sok']} marta\n\n🎮 <b>O‘yinlar</b>\n{_oyinlar(b)}\n\n👥 Hozir o‘yinchilar: <b>{son('SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1')}</b> ta, guruhlar: <b>{son('SELECT COUNT(*) FROM guruh WHERE faol=1')}</b> ta"
            + ("\n\n<b>Bugun kelganlar</b>\n" + "\n".join("• " + kim(*x) for x in Y[:15]) + (f"\n… va yana {len(Y) - 15} ta" if len(Y) > 15 else "") if Y else "")
            + ("\n\n🏆 <b>Shu hafta yetakchilari</b>\n" + "\n".join(f"{orin(i)} {ism(u)}: {n}" for i, (u, n) in enumerate(R)) if R else ""))


# ================================================================ PANEL
def bosh():
    b = sonlar(ombor.bugun())
    return (f"👑 <b>O‘yinlar boti: admin panel</b>\n\n👥 O‘yinchilar: <b>{son('SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1')}</b> ta\n💬 Guruhlar: <b>{son('SELECT COUNT(*) FROM guruh WHERE faol=1')}</b> ta\n🟢 Bugun qo‘shildi: {b['keldi']} ta\n🔴 Bugun chiqib ketdi: {b['ketdi']} ta\n🔥 Bugun o‘ynadi: {b['oynadi']} kishi",
            KB([A("📊 Hisobot", "hisob:0"), A("👥 O‘yinchilar", "odam:0:0")], [A("💬 Guruhlar", "guruh:0"), A("🔎 Qidirish", "qidir")], [A("📣 Xabar yuborish", "xabar"), A("🤬 So‘kinish nazorati", "sok")],
               [A("🔔 Xabarnomalar", "sozla"), A("📄 Ro‘yxat (Excel)", "csv")], [A("🔒 Obuna va bloklanganlar", "obuna")], [A("🎤 Ovozli aloqa", "ovoz"), A("💾 Zaxira olish", "zaxira")], [A("🖥 Server holati", "server")]))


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


@r.callback_query(F.data == "ad:bosh")
async def _bosh(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await koz(c, *bosh())


@r.callback_query(F.data.startswith("ad:hisob:"))
async def _hisob(c: CallbackQuery):
    await c.answer()
    n = int(c.data[9:])
    await koz(c, hisobot(n), KB([A(("• " if n == x else "") + y, f"hisob:{x}") for x, y in ((0, "Bugun"), (7, "7 kun"), (30, "30 kun"))], ORQA))


def _varaq(tur, L, s, qator):
    b = max((len(L) - 1) // SAHIFA, 0)
    s = min(s, b)
    nav = ([A("◀️", f"{tur}:{s - 1}")] if s else []) + ([A(f"{s + 1} / {b + 1}", f"{tur}:{s}")] if b else []) + ([A("▶️", f"{tur}:{s + 1}")] if s < b else [])
    return [[qator(x)] for x in L[s * SAHIFA:(s + 1) * SAHIFA]] + [nav]


@r.callback_query(F.data.startswith("ad:odam:"))
async def _odamlar(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    _, _, k, s = c.data.split(":")
    T_ = {"0": ("👥 O‘yinchilar", "faol=1 AND shaxsiy=1 ORDER BY kelgan DESC"), "1": ("🔴 Chiqib ketganlar", "faol=0 ORDER BY oxirgi DESC"), "2": ("🏆 Eng kuchlilar", "xp>0 ORDER BY xp DESC")}
    L = ombor.q(f"SELECT id,ism,xp,kelgan FROM odam WHERE {T_[k][1]}")
    Q = _varaq(f"odam:{k}", L, int(s), lambda x: A(f"{' '.join((x[1] or 'Ismsiz').split())[:24] or 'Ismsiz'}  " + (f"⭐ {x[2]}" if k == "2" else _dm(x[3] or "")), f"kim:{x[0]}"))
    await koz(c, f"<b>{T_[k][0]}</b>: {len(L)} ta" + ("\n\nBatafsil ko‘rish uchun ismini bosing." if L else "\n\nHali hech kim yo‘q."), KB(*Q, [A(v[0], f"odam:{j}:0") for j, v in T_.items() if j != k], ORQA))


def karta(uid):
    o = ombor.odam(uid)
    if not o:
        return "Bu odam bazada topilmadi.", KB(ORQA)
    n, y = ombor.q("SELECT COALESCE(SUM(oynadi),0),COALESCE(SUM(yutdi),0) FROM stat WHERE id=?", uid)[0]
    f = lambda s: f"{_dm(s)}.{s[:4]}{s[10:16]}" if s else "noma’lum"
    t = (f"👤 <b>{kim(uid, o['ism'], o['username'])}</b>\n\n🆔 <code>{uid}</code>\n📅 Qo‘shilgan: {f(o['kelgan'])}\n🕐 Oxirgi marta: {f(o['oxirgi'])}\n{'⛔ Bloklangan' if o['ban'] else '🟢 Botda' if o['faol'] and o['shaxsiy'] else '💬 Faqat guruhda' if o['faol'] else '🔴 Chiqib ketgan'}\n\n"
         f"{daraja(o['xp'])[0]}, {o['xp']} tajriba, {o['tanga']} 🪙\n🎮 O‘yinlar: {n}, g‘alaba: {y}\n🎖 Sardor: {o['sardor']} marta\n🤬 So‘kinish: {son('SELECT SUM(jami) FROM sok WHERE id=?', uid)} marta\n🚪 Guruhdan chiqqan: {azo.soni(uid)} / {azo.CHEK}")
    q = [] if uid == ADMIN_ID else ([A("✉️ Xabar yozish", f"yoz:{uid}")] if o["faol"] and o["shaxsiy"] else []) + [A("✅ Blokdan chiqarish" if o["ban"] else "⛔ Bloklash", f"ban:{uid}:{0 if o['ban'] else 1}")]
    ov = [] if uid == ADMIN_ID else [A("🎤 Ovozini ochish" if o["ovoz"] == "0" else "🔇 Ovozini bloklash", f"ovb:{uid}:{0 if o['ovoz'] == '0' else 1}:k")]
    return t + ("\n🔇 Mikrofoni bloklangan" if o["ovoz"] == "0" else ""), KB(q, ov, [A("🎁 +50 🪙", f"tanga:{uid}:50"), A("🎁 +200 🪙", f"tanga:{uid}:200")], [A("👥 O‘yinchilar", "odam:0:0")], ORQA)


@r.callback_query(F.data.startswith("ad:kim:"))
async def _kim(c: CallbackQuery):
    await c.answer()
    await koz(c, *karta(int(c.data[7:])))


@r.callback_query(F.data.startswith("ad:tanga:"))
async def _tanga(c: CallbackQuery):
    _, _, u, n = c.data.split(":")
    ombor.y("UPDATE odam SET tanga=tanga+? WHERE id=?", int(n), int(u))
    m = await yubor(c.bot, int(u), f"🎁 Admin sizga <b>{int(n)} 🪙</b> sovg‘a qildi!") if int(u) != ADMIN_ID else True
    await c.answer(f"✅ +{n} tanga berildi" + ("" if m else ", lekin xabar yetib bormadi"), show_alert=True)
    await koz(c, *karta(int(u)))


@r.callback_query(F.data.startswith("ad:ban:"))
async def _ban(c: CallbackQuery):
    _, _, u, b = c.data.split(":")
    if int(u) == ADMIN_ID:
        return await c.answer("O‘zingizni bloklab bo‘lmaydi.", show_alert=True)
    if b == "1":
        ombor.y("UPDATE odam SET ban=1 WHERE id=?", int(u))
        ok = await azo.guruhdan_yop(c.bot, int(u))
    else:
        ok = await azo.och(c.bot, int(u))
    await c.answer(("⛔ Bloklandi: botga ham, guruhga ham kira olmaydi." if b == "1" else "✅ Blokdan chiqarildi, guruhga qayta kira oladi.") if ok else ("⛔ Botda bloklandi" if b == "1" else "✅ Botda ochildi") + ", lekin guruhda o‘zgartira olmadim. Botni guruhga admin qiling.", show_alert=True)
    await koz(c, *karta(int(u)))


# ---------------- majburiy obuna
@r.callback_query(F.data.startswith("ad:obuna"))
async def _obuna(c: CallbackQuery):
    await c.answer()
    L = ombor.q("SELECT id,ism FROM odam WHERE ban=1 ORDER BY oxirgi DESC")
    X = ombor.q("SELECT a.id,o.ism,a.chiqdi FROM azo a LEFT JOIN odam o ON o.id=a.id WHERE a.chiqdi>0 AND COALESCE(o.ban,0)=0 ORDER BY a.chiqdi DESC LIMIT 10")
    await koz(c, f"🔒 <b>Majburiy obuna</b>: {e(azo.GURUH) or 'o‘chiq'}\n\n{(await azo.holat_matni(c.bot))[1]}\n\nGuruhdan {azo.CHEK} marta chiqqan yoki admin chiqarib yuborgan odam botda ham, guruhda ham bloklanadi.\n\n⛔ Bloklangan: <b>{len(L)}</b> ta"
              + ("\n\n🚪 <b>Guruhdan chiqqanlar</b>\n" + "\n".join(f"• {kim(i, n)}: {k} / {azo.CHEK}" for i, n, k in X) if X else "") + ("\n\nOchish uchun ismini bosing:" if L else ""),
              KB(*_varaq("obuna", L, int((c.data.split(":") + ["0"])[2]), lambda x: A(f"⛔ {' '.join((x[1] or 'Ismsiz').split())[:28]}", f"kim:{x[0]}")), ORQA))


# ---------------- ovozli aloqa
def _ovoz():
    from .jonli import ovozlar
    H = {u: (o.Z.get(u) or str(u), v[0]) for o in ovozlar() for u, v in o.ov.items() if u != ADMIN_ID}
    Y = ombor.q("SELECT id,COALESCE(NULLIF(nik,''),ism) FROM odam WHERE ovoz='0' ORDER BY oxirgi DESC")
    y = {i for i, _ in Y}
    L = sorted((u for u in H if u not in y), key=lambda u: -H[u][1])
    t = ("🎤 <b>Ovozli aloqa</b>\n\nBloklangan odam o‘yinda gapira olmaydi, lekin eshitadi va o‘ynayveradi. Blok darrov ishlaydi.\n\n"
         f"🎮 Hozir o‘yin xonalarida: <b>{len(H)}</b> kishi, mikrofoni yoqilgan: <b>{sum(v[1] for v in H.values())}</b>\n🔇 Bloklangan: <b>{len(Y)}</b> kishi"
         "\n\nRo‘yxatda yo‘q odamni «🔎 Qidirish» orqali topib, sahifasidan bloklaysiz.")
    ch = lambda s: " ".join((s or "Ismsiz").split())[:24]
    return t, KB(*[[A(("🎤 " if H[u][1] else "👤 ") + ch(H[u][0]) + "  →  bloklash", f"ovb:{u}:1:o")] for u in L[:20]], *[[A(f"🔇 {ch(n)}  →  ochish", f"ovb:{i}:0:o")] for i, n in Y[:20]], [A("🔄 Yangilash", "ovoz"), A("🔎 Qidirish", "qidir")], ORQA)


@r.callback_query(F.data == "ad:ovoz")
async def _ovz(c: CallbackQuery):
    await c.answer()
    await koz(c, *_ovoz())


@r.callback_query(F.data.startswith("ad:ovb:"))
async def _ovb(c: CallbackQuery):
    from .jonli import ovoz_blok
    _, _, u, v, qayer = c.data.split(":")
    ok = ovoz_blok(int(u), v == "1")
    await c.answer("Bu odamni bloklab bo‘lmaydi." if not ok else "🔇 Ovozi bloklandi" if v == "1" else "🎤 Ovozi ochildi")
    await koz(c, *(karta(int(u)) if qayer == "k" else _ovoz()))


# ---------------- guruhlar
@r.callback_query(F.data.startswith("ad:guruh:"))
async def _guruhlar(c: CallbackQuery):
    await c.answer()
    L = ombor.q("SELECT id,nom FROM guruh WHERE faol=1 ORDER BY kelgan DESC")
    await koz(c, f"💬 <b>Guruhlar</b>: {len(L)} ta" + ("" if L else "\n\nBot hali hech qaysi guruhga qo‘shilmagan."), KB(*_varaq("guruh", L, int(c.data[9:]), lambda x: A((x[1] or "Guruh")[:36], f"g:{x[0]}")), ORQA))


def _gkarta(g):
    x = ombor.q("SELECT nom,kelgan FROM guruh WHERE id=?", g)
    if not x:
        return "Guruh topilmadi.", KB(ORQA)
    R = ombor.reyting(g, n=5)
    return (f"💬 <b>{e(x[0][0] or 'Guruh')}</b>\n\n📅 Qo‘shilgan: {_dm(x[0][1])}.{x[0][1][:4]}\n🎮 O‘ynaganlar: {son('SELECT COUNT(DISTINCT id) FROM hafta WHERE chat=?', g)} kishi\n🤬 So‘kinish: {son('SELECT SUM(jami) FROM sok WHERE chat=?', g)} marta\n🛡 So‘kinish nazorati: <b>{'yoqilgan' if odob.yoqiqmi(g) else 'o‘chirilgan'}</b>"
            + ("\n\n🏆 <b>Shu hafta</b>\n" + "\n".join(f"{orin(i)} {kim(y[0], y[1])}: {y[3]}" for i, y in enumerate(R)) if R else ""), KB([A("🔕 Nazoratni o‘chirish" if odob.yoqiqmi(g) else "🛡 Nazoratni yoqish", f"godob:{g}")], [A("💬 Guruhlar", "guruh:0")], ORQA))


@r.callback_query(F.data.startswith("ad:g:"))
async def _g(c: CallbackQuery):
    await c.answer()
    await koz(c, *_gkarta(int(c.data[5:])))


@r.callback_query(F.data.startswith("ad:godob:"))
async def _godob(c: CallbackQuery):
    g = int(c.data[9:])
    ombor.holat(f"odob{g}", "0" if odob.yoqiqmi(g) else "1")
    await c.answer("✅")
    await koz(c, *_gkarta(g))


# ---------------- so'kinish nazorati
def _sok():
    Q = [x[0] for x in ombor.q("SELECT soz FROM taqiq ORDER BY 1")]
    L = ombor.q("SELECT s.id,o.ism,SUM(s.jami) n FROM sok s LEFT JOIN odam o ON o.id=s.id GROUP BY s.id ORDER BY n DESC LIMIT 5")
    return (f"🤬 <b>So‘kinish nazorati</b>\n\nBot so‘kingan xabarni o‘chiradi va ogohlantiradi. {odob.CHEK}-ogohlantirishda odam 1 soatga cheklanadi. Bir hafta so‘kinmasa, hisob noldan boshlanadi.\n\n"
            f"📅 Bugun: {sonlar(ombor.bugun())['sok']} marta\n📁 Jami: {son('SELECT SUM(jami) FROM sok')} marta" + ("\n\n<b>Eng ko‘p so‘kinganlar</b>\n" + "\n".join(f"• {kim(i, n)}: {k}" for i, n, k in L) if L else "")
            + "\n\n➕ <b>Siz qo‘shgan so‘zlar</b>: " + (", ".join(e(x) for x in Q) if Q else "yo‘q") + "\n\nBot o‘zbekcha (lotin va kirill), ruscha va inglizcha so‘kinishlarni taniydi. Biror so‘zni o‘tkazib yuborsa, shu yerda qo‘shing.",
            KB([A("➕ So‘z qo‘shish", "soz")], *[[A(f"🗑 {x}", f"sozoch:{x}") for x in Q[i:i + 3]] for i in range(0, min(len(Q), 24), 3)], ORQA))


@r.callback_query(F.data == "ad:sok")
async def _so(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await koz(c, *_sok())


@r.callback_query(F.data == "ad:soz")
async def _sz(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Ad.soz)
    await koz(c, "➕ Taqiqlanadigan so‘zni yozing. Bir nechta bo‘lsa, vergul bilan ajrating.\n\n5 va undan ko‘p harfli so‘zning qo‘shimchali shakllari ham ushlanadi.", BEKOR)


@r.callback_query(F.data.startswith("ad:sozoch:"))
async def _szo(c: CallbackQuery):
    ombor.y("DELETE FROM taqiq WHERE soz=?", c.data[10:])
    await c.answer("O‘chirildi")
    await koz(c, *_sok())


# ---------------- matn kutilayotgan holatlar
def _erkin(m):
    """Menyu tugmasi yoki buyruq bosilsa, u xabar matni deb olinmaydi."""
    from .umumiy import MENYU_ADMIN
    return not m.text or not (m.text.startswith("/") or any(m.text == b.text for q in MENYU_ADMIN.keyboard for b in q))


@r.message(Ad.soz, F.text, _erkin)
async def _szq(m: Message, state: FSMContext):
    await state.clear()
    W = [odob._soda(re.sub(r"[^a-z']", "", odob.tozala(x)))[:20] for x in m.text.split(",")]
    W = [x for x in W if len(x) > 2]
    for x in W[:20]:
        ombor.y("INSERT OR IGNORE INTO taqiq VALUES(?)", x)
    t, k = _sok()
    await m.answer(("✅ Qo‘shildi\n\n" if W else "❌ Kamida 3 harfli so‘z yozing.\n\n") + t, reply_markup=k, disable_web_page_preview=True)


@r.callback_query(F.data == "ad:qidir")
async def _qs(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Ad.qidir)
    await koz(c, "🔎 O‘yinchining ismini, @username yoki ID raqamini yozing:", BEKOR)


@r.message(Ad.qidir, F.text, _erkin)
async def _qidir(m: Message, state: FSMContext):
    q = m.text.strip().lstrip("@").lower()
    L = [x for x in ombor.q("SELECT id,ism,username FROM odam ORDER BY oxirgi DESC") if q == str(x[0]) or q in (x[1] or "").lower() or q in (x[2] or "").lower()]
    if not L:
        return await m.answer("Topilmadi. Boshqacha yozib ko‘ring.", reply_markup=BEKOR)
    await state.clear()
    if len(L) == 1:
        t, k = karta(L[0][0])
        return await m.answer(t, reply_markup=k, disable_web_page_preview=True)
    await m.answer(f"🔎 Topildi: {len(L)} ta", reply_markup=KB(*[[A((x[1] or "Ismsiz")[:26] + (f"  @{x[2]}" if x[2] else ""), f"kim:{x[0]}")] for x in L[:15]], ORQA))


@r.callback_query(F.data.startswith("ad:yoz:"))
async def _yoz(c: CallbackQuery, state: FSMContext):
    await c.answer()
    u = int(c.data[7:])
    await state.set_state(Ad.yoz)
    await state.set_data({"u": u})
    await koz(c, f"✉️ {ism(u)} uchun xabarni yozing. Yozishingiz bilan yuboriladi.", BEKOR)


@r.message(Ad.yoz, _erkin)
async def _yubor(m: Message, state: FSMContext):
    u = (await state.get_data())["u"]
    await state.clear()
    try:
        await m.bot.send_message(u, "📩 <b>O‘yinlar boti adminidan xabar:</b>")
        await m.bot.copy_message(u, m.chat.id, m.message_id)
        t = "✅ Yuborildi."
    except TelegramForbiddenError:
        ombor.ketdi(u)
        t = "🔴 Yetib bormadi: bu odam botni to‘xtatgan."
    except Exception as x:
        t = f"❌ Yuborilmadi: {e(str(x)[:200])}"
    await m.answer(t, reply_markup=KB([A("👤 O‘yinchi sahifasi", f"kim:{u}")], ORQA))


# ---------------- hammaga xabar
def _manzil(kimga):
    return [x[0] for x in ombor.q("SELECT id FROM guruh WHERE faol=1" if kimga == "guruh" else "SELECT id FROM odam WHERE faol=1 AND shaxsiy=1 AND ban=0 AND id<>%d" % ADMIN_ID)]


@r.callback_query(F.data == "ad:xabar")
async def _xs(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Ad.xabar)
    await koz(c, "📣 <b>Xabar yuborish</b>\n\nXabarni yozing. Rasm, video yoki fayl ham bo‘ladi. Yuborishdan oldin sizdan tasdiq so‘rayman.", BEKOR)


async def _tasdiq(asl):
    await asl.reply("👆 Shu xabar kimga yuborilsin?", reply_markup=KB([A(f"👥 O‘yinchilarga ({len(_manzil('odam'))})", f"yub:{asl.message_id}:odam")], [A(f"💬 Guruhlarga ({len(_manzil('guruh'))})", f"yub:{asl.message_id}:guruh")], [A("❌ Bekor qilish", "bosh")]))


@r.message(Command("xabar"))
async def _x(m: Message, state: FSMContext):
    if m.reply_to_message:
        return await _tasdiq(m.reply_to_message)
    await state.set_state(Ad.xabar)
    await m.answer("📣 Yuboriladigan xabarni yozing:", reply_markup=BEKOR)


@r.message(Ad.xabar, _erkin)
async def _xabar(m: Message, state: FSMContext):
    await state.clear()
    await _tasdiq(m)


_YUB = set()


@r.callback_query(F.data.startswith("ad:yub:"))
async def _y(c: CallbackQuery):
    _, _, i, kimga = c.data.split(":")
    if (i, kimga) in _YUB:
        return await c.answer("Bu xabar yuborilgan.", show_alert=True)
    _YUB.add((i, kimga))
    await c.answer()
    U = _manzil(kimga)
    await koz(c, f"⏳ Yuborilmoqda: 0 / {len(U)}", None)
    ok = yoq = 0
    for u in U:
        try:
            await c.bot.copy_message(u, c.message.chat.id, int(i))
            ok += 1
        except TelegramForbiddenError:
            if kimga == "odam":
                ombor.ketdi(u)
            else:
                ombor.guruh(u, (ombor.q("SELECT nom FROM guruh WHERE id=?", u) or [[""]])[0][0], 0)
            yoq += 1
        except Exception as x:
            logging.warning("Xabar bormadi %s: %s", u, x)
            yoq += 1
        await asyncio.sleep(.05)
    await koz(c, f"✅ Yuborildi: {ok} ta\n🔴 Yetib bormadi: {yoq} ta", KB(ORQA))


# ---------------- xabarnoma, fayl, server
def _soz():
    return ("🔔 <b>Xabarnomalar</b>\n\n" + "\n".join(f"{'✅' if yoqiq(k) else '🔕'} {v}" for k, v in XABARNOMA.items()) + "\n\nO‘chirish yoki yoqish uchun tugmani bosing:", KB(*[[A(("🔕 O‘chirish: " if yoqiq(k) else "🔔 Yoqish: ") + v.split(" ", 1)[1][:34], f"al:{k}")] for k, v in XABARNOMA.items()], ORQA))


@r.callback_query(F.data == "ad:sozla")
async def _sozla(c: CallbackQuery):
    await c.answer()
    await koz(c, *_soz())


@r.callback_query(F.data.startswith("ad:al:"))
async def _al(c: CallbackQuery):
    k = c.data[6:]
    if k in XABARNOMA:
        ombor.holat("ad_" + k, "0" if yoqiq(k) else "1")
    await c.answer("✅")
    await koz(c, *_soz())


def ruyxat():
    f = io.StringIO()
    w = csv.writer(f, delimiter=";")
    w.writerow(["ID", "Ism", "Username", "Qo'shilgan", "Oxirgi marta", "Holati", "Tajriba", "Tanga", "O'yinlar", "G'alaba", "Sardor", "So'kinish"])
    toza = lambda s: "'" + s if s[:1] in ("=", "+", "-", "@", "\t") else s           # Excel ismni formula deb o'qimasin
    for i, n, un, k, o, faol, ban, sh, xp, tn, sa in ombor.q("SELECT id,ism,username,kelgan,oxirgi,faol,ban,shaxsiy,xp,tanga,sardor FROM odam ORDER BY kelgan"):
        a, b = ombor.q("SELECT COALESCE(SUM(oynadi),0),COALESCE(SUM(yutdi),0) FROM stat WHERE id=?", i)[0]
        w.writerow([i, toza(n or ""), un or "", k, o, "bloklangan" if ban else "chiqib ketgan" if not faol else "botda" if sh else "faqat guruhda", xp, tn, a, b, sa, son("SELECT SUM(jami) FROM sok WHERE id=?", i)])
    return f.getvalue().encode("utf-8-sig")


@r.callback_query(F.data == "ad:csv")
async def _csv(c: CallbackQuery):
    await c.answer("⏳")
    await c.message.answer_document(BufferedInputFile(ruyxat(), f"game_time_{ombor.bugun()}.csv"), caption="📄 O‘yinchilar ro‘yxati. Excel’da ochiladi. Ichida odamlarning ma’lumoti bor, boshqalarga bermang.")


@r.message(F.document.file_name.startswith("oyin_zaxira"))
async def _fayldan(m: Message):
    """Bot boshqa akkauntga ko'chganda: eski botdagi zaxira faylini admin shu yerga yuboradi."""
    from archhelp.server import fayldan
    try:
        yol = await fayldan(m.bot, m.document)
        n = ombor.tikla(yol) if yol else None
        if yol:
            os.unlink(yol)
            ombor.OZGARDI[0] += 1
    except Exception as x:
        logging.exception("Zaxira faylidan tiklash: %s", x)
        n = None
    await m.answer("❌ Bu fayldan tiklab bo‘lmadi. <b>oyin_zaxira.db</b> faylini o‘zgartirmasdan yuboring." if n is None else f"✅ Ma’lumotlar tiklandi. O‘yinchilar: <b>{n}</b> ta.")


@r.callback_query(F.data == "ad:zaxira")
async def _zaxira(c: CallbackQuery):
    from . import _h, saqla
    if not PORT:
        return await c.answer("Zaxira faqat serverda olinadi.", show_alert=True)
    await saqla(c.bot)
    await c.answer("✅ Zaxira olindi va qadab qo‘yildi." if _h["soni"] == ombor.OZGARDI[0] else "❌ Zaxira olinmadi, birozdan keyin urinib ko‘ring.", show_alert=True)


@r.callback_query(F.data == "ad:server")
async def _server(c: CallbackQuery):
    await c.answer()
    n = int(time.time() - BOSHLANDI)
    await koz(c, f"🖥 <b>Server holati</b>\n\n✅ Bot ishlayapti: {f'{n // 86400} kun ' if n >= 86400 else ''}{n % 86400 // 3600} soat {n % 3600 // 60} daqiqa\n🌍 Joyi: {'server, 24/7' if PORT else 'kompyuter'}\n🧩 Versiya: {e((os.getenv('RENDER_GIT_COMMIT') or 'mahalliy')[:7])}\n🎲 Ketayotgan o‘yinlar: {len(XONA)} ta\n"
                 f"👁 Guruhdagi xabarlar: {'✅ hammasini ko‘radi' if MEN['oqiydi'] else '⚠️ faqat admin qilingan guruhlarda ko‘radi. @BotFather → /setprivacy → Disable'}", KB([A("🔄 Yangilash", "server")], ORQA))
