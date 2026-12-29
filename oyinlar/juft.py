"""Tosh-Qaychi-Qog'oz: bot bilan yoki do'st bilan (taklif havolasi, revansh)."""
import asyncio
import random
import time
from urllib.parse import quote

from . import ombor
from .asos import KB, OYIN, SALYUT, T, XONA, IB, ber, fon, havola, ism, kod, tahrir, yubor

TAKLIF = {}                                                  # kod -> (o'yin, chaqirgan, vaqt, kimga)
QOL = {"t": "✊", "q": "✌️", "o": "✋"}
QNOM = {"t": "Tosh", "q": "Qaychi", "o": "Qog‘oz"}
YENGADI = {"t": "q", "q": "o", "o": "t"}
IZOH = {"tq": "Tosh qaychini majaqladi 💥", "qo": "Qaychi qog‘ozni qirqib tashladi ✂️", "ot": "Qog‘oz toshni o‘rab oldi 📦"}
DURANG = ["Fikringiz bir xil ekan 😄", "Durang! Telepatiyami bu? 🔮", "Yana bir xil! Kim birinchi aldaydi? 😏", "Durang. Asablar taranglashdi 😬"]
BOT_YUTDI = ["Men bir qadam oldindaman 😎", "Buni kutmagandingiz-a? 🤭", "Robotlar dam olmaydi 🤖", "Yana urinib ko‘ring, taslim bo‘lmang 💪"]
SIZ_YUTDI = ["Voy, zo‘r! 👏", "Bu safar sizniki 😤", "Qanday topdingiz? 😳", "Kuchli yurish! 🔥"]
kim_yutdi = lambda a, b: 0 if a == b else 1 if YENGADI[a] == b else 2
hisob = lambda n: "".join("🟢" if i < n else "⚪" for i in range(3))


def tashla():
    """Uch soatdan eski xona va takliflarni unutadi."""
    h = time.time() - 3 * 3600
    for D, f in ((TAKLIF, lambda x: x[2]), (XONA, lambda x: getattr(x, "vaqt", time.time()))):
        for k in [k for k, x in D.items() if f(x) < h]:
            del D[k]


# ================================================================ TAKLIF VA REVANSH
def taklif_xabari(tur, uid, kimga=None):
    tashla()
    k = kod()
    TAKLIF[k] = (tur, uid, time.time(), kimga)
    h = havola(f"{tur}_{k}")
    matn = f"{OYIN[tur]} o‘ynaymizmi? Seni yutaman 😎"
    return k, (f"<b>{OYIN[tur]}</b>  •  do‘st bilan\n\nHavolani do‘stingizga yuboring. U bosishi bilan o‘yin boshlanadi.\n\n🔗 {h}"), KB([IB(text="📤 Do‘stga yuborish", url=f"https://t.me/share/url?url={quote(h)}&text={quote(matn)}")])


async def qabul(bot, k, u):
    """Taklifni qabul qildi: ikkalasida ham o'yin ochiladi. Xato bo'lsa matn qaytaradi."""
    x = TAKLIF.get(k)
    if not x:
        return "Bu taklif eskirgan. Yangisini oching."
    tur, a, _, kimga = x
    if a == u.id:
        return "Bu sizning havolangiz. Uni do‘stingizga yuboring 😉"
    if kimga and kimga != u.id:
        return "Bu taklif boshqa odamga yuborilgan."
    del TAKLIF[k]
    fon(TqqJuft(bot, [a, u.id]).yur())


def revansh(tur, raqib):
    return KB([T("🔁 Revansh", f"rev:{tur}:{raqib}"), T("🎮 Boshqa o‘yin", "m:menyu")])


async def tugat(o, golib, yutqazdi, botga=False, sabab=""):
    """Juftlik o'yini tugadi: mukofot va yakuniy xabar har biriga alohida."""
    pul = 1 if botga else ombor.chek("juft%d_%d" % tuple(sorted((golib, yutqazdi))), 5)       # bir juftlik kuniga 5 marta tanga oladi
    for u in (golib, yutqazdi):
        if u == 0:
            continue
        n, L = ber(u, o.tur, ((o.botpul if botga else 12) if u == golib else 1 if botga else 3) if pul else 0, u == golib, botga=botga)
        r = yutqazdi if u == golib else golib
        t = (f"🏆 <b>Siz yutdingiz!</b> {sabab}" if u == golib else f"😔 <b>{'Bot' if r == 0 else ism(r)} yutdi.</b> {sabab}").strip() + f"\n\n+{n} 🪙" + ("  (bugungi limit tugadi)" if not n else "") + ("\n" + "\n".join(L) if L else "")
        kb = KB([T("🔁 Yana", f"b:{o.tur}"), T("🎮 Boshqa o‘yin", "m:menyu")]) if botga else revansh(o.tur, r)
        await yubor(o.bot, u, t, kb, **({"message_effect_id": SALYUT} if u == golib else {}))


class Juft:
    """Ikki odam, har birining chatida o'z xabari."""
    tur, vaqt_chegara = "", 60

    def __init__(self, bot, P):
        self.bot, self.P, self.kod, self.ev, self.X, self.vaqt = bot, P, kod(), asyncio.Event(), {}, time.time()

    async def koz(self, u, t, kb=None):
        if u not in self.X:
            m = await yubor(self.bot, u, t, kb)
            self.X[u] = m and m.message_id
        else:
            await tahrir(self.bot, u, self.X[u], t, kb)

    async def kut(self, s):
        try:
            await asyncio.wait_for(self.ev.wait(), s)
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            self.ev.clear()

    async def yur(self):
        XONA[self.kod] = self
        try:
            await self.oyna()
        finally:
            XONA.pop(self.kod, None)


# ================================================================ TOSH-QAYCHI-QOG'OZ
class TqqJuft(Juft):
    tur = "tqq"

    async def oyna(self):
        a, b = self.P
        H, r, oldin = {a: 0, b: 0}, 1, ""
        while max(H.values()) < 3:
            self.tan = {}
            for u in self.P:
                await self.koz(u, self.bet(u, H, r, oldin), KB([T(f"{QOL[x]} {QNOM[x]}", f"o:{self.kod}:{r}{x}") for x in QOL]))
            self.r, self.H, self.oldin = r, H, oldin
            await self.kut(self.vaqt_chegara)
            if len(self.tan) < 2:
                await self.uxladi()
                return
            x, y = self.tan[a], self.tan[b]
            n = kim_yutdi(x, y)
            if n:
                H[self.P[n - 1]] += 1
            oldin = f"{ism(a)} {QOL[x]}  vs  {QOL[y]} {ism(b)}\n" + (IZOH[(x + y) if n == 1 else (y + x)] + f"\n<b>{ism(self.P[n - 1])}</b> +1" if n else random.choice(DURANG))
            r += 1
        g = max(H, key=H.get)
        for u in self.P:
            await self.koz(u, self.bet(u, H, None, oldin))
        await tugat(self, g, b if g == a else a, sabab=f"Hisob {max(H.values())}:{min(H.values())}")

    def bet(self, u, H, r, oldin, tanladi=None):
        q = self.P[0] if u == self.P[1] else self.P[1]
        return (f"✊✌️✋ <b>{ism(u)} vs {ism(q)}</b>\n\nSiz: {hisob(H[u])}\n{ism(q)}: {hisob(H[q])}\n" + (f"\n{oldin}\n" if oldin else "")
                + ("" if r is None else f"\n<b>{r}-raund.</b> " + (f"Siz {QOL[tanladi]} tanladingiz. Raqib o‘ylayapti... 🤔" if tanladi else "Tanlang! ⏳ 60 soniya")))

    async def uxladi(self):
        if self.tan:
            g = next(iter(self.tan))
            await tugat(self, g, next(u for u in self.P if u != g), sabab="Raqib ulgurmadi ⏰")
        else:
            for u in self.P:
                await self.koz(u, "✊✌️✋ Ikkalangiz ham uxlab qoldingiz 😴 O‘yin to‘xtatildi.", KB([T("🎮 O‘yinlar", "m:menyu")]))

    async def tugma(self, c, x):
        u = c.from_user.id
        if u not in self.P or x[-1] not in QOL or x[:-1] != str(self.r):
            return await c.answer("Bu raund tugagan.")
        if u in self.tan:
            return await c.answer("Tanlab bo‘ldingiz, raqibni kutamiz 😉")
        self.tan[u] = x[-1]
        await c.answer(f"{QOL[x[-1]]} {QNOM[x[-1]]}")
        if len(self.tan) == 2:
            self.ev.set()
        else:
            await self.koz(u, self.bet(u, self.H, self.r, self.oldin, x[-1]))


class TqqBot(Juft):
    """Bot bilan: 3 g'alabagacha. Bot o'yinchining odatini kuzatadi, shuning uchun bir xil bosaverish foyda bermaydi."""
    tur, botpul = "tqq", 5

    async def oyna(self):
        u = self.P[0]
        self.r, H, oldin, tarix = 1, [0, 0], "", []
        while max(H) < 3:
            await self.koz(u, self.bet(u, H, oldin, f"\n<b>{self.r}-raund.</b> Tanlang!"), KB([T(f"{QOL[x]} {QNOM[x]}", f"o:{self.kod}:{self.r}{x}") for x in QOL]))
            self.tan = None
            if not await self.kut(300):
                return await self.koz(u, "✊✌️✋ O‘yin vaqti tugadi.", KB([T("🔁 Yana", "b:tqq")]))
            b = random.choice(list(QOL))
            if len(tarix) >= 2 and random.random() < .35:    # odatini payqash
                k = max(QOL, key=tarix.count)
                b = next(x for x in QOL if YENGADI[x] == k)
            tarix.append(self.tan)
            n = kim_yutdi(self.tan, b)
            if n:
                H[n - 1] += 1
            oldin = f"Siz {QOL[self.tan]}  vs  {QOL[b]} Bot\n" + (IZOH[(self.tan + b) if n == 1 else (b + self.tan)] + "\n" if n else "") + f"<i>{random.choice(SIZ_YUTDI if n == 1 else BOT_YUTDI if n else DURANG)}</i>"
            self.r += 1
        await self.koz(u, self.bet(u, H, oldin, ""))
        await tugat(self, u if H[0] == 3 else 0, 0 if H[0] == 3 else u, True, f"Hisob {max(H)}:{min(H)}")

    def bet(self, u, H, oldin, ox):
        return f"✊✌️✋ <b>{ism(u)} vs 🤖 Bot</b>\n\nSiz: {hisob(H[0])}\nBot: {hisob(H[1])}\n" + (f"\n{oldin}\n" if oldin else "") + ox

    async def tugma(self, c, x):
        if c.from_user.id != self.P[0] or x[-1] not in QOL or x[:-1] != str(self.r) or self.tan:
            return await c.answer("Bu raund tugagan.")
        self.tan = x[-1]
        await c.answer()
        self.ev.set()
