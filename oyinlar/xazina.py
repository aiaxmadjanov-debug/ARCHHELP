"""Xazina ovi: orolda navbat bilan qazish. Raqam eng yaqin xazinagacha necha qadam qolganini ko'rsatadi."""
import asyncio
import random

from . import chizma3
from .asos import KB, T
from .lobby import Birlik, Xona

HARF = "ABCDEFGH"
nom = lambda k: f"{HARF[k[0]]}{k[1] + 1}"
BALL = {"xazina": 10, "toj": 20, "tanga": 3}


class Qazuvchi(Birlik):
    def __init__(self, i, A, jamoa=False):
        super().__init__(i, A, jamoa)
        self.ball = self.topdi = 0


class Xazina(Xona):
    tur, UZUN = "xazina", [6, 7, 8]
    QOIDA = "Qaroqchilar orolida navbat bilan katak qaziysiz. Raqam eng yaqin xazinagacha necha qadam qolganini aytadi: 🔥 1 juda yaqin!\n💰 10 ball, 👑 20 ball, 💣 tuzoq navbatingizni oladi, 🗺 xaritadagi sirni faqat siz ko‘rasiz."
    SARDOR_ISHI = "Sardor orol kattaligini tanlaydi va uxlab qolgan a’zo o‘rniga qazishi mumkin."

    def uzun_nomi(self, n):
        return {6: "Kichik orol", 7: "O‘rtacha orol", 8: "Katta orol"}[n]

    def vaqti(self, n):
        return {6: "~3–6 daqiqa", 7: "~5–9 daqiqa", 8: "~7–13 daqiqa"}[n]

    async def oyna(self):
        self.bosqich = "saylov"
        A = self.jamoalar() if self.rejim > 1 else [[u] for u in self.P]
        self.Q = [Qazuvchi(i, x, self.rejim > 1) for i, x in enumerate(A)]
        if self.rejim > 1:
            await self.saylov()
        random.shuffle(self.Q)
        n = self.n
        K = [(a, b) for a in range(n) for b in range(n)]
        random.shuffle(K)
        self.M = {}
        for tur, soni in (("xazina", 2 * n - 7), ("toj", 1), ("bomba", n - 3), ("tanga", n - 1), ("kompas", 2), ("xarita", n - 4), ("toti", 2)):
            for _ in range(soni):
                self.M[K.pop()] = tur
        self.O, self.oxirgi, X, i, xabar, uyqu = {}, None, {}, 0, "🏴‍☠️ Orolga yetib keldik! Kim birinchi qaziydi?", 0
        while any(k not in self.O for k in self.X_()):
            b = self.navbat = self.Q[i % len(self.Q)]
            if b.kut:
                b.kut = 0
                xabar += f"\n⛓ {self.bnom(b)} tuzoqda, navbati o‘tib ketdi."
                i += 1
                b.k += 1
                continue
            u = b.u
            self.bosqich, self.tanlandi = "qaz", None
            Y = await self.rasm(await asyncio.to_thread(chizma3.orol, n, self._rasmga(), self.oxirgi), self._matn(b, u, xabar), None if u < 0 else self._kb())
            await self.ochir(X)
            X = Y
            if u < 0:
                await asyncio.sleep(2 * self.pauza)
                self.tanlandi = (self._bot(), None)
            else:
                if await self.kutish(35 if b.uyqu < 2 else 6):
                    b.uyqu = uyqu = 0
                else:
                    b.uyqu += 1
                    uyqu += 1
            self.bosqich = "ochish"
            if uyqu > 2 * len(self.Q):
                return await self.ayt("😴 Hamma uxlab qoldi, xazina orolda qoldi.", KB([T("🎮 O‘yinlar", "g:menyu" if self.guruh else "m:menyu")]))
            if not self.tanlandi:
                xabar = f"😴 {self.bnom(b)} uxlab qoldi, navbat o‘tdi."
                i += 1
                b.k += 1
                continue
            yana, xabar = await self._och(b, *self.tanlandi)
            self.tun += 1
            if not yana:
                i += 1
                b.k += 1
        self.oxirgi = None
        await self.rasm(await asyncio.to_thread(chizma3.orol, n, self._rasmga(), None), f"🏝 {xabar}\n\n<b>Hamma xazina topildi!</b>")
        await self.ochir(X)
        await asyncio.sleep(2)
        L = sorted(self.Q, key=lambda b: -b.ball)
        eng = L[0].ball
        await self.taqsim([(self.bnom(b), b.A, min(12 + n + b.ball // 2, 60) if b.ball == eng else 4 + b.ball // 4, b.ball == eng, f"{b.ball} ball, {b.topdi} ta xazina", ["xazina"]) for b in L], f"🏺 XAZINA OVI: {self.bnom(L[0])} YUTDI!" if L[1].ball != eng else "🏺 XAZINA OVI: DURANG, G‘OLIBLAR TENG!", self.odam_nomi(L[0]), f"{eng} ball")

    def bnom(self, b):
        from .lobby import JNOM, RBELGI
        return JNOM[b.i] if b.jamoa else f"{RBELGI[b.i]} {self.ism(b.A[0])}"

    def X_(self):
        return [k for k, t in self.M.items() if t in ("xazina", "toj")]

    def masofa(self, k):
        """Eng yaqin topilmagan xazinagacha qadam."""
        return min((abs(k[0] - a) + abs(k[1] - b) for a, b in self.X_() if (a, b) not in self.O), default=0)

    def _rasmga(self):
        return {k: (self.M.get(k, "bosh"), 0 if self.M.get(k) in ("xazina", "toj") else self.masofa(k), r) for k, r in self.O.items()}

    def _matn(self, b, u, xabar):
        qoldi = sum(k not in self.O for k in self.X_())
        L = sorted(self.Q, key=lambda x: -x.ball)
        return (f"🏺 {xabar}\n\n" + "\n".join(f"{self.bnom(x)}: <b>{x.ball}</b>" for x in L) + f"\n\n💰 Qolgan xazina: {qoldi} ta\n👉 Navbat: {self.bnom(b)}" + (f", <b>{self.ism(u)}</b> qaziydi" if b.jamoa else "") + ("  ⏳ 35 soniya" if u > 0 else ""))[:1020]

    def _kb(self):
        return KB(*[[T("·" if (a, b) in self.O else nom((a, b)), f"o:{self.kod}:k{a}{b}") for b in range(self.n)] for a in range(self.n)])

    async def bosdi(self, c, x):
        u, b = c.from_user.id, getattr(self, "navbat", None)
        if self.bosqich != "qaz" or x[0] != "k" or not b:
            return await c.answer("Bu bosqich tugagan.")
        if u not in b.A:
            return await c.answer("Hozir sizning navbatingiz emas 👀" if u in self.P else "Siz bu o‘yinda yo‘qsiz. Keyingisida qo‘shiling 😉")
        if u != b.u and u != b.sardor:
            return await c.answer("Bu safar boshqa a’zo qaziydi. Unga maslahat bering 😉")
        k = (int(x[1]), int(x[2]))
        if k in self.O:
            return await c.answer("Bu katak qazilgan.")
        if self.tanlandi:
            return await c.answer()
        self.tanlandi = (k, c)
        if self.M.get(k) != "xarita":
            await c.answer(f"⛏ {nom(k)}")
        self.ev.set()

    async def _och(self, b, k, c):
        """Katakni ochadi: (yana qaziydimi, matn)."""
        self.O[k], self.oxirgi = b.i, k
        t, n = self.M.get(k), f"{self.bnom(b)} <b>{nom(k)}</b> ni qazidi: "
        if t in ("xazina", "toj"):
            b.ball += BALL[t]
            b.topdi += 1
            return False, n + ("👑 <b>SHOH TOJI!</b> +20 ball 🤩" if t == "toj" else "💰 <b>XAZINA!</b> +10 ball 🎉")
        z = self.masofa(k)
        iz = f"\n📏 Eng yaqin xazina: {z} qadam" + (" 🔥" if z == 1 else "")
        if t == "tanga":
            b.ball += 3
            return False, n + "🪙 oltin tangalar, +3 ball" + iz
        if t == "bomba":
            b.kut = 1
            return False, n + "💣 <b>TUZOQ!</b> Keyingi navbatini o‘tkazib yuboradi 😵" + iz
        if t == "kompas":
            return True, n + "🧭 kompas! Yana bir marta qaziydi" + iz
        if t == "xarita":
            a = random.choice([x for x in self.X_() if x not in self.O])
            sir = random.choice([f"{HARF[a[0]]} qatorida xazina bor!", f"{a[1] + 1}-ustunda xazina bor!"])
            if c:
                await c.answer(f"🗺 Sirli xarita (faqat siz ko‘ryapsiz):\n\n{sir}", show_alert=True)
            return False, n + "🗺 sirli xarita! Undagi yozuvni faqat u ko‘rdi 🤫" + iz
        if t == "toti":
            a = random.choice([x for x in self.X_() if x not in self.O])
            rost = random.random() < .7
            q = a[0] if rost else random.choice([i for i in range(self.n) if all(x[0] != i for x in self.X_() if x not in self.O)] or [a[0]])
            return False, n + f"🦜 to‘ti chiqdi va qichqirdi: «Xazina {HARF[q]} qatorda!» To‘tilar ba’zan yolg‘on gapiradi 😏" + iz
        return False, n + "bo‘sh." + iz

    def _bot(self):
        """Raqamlarga qarab o'ylaydi, lekin har doim emas."""
        N = [(a, b) for a in range(self.n) for b in range(self.n) if (a, b) not in self.O]
        if random.random() < .42:
            return random.choice(N)
        D = {k: self.masofa(k) for k in self.O if self.M.get(k) not in ("xazina", "toj")}
        uz = lambda p, q: abs(p[0] - q[0]) + abs(p[1] - q[1])
        Y = [p for p in N if all(uz(p, k) >= z for k, z in D.items())] or N
        eng = max(sum(uz(p, k) == z for k, z in D.items()) for p in Y)
        return random.choice([p for p in Y if sum(uz(p, k) == z for k, z in D.items()) == eng])
