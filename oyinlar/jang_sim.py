"""Otishma dvigateli. Odamning yurishini o'z telefoni hisoblaydi (server tezligi va devorni tekshiradi), otish, zarar, granata, portlash, bomba va botlarni server hal qiladi.
O'q o'tgan vaqtdagi joyga qarab tekshiriladi: internet sekin bo'lsa ham, nishonga olib otgan odam tegizadi.
Ikki rejim: "jang" (o'lgan qaytib tug'iladi) va "bomba" (raundlar, pul, do'kon, bomba qo'yish va zararsizlantirish)."""
import hashlib
import json
from collections import defaultdict, deque
from heapq import heappop, heappush
from math import atan2, cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
from random import choice, gauss, random, shuffle, uniform

from .jang_xarita import XARITALAR

DT = 1 / 30
KOZ, PAST, BOY, R, QADAM = 1.6, 1.08, 1.8, .34, .5           # ko'z balandligi (tik va cho'kka), bo'y, yelka, chiqsa bo'ladigan zina
VAQT, CHEK, TIRIL = 240.0, 300.0, 4.0
# nomi: zarar, oraliq (s), o'qdon, o'qlash (s), yoyilish, uzoqlik (m), sochma, tezlik, bronni teshishi (0..1)
QUROL = {"topponcha": (24, .2, 12, 1.2, .012, 24, 1, 1.06, .5), "avtomat": (21, .11, 30, 2.1, .016, 40, 1, 1, .75), "drobovik": (13, .85, 6, 2.6, .055, 12, 8, .98, .4), "tezkor": (16, .072, 32, 1.8, .022, 20, 1, 1.1, .5),
         "burgut": (27, .125, 30, 2.2, .008, 60, 1, .97, .75), "snayper": (92, 1.25, 5, 2.8, .002, 999, 1, .93, .97), "pulemyot": (22, .085, 80, 4.0, .02, 45, 1, .86, .7), "pichoq": (34, .5, 1, .1, 0, 9, 1, 1.12, .85), "zilzila": (46, .3, 7, 1.9, .014, 34, 1, 1.03, .9)}
NOMER = list(QUROL)
IKKI = ("topponcha", "zilzila")                              # ikkinchi qo'l qurollari
GRAN = ("portlovchi", "kor", "tutun")                        # granata turlari
# ---- bomba rejimi
RAUND, BOMBA_T, MUZLASH, YUTISH, QOYISH, ZARAR = 105.0, 38.0, 7.0, 5, 3.0, 7.0      # raund, bomba soati, sotib olish vaqti, nechta raund, bombani qo'yish va zararsizlantirish
NARX = {"zilzila": 650, "tezkor": 1500, "drobovik": 1700, "avtomat": 2500, "burgut": 3300, "snayper": 4750, "pulemyot": 5000, "bron": 650, "kaska": 1000, "kit": 200, "portlovchi": 300, "kor": 200, "tutun": 300}
burchak = lambda w: atan2(sin(w), cos(w))
qis = lambda x, a, b: max(a, min(b, x))
K = 1.5                                                      # botlar yo'li: 1.5 m katakchalar
_n = lambda v: round(v / K)


class Maydon:
    """Bitta xaritaning hisob-kitobi: nur, to'qnashuv va botlar yo'li."""
    K = K
    ESHIK, LIFT, SIN = (), (), ()
    def __init__(self, x, tayyor):
        self.x, self.kod, self.X, self.Z, self.QUTI, self.BOCHKA = x, x.kod, x.X, x.Z, x.QUTI, x.BOCHKA
        self.belgi = hashlib.md5(repr((x.QUTI, x.BOCHKA)).encode()).hexdigest()
        if tayyor and tayyor["belgi"] == self.belgi:
            L = [tuple(a) for a in tayyor["K"]]
            self.QOSHNI, self.yangi = {a: [L[i] for i in q] for a, q in zip(L, tayyor["Q"])}, False
        else:
            self.QOSHNI, self.yangi = self._hisobla(), True
        self.KATAK, self.QATOR = set(self.QOSHNI), sorted(self.QOSHNI)

    def nur(self, ox, oy, oz, dx, dy, dz, mx):
        """Nur devorga tegadigan masofa va o'q (0 x, 1 y, 2 z). Tegmasa mx, -1."""
        ix, iy, iz = 1 / (dx or 1e-9), 1 / (dy or 1e-9), 1 / (dz or 1e-9)
        eng, oq = mx, -1
        if dy < 0 and oy * -iy < eng:                            # yer
            eng, oq = -oy * iy, 1
        for x0, y0, z0, x1, y1, z1, _ in self.QUTI:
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

    def bosh_joy(self, x, z, r=R, y=0.0):
        """Shu nuqtada odam sig'adimi."""
        return abs(x) < self.X - .3 - r and abs(z) < self.Z - .3 - r and not any(x0 - r < x < x1 + r and z0 - r < z < z1 + r and y1 > y + QADAM and y0 < y + BOY for x0, y0, z0, x1, y1, z1, _ in self.QUTI)

    def _hisobla(self):
        """Yurish mumkin bo'lgan kataklar va ularning qo'shnilari (faqat xarita o'zgarganda, serverga yuklashdan oldin)."""
        A_ = {(i, j) for i in range(-_n(self.X), _n(self.X) + 1) for j in range(-_n(self.Z), _n(self.Z) + 1) if self.bosh_joy(i * K, j * K) and all(abs(i * K - x) > .8 or abs(j * K - z) > .8 for x, z in self.BOCHKA)}
        otadi = lambda a, b: all(self.bosh_joy((a[0] + (b[0] - a[0]) * t) * K, (a[1] + (b[1] - a[1]) * t) * K) for t in (.33, .67))
        Q = {a: [b for b in ((a[0] + i, a[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j) if b in A_ and otadi(a, b)] for a in A_}
        N = [min(A_, key=lambda a: abs(a[0]) + abs(a[1] - 20))]
        S = set(N)
        for a in N:
            for b in Q[a]:
                if b not in S:
                    S.add(b)
                    N.append(b)
        return {a: Q[a] for a in sorted(S)}

    def yaqin_katak(self, x, z, y=0.0):
        a = (_n(x), _n(z))
        return a if a in self.KATAK else min(self.KATAK, key=lambda b: (b[0] * K - x) ** 2 + (b[1] * K - z) ** 2)


    def joy(self, x, z, y=0.0):
        """Shu nuqtadagi pol balandligi."""
        return 0.0

    def tugilish(self, tm):
        s = 1 if tm else -1
        return [(x * s, z * s) for x, z in self.x.TUGILISH]

    def nigoh(self, tm, x, z):
        return pi if tm else 0.0

    def uyda(self, p):
        """O'z jamoasining do'koni yonidami."""
        return hypot(p.x, p.z - (self.Z - 4) * (1 if p.tm else -1)) < 24

    def yol(self, a, b):
        """Kengligi bo'yicha qidiruv: a dan b gacha kataklar."""
        if a == b:
            return [b]
        kel, N = {b: None}, deque([b])
        while N:
            c = N.popleft()
            for d in self.QOSHNI[c]:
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


class Katta(Maydon):
    """Katta bino: minglab quti kataklarga bo'linadi, ikki qavat, zina, eshik va liftlar. Botlar yo'li A* bilan."""
    K, G_ = 1.0, 2.0

    def __init__(self, x, tayyor):
        self.X, self.Z = x.X, x.Z
        self.ESHIK, self.LIFT, self.SIN = x.ESHIK, x.LIFT, x.SIN
        self.T, self.H, self.S = defaultdict(list), defaultdict(list), defaultdict(list)      # T: hamma quti, H: o'q o'tmaydigani, S: sinadigan narsalar
        g = self.G_
        for b in x.QUTI:
            for i in range(int((b[0] - .4) // g), int((b[3] + .4) // g) + 1):
                for j in range(int((b[2] - .4) // g), int((b[5] + .4) // g) + 1):
                    self.T[i, j].append(b)
                    if b[6] != "oynak" and b[0] < (i + 1) * g and b[3] > i * g and b[2] < (j + 1) * g and b[5] > j * g:
                        self.H[i, j].append(b)
        for n, s in enumerate(self.SIN):
            r = s[4]
            if s[0] == 6:
                r = self.ESHIK[s[4]][5] / 2
            for i in range(int((s[1] - r) // g), int((s[1] + r) // g) + 1):
                for j in range(int((s[3] - r) // g), int((s[3] + r) // g) + 1):
                    self.S[i, j].append(n)
        super().__init__(x, tayyor)
        self.UY = [self._uy(j) for j in (0, 1)]
        self.TEPA = [a for a in self.QATOR if 400 < a[2] < 700] * 4 + [a for a in self.QATOR if a[2] >= 700]

    def _uy(self, tm):
        """Tug'iladigan joylar: markazga yaqin, bir-biridan 1.7 m uzoq bo'sh kataklar."""
        mx, mz = self.x.MARKAZ[tm]
        L = []
        for a in sorted(self.QOSHNI, key=lambda a: hypot(a[0] - mx, a[1] - mz)):
            if a[2] == 0 and self.bosh_joy(a[0], a[1], .6) and all(hypot(a[0] - x, a[1] - z) > 1.7 for x, z in L):
                L.append((float(a[0]), float(a[1])))
                if len(L) == 14:
                    break
        return L

    def tugilish(self, tm):
        return self.UY[tm][:]

    def nigoh(self, tm, x, z):
        a, b = self.x.NIGOH[tm]
        return atan2(a - x, b - z) % (2 * pi)

    def uyda(self, p):
        return min(hypot(p.x - x, p.z - z) for x, z in self.UY[p.tm]) < 7 and p.y < 2

    def kataklar(self, ox, oz, dx, dz, mx):
        """Nur o'tadigan kataklar, yaqinidan uzog'iga; har biri bilan chiqish masofasi."""
        g = self.G_
        i, j = int(ox // g), int(oz // g)
        si, sj = (1 if dx > 0 else -1), (1 if dz > 0 else -1)
        tx = ((i + (dx > 0)) * g - ox) / dx if abs(dx) > 1e-9 else 1e9
        tz = ((j + (dz > 0)) * g - oz) / dz if abs(dz) > 1e-9 else 1e9
        ax, az = g / abs(dx) if abs(dx) > 1e-9 else 1e9, g / abs(dz) if abs(dz) > 1e-9 else 1e9
        t = 0.0
        while t < mx:
            n = min(tx, tz)
            yield i, j, n
            t = n
            if tx < tz:
                i, tx = i + si, tx + ax
            else:
                j, tz = j + sj, tz + az

    def nur(self, ox, oy, oz, dx, dy, dz, mx):
        ix, iy, iz = 1 / (dx or 1e-9), 1 / (dy or 1e-9), 1 / (dz or 1e-9)
        eng, oq, H = mx, -1, self.H
        if dy < 0 and oy * -iy < eng:
            eng, oq = -oy * iy, 1
        for i, j, chiq in self.kataklar(ox, oz, dx, dz, eng):
            L = H.get((i, j))
            if L:
                for x0, y0, z0, x1, y1, z1, _ in L:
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
                if eng <= chiq:
                    break
        return eng, oq

    def bosh_joy(self, x, z, r=R, y=0.0):
        C = self.x.CHEG
        return C[0] + .3 + r < x < C[1] - .3 - r and C[2] + .3 + r < z < C[3] - .3 - r and not any(x0 - r < x < x1 + r and z0 - r < z < z1 + r and y1 > y + QADAM and y0 < y + BOY - .05 for x0, y0, z0, x1, y1, z1, _ in self.T.get((int(x // self.G_), int(z // self.G_)), ()))

    def joy(self, x, z, y=0.0):
        g, r = 0.0, .2
        for x0, y0, z0, x1, y1, z1, t in self.T.get((int(x // self.G_), int(z // self.G_)), ()):
            if g < y1 <= y + QADAM and x0 - r < x < x1 + r and z0 - r < z < z1 + r:
                g = y1
        return g

    def _hisobla(self):
        """Yuriladigan kataklar: (x, z, balandlik sm). Zina orqali qavatma-qavat tarqaladi."""
        bosh = (round(self.x.MARKAZ[1][0]), round(self.x.MARKAZ[1][1]), 0)
        Q, N = {}, [bosh]
        S = {bosh}
        lift = lambda x, z: any(a - .2 < x < c + .3 and b - .2 < z < d + .2 for a, b, c, d, *_ in self.LIFT)
        for a in N:
            L = []
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    if not (i or j):
                        continue
                    y, ok = a[2] / 100, True
                    for k in range(1, 7):
                        x, z = a[0] + i * k / 6, a[1] + j * k / 6
                        y = self.joy(x, z, y)
                        if not self.bosh_joy(x, z, R, y) or lift(x, z):
                            ok = False
                            break
                    if ok:
                        b = (a[0] + i, a[1] + j, round(y * 100))
                        L.append(b)
                        if b not in S:
                            S.add(b)
                            N.append(b)
            Q[a] = L
        # faqat borib-keladigan yo'llar
        Q = {a: [b for b in L if a in Q.get(b, ())] for a, L in Q.items()}
        N, S = [bosh], {bosh}
        for a in N:
            for b in Q[a]:
                if b not in S:
                    S.add(b)
                    N.append(b)
        return {a: Q[a] for a in sorted(S)}

    def yaqin_katak(self, x, z, y=0.0):
        i, j, eng = round(x), round(z), None
        for r in (1, 2, 4, 9):
            for a in range(i - r, i + r + 1):
                for b in range(j - r, j + r + 1):
                    for h in self.QAV.get((a, b), ()):
                        d = (a - x) ** 2 + (b - z) ** 2 + ((h / 100 - y) * 3) ** 2
                        if eng is None or d < eng[0]:
                            eng = d, (a, b, h)
            if eng and eng[0] < (r + 1) ** 2:
                return eng[1]
        return eng[1] if eng else self.QATOR[0]

    @property
    def QAV(self):
        if not hasattr(self, "_qav"):
            self._qav = defaultdict(list)
            for a in self.QOSHNI:
                self._qav[a[0], a[1]].append(a[2])
        return self._qav

    def yol(self, a, b):
        if a == b:
            return [b]
        h = lambda c: hypot(c[0] - b[0], c[1] - b[1]) + abs(c[2] - b[2]) / 60
        O, g, kel = [(h(a), 0, a)], {a: 0.0}, {a: None}
        n, Y = 0, set()
        while O:
            _, _, c = heappop(O)
            if c == b:
                L = []
                while c:
                    L.append(c)
                    c = kel[c]
                return L[::-1]
            if c in Y:
                continue
            Y.add(c)
            for d in self.QOSHNI[c]:
                q = g[c] + (1.414 if c[0] != d[0] and c[1] != d[1] else 1) + abs(c[2] - d[2]) / 80
                if q < g.get(d, 1e9):
                    n += 1
                    g[d], kel[d] = q, c
                    heappush(O, (q + h(d) * 1.15, n, d))
        return []


_f = Path(__file__).with_name("jang_yol.json")
_d = json.loads(_f.read_text()) if _f.exists() else {}
MAYDON = {k: (Katta if x.katta else Maydon)(x, _d.get(k) if isinstance(_d.get(k), dict) else None) for k, x in XARITALAR.items()}
if any(m.yangi for m in MAYDON.values()):                    # xarita o'zgardi: yo'llar qayta hisoblandi (serverga yuklashdan oldin)
    _d = {}
    for _k, _m in MAYDON.items():
        _i = {a: i for i, a in enumerate(_m.QOSHNI)}
        _d[_k] = {"belgi": _m.belgi, "K": list(_m.QOSHNI), "Q": [[_i[b] for b in q] for q in _m.QOSHNI.values()]}
    for _m in MAYDON.values():
        if isinstance(_m, Katta):
            _m.UY = [_m._uy(j) for j in (0, 1)]
    try:
        _f.write_text(json.dumps(_d, separators=(",", ":")))
    except OSError:
        pass


class A:
    """Bitta askar."""
    __slots__ = ("i", "bot", "tm", "x", "y", "z", "a", "p", "hp", "bron", "q", "tanlov", "dam", "cd", "olik", "past", "tarix", "kos", "wins", "bosh", "ol", "ketma", "bonus", "him", "kuchli", "ildam", "zv", "seq", "seqt", "ix", "iz", "sl", "q2", "oq", "gr", "pul", "kaska", "kit", "ish", "isht", "ishx", "kor_", "maqsad", "grt",
                 "yol", "at", "nish", "kor", "xa", "xp", "yon", "vt", "vx", "vz", "otv", "qidir")

    def __init__(self, i, bot, tm):
        self.i, self.bot, self.tm, self.tarix = i, bot, tm, deque(maxlen=16)
        self.kos = self.wins = self.bosh = self.ol = self.ketma = self.bonus = self.seq = 0
        self.seqt = self.ix = self.iz = 0.0
        self.q, self.q2, self.sl, self.oq, self.gr, self.pul, self.kaska, self.kit, self.olik = "", "topponcha", 2, {}, [0, 0, 0], 800, False, False, 1.0
        self.tanlov = choice(("avtomat", "avtomat", "tezkor", "drobovik", "burgut")) if bot else "avtomat"

    @property
    def qol(self):
        """Hozir qo'lidagi qurol."""
        return self.q if self.sl == 1 and self.q else self.q2 if self.sl == 2 else "pichoq"


class JangSim:
    jamoa = True

    def __init__(self, botlar, jamoa=True, tm=None, xarita="mahalla", rejim="jang"):
        self.m, self.bomba = MAYDON.get(xarita) or MAYDON["mahalla"], rejim == "bomba"
        self.nur = self._nur if self.m.ESHIK else self.m.nur
        self.E = [[0.0, 0, 0.0] for _ in self.m.ESHIK]       # ochilishi (0..1), tomoni, yopilishiga qolgan vaqt
        self.L = [[0, 0.0, "och", 1.0, 0.0, 0, 0.0, []] for _ in self.m.LIFT]      # qavat, balandlik, holat, eshigi (0..1), vaqt, boradigan qavat, kutish, navbat
        self.singan, self.darz, self.navb = set(), set(), -1.0
        self.P = [A(i, b, tm[i] if tm else i % 2) for i, b in enumerate(botlar)]
        n = len(botlar)
        self.gol = YUTISH if self.bomba else 10 if n <= 2 else 20 if n <= 6 else 30 if n <= 10 else 40
        self.ev, self.vaqt, self.round, self.tamom, self.items, self.hisob, self.soat, self.oltin = [], 0.0, 1, None, [], [0, 0], 0.0, False
        self.faza, self.ft, self.juft, self.G, self.gid, self.son = "count", 0.0, 0, [], 0, 0
        self.B = [[x, z, 0.0] for x, z in self.m.BOCHKA]     # uchinchisi: qayta paydo bo'lishiga qolgan vaqt
        self.T, self.Y, self.bom, self.muz, self.maglub, self.qayta, self.joyi = [], {}, None, MUZLASH if self.bomba else 4.0, [0, 0], False, 0      # T: tutunlar, Y: yerdagi qurollar, bom: bomba
        self._joylash()
        self.ev.clear()

    def _joylash(self):
        L = [self.m.tugilish(0), self.m.tugilish(1)]
        shuffle(L[0]), shuffle(L[1])
        for p in self.P:
            self._tugil(p, L[p.tm].pop() if L[p.tm] else None)
        if self.bomba:
            H = [p for p in self.P if p.tm == 0]
            p = choice(H)
            self.bom = {"kim": p.i, "x": 0.0, "z": 0.0, "q": False, "t": BOMBA_T, "j": 0}
            self.joyi = int(random() < .5)                   # botlar shu raundda boradigan joy
            for k, p in enumerate(sorted((p for p in self.P if p.tm == 1), key=lambda p: random())):
                p.maqsad = k % 2
            for p in H:
                p.maqsad = self.joyi if random() < .62 else 1 - self.joyi
            if self.bom:
                self.P[self.bom["kim"]].maqsad = self.joyi
            for p in self.P:
                if p.bot:
                    self._bot_dokon(p)

    # ------------------------------------------------------------ tug'ilish
    def _tugil(self, p, j=None):
        TUG = self.m.tugilish(p.tm)
        if not j:
            D = [(o.x, o.z) for o in self.P if o is not p and hasattr(o, "x") and o.olik <= 0]
            j = max(TUG, key=lambda j: min((min(hypot(j[0] - x, j[1] - z), 40) for x, z in D), default=9) + random())
        yangi = not self.bomba or p.olik > 0                 # bomba rejimida tirik qolgan odam qurolini saqlaydi
        p.x, p.y, p.z, p.a, p.p = j[0], 0.0, j[1], self.m.nigoh(p.tm, *j), 0.0
        p.hp = 100.0
        if yangi:
            p.bron, p.kaska, p.kit, p.q2 = 0.0, False, False, "topponcha"
            p.q, p.gr = ("", [0, 0, 0]) if self.bomba else (p.tanlov, [1, 1, 1])
        p.sl = 1 if p.q else 2
        p.oq = {k: QUROL[k][2] for k in (p.q, p.q2, "pichoq") if k}
        p.dam = p.cd = p.olik = p.kuchli = p.ildam = p.zv = p.at = p.vx = p.vz = p.xa = p.xp = p.kor_ = p.isht = p.grt = 0.0
        p.past, p.him, p.ketma, p.yol, p.nish, p.kor, p.yon, p.vt, p.otv, p.qidir, p.ish, p.maqsad = False, 0.0 if self.bomba else 2.5, 0, [], None, -9.0, 1, 0.0, 0.0, None, 0, 0
        p.tarix.clear()
        self.ev.append(["tug", p.i, round(p.x, 2), round(p.z, 2), round(p.a, 2), *self._anjom(p)])

    def _anjom(self, p):
        """Qo'lidagi hamma narsa: asosiy qurol, ikkinchi qurol, granatalar, bron, kaska, asbob, pul."""
        return [NOMER.index(p.q) if p.q else -1, NOMER.index(p.q2), p.gr[:], round(p.bron), int(p.kaska), int(p.kit), p.pul]

    def _pul(self, p, n):
        p.pul = min(16000, p.pul + n)
        self.ev.append(["pul", p.i, p.pul, n])

    # ------------------------------------------------------------ sahifadan kelgan xabarlar
    def xabar(self, p, d):
        t = d.get("t")
        if t not in ("i", "b", "r", "w", "g", "e", "sot", "ol", "rad", "lift"):
            return False
        if p.olik > 0 or self.faza == "count" and t not in ("i", "w", "sot", "rad"):
            return True
        if t == "i":
            x, y, z = float(d["x"]), float(d["y"]), float(d["z"])
            u, v = hypot(x - p.x, z - p.z), self.vaqt - p.zv
            if not (abs(x) < self.m.X and abs(z) < self.m.Z and -.1 < y < (23 if self.m.ESHIK else 9)) or u > 9.5 * v + 1.6 or self.faza == "count" and u > .5:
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
        elif t == "w":                                       # 1: asosiy, 2: to'pponcha, 3: pichoq
            v = int(d["v"])
            if v in (1, 2, 3) and (v != 1 or p.q):
                p.sl, p.dam, p.cd = v, 0.0, max(p.cd, .3)
        elif t == "g":
            self.granata(p, float(d["a"]), qis(float(d["p"]), -1.4, 1.4), int(d.get("v", 0)))
        elif t == "e":                                       # bombani qo'yish yoki zararsizlantirish: bosib turiladi
            self.ishla(p, bool(d.get("v")))
        elif t == "sot":
            self.sotib(p, str(d["v"]))
        elif t == "ol":
            self._yerdan(p, True)
        elif t == "lift":                                    # liftni chaqirish yoki ichida qavat tugmasi
            self.lift(p, int(d["i"]), int(d["v"]))
        elif t == "rad":                                     # ratsiya: faqat o'z jamoasiga ko'rinadi
            v = int(d["v"])
            if 0 <= v < 8 and self.vaqt - p.grt > .8:
                p.grt = self.vaqt
                self.ev.append(["rad", p.i, v])
        return True

    def qurol(self, p, v):
        """Qurol almashtirish: yangi tug'ilgan yoki o'lgan paytda darrov, bo'lmasa keyingi safar. Bomba rejimida qurol do'kondan olinadi."""
        if v not in QUROL or v in IKKI or v == "pichoq":
            return
        p.tanlov = v
        if not self.bomba and (p.him > 0 and p.olik <= 0 or self.faza == "count"):
            p.q, p.oq[v], p.dam, p.cd, p.sl = v, QUROL[v][2], 0.0, .4, 1
            self.ev.append(["anj", p.i, *self._anjom(p)])

    # ------------------------------------------------------------ do'kon (bomba rejimi)
    def sotib(self, p, k):
        if not self.bomba or k not in NARX or not (self.faza == "count" or self.faza == "play" and self.soat < 15 and self.m.uyda(p)):
            return False
        n = NARX[k]
        if k == "kaska" and p.bron >= 100 and not p.kaska:
            n = 350
        if p.pul < n or k == "kit" and (p.kit or not p.tm) or k == "bron" and p.bron >= 100 or k == "kaska" and p.kaska and p.bron >= 100 or k in GRAN and p.gr[GRAN.index(k)] >= (2 if k == "kor" else 1) or k in (p.q, p.q2):
            return False
        p.pul -= n
        if k in QUROL:
            if k in IKKI:
                p.oq.pop(p.q2, None)
                p.q2, p.sl = k, p.sl if p.q and p.sl == 1 else 2
            else:
                if p.q:
                    self._tashla(p)
                p.q, p.sl = k, 1
            p.oq[k], p.dam = QUROL[k][2], 0.0
        elif k in GRAN:
            p.gr[GRAN.index(k)] += 1
        elif k == "kit":
            p.kit = True
        else:
            p.bron, p.kaska = 100.0, p.kaska or k == "kaska"
        self.ev.append(["anj", p.i, *self._anjom(p)])
        return True

    def _bot_dokon(self, p):
        if p.pul >= 1650 and not p.q:
            L = [k for k in ("snayper", "burgut", "avtomat", "avtomat", "tezkor", "drobovik") if NARX[k] + (650 if p.pul > 3200 else 0) <= p.pul]
            if L:
                self.sotib(p, choice(L[:4]))
        elif p.pul >= 700 and not p.q and random() < .4:
            self.sotib(p, "zilzila")
        for k in ("kaska", "portlovchi", "kor", "tutun", "kit"):
            if p.pul >= NARX[k] + (300 if k != "kaska" else 0) and (p.q or k == "kaska") and random() < .75:
                self.sotib(p, k)

    def _tashla(self, p):
        """Asosiy quroli yerga tushadi."""
        if not p.q or not self.bomba:
            return
        self.gid += 1
        self.Y[self.gid] = [p.q, p.x + sin(p.a) * .5, p.z + cos(p.a) * .5, p.oq.pop(p.q, 0), self.vaqt, p.y]
        if not self.m.bosh_joy(self.Y[self.gid][1], self.Y[self.gid][2], .1, p.y):
            self.Y[self.gid][1:3] = [p.x, p.z]
        self.ev.append(["yer", self.gid, NOMER.index(p.q), round(self.Y[self.gid][1], 2), round(self.Y[self.gid][2], 2), round(p.y, 2)])
        p.q = ""
        if len(self.Y) > 24:
            k = min(self.Y)
            del self.Y[k]
            self.ev.append(["yerol", k])

    def _yerdan(self, p, tugma=False):
        """Yerdagi qurolni olish: qo'li bo'sh bo'lsa ustidan o'tganda, bo'lmasa tugma bilan almashadi."""
        if not self.Y or p.olik > 0 or p.q and not tugma:
            return
        k = min(self.Y, key=lambda k: hypot(self.Y[k][1] - p.x, self.Y[k][2] - p.z))
        y = self.Y[k]
        if abs(y[5] - p.y) > 1 or hypot(y[1] - p.x, y[2] - p.z) > (1.7 if tugma else .9) or self.vaqt - y[4] < .7:
            return
        del self.Y[k]
        self.ev.append(["yerol", k])
        self._tashla(p)
        p.q, p.sl, p.dam, p.oq[y[0]] = y[0], 1, 0.0, y[3]
        self.ev.append(["anj", p.i, *self._anjom(p), y[3]])

    def kuch(self, p, v):
        """Do'kondan olingan kuch."""
        if p.olik > 0 or self.bomba:                         # bomba rejimida hamma teng: do'kon kuchlari ishlamaydi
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
        k = p.qol
        if k != "pichoq" and p.dam <= 0 and p.oq.get(k, 0) < QUROL[k][2]:
            p.dam = QUROL[k][3]
            self.ev.append(["oqla", p.i])

    def _pichoq(self, p, a):
        """Yaqindan zarba. Orqasidan urilsa, o'ldiradi."""
        p.cd = max(p.cd, -.05) + QUROL["pichoq"][1]
        eng, d0 = None, 1.75
        for o in self.P:
            if o.tm != p.tm and o.olik <= 0:
                d = hypot(o.x - p.x, o.z - p.z)
                if d < d0 and abs(o.y - p.y) < 1.4 and abs(burchak(atan2(o.x - p.x, o.z - p.z) - a)) < .75 and self._koradi(p, o):
                    eng, d0 = o, d
        self.ev.append(["pich", p.i, eng.i if eng else -1])
        if eng:
            orqa = abs(burchak(eng.a - a)) < .9
            self._zarar(eng, 200 if orqa else 38, p, NOMER.index("pichoq"), False, sin(a), cos(a))

    def otish(self, p, a, t, rt):
        k = p.qol
        w = QUROL[k]
        if self.faza != "play" or p.dam > 0 or p.cd > .035 or p.ish or p.oq.get(k, 0) <= 0:
            return
        p.him = 0.0
        if k == "pichoq":
            return self._pichoq(p, a)
        p.cd = max(p.cd, -.05) + w[1]
        p.oq[k] -= 1
        ox, oy, oz = p.x, p.y + (PAST if p.past else KOZ), p.z
        zarar, uch = {}, None
        for n in range(w[6]):
            b, c = (a + gauss(0, w[4]), t + gauss(0, w[4])) if w[6] > 1 else (a, t)
            dx, dy, dz = sin(b) * cos(c), sin(c), cos(b) * cos(c)
            m, oq = self.nur(ox, oy, oz, dx, dy, dz, 90)
            nishon, boshi, bo = None, False, None
            if self.m.SIN:
                m, oq = self._sindir(p, ox, oy, oz, dx, dy, dz, m, oq, w[0])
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
                s[0] += w[0] * f * ((1.75 if nishon.kaska and nishon.bron > 0 else 2.6) if boshi else 1)
                s[1] = s[1] or boshi
            elif bo is not None:
                self._bochka(bo, p)
            if n == 0:
                uch = [round(ox + dx * m, 2), round(oy + dy * m, 2), round(oz + dz * m, 2), 1 if nishon else 0 if oq >= 0 or bo is not None else 2, max(oq, 0)]
        self.ev.append(["ot", p.i, NOMER.index(k), *uch])
        for i, (z, b) in zarar.items():
            self._zarar(self.P[i], z * (1.6 if p.kuchli > 0 else 1) * (.62 if p.bot else 1), p, NOMER.index(k), b, sin(a), cos(a))
        if p.oq[k] <= 0:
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
        if o.bron > 0:                                       # bron bir qismini yutadi, kuchli qurol ko'proq teshadi
            u = 1 - (QUROL[NOMER[w]][8] if w < len(NOMER) else .6)
            b = min(o.bron * 2, z * (u if self.bomba else .6))
            o.bron = max(0.0, o.bron - b * (.5 if self.bomba else 1))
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
            n = (3 if self.bomba else 2) + (3 if boshi else 0) + (3 if kim.ketma >= 3 else 0)
            if self.bomba:
                self._pul(kim, 1200 if w == NOMER.index("pichoq") else 300)
            kim.bosh += boshi
            kim.bonus += n
            self.hisob[kim.tm] += not self.bomba
        elif not self.bomba:                                 # o'zini portlatdi
            self.hisob[1 - o.tm] += 1
        o.ish = 0
        for p in self.P:
            p.wins = self.hisob[p.tm]
        self.ev.append(["oldi", o.i, kim.i if kim else o.i, w, int(boshi), round(dx, 2), round(dz, 2), self.hisob[:], kim.ketma if kim else 0, n])
        if self.bomba:
            o.olik = 9e9                                     # keyingi raundgacha
            self._tashla(o)
            if self.bom["kim"] == o.i and not self.bom["q"]:
                self.bom.update(kim=None, x=o.x, z=o.z, y=o.y)
                self.ev.append(["btush", round(o.x, 2), round(o.z, 2), round(o.y, 2)])
            self._raund_tekshir()
        elif max(self.hisob) >= self.gol or self.oltin:
            self._yakun(int(self.hisob[1] > self.hisob[0]))

    # ------------------------------------------------------------ granata va portlash
    def granata(self, p, a, t, tur=0):
        if self.faza != "play" or not 0 <= tur < 3 or p.gr[tur] <= 0 or p.olik > 0 or p.ish:
            return
        p.gr[tur] -= 1
        p.him = 0.0
        self.gid += 1
        t += .16
        v = [p.x + sin(a) * .4, p.y + (PAST if p.past else KOZ), p.z + cos(a) * .4, sin(a) * cos(t) * 15, sin(t) * 15 + 1, cos(a) * cos(t) * 15]
        self.G.append([self.gid, p, (2.3, 1.7, 1.9)[tur], *v, tur])
        self.ev.append(["gr", self.gid, p.i, *(round(x, 2) for x in v), tur])

    def _granatalar(self):
        for g in self.G[:]:
            g[2] -= DT
            if g[2] <= 0:
                self.G.remove(g)
                self.ev.append(["grp", g[0]])
                if g[9] == 0:
                    self._portla(g[3], g[4], g[5], g[1], 6.5, 125, 90)
                elif g[9] == 1:
                    self._qamashtir(g[3], g[4] + .15, g[5])
                else:
                    self.T.append([g[3], g[4], g[5], 16.0])
                    self.ev.append(["tut", round(g[3], 2), round(g[4], 2), round(g[5], 2)])
                continue
            g[7] -= 13 * DT
            u = sqrt(g[6] ** 2 + g[7] ** 2 + g[8] ** 2) or 1e-6
            m, oq = self.nur(g[3], g[4], g[5], g[6] / u, g[7] / u, g[8] / u, u * DT + .1)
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

    def _qamashtir(self, x, y, z):
        """Ko'z qamashtiradigan granata: qarab turgan odam ko'proq ko'r bo'ladi, orqasi bilan turgan deyarli yo'q."""
        L = []
        for o in self.P:
            if o.olik > 0:
                continue
            ex, ey, ez = o.x, o.y + (PAST if o.past else KOZ), o.z
            dx, dy, dz = ex - x, ey - y, ez - z
            d = sqrt(dx * dx + dy * dy + dz * dz) or .01
            if d > 26 or self.nur(x, y, z, dx / d, dy / d, dz / d, d)[1] >= 0 or self._tutunda(x, y, z, ex, ey, ez):
                continue
            k = abs(burchak(atan2(-dx, -dz) - o.a))          # nigohi bilan orasidagi burchak
            f = 1 if k < .9 else .55 if k < 1.7 else .16
            u = 4.6 * f * min(1, max(0, 1.12 - d / 26))
            if u > .15:
                o.kor_ = max(o.kor_, u)
                L.append([o.i, round(u, 2)])
        self.ev.append(["kor", round(x, 2), round(y, 2), round(z, 2), L])

    def _tutunda(self, ax, ay, az, bx, by, bz):
        """Ikki nuqta orasini tutun to'sadimi."""
        dx, dy, dz = bx - ax, by - ay, bz - az
        g = dx * dx + dy * dy + dz * dz or 1e-9
        for x, y, z, t in self.T:
            if 1 < t < 15.4:
                u = qis(((x - ax) * dx + (y + 1.2 - ay) * dy + (z - az) * dz) / g, 0, 1)
                if (ax + dx * u - x) ** 2 + ((ay + dy * u - y - 1.2) * 1.3) ** 2 + (az + dz * u - z) ** 2 < 7.6:
                    return True
        return False

    def _portla(self, x, y, z, kim, r, zarar, w):
        self.ev.append(["port", round(x, 2), round(y, 2), round(z, 2), r])
        for o in self.P:
            if o.olik > 0 or w != 92 and kim and o.tm == kim.tm and o is not kim:
                continue
            dx, dy, dz = o.x - x, o.y + 1 - y, o.z - z
            d = sqrt(dx * dx + dy * dy + dz * dz) or .01
            if d < r and (w == 92 or self.nur(x, y + .15, z, dx / d, dy / d, dz / d, d)[1] < 0):
                self._zarar(o, zarar * (1 - d / r) ** .8, kim, w, False, dx / d, dz / d)
        for n, s in enumerate(self.m.SIN):                   # yaqindagi oyna va idishlar sinadi
            if n not in self.singan and abs(s[1] - x) < r and abs(s[3] - z) < r and (s[1] - x) ** 2 + (s[2] - y) ** 2 + (s[3] - z) ** 2 < r * r * .8:
                self._sindi(n)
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

    # ------------------------------------------------------------ eshik, lift, sinadigan narsalar
    def _nur(self, ox, oy, oz, dx, dy, dz, mx):
        """Devorlardan tashqari yopiq eshiklar ham to'sadi."""
        m, oq = self.m.nur(ox, oy, oz, dx, dy, dz, mx)
        for i, e in enumerate(self.m.ESHIK):
            if self.E[i][0] > .45 or e[7] and ("e", i) in self.singan:
                continue
            n = -(ox - e[0]) * e[4] + (oz - e[1]) * e[3]     # eshik tekisligigacha
            v = -dx * e[4] + dz * e[3]
            if n * v >= 0:
                continue
            t = -n / v
            if t < m and abs((ox + dx * t - e[0]) * e[3] + (oz + dz * t - e[1]) * e[4]) < e[5] / 2 and e[2] < oy + dy * t < e[2] + e[6]:
                m, oq = t, 0
        if self.m.LIFT and dx:
            t = (self.m.x.LX - ox) / dx                      # lift eshiklari bitta tekislikda
            if 0 < t < m:
                z, y = oz + dz * t, oy + dy * t
                for i, l in enumerate(self.m.LIFT):
                    if abs(z - l[4]) < l[5] / 2:
                        for q, h in enumerate(self.m.x.QAVAT):
                            if h < y < h + 2.15 and not (self.L[i][3] > .5 and self.L[i][0] == q):
                                m, oq = t, 0
        return m, oq

    def _sindir(self, p, ox, oy, oz, dx, dy, dz, m, oq, zarar):
        """O'q yo'lidagi oyna va idishlar: birinchi o'qda darz ketadi, ikkinchisida (kuchli qurolda darrov) sinadi. O'q oynadan o'tib ketadi."""
        kor = set()
        for i, j, _ in self.m.kataklar(ox, oz, dx, dz, m + .8):
            for n in self.m.S.get((i, j), ()):
                if n in kor or n in self.singan:
                    continue
                kor.add(n)
                s = self.m.SIN[n]
                if s[0] == 0:
                    v = -dx * s[7] + dz * s[6]
                    if abs(v) < 1e-6:
                        continue
                    t = ((ox - s[1]) * s[7] - (oz - s[3]) * s[6]) / v
                    if 0 < t < m + .8 and abs((ox + dx * t - s[1]) * s[6] + (oz + dz * t - s[3]) * s[7]) < s[4] and abs(oy + dy * t - s[2]) < s[5]:
                        self._sindi(n, zarar, ox + dx * t, oy + dy * t, oz + dz * t)
                elif s[0] == 6:
                    e = self.m.ESHIK[s[4]]
                    if oq == 0 and self.E[s[4]][0] <= .45 and abs(-(ox + dx * m - e[0]) * e[4] + (oz + dz * m - e[1]) * e[3]) < .05:
                        if self._sindi(n, zarar, ox + dx * m, oy + dy * m, oz + dz * m):
                            self.singan.add(("e", s[4]))
                            m, oq = self._nur(ox, oy, oz, dx, dy, dz, 90)
                else:
                    cx, cy, cz = s[1] - ox, s[2] - oy, s[3] - oz
                    t = cx * dx + cy * dy + cz * dz
                    if 0 < t < m + .3 and cx * cx + cy * cy + cz * cz - t * t < s[4] * s[4]:
                        self._sindi(n, 99, s[1], s[2], s[3])
        return m, oq

    def _sindi(self, n, zarar=99, x=None, y=None, z=None):
        s = self.m.SIN[n]
        if zarar < 40 and n not in self.darz and s[0] in (0, 6):
            self.darz.add(n)
            self.ev.append(["sin", n, 0, round(x, 2), round(y, 2), round(z, 2)])
            return False
        self.singan.add(n)
        if s[0] == 6:
            self.singan.add(("e", s[4]))
        self.ev.append(["sin", n, 1])
        return True

    def lift(self, p, i, v):
        """v: qavat (0 dan). Ichidan yoki eshik yonidan bosiladi. Yo'lda bo'lsa navbatga yoziladi."""
        if not (0 <= i < len(self.L) and 0 <= v < len(self.m.x.QAVAT)) or p.olik > 0:
            return
        a, l = self.m.LIFT[i], self.L[i]
        if not (a[0] - .5 < p.x < a[2] + 2.8 and a[1] - 1.6 < p.z < a[3] + 1.6):
            return
        if l[2] == "yur" or l[5] != l[0] and v not in (l[0], l[5]):
            if v != l[5] and v not in l[7]:
                l[7].append(v)
            return
        l[5] = v
        if l[2] == "och" and l[0] == v:
            l[6] = 5.0                                       # shu qavatda ochiq: kutib turadi
        elif l[2] == "yop" and l[0] == v:
            l[2] = "och"
            self.ev.append(["lift", i, "och", v, round(l[3], 2), v])
        elif l[2] == "och":
            l[6] = min(l[6], .6)

    def _liftlar(self):
        h = self.m.x.QAVAT
        for i, l in enumerate(self.L):
            a = self.m.LIFT[i]
            if l[2] == "och":
                if l[3] < 1:
                    l[3] = min(1, l[3] + DT / 1.1)
                    if l[3] >= 1:
                        l[6] = 4.0
                        if l[5] == l[0] and l[7]:
                            l[5] = l[7].pop(0)
                elif l[5] != l[0]:
                    l[6] -= DT
                    ostona = any(o.olik <= 0 and abs(o.y - h[l[0]]) < 1.5 and a[2] - .15 < o.x < a[2] + .75 and abs(o.z - a[4]) < a[5] / 2 + .2 for o in self.P)
                    if l[6] <= 0 and not ostona:             # eshik orasida odam bo'lsa yopilmaydi
                        l[2] = "yop"
                        self.ev.append(["lift", i, "yop", l[5], 1, l[0]])
                elif l[7]:
                    l[5] = l[7].pop(0)
            elif l[2] == "yop":
                l[3] -= DT / 1.1
                if l[3] <= 0:
                    l[3], l[4] = 0.0, 0.0
                    l[2] = "yur" if l[5] != l[0] else "och"
                    self.ev.append(["lift", i, l[2], l[5], 0, l[0]])
            elif l[2] == "yur":
                l[4] += DT
                if l[4] >= 1.6 + abs(h[l[5]] - h[l[0]]) / 1.7:
                    l[0], l[2], l[4] = l[5], "och", 0.0
                    self.ev.append(["lift", i, "och", l[0], 0, l[0]])

    def _eshiklar(self):
        """Odam yaqinlashsa eshik undan nariga qarab ochiladi, uzoqlashsa sekin yopiladi."""
        for i, e in enumerate(self.m.ESHIK):
            q = self.E[i]
            yaqin = None
            for o in self.P:
                if o.olik <= 0 and abs(o.y - e[2]) < 1.2:
                    dx, dz = o.x - e[0], o.z - e[1]
                    s, n = dx * e[3] + dz * e[4], -dx * e[4] + dz * e[3]
                    if abs(s) < e[5] / 2 + .5 and abs(n) < 1.75:
                        yaqin = n
                        break
            if yaqin is not None:
                q[2] = .9
                if not q[1]:
                    q[1] = -1 if yaqin > 0 else 1            # normalga nisbatan qaysi tomonga ochiladi
                    self.ev.append(["esh", i, q[1]])
                q[0] = min(1, q[0] + DT / .5)
            elif q[1]:
                q[2] -= DT
                if q[2] <= 0:
                    if q[2] + DT > 0:
                        self.ev.append(["esh", i, 0])
                    q[0] -= DT / .8
                    if q[0] <= 0:
                        q[0], q[1] = 0.0, 0

    # ------------------------------------------------------------ bot
    def _koradi(self, p, o):
        dx, dy, dz = o.x - p.x, o.y + (.8 if o.past else 1.25) - p.y - KOZ, o.z - p.z
        d = sqrt(dx * dx + dy * dy + dz * dz) or .01
        return self.nur(p.x, p.y + KOZ, p.z, dx / d, dy / d, dz / d, d)[1] < 0 and not (self.T and self._tutunda(p.x, p.y + KOZ, p.z, o.x, o.y + 1.2, o.z))

    def _oyla(self, p):
        w = QUROL[p.qol]
        if p.kor_ > .6:                                      # ko'zi qamashgan: joyida turib, ba'zan tusmollab otadi
            p.nish, p.otv = None, .5
            if random() < .04 and self.vaqt - p.kor < 3:
                self.otish(p, p.a + gauss(0, .25), gauss(0, .06), self.vaqt)
            return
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
                        p.otv = uniform(.38, .75) * (.55 if self.bomba and p.tm and not p.yol else 1)      # joyida poylab turgan himoyachi tezroq javob beradi
                        if self.bomba and p.tm and not self.bom["q"]:                                  # sheriklarini yordamga chaqiradi
                            j = min((0, 1), key=lambda j: hypot(o.x - self.m.x.BOMBA[j][0], o.z - self.m.x.BOMBA[j][1]))
                            for q in self.P:
                                if q.tm and q.maqsad != j and random() < .5:
                                    q.maqsad, q.yol = j, []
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
            if p.grt < self.vaqt and 8 < d < 21 and random() < .012 and any(p.gr):      # granata tashlaydi
                j = choice([i for i in range(3) if p.gr[i]])
                p.grt = self.vaqt + 6
                self.granata(p, p.a, qis(d * .021 - .16, -.1, .45), j)
            uz = 1 if p.qol == "pichoq" else 7 if p.q == "drobovik" else 15
            ux, uz_ = (o.x - p.x) / d, (o.z - p.z) / d
            y = qis((d - uz) / 6, -.6, .8)
            self._sil(p, ux * y - uz_ * p.yon, uz_ * y + ux * p.yon, 2.6)
            p.yol = []
            return
        if p.oq.get(p.qol, 1) < w[2] * .35 and p.dam <= 0:
            self.oqla(p)
        p.p *= .9
        if self.bomba and self._bomba_ishi(p):
            return
        if not p.yol and self.m.ESHIK:                       # katta xaritada yo'l qidirish qimmat: bir qadamda bitta bot
            if self.navb == self.vaqt:
                return
            self.navb = self.vaqt
        if not p.yol:
            D = [o for o in self.P if o.tm != p.tm and o.olik <= 0]
            M = self._maqsad(p) if self.bomba else None
            if M:
                n = self.m.yaqin_katak(M[0] + uniform(-1, 1) * M[2], M[1] + uniform(-1, 1) * M[2])
            elif D and random() < .65:
                o = choice(D)
                n = self.m.yaqin_katak(o.x + uniform(-6, 6), o.z + uniform(-6, 6), o.y)
            elif self.m.ESHIK and random() < .45:
                n = choice(self.m.TEPA)                      # 2-qavat galereyasidan ham jang qiladi
            else:
                n = choice(self.m.QATOR)
            p.yol = self.m.yol(self.m.yaqin_katak(p.x, p.z, p.y), n)[:26 if not M else 110]
            if len(p.yol) <= 1:
                p.yol = []
            elif M and p.tm and not self.bom["q"] and hypot(p.x - M[0], p.z - M[1]) < M[2] + 1.5 and p.qidir is None:
                p.qidir = self.vaqt + uniform(4, 9)              # joyiga yetdi: poylab turadi
        if p.qidir is not None:
            if self.vaqt < p.qidir and not self.bom["q"]:
                p.yol, p.vx, p.vz = [], 0.0, 0.0
                p.a += qis(burchak((self.m.nigoh(1, p.x, p.z) if self.m.ESHIK else atan2(-p.x * .6, -p.z - 6)) + sin(self.vaqt * .8 + p.i * 2) * .9 - p.a), -2.4 * DT, 2.4 * DT)
                return
            if self.vaqt > p.qidir + 1.5:
                p.qidir = None
        if p.yol:
            c = p.yol[0]
            dx, dz = c[0] * self.m.K - p.x, c[1] * self.m.K - p.z
            d = hypot(dx, dz)
            if d < .35:
                p.yol.pop(0)
            else:
                v = 4.6 * (1.3 if p.ildam > 0 else 1) * QUROL[p.qol][7]
                p.vx += (dx / d * v - p.vx) * min(1, DT * 9)
                p.vz += (dz / d * v - p.vz) * min(1, DT * 9)
                p.x += p.vx * DT
                p.z += p.vz * DT
                if self.vaqt - p.kor > .9 or self.vaqt - p.vt > 2:
                    p.a += qis(burchak(atan2(dx, dz) - p.a), -6 * DT, 6 * DT)
                else:
                    p.a += qis(burchak(p.xa - p.a), -6 * DT, 6 * DT) if abs(p.xa) > .3 else 0

    # ------------------------------------------------------------ bomba rejimi
    def _maqsad(self, p):
        """Bot boradigan joy: (x, z, atrofi)."""
        b, S = self.bom, self.m.x.BOMBA
        if b["q"]:
            return (b["x"], b["z"], 1.0) if p.tm else (b["x"], b["z"], 6.0)
        if p.tm:
            return (*S[p.maqsad], 5.0) if self.soat < 55 or random() < .7 else None
        if b["kim"] == p.i:
            return (*S[p.maqsad], .6)
        if b["kim"] is None and random() < .6:
            return b["x"], b["z"], .3
        return (*S[p.maqsad], 6.0) if random() < .8 else None

    def _bomba_ishi(self, p):
        """Bot bomba qo'yadi yoki zararsizlantiradi."""
        b = self.bom
        if self.faza != "play":
            return False
        if p.tm and b["q"] and hypot(p.x - b["x"], p.z - b["z"]) < 1.3 or not p.tm and b["kim"] == p.i and self._joyda(p):
            if not p.ish:
                self.ishla(p, True)
            p.vx = p.vz = 0.0
            return bool(p.ish)
        return False

    def _joyda(self, p):
        return any(hypot(p.x - x, p.z - z) < 3.0 for x, z in self.m.x.BOMBA) and p.y < 1

    def ishla(self, p, v):
        """Bombani qo'yish (1) yoki zararsizlantirish (2) boshlandi yoki to'xtadi."""
        b, t = self.bom, 0
        if v and self.bomba and self.faza == "play" and p.olik <= 0:
            if p.tm == 0 and not b["q"] and b["kim"] == p.i and self._joyda(p):
                t = 1
            elif p.tm == 1 and b["q"] and hypot(p.x - b["x"], p.z - b["z"]) < 1.7 and not any(o.ish == 2 for o in self.P if o is not p):
                t = 2
        if t != p.ish:
            p.ish, p.isht, p.ishx = t, 0.0, (p.x, p.z)
            p.dam = 0.0
            self.ev.append(["ish", p.i, t, QOYISH if t == 1 else ZARAR / 2 if p.kit else ZARAR])

    def _bomba(self):
        b = self.bom
        for p in self.P:
            if p.olik > 0:
                continue
            if p.ish:
                if hypot(p.x - p.ishx[0], p.z - p.ishx[1]) > .5:
                    self.ishla(p, False)
                    continue
                p.isht += DT
                if p.ish == 1 and p.isht >= QOYISH:
                    p.ish = 0
                    b.update(kim=None, x=p.x, z=p.z, q=True, t=BOMBA_T, j=min((0, 1), key=lambda j: hypot(p.x - self.m.x.BOMBA[j][0], p.z - self.m.x.BOMBA[j][1])), egasi=p.i)
                    p.bonus += 5
                    self._pul(p, 300)
                    for o in self.P:
                        o.yol = []
                    self.ev.append(["bqoy", round(p.x, 2), round(p.z, 2), b["j"], p.i, BOMBA_T])
                elif p.ish == 2 and p.isht >= (ZARAR / 2 if p.kit else ZARAR):
                    p.ish = 0
                    p.bonus += 8
                    self._pul(p, 300)
                    self.ev.append(["bzar", p.i])
                    return self._raund_tugadi(1, "zarar")
            elif p.tm == 0 and b["kim"] is None and not b["q"] and hypot(p.x - b["x"], p.z - b["z"]) < 1.0 and abs(p.y - b.get("y", 0)) < 1:
                b["kim"] = p.i
                p.maqsad = self.joyi
                p.yol = []
                self.ev.append(["bol", p.i])
            if self.Y and not p.q:
                self._yerdan(p)
        if b["q"]:
            b["t"] -= DT
            if b["t"] <= 0:
                b["q"] = False
                self.faza = "rover"                          # portlashdan o'lganlar natijaga ta'sir qilmaydi
                self.ev.append(["bport", round(b["x"], 2), round(b["z"], 2)])
                self._portla(b["x"], .5, b["z"], None, 15.0, 260, 92)
                self.faza = "play"
                self._raund_tugadi(0, "portladi")

    def _raund_tekshir(self):
        if self.faza != "play":
            return
        n = [sum(p.tm == j and p.olik <= 0 for p in self.P) for j in (0, 1)]
        if not n[1]:
            self._raund_tugadi(0, "qirildi")
        elif not n[0] and not self.bom["q"]:
            self._raund_tugadi(1, "qirildi")

    def _raund_tugadi(self, tm, nega):
        if self.faza != "play":
            return
        self.faza, self.ft = "rover", 0.0
        self.hisob[tm] += 1
        self.maglub[tm], self.maglub[1 - tm] = 0, min(self.maglub[1 - tm] + 1, 5)
        for p in self.P:
            p.ish = 0
            p.wins = self.hisob[p.tm]
            self._pul(p, 3250 if p.tm == tm else 1400 + 500 * (self.maglub[1 - tm] - 1) + (800 if p.tm == 0 and nega == "zarar" else 0))
        self.ev.append(["rtug", tm, nega, self.hisob[:]])

    def _yangi_raund(self):
        self.round += 1
        self.faza, self.ft, self.soat, self.G, self.T, self.Y = "count", 0.0, 0.0, [], [], {}
        for b in self.B:
            b[2] = 0.0
        self.singan.clear(), self.darz.clear()
        if self.round == YUTISH:                             # yarmida tomonlar almashadi, pul boshidan
            self.hisob.reverse()
            self.maglub = [0, 0]
            for p in self.P:
                p.tm, p.pul, p.olik = 1 - p.tm, 800, 1.0
            self.qayta = True
        self._joylash()
        self.ev.append(["raund", self.round, self.hisob[:], self.bom["kim"]])
        if self.qayta:
            self.ev.clear()

    def _sil(self, p, x, z, v):
        d = hypot(x, z) or 1
        p.vx += (x / d * v - p.vx) * min(1, DT * 8)
        p.vz += (z / d * v - p.vz) * min(1, DT * 8)
        a, b = p.x + p.vx * DT, p.z + p.vz * DT
        if self.m.bosh_joy(a, b, R, p.y):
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
            if self.ft >= self.muz:
                self.faza, self.ft = "play", 0.0
                for p in self.P:
                    p.him = 0.0 if self.bomba else 2.5
                self.ev.append(["play"])
        elif self.faza == "play":
            self.soat += DT
        for t in self.T:
            t[3] -= DT
        self.T = [t for t in self.T if t[3] > 0]
        for p in self.P:
            if p.olik > 0:
                p.olik -= DT
                if p.olik <= 0 and self.faza == "play" and not self.bomba:
                    self._tugil(p)
                    p.tarix.append((self.vaqt, p.x, p.y, p.z, p.past))
                continue
            for k in ("cd", "him", "kuchli", "ildam", "kor_"):
                setattr(p, k, getattr(p, k) - DT)
            if p.dam > 0:
                p.dam -= DT
                if p.dam <= 0:
                    p.oq[p.qol] = QUROL[p.qol][2]
            if p.hp < 100 and self.vaqt - p.vt > 6 and not self.bomba:
                p.hp = min(100, p.hp + 9 * DT)
            if p.bot and self.faza == "play":
                g = self.m.joy(p.x, p.z, p.y) if self.m.ESHIK else 0.0
                if p.y != g:
                    p.y = max(g, p.y - 6 * DT) if p.y > g else min(g, p.y + 3.5 * DT)
                k = 1 if p.q and (p.oq.get(p.q, 0) > 0 or p.dam > 0 or not p.nish) else 2
                if k != p.sl:
                    p.sl, p.dam = k, 0.0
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
                            if self.m.bosh_joy(a.x - dx, a.z - dz, R, a.y):
                                a.x, a.z = a.x - dx, a.z - dz
                            if self.m.bosh_joy(b.x + dx, b.z + dz, R, b.y):
                                b.x, b.z = b.x + dx, b.z + dz
        if self.m.ESHIK:
            self._eshiklar()
            self._liftlar()
        self._granatalar()
        if self.bomba and self.faza == "play":
            self._bomba()
        for j, b in enumerate(self.B):
            if b[2] > 0:
                b[2] -= DT
                if b[2] <= 0:
                    self.ev.append(["boch", j, 1])
        if self.bomba:
            if self.faza == "play" and self.soat >= RAUND and not self.bom["q"]:
                self._raund_tugadi(1, "vaqt")
            elif self.faza == "rover" and self.ft > 4.5:
                if max(self.hisob) >= YUTISH:
                    self.faza = "play"
                    self._yakun(int(self.hisob[1] > self.hisob[0]))
                else:
                    self._yangi_raund()
        elif self.faza == "play":
            if self.soat >= VAQT and not self.oltin:
                if self.hisob[0] != self.hisob[1]:
                    self._yakun(int(self.hisob[1] > self.hisob[0]))
                else:
                    self.oltin = True
                    self.ev.append(["oltin"])
            elif self.soat >= CHEK:                          # durang: boshga ko'proq tekkizgan jamoa
                self._yakun(int(sum(p.bosh * 100 + p.hp for p in self.P if p.tm) > sum(p.bosh * 100 + p.hp for p in self.P if not p.tm)))
        if self.faza == "over" and self.ft > 3.5:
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
        return [[r(p.x, 2), r(p.y, 2), r(p.z, 2), r(p.a, 2), r(p.p, 2), r(p.hp), NOMER.index(p.qol) | (p.olik > 0) << 4 | p.past << 5 | (p.dam > 0) << 6 | (p.him > 0) << 7 | (p.bron > 0) << 8 | (self.bomba and self.bom["kim"] == p.i) << 9 | (p.ish > 0) << 10, r(p.bron)] for p in self.P]

    def qoshimcha(self):
        return {"T": round(self.vaqt, 3), "so": round(self.soat, 1), **({"bt": round(self.bom["t"], 1)} if self.bomba and self.bom["q"] else {})}

    def boshi(self):
        return {"jamoa": True, "tm": [p.tm for p in self.P], "h": self.hisob, "gol": self.gol, "oltin": self.oltin, "B": [int(b[2] <= 0) for b in self.B], "tan": [p.tanlov for p in self.P], "K": [[p.kos, p.ol] for p in self.P], "xar": self.m.kod, "rej": "bomba" if self.bomba else "jang", "muz": self.muz, "A": [self._anjom(p) for p in self.P],
                "Y": [[k, NOMER.index(y[0]), round(y[1], 2), round(y[2], 2), round(y[5], 2)] for k, y in self.Y.items()], "bom": self.bom, "tut": [[round(v, 2) for v in t] for t in self.T], **({"E": [e[1] if e[2] > 0 else 0 for e in self.E], "L": [[l[0], l[2], round(l[3], 2), round(l[4], 2), l[5]] for l in self.L], "S": [n for n in self.singan if isinstance(n, int)], "D": list(self.darz)} if self.m.ESHIK else {}), **self.qoshimcha()}
