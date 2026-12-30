"""Changalzor: 50-500 katakli sarguzasht yo'li. Yakka, jamoaviy (sardor saylovi bilan), do'stlar bilan havola orqali yoki botlar bilan."""
import asyncio
import logging
import random
import re
from pathlib import Path

from . import chizma, ombor
from .asos import KB, MEN, OYIN, SALYUT, T, ber, orin, sandiq, yubor, yutuq
from .chizma import HUD, ZONA
from .juft import IZOH, QNOM, QOL, kim_yutdi
from .lobby import JNOM, Birlik, Xona

SAVOL = [x.split("|") for x in Path(__file__).with_name("savol.txt").read_text(encoding="utf-8").splitlines() if x]
UZUN = list(range(50, 501, 50))
BUYUM = {"qalqon": ("🛡", "Qalqon"), "raketa": ("🚀", "Raketa"), "banan": ("🍌", "Banan"), "almash": ("🔄", "Almashuv")}
BIZOH = {"qalqon": "keyingi yomonlikdan o‘zi saqlaydi", "raketa": "darhol +8 katak", "banan": "eng oldindagi raqib −6 katak", "almash": "oldingizdagi eng yaqin raqib bilan joy almashish"}
TOSH = [("❤️", "Yoqut", 30), ("💙", "Zangori yoqut", 25), ("💚", "Zumrad", 20), ("💛", "Topaz", 12), ("💜", "Ametist", 7), ("🖤", "Qora marvarid", 4), ("💎", "Olmos", 2)]
# xavf: (belgi, matn, to'g'ri tugma, noto'g'rilari)
XAVF = [("🐯", "Yo‘lbars sakradi!", "🌳 Daraxtga", ["🏃 Yuguraman", "🍖 Silayman", "😴 Yotaman"]), ("🐊", "Timsoh og‘zini ochdi!", "🏝 Qirg‘oqqa", ["🏊 Suvga", "🤝 Salomlashaman", "🦷 Tishini sanayman"]),
        ("🦍", "Gorilla ko‘kragiga uryapti!", "🍌 Banan beraman", ["🥊 Urishaman", "📸 Selfi", "🗣 Baqiraman"]), ("🌪", "Bo‘ron kelyapti!", "🕳 Yerto‘laga", ["🪁 Varrak uchiraman", "☂️ Soyabon", "🌳 Daraxtga"]),
        ("🌋", "Vulqon otildi!", "🚁 Vertolyotga", ["🧯 O‘chiraman", "🍢 Kabob pishiraman", "🏊 Lavaga"]), ("🐝", "Arilar hujum qildi!", "💧 Suvga", ["🍯 Asal so‘rayman", "👋 Qo‘l silkiyman", "🌸 Gul beraman"]),
        ("🦈", "Akula yaqinlashdi!", "🚤 Qayiqqa", ["🤿 Tagiga", "🐟 Baliq bo‘laman", "🏊 Poyga qilaman"]), ("🐺", "Bo‘rilar o‘rab oldi!", "🔥 Olov yoqaman", ["🐶 Kuchuk deyman", "🌙 Birga uvlayman", "🦴 Suyak otaman"]),
        ("👾", "O‘zga sayyoraliklar!", "🛸 Yashirinaman", ["📱 Kontakt olaman", "👽 Mehmonga boraman", "💃 Raqsga tushaman"]), ("⚡", "Chaqmoq uryapti!", "🏠 Uyga", ["🌳 Daraxt tagiga", "🗼 Minoraga", "📡 Antenna ushlayman"])]
JIM = [("🐻", "Ayiq hidlayapti! QIMIRLAMANG!"), ("👻", "Arvoh o‘tyapti! NAFAS CHIQARMANG!"), ("🦖", "Dinozavr faqat qimirlaganni ko‘radi! QOTIB TURING!")]
TINCH = ["Tinch joy. Nafas rostlab oling 😌", "Atrof jimjit... Shubhali jimjit 👀", "Hech narsa yo‘q. Bu ham omad 🍀", "Maymun sizga qo‘l silkidi 🐒"]
daqiqa = lambda n, b: tuple(max(round(n * (.02 + .05 * b) * k), q) for k, q in ((.6, 3), (1.4, 6)))      # sinov o'yinlaridan olingan


class Figura(Birlik):
    """Taxtadagi bitta figura."""

    def __init__(self, i, A, jamoa=False):
        super().__init__(i, A, jamoa)
        self.joy, self.jon, self.B, self.karra, self.toshlar, self.yengdi, self.nol, self.lahnat = 0, 3, [], 1, [], 0, False, None


class Changalzor(Xona):
    tur, UZUN = "chz", UZUN
    QOIDA = "🎲 Zar tashlang, to‘siqlardan o‘ting va ibodatxonaga birinchi yeting!\nQora chuqur 0 ga qaytaradi, arqon yuqoriga olib chiqadi, ilon pastga tushiradi."
    SARDOR_ISHI = "Sardor yo‘l uzunligini tanlaydi va buyumlarni ishlatadi."

    def uzun_nomi(self, n):
        return f"{n} katak"

    def vaqti(self, n):
        return f"~{'–'.join(map(str, daqiqa(n, max(len(self.P) if self.rejim == 1 else self.rejim, 2))))} daqiqa"

    async def bosdi(self, c, x):
        u = c.from_user.id
        if self.bosqich == "yur" and x[0] in "rb":
            b = self.navbat
            if u not in b.A:
                return await c.answer(f"Hozir {re.sub('<[^>]+>', '', self.bnom(b))} navbati.")
            if x == "r":
                if u != b.u and u != b.sardor:
                    return await c.answer("Zarni navbatdagi a’zo yoki sardor tashlaydi 🎖")
                self.amal = "r"
            else:
                if b.jamoa and u != b.sardor:
                    return await c.answer("Buyumlarni faqat sardor ishlatadi 🎖", show_alert=True)
                if x[1:] not in b.B or x[1:] == "qalqon":
                    return await c.answer("🛡 Qalqon o‘zi ishlaydi: keyingi yomonlikdan saqlaydi." if x[1:] == "qalqon" else "Bu buyum yo‘q.", show_alert=True)
                self.amal = x[1:]
            await c.answer()
            return self.ev.set()
        await c.answer("Bu bosqich tugagan.")

    async def matn(self, m):
        """Faqat emoji jazosi: harf yozgan orqaga ketadi."""
        for b in getattr(self, "Q", []):
            if b.lahnat == m.from_user.id and re.search(r"[^\W\d_]", m.text or ""):
                b.lahnat = None
                b.joy = max(b.joy - 3, 1)
                try:
                    await m.reply("🤐 Faqat emoji bilan yozish kerak edi! −3 katak 😂")
                except Exception:
                    pass

    # ------------------------------------------------------------ o'yin
    def katak(self, j):
        """(tur, qiymat). Hudud rejasidan."""
        if j >= self.n:
            return "marra", 0
        z, i = divmod(j - 1, HUD)
        R, i = ZONA[z], i + 1
        t = R["tur"][i - 1]
        q = R.get(t, {}).get(str(i), 0) if t in ("liana", "ilon", "plus", "minus") else 0
        return t, q + z * HUD if t in ("liana", "ilon") else q

    def sur(self, b, k):
        """Kataklar soni bo'yicha suradi. Hodisa bilan marradan o'tib bo'lmaydi."""
        a = b.joy
        b.joy = max(min(b.joy + k, self.n - 1), 1)
        return f"{'⬆️' if b.joy >= a else '⬇️'} {a} → {b.joy}"

    def raqiblar(self, b):
        return [x for x in self.Q if x is not b]

    def himoya(self, b):
        if "qalqon" in b.B:
            b.B.remove("qalqon")
            return True
        return False

    async def oyna(self):
        A = self.jamoalar() if self.rejim > 1 else [[u] for u in self.P]
        self.Q = [Figura(i, x, self.rejim > 1) for i, x in enumerate(A)]
        self.bosqich = "saylov"
        if self.rejim > 1:
            await self.saylov()
        random.shuffle(self.Q)
        self.S, self.zar, self.boshi = random.sample(SAVOL, len(SAVOL)), {}, asyncio.get_running_loop().time()
        for b in self.Q:
            b.joy = 1
        g, i, taxta = None, 0, {}
        while not g:
            b = self.navbat = self.Q[i % len(self.Q)]
            i += 1
            if b.kut:
                b.kut -= 1
                await self.ayt(f"⛓ {self.bnom(b)} bu safar navbatini o‘tkazib yuboradi.")
                await asyncio.sleep(1.2 * self.pauza)
                continue
            if i > 60 * self.n:
                break
            yangi = await self.yurish(b, taxta)
            if yangi is None:                                # hamma uxlab qolgan
                return await self.ayt("😴 Hech kim o‘ynamayapti, Changalzor yopildi.", KB([T("🎮 O‘yinlar", "g:menyu" if self.guruh else "m:menyu")]))
            taxta = yangi
            if b.joy >= self.n:
                g = await self.darvoza(b) and b
            b.k += 1
        await self.tugadi(g)

    async def taxta_yubor(self, b, t, kb):
        F = []
        for x in self.Q:
            u = x.sardor or x.A[0]
            o = ombor.odam(u) if u > 0 else None
            F.append((min(x.joy, self.n), x.i, (o or {}).get("ism", "").split(" ")[0] or f"Bot-{-u}", (o or {}).get("figura") or ("🤖" if u < 0 else None), x is b, bool(x.sardor)))
        z = (min(b.joy, self.n) - 1) // HUD
        return await self.rasm(await asyncio.to_thread(chizma.taxta, F, self.n, z), t, kb)

    def holat(self, b):
        L = sorted(self.Q, key=lambda x: -x.joy)
        return "\n".join(f"{orin(i)} {self.bnom(x)}  <b>{x.joy}</b>  {'❤️' * x.jon}{'  ' + ''.join(BUYUM[y][0] for y in x.B) if x.B else ''}" for i, x in enumerate(L))

    async def yurish(self, b, eski):
        u, z = b.u, (b.joy - 1) // HUD
        t = (f"🌴 <b>{ZONA[z]['nom']}</b>  •  {b.joy} / {self.n}\n\n{self.holat(b)}\n\n👉 Navbat: {self.bnom(b)}" + (f", zarni <b>{self.ism(u)}</b> tashlaydi" if b.jamoa else "") + (f"\n⚡ Keyingi qadam ×{b.karra}!" if b.karra > 1 else ""))
        o = lambda x: f"o:{self.kod}:{x}"
        kb = lambda: None if u < 0 else KB([T("🎲 Zar tashlash", o("r"))], *[[T(f"{BUYUM[x][0]} {BUYUM[x][1]}", o("b" + x))] for x in dict.fromkeys(b.B) if x != "qalqon"], self.ovozli())
        X = await self.taxta_yubor(b, t, kb())
        await self.ochir(eski)
        self.bosqich, self.amal, s = "yur", None, 8 if b.uyqu > 1 else 40
        if u < 0:
            await asyncio.sleep(1.5 * self.pauza)
            Y = [x for x in b.B if x != "qalqon"]
            if Y and random.random() < .5:
                await self.buyum(b, random.choice(Y))
        else:
            while True:
                if not await self.kutish(s):
                    b.uyqu += 1
                    break
                b.uyqu = 0
                if self.amal == "r":
                    break
                if self.amal in b.B:
                    await self.buyum(b, self.amal)
        self.bosqich = "zar"
        if all(x.uyqu > 1 or x.A[0] < 0 for x in self.Q) and any(x.uyqu for x in self.Q):
            return None
        # zar: bitta, Telegram serveri tashlaydi
        c0 = u if u in self.C else self.C[0]
        try:
            m = await self.bot.send_dice(c0, emoji="🎲", message_thread_id=self.mavzu)
            v = m.dice.value
            if self.sahna:
                self.sahna.tarqat({"t": "zar", "v": v})
            for c in self.C:
                if c != c0:
                    try:
                        await self.bot.forward_message(c, c0, m.message_id)
                    except Exception:
                        pass
            await asyncio.sleep(3.2 * self.pauza)
        except Exception as x:
            logging.warning("Zar ketmadi: %s", x)
            v = random.SystemRandom().randint(1, 6)
            await self.ayt(f"🎲 {v}")
        self.zar.setdefault(b.i, []).append(v)
        q, b.karra = v * b.karra, 1
        a, b.joy = b.joy, min(b.joy + q, self.n)
        if (b.joy - 1) // HUD != (a - 1) // HUD:
            await self.ayt(f"🌍 {self.bnom(b)} yangi hududga kirdi: <b>{ZONA[(b.joy - 1) // HUD]['nom']}</b>!")
        if b.joy < self.n:
            await self.hodisa(b, u, f"🎲 <b>{v}</b>{f' ×{q // v}' if q != v else ''}  {self.bnom(b)}: {a} → <b>{b.joy}</b>")
            await asyncio.sleep(1.8 * self.pauza)
        self.tun += 1
        return X

    async def buyum(self, b, x):
        b.B.remove(x)
        t = f"{BUYUM[x][0]} {self.bnom(b)} «{BUYUM[x][1]}» ishlatdi!\n"
        if x == "raketa":
            t += self.sur(b, 8)
        elif x == "banan":
            r = max(self.raqiblar(b), key=lambda y: y.joy)
            t += f"{self.bnom(r)} qalqon bilan saqlandi 🛡" if self.himoya(r) else f"{self.bnom(r)} bananga sirpandi 😂 {self.sur(r, -6)}"
        else:
            L = [y for y in self.raqiblar(b) if y.joy > b.joy]
            if L:
                r = min(L, key=lambda y: y.joy)
                b.joy, r.joy = r.joy, b.joy
                t += f"{self.bnom(r)} bilan joy almashdi! Endi {b.joy}-katakda"
            else:
                b.B.append(x)
                t = "🔄 Oldinda hech kim yo‘q, almashuv saqlab qo‘yildi."
        await self.ayt(t)

    # ------------------------------------------------------------ hodisalar
    async def hodisa(self, b, u, bosh):
        tur, q = self.katak(b.joy)
        n = self.bnom(b)
        ayt = lambda t: self.ayt(f"{bosh}\n\n{t}")
        if tur == "oddiy":
            return await ayt(random.choice(TINCH))
        if tur == "plus":
            return await ayt(f"🟢 Shamol yordam berdi! <b>+{q}</b>  {self.sur(b, q)}")
        if tur == "liana":
            a, b.joy = b.joy, q
            return await ayt(f"🪜 Arqon topildi! Yuqoriga chiqdingiz: {a} → <b>{q}</b> 🎉")
        if tur in ("minus", "ilon", "chuqur"):
            if self.himoya(b):
                return await ayt(f"{'🐍 Ilon' if tur == 'ilon' else '🕳 Qora chuqur' if tur == 'chuqur' else '🔴 Botqoq'}! Lekin 🛡 qalqon saqlab qoldi 😮‍💨")
            if tur == "minus":
                return await ayt(f"🔴 Botqoqqa tushdingiz! <b>−{q}</b>  {self.sur(b, -q)}")
            if tur == "ilon":
                a, b.joy = b.joy, q
                return await ayt(f"🐍 Ilon yutib yubordi! Pastga: {a} → <b>{q}</b>")
            z = (b.joy - 1) // HUD                           # 1- va 2-hududda yo'l boshiga, uzoqroqda hudud boshiga
            a, b.joy, b.karra = b.joy, 1 if z < 2 else z * HUD + 1, 2
            b.nol = b.nol or z < 2
            return await ayt(f"🕳 <b>QORA CHUQUR!</b> {n} {a}-katakdan " + ("eng boshiga, 0 ga" if z < 2 else f"hudud boshiga, {b.joy}-katakka") + " tushib ketdi 😱\n\n🔥 Lekin alami bor: keyingi zar ×2!")
        if tur == "lager":
            b.jon = min(b.jon + 1, 4)
            return await ayt(f"⛺ Lager. Gulxan yonida dam oldingiz: {'❤️' * b.jon}")
        if tur == "quti":
            if len(b.B) >= 3:
                return await ayt(f"🎁 Quti bor edi, lekin sumkangiz to‘la 🎒 O‘rniga +2  {self.sur(b, 2)}")
            x = random.choices(list(BUYUM), (4, 3, 3, 1))[0]
            b.B.append(x)
            return await ayt(f"🎁 Qutidan chiqdi: <b>{BUYUM[x][0]} {BUYUM[x][1]}</b>\n<i>{BIZOH[x]}</i>")
        if tur == "xazina":
            i = random.choices(range(7), [x[2] for x in TOSH])[0]
            b.toshlar.append(i)
            t = f"💎 Xazina! <b>{TOSH[i][0]} {TOSH[i][1]}</b> topildi" + (" — juda nodir! 🤩" if TOSH[i][2] < 8 else "")
            if u > 0:
                ombor.y("INSERT INTO tosh VALUES(?,?,1) ON CONFLICT(id,tur) DO UPDATE SET soni=soni+1", u, i)
                k = ombor.q("SELECT COUNT(*) FROM tosh WHERE id=?", u)[0][0]
                t += f"\n{self.ism(u)} kolleksiyasi: {k} / 7"
                if k == 7:
                    L = []
                    yutuq(u, "tosh", L)
                    if L:
                        ombor.tanga(u, 100, self.C[0] if self.guruh else 0)
                        t += f"\n\n👑 <b>{self.ism(u)} — Changalzor hukmdori!</b> Hamma toshni yiqdi: +100 🪙"
            return await ayt(t)
        await self.ayt(bosh)
        await {"jumboq": self.jumboq, "duel": self.duel, "sehr": self.sehr, "xavf": self.xavf}[tur](b, u)

    def savol(self):
        if not self.S:
            self.S = random.sample(SAVOL, len(SAVOL))
        s, *V = self.S.pop()
        K = random.sample(V, 4)
        return s, K, K.index(V[0]), V[0]

    async def savolga(self, b, u, bosh, s):
        """Savol beradi: jamoada istalgan a'zo javob beradi. True - topdi."""
        t, K, j, togri = self.savol()
        X, Z = await self.sora(b.A if b.jamoa else [u], f"{bosh}\n\n<b>{t}</b>\n\n⏳ {s} soniya" + (". Jamoa, maslahatlashing! Birinchi javob hisobga olinadi" if b.jamoa and len(b.A) > 1 else ""), K, s, yakun=lambda _: j if random.random() < .6 else (j + 1) % 4, darhol="bir")
        v = next(iter(Z.values()))[0] if Z else None
        return X, v == j, f"❓ {t}\n" + (f"✅ <b>{togri}</b>" if v == j else f"❌ {K[v] if v is not None else 'javob yo‘q'}\nTo‘g‘ri javob: <b>{togri}</b>")

    async def jumboq(self, b, u):
        X, ok, t = await self.savolga(b, u, f"❓ <b>Jumboq!</b>  {self.bnom(b)}\nTopsangiz +5, topmasangiz −3", 25)
        await self.tahr(X, f"{t}\n\n" + (f"🧠 Barakalla! +5  {self.sur(b, 5)}" if ok else f"😅 −3  {self.sur(b, -3)}"))

    async def duel(self, b, u):
        r = min(self.raqiblar(b), key=lambda y: (abs(y.joy - b.joy), random.random()))
        v = r.u
        for urin in range(4):
            X, Z = await self.sora([u, v], f"✊✌️✋ <b>DUEL!</b>  {self.ism(u)} vs {self.ism(v)}\nYutgan +4, yutqazgan −3" + ("\n🔁 Durang bo‘ldi, yana bir marta!" if urin else "") + "\n\n⏳ 20 soniya", [f"{QOL[k]} {QNOM[k]}" for k in "tqo"], 20, 3, yakun=lambda _: random.randrange(3))
            x, y = ("tqo"[Z[p][0]] if p in Z else None for p in (u, v))
            if not x and not y:
                return await self.tahr(X, "😴 Ikkalasi ham uxlab qoldi, duel bo‘lmadi.")
            if x and y and x == y and urin < 3:
                await self.tahr(X, f"{self.ism(u)} {QOL[x]}  {QOL[y]} {self.ism(v)}\nDurang! 🔁")
                continue
            n = kim_yutdi(x, y) if x and y else 1 if x else 2
            n = n or random.choice((1, 2))
            g, l = (b, r) if n == 1 else (r, b)
            izoh = IZOH.get((x + y) if n == 1 else (y + x), "Qur’a hal qildi 🎲") if x and y else "Raqib ulgurmadi ⏰"
            return await self.tahr(X, f"✊✌️✋ {self.ism(u)} {QOL.get(x, '😴')}  vs  {QOL.get(y, '😴')} {self.ism(v)}\n{izoh}\n\n🏆 {self.bnom(g)} +4  {self.sur(g, 4)}\n💢 {self.bnom(l)} −3  {self.sur(l, -3)}")

    async def sehr(self, b, u):
        R, n = self.raqiblar(b), self.bnom(b)
        old = max(self.Q, key=lambda x: x.joy)
        V = ["almash", "qafas", "shamol", "kuch", "sovuq", "sovga"] + (["emoji", "emoji"] if self.guruh and u > 0 and MEN["oqiydi"] else [])
        x = random.choice(V)
        if x == "almash":
            r = random.choice(R)
            b.joy, r.joy = r.joy, b.joy
            t = f"🔄 {n} va {self.bnom(r)} joy almashdi!\n{n}: {b.joy},  {self.bnom(r)}: {r.joy}"
        elif x == "qafas":
            b.kut = 1
            t = f"⛓ {n} qafasga tushdi! Keyingi navbatini o‘tkazib yuboradi."
        elif x == "shamol":
            t = "🌬 Kuchli shamol! Boshqalar 3 katak orqaga uchdi:\n" + "\n".join(f"{self.bnom(r)} {self.sur(r, -3)}" for r in R)
        elif x == "kuch":
            b.karra = 2
            t = f"⚡ {n} sehrli etik topdi! Keyingi zar ×2"
        elif x == "sovuq" and old is not b:
            old.kut = 1
            t = f"🥶 Oldindagi {self.bnom(old)} muzlab qoldi! Bir navbat o‘ynamaydi."
        elif x == "emoji":
            b.lahnat = u
            t = f"🤐 <b>Emoji la’nati!</b> {self.ism(u)} keyingi navbatigacha guruhga faqat emoji bilan yozadi. Bitta harf yozsa, −3 katak 😂"
        else:
            t = "🎉 Changalzor saxiy! Hamma +2:\n" + "\n".join(f"{self.bnom(r)} {self.sur(r, 2)}" for r in self.Q)
        await self.ayt("🌀 <b>Sehr!</b>\n\n" + t)

    async def xavf(self, b, u):
        """Hamma birga qochadi."""
        H = [p for x in self.Q for p in x.A]
        jim = random.random() < .22
        if jim:
            em, t = random.choice(JIM)
            V = random.sample(["🏃 Qochaman", "🗣 Baqiraman", "👋 Salom", "🤳 Suratga olaman"], 4)
            X, Z = await self.sora(H, f"{em} <b>{t}</b>\n\nHech qaysi tugmani bosmang! ⏳ 7 soniya", V, 7, yakun=lambda _: None if random.random() < .8 else 0)
            omon = lambda p: p not in Z
        else:
            em, t, ok, xato = random.choice(XAVF)
            V = random.sample([ok] + xato, 4)
            X, Z = await self.sora(H, f"{em} <b>{t}</b>\n\nHAMMA darhol: «<b>{ok}</b>» ⏳ 12 soniya", V, 12, yakun=lambda _: V.index(ok) if random.random() < .78 else random.randrange(4))
            omon = lambda p: p in Z and V[Z[p][0]] == ok
        L = []
        for x in self.Q:
            yaxshi = sum(omon(p) for p in x.A)
            if yaxshi * 2 >= len(x.A):
                x.yengdi += 1
                L.append(f"✅ {self.bnom(x)}" + (f" ({yaxshi}/{len(x.A)})" if x.jamoa else ""))
                continue
            x.jon -= 1
            if x.jon > 0:
                L.append(f"💔 {self.bnom(x)}  {'❤️' * x.jon}")
            else:
                x.jon = 3
                k = max((x.joy - 1) // HUD * HUD + (25 if (x.joy - 1) % HUD + 1 > 25 else 1), 1)
                a, x.joy = x.joy, min(k, x.joy)
                L.append(f"☠️ {self.bnom(x)} jonsiz qoldi! {'Lagerga' if k % HUD == 25 else 'Hudud boshiga'} qaytdi: {a} → {x.joy}")
        tez = "" if jim else next((f"\n\n⚡ Eng chaqqoni: {self.ism(p)}" for p, (v, _) in sorted(Z.items(), key=lambda z: z[1][1]) if p > 0 and V[v] == ok), "")
        await self.tahr(X, f"{em} <b>{t}</b>\n\n" + "\n".join(L) + tez)

    async def darvoza(self, b):
        """Marra: ibodatxona darvozasi savol so'raydi."""
        await self.taxta_yubor(b, f"🏛 <b>{self.bnom(b)} ibodatxonaga yetdi!</b>\n\nDarvoza ochilishi uchun bitta savolga javob berish kerak...", None)
        X, ok, t = await self.savolga(b, b.u, f"🏛 <b>Darvoza savoli!</b>  {self.bnom(b)}\nTopsangiz g‘alaba, topmasangiz −8 katak", 30)
        if ok:
            await self.tahr(X, f"{t}\n\n🔓 <b>Darvoza ochildi!</b>")
            return True
        b.joy = self.n - 8
        await self.tahr(X, f"{t}\n\n🚪 Darvoza yopiq qoldi. Orqaga: <b>{b.joy}</b>-katak")
        await asyncio.sleep(2 * self.pauza)
        return False

    # ------------------------------------------------------------ yakun
    async def tugadi(self, g):
        self.bosqich = "tamom"
        L = sorted(self.Q, key=lambda x: (x is not g, -x.joy))
        chat = self.C[0] if self.guruh else 0
        botga = any(u < 0 for u in self.P) and sum(u > 0 for u in self.P) < 2
        J, Q = [], []
        for i, b in enumerate(L):
            yutdi = b is g
            pul = min((35 + self.n // 10 + 4 * len(self.Q) if yutdi else 8 + self.n // 25) + b.yengdi + 2 * len(b.toshlar), 120)
            pul = min(pul, 3 * self.tun // len(self.Q) + 10)
            n = 0
            for u in b.A:
                if u < 0:
                    continue
                n, R = ber(u, "chz", pul, yutdi, chat, botga)
                if yutdi:
                    if not botga:
                        sandiq(u, R, chat)
                        R.insert(0, R.pop())
                    for k, shart in (("chz", True), ("qaytish", b.nol), ("uzoq", self.n >= 200)):
                        if shart:
                            yutuq(u, k, R)
                Q += [f"{self.ism(u)}: {x}" for x in R]
            J.append(f"{orin(i)} {self.bnom(b)}: {b.joy}-katak" + (f"  +{n} 🪙{' har biriga' if b.jamoa and len(b.A) > 1 else ''}" if n else ""))
        hisob = "\n".join(f"{self.bnom(b)}: " + " ".join(f"{k}×{self.zar[b.i].count(k)}" for k in range(1, 7)) + f"  (o‘rtacha {sum(self.zar[b.i]) / len(self.zar[b.i]):.1f})" for b in L if self.zar.get(b.i))
        t = f"🏛 <b>CHANGALZOR: {self.bnom(g)} YUTDI!</b>\n\n" + "\n".join(J) + ("\n\n" + "\n".join(Q[:8]) if Q else "")
        kb = KB([T("🔁 Yana o‘ynaymiz", "g:chz" if self.guruh else "m:chz")], [T("🎮 O‘yinlar", "g:menyu" if self.guruh else "m:menyu")])
        u = g.sardor or g.A[0]
        from . import rasm
        nom = f"{JNOM[g.i].split(' ', 1)[1]} jamoa" if g.jamoa else (ombor.odam(u) or {}).get("ism") if u > 0 else f"Bot-{-u}"
        await self.rasm(await asyncio.to_thread(rasm.golib, nom, OYIN["chz"].split(" ", 1)[1], f"{self.n} katak  •  " + (self.nom or f"{len(self.Q)} raqib")), t[:1020], kb)
        await self.ayt(f"📊 <b>Zar hisoboti</b>\nZarni Telegram serveri tashlaydi, bot unga ta’sir qilolmaydi.\n\n{hisob}")
        if not self.guruh:
            for p in g.A:
                if p in self.C:
                    await yubor(self.bot, p, "🎉", **{"message_effect_id": SALYUT})
