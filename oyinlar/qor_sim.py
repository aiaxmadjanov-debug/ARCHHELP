"""Qor jangi dvigateli: yurish, qorbo'ronning uchishi, devorlar, muzlash va eritish, botlar. Qoidalar sahifa/qor.html dagi bilan bir xil (raqamlarni ikkalasida birga o'zgartiring)."""
from math import atan2, copysign, cos, exp, hypot, pi, sin
from random import choice, random, uniform

from .qoch_sim import joylar

olcham = lambda n: 9.0 if n <= 6 else 11.0 if n <= 10 else 13.5      # o'yinchilar soniga qarab maydon radiusi
DT, TREE, RP, G, VH, BR = 1 / 60, 1.5, .62, 19.6, 16.5, .24
WW, WD, WH = 1.15, .42, .64                                  # devor: yarim eni, yarim qalinligi, bir qator balandligi
GALABA = 3
qis = lambda x, a, b: max(a, min(b, x))
burchak = lambda w: atan2(sin(w), cos(w))


class B:
    """Bitta bola."""
    __slots__ = ("i", "bot", "tm", "x", "z", "vx", "vz", "a", "ix", "iz", "cd", "slip", "hp", "muz", "tez", "mega", "hug", "safe", "wind", "thr", "foe", "err", "sovuq", "wins", "kos", "seq", "seqt", "at", "ax", "az", "afoe", "yon", "ildam", "erit")

    def __init__(self, i, bot, tm):
        self.i, self.bot, self.tm, self.wins, self.kos, self.seq, self.seqt, self.ix, self.iz = i, bot, tm, 0, 0, 0, 0.0, 0.0, 0.0


class QorSim:
    def __init__(self, botlar, jamoa=False, tm=None):
        self.jamoa = jamoa and len(botlar) > 2
        self.P = [B(i, b, tm[i] if self.jamoa else i) for i, b in enumerate(botlar)]
        self.R = olcham(len(botlar))
        self.kerak = GALABA if self.jamoa or len(botlar) <= 6 else 2      # ko'pchilik yakka o'ynasa, o'yin cho'zilib ketmasin
        self.ev, self.vaqt, self.round, self.tamom, self.shid = [], 0.0, 0, None, 0
        self.yangi()

    def yangi(self):
        self.round += 1
        self.zona, self.itemT, self.items, self.itemN, self.S, self.W = self.R, 4.0, [], 0, [], []
        n = round(self.R * 2 / 3)
        for i in range(n):
            a, d = (i + .5) / n * pi * 2, self.R * (.51 if i % 2 else .7)
            self.W.append([i, sin(a) * d, cos(a) * d, cos(a), sin(a), 3])      # raqam x z cos sin qatorlar
        for p, p.x, p.z, p.a in joylar(self.P, self.jamoa, self.R - 1.6):
            p.vx = p.vz = p.cd = p.slip = p.tez = p.hug = p.safe = p.wind = p.thr = p.err = p.sovuq = p.at = p.ax = p.az = p.ildam = 0.0
            p.hp, p.muz, p.mega, p.foe, p.afoe, p.yon, p.erit = 3, False, 0, None, None, 1, 0
        self.faza, self.ft, self.golib = "count", 0.0, None
        self.oxirgi = None
        self.ev.append(["round", self.round, self.R, [[round(p.x, 2), round(p.z, 2), round(p.a, 2)] for p in self.P]])

    # ------------------------------------------------------------ to'siqlar
    @staticmethod
    def yaqin(w, x, z):
        """Devorgacha masofa va itarish yo'nalishi."""
        dx, dz = x - w[1], z - w[2]
        lx, lz = dx * w[3] - dz * w[4], dx * w[4] + dz * w[3]
        ex, ez = lx - qis(lx, -WW, WW), lz - qis(lz, -WD, WD)
        d = hypot(ex, ez)
        if d < 1e-4:
            a, b = WW - abs(lx), WD - abs(lz)
            if a < b:
                ex, ez, d = copysign(1, lx), 0, -a
            else:
                ex, ez, d = 0, copysign(1, lz), -b
        else:
            ex, ez = ex / d, ez / d
        return d, ex * w[3] + ez * w[4], -ex * w[4] + ez * w[3]

    def tosiq(self, x, z, r, h=9):
        return hypot(x, z) < TREE + r or any((h > 8 or w[5] * WH > h) and self.yaqin(w, x, z)[0] < r for w in self.W)

    def korar(self, p, o):
        d = hypot(o.x - p.x, o.z - p.z)
        n = int(d / .5) + 1
        return not any(self.tosiq(p.x + (o.x - p.x) * i / n, p.z + (o.z - p.z) * i / n, .15, 1.6) for i in range(1, n))

    # ------------------------------------------------------------ otish
    def ot(self, p, a=None):
        if self.faza != "play" or p.muz or p.cd > 0:
            return
        if a is not None:
            p.a = a
        p.cd, p.wind, p.foe, best = .36 if p.tez > 0 else .75, .14, None, .62
        for o in self.P:
            if o.tm != p.tm and not o.muz:
                dx, dz = o.x - p.x, o.z - p.z
                d = hypot(dx, dz)
                w = abs(burchak(atan2(dx, dz) - p.a)) + d * .015
                if d <= 13.5 and w < best:
                    best, p.foe = w, o
        self.ev.append(["wind", p.i, p.foe.i if p.foe else -1])

    def _uchir(self, p):
        o, a, D = p.foe if p.foe and not p.foe.muz else None, p.a, 9.0
        if o:
            t = hypot(o.x - p.x, o.z - p.z) / VH
            x, z = o.x + o.vx * t * .8 - p.x, o.z + o.vz * t * .8 - p.z
            a, D = atan2(x, z), qis(hypot(x, z) - .7, .8, 13)
        a += p.err
        t, m, p.err = D / VH, p.mega > 0, 0.0
        p.mega -= m
        p.thr = .3
        self.shid += 1
        b = [self.shid, p, p.x + sin(a) * .55, 2.05, p.z + cos(a) * .55, sin(a) * VH, ((1.55 if o else 0) - 2.05) / t + G * t / 2, cos(a) * VH, m]
        self.S.append(b)
        self.ev.append(["ball", b[0], p.i, *(round(x, 2) for x in b[2:8]), int(m)])

    def _tegdi(self, p, vx, vz, dmg, kim, katta=False):
        if p.safe > 0:
            return
        d = hypot(vx, vz) or 1
        f = 4.4 if katta else 2.1
        p.hp = max(p.hp - dmg, 0)
        p.vx += vx / d * f
        p.vz += vz / d * f
        p.slip = .16
        self.ev.append(["hurt", p.i, p.hp, round(vx / d, 2), round(vz / d, 2), int(katta)])
        if p.hp <= 0:
            p.muz, p.hug, p.wind, p.vx, p.vz, p.at, self.oxirgi = True, 0.0, 0.0, 0.0, 0.0, 0.0, p
            if kim and kim is not p:
                kim.kos += 1
            self.ev.append(["ice", p.i])
            T = {o.tm for o in self.P if not o.muz}
            if self.faza == "play" and len(T) <= 1:
                self.golib = next((o for o in self.P if not o.muz), p)
                for o in self.P:
                    o.wins += o.tm == self.golib.tm
                self.faza, self.ft = "over", 0.0
                self.ev.append(["win", self.golib.i, [o.wins for o in self.P]])

    def _oyla(self, p):
        p.at -= DT
        if p.at <= 0:
            p.at, best, bs = uniform(.2, .5), None, 1e9
            for o in self.P:
                if o.tm != p.tm and not o.muz:
                    d = hypot(o.x - p.x, o.z - p.z) + (0 if self.korar(p, o) else 4) - (1.5 if o is p.afoe else 0)
                    if d < bs:
                        best, bs = o, d
            p.afoe, tx, tz = best, 0.0, 0.0
            it = next((i for i in self.items if hypot(i[2] - p.x, i[3] - p.z) < 7), None)
            fr = next((o for o in self.P if o is not p and o.tm == p.tm and o.muz and hypot(o.x - p.x, o.z - p.z) < 9), None)
            if fr and random() < .75:
                tx, tz = fr.x - p.x, fr.z - p.z
            elif it and random() < .8:
                tx, tz = it[2] - p.x, it[3] - p.z
            elif best:
                dx, dz = best.x - p.x, best.z - p.z
                d = hypot(dx, dz) or 1
                k = qis((d - (7.5 if p.hp == 1 else 5.2)) / 2.5, -1, 1)
                if random() < .22:
                    p.yon = -p.yon
                tx, tz = dx / d * k - dz / d * p.yon * .9, dz / d * k + dx / d * p.yon * .9
            d = hypot(tx, tz) or 1
            p.ax, p.az = tx / d, tz / d
        x, z = p.ax, p.az
        for b in self.S:
            if b[1].tm != p.tm:
                dx, dz = p.x - b[2], p.z - b[4]
                d = hypot(dx, dz) or 1
                if d < 4.5 and (dx * b[5] + dz * b[7]) / (d * VH) > .95 and (p.i * 7 + b[0] * 3) % 10 < 5:
                    s = 1 if dx * b[7] - dz * b[5] > 0 else -1
                    x += b[7] / VH * s * 1.6
                    z -= b[5] / VH * s * 1.6
        if hypot(p.x + x * 1.3, p.z + z * 1.3) > self.zona - .7:
            d = hypot(p.x, p.z) or 1
            x -= p.x / d * 1.4
            z -= p.z / d * 1.4
        d = hypot(x, z) or 1
        if self.tosiq(p.x + x / d * 1.1, p.z + z / d * 1.1, .5):
            x, z = x * .2 - z * p.yon, z * .2 + x * p.yon
        d = hypot(x, z) or 1
        p.ix, p.iz = x / d * .92, z / d * .92
        f = p.afoe
        if f and p.cd <= 0 and not f.muz and random() < DT * 1.1 and hypot(f.x - p.x, f.z - p.z) < 9 and self.korar(p, f):
            p.err = uniform(-.13, .13)
            self.ot(p)
            p.foe = f

    def _lapang(self, p):
        """Qorboboga aylangan bot: jamoadoshiga boradi, bo'lmasa sayr qiladi."""
        p.at -= DT
        if p.at <= 0:
            p.at = uniform(.5, 1.4)
            o = min((o for o in self.P if o is not p and o.tm == p.tm and not o.muz), key=lambda o: hypot(o.x - p.x, o.z - p.z), default=None)
            a = atan2(o.x - p.x, o.z - p.z) if o else uniform(0, 2 * pi) if hypot(p.x, p.z) < self.zona - 1.5 else atan2(-p.x, -p.z)
            p.ix, p.iz = sin(a), cos(a)

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if v == "qalqon":
            if p.muz:                                        # muzni yorib chiqadi
                p.muz, p.hp, p.hug = False, 2, 0.0
                self.ev.append(["thaw", p.i])
            p.safe = 5.0
        elif p.muz:
            return False
        elif v == "tez":
            p.tez = p.ildam = 6.0
        else:
            p.mega = 2
        return True

    def _yur(self, p):
        oyin = self.faza == "play"
        ix, iz = (p.ix, p.iz) if oyin else (0.0, 0.0)
        d, w = hypot(ix, iz), None
        if p.wind > 0 and p.foe:
            w = atan2(p.foe.x - p.x, p.foe.z - p.z)
        elif d > .12 and p.thr <= 0:
            w = atan2(ix, iz)
        if w is not None:
            p.a += burchak(w - p.a) * min(1, DT * (20 if p.wind > 0 else 10))
        if d > .12:
            f = (8 if p.slip > 0 else 21) * min(1, d) * (.6 if p.wind > 0 else 1) * (.5 if p.muz else 1.3 if p.ildam > 0 else 1)
            p.vx += ix / d * f * DT
            p.vz += iz / d * f * DT
        k = exp(-DT * 3.8)
        p.vx *= k
        p.vz *= k
        p.x += p.vx * DT
        p.z += p.vz * DT
        d = hypot(p.x, p.z) or .01
        if d < TREE + RP:
            self._it(p, TREE + RP - d, p.x / d, p.z / d)
        for b in self.W:
            q, nx, nz = self.yaqin(b, p.x, p.z)
            if q < RP:
                self._it(p, RP - q, nx, nz)
        d = hypot(p.x, p.z) or .01
        if d > self.R - .3:
            self._it(p, d - self.R + .3, -p.x / d, -p.z / d)

    @staticmethod
    def _it(p, k, nx, nz):
        p.x += nx * k
        p.z += nz * k
        v = p.vx * nx + p.vz * nz
        if v < 0:
            p.vx -= v * nx
            p.vz -= v * nz

    def _uch(self, b):
        """Qorbo'ron bir qadam uchadi. Tegsa True."""
        b[6] -= G * DT
        b[2] += b[5] * DT
        b[3] += b[6] * DT
        b[4] += b[7] * DT
        x, y, z, r = b[2], b[3], b[4], .5 if b[8] else BR
        for p in self.P:
            if p is not b[1] and p.tm != b[1].tm and 0 < y < 2.95 and hypot(p.x - x, p.z - z) < (.75 if p.muz else .55) + r:
                if not p.muz:
                    self._tegdi(p, b[5], b[7], 2 if b[8] else 1, b[1], b[8])
                return True
        for w in self.W:
            if y - r * .5 < w[5] * WH and self.yaqin(w, x, z)[0] < r * .8:
                w[5] -= 2 if b[8] else 1
                self.ev.append(["wall", w[0], max(w[5], 0)])
                if w[5] <= 0:
                    self.W.remove(w)
                return True
        d = hypot(x, z)
        return y < r * .6 or d < (0 if y > 5 else max(.15, 1.75 * (1 - (y - .35) / 4.9))) + r * .5 or d > self.R + .6 and y < 1.15 or y < -3

    def qadam(self):
        self.vaqt += DT
        ev = self.ev
        if self.faza == "count":
            self.ft += DT
            if self.ft >= 3.2:
                self.faza, self.ft = "play", 0.0
                ev.append(["play"])
        if self.faza == "play":
            self.ft += DT
            if self.ft > 24:
                self.zona = max(3.9, self.R - (self.ft - 24) * .24)
            self.itemT -= DT
            if self.itemT <= 0 and len(self.items) < 2 + len(self.P) // 7:
                self.itemT = uniform(5.5, 8)
                for _ in range(20):
                    a, d = uniform(0, 2 * pi), uniform(2.6, min(self.zona - 1.2, self.R - 1.4))
                    x, z = sin(a) * d, cos(a) * d
                    if not self.tosiq(x, z, .7):
                        self.itemN += 1
                        self.items.append([self.itemN, choice(("choy", "choy", "mega", "mega", "tez")), x, z, .9])
                        ev.append(["item", self.itemN, self.items[-1][1], round(x, 2), round(z, 2)])
                        break
            for it in self.items[:]:
                it[4] -= DT
                p = it[4] <= 0 and next((p for p in self.P if not p.muz and hypot(p.x - it[2], p.z - it[3]) < 1.15), None)
                if p:
                    self.items.remove(it)
                    if it[1] == "choy":
                        p.hp = min(3, p.hp + 1)
                    elif it[1] == "mega":
                        p.mega = 2
                    else:
                        p.tez = 5.0
                    ev.append(["take", it[0], p.i, p.hp])
        for p in self.P:
            p.cd -= DT
            p.thr -= DT
            p.slip -= DT
            p.tez -= DT
            p.ildam -= DT
            p.safe -= DT
            if p.muz:
                if self.faza == "play":
                    y = any(o is not p and o.tm == p.tm and not o.muz and hypot(o.x - p.x, o.z - p.z) < 1.8 for o in self.P)
                    p.hug = p.hug + DT if y else max(0, p.hug - DT * .5)
                    if self.ft > 70 or p.erit > 2:           # bir raundda 3 marta eriydi, oxirida umuman erimaydi: o'yin cho'zilmasin
                        p.hug = 0.0
                    if p.hug > 2 + p.erit:
                        p.erit += 1
                        p.muz, p.hp, p.safe, p.hug = False, 2, 1.2, 0.0
                        ev.append(["thaw", p.i])
                    elif p.bot:
                        self._lapang(p)
                self._yur(p)                                 # qorbobo ham sekin yuradi, faqat qor otolmaydi
                continue
            if p.bot and self.faza == "play":
                self._oyla(p)
            if p.wind > 0:
                p.wind -= DT
                if p.wind <= 0:
                    self._uchir(p)
            self._yur(p)
            d = hypot(p.x, p.z)
            if self.faza == "play" and d > self.zona + .2:
                p.sovuq += DT
                if p.sovuq > 1.6:
                    p.sovuq = 0.0
                    self._tegdi(p, -p.x, -p.z, 1, None)
            else:
                p.sovuq = 0.0
        n = len(self.P)
        for i in range(n):
            a = self.P[i]
            for j in range(i + 1, n):
                b = self.P[j]
                dx, dz = b.x - a.x, b.z - a.z
                d = hypot(dx, dz) or .01
                k = 2 * RP - d
                if k > 0:
                    nx, nz, fa = dx / d, dz / d, (1 if b.muz else .4) / ((1 if a.muz else .4) + (1 if b.muz else .4))
                    v = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz
                    a.x -= nx * k * fa
                    a.z -= nz * k * fa
                    b.x += nx * k * (1 - fa)
                    b.z += nz * k * (1 - fa)
                    if v > 0:
                        a.vx -= nx * v * fa * 1.1
                        a.vz -= nz * v * fa * 1.1
                        b.vx += nx * v * (1 - fa) * 1.1
                        b.vz += nz * v * (1 - fa) * 1.1
        self.S = [b for b in self.S if not self._uch(b)]
        if self.faza == "over":
            self.ft += DT
            if self.ft > 3.4:
                if self.golib.wins >= self.kerak:
                    self.faza, self.tamom = "end", self.golib
                else:
                    self.yangi()

    def surat(self):
        r = round
        return [[r(p.x, 2), r(p.z, 2), r(p.vx, 2), r(p.vz, 2), r(p.a, 2), r(max(p.cd, 0), 2), r(max(p.slip, 0), 2), p.hp, int(p.muz), r(p.hug, 1), r(p.ix, 2), r(p.iz, 2), p.mega, int(p.tez > 0)] for p in self.P]

    def boshi(self):
        """Kech kirgan yoki qayta ulangan odam uchun."""
        return {"R": self.R, "W": [[w[0], w[5]] for w in self.W], "z": round(self.zona, 2), "jamoa": self.jamoa, "tm": [p.tm for p in self.P]}
