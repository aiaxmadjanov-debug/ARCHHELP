"""Otishma dvigateli. Odamning yurishini o'z telefoni hisoblaydi (server tezligi va devorni tekshiradi), otish, zarar, granata, portlash va botlarni server hal qiladi.
O'q o'tgan vaqtdagi joyga qarab tekshiriladi: internet sekin bo'lsa ham, nishonga olib otgan odam tegizadi."""
import hashlib
import json
from collections import deque
from math import atan2, cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
from random import choice, gauss, random, shuffle, uniform

from .jang_xarita import BOCHKA, QUTI, TUGILISH, X, Z

DT = 1 / 30
KOZ, PAST, BOY, R, QADAM = 1.6, 1.08, 1.8, .34, .5           # ko'z balandligi (tik va cho'kka), bo'y, yelka, chiqsa bo'ladigan zina
VAQT, CHEK, TIRIL = 240.0, 300.0, 4.0
# nomi: zarar, oraliq (s), o'qdon, o'qlash (s), yoyilish, uzoqlik (m), sochma, tezlik
QUROL = {"topponcha": (24, .2, 12, 1.2, .012, 24, 1, 1.06), "avtomat": (21, .11, 30, 2.1, .016, 40, 1, 1), "drobovik": (13, .85, 6, 2.6, .055, 12, 8, .98), "tezkor": (16, .072, 32, 1.8, .022, 20, 1, 1.1),
         "burgut": (27, .125, 30, 2.2, .008, 60, 1, .97), "snayper": (92, 1.25, 5, 2.8, .002, 999, 1, .93), "pulemyot": (22, .085, 80, 4.0, .02, 45, 1, .86)}
NOMER = list(QUROL)
burchak = lambda w: atan2(sin(w), cos(w))
qis = lambda x, a, b: max(a, min(b, x))


def nur(ox, oy, oz, dx, dy, dz, mx):
    """Nur devorga tegadigan masofa va o'q (0 x, 1 y, 2 z). Tegmasa mx, -1."""
    ix, iy, iz = 1 / (dx or 1e-9), 1 / (dy or 1e-9), 1 / (dz or 1e-9)
    eng, oq = mx, -1
    if dy < 0 and oy * -iy < eng:                            # yer
        eng, oq = -oy * iy, 1
    for x0, y0, z0, x1, y1, z1, _ in QUTI:
        a, b = (x0 - ox) * ix, (x1 - ox) * ix
        if a > b:
            a, b = b, a
        if a > eng or b < 0:
            continue
        c, d = (z0 - oz) * iz, (z1 - oz) * iz
        if c > d:
            c, d = d, c
        o = 0
        if c > a:
            a, o = c, 2
        if d < b:
            b = d
        if a > b or a > eng or b < 0:
            continue
        c, d = (y0 - oy) * iy, (y1 - oy) * iy
        if c > d:
            c, d = d, c
        if c > a:
            a, o = c, 1
        if d < b:
            b = d
        if a <= b and 0 < a < eng:
            eng, oq = a, o
    return eng, oq


def bosh_joy(x, z, r=R, y=0.0):
    """Shu nuqtada odam sig'adimi."""
    return abs(x) < X - .3 - r and abs(z) < Z - .3 - r and not any(x0 - r < x < x1 + r and z0 - r < z < z1 + r and y1 > y + QADAM and y0 < y + BOY for x0, y0, z0, x1, y1, z1, _ in QUTI)


# ================================================================ BOTLAR YO'LI: 1.5 m katakchalar
K = 1.5
_n = lambda v: round(v / K)


def _hisobla():
    """Yurish mumkin bo'lgan kataklar va ularning qo'shnilari (faqat xarita o'zgarganda, serverga yuklashdan oldin)."""
    A_ = {(i, j) for i in range(-_n(X), _n(X) + 1) for j in range(-_n(Z), _n(Z) + 1) if bosh_joy(i * K, j * K) and all(abs(i * K - x) > .8 or abs(j * K - z) > .8 for x, z in BOCHKA)}
    otadi = lambda a, b: all(bosh_joy((a[0] + (b[0] - a[0]) * t) * K, (a[1] + (b[1] - a[1]) * t) * K) for t in (.33, .67))
    Q = {a: [b for b in ((a[0] + i, a[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j) if b in A_ and otadi(a, b)] for a in A_}
    N = [min(A_, key=lambda a: abs(a[0]) + abs(a[1] - 20))]
    S = set(N)
    for a in N:
        for b in Q[a]:
            if b not in S:
                S.add(b)
                N.append(b)
    return {a: Q[a] for a in sorted(S)}


_belgi = hashlib.md5(repr((QUTI, BOCHKA)).encode()).hexdigest()
_f = Path(__file__).with_name("jang_yol.json")
_d = json.loads(_f.read_text()) if _f.exists() else {}
if _d.get("belgi") == _belgi:
    _L = [tuple(a) for a in _d["K"]]
    QOSHNI = {a: [_L[i] for i in q] for a, q in zip(_L, _d["Q"])}
else:
    QOSHNI = _hisobla()
    _L = list(QOSHNI)
    _i = {a: i for i, a in enumerate(_L)}
    try:
        _f.write_text(json.dumps({"belgi": _belgi, "K": _L, "Q": [[_i[b] for b in q] for q in QOSHNI.values()]}, separators=(",", ":")))
    except OSError:
        pass
KATAK = set(QOSHNI)
QATOR = sorted(KATAK)


def yaqin_katak(x, z):
    a = (_n(x), _n(z))
    return a if a in KATAK else min(KATAK, key=lambda b: (b[0] * K - x) ** 2 + (b[1] * K - z) ** 2)


def yol(a, b):
    """Kengligi bo'yicha qidiruv: a dan b gacha kataklar."""
    if a == b:
        return [b]
    kel, N = {b: None}, deque([b])
    while N:
        c = N.popleft()
        for d in QOSHNI[c]:
            if d not in kel:
                kel[d] = c
                if d == a:
                    L = []
                    while c:
                        L.append(c)
                        c = kel[c]
                    return L
                N.append(d)
    return []


class A:
    """Bitta askar."""
    __slots__ = ("i", "bot", "tm", "x", "y", "z", "a", "p", "hp", "bron", "asl", "q", "tanlov", "ox", "ox2", "dam", "cd", "olik", "past", "tarix", "kos", "wins", "bosh", "ol", "ketma", "bonus", "granata", "him", "kuchli", "ildam", "zv", "seq", "seqt", "ix", "iz",
                 "yol", "at", "nish", "kor", "xa", "xp", "yon", "vt", "vx", "vz", "otv", "qidir")

    def __init__(self, i, bot, tm):
        self.i, self.bot, self.tm, self.tarix = i, bot, tm, deque(maxlen=16)
        self.kos = self.wins = self.bosh = self.ol = self.ketma = self.bonus = self.seq = 0
        self.seqt = self.ix = self.iz = 0.0
        self.tanlov = choice(("avtomat", "avtomat", "tezkor", "drobovik", "burgut")) if bot else "avtomat"


class JangSim:
    jamoa = True

    def __init__(self, botlar, jamoa=True, tm=None):
        self.P = [A(i, b, tm[i] if tm else i % 2) for i, b in enumerate(botlar)]
        n = len(botlar)
        self.gol = 10 if n <= 2 else 20 if n <= 6 else 30 if n <= 10 else 40
        self.ev, self.vaqt, self.round, self.tamom, self.items, self.hisob, self.soat, self.oltin = [], 0.0, 1, None, [], [0, 0], 0.0, False
        self.faza, self.ft, self.juft, self.G, self.gid, self.son = "count", 0.0, 0, [], 0, 0
        self.B = [[x, z, 0.0] for x, z in BOCHKA]            # uchinchisi: qayta paydo bo'lishiga qolgan vaqt
        L = [TUGILISH[:], TUGILISH[:]]
        shuffle(L[0]), shuffle(L[1])
        for p in self.P:
            self._tugil(p, L[p.tm].pop() if L[p.tm] else None)
        self.ev.clear()

    # ------------------------------------------------------------ tug'ilish
    def _tugil(self, p, j=None):
        s = 1 if p.tm else -1
        if not j:
            D = [(o.x, o.z) for o in self.P if o is not p and hasattr(o, "olik") and o.olik <= 0]
            j = max(TUGILISH, key=lambda j: min((hypot(j[0] * s - x, j[1] * s - z) for x, z in D), default=9) + random())
        p.x, p.y, p.z, p.a, p.p = j[0] * s, 0.0, j[1] * s, pi if p.tm else 0.0, 0.0
        p.hp, p.bron, p.q, p.asl = 100.0, 0.0, p.tanlov, True
        p.ox, p.ox2 = QUROL[p.q][2], QUROL["topponcha"][2]
        p.dam = p.cd = p.olik = p.kuchli = p.ildam = p.zv = p.at = p.vx = p.vz = p.xa = p.xp = 0.0
        p.past, p.granata, p.him, p.ketma, p.yol, p.nish, p.kor, p.yon, p.vt, p.otv, p.qidir = False, 1, 2.5, 0, [], None, -9.0, 1, 0.0, 0.0, None
        p.tarix.clear()
        self.ev.append(["tug", p.i, round(p.x, 2), round(p.z, 2), round(p.a, 2), NOMER.index(p.q)])

    # ------------------------------------------------------------ sahifadan kelgan xabarlar
    def xabar(self, p, d):
        t = d.get("t")
        if t not in ("i", "b", "r", "w", "g"):
            return False
        if p.olik > 0 and t != "w" or self.faza == "count" and t != "i" and t != "w":
            return True
        if t == "i":
            x, y, z = float(d["x"]), float(d["y"]), float(d["z"])
            u, v = hypot(x - p.x, z - p.z), self.vaqt - p.zv
            if not (abs(x) < X and abs(z) < Z and -.1 < y < 9) or u > 9.5 * v + 1.6 or self.faza == "count" and u > .5:
                p.zv = self.vaqt
                self.ev.append(["joy", p.i, round(p.x, 2), round(p.y, 2), round(p.z, 2)])
                return True
            p.x, p.y, p.z, p.a, p.p, p.past = x, y, z, float(d["a"]) % (2 * pi), qis(float(d["p"]), -1.5, 1.5), bool(d.get("h"))
            p.zv += v * min(1, u / (9.5 * v + .01) + .2) if v < .5 else v - .3
        elif t == "b":
            p.a, p.p = float(d["a"]) % (2 * pi), qis(float(d["p"]), -1.5, 1.5)
            self.otish(p, p.a, p.p, qis(float(d.get("rt", self.vaqt)), self.vaqt - .45, self.vaqt))
        elif t == "r":
            self.oqla(p)
        elif t == "w":                                       # 1: asosiy, 2: to'pponcha
            p.asl, p.dam, p.cd = int(d["v"]) != 2, 0.0, max(p.cd, .3)
        elif t == "g":
            self.granata(p, float(d["a"]), qis(float(d["p"]), -1.4, 1.4))
        return True

    def qurol(self, p, v):
        """Qurol almashtirish: yangi tug'ilgan yoki o'lgan paytda darrov, bo'lmasa keyingi safar."""
        if v not in QUROL:
            return
        p.tanlov = v
        if p.him > 0 and p.olik <= 0 or self.faza == "count":
            p.q, p.ox, p.dam, p.cd, p.asl = v, QUROL[v][2], 0.0, .4, True
            self.ev.append(["qurol", p.i, NOMER.index(v)])

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if p.olik > 0:
            return False
        if v == "tez":
            p.ildam = 8.0
        elif v == "zarba":
            p.kuchli = 8.0
        else:
            p.bron = 60.0
        return True

    # ------------------------------------------------------------ otish
    def oqla(self, p):
        w = QUROL[p.q if p.asl else "topponcha"]
        if p.dam <= 0 and (p.ox if p.asl else p.ox2) < w[2]:
            p.dam = w[3]
            self.ev.append(["oqla", p.i])

    def otish(self, p, a, t, rt):
        k = p.q if p.asl else "topponcha"
        w = QUROL[k]
        if self.faza != "play" or p.dam > 0 or p.cd > .035 or (p.ox if p.asl else p.ox2) <= 0:
            return
        p.cd = max(p.cd, -.05) + w[1]
        p.him = 0.0
        if p.asl:
            p.ox -= 1
        else:
            p.ox2 -= 1
        ox, oy, oz = p.x, p.y + (PAST if p.past else KOZ), p.z
        zarar, uch = {}, None
        for n in range(w[6]):
            b, c = (a + gauss(0, w[4]), t + gauss(0, w[4])) if w[6] > 1 else (a, t)
            dx, dy, dz = sin(b) * cos(c), sin(c), cos(b) * cos(c)
            m, oq = nur(ox, oy, oz, dx, dy, dz, 90)
            nishon, boshi, bo = None, False, None
            for j, (bx, bz, bt) in enumerate(self.B):        # bochka
                if bt <= 0:
                    u = (bx - ox) * dx + (bz - oz) * dz
                    g = dx * dx + dz * dz or 1e-9
                    if 0 < u / g < m and hypot(ox + dx * u / g - bx, oz + dz * u / g - bz) < .36 and 0 < oy + dy * u / g < 1.05:
                        m, bo = u / g, j
            for o in self.P:
                if o.tm == p.tm or o.olik > 0:
                    continue
                x, y, z, past = self._oldin(o, rt)
                h = self._tegdi(ox, oy, oz, dx, dy, dz, x, y, z, 1.22 if past else 1.7, m)
                if h:
                    m, boshi, nishon, bo = h[0], h[1], o, None
            if nishon:
                f = 1 if m < w[5] else max(.45, 1 - (m - w[5]) / 60)
                s = zarar.setdefault(nishon.i, [0, False])
                s[0] += w[0] * f * (2.4 if boshi else 1)
                s[1] = s[1] or boshi
            elif bo is not None:
                self._bochka(bo, p)
            if n == 0:
                uch = [round(ox + dx * m, 2), round(oy + dy * m, 2), round(oz + dz * m, 2), 1 if nishon else 0 if oq >= 0 or bo is not None else 2, max(oq, 0)]
        self.ev.append(["ot", p.i, NOMER.index(k), *uch])
        for i, (z, b) in zarar.items():
            self._zarar(self.P[i], z * (1.6 if p.kuchli > 0 else 1) * (.62 if p.bot else 1), p, NOMER.index(k), b, sin(a), cos(a))
        if (p.ox if p.asl else p.ox2) <= 0:
            self.oqla(p)

    def _oldin(self, o, rt):
        """o ning rt vaqtdagi joyi."""
        T = o.tarix
        if not T or rt >= T[-1][0]:
            return o.x, o.y, o.z, o.past
        for i in range(len(T) - 1, 0, -1):
            a, b = T[i - 1], T[i]
            if a[0] <= rt:
                k = (rt - a[0]) / (b[0] - a[0] or 1)
                return a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k, b[4]
        return T[0][1], T[0][2], T[0][3], T[0][4]

    @staticmethod
    def _tegdi(ox, oy, oz, dx, dy, dz, x, y, z, h, mx):
        """Nur odamga tegdimi: (masofa, boshiga). Bosh: shar, tana: tik silindr."""
        g = dx * dx + dz * dz or 1e-9
        u = ((x - ox) * dx + (z - oz) * dz) / g
        if u < 0 or hypot(ox + dx * u - x, oz + dz * u - z) > .55:
            return None
        cx, cy, cz = x - ox, y + h - .1 - oy, z - oz         # bosh markazi
        s = cx * dx + cy * dy + cz * dz
        d2 = cx * cx + cy * cy + cz * cz - s * s
        if 0 < s < mx and d2 < .0484:
            return s - sqrt(.0484 - d2), True
        e = hypot(ox + dx * u - x, oz + dz * u - z)
        if e < .36:
            k = u - sqrt(max(.13 - e * e, 0) / g)
            yy = oy + dy * u
            if k < mx and y - .02 < yy < y + h - .26:
                return max(k, .01), False
        return None

    def _zarar(self, o, z, kim, w, boshi, dx, dz):
        if o.olik > 0 or o.him > 0:
            return
        if o.bron > 0:
            b = min(o.bron, z * .6)
            o.bron -= b
            z -= b
        o.hp -= z
        o.vt = self.vaqt
        self.ev.append(["teg", o.i, kim.i if kim else -1, max(0, round(o.hp)), int(boshi), round(z)])
        if o.bot and kim and not o.nish:
            o.xa, o.kor, o.at = atan2(kim.x - o.x, kim.z - o.z), self.vaqt, 0.0
        if o.hp > 0:
            return
        o.olik, o.hp, o.ol, o.dam = TIRIL, 0, o.ol + 1, 0.0
        n = 0
        if kim and kim.tm != o.tm:
            kim.kos += 1
            kim.ketma += 1
            n = 2 + (3 if boshi else 0) + (3 if kim.ketma >= 3 else 0)
            kim.bosh += boshi
            kim.bonus += n
            self.hisob[kim.tm] += 1
        else:                                                # o'zini portlatdi
            self.hisob[1 - o.tm] += 1
        for p in self.P:
            p.wins = self.hisob[p.tm]
        self.ev.append(["oldi", o.i, kim.i if kim else o.i, w, int(boshi), round(dx, 2), round(dz, 2), self.hisob[:], kim.ketma if kim else 0, n])
        if max(self.hisob) >= self.gol or self.oltin:
            self._yakun(int(self.hisob[1] > self.hisob[0]))

    # ------------------------------------------------------------ granata va portlash
    def granata(self, p, a, t):
        if self.faza != "play" or p.granata <= 0 or p.olik > 0:
            return
        p.granata -= 1
        p.him = 0.0
        self.gid += 1
        t += .16
        v = [p.x + sin(a) * .4, p.y + (PAST if p.past else KOZ), p.z + cos(a) * .4, sin(a) * cos(t) * 15, sin(t) * 15 + 1, cos(a) * cos(t) * 15]
        self.G.append([self.gid, p, 2.3, *v])
        self.ev.append(["gr", self.gid, p.i, *(round(x, 2) for x in v)])

    def _granatalar(self):
        for g in self.G[:]:
            g[2] -= DT
            if g[2] <= 0:
                self.G.remove(g)
                self.ev.append(["grp", g[0]])
                self._portla(g[3], g[4], g[5], g[1], 6.5, 125, 90)
                continue
            g[7] -= 13 * DT
            u = sqrt(g[6] ** 2 + g[7] ** 2 + g[8] ** 2) or 1e-6
            m, oq = nur(g[3], g[4], g[5], g[6] / u, g[7] / u, g[8] / u, u * DT + .1)
            if oq >= 0:                                      # sakraydi
                g[6 + oq] *= -.42
                for k in (6, 7, 8):
                    if k != 6 + oq:
                        g[k] *= .72
            else:
                g[3] += g[6] * DT
                g[4] += g[7] * DT
                g[5] += g[8] * DT
            g[4] = max(g[4], .1)

    def _portla(self, x, y, z, kim, r, zarar, w):
        self.ev.append(["port", round(x, 2), round(y, 2), round(z, 2), r])
        for o in self.P:
            if o.olik > 0 or kim and o.tm == kim.tm and o is not kim:
                continue
            dx, dy, dz = o.x - x, o.y + 1 - y, o.z - z
            d = sqrt(dx * dx + dy * dy + dz * dz) or .01
            if d < r and nur(x, y + .15, z, dx / d, dy / d, dz / d, d)[1] < 0:
                self._zarar(o, zarar * (1 - d / r) ** .8, kim, w, False, dx / d, dz / d)
        for j, b in enumerate(self.B):
            if b[2] <= 0 and hypot(b[0] - x, b[1] - z) < r * .6:
                self._bochka(j, kim)

    def _bochka(self, j, kim):
        b = self.B[j]
        if b[2] > 0:
            return
        b[2] = 25.0
        self.ev.append(["boch", j, 0])
        self._portla(b[0], .6, b[1], kim, 5.2, 115, 91)

    # ------------------------------------------------------------ bot
    def _koradi(self, p, o):
        dx, dy, dz = o.x - p.x, o.y + (.8 if o.past else 1.25) - p.y - KOZ, o.z - p.z
        d = sqrt(dx * dx + dy * dy + dz * dz) or .01
        return nur(p.x, p.y + KOZ, p.z, dx / d, dy / d, dz / d, d)[1] < 0

    def _oyla(self, p):
        w = QUROL[p.q]
        p.at -= DT
        if p.at <= 0:
            p.at = uniform(.18, .32)
            L = sorted((hypot(o.x - p.x, o.z - p.z) + (0 if o is p.nish else 5), o.i) for o in self.P if o.tm != p.tm and o.olik <= 0 and o.him <= 0)
            eski, p.nish = p.nish, None
            for d, i in L[:3]:
                o = self.P[i]
                if d < 48 and (o is eski or d < 9 or abs(burchak(atan2(o.x - p.x, o.z - p.z) - p.a)) < 1.05 or self.vaqt - p.vt < .6) and self._koradi(p, o):
                    p.nish = o
                    if o is not eski:                        # endi ko'rdi: javob vaqti va dastlabki xato
                        p.otv = uniform(.38, .75)
                        p.xa, p.xp = gauss(0, .075), gauss(0, .05)
                    p.kor = self.vaqt
                    break
            if random() < .3:
                p.yon = -p.yon
        o = p.nish
        if o and o.olik <= 0:
            d = hypot(o.x - p.x, o.z - p.z) or .01
            p.otv -= DT
            k = exp(-DT * 1.5)
            p.xa, p.xp = p.xa * k + gauss(0, .0045), p.xp * k + gauss(0, .0035)
            wa, wp = atan2(o.x - p.x, o.z - p.z) + p.xa, atan2(o.y + 1.2 - p.y - KOZ, d) + p.xp
            f = burchak(wa - p.a)
            p.a += qis(f, -5 * DT, 5 * DT)
            p.p += qis(wp - p.p, -3 * DT, 3 * DT)
            if p.otv <= 0 and abs(f) < .07 and p.cd <= 0 and p.dam <= 0:
                self.otish(p, p.a + gauss(0, w[4] * 1.3), p.p + gauss(0, w[4]), self.vaqt)
                if w[1] < .3 and random() < .16:             # navbat-navbat otadi
                    p.otv = uniform(.25, .6)
            uz = 7 if p.q == "drobovik" else 15
            ux, uz_ = (o.x - p.x) / d, (o.z - p.z) / d
            y = qis((d - uz) / 6, -.6, .8)
            self._sil(p, ux * y - uz_ * p.yon, uz_ * y + ux * p.yon, 2.6)
            p.yol = []
            return
        if p.ox < w[2] * .35 and p.dam <= 0:
            self.oqla(p)
        p.p *= .9
        if not p.yol:
            D = [o for o in self.P if o.tm != p.tm and o.olik <= 0]
            if D and random() < .65:
                o = choice(D)
                n = yaqin_katak(o.x + uniform(-6, 6), o.z + uniform(-6, 6))
            else:
                n = choice(QATOR)
            p.yol = yol(yaqin_katak(p.x, p.z), n)[:26]
        if p.yol:
            c = p.yol[0]
            dx, dz = c[0] * K - p.x, c[1] * K - p.z
            d = hypot(dx, dz)
            if d < .35:
                p.yol.pop(0)
            else:
                v = 4.6 * (1.3 if p.ildam > 0 else 1) * QUROL[p.q][7]
                p.vx += (dx / d * v - p.vx) * min(1, DT * 9)
                p.vz += (dz / d * v - p.vz) * min(1, DT * 9)
                p.x += p.vx * DT
                p.z += p.vz * DT
                if self.vaqt - p.kor > .9 or self.vaqt - p.vt > 2:
                    p.a += qis(burchak(atan2(dx, dz) - p.a), -6 * DT, 6 * DT)
                else:
                    p.a += qis(burchak(p.xa - p.a), -6 * DT, 6 * DT) if abs(p.xa) > .3 else 0

    def _sil(self, p, x, z, v):
        d = hypot(x, z) or 1
        p.vx += (x / d * v - p.vx) * min(1, DT * 8)
        p.vz += (z / d * v - p.vz) * min(1, DT * 8)
        a, b = p.x + p.vx * DT, p.z + p.vz * DT
        if bosh_joy(a, b):
            p.x, p.z = a, b
        else:
            p.vx = p.vz = 0.0
            p.yon = -p.yon

    # ------------------------------------------------------------ qadam
    def qadam(self):
        self.juft ^= 1                                       # xona 60 Hz da chaqiradi, bu o'yinga 30 Hz yetadi
        if self.juft:
            return
        self.vaqt += DT
        self.ft += DT
        if self.faza == "count":
            if self.ft >= 4:
                self.faza, self.ft = "play", 0.0
                for p in self.P:
                    p.him = 2.5
                self.ev.append(["play"])
        elif self.faza == "play":
            self.soat += DT
        for p in self.P:
            if p.olik > 0:
                p.olik -= DT
                if p.olik <= 0 and self.faza == "play":
                    self._tugil(p)
                    p.tarix.append((self.vaqt, p.x, p.y, p.z, p.past))
                continue
            for k in ("cd", "him", "kuchli", "ildam"):
                setattr(p, k, getattr(p, k) - DT)
            if p.dam > 0:
                p.dam -= DT
                if p.dam <= 0:
                    if p.asl:
                        p.ox = QUROL[p.q][2]
                    else:
                        p.ox2 = QUROL["topponcha"][2]
            if p.hp < 100 and self.vaqt - p.vt > 6:
                p.hp = min(100, p.hp + 9 * DT)
            if p.bot and self.faza == "play":
                if p.y > 0:
                    p.y = max(0, p.y - 6 * DT)
                p.asl = True
                self._oyla(p)
            p.tarix.append((self.vaqt, p.x, p.y, p.z, p.past))
        for i, a in enumerate(self.P):                       # botlar bir-birining ustiga chiqmaydi
            if a.bot and a.olik <= 0:
                for b in self.P[i + 1:]:
                    if b.bot and b.olik <= 0:
                        d = hypot(b.x - a.x, b.z - a.z) or .01
                        if d < .75:
                            k = (.75 - d) / d * .25
                            dx, dz = (b.x - a.x) * k, (b.z - a.z) * k
                            if bosh_joy(a.x - dx, a.z - dz):
                                a.x, a.z = a.x - dx, a.z - dz
                            if bosh_joy(b.x + dx, b.z + dz):
                                b.x, b.z = b.x + dx, b.z + dz
        self._granatalar()
        for j, b in enumerate(self.B):
            if b[2] > 0:
                b[2] -= DT
                if b[2] <= 0:
                    self.ev.append(["boch", j, 1])
        if self.faza == "play":
            if self.soat >= VAQT and not self.oltin:
                if self.hisob[0] != self.hisob[1]:
                    self._yakun(int(self.hisob[1] > self.hisob[0]))
                else:
                    self.oltin = True
                    self.ev.append(["oltin"])
            elif self.soat >= CHEK:                          # durang: boshga ko'proq tekkizgan jamoa
                self._yakun(int(sum(p.bosh * 100 + p.hp for p in self.P if p.tm) > sum(p.bosh * 100 + p.hp for p in self.P if not p.tm)))
        elif self.faza == "over" and self.ft > 3.5:
            self.faza = "end"
            self.tamom = max((p for p in self.P if p.tm == self.son), key=lambda p: (not p.bot, p.kos))

    def _yakun(self, tm):
        if self.faza == "play":
            self.faza, self.ft, self.son = "over", 0.0, tm
            m = max(self.P, key=lambda p: (p.kos * 2 + p.bosh - p.ol, p.kos))
            m.bonus += 10
            self.ev.append(["yutdi", tm, m.i, self.hisob[:]])

    def ot(self, p, a=None):
        """Bir tugmali otish bu o'yinda yo'q."""

    def tartib(self, p):
        return (p.tm != self.tamom.tm, -p.kos, p.ol)

    def surat(self):
        r = round
        return [[r(p.x, 2), r(p.y, 2), r(p.z, 2), r(p.a, 2), r(p.p, 2), r(p.hp), NOMER.index(p.q if p.asl else "topponcha") | (p.olik > 0) << 3 | p.past << 4 | (p.dam > 0) << 5 | (p.him > 0) << 6 | (p.bron > 0) << 7] for p in self.P]

    def qoshimcha(self):
        return {"T": round(self.vaqt, 3), "so": round(self.soat, 1)}

    def boshi(self):
        return {"jamoa": True, "tm": [p.tm for p in self.P], "h": self.hisob, "gol": self.gol, "oltin": self.oltin, "B": [int(b[2] <= 0) for b in self.B], "tan": [p.tanlov for p in self.P], "K": [[p.kos, p.ol] for p in self.P], **self.qoshimcha()}
