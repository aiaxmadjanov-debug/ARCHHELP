"""Qo'chqor jangi dvigateli: maydon, yurish, kallalash, qulash, botlar. Qoidalar sahifa/qoch.html dagi bilan bir xil (raqamlarni ikkalasida birga o'zgartiring)."""
from math import atan2, cos, exp, hypot, pi, sin, sqrt
from random import choice, random, uniform

HX, S3, DT = 1.16, sqrt(3), 1 / 60
olcham = lambda n: 4 if n <= 4 else 5 if n <= 6 else 6 if n <= 10 else 7      # o'yinchilar soniga qarab maydon
GALABA = 3                                                   # nechta raund olgan yutadi


def joylar(P, jamoa, R):
    """Boshlang'ich joylar: yakka bo'lsa doira bo'ylab, jamoa bo'lsa ikki qarama-qarshi tomonda."""
    n, t = {}, {}
    for p in P:
        n[p.tm] = n.get(p.tm, 0) + 1
    for k, p in enumerate(P):
        if jamoa:
            j = t[p.tm] = t.get(p.tm, -1) + 1
            m = n[p.tm]
            a = p.tm * pi + (j - (m - 1) / 2) * min(.6, 2.5 / m)
        else:
            a = k / len(P) * pi * 2
        yield p, sin(a) * R, cos(a) * R, a + pi


_ogir = lambda p: (2.5 if p.big > 0 else 1) * (5 if p.qalqon > 0 else 1)      # qalqonli qo'chqorni joyidan siljitib bo'lmaydi


class Q:
    """Bitta qo'chqor."""
    __slots__ = ("i", "bot", "tm", "x", "y", "z", "vx", "vy", "vz", "a", "ix", "iz", "dash", "cd", "slip", "big", "sc", "tush", "olik", "hit", "wins", "kos", "seq", "seqt", "at", "ax", "az", "foe", "ildam", "qalqon")

    def __init__(self, i, bot, tm):
        self.i, self.bot, self.tm, self.wins, self.kos, self.seq, self.seqt = i, bot, tm, 0, 0, 0, 0.0
        self.ix = self.iz = 0.0


class QochSim:
    def __init__(self, botlar, jamoa=False, tm=None):
        """botlar: har o'rin uchun True (bot) yoki False (odam)."""
        self.jamoa = jamoa and len(botlar) > 2
        self.P = [Q(i, b, tm[i] if self.jamoa else i) for i, b in enumerate(botlar)]
        self.kerak = GALABA if self.jamoa or len(botlar) <= 6 else 2      # ko'pchilik yakka o'ynasa, o'yin cho'zilib ketmasin
        self.ev, self.vaqt, self.round, self.tamom = [], 0.0, 0, None
        self.yangi()

    # ------------------------------------------------------------ maydon
    def yangi(self):
        self.round += 1
        n = self.N = self.ring = olcham(len(self.P))
        self.tiles, self.grid = [], {}
        for q in range(-n, n + 1):
            for r in range(max(-n, -q - n), min(n, -q + n) + 1):
                t = [q, r, max(abs(q), abs(r), abs(q + r)), HX * S3 * (q + r / 2), HX * 1.5 * r, 0, 0.0]      # q r halqa x z holat vaqt
                self.grid[q, r] = t
                self.tiles.append(t)
        self.ringT, self.itemT, self.items, self.itemN = 0.0, 4.0, [], 0
        R = HX * S3 * (n - 1)
        for p, p.x, p.z, p.a in joylar(self.P, self.jamoa, R):
            p.y = 0.0
            p.vx = p.vy = p.vz = p.dash = p.cd = p.slip = p.big = p.at = p.ax = p.az = p.ildam = p.qalqon = 0.0
            p.sc, p.tush, p.olik, p.hit, p.foe = 1.28, False, False, None, None
        self.faza, self.ft, self.golib, self.sanoq = "count", 0.0, None, 4
        self.ev.append(["round", self.round, n, [[round(p.x, 2), round(p.z, 2), round(p.a, 2)] for p in self.P]])

    def tile(self, x, z):
        r = z / (HX * 1.5)
        q = x / (HX * S3) - r / 2
        s = -q - r
        a, b, c = round(q), round(r), round(s)
        da, db, dc = abs(a - q), abs(b - r), abs(c - s)
        if da > db and da > dc:
            a = -b - c
        elif db > dc:
            b = -a - c
        t = self.grid.get((a, b))
        return t if t and t[5] < 2 else None

    # ------------------------------------------------------------ boshqaruv
    def kalla(self, p, a=None):
        if self.faza != "play" or p.tush or p.cd > 0:
            return False
        if a is not None:
            p.a = a
        x, z = sin(p.a), cos(p.a)
        p.dash, p.cd = .3, 1.05
        p.vx, p.vz = p.vx * .3 + x * 10, p.vz * .3 + z * 10
        self.ev.append(["butt", p.i])
        return True

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if p.tush:
            return False
        if v == "tez":
            p.ildam = 5.0
        elif v == "zarba":
            p.big = 6.5
        else:
            p.qalqon = 4.0
        return True

    def _zarba(self, p):
        self.ev.append(["shock", p.i])
        for o in self.P:
            if o.tm != p.tm and not o.tush and o.qalqon <= 0:
                dx, dz = o.x - p.x, o.z - p.z
                d = hypot(dx, dz) or 1
                if d < 6.5:
                    f = 11 * (1 - d / 9) / (2.5 if o.big > 0 else 1)
                    o.vx += dx / d * f
                    o.vz += dz / d * f
                    o.slip, o.hit = .7, p

    def _oyla(self, p):
        p.at -= DT
        if p.at <= 0:
            p.at, best, bs = uniform(.16, .38), None, 1e9
            for o in self.P:
                if o.tm != p.tm and not o.tush:
                    d = hypot(o.x - p.x, o.z - p.z) - hypot(o.x, o.z) * .15 + (4 if o.big > 0 else 0) - (1.2 if o is p.foe else 0)
                    if d < bs:
                        bs, best = d, o
            p.foe, tx, tz = best, 0.0, 0.0
            it = next((i for i in self.items if hypot(i[2] - p.x, i[3] - p.z) < 5.5 and self.tile(i[2], i[3])), None)
            if it and random() < .8:
                tx, tz = it[2] - p.x, it[3] - p.z
            elif best:
                tx, tz = best.x + best.vx * .18 - p.x, best.z + best.vz * .18 - p.z
            d = hypot(tx, tz) or 1
            p.ax, p.az = tx / d + uniform(-.22, .22), tz / d + uniform(-.22, .22)
        x, z = p.ax, p.az
        t, h = self.tile(p.x + p.vx * .34 + x * .9, p.z + p.vz * .34 + z * .9), self.tile(p.x, p.z)
        if not t or t[5] == 1 or h and h[5] == 1:
            d = hypot(p.x, p.z) or 1
            x, z = -p.x / d, -p.z / d
        p.ix, p.iz = x, z
        f = p.foe
        if f and p.cd <= 0 and not f.tush:
            dx, dz = f.x - p.x, f.z - p.z
            d = hypot(dx, dz) or 1
            if d < 3.3 and (dx * sin(p.a) + dz * cos(p.a)) / d > .93 and random() < DT * 3.4 and (self.tile(p.x + dx / d * 3.1, p.z + dz / d * 3.1) or random() < .05):
                self.kalla(p)

    # ------------------------------------------------------------ bir qadam (1/60 soniya)
    def qadam(self):
        self.vaqt += DT
        ev = self.ev
        if self.faza == "count":
            self.ft += DT
            if self.ft >= 3.2:
                self.faza, self.ft = "play", 0.0
                ev.append(["play"])
        jonli = self.faza in ("play", "over")
        oyin = self.faza == "play"
        if jonli:
            self.ringT += DT
            if self.ring > 1 and self.ringT > (9 if self.round == 1 and self.ring == self.N else 7):
                L = []
                for i, t in enumerate(self.tiles):
                    if t[2] == self.ring and not t[5]:
                        t[5], t[6] = 1, uniform(1.7, 2.5)
                        L.append([i, round(t[6], 2)])
                self.ring -= 1
                self.ringT = 0.0
                ev.append(["tile", L, self.ring])
            elif self.ring <= 1 and self.ringT > 6:
                L = [i for i, t in enumerate(self.tiles) if not t[5]]
                if len(L) > 1:
                    i = max(L, key=lambda i: (self.tiles[i][2], random()))
                    self.tiles[i][5], self.tiles[i][6] = 1, 1.6
                    ev.append(["tile", [[i, 1.6]], self.ring])
                self.ringT = 3.5
            for t in self.tiles:
                if t[5] == 1:
                    t[6] -= DT
                    if t[6] <= 0:
                        t[5] = 2
            self.itemT -= DT
            if oyin and self.itemT <= 0 and len(self.items) < 2:
                self.itemT = uniform(5, 7.5)
                L = [t for t in self.tiles if not t[5] and t[2] <= self.ring - 1]
                if L:
                    t = choice(L)
                    self.itemN += 1
                    self.items.append([self.itemN, "sabzi" if random() < .58 else "bell", t[3], t[4], .8])
                    ev.append(["item", self.itemN, self.items[-1][1], round(t[3], 2), round(t[4], 2)])
        for it in self.items[:]:
            it[4] -= DT                                      # tushib kelguncha
            if not self.tile(it[2], it[3]):
                self.items.remove(it)
                ev.append(["lost", it[0]])
            elif oyin and it[4] <= 0:
                for p in self.P:
                    if not p.tush and hypot(p.x - it[2], p.z - it[3]) < 1.15 * max(1, p.sc):
                        self.items.remove(it)
                        ev.append(["take", it[0], p.i])
                        if it[1] == "sabzi":
                            p.big = 6.5
                        else:
                            self._zarba(p)
                        break
        for p in self.P:
            if p.olik:
                continue
            if p.tush:
                p.vy -= 24 * DT
                p.y += p.vy * DT
                p.x += p.vx * DT
                p.z += p.vz * DT
                p.olik = p.y < -17
                continue
            if p.bot and oyin:
                self._oyla(p)
            p.cd -= DT
            p.dash -= DT
            p.slip -= DT
            p.big -= DT
            p.ildam -= DT
            p.qalqon -= DT
            p.sc += ((1.95 if p.big > 0 else 1.28) - p.sc) * min(1, DT * 7)
            ix, iz = (p.ix, p.iz) if oyin else (0.0, 0.0)
            d = hypot(ix, iz)
            if d > .12 and p.dash <= 0:
                w = atan2(ix, iz) - p.a
                p.a += atan2(sin(w), cos(w)) * min(1, DT * (4 if p.slip > 0 else 13))
                f = (13 if p.slip > 0 else 27) * min(1, d) * (1.35 if p.ildam > 0 else 1)
                p.vx += ix / d * f * DT
                p.vz += iz / d * f * DT
            k = exp(-DT * (2.3 if p.slip > 0 else 1.9 if p.dash > 0 else 3.9))
            p.vx *= k
            p.vz *= k
            p.x += p.vx * DT
            p.z += p.vz * DT
            if jonli and not self.tile(p.x, p.z):
                e = hypot(p.x, p.z) or 1
                if not self.tile(p.x - p.x / e * .4, p.z - p.z / e * .4):
                    p.tush, p.vy = True, 2.2
                    ev.append(["fall", p.i, round(p.x, 2), round(p.z, 2), round(p.vx, 2), round(p.vz, 2)])
                    if p.hit and p.hit.tm != p.tm:
                        p.hit.kos += 1
                    L = [o for o in self.P if not o.tush]
                    if self.faza == "play" and len({o.tm for o in L}) <= 1:
                        self.golib = L[0] if L else p
                        for o in self.P:
                            o.wins += o.tm == self.golib.tm
                        self.faza, self.ft = "over", 0.0
                        ev.append(["win", self.golib.i, [o.wins for o in self.P]])
        n = len(self.P)
        for i in range(n):
            a = self.P[i]
            if a.tush:
                continue
            for j in range(i + 1, n):
                b = self.P[j]
                if b.tush:
                    continue
                dx, dz = b.x - a.x, b.z - a.z
                d, m = hypot(dx, dz) or .01, .7 * (a.sc + b.sc)
                if d >= m:
                    continue
                nx, nz, ma, mb, o = dx / d, dz / d, _ogir(a), _ogir(b), m - d
                a.x -= nx * o * mb / (ma + mb)
                a.z -= nz * o * mb / (ma + mb)
                b.x += nx * o * ma / (ma + mb)
                b.z += nz * o * ma / (ma + mb)
                v = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz
                if v <= 0:
                    continue
                k, da, db = 1.3 * v / (1 / ma + 1 / mb), a.dash > 0, b.dash > 0
                ka, kb = 1.4 if db else .6 if da else 1, 1.4 if da else .6 if db else 1
                a.vx -= nx * k * ka / ma
                a.vz -= nz * k * ka / ma
                b.vx += nx * k * kb / mb
                b.vz += nz * k * kb / mb
                if da and v > 4:
                    b.slip, b.hit, a.dash = .42, a, 0
                if db and v > 4:
                    a.slip, a.hit, b.dash = .42, b, 0
                if v > 3:
                    ev.append(["hit", a.i, b.i, round(v, 1)])
        if self.faza == "over":
            self.ft += DT
            if self.ft > 3.2:
                if self.golib.wins >= self.kerak:
                    self.faza, self.tamom = "end", self.golib
                else:
                    self.yangi()

    def surat(self):
        """Hamma qo'chqorning hozirgi holati."""
        r = round
        return [[r(p.x, 2), r(p.z, 2), r(p.vx, 2), r(p.vz, 2), r(p.a, 2), r(max(p.dash, 0), 2), r(max(p.cd, 0), 2), r(max(p.slip, 0), 2), r(max(p.big, 0), 1), int(p.tush), r(p.ix, 2), r(p.iz, 2)] for p in self.P]

    ot = kalla

    def boshi(self):
        """Kech kirgan yoki qayta ulangan odam uchun."""
        return {"jamoa": self.jamoa, "tm": [p.tm for p in self.P], "N": self.N, "ring": self.ring, "T": [t[5] for t in self.tiles]}
