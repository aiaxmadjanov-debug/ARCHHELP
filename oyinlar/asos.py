"""Hamma o'yin uchun umumiy narsalar: xabar yuborish, tangalar, darajalar, o'yin xonasi."""
import asyncio
import logging
import random
import secrets
from functools import partial
from html import escape

from aiogram.exceptions import TelegramBadRequest, TelegramMigrateToChat, TelegramRetryAfter
from aiogram.types import BufferedInputFile, InlineKeyboardButton as IB, InlineKeyboardMarkup

from . import ombor, rasm

e = partial(escape, quote=False)
KB = lambda *q: InlineKeyboardMarkup(inline_keyboard=[list(x) for x in q if x])
T = lambda t, d: IB(text=t, callback_data=d)
MEN = {"username": "", "id": 0, "oqiydi": False, "sahifa": False, "tirik": False}             # bot haqida, ishga tushganda to'ladi
FAOL, XONA = {}, {}                                          # chat -> o'yin; kod -> o'yin
VAZIFALAR = set()                                            # ishlayotgan asyncio vazifalari
SALYUT = "5046509860389126442"                               # 🎉 xabar effekti (faqat shaxsiy chatda)
OYIN = {"jang": "🔫 Otishma", "qoch": "🐏 Qo‘chqor jangi", "qor": "❄️ Qor jangi", "fut": "⚽ Ko‘cha futboli", "tqq": "✊ Tosh-Qaychi-Qog‘oz", "chz": "🌴 Changalzor"}
nomi = lambda k: OYIN[k].split(" ", 1)[1] if k in OYIN else "Hafta chempioni"


def kod():
    return secrets.token_hex(4)


def havola(p, tur="start"):
    return f"https://t.me/{MEN['username']}?{tur}={p}"


def fon(ish):
    async def h():
        try:
            await ish
        except asyncio.CancelledError:
            raise
        except Exception as x:
            logging.exception("O'yin xatosi: %s", x)
    v = asyncio.create_task(h())
    VAZIFALAR.add(v)
    v.add_done_callback(VAZIFALAR.discard)
    return v


KOCHGAN = {}                                                 # guruh superguruhga aylanganda: eski raqam -> yangi raqam


def kochir(eski, yangi):
    """Guruhning hamma ma'lumoti va ketayotgan o'yini yangi raqamga o'tadi."""
    if eski in KOCHGAN or eski == yangi:
        return
    KOCHGAN[eski] = yangi
    for j in ("hafta", "sok"):
        ombor.y(f"UPDATE OR IGNORE {j} SET chat=? WHERE chat=?", yangi, eski)
    ombor.y("UPDATE OR IGNORE toj SET chat=? WHERE chat=?", yangi, eski)
    if not ombor.y("UPDATE OR IGNORE guruh SET id=? WHERE id=?", yangi, eski):
        ombor.y("DELETE FROM guruh WHERE id=?", eski)
    x = ombor.holat(f"odob{eski}")
    if x:
        ombor.holat(f"odob{yangi}", x)
    L = faollar(eski)
    o = FAOL.pop(eski, None)
    if o:
        FAOL[yangi] = o
    for o in L:
        if hasattr(o, "C"):
            o.C = [yangi if c == eski else c for c in o.C]
        else:
            o.chat = yangi


async def kutish(make_request, bot, method):
    """Telegram "sekinroq" desa, kutib qayta yuboradi. Adminning menyusiga panel tugmasini qo'shadi."""
    from . import umumiy
    if getattr(method, "chat_id", None) == umumiy.ADMIN_ID and getattr(method, "reply_markup", None) == umumiy.MENYU:
        method = method.model_copy(update={"reply_markup": umumiy.MENYU_ADMIN})
    if getattr(method, "chat_id", None) in KOCHGAN:
        method = method.model_copy(update={"chat_id": KOCHGAN[method.chat_id]})
    for _ in range(3):
        try:
            return await make_request(bot, method)
        except TelegramMigrateToChat as x:
            kochir(method.chat_id, x.migrate_to_chat_id)
            method = method.model_copy(update={"chat_id": x.migrate_to_chat_id})
        except TelegramBadRequest as x:
            if type(method).__name__ == "AnswerCallbackQuery" and ("too old" in str(x) or "query ID is invalid" in str(x)):
                return True                                  # tugma bot yangilanayotganda bosilgan: amalning o'zi baribir bajariladi
            raise
        except TelegramRetryAfter as x:
            if x.retry_after > 60:
                raise
            await asyncio.sleep(x.retry_after + .5)
    return await make_request(bot, method)


async def yubor(bot, chat, t, kb=None, mavzu=None, **k):
    try:
        return await bot.send_message(chat, t, reply_markup=kb, message_thread_id=mavzu, disable_web_page_preview=True, **k)
    except Exception as x:
        if k:                                                # effekt yoki javob o'tmasa, oddiy xabar
            return await yubor(bot, chat, t, kb, mavzu)
        logging.warning("Yuborilmadi %s: %s", chat, x)


async def tahrir(bot, chat, mid, t, kb=None):
    if not mid:
        return
    try:
        await bot.edit_message_text(t, chat_id=chat, message_id=mid, reply_markup=kb, disable_web_page_preview=True)
    except Exception as x:
        if "not modified" not in str(x):
            logging.warning("Tahrirlanmadi %s: %s", chat, x)


# ================================================================ DARAJA, TANGA, YUTUQ
DARAJA = [(0, "🌱 Yangi"), (60, "🎯 Havaskor"), (200, "⚔️ Jangchi"), (500, "🎖 Usta"), (1200, "🏆 Chempion"), (3000, "💎 Afsona")]
YUTUQ = {"birinchi": ("🥇", "Birinchi g‘alaba"), "seriya3": ("🔥", "3 marta ketma-ket g‘alaba"), "seriya7": ("⚡", "7 marta ketma-ket g‘alaba"), "jang": ("🎖", "Jang qahramoni: do‘stlar otishmasida yutgan"), "qoch": ("🐏", "Qo‘chqorlar sultoni: do‘stlar jangida yutgan"), "qor": ("⛄", "Qor ustasi: do‘stlar qor jangida yutgan"), "fut": ("⚽", "Mahalla yulduzi: do‘stlar futbolida yutgan"), "tqq": ("✊", "Temir qo‘l: do‘stlar bilan Tosh-Qaychi-Qog‘ozda yutgan"),
         "chz": ("🏛", "Ibodatxonaga birinchi yetgan"), "qaytish": ("🦅", "0 ga tushib, baribir yutgan"), "uzoq": ("🚀", "200 va undan uzun yo‘lda yutgan"), "sardor": ("🎖", "Jamoa sardori bo‘lgan"),
         "tosh": ("💎", "Changalzor hukmdori: 7 xil tosh yiqqan"), "ellik": ("🏅", "50 ta g‘alaba"), "hafta": ("📅", "7 kun ketma-ket kirgan"), "chempion": ("👑", "Hafta chempioni")}
VAZIFA = {"oyna3": ("3 ta o‘yin o‘ynang", 3, 10), "yut2": ("2 marta yuting", 2, 15), "dost1": ("Do‘st bilan yoki guruhda o‘ynang", 1, 15), "xil2": ("2 xil o‘yin o‘ynang", 2, 10), "bot2": ("Botni 2 marta yuting", 2, 10)}


def daraja(xp):
    i = max(i for i, x in enumerate(DARAJA) if xp >= x[0])
    return DARAJA[i][1], (DARAJA[i + 1] if i + 1 < len(DARAJA) else None)


def bugungi(uid):
    """Har kuni 3 ta vazifa, har kimga o'zicha."""
    s = ombor.bugun()
    B = dict(ombor.q("SELECT tur,soni FROM vazifa WHERE id=? AND sana=?", uid, s))
    return [(k, *VAZIFA[k], B.get(k, 0)) for k in random.Random(f"{uid}{s}").sample(sorted(VAZIFA), 3)]


def ism(uid, chat=0, zaxira="O‘yinchi"):
    o = ombor.odam(uid)
    if not o:
        return e(zaxira)
    t = " ".join((o["ism"] or zaxira).split())
    toj = ombor.q("SELECT 1 FROM toj WHERE chat=? AND id=?", chat, uid) if chat else None
    return ("👑 " if toj else "") + (o["nishon"] + " " if o["nishon"] else "") + e(o["nik"] or t.split(" ")[0][:18] or zaxira)


def yutuq(uid, k, L):
    o = ombor.odam(uid)
    if k not in o["yutuq"].split(","):
        ombor.y("UPDATE odam SET yutuq=? WHERE id=?", ",".join(filter(None, o["yutuq"].split(",") + [k])), uid)
        ombor.tanga(uid, 10)
        L.append(f"{YUTUQ[k][0]} Yangi yutuq: <b>{YUTUQ[k][1]}</b> (+10 🪙)")


def ber(uid, oyin, tanga, yutdi, chat=0, botga=False):
    """O'yin tugagach: tanga, seriya, vazifa, yutuq, daraja. (berilgan tanga, qo'shimcha qatorlar)"""
    o = ombor.odam(uid)
    if not o:
        return 0, []
    L = []
    if botga:                                                # botdan cheksiz tanga yig'ib bo'lmaydi
        tanga = ombor.chek(f"bot{uid}", 40, tanga)
    seriya = o["seriya"] + 1 if yutdi else 0
    if yutdi and seriya >= 3 and tanga:
        tanga += min(seriya, 10)
        L.append(f"🔥 {seriya} marta ketma-ket g‘alaba! Qo‘shimcha +{min(seriya, 10)} 🪙")
    ombor.y("UPDATE odam SET seriya=?,rekord=MAX(rekord,?) WHERE id=?", seriya, seriya, uid)
    ombor.stat(uid, oyin, yutdi)
    a, _ = ombor.tanga(uid, tanga, chat)
    # vazifalar
    s, yangi = ombor.bugun(), not ombor.q("SELECT 1 FROM vazifa WHERE id=? AND sana=? AND tur=?", uid, ombor.bugun(), "_" + oyin)
    ombor.y("INSERT OR IGNORE INTO vazifa VALUES(?,?,?,1)", uid, s, "_" + oyin)
    bor = dict(oyna3=1, yut2=yutdi, dost1=not botga, xil2=yangi, bot2=botga and yutdi)
    for k, matn, kerak, mukofot, n in bugungi(uid):
        if bor[k] and n < kerak:
            ombor.y("INSERT INTO vazifa VALUES(?,?,?,1) ON CONFLICT(id,sana,tur) DO UPDATE SET soni=soni+1", uid, s, k)
            if n + 1 == kerak:
                ombor.tanga(uid, mukofot, chat)
                L.append(f"✅ Kunlik vazifa bajarildi: {matn} (+{mukofot} 🪙)")
    S = ombor.q("SELECT oyin,oynadi,yutdi FROM stat WHERE id=?", uid)
    for k, shart in (("birinchi", yutdi), ("seriya3", seriya >= 3), ("seriya7", seriya >= 7), ("ellik", sum(x[2] for x in S) >= 50)):
        if shart:
            yutuq(uid, k, L)
    b = ombor.odam(uid)["xp"]
    if daraja(b)[0] != daraja(a)[0]:
        L.append(f"🎊 Yangi daraja: <b>{daraja(b)[0]}</b>!")
    return tanga, L


async def rasm_yubor(bot, chat, uid, oyin, izoh, t, kb=None, mavzu=None):
    try:
        f = await asyncio.to_thread(rasm.golib, (ombor.odam(uid) or {}).get("ism"), nomi(oyin), izoh)
        return await bot.send_photo(chat, BufferedInputFile(f, "golib.jpg"), caption=t, reply_markup=kb, message_thread_id=mavzu)
    except Exception as x:
        logging.warning("Rasm ketmadi: %s", x)
        return await yubor(bot, chat, t, kb, mavzu)


def sandiq(uid, L, chat=0):
    """Sovg'a sandig'i: tanga, ba'zan yangi nishon."""
    NODIR = ["🐲", "🔮", "🪬", "🦂", "🌪"]
    o = ombor.odam(uid)
    yoq = [x for x in NODIR if x not in o["bor"].split()]
    r = random.random()
    if .15 <= r < .45:                                       # o'yinda ishlatiladigan kuch
        from .hisob import KUCH, kuch_ber
        k = random.choice(list(KUCH))
        kuch_ber(uid, k)
        L.append(f"🎁 Sandiqdan {KUCH[k][0]} {KUCH[k][1]} chiqdi! Keyingi o‘yinda ishlating")
    elif yoq and r < .15:
        x = random.choice(yoq)
        ombor.y("UPDATE odam SET bor=bor||' '||? WHERE id=?", x, uid)
        L.append(f"🎁 Sandiqdan nodir nishon chiqdi: {x} Do‘konda taqib oling!")
    else:
        n = random.choice([15, 20, 20, 25, 30, 40, 60])
        ombor.tanga(uid, n, chat)
        L.append(f"🎁 Sandiq ochildi: +{n} 🪙" + (" JACKPOT! 🤩" if n == 60 else ""))


MEDAL = ["🥇", "🥈", "🥉"]
orin = lambda i: MEDAL[i] if i < 3 else f"{i + 1}."


async def yakun(o, natija, izoh="", sandiqqa=None):
    """Guruh o'yini tugadi. natija: [(uid, ball matni, tanga, yutdimi)], birinchisi g'olib."""
    J, Q = [], []
    for i, (u, ball, tanga, yutdi) in enumerate(natija):
        n, L = ber(u, o.tur, tanga, yutdi, o.chat)
        J.append(f"{orin(i)} {ism(u, o.chat)}{f': {ball}' if ball else ''}  +{n} 🪙")
        if u == sandiqqa:
            sandiq(u, L, o.chat)
            L.insert(0, L.pop())
        Q += [f"{ism(u, o.chat)}: {x}" for x in L]
    t = f"🏁 <b>{OYIN[o.tur]}</b>\n\n" + "\n".join(J[:12]) + ("\n\n" + "\n".join(Q[:8]) if Q else "") + (f"\n\n{izoh}" if izoh else "")
    kb = KB([T("🔁 Yana o‘ynaymiz", f"g:{o.tur}"), T("🎮 Boshqa o‘yin", "g:menyu")])
    if natija and natija[0][3]:
        await rasm_yubor(o.bot, o.chat, natija[0][0], o.tur, f"{o.nom or 'Guruh'}  •  {len(natija)} o‘yinchi", t[:1020], kb, o.mavzu)
    else:
        await yubor(o.bot, o.chat, t, kb, o.mavzu)


# ================================================================ O'YIN XONASI
def faollar(chat):
    """Shu chatdagi hamma ochiq o'yinlar: bitta guruhda bir vaqtda bir nechta o'yin ketaveradi."""
    return [o for o in XONA.values() if not getattr(o, "jim", False) and chat in (getattr(o, "C", None) or [getattr(o, "chat", None)])]


def joyla(o, chat):
    """Yangi o'yin ochildi. Boshqalarning o'yini to'xtatilmaydi, faqat shu odamning o'zi ochib, hech kim kirmagan xonasi yopiladi."""
    for x in faollar(chat):
        if x is o or not x.v or x.egasi != o.egasi:
            continue
        if chat > 0 and len(getattr(x, "C", [])) < 2 and not any(u != x.egasi for u in getattr(x, "W", {})) or chat < 0 and bosh_xona(x):
            x.v.cancel()
    FAOL[chat] = o


def bosh_xona(x):
    """Hali boshlanmagan va egasidan boshqa odam yo'q."""
    return x.bosqich == "xona" and not getattr(x, "sim", None) and not any(u > 0 and u != x.egasi for u in [*getattr(x, "P", []), *getattr(x, "W", {})])


def boshat(o, chat):
    """O'yin tugadi: shu chatda boshqasi ketayotgan bo'lsa, o'rnini o'sha oladi."""
    if FAOL.get(chat) is o:
        L = [x for x in faollar(chat) if x is not o]
        if L:
            FAOL[chat] = L[-1]
        else:
            del FAOL[chat]


class Oyin:
    """Bitta chatdagi o'yin. Voris: tur, kam, kop, qoida, async o'yna()."""
    tur, kam, kop, qoida, oqish, xona = "", 2, 20, "", False, True      # xona=False: odam yig'ilmaydi, darhol boshlanadi

    def __init__(self, bot, chat, egasi, nom="", mavzu=None, yakka=False):
        self.bot, self.chat, self.egasi, self.nom, self.mavzu, self.yakka = bot, chat, egasi, nom, mavzu, yakka
        self.kod, self.P, self.ev, self.bosqich, self.xabar, self.v = kod(), [], asyncio.Event(), "xona", None, None
        self.bekor = False

    async def ayt(self, t, kb=None, **k):
        return await yubor(self.bot, self.chat, t, kb, self.mavzu, **k)

    async def kut(self, s):
        """Voqea bo'lsa True, vaqt tugasa False."""
        try:
            await asyncio.wait_for(self.ev.wait(), s)
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            self.ev.clear()

    def boshla(self):
        XONA[self.kod] = self
        joyla(self, self.chat)
        self.v = fon(self._yur())
        return self

    async def _yur(self):
        try:
            if self.yakka or not self.xona or await self._yig():
                self.bosqich = "oyin"
                await self.oyna()
        except asyncio.CancelledError:
            raise
        except Exception as x:
            logging.exception("%s: %s", self.tur, x)
            await self.ayt("⚠️ O‘yinda xatolik bo‘ldi, uni to‘xtatdim. Qayta boshlab ko‘ring.")
        finally:
            XONA.pop(self.kod, None)
            boshat(self, self.chat)

    def _xona(self, qoldi):
        return (f"<b>{OYIN[self.tur]}</b>\n\n{self.qoida}\n\n👥 O‘yinchilar ({len(self.P)}): " + ", ".join(ism(u, self.chat) for u in self.P) + f"\n\n{'Kamida ' + str(self.kam) + ' kishi kerak. ' if len(self.P) < self.kam else ''}⏳ {qoldi} soniyadan keyin boshlanadi.",
                KB([T("✋ Qo‘shilaman", f"o:{self.kod}:kir")], [T("▶️ Boshlash", f"o:{self.kod}:bosh"), T("❌ Bekor", f"o:{self.kod}:yop")]))

    async def _yig(self):
        self.P = [self.egasi]
        m = await self.ayt(*self._xona(60))
        self.xabar, n = m and m.message_id, 1
        for q in range(60, 0, -5):
            tez = await self.kut(5)
            if self.bekor:
                await tahrir(self.bot, self.chat, self.xabar, f"<b>{OYIN[self.tur]}</b>\n\n❌ O‘yin bekor qilindi.")
                return False
            if tez and self.bosqich == "bosh":
                break
            if len(self.P) != n or q % 15 == 5:
                n = len(self.P)
                await tahrir(self.bot, self.chat, self.xabar, *self._xona(max(q - 5, 5)))
            if len(self.P) >= self.kop:
                break
        if len(self.P) < self.kam:
            await tahrir(self.bot, self.chat, self.xabar, f"<b>{OYIN[self.tur]}</b>\n\n😕 Yetarli odam yig‘ilmadi. Kamida {self.kam} kishi kerak edi.", KB([T("🔁 Qayta yig‘ish", f"g:{self.tur}")]))
            return False
        await tahrir(self.bot, self.chat, self.xabar, f"<b>{OYIN[self.tur]}</b>\n\n🚀 O‘yin boshlandi!\n👥 " + ", ".join(ism(u, self.chat) for u in self.P))
        return True

    async def tugma(self, c, x):
        """Tugma bosildi. x: amal."""
        u = c.from_user.id
        if x == "kir" and self.bosqich == "xona":
            if u in self.P:
                return await c.answer("Siz allaqachon o‘yindasiz 👌")
            if len(self.P) >= self.kop:
                return await c.answer("Joy qolmadi.", show_alert=True)
            self.P.append(u)
            return await c.answer("Qo‘shildingiz! 🎉")
        if x in ("bosh", "yop") and self.bosqich == "xona":
            if u != self.egasi:
                return await c.answer("Buni o‘yinni ochgan odam bosadi.", show_alert=True)
            if x == "bosh" and len(self.P) < self.kam:
                return await c.answer(f"Kamida {self.kam} kishi kerak.", show_alert=True)
            self.bekor = x == "yop"
            if x == "bosh":
                self.bosqich = "bosh"
            self.ev.set()
            return await c.answer()
        if x in ("kir", "bosh", "yop"):
            return await c.answer("O‘yin boshlangan.")
        await self.bosdi(c, x)

    async def bosdi(self, c, x):
        await c.answer()

    async def matn(self, m):
        """Chatga yozilgan xabar."""
