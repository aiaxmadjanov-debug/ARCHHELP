"""Menyu, profil, reyting, do'kon, kunlik sovg'a, guruhga qo'shilish va admin."""
import asyncio
import logging
import random
from datetime import datetime

from aiogram import BaseMiddleware, F, Router
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, ChatMemberUpdated, KeyboardButton, Message, ReplyKeyboardMarkup

from archhelp.sozlama import ADMIN_ID

from . import juft, ombor
from .changalzor import BIZOH, BUYUM, TOSH, Changalzor
from .chizma import FIGURA
from .asos import DARAJA, FAOL, IB, KB, OYIN, T, XONA, YUTUQ, bugungi, daraja, e, havola, ism, orin, rasm_yubor, yubor, yutuq
from .turnir import Turnir

r = Router()
GURUHDA = F.chat.type.in_({"group", "supergroup"})
SHAXSIY = F.chat.type == "private"
_kb = lambda *q: ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t) for t in x] for x in q], resize_keyboard=True, input_field_placeholder="O‘yin tanlang 👇")
MENYU = _kb([OYIN["chz"]], [OYIN["tqq"]], ["👥 Guruhga qo‘shish", "🏆 Reyting"], ["👤 Profilim", "💎 Toshlarim"], ["🎁 Kunlik sovg‘a", "📋 Vazifalar"], ["🛍 Do‘kon", "❓ Yordam"])
QOIDA = {
    "chz": "Zar tashlab, xavfli yo‘ldan o‘tasiz. Ibodatxonaga birinchi yetgan yutadi!\n\n🟢 oldinga, 🔴 orqaga, 🕳 boshiga\n🪜 arqon yuqoriga, 🐍 ilon pastga\n🐯 xavf: hamma birga qochadi, ❤️ 3 ta\n❓ jumboq, ✊ duel, 🌀 sehr\n🎁 qutida buyum, 💎 xazinada tosh\n\nYo‘l 50 dan 500 katakkacha. Yakka, do‘stlar bilan yoki jamoa bo‘lib o‘ynaladi.",
    "tqq": "Tosh qaychini, qaychi qog‘ozni, qog‘oz toshni yengadi. 3 ta raund yutgan g‘olib bo‘ladi.\n\n🤖 Bot odatingizni kuzatadi, bir xil bosavermang 😏\n👥 Guruhda turnir bo‘ladi: oxirida bitta chempion qoladi."}
DOKON = [("🍀", 40), ("⚡", 60), ("🌟", 80), ("🐺", 120), ("🦁", 120), ("🦅", 150), ("🐉", 250), ("🚀", 300), ("💎", 500), ("🦄", 700)]


class Yoz(BaseMiddleware):
    """Odam va guruhni bazaga yozadi. Guruhdagi oddiy suhbatga aralashmaydi."""
    async def __call__(self, handler, ev, data):
        u = ev.from_user
        if not u or u.is_bot:
            return
        m = ev if isinstance(ev, Message) else ev.message
        if m is None:
            return
        sh = m.chat.type == "private"
        if sh or isinstance(ev, CallbackQuery) or m.chat.id in FAOL or (ev.text or "").startswith("/"):
            tur = ombor.saqla(u, sh)
            if tur:
                navbat(tur, u.id, u.full_name, u.username)
            if not sh:
                if ombor.guruh(m.chat.id, m.chat.title):
                    navbat("guruh", m.chat.id, m.chat.title)
        return await handler(ev, data)


# ================================================================ BOSH MENYU
def guruh_menyusi():
    B = [T(x, f"g:{k}") for k, x in OYIN.items()]
    return KB(*[B[i:i + 2] for i in range(0, len(B), 2)], [T("🏆 Guruh reytingi", "g:reyting")])


QOSH = lambda: [IB(text="👥 Guruhga qo‘shish", url=havola("oyin", "startgroup"))]


@r.message(CommandStart(), SHAXSIY)
async def _start(m: Message, command: CommandObject):
    p = command.args or ""
    if p[:4] == "chz_":
        o = XONA.get(p[4:])
        await m.answer("🌴 Changalzorga xush kelibsiz!", reply_markup=MENYU)
        x = await o.qoshil(m.from_user.id, m.chat.id) if o else "Bu xona yopilgan. Yangisini oching."
        return await m.answer(f"ℹ️ {x}") if x else None
    if p[:4] == "tqq_":
        await m.answer("🎮 Raqibingiz topildi, boshladik!", reply_markup=MENYU)
        x = await juft.qabul(m.bot, p.split("_", 1)[1], m.from_user)
        return await m.answer(f"ℹ️ {x}", reply_markup=MENYU) if x else None
    await m.answer(f"🎮 <b>Salom, {ism(m.from_user.id)}!</b>\n\n<b>Game Time</b> ga xush kelibsiz. Zerikish tugadi 😎\n\n🌴 Changalzorda sarguzashtga chiqing yoki ✊ Tosh-Qaychi-Qog‘ozda bellashing.\n🤖 Bot bilan, 👤 do‘stlar bilan yoki 👥 guruhda jamoa bo‘lib.\n🪙 Tanga yig‘ing, darajangizni oshiring va hafta chempioni bo‘ling 👑\n\nO‘yinni tanlang 👇", reply_markup=MENYU)


@r.message(CommandStart(), GURUHDA)
@r.message(Command("oyin", "oyinlar", "menu"), GURUHDA)
async def _gmenyu(m: Message):
    await m.answer("🎮 <b>Nima o‘ynaymiz?</b>", reply_markup=guruh_menyusi())


@r.message(Command("oyin", "oyinlar", "menu"))
async def _smenyu(m: Message):
    await m.answer("🎮 O‘yinni tanlang 👇", reply_markup=MENYU)


@r.callback_query(F.data == "m:menyu")
async def _mm(c: CallbackQuery):
    await c.answer()
    await c.message.answer("🎮 O‘yinni tanlang 👇", reply_markup=MENYU)


def oyin_xabari(k):
    q = {"chz": [[T("🤖 Botlar bilan", "b:chz"), T("👤 Do‘stlar bilan", "d:chz")]], "tqq": [[T("🤖 Bot bilan", "b:tqq"), T("👤 Do‘st bilan", "d:tqq")]]}[k]
    return f"<b>{OYIN[k]}</b>\n\n{QOIDA[k]}", KB(*q, QOSH())


@r.callback_query(F.data == "m:chz")
async def _mchz(c: CallbackQuery):
    await c.answer()
    t, k = oyin_xabari("chz")
    await c.message.answer(t, reply_markup=k)


@r.message(SHAXSIY, F.text.in_(set(OYIN.values())))
async def _tanla(m: Message):
    t, k = oyin_xabari(next(k for k, v in OYIN.items() if v == m.text))
    await m.answer(t, reply_markup=k)


@r.message(SHAXSIY, F.text == "👥 Guruhga qo‘shish")
async def _qosh(m: Message):
    await m.answer("👥 <b>Guruhda o‘ynash</b>\n\n1. Pastdagi tugmani bosib guruhni tanlang.\n2. Guruhda /oyin deb yozing.", reply_markup=KB(QOSH()))


# ================================================================ O'YINNI BOSHLASH
@r.callback_query(F.data.startswith("b:"))
async def _bot_bilan(c: CallbackQuery):
    k, u = c.data[2:], c.from_user.id
    if c.message.chat.type != "private":
        return await c.answer("Bot bilan shaxsiy chatda o‘ynang.", show_alert=True)
    await c.answer()
    if k == "tqq":
        juft.fon(juft.TqqBot(c.bot, [u]).yur())
    elif k == "chz":
        Changalzor(c.bot, [u], u, botlar=2).boshla()


@r.callback_query(F.data.startswith("d:"))
async def _dost_bilan(c: CallbackQuery):
    await c.answer()
    if c.data[2:] == "chz":
        return Changalzor(c.bot, [c.from_user.id], c.from_user.id, havolali=True).boshla() and None
    if c.data[2:] == "tqq":
        _, t, k = juft.taklif_xabari(c.data[2:], c.from_user.id)
        await c.message.answer(t, reply_markup=k, disable_web_page_preview=True)


@r.callback_query(F.data.startswith("rev:"))
async def _revansh(c: CallbackQuery):
    _, tur, raqib = c.data.split(":")
    u = c.from_user.id
    kut = next((k for k, x in juft.TAKLIF.items() if x[0] == tur and x[1] == int(raqib) and x[3] == u), None)
    if kut:                                                  # ikkalasi ham revansh bosgan
        await c.answer("Boshladik! 🔥")
        return await juft.qabul(c.bot, kut, c.from_user)
    if any(x[0] == tur and x[1] == u and x[3] == int(raqib) for x in juft.TAKLIF.values()):
        return await c.answer("Taklif yuborilgan, javobini kutamiz ⏳")
    if tur != "tqq" or not ombor.q("SELECT 1 FROM odam WHERE id=? AND faol=1", int(raqib)):
        return await c.answer("Raqib topilmadi.", show_alert=True)
    k, _, _ = juft.taklif_xabari(tur, u, int(raqib))
    m = await yubor(c.bot, int(raqib), f"😤 <b>{ism(u)}</b> revansh so‘rayapti!\n{OYIN[tur]}", KB([T("🔥 Qabul qilaman", f"qb:{k}")]))
    await c.answer("Taklif yuborildi ⏳" if m else "Raqibga yetib bormadi.", show_alert=not m)


@r.callback_query(F.data.startswith("qb:"))
async def _qb(c: CallbackQuery):
    x = await juft.qabul(c.bot, c.data[3:], c.from_user)
    await c.answer(x or "Boshladik! 🔥", show_alert=bool(x))


async def guruhda(bot, m, u, k):
    """Guruhda o'yin ochadi. Xato bo'lsa qisqa matn qaytaradi."""
    chat, mavzu = m.chat.id, m.message_thread_id if m.is_topic_message else None
    if chat in FAOL:
        return "Bu guruhda o‘yin ketyapti. To‘xtatish: /stop"
    if k == "chz":
        Changalzor(bot, [chat], u.id, m.chat.title or "", mavzu).boshla()
    else:
        Turnir(bot, chat, u.id, m.chat.title or "", mavzu).boshla()


@r.callback_query(F.data.startswith("g:"))
async def _g(c: CallbackQuery):
    k, m = c.data[2:], c.message
    if m.chat.type == "private":
        return await c.answer()
    if k == "menyu":
        await c.answer()
        return await m.answer("🎮 <b>Nima o‘ynaymiz?</b>", reply_markup=guruh_menyusi())
    if k == "reyting":
        await c.answer()
        return await m.answer(guruh_reytingi(m.chat))
    if k in OYIN:
        x = await guruhda(c.bot, m, c.from_user, k)
        await c.answer(x, show_alert=bool(x))


BUYRUQ = {"changalzor": "chz", "tqq": "tqq"}


@r.message(Command(*BUYRUQ))
async def _buyruq(m: Message, command: CommandObject):
    k = BUYRUQ[command.command]
    if m.chat.type == "private":
        t, kb = oyin_xabari(k)
        return await m.answer(t, reply_markup=kb)
    x = await guruhda(m.bot, m, m.from_user, k)
    if x:
        await m.answer(x)


@r.message(Command("stop"), GURUHDA)
async def _stop(m: Message):
    o = FAOL.get(m.chat.id)
    if not o:
        return await m.answer("Hozir o‘yin yo‘q. Boshlash: /oyin")
    if m.from_user.id != o.egasi and (await m.bot.get_chat_member(m.chat.id, m.from_user.id)).status not in ("creator", "administrator"):
        return await m.answer("O‘yinni uni ochgan odam yoki guruh admini to‘xtata oladi.")
    o.v.cancel()
    await m.answer("🛑 O‘yin to‘xtatildi.", reply_markup=KB([T("🎮 O‘yinlar", "g:menyu")]))


@r.message(Command("stop"), SHAXSIY)
async def _sstop(m: Message):
    o = FAOL.get(m.chat.id)
    if not o:
        return await m.answer("Hozir o‘yin yo‘q.", reply_markup=MENYU)
    if len(o.C) > 1 and o.egasi != m.from_user.id:
        return await m.answer("Bu xonani uni ochgan odam to‘xtata oladi.")
    for x in o.C:
        await yubor(m.bot, x, "🛑 O‘yin to‘xtatildi.")
    o.v.cancel()


@r.callback_query(F.data.startswith("o:"))
async def _tugma(c: CallbackQuery):
    _, k, x = c.data.split(":", 2)
    o = XONA.get(k)
    if not o:
        return await c.answer("Bu o‘yin tugagan. Yangisini boshlang 🎮", show_alert=True)
    await o.tugma(c, x)


# ================================================================ PROFIL, REYTING, SOVG'A, DO'KON
def profil(uid):
    o = ombor.odam(uid)
    d, k = daraja(o["xp"])
    S = ombor.q("SELECT oyin,oynadi,yutdi FROM stat WHERE id=? ORDER BY oynadi DESC", uid)
    n, y = sum(x[1] for x in S), sum(x[2] for x in S)
    t = f"👤 <b>{ism(uid)}</b>\n\n{d}   ⭐ {o['xp']} tajriba\n"
    if k:
        a = max(x for x, _ in DARAJA if x <= o["xp"])
        b = round(10 * (o["xp"] - a) / (k[0] - a))
        t += f"{'▰' * b}{'▱' * (10 - b)}  {k[1]} gacha {k[0] - o['xp']}\n"
    t += f"🪙 {o['tanga']} tanga\n\n🎮 O‘yinlar: {n}   🏆 G‘alaba: {y}" + (f" ({round(100 * y / n)}%)" if n else "") + f"\n🔥 Seriya: {o['seriya']}   Rekord: {o['rekord']}\n🎖 Sardor bo‘lgan: {o['sardor']} marta\n"
    if S:
        t += "\n" + "\n".join(f"{OYIN[x[0]]}: {x[2]} / {x[1]}" for x in S if x[0] in OYIN) + "\n"
    Y = [x for x in o["yutuq"].split(",") if x in YUTUQ]
    return t + f"\n🏅 <b>Yutuqlar: {len(Y)} / {len(YUTUQ)}</b>\n" + "\n".join(f"{YUTUQ[x][0]} {YUTUQ[x][1]}" if x in Y else f"🔒 <i>{YUTUQ[x][1]}</i>" for x in YUTUQ)


@r.message(F.text == "👤 Profilim", SHAXSIY)
@r.message(Command("profil"))
async def _profil(m: Message):
    await m.answer(profil(m.from_user.id))


def _reyt(R, uid=None):
    return "\n".join(f"{orin(i)} {(x[2] + ' ') if x[2] else ''}{e((x[1] or 'O‘yinchi').split(' ')[0][:18])}: <b>{x[3]}</b>{'  ← siz' if x[0] == uid else ''}" for i, x in enumerate(R))


def guruh_reytingi(chat):
    R = ombor.reyting(chat.id)
    t = ombor.q("SELECT id FROM toj WHERE chat=?", chat.id)
    return f"🏆 <b>{e(chat.title or 'Guruh')}: haftalik reyting</b>\n\n" + (_reyt(R) or "Bu hafta hali o‘yin bo‘lmadi. Boshlash: /oyin") + (f"\n\n👑 O‘tgan hafta chempioni: {ism(t[0][0], chat.id)}" if t else "") + "\n\nDushanba kuni yangi chempion e’lon qilinadi!"


@r.message(F.text == "🏆 Reyting", SHAXSIY)
@r.message(Command("reyting"))
async def _reyting(m: Message):
    if m.chat.type != "private":
        return await m.answer(guruh_reytingi(m.chat))
    u = m.from_user.id
    A = ombor.reyting()
    B = ombor.q("SELECT id,ism,nishon,xp FROM odam WHERE xp>0 ORDER BY xp DESC,id LIMIT 5")
    j = ombor.q("SELECT ball FROM hafta WHERE id=? AND chat=0 AND hafta=?", u, ombor.dushanba())
    o = f"\n\n👤 Sizning o‘rningiz: {ombor.q('SELECT COUNT(*) FROM hafta WHERE chat=0 AND hafta=? AND ball>?', ombor.dushanba(), j[0][0])[0][0] + 1}, ball: {j[0][0]}" if j else ""
    await m.answer("🏆 <b>Shu hafta eng zo‘rlari</b>\n\n" + (_reyt(A, u) or "Bu hafta hali hech kim o‘ynamadi. Birinchi bo‘ling!") + o + ("\n\n💎 <b>Barcha vaqtlar</b>\n" + _reyt(B, u) if B else ""))


@r.message(F.text == "🎁 Kunlik sovg‘a", SHAXSIY)
async def _sovga(m: Message):
    u = m.from_user.id
    o = ombor.odam(u)
    if o["sovga"] == ombor.bugun():
        h = datetime.now(ombor.TZ)
        q = 24 * 60 - h.hour * 60 - h.minute
        return await m.answer(f"🎁 Bugungi sovg‘ani oldingiz. Keyingisi {q // 60} soat {q % 60} daqiqadan keyin.\n🔥 Ketma-ket: {o['ketma']} kun")
    k = o["ketma"] + 1 if o["sovga"] == ombor.bugun(1) else 1
    n = random.randint(8, 15) + min(k, 10) * 2
    ombor.y("UPDATE odam SET sovga=?,ketma=? WHERE id=?", ombor.bugun(), k, u)
    ombor.tanga(u, n)
    L = []
    if k >= 7:
        yutuq(u, "hafta", L)
    await m.answer(f"🎁 Qutini ochdingiz... <b>+{n} 🪙</b>!\n\n🔥 Ketma-ket: {k} kun. Ertaga ham kiring, sovg‘a kattalashadi" + ("\n" + "\n".join(L) if L else ""))


@r.message(F.text == "📋 Vazifalar", SHAXSIY)
async def _vazifa(m: Message):
    await m.answer("📋 <b>Bugungi vazifalar</b>\n\n" + "\n\n".join(f"{'✅' if n >= k else '▫️'} {t}\n{'▰' * min(n, k)}{'▱' * max(k - n, 0)}  {min(n, k)}/{k}   +{p} 🪙" for _, t, k, p, n in bugungi(m.from_user.id)) + "\n\nHar kuni yangi vazifalar beriladi.")


FNARX = [150, 200, 200, 250, 300, 300, 400, 500]


def dokon(uid):
    o = ombor.odam(uid)
    bor = o["bor"].split()
    N = DOKON + [(x, 0) for x in bor if x[0] != "f" and x not in dict(DOKON)]
    B = [T(f"{x} {'✅' if x == o['nishon'] else 'taqish' if x in bor else str(n) + ' 🪙'}", f"dk:{x}") for x, n in N]
    G = [T(f"{x} {'✅' if x == o['figura'] else 'olish' if 'f' + x in bor else str(n) + ' 🪙'}", f"df:{i}") for i, (x, n) in enumerate(zip(FIGURA, FNARX))]
    return (f"🛍 <b>Do‘kon</b>\n\n🪙 Sizda: {o['tanga']} tanga\n\n<b>Yuqoridagilar: nishon.</b> Ismingiz yonida hamma joyda ko‘rinadi. Hozir: {ism(uid)}\n<b>Pastdagilar: figura.</b> Changalzor taxtasida siz bo‘lib yuradi"
            f"{', hozir ' + o['figura'] if o['figura'] else ''}.\n\nTanga sarflasangiz, daraja va reyting kamaymaydi.", KB(*[B[i:i + 3] for i in range(0, len(B), 3)], [T("— 🌴 Figuralar —", "dk:-")], *[G[i:i + 3] for i in range(0, len(G), 3)]))


def _sotib(o, kalit, narx):
    """Sotib oladi. Tanga yetmasa, yetishmagan miqdorni qaytaradi."""
    if kalit in o["bor"].split():
        return 0
    return 0 if ombor.y("UPDATE odam SET tanga=tanga-?,bor=bor||' '||? WHERE id=? AND tanga>=?", narx, kalit, o["id"], narx) else narx - o["tanga"]


@r.message(F.text == "🛍 Do‘kon", SHAXSIY)
async def _dokon(m: Message):
    t, k = dokon(m.from_user.id)
    await m.answer(t, reply_markup=k)


@r.callback_query(F.data.startswith("dk:") | F.data.startswith("df:"))
async def _ol(c: CallbackQuery):
    o, x = ombor.odam(c.from_user.id), c.data[3:]
    if x == "-":
        return await c.answer()
    if c.data[1] == "f":
        x, ustun, kalit = FIGURA[int(x)], "figura", "f" + FIGURA[int(x)]
        narx = FNARX[FIGURA.index(x)]
    else:
        ustun, kalit, narx = "nishon", x, dict(DOKON).get(x)
        if narx is None and x not in o["bor"].split():
            return await c.answer("Bu nishon faqat sandiqdan chiqadi 🎁", show_alert=True)
    kam = _sotib(o, kalit, narx)
    if kam:
        return await c.answer(f"Yana {kam} tanga kerak. O‘ynab yig‘ing 💪", show_alert=True)
    yech = x == o[ustun]
    ombor.y(f"UPDATE odam SET {ustun}=? WHERE id=?", "" if yech else x, o["id"])
    await c.answer("Yechildi" if yech else f"{x} Sizga yarashdi!")
    t, k = dokon(o["id"])
    try:
        await c.message.edit_text(t, reply_markup=k)
    except Exception:
        pass


@r.message(F.text == "💎 Toshlarim", SHAXSIY)
async def _toshlar(m: Message):
    B = dict(ombor.q("SELECT tur,soni FROM tosh WHERE id=?", m.from_user.id))
    await m.answer(f"💎 <b>Toshlar kolleksiyasi: {len(B)} / 7</b>\n\n" + "\n".join(f"{x[0]} <b>{x[1]}</b> ×{B[i]}" if i in B else f"🔒 <i>{x[1]}</i>{' (juda nodir)' if x[2] < 8 else ''}" for i, x in enumerate(TOSH)) + "\n\nToshlar Changalzordagi 💎 kataklardan topiladi. 7 xilini yiqqan <b>Changalzor hukmdori</b> bo‘ladi va 100 🪙 oladi.")


@r.message(F.text == "❓ Yordam", SHAXSIY)
@r.message(Command("yordam", "help"))
async def _yordam(m: Message):
    await m.answer("❓ <b>Qanday o‘ynaladi?</b>\n\n" + "\n\n".join(f"<b>{OYIN[k]}</b>\n{v}" for k, v in QOIDA.items()) + "\n\n<b>🎒 Buyumlar</b>\n" + "\n".join(f"{BUYUM[k][0]} {BUYUM[k][1]}: {BIZOH[k]}" for k in BUYUM)
                   + "\n\n<b>🎖 Sardor</b>\nJamoa a’zolari o‘z sardorini ovoz bilan saylaydi. U yo‘l uzunligini tanlaydi, buyumlarni ishlatadi, uxlab qolgan a’zo o‘rniga zar tashlaydi.\n\n<b>🎲 Zar</b>\nZarni Telegram serveri tashlaydi, bot unga ta’sir qilolmaydi.\n\n<b>Guruhda</b>: /oyin menyu, /reyting reyting, /stop to‘xtatish.\n\n🪙 Tangalar faqat o‘yin uchun, ular pulga almashtirilmaydi.")


# ================================================================ GURUHGA QO'SHILISH, KELDI/KETDI
_NAV = []


def navbat(tur, i, nom, un=None):
    if i != ADMIN_ID:
        _NAV.append((tur, i, nom, un))


_B = {"keldi": "🟢 Yangi o‘yinchi", "qaytdi": "🔵 Qaytib keldi", "ketdi": "🔴 Botdan chiqib ketdi", "guruh": "🟣 Yangi guruh", "guruhdan": "⚫ Guruhdan chiqarildi"}


async def tushir(bot):
    while _NAV:
        L = _NAV[:20]
        del _NAV[:20]
        n, g = ombor.q("SELECT (SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1),(SELECT COUNT(*) FROM guruh WHERE faol=1)")[0]
        kim = lambda x: (e(x[2] or "") if x[0].startswith("guruh") else f'<a href="tg://user?id={x[1]}">{e(x[2] or "Ismsiz")}</a>') + (f" (@{x[3]})" if x[3] else "")
        await yubor(bot, ADMIN_ID, "\n".join(f"{_B[x[0]]}: {kim(x)}" for x in L) + f"\n\n👥 O‘yinchilar: {n}   💬 Guruhlar: {g}")


@r.my_chat_member()
async def _azo(ev: ChatMemberUpdated):
    s = ev.new_chat_member.status
    if ev.chat.type == "private":
        if s == "kicked":
            if ombor.ketdi(ev.from_user.id):
                navbat("ketdi", ev.from_user.id, ev.from_user.full_name, ev.from_user.username)
        elif s == "member" and ombor.odam(ev.from_user.id):
            t = ombor.saqla(ev.from_user, True)
            if t:
                navbat(t, ev.from_user.id, ev.from_user.full_name, ev.from_user.username)
        return
    if ev.chat.type not in ("group", "supergroup"):
        return
    if s in ("left", "kicked"):
        ombor.guruh(ev.chat.id, ev.chat.title, 0)
        return navbat("guruhdan", ev.chat.id, ev.chat.title)
    if ombor.guruh(ev.chat.id, ev.chat.title):
        navbat("guruh", ev.chat.id, ev.chat.title)
    if ev.old_chat_member.status in ("left", "kicked"):
        await yubor(ev.bot, ev.chat.id, "🎮 <b>Salom! Zerikish tugadi.</b>\n\n🌴 Changalzorda jamoa bo‘lib sarguzasht, ✊ Tosh-Qaychi-Qog‘oz turniri... Har hafta guruh chempioni aniqlanadi 👑\n\nNima o‘ynaymiz?", guruh_menyusi())


# ================================================================ ADMIN
@r.message(Command("admin"), SHAXSIY, F.from_user.id == ADMIN_ID)
async def _admin(m: Message):
    x = lambda s, *a: ombor.q(s, *a)[0][0] or 0
    s = ombor.bugun()
    S = ombor.q("SELECT oyin,SUM(oynadi) n FROM stat GROUP BY 1 ORDER BY 2 DESC")
    G = ombor.q("SELECT nom FROM guruh WHERE faol=1 ORDER BY kelgan DESC LIMIT 10")
    await m.answer(f"👑 <b>Game Time: hisobot</b>\n\n👥 O‘yinchilar: <b>{x('SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1')}</b> ta\n🟢 Bugun qo‘shildi: {x('SELECT COUNT(*) FROM odam WHERE shaxsiy=1 AND kelgan>=?', s)} ta\n🔴 Chiqib ketgan: {x('SELECT COUNT(*) FROM odam WHERE faol=0')} ta\n"
                   f"🔥 Bugun o‘ynadi: {x('SELECT COUNT(DISTINCT id) FROM vazifa WHERE sana=?', s)} ta\n💬 Guruhlar: {x('SELECT COUNT(*) FROM guruh WHERE faol=1')} ta\n🎮 Hozir ketayotgan o‘yinlar: {len(XONA)} ta"
                   + ("\n\n<b>O‘yinlar</b> (ishtirok soni)\n" + "\n".join(f"{OYIN.get(a, a)}: {b}" for a, b in S) if S else "") + ("\n\n<b>Oxirgi guruhlar</b>\n" + "\n".join("• " + e(g[0] or "") for g in G) if G else "") + "\n\n📣 Hammaga xabar: xabarni yozing, keyin unga javob qilib /xabar deb yozing.")


@r.message(Command("xabar"), SHAXSIY, F.from_user.id == ADMIN_ID)
async def _xabar(m: Message):
    if not m.reply_to_message:
        return await m.answer("Avval xabarni yozing, keyin unga javob qilib /xabar deb yozing.")
    n = ombor.q("SELECT COUNT(*) FROM odam WHERE faol=1 AND shaxsiy=1 AND id<>?", ADMIN_ID)[0][0]
    await m.reply_to_message.reply(f"👆 Shu xabar {n} ta o‘yinchiga yuborilsinmi?", reply_markup=KB([T("✅ Yuborish", f"xb:{m.reply_to_message.message_id}"), T("❌ Bekor", "xb:0")]))


_YUB = set()


@r.callback_query(F.data.startswith("xb:"), F.from_user.id == ADMIN_ID)
async def _xb(c: CallbackQuery):
    i = int(c.data[3:])
    await c.answer()
    if not i or i in _YUB:
        return await c.message.edit_text("❌ Bekor qilindi." if not i else "Bu xabar yuborilgan.")
    _YUB.add(i)
    await c.message.edit_text("⏳ Yuborilmoqda...")
    ok = yoq = 0
    for (u,) in ombor.q("SELECT id FROM odam WHERE faol=1 AND shaxsiy=1 AND id<>?", ADMIN_ID):
        try:
            await c.bot.copy_message(u, c.message.chat.id, i)
            ok += 1
        except TelegramForbiddenError:
            ombor.ketdi(u)
            yoq += 1
        except Exception as x:
            logging.warning("O'yin xabari %s: %s", u, x)
            yoq += 1
        await asyncio.sleep(.05)
    await c.message.answer(f"✅ Yuborildi: {ok} ta\n🔴 Yetib bormadi: {yoq} ta")


# ================================================================ HAFTA CHEMPIONI
async def chempionlar(bot):
    """Dushanba: har guruhning o'tgan hafta chempionini e'lon qiladi."""
    h = ombor.dushanba(1)
    for g, nom in ombor.q("SELECT id,nom FROM guruh WHERE faol=1"):
        R = ombor.reyting(g, h)
        ombor.y("DELETE FROM toj WHERE chat=?", g)
        if len(R) < 2:
            continue
        u = R[0][0]
        ombor.y("INSERT OR REPLACE INTO toj VALUES(?,?,?)", g, u, h)
        ombor.y("UPDATE odam SET tanga=tanga+50,xp=xp+50 WHERE id=?", u)
        yutuq(u, "chempion", [])
        await rasm_yubor(bot, g, u, "hafta", nom or "Guruh", f"👑 <b>Hafta chempioni: {ism(u, g)}!</b>  +50 🪙\n\n{_reyt(R[:5])}\n\nToj bir hafta davomida uning ismi yonida turadi. Kim tortib oladi? 😏", KB([T("🎮 O‘ynaymiz", "g:menyu")]))
        await asyncio.sleep(1)


# ================================================================ QOLGAN XABARLAR (eng oxirida)
@r.message(F.text)
async def _matn(m: Message):
    o = FAOL.get(m.chat.id)
    if o and not m.text.startswith("/"):
        await o.matn(m)
        if m.chat.type != "private" or o.bosqich != "xona":
            return
    if m.chat.type == "private":
        await m.answer("🎮 O‘yinni tanlang 👇", reply_markup=MENYU)
