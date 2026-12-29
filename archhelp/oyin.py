"""Kun savoli, do'st bilan bellashuv, haftalik reyting va sertifikat."""
import asyncio
import logging
import random
import re
import secrets
import time
from datetime import datetime, timedelta
from functools import partial
from html import escape
from urllib.parse import quote

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import baza, menyu, sertifikat, sinov, til
from .sozlama import ADMIN_ID, KANAL

e = partial(escape, quote=False)
r = Router()
BOT = ["ArchHelpBot"]
SOAT = 9                                                     # kun savoli Toshkent vaqti bilan shu soatda
HARF = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
havola = lambda p: f"https://t.me/{BOT[0]}?start={p}"
KB = lambda *q: InlineKeyboardMarkup(inline_keyboard=[x for x in q if x])
qisqa = lambda s: (re.sub(r"\s+", " ", s or "").strip() or "Foydalanuvchi")[:24]


def kod():
    """Taxmin qilib bo'lmaydigan va bazada hali yo'q 6 belgili kod."""
    while True:
        k = "".join(secrets.choice(HARF) for _ in range(6))
        if not baza.duel(k) and not baza.sert_ol(kod=k):
            return k


class Sert(StatesGroup):
    ism = State()


# ================================================================ KUN SAVOLI
_KS = sorted((i for i, q in enumerate(sinov.SAVOL) if q["x"] != "k"), key=lambda i: sinov.SAVOL[i]["id"])


def kun_savoli(sana):
    """Hamma uchun bir xil savol; bazadagi savollar tugamaguncha qaytarilmaydi."""
    n = datetime.strptime(sana, "%Y-%m-%d").toordinal()
    R = _KS[:]
    random.Random(n // len(R)).shuffle(R)
    return sinov.SAVOL[R[n % len(R)]]


def eslat_tug(uid):
    return [IB(text="🔕 Eslatmani o‘chirish", callback_data="ks:0")] if baza.soz(uid)[0] else [IB(text="🔔 Har kuni 9:00 da yuborib tur", callback_data="ks:1")]


def _kbosh(sana, q, javob=None):
    return f"☀️ <b>Kun savoli</b>  •  {'.'.join(reversed(sana.split('-')))}\n\n" + sinov._matn(q, None, javob)


async def kun_yubor(m, sana):
    q = kun_savoli(sana)
    V = [IB(text=sinov._v(q["v"][j]), callback_data=f"k:{sana}:{j}") for j in sinov.tartib(q)]
    await sinov.rasmli(m, q, _kbosh(sana, q), KB(V[:2], V[2:]))


@r.message(F.text == "☀️ Kun savoli")
async def _kun(m: Message):
    s = baza.kun()
    if baza.kun_javob(m.from_user.id, s) is None:
        return await kun_yubor(m, s)
    n, p = baza.kun_hammasi(s)
    await m.answer(f"☀️ <b>Kun savoli</b>\n\n✅ Bugungi savolga javob bergansiz. Keyingisi ertaga.\n🔥 Ketma-ket: {baza.ketma_ket(m.from_user.id, s)} kun\n👥 Bugun javob berganlar: {n}, to‘g‘ri topgani {p}%", reply_markup=KB(eslat_tug(m.from_user.id)))


@r.callback_query(F.data.startswith("k:"))
async def _kjavob(c: CallbackQuery):
    _, s, j = c.data.split(":")
    u = c.from_user.id
    if s != baza.kun():
        return await c.answer("Bu savolning kuni o‘tgan. Bugungi savolni oching.", show_alert=True)
    if baza.kun_javob(u, s) is not None:
        return await c.answer("Bu savolga javob berilgan.")
    j, q = int(j), kun_savoli(s)
    baza.kun_yoz(u, s, j == 0)
    baza.savol_belgila(u, q["id"])
    baza.amal("Kun savoli")
    await c.answer("✅" if j == 0 else "❌")
    n, p = baza.kun_hammasi(s)
    t, url = sinov.izoh(_kbosh(s, q, True), q, j, f"\n\n🔥 Ketma-ket: {baza.ketma_ket(u, s)} kun\n👥 Bugun javob berganlar: {n}, to‘g‘ri topgani {p}%")
    await sinov.tahrir(c.message, t, KB([IB(text="🔗 Rasmiy matn (Lex.uz)", url=url)], eslat_tug(u)))


@r.callback_query(F.data.startswith("ks:"))
async def _eslat(c: CallbackQuery):
    y = int(c.data[3:])
    baza.soz_yoz(c.from_user.id, eslat=y)
    await c.answer("🔔 Kun savoli har kuni 9:00 da keladi." if y else "🔕 Eslatma o‘chirildi.", show_alert=True)
    try:
        k = [[eslat_tug(c.from_user.id)[0] if (b.callback_data or "").startswith("ks:") else b for b in q] for q in c.message.reply_markup.inline_keyboard]
        await c.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=k))
    except Exception:
        pass


class _Chat:
    """answer/answer_photo ni xabarsiz, faqat id bo'yicha ishlatish uchun."""
    def __init__(s, bot, uid):
        s.bot, s.uid = bot, uid

    async def answer(s, t, **k):
        return await s.bot.send_message(s.uid, t, **k)

    async def answer_photo(s, f, **k):
        return await s.bot.send_photo(s.uid, f, **k)


async def _har_kim(bot, U, ish):
    """Har bir odamga o'z tilida yuboradi, Telegram cheklovlarini hisobga oladi."""
    for u in U:
        til.TIL.set(baza.til(u) or "uz")
        for _ in range(2):
            try:
                await ish(_Chat(bot, u))
            except TelegramRetryAfter as x:
                await asyncio.sleep(x.retry_after + 1)
                continue
            except TelegramForbiddenError:
                baza.ochir(u)
            except Exception as x:
                logging.warning("Yuborilmadi %s: %s", u, x)
            break
        await asyncio.sleep(.06)
    til.TIL.set("uz")


async def soat(bot):
    """Kun savoli (har kuni) va haftalik reyting (dushanba) vaqtini kuzatadi."""
    from . import admin, server
    await asyncio.sleep(150)                                 # ishga tushishda zaxira to'liq tiklanib olsin
    while True:
        try:
            h, s = datetime.now(baza.TZ), baza.kun()
            if SOAT <= h.hour < SOAT + 6 and baza.holat("kun") != s:
                baza.holat("kun", s)
                await _har_kim(bot, baza.eslatilsin(s), lambda m: kun_yubor(m, s))
                if server.MANZIL:
                    await server.saqla(bot)
            if h.hour >= admin.HISOBOT_SOAT and baza.holat("hisobot") != s:
                baza.holat("hisobot", s)
                if admin.yoqiq("kunlik"):
                    await bot.send_message(ADMIN_ID, admin.kunlik(s))
            if h.weekday() == 0 and SOAT <= h.hour < 21 and baza.holat("hafta") != s:
                baza.holat("hafta", s)
                t = hafta_post(baza.hafta_boshi(1))
                if t:
                    await bot.send_message(ADMIN_ID, "👇 Haftalik reyting tayyor. Ma’qul bo‘lsa, kanalga bir tugma bilan chiqaring.")
                    await bot.send_message(ADMIN_ID, t, reply_markup=KB([IB(text="📢 Kanalga chiqarish", callback_data=f"kanal:{baza.hafta_boshi(1)}")]))
        except Exception as x:
            logging.exception("Soat: %s", x)
        await asyncio.sleep(60)


# ================================================================ REYTING
MEDAL = ["🥇", "🥈", "🥉"]
_kk = lambda s, k=0: (datetime.strptime(s, "%Y-%m-%d") + timedelta(days=k)).strftime("%d.%m")


def ochiq(s):
    """Reyting hammaga ko'rinadi: familiyaning faqat bosh harfi chiqadi."""
    a = qisqa(s).split(" ")
    return a[0] + (f" {a[1][0]}." if len(a) > 1 and a[1][0].isalpha() else "")


def jadval(R, n=10):
    return "\n".join(f"{MEDAL[i] if i < 3 else f'{i + 1}.'} {e(ochiq(x[1]))} — <b>{x[2]}</b>" for i, x in enumerate(R[:n]))


def hafta_post(b):
    R = baza.reyting(b, (datetime.strptime(b, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d"))
    if len(R) < 3:
        return None
    return (f"🏅 <b>Hafta bilimdonlari</b>  ({_kk(b)} – {_kk(b, 6)})\n\nShNQ bo‘yicha arxitektura testida eng ko‘p to‘g‘ri javob berganlar:\n\n{jadval(R)}\n\n"
            f"👥 Qatnashganlar: {len(R)}\n\nSiz ham qo‘shiling: @{BOT[0]}")


@r.message(F.text == "🏅 Haftalik reyting")
async def _reyting(m: Message):
    b = baza.hafta_boshi()
    R = baza.reyting(b)
    t = f"🏅 <b>Haftalik reyting</b>  ({_kk(b)} – {_kk(b, 6)})\n\n"
    if not R:
        return await m.answer(t + "Bu hafta hali hech kim test ishlamadi. Birinchi bo‘ling!", reply_markup=sinov.mkb())
    o = next((i for i, x in enumerate(R) if x[0] == m.from_user.id), None)
    t += jadval(R) + "\n\n" + (f"👤 Sizning o‘rningiz: {o + 1} / {len(R)}, ball: {R[o][2]}" if o is not None else "👤 Siz bu hafta hali ball olmadingiz.")
    await m.answer(t + "\n\nHar bir to‘g‘ri javob 1 ball. Dushanba kuni hisob yangidan boshlanadi.", reply_markup=sinov.mkb())


@r.callback_query(F.data.startswith("kanal:"), F.from_user.id == ADMIN_ID)
async def _kanal(c: CallbackQuery):
    b = c.data[6:]
    if baza.holat("kanal") == b:
        return await c.answer("Bu hafta reytingi kanalga chiqarilgan.", show_alert=True)
    t = hafta_post(b)
    if not t:
        return await c.answer("Ma’lumot topilmadi.", show_alert=True)
    try:
        await c.bot.send_message(KANAL, t, reply_markup=KB([IB(text="📝 Testni boshlash", url=f"https://t.me/{BOT[0]}")]))
    except Exception as x:
        logging.warning("Kanalga chiqmadi: %s", x)
        return await c.answer("Chiqmadi. Botni kanalga admin qiling va «Публикация сообщений» huquqini bering.", show_alert=True)
    baza.holat("kanal", b)
    await c.answer("✅ Kanalga chiqdi!", show_alert=True)
    await c.message.edit_reply_markup(reply_markup=None)


# ================================================================ BELLASHUV
_DS = [i for i, q in enumerate(sinov.SAVOL) if q["x"] != "k"]
_ID = {q["id"]: i for i, q in enumerate(sinov.SAVOL)}
vaqt = lambda s: f"{s // 60}:{s % 60:02d}"


def duel_jadval(k):
    return "\n".join(f"{MEDAL[i] if i < 3 else f'{i + 1}.'} {e(qisqa(x[1]))} — <b>{x[2]} / {x[3]}</b>, {vaqt(x[4])}" for i, x in enumerate(baza.duel_natija(k)[:15]))


def ulash(k):
    t = {"uz": "⚔️ Seni ShNQ bo‘yicha bellashuvga chaqiraman! 10 ta savol, kim ko‘p topadi?", "ru": "⚔️ Вызываю тебя на дуэль по ШНК! 10 вопросов, кто ответит лучше?", "en": "⚔️ I challenge you to an SHNQ duel! 10 questions, who scores more?"}[til.TIL.get()]
    return IB(text="📤 Do‘stga yuborish", url=f"https://t.me/share/url?url={quote(havola('d_' + k))}&text={quote(t)}")


@r.message(F.text == "⚔️ Bellashuv")
async def _duel(m: Message):
    k = kod()
    baza.duel_yarat(k, m.from_user.id, qisqa(m.from_user.first_name), ",".join(sinov.SAVOL[i]["id"] for i in random.sample(_DS, 10)))
    baza.amal("Bellashuv")
    await m.answer("⚔️ <b>Bellashuv</b>\n\nHavolani do‘stingizga yoki guruhga yuboring. Hammangizga bir xil 10 ta savol tushadi.\nKim ko‘p topsa, o‘sha yutadi. Ball teng bo‘lsa, tezroq ishlagan oldinda turadi.\n\n"
                   f"🔗 {havola('d_' + k)}", disable_web_page_preview=True, reply_markup=KB([ulash(k)], [IB(text="▶️ Boshlash", callback_data=f"d:{k}")], [IB(text="📊 Natijalar", callback_data=f"dn:{k}")]))


async def havoladan(m, u, p):
    """/start d_KOD - bellashuvga taklif, /start s_KOD - sertifikatni tekshirish."""
    tur, k = p.split("_", 1)
    if tur == "s":
        S = baza.sert_ol(kod=k)
        if not S:
            return await m.answer("❌ Bunday raqamli sertifikat topilmadi.", reply_markup=menyu.bosh)
        _, _, ism, mavzu, a, b, sana, _ = S[0]
        return await m.answer(f"✅ <b>Sertifikat haqiqiy</b>\n\n👤 {e(ism)}\nMavzu: {e(mavzu)}\nNatija: <b>{a} / {b}</b> ({round(100 * a / b)}%)\n📅 {sana}\n🔢 AH-{k}", reply_markup=menyu.bosh)
    d = baza.duel(k)
    if not d:
        return await m.answer("Bu bellashuv topilmadi. Yangisini boshlang.", reply_markup=menyu.bosh)
    if any(x[0] == u.id for x in baza.duel_natija(k)):
        return await natija(m, k)
    t = f"⚔️ <b>{e(d[2])} sizni bellashuvga chaqirdi!</b>\n\n" if d[1] != u.id else "⚔️ <b>Bellashuv</b>\n\n"
    await m.answer(t + "10 ta savol, hammasi ShNQ dan. Vaqt birinchi savoldan hisoblanadi.\nTayyor bo‘lsangiz, boshlang.", reply_markup=KB([IB(text="▶️ Boshlash", callback_data=f"d:{k}")]))


async def natija(m, k):
    j = duel_jadval(k)
    t = "⚔️ <b>Bellashuv natijasi</b>\n\n" + (j or "Hali hech kim ishlamadi.")
    if len(baza.duel_natija(k)) < 2:
        t += "\n\n⏳ Raqib kutilmoqda. Havolani yuboring."
    await m.answer(t, reply_markup=KB([ulash(k)], [IB(text="🔄 Natijani yangilash", callback_data=f"dn:{k}")]))


@r.callback_query(F.data.startswith("dn:"))
async def _dn(c: CallbackQuery):
    await c.answer()
    if baza.duel(c.data[3:]):
        await natija(c.message, c.data[3:])


@r.callback_query(F.data.startswith("d:"))
async def _db(c: CallbackQuery, state: FSMContext):
    k, u = c.data[2:], c.from_user
    d = baza.duel(k)
    if not d:
        return await c.answer("Bu bellashuv topilmadi. Yangisini boshlang.", show_alert=True)
    if any(x[0] == u.id for x in baza.duel_natija(k)):
        await c.answer("Siz bu bellashuvda qatnashgansiz.")
        return await natija(c.message, k)
    await c.answer()
    baza.duel_boshla(k, u.id, qisqa(u.first_name), time.time())
    await sinov.ochish(c.message, state, "⚔️ Bellashuv", [_ID[x] for x in d[3].split(",") if x in _ID], duel=k)


async def tugadi(c, k, a, b):
    u = c.from_user
    baza.duel_tugat(k, u.id, a, b, time.time())
    await natija(c.message, k)
    asl, d = til.TIL.get(), baza.duel(k)
    for x in {y[0] for y in baza.duel_natija(k)[:10]} | {d[1]}:       # boshqa qatnashchilar va chaqirgan odamga xabar
        if x == u.id:
            continue
        til.TIL.set(baza.til(x) or "uz")
        try:
            await c.bot.send_message(x, f"⚔️ <b>{e(qisqa(u.first_name))} bellashuvni tugatdi!</b>\n\n{duel_jadval(k)}", reply_markup=KB([IB(text="▶️ Boshlash", callback_data=f"d:{k}")]) if not any(y[0] == x for y in baza.duel_natija(k)) else None)
        except Exception as z:
            logging.warning("Bellashuv xabari: %s", z)
    til.TIL.set(asl)


# ================================================================ SERTIFIKAT
def _tozala(s):
    s = re.sub(r"\s+", " ", s or "").strip().replace("`", "‘").replace("'", "‘").replace("ʻ", "‘")
    return s if 3 <= len(s) <= 45 and re.fullmatch(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳÀ-ž‘’ʼ.\- ]+", s) and len(re.findall(r"[^\W\d_]", s)) >= 3 else None


def _oson(mavzu):
    x = til.matn(mavzu)
    return x.split(" ", 1)[1] if " " in x else x


async def sert_ber(m, uid, mavzu, ism):
    b = baza.test_eng(uid, mavzu)
    eski = baza.sert_ol(uid=uid, mavzu=mavzu)
    k = eski[0][0] if eski else kod()
    sana = eski[0][6] if eski and eski[0][4:6] == b else datetime.now(baza.TZ).strftime("%d.%m.%Y")
    baza.sert_yoz(k, uid, ism, mavzu, *b, sana, til.TIL.get())
    baza.amal("Sertifikat")
    await sert_yubor(m, k)


def _arg(S):
    k, _, ism, mavzu, a, b, sana, _ = S
    return ism, _oson(mavzu), a, b, sana, f"AH-{k}", til.TIL.get(), havola("s_" + k)


async def sert_yubor(m, k):
    S = baza.sert_ol(kod=k)[0]
    x = await asyncio.to_thread(sertifikat.png, *_arg(S))
    await m.answer_photo(BufferedInputFile(x, f"ARCHHELP_AH-{k}.png"), caption=f"🎓 <b>Sertifikatingiz tayyor!</b>\n\nMavzu: {e(S[3])}\nNatija: <b>{S[4]} / {S[5]}</b> ({round(100 * S[4] / S[5])}%)\n\nQR kod orqali uning haqiqiyligini tekshirsa bo‘ladi.",
                         reply_markup=KB([IB(text="📄 PDF (chop etish uchun)", callback_data=f"spdf:{k}")], [IB(text="✏️ Ismni o‘zgartirish", callback_data=f"sism:{k}")]))


async def ism_sora(m, state, mavzu):
    await state.set_state(Sert.ism)
    await state.set_data(dict(mavzu=mavzu))
    await m.answer("🎓 <b>Sertifikat</b>\n\nIsm va familiyangizni yozing. Sertifikatga aynan shunday yoziladi.\nMasalan: Alisher Karimov", reply_markup=menyu.kb([[menyu.BOSH]], "Ism Familiya"))


@r.callback_query(F.data.startswith("sert:"))
async def _sert(c: CallbackQuery, state: FSMContext):
    await c.answer()
    mavzu, u = sinov._M[int(c.data[5:])], c.from_user.id
    b = baza.test_eng(u, mavzu)
    if not b or b[0] / b[1] < .9:
        return await c.message.answer("Sertifikat uchun shu mavzuda kamida 90% to‘plang.")
    ism = baza.soz(u)[1]
    await (sert_ber(c.message, u, mavzu, ism) if ism else ism_sora(c.message, state, mavzu))


@r.message(Sert.ism, F.text, ~F.text.in_(menyu.CHIQISH), ~F.text.startswith("/"))
async def _ism(m: Message, state: FSMContext):
    s = _tozala(m.text)
    if not s:
        return await m.answer("❌ Faqat harflar bilan yozing, 3 tadan 45 tagacha belgi. Masalan: Alisher Karimov")
    mavzu = (await state.get_data())["mavzu"]
    baza.soz_yoz(m.from_user.id, ism=s)
    await state.clear()
    await sert_ber(m, m.from_user.id, mavzu, s)
    await m.answer("Kerakli bo‘limni tanlang:", reply_markup=sinov.mkb())


async def _meniki(c, k):
    S = baza.sert_ol(kod=k)
    if S and S[0][1] == c.from_user.id:
        return S[0]
    await c.answer("❌ Bunday raqamli sertifikat topilmadi.", show_alert=True)


@r.callback_query(F.data.startswith("sism:"))
async def _sism(c: CallbackQuery, state: FSMContext):
    S = await _meniki(c, c.data[5:])
    if S:
        await c.answer()
        await ism_sora(c.message, state, S[3])


@r.callback_query(F.data.startswith("spdf:"))
async def _spdf(c: CallbackQuery):
    S = await _meniki(c, c.data[5:])
    if S:
        await c.answer("⏳")
        await c.message.answer_document(BufferedInputFile(await asyncio.to_thread(sertifikat.pdf, *_arg(S)), f"ARCHHELP_AH-{S[0]}.pdf"))


@r.callback_query(F.data.startswith("sk:"))
async def _sk(c: CallbackQuery):
    if await _meniki(c, c.data[3:]):
        await c.answer()
        await sert_yubor(c.message, c.data[3:])


@r.message(F.text == "🎓 Sertifikatlarim")
async def _sertlar(m: Message):
    u = m.from_user.id
    S = baza.sert_ol(uid=u)
    bor = {x[3] for x in S}
    yangi = [(i, x) for i, x in enumerate(sinov._M) if x not in bor and (b := baza.test_eng(u, x)) and b[0] / b[1] >= .9]
    if not S and not yangi:
        return await m.answer("🎓 <b>Sertifikat</b>\n\nHali sertifikatingiz yo‘q. Istalgan mavzudagi testdan kamida 90% to‘plang, ismingiz yozilgan sertifikat beriladi.", reply_markup=sinov.mkb())
    await m.answer("🎓 <b>Sertifikatlarim</b>\n\nKerakligini tanlang:", reply_markup=InlineKeyboardMarkup(
        inline_keyboard=[[IB(text=f"{til.matn(x[3])}: {round(100 * x[4] / x[5])}%", callback_data=f"sk:{x[0]}")] for x in S] + [[IB(text=f"➕ {til.matn(x)}", callback_data=f"sert:{i}")] for i, x in yangi]))
