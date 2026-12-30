"""Tosh-Qaychi-Qog'oz dvigateli: har raundda tasodifiy juftliklar, 3 ta jon, oxirgi qolgan yutadi. Qoidalar sahifa/tqq.html dagi bilan bir xil."""
from collections import Counter
from random import choice, random, shuffle, uniform

DT = 1 / 60
TANLASH, OCHISH = 6.0, 3.7                                   # soniya
yengadi = lambda a, b: (b - a) % 3 == 1                      # 0 tosh, 1 qaychi, 2 qog'oz: tosh qaychini, qaychi qog'ozni, qog'oz toshni


class T:
    __slots__ = ("i", "bot", "hp", "kuch", "qol", "zarb", "tarix", "wins", "kos", "seq", "seqt", "ix", "iz", "at", "joy")

    def __init__(self, i, bot):
        self.i, self.bot, self.hp, self.kuch, self.qol, self.zarb, self.tarix = i, bot, 3, True, None, False, []
        self.wins = self.kos = self.seq = self.at = self.joy = 0
        self.seqt = self.ix = self.iz = 0.0


class TqqSim:
    jamoa = False

    def __init__(self, botlar, jamoa=False):
        self.P = [T(i, b) for i, b in enumerate(botlar)]
        self.ev, self.vaqt, self.round, self.tamom, self.items = [], 0.0, 0, None, []
        self.faza, self.ft, self.J, self.dam, self.oldingi = "count", 0.0, [], -1, -1

    def tiriklar(self):
        return [p for p in self.P if p.hp > 0]

    def _raund(self):
        self.round += 1
        L = self.tiriklar()
        shuffle(L)
        if len(L) % 2 and L[-1].i == self.oldingi:           # bir odam ketma-ket ikki marta dam olmaydi
            L[0], L[-1] = L[-1], L[0]
        self.dam = self.oldingi = L[-1].i if len(L) % 2 else -1
        self.J = [(L[i], L[i + 1]) for i in range(0, len(L) - 1, 2)]
        for p in self.P:
            p.qol, p.zarb = None, False
            p.at = uniform(.8, 2.6)
        self.faza, self.ft = "play", 0.0
        self.ev.append(["juft", self.round, [[a.i, b.i] for a, b in self.J], self.dam])

    def raqib(self, p):
        return next((b if a is p else a for a, b in self.J if p in (a, b)), None)

    def tanla(self, p, v, zarb=False):
        if self.faza != "play" or p.qol is not None or v not in (0, 1, 2) or not self.raqib(p):
            return
        p.qol, p.zarb = v, bool(zarb and p.kuch)
        self.ev.append(["tanladi", p.i])

    def _oyla(self, p):
        """Bot raqibning odatini kuzatadi, lekin har doim emas."""
        r = self.raqib(p)
        v = (Counter(r.tarix[-6:]).most_common(1)[0][0] - 1) % 3 if r and len(r.tarix) > 1 and random() < .38 else choice((0, 1, 2))
        self.tanla(p, v, p.kuch and random() < (.45 if p.hp == 1 else .12))

    def _och(self):
        R = []
        for a, b in self.J:
            for p in (a, b):
                if p.qol is None:                            # ulgurmagan odamga tasodifiy
                    p.qol = choice((0, 1, 2))
                p.tarix.append(p.qol)
                p.kuch = p.kuch and not p.zarb
            g = a if yengadi(a.qol, b.qol) else b if yengadi(b.qol, a.qol) else None
            z = 0
            if g:
                y = b if g is a else a
                z = 2 if g.zarb else 1
                y.hp = max(y.hp - z, 0)
                g.wins += 1
                if not y.hp:
                    g.kos += 1
                    y.joy = len(self.tiriklar()) + 1
            R.append([a.i, b.i, a.qol, b.qol, g.i if g else -1, z, int(a.zarb), int(b.zarb)])
        self.faza, self.ft = "ochish", 0.0
        self.ev.append(["ochil", R, [p.hp for p in self.P], [int(p.kuch) for p in self.P]])

    def qadam(self):
        self.vaqt += DT
        self.ft += DT
        if self.faza == "count" and self.ft >= 3.2:
            self._raund()
        elif self.faza == "play":
            for p in self.P:
                if p.bot and p.qol is None and self.ft > p.at and self.raqib(p):
                    self._oyla(p)
            if self.ft > TANLASH or self.ft > .5 and all(p.qol is not None for j in self.J for p in j):
                self._och()
        elif self.faza == "ochish" and self.ft > OCHISH:
            L = self.tiriklar()
            if len(L) == 1:
                self.faza, self.tamom = "end", L[0]
                L[0].joy = 1
            else:
                self._raund()

    def ot(self, p, a=None):
        """Bu o'yinda zarba tugmasi yo'q."""

    def tartib(self, p):
        return p.joy or 99

    def surat(self):
        return []

    def boshi(self):
        return {"hp": [p.hp for p in self.P], "kuch": [int(p.kuch) for p in self.P], "J": [[a.i, b.i] for a, b in self.J], "dam": self.dam, "tayyor": [int(p.qol is not None) for p in self.P], "tarix": [p.tarix[-5:] for p in self.P]}
