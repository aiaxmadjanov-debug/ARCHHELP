"""Qal'a jangi: ikki jamoa bir vaqtda hujum qiladi va himoyalanadi. Saroyi qulagan yutqazadi."""
import asyncio
import random

from . import chizma3
from .asos import KB, T
from .lobby import JNOM, Birlik, Xona

QISM = {"chap": ("Chap", "chap minora", 55), "darvoza": ("Darvoza", "darvoza", 70), "ong": ("O‘ng", "o‘ng minora", 55), "saroy": ("Saroy", "saroy", 90)}
KOD = list(QISM)
QUROL = {"kamon": ("🏹", "Kamon", 25, .95), "tosh": ("🪨", "Katapulta", 42, .62), "olov": ("🔥", "Olovli o‘q", 19, .85)}      # zarba kuchi, tegish ehtimoli
QK = list(QUROL)
HAVO = {"": "", "yomgir": "🌧 <b>Yomg‘ir!</b> Katapulta va olov yomon ishlaydi", "tuman": "🌫 <b>Tuman!</b> Qo‘riqchilar yaxshi ko‘rmaydi, himoya kuchsiz", "shamol": "🌬 <b>Shamol qo‘llayapti!</b> Zarbalar 25% kuchliroq"}
XATO = ["qo‘ng‘iroqqa tegdi 🔔", "daraxtga tushdi 🌳", "qushni cho‘chitdi 🐦", "o‘z oyog‘i tagiga tushdi 🙈", "bulutga uchib ketdi ☁️"]


class Tomon(Birlik):
    def __init__(self, i, A, k):
        super().__init__(i, A, True)
        self.jon = {q: v[2] * k for q, v in QISM.items()}
        self.toliq, self.yon, self.zarar = dict(self.jon), {}, 0


class Qala(Xona):
    tur, UZUN, REJIM, KOP, BOTLI_JAMOA = "qala", [8, 13, 20], (2,), 20, True
    QOIDA = "Har raundda hamma bir vaqtda tanlaydi: ⚔️ raqibning qayeriga urish va 🛡 o‘zining qayerini qo‘riqlash. Avval darvozani buzing, keyin saroyni! Saroyi qulagan yutqazadi 👑"
    SARDOR_ISHI = "Sardor jang davomiyligini va har raundda qurolni tanlaydi: 🏹 aniq, 🪨 kuchli, lekin adashadi, 🔥 yondiradi."

    def uzun_nomi(self, n):
        return {8: "Qisqa", 13: "O‘rtacha", 20: "Uzun"}[n]

    def vaqti(self, n):
        return {8: "~4–7 daqiqa", 13: "~7–12 daqiqa", 20: "~12–18 daqiqa"}[n]

    async def oyna(self):
        self.bosqich = "saylov"
        self.Q = [Tomon(i, A, 1) for i, A in enumerate(self.jamoalar())]
        await self.saylov()
        for t in self.Q:
            t.jon = {q: v[2] * self.n / 16 for q, v in QISM.items()}
            t.toliq = dict(t.jon)
        self.r, self.ishora, eff, xabar, uyqu, havo = 0, [], [], "⚔️ Jang boshlandi!", 0, ""
        X = {}
        while all(t.jon["saroy"] > 0 for t in self.Q) and self.r < 40:
            self.r += 1
            havo = random.choice(["yomgir", "tuman", "shamol"]) if self.r > 1 and random.random() < .28 else ""
            self.tan, self.bosqich = {}, "jang"
            Y = await self.rasm(await self._chiz(eff), self._matn(xabar, havo), self._kb())
            await self.ochir(X)
            X = Y
            odam = [u for u in self.P if u > 0]
            await self.kutish(45)
            self.bosqich = "hisob"
            if not any(self.tan.get(u) for u in odam):
                uyqu += 1
                if uyqu > 1:
                    return await self.ayt("😴 Ikkala qo‘shin ham uxlab qoldi. Jang to‘xtatildi.", KB([T("🎮 O‘yinlar", "g:menyu" if self.guruh else "m:menyu")]))
            else:
                uyqu = 0
            for t in self.Q:
                for u in t.A:
                    if u < 0:
                        self.tan[u] = self._bot(t)
            eff, xabar = self._hisob(havo)
        a, b = self.Q
        yutdi = a if b.jon["saroy"] <= 0 < a.jon["saroy"] else b if a.jon["saroy"] <= 0 < b.jon["saroy"] else max(self.Q, key=lambda t: (sum(max(v, 0) for v in t.jon.values()), t.zarar, random.random()))
        yutqazdi = b if yutdi is a else a
        await self.rasm(await self._chiz(eff), f"🏰 <b>{self.r}-raund</b>\n\n{xabar}\n\n💥 {self.bnom(yutqazdi)} saroyi quladi!")
        await self.ochir(X)
        await asyncio.sleep(2)
        teng = yutqazdi.jon["saroy"] <= 0 and yutdi.jon["saroy"] <= 0
        await self.taqsim([(self.bnom(yutdi), yutdi.A, 14 + self.n + self.r, True, f"{round(yutdi.zarar)} zarar yetkazdi", ["qala"] + (["qala_butun"] if all(v > 0 for v in yutdi.jon.values()) else [])),
                           (self.bnom(yutqazdi), yutqazdi.A, 5 + self.r // 2, False, f"{round(yutqazdi.zarar)} zarar yetkazdi", [])],
                          f"🏰 QAL’A JANGI: {self.bnom(yutdi)} G‘OLIB!", self.odam_nomi(yutdi), f"{self.r} raundlik jang", "⚖️ Ikkala saroy ham quladi, umumiy zarar hal qildi." if teng else "")

    def bnom(self, b):
        return JNOM[b.i] if len(b.A) > 1 else f"{JNOM[b.i].split(' ')[0]} {self.ism(b.A[0])}"

    async def _chiz(self, eff):
        return await asyncio.to_thread(chizma3.qala, [{q: (t.jon[q], t.toliq[q]) for q in QISM} for t in self.Q], eff, [(self.odam_nomi(t) or "").split(" ")[0] if len(t.A) == 1 else JNOM[t.i].split(" ")[1] for t in self.Q])

    def _matn(self, xabar, havo):
        return (f"🏰 <b>{self.r}-raund</b>\n\n{xabar}" + (f"\n\n{HAVO[havo]}" if havo else "") + "\n\n👉 Hamma tanlasin: 1) ⚔️ hujum yoki 🔧 ta’mirlash  2) 🛡 qo‘riqlash" + ("  3) sardor 🎖 qurol" if any(len(t.A) > 1 for t in self.Q) else "  3) qurol") + "\nTanlovingizni faqat siz ko‘rasiz 🤫  ⏳ 45 soniya")[:1020]

    def _kb(self):
        o = lambda x: f"o:{self.kod}:{self.r}{x}"
        return KB([T(f"⚔️ {QISM[q][0]}", o(f"h{i}")) for i, q in enumerate(KOD)], [T(f"🛡 {QISM[q][0]}", o(f"q{i}")) for i, q in enumerate(KOD)], [T("🔧 Ta’mirlash", o("h9"))] + [T(f"{v[0]} {v[1]}", o(f"w{i}")) for i, v in enumerate(QUROL.values())])

    def _raqib(self, t):
        return self.Q[1 - self.Q.index(t)]

    async def bosdi(self, c, x):
        u = c.from_user.id
        t = next((t for t in self.Q if u in t.A), None)
        if not t:
            return await c.answer("Siz bu jangda yo‘qsiz. Keyingisida qo‘shiling 😉")
        if self.bosqich != "jang" or x[:-2] != str(self.r):
            return await c.answer("Bu raund tugagan.")
        a, i = x[-2], int(x[-1])
        if a == "w" and u != t.sardor:
            return await c.answer("Qurolni faqat sardor tanlaydi 🎖", show_alert=True)
        if a == "h" and i < 4:
            R = self._raqib(t)
            if KOD[i] == "saroy" and R.jon["darvoza"] > 0:
                return await c.answer("🚪 Avval darvozani buzing, keyin saroyga urasiz!", show_alert=True)
            if R.jon[KOD[i]] <= 0:
                return await c.answer("U yer allaqachon vayron. Boshqa joyni tanlang.", show_alert=True)
        M = self.tan.setdefault(u, {})
        M[a] = i
        kerak = [k for k in ("h", "q") + (("w",) if u == t.sardor else ()) if k not in M]
        nomi = {"h": "🔧 Ta’mirlash" if i == 9 else f"⚔️ {QISM[KOD[i % 4]][0]}", "q": f"🛡 {QISM[KOD[i % 4]][0]}", "w": " ".join(QUROL[QK[i % 3]][:2])}[a]
        await c.answer(nomi + (". Endi: " + ", ".join({"h": "⚔️ hujum", "q": "🛡 himoya", "w": "qurol"}[k] for k in kerak) if kerak else " ✅ Tayyor!"))
        if all({"h", "q"} | ({"w"} if p == s.sardor else set()) <= set(self.tan.get(p, {})) for s in self.Q for p in s.A if p > 0):
            self.ev.set()

    def _bot(self, t):
        R = self._raqib(t)
        N = [i for i, q in enumerate(KOD) if R.jon[q] > 0 and (q != "saroy" or R.jon["darvoza"] <= 0)]
        zaif = min((q for q in KOD if t.jon[q] > 0), key=lambda q: t.jon[q] / t.toliq[q])
        h = 9 if t.jon[zaif] < t.toliq[zaif] * .4 and random.random() < .25 else 3 if 3 in N and random.random() < .6 else random.choice(N + ([1] if 1 in N else []))
        return {"h": h, "q": 3 if t.jon["darvoza"] <= 0 and random.random() < .5 else random.randrange(4), "w": random.choices(range(3), (4, 3, 3))[0]}

    def _hisob(self, havo):
        """Bir raund natijasi: (rasm belgilari, matn)."""
        E, L, Z = [], [], []
        for t in self.Q:
            R, n = self._raqib(t), len(t.A)
            w = QK[self.tan.get(t.sardor, {}).get("w", 0)]
            em, nom, kuch, aniq = QUROL[w]
            kuch *= 1 - .15 * sum(t.jon[q] <= 0 for q in ("chap", "ong"))       # minorasiz o'qchilar kam
            if havo == "yomgir" and w != "kamon":
                aniq *= .55
            if havo == "shamol":
                kuch *= 1.25
            H = [self.tan.get(u, {}).get("h") for u in t.A]
            G = [self.tan.get(u, {}).get("q") for u in R.A]
            S = []
            for i, q in enumerate(KOD):
                a = H.count(i) / n
                if not a or R.jon[q] <= 0:
                    continue
                if random.random() > aniq:
                    E.append((R.i, q, "xato"))
                    S.append(f"{em} {random.choice(XATO)}")
                    continue
                g = G.count(i) / len(R.A) * (.4 if havo == "tuman" else .8)
                z = kuch * a * (1 - g) * random.uniform(.88, 1.12)
                Z.append((R, q, z, t, w == "olov"))
                E.append((R.i, q, "qalqon" if g > .5 else "portlash"))
                S.append(f"{em} {QISM[q][1]} −{round(z)}" + (" (🛡 to‘sildi!)" if g > .5 else " (🛡 qisman to‘sildi)" if g else ""))
            if H.count(9):
                Y = [q for q in KOD if 0 < t.jon[q] < t.toliq[q]]
                if Y:
                    q = min(Y, key=lambda q: t.jon[q] / t.toliq[q])
                    m = 22 * H.count(9) / n
                    t.jon[q] = min(t.jon[q] + m, t.toliq[q])
                    E.append((t.i, q, "tamir"))
                    S.append(f"🔧 {QISM[q][1]} +{round(m)}")
            L.append(f"{self.bnom(t)}: " + (", ".join(S) if S else "hech narsa qilmadi 😴"))
        for t in self.Q:                                     # yong'in
            for q, z in list(t.yon.items()):
                if t.jon[q] > 0:
                    t.jon[q] -= z
                    self._raqib(t).zarar += z
                    E.append((t.i, q, "olov"))
                    L.append(f"🔥 {self.bnom(t)}: {QISM[q][1]} yonyapti −{round(z)}")
                del t.yon[q]
        for R, q, z, t, olov in Z:
            oldin = R.jon[q]
            R.jon[q] -= z
            t.zarar += min(z, max(oldin, 0))
            if olov and R.jon[q] > 0:
                R.yon[q] = z * .6
            if oldin > 0 >= R.jon[q]:
                L.append(f"💥 <b>{self.bnom(R)}: {QISM[q][1]} quladi!</b>" + (" Saroyga yo‘l ochildi 👑" if q == "darvoza" else ""))
        return E, "\n".join(L)
