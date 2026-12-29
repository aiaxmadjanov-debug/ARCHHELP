"""Qulflangan xona: hamma birga ishora yig'ib, kodni topadi va vaqt tugamasdan qochadi."""
import asyncio
import random
import time

from . import chizma3, ombor
from .asos import KB, T
from .chizma3 import RRANG, XONA
from .lobby import Xona

RNOM = ["qizil", "ko‘k", "yashil", "sariq", "binafsha", "to‘q sariq"]
SAN = XONA["sanash"]
BOSH = ["Ichi bo‘sh. O‘rgimchak salom berdi 🕷", "Chang bosgan. Hech narsa yo‘q.", "«Bu yerda ishora yo‘q» deb yozilgan qog‘oz 😅", "Ichidan eski paypoq chiqdi 🧦", "Kimdir oldin shu yerda uxlab qolgan 😴", "Bo‘sh. Lekin chiroyli buyum ekan."]
SEK = {3: 420, 5: 660, 8: 960}


def _j_rang():
    L = random.choice((3, 4))
    R = random.sample(range(6), random.randint(3, L))
    D = dict(zip(R, random.sample(range(10), len(R))))
    S = R + [random.choice(R) for _ in range(L - len(R))]
    random.shuffle(S)
    return dict(tur="rang", m=S, kod="".join(str(D[r]) for r in S), savol="Doskada ranglar bor. Har bir rang qaysi raqam ekanini buyumlardan toping!", ish=[f"{RRANG[r][0]} {RNOM[r].capitalize()} = {D[r]}" for r in R])


def _j_sanash():
    B = random.sample(range(len(SAN)), 4)
    N = [random.randint(3, 9) for _ in B]
    m = list(zip(B, N))
    random.shuffle(m)
    return dict(tur="sanash", m=m, kod="".join(map(str, N[:3])), savol="Doskadagi rasmlarni sanang. Qaysilarini va qaysi tartibda, buni buyumlar aytadi!", ish=[f"Kodning {i + 1}-raqami: nechta {SAN[b][0]} {SAN[b][1].lower()} bor?" for i, b in enumerate(B[:3])])


def _j_tenglama():
    A, B, C = random.sample(range(len(SAN)), 3)
    while True:
        a, b, c = (random.randint(1, 9) for _ in range(3))
        if len({a, b, c}) == 3 and b != c:
            break
    Q = [[A, "+", A, 2 * a], [A, "+", B, a + b], [C, "+", B, c + b] if random.random() < .5 or c < b else [C, "−", B, c - b]]
    yash = random.sample(range(3), 2)
    ish = [f"Yirtilgan qog‘oz: {i + 1}-qatordagi javob = {Q[i][3]}" for i in yash]
    K = random.sample([(A, a), (B, b), (C, c)], 3)
    return dict(tur="tenglama", m=dict(Q=[(x[0], x[1], x[2], "?" if i in yash else x[3]) for i, x in enumerate(Q)], K=[x[0] for x in K]), kod="".join(str(x[1]) for x in K), savol="Har bir rasm bitta raqam. Yetishmagan javoblarni buyumlardan toping, keyin pastdagi KOD tartibida kiriting!", ish=ish)


def _j_soat():
    R = random.sample(range(6), 3)
    m = [(random.randint(1, 12), random.randrange(0, 60, 5), r) for r in R]
    i, f = random.randrange(3), random.choice((-3, -2, -1, 1, 2, 3))
    h = (m[i][0] + f - 1) % 12 + 1
    return dict(tur="soat", m=m, kod=f"{h:02d}{m[i][1]:02d}", savol="To‘rt xonali kod: soat va daqiqa. Qaysi soat kerak va u to‘g‘rimi, buyumlardan bilasiz!", ish=[f"To‘g‘ri soatning ramkasi {RNOM[R[i]]} {RRANG[R[i]][0]}", f"U soat {abs(f)} soat {'orqada qolgan. Qo‘shish kerak' if f > 0 else 'oldinga ketib qolgan. Ayirish kerak'}", "Qolgan ikkita soat chalg‘itish uchun qo‘yilgan"])


def _j_mantiq():
    K = [f"{i:03d}" for i in range(1000)]
    k = random.choice([x for x in K if len(set(x)) == 3 and x[0] != "0"])
    a, b, c = map(int, k)
    G = [(f"Raqamlar yig‘indisi {a + b + c}", lambda x: sum(map(int, x)) == a + b + c), (f"Birinchi raqam ikkinchidan {abs(a - b)} ta {'katta' if a > b else 'kichik'}", lambda x: int(x[0]) - int(x[1]) == a - b), (f"Uchinchi raqam {'juft' if c % 2 == 0 else 'toq'}", lambda x: int(x[2]) % 2 == c % 2),
         (f"Ikkinchi raqam uchinchidan {abs(b - c)} ta {'katta' if b > c else 'kichik'}", lambda x: int(x[1]) - int(x[2]) == b - c), (f"Birinchi va uchinchi raqam yig‘indisi {a + c}", lambda x: int(x[0]) + int(x[2]) == a + c), (f"Eng katta raqam {max(a, b, c)}", lambda x: max(map(int, x)) == max(a, b, c)), (f"Kod {'500 dan katta' if a >= 5 else '500 dan kichik'}", lambda x: (int(x) >= 500) == (a >= 5))]
    while True:
        random.shuffle(G)
        I, Y = [], K
        for t, f in G:
            N = [x for x in Y if f(x)]
            if len(N) < len(Y):
                Y = N
                I.append(t)
            if len(Y) == 1:
                break
        if len(Y) == 1 and len(I) <= 5:
            return dict(tur="mantiq", m=None, kod=k, savol="Uch xonali kod. Har bir buyumda bitta shart yozilgan, hammasi rost!", ish=I)


def _j_kozgu():
    n = random.choice((4, 5))
    m, f = "".join(random.choice("0123456789") for _ in range(n)), random.choice((0, 1, 2))
    k = m if f == 0 else "".join(str((int(x) + f) % 10) for x in m)
    ish = ["Yozuv ko‘zguda teskari ko‘rinyapti. O‘ngdan chapga emas, to‘g‘risini o‘qing!"] + (["Har bir raqam to‘g‘ri, o‘zgartirish shart emas"] if f == 0 else [f"Har bir raqamga {f} qo‘shing. 9 dan oshsa, faqat oxirgi raqamini yozing"])
    return dict(tur="kozgu", m=m, kod=k, savol=f"{n} xonali kod ko‘zguda teskari ko‘rinyapti. Lekin shundayligicha yozsa bo‘ladimi? Buyumlarni ko‘ring!", ish=ish)


def _j_sim():
    S = random.sample(range(6), 5)
    t = random.randrange(5)
    G = [(f"{RNOM[S[i]].capitalize()} {RRANG[S[i]][0]} simga tegmang!", lambda x, i=i: x != i) for i in range(5) if i != t] + [(f"To‘g‘ri sim {i + 1}-simdan pastda", lambda x, i=i: x > i) for i in range(5) if t > i] + [(f"To‘g‘ri sim {i + 1}-simdan yuqorida", lambda x, i=i: x < i) for i in range(5) if t < i] + [(f"To‘g‘ri simning raqami {'juft' if t % 2 else 'toq'}", lambda x: x % 2 == t % 2)]
    while True:
        random.shuffle(G)
        I, Y = [], list(range(5))
        for a, f in G:
            N = [x for x in Y if f(x)]
            if len(N) < len(Y):
                Y = N
                I.append(a)
            if len(Y) == 1:
                break
        if len(Y) == 1 and 2 <= len(I) <= 4:
            return dict(tur="sim", m=S, kod=t, savol="Eshikni ochish uchun bitta simni kesish kerak. Noto‘g‘risini kessangiz, vaqt kamayadi! Qaysi sim, buyumlardan bilasiz.", ish=I)


JUMBOQ = [_j_rang, _j_sanash, _j_tenglama, _j_soat, _j_mantiq, _j_kozgu, _j_sim]


class Qulf(Xona):
    tur, UZUN, REJIM, KOP, KAM, BIRGA, BOTLI = "xona", [3, 5, 8], (1,), 12, 1, True, False
    QOIDA = "Hammangiz sirli xonada qamalib qoldingiz! Buyumlarni bosib ishora toping, uni <b>faqat o‘zingiz ko‘rasiz</b>, shuning uchun do‘stlaringizga ayting. Kodni topib, vaqt tugamasdan qoching ⏳"

    def uzun_nomi(self, n):
        return f"{n} ta qulf"

    def vaqti(self, n):
        return f"{SEK[n] // 60} daqiqa vaqt"

    hozir = staticmethod(time.monotonic)

    def qoldi(self):
        return self.oxir - self.hozir()

    async def oyna(self):
        self.k = random.randrange(len(XONA["xona"]))
        self.x = XONA["xona"][self.k]
        self.oxir, bosh = self.hozir() + SEK[self.n], self.hozir()
        self.xato = self.yordam = 0
        self.faol, X, J = set(), {}, []
        while len(J) < self.n:
            J += random.sample(JUMBOQ, len(JUMBOQ))
        self.ochgan = {}
        xabar = f"🚪 Eshik taqa-tuq yopildi! Siz <b>{self.x['nom'].lower()}</b>dasiz."
        for self.q in range(self.n):
            self.j = J[self.q]()
            self.B = random.sample(range(8), 6)
            I = self.j["ish"] + random.sample(BOSH, 6 - len(self.j["ish"]))
            random.shuffle(I)
            self.I, self.yoz, self.ochildi, self.bosqich, self.log, self.maslahat = I, {}, None, "qulf", [xabar], []
            Y = await self.rasm(await asyncio.to_thread(chizma3.xona, self.k, self.B, self.j["tur"], self.j["m"], self.q, self.n), self._matn(), self._kb())
            await self.ochir(X)
            X = Y
            while self.ochildi is None and self.qoldi() > 0:
                await self.kutish(max(min(20, self.qoldi()), .05))
                if self.ochildi is None and self.qoldi() > 0:
                    await self.izoh(X, self._matn(), self._kb())
            self.bosqich = "kut"
            if self.ochildi is None:
                await self.izoh(X, f"⏰ <b>Vaqt tugadi!</b>\n\nTo‘g‘ri javob: <b>{self._javob()}</b>")
                break
            xabar = f"🔓 {self.ism(self.ochildi)} {self.q + 1}-qulfni ochdi!"
        qochdi = self.ochildi is not None
        s = round(self.hozir() - bosh)
        vaqt = f"{s // 60}:{s % 60:02d}"
        rekord = ""
        if qochdi:
            kk = f"qx{self.C[0] if self.guruh else 0}:{self.n}"
            r = ombor.holat(kk)
            if not r or s < int(r.split("|")[0]):
                ombor.holat(kk, f"{s}|{','.join(str(u) for u in self.P[:6])}")
                rekord = "\n🏅 <b>Yangi rekord!</b>" + (f" Oldingisi {int(r.split('|')[0]) // 60}:{int(r.split('|')[0]) % 60:02d} edi" if r else "")
        await self.ochir({} if not qochdi else X)
        A = [u for u in self.P if u in self.faol] or self.P
        eng = max(self.ochgan, key=self.ochgan.get) if self.ochgan else None
        if qochdi:
            pul = 8 + 4 * self.n + max(int(self.qoldi() // 60), 0) * 2
            await self.taqsim([("🎉 Qochganlar: " + ", ".join(self.ism(u) for u in A), A, pul, True, "", ["xona"] + (["xona8"] if self.n == 8 else []))], "🔓 QULFLANGAN XONA: OZODLIK!", self.odam_nomi_(A), f"{self.n} qulf  •  {vaqt}",
                              f"⏱ Vaqt: <b>{vaqt}</b>, xato: {self.xato}, yordam: {self.yordam}{rekord}" + (f"\n🧠 Eng ko‘p qulf ochgan: {self.ism(eng)} ({self.ochgan[eng]} ta)" if eng and len(A) > 1 else ""))
        else:
            await self.taqsim([("Qamalib qolganlar: " + ", ".join(self.ism(u) for u in A), A, 2 + 2 * self.q, False, f"{self.q} / {self.n} qulf ochildi", [])], "🔐 VAQT TUGADI! Xonada qolib ketdingiz 😱", "", "", rasmli=False)

    def odam_nomi_(self, A):
        return (ombor.odam(A[0]) or {}).get("ism") if len(A) == 1 else "Zo‘r jamoa"

    def _javob(self):
        return f"{self.j['kod'] + 1}-sim ({RNOM[self.j['m'][self.j['kod']]]})" if self.j["tur"] == "sim" else self.j["kod"]

    def _matn(self):
        s = max(int(self.qoldi()), 0)
        return (f"🔐 <b>{self.q + 1}-qulf / {self.n}</b>   ⏳ <b>{s // 60}:{s % 60:02d}</b>{'  🚨' if s < 60 else ''}\n\n{self.j['savol']}\n\n" + "\n".join(self.log[-4:]) + (f"\n💡 {' '.join(self.maslahat)}" if self.maslahat else ""))[:1020]

    def _kb(self):
        o = lambda x: f"o:{self.kod}:{self.q}{x}"
        B = [T(f"{i + 1}. {self.x['buyum'][b][0]} {self.x['buyum'][b][1]}", o(f"b{i}")) for i, b in enumerate(self.B)]
        if self.j["tur"] == "sim":
            K = [[T(f"✂️ {i + 1} {RRANG[r][0]}", o(f"w{i}")) for i, r in enumerate(self.j["m"])]]
        else:
            K = [[T(str(i), o(f"r{i}")) for i in (1, 2, 3, 4, 5)], [T(str(i), o(f"r{i}")) for i in (6, 7, 8, 9, 0)]]
        return KB(*[B[i:i + 2] for i in (0, 2, 4)], *K, ([T("⌫ O‘chirish", o("o0"))] if self.j["tur"] != "sim" else []) + [T("💡 Yordam (−45 s)", o("y0"))])

    async def bosdi(self, c, x):
        u = c.from_user.id
        if self.bosqich != "qulf" or x[:-2] != str(self.q) or self.ochildi is not None:
            return await c.answer("Bu qulf ochilgan.")
        if u not in self.P:                                  # guruhdagi istalgan odam yordamga kelishi mumkin
            ombor.saqla(c.from_user)
            self.P.append(u)
        self.faol.add(u)
        a, i = x[-2], int(x[-1])
        if a == "b":
            return await c.answer(f"{self.x['buyum'][self.B[i]][0]} {self.x['buyum'][self.B[i]][1]}:\n\n{self.I[i]}", show_alert=True)
        if a == "y":
            return await self._yordam(c)
        if a == "w":
            return await self._tekshir(c, u, i)
        t = self.yoz.get(u, "")
        t = t[:-1] if a == "o" else t + str(i)
        self.yoz[u] = t
        n = len(self.j["kod"])
        if len(t) < n:
            return await c.answer("🔢 " + " ".join(t + "_" * (n - len(t))))
        self.yoz[u] = ""
        await self._tekshir(c, u, t)

    async def _tekshir(self, c, u, v):
        if v == self.j["kod"]:
            self.ochildi = u
            self.ochgan[u] = self.ochgan.get(u, 0) + 1
            await c.answer("🔓 OCHILDI! Zo‘r! 🎉")
        else:
            self.xato += 1
            self.oxir -= 20
            self.log.append(f"❌ {self.ism(u)}: <code>{v if self.j['tur'] != 'sim' else f'{v + 1}-sim'}</code> noto‘g‘ri, −20 soniya")
            await c.answer("❌ Noto‘g‘ri! −20 soniya", show_alert=False)
        self.ev.set()

    async def _yordam(self, c):
        k = self.j["kod"]
        m = len(self.maslahat)
        if self.j["tur"] == "sim":
            Y = [i for i in range(5) if i != k and f"{i + 1}-sim emas." not in self.maslahat]
            if m >= 3 or not Y:
                return await c.answer("Bu qulfga boshqa yordam yo‘q.", show_alert=True)
            self.maslahat.append(f"{random.choice(Y) + 1}-sim emas.")
        else:
            if m >= len(k) - 1:
                return await c.answer("Bu qulfga boshqa yordam yo‘q. Qolganini o‘zingiz toping 😉", show_alert=True)
            self.maslahat.append(f"{m + 1}-raqam: {k[m]}.")
        self.yordam += 1
        self.oxir -= 45
        await c.answer("💡 Yordam berildi, −45 soniya")
        self.ev.set()
