"""O'yin xonasi asosi: odam yig'ish, jamoalar, do'stlar havolasi, sardor saylovi, yo'l uzunligini tanlash, umumiy savollar va mukofot."""
import asyncio
import logging
import random
import re
from collections import Counter
from urllib.parse import quote

from aiogram.types import BufferedInputFile, WebAppInfo

from archhelp.server import MANZIL

from . import chizma, ombor
from .asos import FAOL, IB, KB, MEN, OYIN, SALYUT, T, XONA, ber, fon, havola, ism, kod, orin, sandiq, tahrir, yubor, yutuq

JNOM = ["🔴 Qizil", "🔵 Ko‘k", "🟢 Yashil"]
RBELGI = ["🔴", "🔵", "🟢", "🟠", "🟣", "🩷"]


class Birlik:
    """Bitta ishtirokchi: yakka odam yoki jamoa."""

    def __init__(self, i, A, jamoa=False):
        self.i, self.A, self.jamoa, self.sardor, self.k, self.kut, self.uyqu = i, A, jamoa, None, 0, 0, 0

    @property
    def u(self):
        """Navbatdagi a'zo."""
        return self.A[self.k % len(self.A)]


class Xona:
    tur, QOIDA, SARDOR_ISHI = "", "", ""
    UZUN = [1]                                               # tanlanadigan uzunliklar
    REJIM = (1, 2, 3)                                        # 1 - yakka (yoki birga), 2/3 - jamoa
    mehmon = ""                                              # boshqa bot (ARCHHELP) orqali ochilgan bo'lsa, uning username'i
    KOP, KAM, BIRGA, BOTLI, BOTLI_JAMOA = 6, 2, False, True, False

    def uzun_nomi(self, n):
        return str(n)

    def vaqti(self, n):
        return ""

    def __init__(self, bot, chatlar, egasi, nom="", mavzu=None, botlar=0, havolali=False):
        self.bot, self.C, self.egasi, self.nom, self.mavzu, self.havolali = bot, list(chatlar), egasi, nom, mavzu, havolali
        self.guruh = self.C[0] < 0
        self.kod, self.ev, self.v, self.bosqich, self.n, self.rejim, self.xabar, self.bekor = kod(), asyncio.Event(), None, "xona", self.UZUN[0], self.REJIM[0], {}, False
        self.P = [egasi] + [-i for i in range(1, botlar + 1)]
        self.J = {}                                          # jamoaviy: odam -> jamoa raqami
        if self.rejim > 1:
            for p in self.P:
                self._joyla(p)
        self.Z, self.kutilyapti, self.pauza, self.tun = {}, None, 1.0, 0
        self.oynada, self.suratlar, self.sahna, self.rn = {}, {}, None, 0      # sahifada ko'rinadigan oxirgi xabarlar va rasmlar, sahifaning o'zi

    # ------------------------------------------------------------ sahifa (gaplashib o'ynash)
    def ovozli(self):
        """Sahifani ochadigan tugma. Botlar bilan yolg'iz o'ynalsa kerak emas."""
        t = "🎤 Gaplashib o‘ynash"
        if self.guruh:
            return [IB(text=t, url=f"https://t.me/{self.mehmon or MEN['username']}?start=ovz_{self.kod}")]
        return [IB(text=t, web_app=WebAppInfo(url=f"{MANZIL or 'https://archhelp.onrender.com'}/changalzor?k={self.kod}"))] if self.havolali else []

    def _kor(self, X, t=None, kb=None, bayt=None, och=False):
        """Chatga ketgan xabarning sahifadagi nusxasi."""
        if not X:
            return
        k = "%d_%d" % next(iter(X.items()))
        if och:
            self.oynada.pop(k, None)
        else:
            q = self.oynada.setdefault(k, {"k": k, "r": 0})
            if bayt:
                self.rn += 1
                q["r"], self.suratlar[self.rn] = self.rn, bayt
                for eski in list(self.suratlar)[:-3]:
                    del self.suratlar[eski]
            q["m"] = t or ""
            q["b"] = [r for r in ([[b.text, b.callback_data] for b in r if (b.callback_data or "").startswith("o:")] for r in (kb.inline_keyboard if kb else [])) if r]
            while len(self.oynada) > 5:
                self.oynada.pop(next(iter(self.oynada)))
        if self.sahna:
            self.sahna.yangi({"k": k, "och": 1, "b": []} if och else self.oynada[k])

    # ------------------------------------------------------------ xabarlar
    def ism(self, u):
        return f"🤖 Bot-{-u}" if u < 0 else ism(u, self.C[0] if self.guruh else 0)

    def bnom(self, b):
        return JNOM[b.i] if b.jamoa else f"{RBELGI[b.i]} {self.ism(b.A[0])}"

    async def ayt(self, t, kb=None):
        R = await asyncio.gather(*(yubor(self.bot, c, t, kb, self.mavzu) for c in self.C))
        X = {c: m.message_id for c, m in zip(self.C, R) if m}
        self._kor(X, t, kb)
        return X

    async def tahr(self, X, t, kb=None):
        self._kor(X, t, kb)
        await asyncio.gather(*(tahrir(self.bot, c, m, t, kb) for c, m in X.items()))

    async def rasm(self, bayt, t, kb=None):
        X, f = {}, BufferedInputFile(bayt, "oyin.jpg")
        for c in self.C:
            try:
                m = await self.bot.send_photo(c, f, caption=t, reply_markup=kb, message_thread_id=self.mavzu)
                X[c] = m.message_id
                f = m.photo[-1].file_id if getattr(m, "photo", None) else f
            except Exception as x:
                logging.warning("Rasm ketmadi: %s", x)
                m = await yubor(self.bot, c, t, kb, self.mavzu)
                if m:
                    X[c] = m.message_id
        self._kor(X, t, kb, bayt)
        return X

    async def izoh(self, X, t, kb=None):
        """Rasm ostidagi matnni yangilaydi."""
        self._kor(X, t, kb)
        for c, m in X.items():
            try:
                await self.bot.edit_message_caption(chat_id=c, message_id=m, caption=t, reply_markup=kb)
            except Exception as x:
                if "not modified" not in str(x):
                    logging.warning("Izoh yangilanmadi: %s", x)

    async def ochir(self, X):
        self._kor(X, och=True)
        for c, m in X.items():
            try:
                await self.bot.delete_message(c, m)
            except Exception:
                pass

    async def kutish(self, s):
        try:
            await asyncio.wait_for(self.ev.wait(), s)
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            self.ev.clear()

    # ------------------------------------------------------------ boshlash
    def boshla(self):
        for c in self.C:
            x = FAOL.get(c)
            if x and x.v:
                x.v.cancel()
            FAOL[c] = self
        XONA[self.kod] = self
        self.v = fon(self._yur())
        return self

    async def _yur(self):
        try:
            if await self.yig():
                await self.oyna()
        except asyncio.CancelledError:
            raise
        except Exception as x:
            logging.exception("%s: %s", self.tur, x)
            await self.ayt("⚠️ O‘yinda xatolik bo‘ldi, uni to‘xtatdim. Qayta boshlab ko‘ring.")
        finally:
            XONA.pop(self.kod, None)
            if self.sahna:
                self.sahna.tugadi()
            for c in self.C:
                if FAOL.get(c) is self:
                    del FAOL[c]

    def _xona(self):
        t, uz = f"<b>{OYIN[self.tur].upper()}</b>\n\n{self.QOIDA}\n\n", f"📏 {self.uzun_nomi(self.n)}" + (f" ({self.vaqti(self.n)})" if self.vaqti(self.n) else "")
        if self.rejim == 1:
            t += f"{'🤝 <b>Birga</b>' if self.BIRGA else '👤 <b>Yakka</b>'}  •  {uz}\n\n" + "\n".join(f"{RBELGI[i % 6]} {self.ism(u)}" for i, u in enumerate(self.P))
        else:
            t += f"👥 <b>{self.rejim} jamoa</b>  •  📏 davomiyligini sardorlar tanlaydi\n\n" + "\n".join(f"<b>{JNOM[j]}</b> ({len(A)}): " + (", ".join(self.ism(u) for u in A) or "—") for j, A in enumerate(self.jamoalar()))
        o = lambda x: f"o:{self.kod}:{x}"
        q = [[T("✋ Qo‘shilaman", o("kir"))]] if self.rejim == 1 else [[T(JNOM[j], o(f"kir{j}")) for j in range(self.rejim)]]
        if self.havolali:
            h = f"https://t.me/{self.mehmon}?start={self.tur}_{self.kod}" if self.mehmon else havola(f"{self.tur}_{self.kod}")
            t += f"\n\n🔗 Do‘stlaringizga yuboring:\n{h}"
            q = ([] if self.rejim == 1 else q) + [[IB(text="📤 Do‘stlarga yuborish", url=f"https://t.me/share/url?url={quote(h)}&text={quote(OYIN[self.tur] + ' o‘ynaymizmi? Kel, seni kutyapman 😎')}")]]
        q.append(([T({1: "👤 Rejim: yakka", 2: "👥 Rejim: 2 jamoa", 3: "👥 Rejim: 3 jamoa"}[self.rejim], o("rejim"))] if len(self.REJIM) > 1 else []) + ([T(f"📏 {self.uzun_nomi(self.n)}", o("uzun"))] if self.rejim == 1 else []))
        q.append(([T("🤖 Bot qo‘shish", o("bot"))] if self._botga_joy() else []) + [T("▶️ Boshlash", o("bosh"))])
        return t, KB(*q, self.ovozli(), [T("❌ Bekor qilish", o("yop"))])

    def jamoalar(self):
        return [[u for u in self.P if self.J.get(u) == j] for j in range(self.rejim)]

    def _botga_joy(self):
        return self.BOTLI and (self.rejim == 1 or self.BOTLI_JAMOA) and len(self.P) < self.KOP and sum(p < 0 for p in self.P) < 5

    def tayyormi(self):
        if self.rejim == 1:
            return None if len(self.P) >= self.KAM else "Kamida 2 kishi kerak. Bot ham qo‘shsangiz bo‘ladi 🤖"
        L = [len(x) for x in self.jamoalar()]
        if min(L) < 1:
            return "Har jamoada kamida 1 kishi bo‘lsin." + (" Bot ham qo‘shsangiz bo‘ladi 🤖" if self.BOTLI_JAMOA else "")
        if len(self.REJIM) > 1 and max(L) < 2:
            return "Bir jamoa kamida 2 kishidan iborat bo‘lsin yoki yakka rejimda o‘ynang."
        return "Jamoalar teng emas: farq 1 kishidan oshmasin." if max(L) - min(L) > 1 else None

    async def yig(self):
        self.xabar = await self.ayt(*self._xona())
        for _ in range(120):                                 # 10 daqiqa
            bor = await self.kutish(5)
            if self.bekor:
                await self.tahr(self.xabar, f"<b>{OYIN[self.tur].upper()}</b>\n\n❌ O‘yin bekor qilindi.", KB([T("🎮 O‘yinlar", "g:menyu" if self.guruh else "m:menyu")]))
                return False
            if self.bosqich == "bosh":
                await self.tahr(self.xabar, f"<b>{OYIN[self.tur].upper()}</b>\n\n🚀 O‘yin boshlandi!")
                return True
            if bor:
                await self.tahr(self.xabar, *self._xona())
        await self.tahr(self.xabar, f"<b>{OYIN[self.tur].upper()}</b>\n\n⌛ Hech kim boshlamadi, xona yopildi.", KB([T("🔁 Qayta ochish", f"g:{self.tur}" if self.guruh else f"m:{self.tur}")]))
        return False

    async def qoshil(self, u, chat):
        """Havola orqali kelgan do'st."""
        if self.bosqich != "xona":
            return "Bu o‘yin boshlangan. Keyingisida qatnashing."
        if u in self.P:
            return "Siz allaqachon shu xonadasiz."
        if len(self.P) >= max(self.KOP, 6):
            return "Xonada joy qolmadi."
        x = FAOL.get(chat)
        if x and x is not self:
            x.v and x.v.cancel()
        self.P.append(u)
        if self.rejim > 1:
            self._joyla(u)
        self.C.append(chat)
        FAOL[chat] = self
        m = await yubor(self.bot, chat, *self._xona())
        if m:
            self.xabar[chat] = m.message_id
        self.ev.set()

    def _joyla(self, u):
        self.J[u] = min(range(self.rejim), key=lambda j: sum(v == j for v in self.J.values()))

    async def xona_tugma(self, c, x):
        u = c.from_user.id
        if x.startswith("kir"):
            if self.rejim > 1:
                j = int(x[3:] or 0)
                if self.J.get(u) == j:
                    return await c.answer("Siz shu jamoadasiz 👌")
                if u not in self.P and len(self.P) >= 20:
                    return await c.answer("Joy qolmadi.", show_alert=True)
                self.J[u] = j
                if u not in self.P:
                    self.P.append(u)
                await c.answer(f"{JNOM[j]} jamoadasiz!")
            else:
                if u in self.P:
                    return await c.answer("Siz allaqachon o‘yindasiz 👌")
                if len(self.P) >= self.KOP:
                    return await c.answer("Joy qolmadi." + (" Ko‘p bo‘lsangiz, jamoaviy o‘ynang." if len(self.REJIM) > 1 else ""), show_alert=True)
                self.P.append(u)
                await c.answer("Qo‘shildingiz! 🎉")
            return self.ev.set()
        if u != self.egasi:
            return await c.answer("Buni o‘yinni ochgan odam tanlaydi.", show_alert=True)
        if x == "rejim":
            self.rejim = self.REJIM[(self.REJIM.index(self.rejim) + 1) % len(self.REJIM)]
            if self.rejim > 1:
                self.P = [p for p in self.P if p > 0 or self.BOTLI_JAMOA]
                self.J = {}
                for p in self.P:
                    self._joyla(p)
            else:
                self.P = self.P[:self.KOP]
        elif x == "uzun":
            self.n = self.UZUN[(self.UZUN.index(self.n) + 1) % len(self.UZUN)]
        elif x == "bot" and self._botga_joy():
            self.P.append(min([p for p in self.P if p < 0], default=0) - 1)
            if self.rejim > 1:
                self._joyla(self.P[-1])
        elif x == "bosh":
            xato = self.tayyormi()
            if xato:
                return await c.answer(xato, show_alert=True)
            self.bosqich = "bosh"
        elif x == "yop":
            self.bekor = True
        await c.answer()
        self.ev.set()

    # ------------------------------------------------------------ umumiy savol-javob
    async def sora(self, kimlar, t, tugmalar, s, qator=2, yakun=None, darhol=True):
        """Bir necha odamdan bir vaqtda javob oladi: {odam: (raqam, tartib)}. Botlar yakun(bot) bilan javob beradi."""
        self.kutilyapti, self.Z = set(kimlar), {}
        self.nechta, self.darhol, self.savol_id = len(tugmalar), darhol, kod()[:3]
        B = [T(x, f"o:{self.kod}:z{self.savol_id}{i}") for i, x in enumerate(tugmalar)]
        X = await self.ayt(t, KB(*[B[i:i + qator] for i in range(0, len(B), qator)]))
        odam = [u for u in kimlar if u > 0]
        if odam:
            await self.kutish(s)
        else:
            await asyncio.sleep(1.6 * self.pauza)
        for u in kimlar:
            if u < 0 and yakun and u not in self.Z:
                r = yakun(u)
                if r is not None:
                    self.Z[u] = (r, len(self.Z))
        self.kutilyapti = None
        return X, self.Z

    async def tugma(self, c, x):
        u = c.from_user.id
        if self.bosqich == "xona":
            return await self.xona_tugma(c, x)
        if x[0] == "z" and self.kutilyapti is not None:
            if x[1:4] != self.savol_id:
                return await c.answer("Bu savol yopilgan.")
            if u not in self.kutilyapti:
                return await c.answer("Hozir bu sizga emas 👀" if u in self.P else "Siz bu o‘yinda yo‘qsiz. Keyingisida qo‘shiling 😉")
            if u in self.Z:
                return await c.answer("Javobingiz qabul qilingan.")
            self.Z[u] = (int(x[4:]), len(self.Z))
            await c.answer("✅")
            if all(p in self.Z for p in self.kutilyapti if p > 0) or self.darhol == "bir":
                self.ev.set()
            return
        await self.bosdi(c, x)

    async def bosdi(self, c, x):
        await c.answer("Bu bosqich tugagan.")

    async def matn(self, m):
        """Chatga yozilgan xabar."""

    def birliklar(self):
        A = self.jamoalar() if self.rejim > 1 else [[u] for u in self.P]
        return [Birlik(i, x, self.rejim > 1) for i, x in enumerate(A)]

    # ------------------------------------------------------------ sardor saylovi
    async def saylov(self):
        S = {}
        for b in self.Q:
            if len(b.A) == 1:
                b.sardor = b.A[0]
                continue
            nom = [re.sub("<[^>]+>", "", self.ism(u)).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&") for u in b.A]
            X, Z = await self.sora(b.A, f"🗳 <b>{JNOM[b.i]} jamoa sardor saylaydi!</b>\n\nFaqat shu jamoa a’zolari ovoz beradi. ⏳ 25 soniya\n\n{self.SARDOR_ISHI}", nom, 25)
            O = Counter(v for v, _ in Z.values()).most_common()
            eng = [i for i, k in O if k == O[0][1]] if O else list(range(len(b.A)))
            b.sardor = b.A[random.choice(eng)]
            await self.tahr(X, f"🗳 <b>{JNOM[b.i]} jamoa</b>\n\n" + "\n".join(f"{self.ism(b.A[i])}: {'🟡' * k}" for i, k in O) + ("" if O else "Hech kim ovoz bermadi") + ("\n🎲 Ovozlar teng, qur’a tashlandi" if len(eng) > 1 else "") + f"\n\n🎖 Sardor: <b>{self.ism(b.sardor)}</b>!")
        if any(len(b.A) > 1 for b in self.Q):
            for b in self.Q:
                o = ombor.odam(b.sardor) if b.sardor > 0 else None
                if o:
                    ombor.y("UPDATE odam SET sardor=sardor+1 WHERE id=?", b.sardor)
                    yutuq(b.sardor, "sardor", [])
                S[b.i] = ((o or {}).get("ism", "").split(" ")[0] or f"Bot-{-b.sardor}", JNOM[b.i].split(" ", 1)[1] + " jamoa", b.i, (o or {}).get("figura") or ("🤖" if b.sardor < 0 else None))
            await self.rasm(await asyncio.to_thread(chizma.sardor_kartasi, list(S.values())), "🎖 <b>Sardorlar saylandi!</b>\n\n" + "\n".join(f"{JNOM[b.i]}: <b>{self.ism(b.sardor)}</b>" for b in self.Q))
        X, Z = await self.sora([b.sardor for b in self.Q], "📏 <b>" + ("Sardorlar, o‘yin" if S else "O‘yin") + " davomiyligini tanlang!</b>  ⏳ 25 soniya\n\n" + "\n".join(f"• {self.uzun_nomi(n)}: {self.vaqti(n)}" for n in (self.UZUN if len(self.UZUN) < 6 else self.UZUN[:2] + self.UZUN[3::2])), [re.sub("<[^>]+>", "", self.uzun_nomi(n)) if len(self.UZUN) < 6 else str(n) for n in self.UZUN], 25, 5 if len(self.UZUN) > 5 else len(self.UZUN))
        V = [self.UZUN[v] for v, _ in Z.values()]
        self.n = random.choice(V) if V else self.UZUN[0]
        await self.tahr(X, "📏 " + ("  ".join(f"{self.ism(u)}: {self.uzun_nomi(self.UZUN[v])}" for u, (v, _) in Z.items()) + "\n" if Z else "") + ("🎲 Har xil tanlandi, qur’a hal qildi.\n" if len(set(V)) > 1 else "") + f"Tanlandi: <b>{self.uzun_nomi(self.n)}</b>!")

    # ------------------------------------------------------------ mukofot
    async def taqsim(self, L, sarlavha, golib, izoh, pastki="", rasmli=True):
        """L: [(nomi, [odamlar], tanga, yutdimi, natija matni, [yutuqlar])], birinchisi eng yaxshisi."""
        self.bosqich = "tamom"
        chat = self.C[0] if self.guruh else 0
        botga = sum(u > 0 for u in self.P) < 2
        J, Q = [], []
        for i, (nomi, A, pul, yutdi, matn, Y) in enumerate(L):
            n = 0
            for u in A:
                if u < 0:
                    continue
                n, R = ber(u, self.tur, pul, yutdi, chat, botga)
                if yutdi:
                    if not botga:
                        sandiq(u, R, chat)
                        R.insert(0, R.pop())
                    for y in Y:
                        yutuq(u, y, R)
                Q += [f"{self.ism(u)}: {x}" for x in R]
            J.append(f"{orin(i) if len(L) > 1 else '•'} {nomi}{': ' + matn if matn else ''}" + (f"  +{n} 🪙{' har biriga' if len(A) > 1 else ''}" if n else ""))
        t = f"<b>{sarlavha}</b>\n\n" + "\n".join(J[:12]) + (f"\n\n{pastki}" if pastki else "") + ("\n\n" + "\n".join(Q[:8]) if Q else "")
        kb = KB([T("🔁 Yana o‘ynaymiz", f"g:{self.tur}" if self.guruh else f"m:{self.tur}")], [T("🎮 Boshqa o‘yin", "g:menyu" if self.guruh else "m:menyu")])
        if rasmli:
            from . import rasm
            await self.rasm(await asyncio.to_thread(rasm.golib, golib, OYIN[self.tur].split(" ", 1)[1], izoh), t[:1020], kb)
        else:
            await self.ayt(t, kb)
        if not self.guruh:
            for _, A, _, yutdi, _, _ in L:
                for p in A:
                    if yutdi and p in self.C:
                        await yubor(self.bot, p, "🎉", **{"message_effect_id": SALYUT})

    def odam_nomi(self, b):
        """Rasmga yoziladigan nom."""
        u = b.A[0]
        return f"{JNOM[b.i].split(' ', 1)[1]} jamoa" if b.jamoa and len(b.A) > 1 else (ombor.odam(u) or {}).get("ism") if u > 0 else f"Bot-{-u}"
