"""Ko'cha futboli dvigateli: yugurish, to'pni olib yurish, zarba, podkat, to'p fizikasi, darvoza, botlar. Qoidalar sahifa/futbol.html dagi bilan bir xil (raqamlarni ikkalasida birga o'zgartiring)."""
from math import atan2, copysign, cos, exp, hypot, pi, sin
from random import random, uniform

olcham = lambda n: (6.6, 10.4) if n <= 6 else (8.4, 13.2) if n <= 10 else (10.4, 16.4)
DT, RC, GW, GH, GD = 1 / 60, 2.0, 1.75, 2.4, 1.5      # yarim eni, yarim bo'yi, burchak radiusi, darvoza yarim eni, balandligi, chuqurligi
RP, BR, G = .55, .4, 19.6
JOY = [(0, -5.2), (.55, 3.4), (-.55, 2.6), (.5, -2.6), (-.5, -3), (0, 6), (.75, 0)]      # to'psiz sheriklarning o'rni: (eni, to'pdan oldinda/orqada)
GOL, VAQT, CHEK = 3, 120.0, 240.0                             # nechta golgacha, asosiy vaqt, eng ko'p vaqt
qis = lambda x, a, b: max(a, min(b, x))
burchak = lambda w: atan2(sin(w), cos(w))


class F:
    """Bitta futbolchi. tm 0 tepaga (-z), tm 1 pastga (+z) hujum qiladi."""
    __slots__ = ("i", "bot", "tm", "x", "z", "vx", "vz", "a", "ix", "iz", "cd", "slip", "tep", "pod", "wins", "kos", "seq", "seqt", "at", "ax", "az", "xato", "shosh", "ildam", "qalqon", "zarba")

    def __init__(self, i, bot, tm):
        self.i, self.bot, self.tm, self.wins, self.kos, self.seq, self.seqt, self.ix, self.iz = i, bot, tm, 0, 0, 0, 0.0, 0.0, 0.0
        self.zarba = False


class FutSim:
    jamoa = True

    def __init__(self, botlar, jamoa=True, tm=None):
        self.W, self.L = olcham(len(botlar))
        self.gol = 5 if len(botlar) == 2 else GOL
        self.P = [F(i, b, tm[i] if tm else i % 2) for i, b in enumerate(botlar)]
        self.ev, self.vaqt, self.round, self.tamom, self.items, self.hisob, self.soat, self.oltin = [], 0.0, 0, None, [], [0, 0], 0.0, False
        self.ega, self.ox = None, [None, None]                # to'p kimning oyog'ida; har jamoadan oxirgi kim tegdi va qachon
        self.yangi(0)
        self.ft = 0.0

    def yangi(self, tm):
        """Markazdan boshlash. tm: to'pga yaqinroq turadigan jamoa."""
        self.round += 1
        self.b = [0.0, 2.2, 0.0, 0.0, 0.0, 0.0]              # x y z vx vy vz
        n = [0, 0]
        for p in self.P:
            s, k = 1 if p.tm == 0 else -1, n[p.tm]
            n[p.tm] += 1
            if k == 0:
                x, z = 0, 2.6 if p.tm == tm else 3.6
            else:                                            # qolganlar qator-qator: 2 tadan, so'ng orqaroqda
                q, y = (k - 1) // 3, (k - 1) % 3
                x, z = (-.5, .5, 0)[y] * self.W * (1 + .2 * (q % 2)), self.L * (.5 + .22 * q)
            p.x, p.z, p.a = x * s, min(z, self.L - 1) * s, pi if p.tm == 0 else 0.0
            p.vx = p.vz = p.cd = p.slip = p.tep = p.pod = p.at = p.ax = p.az = p.xato = p.ildam = p.qalqon = 0.0
            p.shosh = uniform(.85, 1)
        self.ega, self.ox = None, [None, None]
        self.faza, self.ft = "count", 1.9
        self.ev.append(["round", self.round, tm, [[round(p.x, 2), round(p.z, 2), round(p.a, 2)] for p in self.P]])

    # ------------------------------------------------------------ zarba
    def ot(self, p, a=None):
        if self.faza != "play" or p.cd > 0:
            return
        if a is not None:
            p.a = a
        b = self.b
        d = hypot(b[0] - p.x, b[2] - p.z)
        if d < 1.75 and b[1] < 1.9:
            p.tep, p.cd = .1, .5
        else:                                                # to'p uzoqda: podkat
            p.pod, p.cd = .42, 1.15
            p.vx += sin(p.a) * 7.5
            p.vz += cos(p.a) * 7.5
        self.ev.append(["act", p.i, int(p.pod > 0)])

    def nishon(self, p):
        """Zarba yo'nalishi: darvozaga qaragan bo'lsa darvozaga, sherigiga qaragan bo'lsa pas."""
        s = -1 if p.tm == 0 else 1
        b = self.b
        gz = s * (self.L + .6)
        eng, best = None, .62
        for gx in (-GW * .62, 0, GW * .62):
            w = abs(burchak(atan2(gx - b[0], gz - b[2]) - p.a))
            if w < best and hypot(gx - b[0], gz - b[2]) < 15:
                best, eng = w, (gx, gz)
        if eng:
            d = hypot(eng[0] - b[0], eng[1] - b[2])
            return atan2(eng[0] - b[0], eng[1] - b[2]), 17.5, 2.2 + min(d, 10) * .16
        best = .5
        for o in self.P:
            if o is not p and o.tm == p.tm:
                d = hypot(o.x - b[0], o.z - b[2])
                w = abs(burchak(atan2(o.x - b[0], o.z - b[2]) - p.a))
                if w < best and 2 < d < 13:
                    t = d / 11
                    best, eng = w, (atan2(o.x + o.vx * t * .7 - b[0], o.z + o.vz * t * .7 - b[2]), 7.5 + d * .55, .6)
        return eng or (p.a, 14.0, 2.4)

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if v == "tez":
            p.ildam = 6.0
        elif v == "zarba":
            if p.zarba:
                return False
            p.zarba = True
        else:
            p.qalqon = 6.0
        return True

    def _tep(self, p):
        b = self.b
        if hypot(b[0] - p.x, b[2] - p.z) > 2 or b[1] > 2:
            return
        a, v, u = self.nishon(p)
        a += p.xato
        if p.zarba and v > 12:                               # to'pni yorib yuboradigan zarba (pasga sarflanmaydi)
            v, u, p.zarba = v * 1.45, u * 1.15, False
        p.xato = 0.0
        b[3], b[4], b[5] = sin(a) * v + p.vx * .25, u, cos(a) * v + p.vz * .25
        self.ega = None
        self.ox[p.tm] = (p, self.vaqt)
        self.ev.append(["kick", p.i, *(round(x, 2) for x in b)])

    # ------------------------------------------------------------ to'p
    def _top(self):
        b = self.b
        b[4] -= G * DT
        b[0] += b[3] * DT
        b[1] += b[4] * DT
        b[2] += b[5] * DT
        if b[1] < BR:
            b[1] = BR
            if b[4] < -1.2:
                if b[4] < -3:
                    self.ev.append(["hop", round(-b[4], 1)])
                b[4] *= -.58
                b[3] *= .92
                b[5] *= .92
            else:
                b[4] = 0.0
        k = exp(-DT * (.62 if b[1] < BR + .05 else .12))
        b[3] *= k
        b[5] *= k
        ichida = abs(b[2]) > self.L                               # darvoza ichida
        if ichida:
            s = copysign(1, b[2])
            if abs(b[0]) > GW - BR:
                b[0] = copysign(GW - BR, b[0])
                b[3] *= -.25
            if abs(b[2]) > self.L + GD - BR:
                b[2] = s * (self.L + GD - BR)
                b[5] *= -.12
                b[3] *= .5
            if b[1] > GH - BR and b[4] > 0:
                b[4] *= -.2
            return
        if abs(b[0]) < GW - BR * .4 and b[1] < GH - BR * .4:         # darvoza og'zi ochiq
            return
        self._bort(b, BR, .72)

    def _bort(self, b, r, e):
        """Maydon chetidagi bort: burchaklari yumaloq."""
        x, z = abs(b[0]), abs(b[2])
        nx = nz = 0.0
        if x > self.W - RC and z > self.L - RC:
            dx, dz = x - (self.W - RC), z - (self.L - RC)
            d = hypot(dx, dz)
            if d <= RC - r:
                return
            nx, nz, k = -dx / d, -dz / d, d - RC + r
        elif x > self.W - r:
            nx, k = -1.0, x - self.W + r
        elif z > self.L - r:
            nz, k = -1.0, z - self.L + r
        else:
            return
        nx, nz = nx * copysign(1, b[0]), nz * copysign(1, b[2])
        b[0] += nx * k
        b[2] += nz * k
        v = b[3] * nx + b[5] * nz
        if v < 0:
            b[3] -= (1 + e) * v * nx
            b[5] -= (1 + e) * v * nz
            if v < -4:
                self.ev.append(["bort", round(-v, 1)])

    def _tegish(self):
        """Futbolchi va to'p: olib yurish, to'sib qolish, podkat."""
        b, self.ega = self.b, None
        yaqin = 1.32
        for p in self.P:
            d = hypot(b[0] - p.x, b[2] - p.z)
            if p.pod > 0 and d < 1.35 and b[1] < 1.2 and not any(o.qalqon > 0 and o.tm != p.tm and hypot(b[0] - o.x, b[2] - o.z) < 1.4 for o in self.P):        # podkat to'pni urib chiqaradi
                b[3], b[4], b[5] = sin(p.a) * 9.5, 1.6, cos(p.a) * 9.5
                self.ox[p.tm], p.pod = (p, self.vaqt), .05
                self.ev.append(["poke", p.i])
                return
            if b[1] < 1.15 and p.tep <= 0 and p.cd < .28 and p.slip <= 0 and d < yaqin:
                yaqin, self.ega = d, p
        for p in self.P:
            dx, dz = b[0] - p.x, b[2] - p.z
            d = hypot(dx, dz) or .01
            m = RP + BR
            if d < m and b[1] < 2.7:                         # tanaga urilib qaytadi
                nx, nz = dx / d, dz / d
                b[0] += nx * (m - d)
                b[2] += nz * (m - d)
                v = (b[3] - p.vx) * nx + (b[5] - p.vz) * nz
                if v < 0:
                    e = 1.15 if b[1] < 1.2 else 1.4
                    b[3] -= e * v * nx
                    b[5] -= e * v * nz
                    if v < -6:
                        self.ev.append(["tana", p.i, round(-v, 1)])
                        p.vx += nx * v * .12
                        p.vz += nz * v * .12
                self.ox[p.tm] = (p, self.vaqt)
        p = self.ega
        if p:                                                # oyoq oldida ushlab yurish
            tx, tz = p.x + sin(p.a) * 1.02, p.z + cos(p.a) * 1.02
            sx, sz = b[3] - p.vx, b[5] - p.vz
            if hypot(sx, sz) < 11:
                b[3] += ((tx - b[0]) * 95 - sx * 13) * DT
                b[5] += ((tz - b[2]) * 95 - sz * 13) * DT
            self.ox[p.tm] = (p, self.vaqt)

    # ------------------------------------------------------------ bot
    def _oyla(self, p):
        b, s = self.b, -1 if p.tm == 0 else 1                # s: hujum tomoni
        p.at -= DT
        men = self.ega is p
        T = [o for o in self.P if o.tm == p.tm]
        bosh = min(T, key=lambda o: hypot(o.x - b[0], o.z - b[2]) + (0 if o.bot else -.6)) is p
        if p.at <= 0:
            p.at = uniform(.1, .24)
            if men:                                          # darvozaga, raqibni aylanib
                gx, gz = qis(p.x * .4, -1.2, 1.2), s * self.L
                x, z = gx - p.x, gz - p.z
                d = hypot(x, z) or 1
                x, z = x / d, z / d
                for o in self.P:
                    if o.tm != p.tm:
                        ox, oz = o.x - p.x, o.z - p.z
                        q = hypot(ox, oz) or 1
                        if q < 3.2 and (ox * x + oz * z) / q > .5:
                            y = 1 if ox * z - oz * x > 0 else -1
                            x, z = x - z * y * .9, z + x * y * .9
            elif self.ega and self.ega.tm != p.tm and bosh and hypot(b[0] - p.x, b[2] - p.z) > 1.7 and (p.z - b[2]) * s < 0:      # himoya: to'p bilan darvoza orasiga turadi
                q = hypot(b[0], -s * self.L - b[2]) or 1
                x, z = b[0] - b[0] / q * 1.2 - p.x, b[2] + (-s * self.L - b[2]) / q * 1.2 - p.z
            elif bosh or self.ega and self.ega.tm != p.tm and len(T) < 3:
                t = min(hypot(b[0] - p.x, b[2] - p.z) / 9, .6)
                x, z = b[0] + b[3] * t - p.x, b[2] + b[5] * t - s * .75 - p.z      # to'pning o'z darvozasi tomonidan
                if (p.z - b[2]) * s > .2:                    # to'pdan o'tib ketgan: aylanib qaytadi
                    x += (1.3 if p.x > b[0] else -1.3)
            else:                                            # sheriklar: biri himoyada, biri ochiq joyda
                j = [o for o in T if not self._bosh(o, T)].index(p)
                jx, jz = JOY[j % len(JOY)]
                x = jx * self.W * (1 if b[0] < 0 else -1) - p.x if jx else b[0] * .4 - p.x
                z = qis(b[2] + s * jz, -self.L + 1.3, self.L - 1.6) - p.z
            d = hypot(x, z)
            p.ax, p.az = (x / d, z / d) if d > .35 else (0.0, 0.0)
        k = p.shosh * (.93 if men else 1)
        p.ix, p.iz = p.ax * k, p.az * k
        if p.cd <= 0:
            d = hypot(b[0] - p.x, b[2] - p.z)
            g = hypot(b[0], s * self.L - b[2])
            if d < 1.6 and b[1] < 1.6 and self.ega in (p, None):
                old = min((hypot(o.x - p.x, o.z - p.z) for o in self.P if o.tm != p.tm), default=9)
                qara = abs(burchak(atan2(-b[0] * .8, s * self.L - b[2]) - p.a)) < .7
                if qara and random() < DT * (3.2 if g < 6.5 else 1.5 if g < 10 else .25) * (1.7 if old < 2 else 1):
                    p.xato = uniform(-.2, .2)
                    self.ot(p)
                elif old < 1.7 and len(T) > 1 and random() < DT * 1.6:      # pas
                    o = max((o for o in T if o is not p), key=lambda o: min(hypot(o.x - q.x, o.z - q.z) for q in self.P if q.tm != p.tm))
                    p.a = atan2(o.x - b[0], o.z - b[2])
                    self.ot(p)
            elif self.ega and self.ega.tm != p.tm and 1.4 < d < 2.6 and random() < DT * .7:
                p.a = atan2(b[0] - p.x, b[2] - p.z)
                self.ot(p)

    def _bosh(self, o, T):
        b = self.b
        return min(T, key=lambda q: hypot(q.x - b[0], q.z - b[2]) + (0 if q.bot else -.6)) is o

    # ------------------------------------------------------------ qadam
    def _yur(self, p):
        oyin = self.faza != "count"
        ix, iz = (p.ix, p.iz) if oyin else (0.0, 0.0)
        d = hypot(ix, iz)
        if d > .12 and p.pod <= 0 and p.tep <= 0:
            p.a += burchak(atan2(ix, iz) - p.a) * min(1, DT * 11)
            f = (9 if p.slip > 0 else 23 if self.ega is p else 25) * min(1, d) * (1.3 if p.ildam > 0 else 1)
            p.vx += ix / d * f * DT
            p.vz += iz / d * f * DT
        k = exp(-DT * (2.6 if p.pod > 0 else 3.9))
        p.vx *= k
        p.vz *= k
        p.x += p.vx * DT
        p.z += p.vz * DT
        q = [p.x, 0, p.z, p.vx, 0, p.vz]
        x, z = abs(p.x), abs(p.z)
        if x > self.W - RC and z > self.L - RC or x > self.W - RP or z > self.L - RP:
            n = len(self.ev)
            self._bort(q, RP, 0)
            del self.ev[n:]
            p.x, p.z, p.vx, p.vz = q[0], q[2], q[3], q[5]

    def _gol(self, tm):
        """tm jamoa gol urdi."""
        self.hisob[tm] += 1
        o = self.ox[tm][0] if self.ox[tm] and self.vaqt - self.ox[tm][1] < 5 else None      # bo'lmasa, avtogol
        if o:
            o.kos += 1
        for p in self.P:
            p.wins = self.hisob[p.tm]
        self.faza, self.ft, self.kim = "over", 0.0, tm
        self.ev.append(["gol", tm, o.i if o else -1, self.hisob[:]])

    def qadam(self):
        self.vaqt += DT
        self.ft += DT
        ev = self.ev
        if self.faza == "count":
            self.b[1] = max(BR, 2.2)
            if self.ft >= 3.2:
                self.faza, self.ft = "play", 0.0
                ev.append(["play"])
        for p in self.P:
            p.cd -= DT
            p.slip -= DT
            p.pod -= DT
            p.ildam -= DT
            p.qalqon -= DT
            if p.bot and self.faza == "play":
                self._oyla(p)
            elif p.bot:
                p.ix = p.iz = 0.0
            if p.tep > 0:
                p.tep -= DT
                if p.tep <= 0 and self.faza == "play":
                    self._tep(p)
            self._yur(p)
        n = len(self.P)
        for i in range(n):
            a = self.P[i]
            for j in range(i + 1, n):
                b = self.P[j]
                dx, dz = b.x - a.x, b.z - a.z
                d = hypot(dx, dz) or .01
                k = 2 * RP - d
                if k > 0:
                    nx, nz = dx / d, dz / d
                    v = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz
                    a.x -= nx * k / 2
                    a.z -= nz * k / 2
                    b.x += nx * k / 2
                    b.z += nz * k / 2
                    if v > 0:
                        a.vx -= nx * v * .6
                        a.vz -= nz * v * .6
                        b.vx += nx * v * .6
                        b.vz += nz * v * .6
                    for p, o in ((a, b), (b, a)):            # podkat raqibni qoqiltiradi
                        if p.pod > 0 and o.tm != p.tm and o.slip <= 0 and o.qalqon <= 0:
                            o.slip = .55
                            ev.append(["qoq", o.i])
        if self.faza != "count":
            if self.faza == "play":
                self._tegish()
            self._top()
        if self.faza == "play":
            self.soat += DT
            z = self.b[2]
            if abs(z) > self.L + BR:
                self._gol(1 if z > 0 else 0)
            elif self.soat >= VAQT and not self.oltin:
                if self.hisob[0] != self.hisob[1]:
                    self._yakun(0 if self.hisob[0] > self.hisob[1] else 1)
                else:
                    self.oltin = True
                    ev.append(["oltin"])
            elif self.soat >= CHEK:                          # oltin gol ham bo'lmasa: to'p kimning maydonida bo'lsa, o'sha yutqazadi
                self._yakun(0 if z < 0 else 1)
        elif self.faza == "over" and self.ft > 2.8:
            if max(self.hisob) >= self.gol or self.oltin:
                self._yakun(self.kim)
            else:
                self.yangi(1 - self.kim)

    def _yakun(self, tm):
        self.faza = "end"
        self.tamom = max((p for p in self.P if p.tm == tm), key=lambda p: (not p.bot, p.kos))

    def tartib(self, p):
        return (p.tm != self.tamom.tm, -p.kos)

    def surat(self):
        r = round
        return [[r(p.x, 2), r(p.z, 2), r(p.vx, 2), r(p.vz, 2), r(p.a, 2), r(max(p.cd, 0), 2), r(max(p.slip, 0), 2), r(max(p.pod, 0), 2), r(p.ix, 2), r(p.iz, 2)] for p in self.P]

    def qoshimcha(self):
        return {"b": [round(x, 2) for x in self.b], "e_": self.ega.i if self.ega else -1, "so": round(self.soat, 1)}

    def boshi(self):
        return {"W": self.W, "L": self.L, "jamoa": True, "tm": [p.tm for p in self.P], "h": self.hisob, "gol": self.gol, "oltin": self.oltin, **self.qoshimcha()}
