"""Guruhda Tosh-Qaychi-Qog'oz turniri: juft-juft bellashuv, oxirida bitta chempion."""
import asyncio
import random

from .asos import KB, T, Oyin, ism, tahrir, yakun
from .juft import DURANG, IZOH, QNOM, QOL, kim_yutdi


class Turnir(Oyin):
    tur, kam, kop = "tqq", 2, 32
    qoida = "Hamma juft-juft bo‘lib bellashadi, yutqazgan chiqib ketadi. Oxirida bitta chempion qoladi! 🏆"

    async def oyna(self):
        P, r, CH = self.P[:], 1, []
        jami = len(P)
        while len(P) > 1:
            random.shuffle(P)
            dam = P.pop() if len(P) % 2 else None
            self.J = [(P[i], P[i + 1]) for i in range(0, len(P), 2)]
            G, urin = [], 0
            nom = "🏆 FINAL" if jami and len(P) == 2 and not dam else f"{r}-bosqich"
            while self.J:
                self.tan, self.r = {}, f"{r}{urin}"
                m = await self.ayt(self.bet(nom, dam), self.kb())
                self.xabar = m and m.message_id
                await self.kut(25)
                L, Q = [], []
                for a, b in self.J:
                    x, y = self.tan.get(a), self.tan.get(b)
                    if x and y:
                        n = kim_yutdi(x, y)
                        if n == 0 and urin < 5:
                            Q.append((a, b))
                            L.append(f"{ism(a, self.chat)} {QOL[x]}{QOL[y]} {ism(b, self.chat)}: {random.choice(DURANG)}")
                            continue
                        n = n or random.choice((1, 2))
                        L.append(f"{ism(a, self.chat)} {QOL[x]}{QOL[y]} {ism(b, self.chat)}: " + (IZOH.get((x + y) if n == 1 else (y + x), "Qur’a tashlandi 🎲")) + f" ➜ <b>{ism((a, b)[n - 1], self.chat)}</b>")
                    elif x or y:
                        n = 1 if x else 2
                        L.append(f"{ism((a, b)[2 - n], self.chat)} uxlab qoldi 😴 ➜ <b>{ism((a, b)[n - 1], self.chat)}</b>")
                    else:
                        L.append(f"{ism(a, self.chat)} va {ism(b, self.chat)} ikkalasi ham uxladi 😴 ➜ chiqib ketishdi")
                        CH += [a, b]
                        continue
                    G.append((a, b)[n - 1])
                    CH.append((a, b)[2 - n])
                await tahrir(self.bot, self.chat, self.xabar, f"✊✌️✋ <b>{nom}</b>\n\n" + "\n".join(L) + ("\n\n🔁 Durang bo‘lganlar qayta o‘ynaydi" if Q else ""))
                self.J, urin = Q, urin + 1
                await asyncio.sleep(2.5)
            P = G + ([dam] if dam else [])
            r += 1
        if not P:
            return await self.ayt("😴 Hamma uxlab qoldi, chempion yo‘q. Uyg‘oningizlar!", KB([T("🔁 Qayta", "g:tqq")]))
        CH = CH[::-1]
        await yakun(self, [(P[0], "", min(8 + 2 * jami, 40), True)] + [(u, "", 6 if i == 0 and jami > 2 else 3, False) for i, u in enumerate(CH)])

    def bet(self, nom, dam):
        return (f"✊✌️✋ <b>{nom}</b>\n\n" + "\n".join(f"{'✅' if a in self.tan else '▫️'} {ism(a, self.chat)}  ⚔️  {ism(b, self.chat)} {'✅' if b in self.tan else '▫️'}" for a, b in self.J)
                + (f"\n\n🎟 {ism(dam, self.chat)} bu safar o‘ynamasdan o‘tdi" if dam else "") + "\n\n⏳ 25 soniya. Tanlovingizni faqat siz bilasiz 🤫")

    def kb(self):
        return KB([T(f"{QOL[x]} {QNOM[x]}", f"o:{self.kod}:{self.r}{x}") for x in QOL])

    async def bosdi(self, c, x):
        u = c.from_user.id
        if x[:-1] != getattr(self, "r", "") or x[-1] not in QOL or not any(u in j for j in self.J):
            return await c.answer("Hozir sizning navbatingiz emas 👀")
        yangi = u not in self.tan
        self.tan[u] = x[-1]
        await c.answer(f"{QOL[x[-1]]} {QNOM[x[-1]]} tanlandi" + ("" if yangi else " (almashtirildi)"))
        if len(self.tan) == 2 * len(self.J):
            self.ev.set()
