"""Ko'cha futboli dvigateli. To'p mustaqil jism: og'irlik, havo qarshiligi, aylanma (Magnus), sakrash, shtanga. Futbolchi to'pni qadamma-qadam tepib olib yuradi,
zarba kuchi bosib turishga bog'liq, chalingan yoki qattiq turtilgan odam yiqiladi. Qoidalar sahifa/futbol.html dagi bilan bir xil (raqamlarni ikkalasida birga o'zgartiring)."""
from math import atan2, copysign, cos, exp, hypot, pi, sin
from random import random, uniform

olcham = lambda n: (9.5, 15.0) if n <= 4 else (12.0, 19.0) if n <= 8 else (14.5, 23.0) if n <= 12 else (17.0, 27.0)
DT, RC, GW, GH, GD = 1 / 60, 3.0, 2.3, 2.7, 1.8      # burchak radiusi, darvoza yarim eni, balandligi, chuqurligi
RP, BR, G, TR = .5, .4, 13.0, .08                             # odam va to'p radiusi, tortishish, shtanga radiusi
JOY = [(0, -7), (.55, 5), (-.55, 4), (.5, -4), (-.5, -4.5), (0, 8), (.75, 0)]      # to'psiz sheriklarning o'rni: (eni, to'pdan oldinda/orqada)
GOL, VAQT, CHEK = 3, 150.0, 270.0                             # nechta golgacha, asosiy vaqt, eng ko'p vaqt
YIQ, YOP = 1.35, .3                                           # yiqilib turish vaqti; zarba to'pga tegishi mumkin bo'lgan oyna
qis = lambda x, a, b: max(a, min(b, x))
burchak = lambda w: atan2(sin(w), cos(w))


class F:
    """Bitta futbolchi. tm 0 tepaga (-z), tm 1 pastga (+z) hujum qiladi."""
    __slots__ = ("i", "bot", "tm", "x", "z", "vx", "vz", "a", "ix", "iz", "cd", "slip", "tep", "kuchi", "pod", "yiq", "yon", "him", "teg", "oxt", "wins", "kos", "seq", "seqt", "at", "ax", "az", "xato", "shosh", "ildam", "qalqon", "zarba")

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
        self.ega, self.ox = None, [None, None]                # to'p kimning nazoratida; har jamoadan oxirgi kim tegdi va qachon
        self.yangi(0)
        self.ft = 0.0

    def yangi(self, tm):
        """Markazdan boshlash. tm: to'pga yaqinroq turadigan jamoa."""
        self.round += 1
        self.b = [0.0, 2.2, 0.0, 0.0, 0.0, 0.0, 0.0]         # x y z vx vy vz aylanma
        n = [0, 0]
        for p in self.P:
            s, k = 1 if p.tm == 0 else -1, n[p.tm]
            n[p.tm] += 1
            if k == 0:
                x, z = 0, 3.0 if p.tm == tm else 4.6
            else:                                            # qolganlar qator-qator
                q, y = (k - 1) // 3, (k - 1) % 3
                x, z = (-.5, .5, 0)[y] * self.W * (1 + .2 * (q % 2)), self.L * (.5 + .22 * q)
            p.x, p.z, p.a = x * s, min(z, self.L - 1) * s, pi if p.tm == 0 else 0.0
            p.vx = p.vz = p.cd = p.slip = p.pod = p.yiq = p.him = p.teg = p.at = p.ax = p.az = p.xato = p.ildam = p.qalqon = p.kuchi = 0.0
            p.tep, p.yon, p.oxt, p.shosh = None, 1, -9.0, uniform(.85, 1)
        self.ega, self.ox = None, [None, None]
        self.faza, self.ft = "count", 1.9
        self.ev.append(["round", self.round, tm, [[round(p.x, 2), round(p.z, 2), round(p.a, 2)] for p in self.P]])

    # ------------------------------------------------------------ tugmalar
    def zarb(self, p, a, v):
        """Tepish tugmasi qo'yib yuborildi. v: 0 dan 1 gacha kuch."""
        if self.faza != "play" or p.cd > 0 or p.yiq > 0 or p.pod > 0:
            return
        p.a, p.tep, p.kuchi, p.cd = a, .1, qis(v, 0, 1), .5
        self.ev.append(["act", p.i, 0])

    def chal(self, p, a):
        """Chalish: oyoqni oldinga cho'zib sirpanadi. To'pga tegsa urib chiqaradi, raqib oyog'iga tegsa yiqitadi."""
        if self.faza != "play" or p.cd > 0 or p.yiq > 0:
            return
        p.a, p.tep, p.pod, p.cd = a, None, .5, 1.3
        t = max(p.vx * sin(a) + p.vz * cos(a), 0)
        p.vx, p.vz = sin(a) * (t * .75 + 5.2), cos(a) * (t * .75 + 5.2)
        self.ev.append(["act", p.i, 1])

    def ot(self, p, a=None):
        """Bitta tugmali boshqaruv: to'p yaqin bo'lsa tepadi, bo'lmasa chaladi."""
        a = p.a if a is None else a
        (self.zarb(p, a, .7) if hypot(self.b[0] - p.x, self.b[2] - p.z) < 1.9 else self.chal(p, a))

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if v == "tez":
            p.ildam = 6.0
        elif v == "zarba":
            if p.zarba:
                return False
            p.zarba = True
        else:
            p.qalqon, p.yiq = 6.0, min(p.yiq, .3)
        return True

    # ------------------------------------------------------------ zarba
    def _moljal(self, p, v):
        """Yo'nalishni ozgina to'g'rilaydi: kuchli zarba darvozaga, sekini sherigiga."""
        s, b, a = -1 if p.tm == 0 else 1, self.b, p.a
        eng, best = a, .38
        if v > .3:
            for gx in (-GW * .66, 0, GW * .66):
                w = burchak(atan2(gx - b[0], s * (self.L + .4) - b[2]) - a)
                if abs(w) < best and hypot(gx - b[0], s * self.L - b[2]) < 20:
                    best, eng = abs(w), a + w * .8
        if eng == a and v < .75:
            for o in self.P:
                if o is not p and o.tm == p.tm:
                    d = hypot(o.x - b[0], o.z - b[2])
                    t = d / (8 + 15 * v)
                    w = burchak(atan2(o.x + o.vx * t - b[0], o.z + o.vz * t - b[2]) - a)
                    if abs(w) < best and d > 2:
                        best, eng = abs(w), a + w * .85
        return eng

    def _tep(self, p):
        """Oyoq to'pga tegdimi: tegsa uchiradi. True - tegdi."""
        b, sa, ca = self.b, sin(p.a), cos(p.a)
        dx, dz = b[0] - p.x, b[2] - p.z
        old, yon = dx * sa + dz * ca, dx * ca - dz * sa      # to'p oldindami va qancha yonda
        if not (-.7 < old < 1.75 and abs(yon) < 1.3 and b[1] < 1.5):
            return False
        v = p.kuchi
        a = self._moljal(p, v) + p.xato + qis(yon, -.5, .5) * .12
        V, u = 8 + 15 * v, .3 + 5.4 * v * v + max(b[1] - .6, 0) * 1.5
        if p.zarba and v > .4:
            V, u, p.zarba = V * 1.35, u * 1.1, False
        p.xato = 0.0
        yonv = p.vx * ca - p.vz * sa                         # yugurish yoni bilan urilsa, to'p aylanib buriladi
        b[3], b[4], b[5] = sin(a) * V + p.vx * .3, u, cos(a) * V + p.vz * .3
        b[6] = qis(-yon * 1.6 - yonv * .22, -1.6, 1.6) * v
        self.ega, p.teg, p.oxt = None, .45, -9.0
        self.ox[p.tm] = (p, self.vaqt)
        self.ev.append(["kick", p.i, *(round(x, 2) for x in b)])
        return True

    # ------------------------------------------------------------ to'p
    def _top(self):
        b = self.b
        v = hypot(b[3], b[5])
        b[4] -= G * DT
        if b[1] > BR + .04:                                  # havoda: qarshilik va aylanma
            k = 1 - .011 * hypot(v, b[4]) * DT
            m = b[6] * .32 * DT
            b[3], b[4], b[5] = b[3] * k + b[5] * m, b[4] * k, b[5] * k - b[3] * m
            b[6] *= 1 - .35 * DT
        elif v > 0:                                          # maysada dumalash
            k = max(0, v - (1.5 + .22 * v) * DT) / v
            m = b[6] * .12 * DT
            b[3], b[5] = b[3] * k + b[5] * m, b[5] * k - b[3] * m
            b[6] *= 1 - 1.6 * DT
        b[0] += b[3] * DT
        b[1] += b[4] * DT
        b[2] += b[5] * DT
        if b[1] < BR:
            b[1] = BR
            if b[4] < -1.3:
                if b[4] < -3:
                    self.ev.append(["hop", round(-b[4], 1)])
                b[4] *= -.6
                b[3] *= .88
                b[5] *= .88
                b[6] *= .6
            else:
                b[4] = 0.0
        s = copysign(1, b[2])
        for px in (-GW - TR, GW + TR):                       # shtangalar
            dx, dz = b[0] - px, b[2] - s * self.L
            d = hypot(dx, dz) or .01
            if d < BR + TR and b[1] < GH + BR:
                self._qayt(dx / d, 0, dz / d, BR + TR - d)
        if abs(b[0]) < GW + TR:                              # to'sin
            dy, dz = b[1] - GH - TR, b[2] - s * self.L
            d = hypot(dy, dz) or .01
            if d < BR + TR:
                self._qayt(0, dy / d, dz / d, BR + TR - d)
        if abs(b[2]) > self.L:                               # darvoza ichida
            if abs(b[0]) > GW - BR:
                b[0] = copysign(GW - BR, b[0])
                b[3] *= -.2
            if abs(b[2]) > self.L + GD - BR:
                b[2] = s * (self.L + GD - BR)
                b[5] *= -.1
                b[3] *= .4
            if b[1] > GH - BR and b[4] > 0:
                b[4] *= -.2
            return
        if abs(b[0]) < GW and b[1] < GH:                     # darvoza og'zi ochiq
            return
        self._bort(b, BR, .62)

    def _qayt(self, nx, ny, nz, k):
        b = self.b
        b[0] += nx * k
        b[1] += ny * k
        b[2] += nz * k
        v = b[3] * nx + b[4] * ny + b[5] * nz
        if v < 0:
            b[3] -= 1.65 * v * nx
            b[4] -= 1.65 * v * ny
            b[5] -= 1.65 * v * nz
            if v < -3:
                self.ev.append(["shtanga", round(-v, 1)])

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
            if v < -4 and len(b) == 7:
                b[6] *= -.4
                self.ev.append(["bort", round(-v, 1)])

    def _tegish(self):
        """Futbolchi va to'p: qadamma-qadam olib yurish, to'xtatish, tanaga urilish."""
        b, T = self.b, self.vaqt
        for p in self.P:                                     # tana: to'p urilib qaytadi, yiqilgan odam ham to'siq
            dx, dz = b[0] - p.x, b[2] - p.z
            d, m = hypot(dx, dz) or .01, RP + BR - .06
            if d < m and b[1] < (.9 if p.yiq > 0 or p.pod > 0 else 2.5):
                nx, nz = dx / d, dz / d
                b[0] += nx * (m - d)
                b[2] += nz * (m - d)
                v = (b[3] - p.vx) * nx + (b[5] - p.vz) * nz
                if v < 0:
                    b[3] -= 1.35 * v * nx
                    b[5] -= 1.35 * v * nz
                    if v < -7:
                        self.ev.append(["tana", p.i, round(-v, 1)])
                        p.vx += nx * v * .16
                        p.vz += nz * v * .16
                        if v < -15 and p.qalqon <= 0:
                            p.slip = .3
                    self.ox[p.tm] = (p, T)
        for d, i in sorted((hypot(b[0] - p.x, b[2] - p.z), p.i) for p in self.P):
            if d > 1.45 or b[1] > .95:
                break
            p = self.P[i]
            if p.teg > 0 or p.yiq > 0 or p.pod > 0 or p.slip > 0 or p.tep is not None or p.cd > .25:
                continue
            q, sa, ca = hypot(p.vx, p.vz), sin(p.a), cos(p.a)      # oyoq to'pni oldinga suradi
            t, f = .24, .78 + .045 * q
            nx, nz = (p.x + p.vx * t + sa * f - b[0]) / t, (p.z + p.vz * t + ca * f - b[2]) / t
            if q < .7 and hypot(nx, nz) < 1.2 and hypot(b[3], b[5]) < 1:
                p.oxt = T
                continue
            dx, dz = nx - p.vx, nz - p.vz
            k = min(1, 6.5 / (hypot(dx, dz) or 1))
            nx, nz = p.vx + dx * k, p.vz + dz * k
            r = hypot(b[3] - p.vx, b[5] - p.vz)
            m = .95 if r < 9 else .7                         # tez kelgan to'p oyoqdan sal sakrab ketadi
            b[3] += (nx - b[3]) * m
            b[5] += (nz - b[5]) * m
            b[4], b[6] = min(b[4] * .3, .5) if r < 9 else 1.6, 0.0
            p.teg, p.oxt = .15, T
            self.ox[p.tm] = (p, T)
            if q > 1.5 or r > 3:
                self.ev.append(["teg", p.i])
            break
        L = [(T - p.oxt, p.i) for p in self.P if T - p.oxt < .5 and p.yiq <= 0 and hypot(b[0] - p.x, b[2] - p.z) < 2.1]
        self.ega = self.P[min(L)[1]] if L and b[1] < 1.3 else None

    # ------------------------------------------------------------ yiqilish
    def _yiqit(self, o, x, z, kim=None):
        """o yiqiladi: (x, z) turtki yo'nalishi."""
        if o.yiq > 0 or o.him > 0 or o.qalqon > 0:
            return False
        o.vx += x
        o.vz += z
        o.yiq, o.pod, o.tep, o.slip = YIQ, 0.0, None, 0.0
        o.yon = 1 if o.vx * sin(o.a) + o.vz * cos(o.a) >= 0 else -1      # yuztuban yoki orqasiga
        self.ev.append(["yiq", o.i, o.yon, round(o.vx, 1), round(o.vz, 1), kim.i if kim else -1])
        return True

    def _sirpan(self, p):
        """Chalish paytida oyoq uchi nimaga tegdi."""
        b, fx, fz = self.b, p.x + sin(p.a) * .85, p.z + cos(p.a) * .85
        if b[1] < .95 and hypot(b[0] - fx, b[2] - fz) < .8 and p.teg <= 0 and not any(o.qalqon > 0 and o.tm != p.tm and hypot(b[0] - o.x, b[2] - o.z) < 1.5 for o in self.P):
            b[3], b[4], b[5], b[6] = sin(p.a) * 7.5 + p.vx * .45, 1.8, cos(p.a) * 7.5 + p.vz * .45, 0.0
            self.ox[p.tm], p.teg = (p, self.vaqt), .5
            self.ev.append(["poke", p.i])
        for o in self.P:
            if o.tm != p.tm and hypot(o.x - fx, o.z - fz) < .85:
                self._yiqit(o, p.vx * .35, p.vz * .35, p)

    # ------------------------------------------------------------ bot
    def _oyla(self, p):
        b, s = self.b, -1 if p.tm == 0 else 1                # s: hujum tomoni
        p.at -= DT
        men = self.ega is p
        T = [o for o in self.P if o.tm == p.tm]
        bosh = self._bosh(p, T)
        if p.at <= 0:
            p.at = uniform(.1, .24)
            if men:                                          # darvozaga, raqibni aylanib
                gx, gz = qis(p.x * .4, -1.4, 1.4), s * self.L
                x, z = gx - p.x, gz - p.z
                d = hypot(x, z) or 1
                x, z = x / d, z / d
                for o in self.P:
                    if o.tm != p.tm and o.yiq <= 0:
                        ox, oz = o.x - p.x, o.z - p.z
                        q = hypot(ox, oz) or 1
                        if q < 4 and (ox * x + oz * z) / q > .4:
                            y = 1 if ox * z - oz * x > 0 else -1
                            x, z = x - z * y * .9, z + x * y * .9
            elif self.ega and self.ega.tm != p.tm and bosh and hypot(b[0] - p.x, b[2] - p.z) > 2 and (p.z - b[2]) * s < 0:      # himoya: to'p bilan darvoza orasiga turadi
                q = hypot(b[0], -s * self.L - b[2]) or 1
                x, z = b[0] - b[0] / q * 1.2 - p.x, b[2] + (-s * self.L - b[2]) / q * 1.2 - p.z
            elif bosh or self.ega and self.ega.tm != p.tm and len(T) < 3:
                t = min(hypot(b[0] - p.x, b[2] - p.z) / 9, .7)
                x, z = b[0] + b[3] * t - p.x, b[2] + b[5] * t - s * .7 - p.z      # to'pning o'z darvozasi tomonidan
                if (p.z - b[2]) * s > .3:                    # to'pdan o'tib ketgan: aylanib qaytadi
                    x += (1.4 if p.x > b[0] else -1.4)
            else:                                            # sheriklar: biri himoyada, boshqalari ochiq joyda
                j = [o for o in T if not self._bosh(o, T)].index(p)
                jx, jz = JOY[j % len(JOY)]
                x = jx * self.W * (1 if b[0] < 0 else -1) - p.x if jx else b[0] * .4 - p.x
                z = qis(b[2] + s * jz, -self.L + 1.6, self.L - 2.4) - p.z
            d = hypot(x, z)
            p.ax, p.az = (x / d, z / d) if d > .4 else (0.0, 0.0)
        k = p.shosh * (.93 if men else 1)
        p.ix, p.iz = p.ax * k, p.az * k
        if p.cd <= 0 and p.yiq <= 0:
            d = hypot(b[0] - p.x, b[2] - p.z)
            g = hypot(b[0], s * self.L - b[2])
            if d < 1.6 and b[1] < 1.3 and self.ega in (p, None):
                old = min((hypot(o.x - p.x, o.z - p.z) for o in self.P if o.tm != p.tm and o.yiq <= 0), default=9)
                qara = abs(burchak(atan2(-b[0] * .8, s * self.L - b[2]) - p.a)) < .6
                if qara and random() < DT * (3.4 if g < 8 else 1.8 if g < 13 else .2) * (1.7 if old < 2.2 else 1):
                    p.xato = uniform(-.17, .17)
                    self.zarb(p, p.a, uniform(.5, .95))
                elif old < 2.2 and len(T) > 1 and random() < DT * 1.8:      # pas
                    o = max((o for o in T if o is not p), key=lambda o: min(hypot(o.x - q.x, o.z - q.z) for q in self.P if q.tm != p.tm) - abs(hypot(o.x - p.x, o.z - p.z) - 8) * .3)
                    q = hypot(o.x - b[0], o.z - b[2])
                    self.zarb(p, atan2(o.x - b[0], o.z - b[2]), qis((q * .62 - 2.5) / 15, .05, .7))
            elif self.ega and self.ega.tm != p.tm and .9 < hypot(self.ega.x - p.x, self.ega.z - p.z) < 2.3 and random() < DT * .42:      # chalish
                o = self.ega
                self.chal(p, atan2(o.x + o.vx * .15 - p.x, o.z + o.vz * .15 - p.z))

    def _bosh(self, o, T):
        """To'pga eng yaqin (yiqilmagan) jamoadosh shumi."""
        b = self.b
        return min(T, key=lambda q: hypot(q.x - b[0], q.z - b[2]) + (0 if q.bot else -.6) + (6 if q.yiq > .4 else 0)) is o

    # ------------------------------------------------------------ qadam
    def _yur(self, p):
        oyin = self.faza != "count"
        ix, iz = (p.ix, p.iz) if oyin else (0.0, 0.0)
        d, v = hypot(ix, iz), hypot(p.vx, p.vz)
        if p.yiq > 0 or p.pod > 0:                           # maysada sirpanadi, boshqarib bo'lmaydi
            k = max(0, v - (9 if p.yiq > 0 else 6.5) * DT) / v if v else 0
            p.vx *= k
            p.vz *= k
        else:
            if d > .12 and p.tep is None:
                p.a += burchak(atan2(ix, iz) - p.a) * min(1, DT * (11 if v < 4 else 8.5))
                f = (9 if p.slip > 0 else 24 if self.ega is p else 26) * min(1, d) * (1.3 if p.ildam > 0 else 1)
                p.vx += ix / d * f * DT
                p.vz += iz / d * f * DT
            k = exp(-DT * 3.9)
            p.vx *= k
            p.vz *= k
        p.x += p.vx * DT
        p.z += p.vz * DT
        x, z = abs(p.x), abs(p.z)
        if x > self.W - RC and z > self.L - RC or x > self.W - RP or z > self.L - RP:
            q = [p.x, 0, p.z, p.vx, 0, p.vz]
            self._bort(q, RP, 0)
            p.x, p.z, p.vx, p.vz = q[0], q[2], q[3], q[5]

    def _toqnash(self):
        """Odamlar to'qnashuvi: og'irlik teng, qattiq turtilgan sekinrog'i yiqiladi."""
        n = len(self.P)
        for i in range(n):
            a = self.P[i]
            for j in range(i + 1, n):
                b = self.P[j]
                dx, dz = b.x - a.x, b.z - a.z
                d = hypot(dx, dz) or .01
                k = 2 * RP - d
                if k <= 0 or a.yiq > 0 and b.yiq > 0:
                    continue
                if a.yiq > 0 or b.yiq > 0:                   # yiqilgan odamning ustidan sakrab o'tadi
                    continue
                nx, nz = dx / d, dz / d
                ma, mb = 5 if a.qalqon > 0 else 1, 5 if b.qalqon > 0 else 1
                a.x -= nx * k * mb / (ma + mb)
                a.z -= nz * k * mb / (ma + mb)
                b.x += nx * k * ma / (ma + mb)
                b.z += nz * k * ma / (ma + mb)
                va, vb = a.vx * nx + a.vz * nz, b.vx * nx + b.vz * nz
                v = va - vb
                if v > 0:
                    q = 1.2 * v / (1 / ma + 1 / mb)
                    a.vx -= nx * q / ma
                    a.vz -= nz * q / ma
                    b.vx += nx * q / mb
                    b.vz += nz * q / mb
                    if a.tm != b.tm and v > 5:
                        self.ev.append(["turt", a.i, b.i, round(v, 1)])
                        if v > 6.2 and abs(va + vb) > 2.4:   # biri tezroq kirib borgan: sekinrog'i yiqiladi
                            o, u, w = (b, a, 1) if va + vb > 0 else (a, b, -1)
                            self._yiqit(o, nx * w * 1.5, nz * w * 1.5, u)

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
            self.b[1] = 2.2
            if self.ft >= 3.2:
                self.faza, self.ft = "play", 0.0
                ev.append(["play"])
        for p in self.P:
            for k in ("cd", "slip", "teg", "ildam", "qalqon", "him"):
                setattr(p, k, getattr(p, k) - DT)
            if p.yiq > 0:
                p.yiq -= DT
                if p.yiq <= 0:
                    p.him = 1.0
            if p.pod > 0:
                p.pod -= DT
                if p.pod <= 0:
                    p.slip = .3                              # o'rnidan turadi
            if p.bot and self.faza == "play":
                self._oyla(p)
            elif p.bot:
                p.ix = p.iz = 0.0
            if p.tep is not None:
                p.tep -= DT
                if p.tep <= 0 and (self.faza == "play" and self._tep(p) or p.tep < -YOP * .6):
                    p.tep = None
            self._yur(p)
            if p.pod > 0 and self.faza == "play":
                self._sirpan(p)
        self._toqnash()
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
        return [[r(p.x, 2), r(p.z, 2), r(p.vx, 2), r(p.vz, 2), r(p.a, 2), r(max(p.cd, 0), 2), r(max(p.slip, 0), 2), r(max(p.pod, 0), 2), r(p.ix, 2), r(p.iz, 2), r(max(p.yiq, 0), 2), p.yon] for p in self.P]

    def qoshimcha(self):
        return {"b": [round(x, 2) for x in self.b], "e_": self.ega.i if self.ega else -1, "so": round(self.soat, 1)}

    def boshi(self):
        return {"W": self.W, "L": self.L, "jamoa": True, "tm": [p.tm for p in self.P], "h": self.hisob, "gol": self.gol, "oltin": self.oltin, **self.qoshimcha()}
