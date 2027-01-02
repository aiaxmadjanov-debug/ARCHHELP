"""Jonli o'yinlar: Telegram ichida ochiladigan sahifa (Mini App), xonalar va real vaqtda aloqa (WebSocket)."""
import asyncio
import gzip
import json
import logging
import random
import struct
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

from aiohttp import WSMsgType, web
from aiogram.types import WebAppInfo
from aiogram.utils.web_app import safe_parse_webapp_init_data

from archhelp.server import BELGI, MANZIL
from archhelp.sozlama import ADMIN_ID

from . import hisob, ombor
from .asos import IB, KB, MEN, OYIN, T, XONA, ber, boshat, fon, havola, ism, joyla, kod, orin, sandiq, tahrir, yubor, yutuq
from .fut_sim import FutSim
from .jang_sim import JangSim
from .jang_xarita import XARITALAR
from .lobby import Xona
from .qoch_sim import QochSim
from .qor_sim import QorSim
from .tqq_sim import TqqSim

SAHIFA = Path(__file__).with_name("sahifa")
KOP = 16                                                     # bitta jangda eng ko'p o'yinchi. Ortig'i navbatda turadi va keyingi jangda o'ynaydi
JAMOAVIY = {"fut", "jang"}                                    # faqat jamoa bo'lib o'ynaladi
TOMON = {"jang": ("🔴 Bosqinchilar", "🔵 Harbiylar")}
tomon = lambda tur: TOMON.get(tur, ("🔴 Qizillar", "🔵 Ko‘klar"))
TUR = {                                                      # dvigatel, manzil, belgi, qisqa ta'rif, botlar ismi, "nechta ..." matni
    "jang": (JangSim, "otishma", "🔫", "Ikki baza, uylar va tosiqlar. Raqibni yo‘q qiling, boshiga otganga ko‘proq tanga!", ["Bo‘ri", "Lochin", "Burgut", "Qoplon", "Sher", "Temur", "Shunqor", "Arslon"], "ta raqib"),
    "fut": (FutSim, "futbol", "⚽", "Ko‘cha futboli: ikki jamoa, haqiqiy to‘p. 3 ta gol urgan yutadi!", ["Jasur", "Bekzod", "Sherzod", "Doston", "Aziz", "Otabek", "Sanjar", "Rustam"], "ta gol"),
    "qoch": (QochSim, "qochqor", "🐏", "Raqiblarni kallalab tog‘dan tushiring. Oxirgi qolgan yutadi!", ["Shoxdor", "Momiq", "Bo‘ron", "Tosh kalla", "Qoraqosh", "Chaqmoq", "Paxmoq", "Olapar"], "ta tushirdi"),
    "qor": (QorSim, "qorjangi", "❄️", "Qor otib raqiblarni qorboboga aylantiring!", ["Jasur", "Nilufar", "Bekzod", "Malika", "Doston", "Sevara", "Sanjar", "Laylo"], "ta muzlatdi"),
    "tqq": (TqqSim, "tqq", "✊", "Hamma bir vaqtda tanlaydi, qo‘llar to‘qnashadi. Har kimda 3 jon, oxirgi qolgan yutadi!", ["Aziz", "Lola", "Javohir", "Zilola", "Otabek", "Madina", "Ulug‘bek", "Feruza"], "ta chiqardi"),
}
_h = {"tokenlar": [], "dam": {}}
_fayl = {}
SAHNA = {}                                                   # Changalzor xonasi kodi -> uning sahifasi
YAKKA = {}                                                   # odam -> botlarga qarshi yakka xonasi (dvigateli faqat serverda bo'lgan o'yinlar)


def yakka_xona(u, tur):
    o = YAKKA.get(u.id)
    if not o or o.kod not in XONA or o.tur != tur:
        o = YAKKA[u.id] = Jonli(None, u.id, u.id, tur=tur)
        o.jim, o.botlar, o.nom = True, 5, ""
        XONA[o.kod] = o
        o.v = fon(o._yasha())
    return o


def ovoz_yopiq(u):
    return (ombor.odam(u) or {}).get("ovoz") == "0"


def ovoz_blok(u, yop):
    """Admin odamning mikrofonini yopadi yoki ochadi. O'ynab turgan bo'lsa, shu zahoti ishlaydi."""
    if u == ADMIN_ID or not ombor.odam(u):
        return False
    ombor.y("UPDATE odam SET ovoz=? WHERE id=?", "0" if yop else "", u)
    for o in ovozlar():
        if u in o.ov:
            o.ov[u][0] = 0
            o.ovoz_holati()
    return True


def ovozlar():
    """Ovozli aloqasi bor hamma ochiq xonalar."""
    return [o for o in XONA.values() if isinstance(o, Jonli)] + list(SAHNA.values())


def ulash(token):
    """Sahifani shu bot orqali ochgan odamlar taniladi."""
    if token and token not in _h["tokenlar"]:
        _h["tokenlar"].append(token)


def tugma(matn, k="", yakka=False, tur="qoch"):
    """Shaxsiy chat uchun: sahifani ochadigan tugma."""
    return IB(text=matn, web_app=WebAppInfo(url=f"{MANZIL or 'https://archhelp.onrender.com'}/{TUR[tur][1]}" + (f"?k={k}" if k else "?yakka=1" if yakka else "")))


def sahna_tugma(k):
    return IB(text="🎤 Sahifani ochish", web_app=WebAppInfo(url=f"{MANZIL or 'https://archhelp.onrender.com'}/changalzor?k={k}"))


def xona_havolasi(k, mehmon="", tur="qoch"):
    """@BotFather da asosiy sahifa yoqilgan bo'lsa, bitta bosishda ochiladi. Bo'lmasa, botga kirib ochiladi."""
    if mehmon:
        return f"https://t.me/{mehmon}?start={tur}_{k}"
    return havola(f"{tur}_{k}", "startapp" if MEN.get("sahifa") else "start")


class Jonli:
    """Bitta xona: kutish, o'yin, natija, yana o'yin."""
    def __init__(self, bot, chat, egasi, nom="", mavzu=None, mehmon="", tur="qoch"):
        self.tur, self.jamoa, self.J, self.jim = tur, tur in JAMOAVIY, {}, False   # J: odam -> jamoasi (0 qizil, 1 ko'k)
        self.Sim, _, self.belgi, self.tarif, self.botnom, self.soz = TUR[tur]
        self.mehmon = mehmon                                 # boshqa bot (ARCHHELP) orqali ochilgan bo'lsa, uning username'i
        self.bot, self.chat, self.egasi, self.nom, self.mavzu, self.kod = bot, chat, egasi, nom, mavzu, kod()
        self.guruh, self.W, self.Z, self.botlar, self.sim, self.O = chat < 0, {}, {}, 0, None, []      # W: odam -> ulanish, Z: odam -> ism, O: o'rin -> odam yoki None
        self.v = self.xabar = self.natija = None
        self.C, self.bosqich, self.tegdi, self.jami, self.emo = [chat], "xona", time.monotonic(), {}, {}
        self.xar, self.rej, self.navb = "", "jang", random.randrange(len(XARITALAR))      # otishma: tanlangan xarita (bo'sh: navbat bilan) va rejim
        self.ov = {}                                         # ovozli aloqa: odam -> [mikrofoni, eshitadimi, opus, sekund boshi, soni]
        self.asl = self.kod                                  # qo'shimcha maydon bo'lsa, asosiysining kodi
        self.ishlatdi, self.sh = set(), []                   # shu o'yinda kim qaysi kuchni ishlatdi; o'rindagilarning bosh kiyimi

    # ------------------------------------------------------------ Telegram tomoni
    def link(self):
        return xona_havolasi(self.kod, self.mehmon, self.tur)

    async def matn(self, m):
        """Chatga yozilgan xabar: jonli o'yinga aloqasi yo'q."""

    def xona_matni(self):
        if self.jamoa and self.Z:
            L = "\n".join(f"{n} ({len(A)}): " + (", ".join(A) or "—") for n, A in ((n, [x for u, x in self.Z.items() if self.J.get(u) == j]) for j, n in enumerate(tomon(self.tur))))
        else:
            L = "\n".join(f"{self.belgi} {x}" for x in self.Z.values()) or "Hali hech kim kirmadi"
        return (f"<b>{OYIN[self.tur].upper()}</b>\n\n{self.tarif}\n\n👥 <b>Maydonda: {len(self.Z)} kishi</b>\n{L}\n\n"
                "👇 Tugmani bosing, har kim o‘z telefonidan o‘ynaydi. Nechta bo‘lsangiz, hammangiz birga!\n🎤 O‘yin ichida mikrofonni yoqib, gaplashib o‘ynaysiz.",
                KB([IB(text=self.belgi + " Maydonga kirish", url=self.link())] if self.guruh else [tugma(self.belgi + " Maydonga kirish", self.kod, tur=self.tur)],
                   [] if self.guruh else [IB(text="📤 Do‘stlarga yuborish", url=f"https://t.me/share/url?url={quote(self.link(), safe='')}&text=" + quote(OYIN[self.tur] + ": seni jangga chaqiraman!"))]))

    def boshla(self):
        XONA[self.kod] = self
        joyla(self, self.chat)
        self.v = fon(self._yasha())
        return self

    async def _yasha(self):
        try:
            m = None if self.jim else await yubor(self.bot, self.chat, *self.xona_matni(), self.mavzu)
            self.xabar, n = m and m.message_id, (0, self.jamoa, ())
            while time.monotonic() - self.tegdi < (45 if self.jim else 600):      # hech kim bo'lmasa yopiladi
                if self.sim:
                    await self._oyna()
                    continue
                await asyncio.sleep(1)
                if self.W:
                    self.tegdi = time.monotonic()
                k = (len(self.Z), self.jamoa, tuple(self.J.items()))
                if k != n and self.xabar and not self.natija:
                    n = k
                    await self._yangila()
            await self._yop("⌛ Xona yopildi. Yana o‘ynash uchun yangisini oching.")
        except asyncio.CancelledError:
            await asyncio.shield(self._yop("🛑 O‘yin to‘xtatildi."))
            raise
        finally:
            XONA.pop(self.kod, None)
            boshat(self, self.chat)
            YAKKA.pop(self.egasi, None) if YAKKA.get(self.egasi) is self else None

    async def _yangila(self, t=None):
        a, k = self.xona_matni()
        await tahrir(self.bot, self.chat, self.xabar, t or a, KB([T("🔁 Yangi maydon", f"gx:{self.tur}" if self.mehmon else f"g:{self.tur}" if self.guruh else f"d:{self.tur}")]) if t else k)

    async def _yop(self, t):
        self.tarqat({"t": "yop", "m": t})
        for w in list(self.W.values()):
            try:
                await w.close()
            except Exception:
                pass
        if self.xabar:
            await self._yangila(f"<b>{OYIN[self.tur].upper()}</b>\n\n{t}")

    async def tugma(self, c, x):
        await c.answer()

    # ------------------------------------------------------------ sahifa tomoni
    def tarqat(self, d, faqat=None):
        s = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
        for u, w in list(self.W.items()):
            if (faqat is None or u == faqat) and not w.closed:
                if w.navbat.qsize() < 40:                    # sekin telefon boshqalarni kutdirmaydi
                    w.navbat.put_nowait(s)

    def tarkib(self):
        """Kelgusi jang: [(odam yoki None, ism, jamoa)] va navbatda qolganlar. Jamoalar teng bo'lmasa, bot bilan to'ldiriladi."""
        odam = sorted((u for u in self.Z if u in self.W), key=lambda u: u != self._ega())      # boshlovchi doim o'ynaydi
        navbat, odam = odam[KOP:], odam[:KOP]
        L, n = [(u, self.Z[u], self.J.get(u, 0) if self.jamoa else 0) for u in odam], [0, 0]
        for x in L:
            n[x[2]] += 1

        def bot(tm):
            i = sum(x[0] is None for x in L)
            nom = self.botnom[i % len(self.botnom)]
            L.append((None, nom + (f" {i // len(self.botnom) + 1}" if i >= len(self.botnom) else ""), tm))
            n[tm] += 1
        for _ in range(min(self.botlar, KOP - len(L))):
            bot(int(n[1] < n[0]))
        while self.jamoa and n[0] != n[1] and len(L) < KOP:
            bot(int(n[1] < n[0]))
        return L, navbat

    def holat(self):
        """Kutish xonasi."""
        L, navbat = self.tarkib()
        return {"t": "xona", "ega": self._ega(), "L": [[u or 0, x, tm] for u, x, tm in L], "nav": [self.Z[u] for u in navbat], "b": self.botlar, "kop": KOP, "g": self.nom if self.guruh else "", "oyin": bool(self.sim), "tur": self.tur, "jamoa": self.jamoa,
                "tanlov": self.tur not in JAMOAVIY, "jami": self.jami, **({"xar": self.xar, "keyxar": self._xarita(), "rej": self.rej} if self.tur == "jang" else {})}

    def _xarita(self):
        return self.xar or list(XARITALAR)[self.navb % len(XARITALAR)]

    def _jamoaga(self, u, tm=None):
        """tm berilmasa, kichikroq jamoaga."""
        n = [sum(self.J.get(x) == j for x in self.Z) for j in (0, 1)]
        self.J.pop(u, None)
        self.J[u] = int(n[1] < n[0]) if tm is None else tm

    def _ega(self):
        return self.egasi if self.egasi in self.W else next(iter(self.W), self.egasi)

    def _bot_orni(self):
        """Ketayotgan o'yinda bot o'ynayotgan o'rin (avval tirigi). Yo'q bo'lsa None."""
        if not self.sim or self.sim.tamom:
            return None
        L = [i for i, x in enumerate(self.O) if x is None]
        return min(L, key=lambda i: getattr(self.sim.P[i], "hp", 1) <= 0 or bool(getattr(self.sim.P[i], "olik", 0))) if L else None

    def joy_bor(self, u):
        """Shu odam kirishi bilan o'ynay oladimi (kutib turmaydimi)."""
        if u in self.W or u in self.Z or u in self.O:
            return True
        return self._bot_orni() is not None if self.sim else len(self.Z) < KOP

    def maydon(self, u):
        """Asosiy maydonda joy bo'lmasa, shu havolaning o'zida yangi maydon ochiladi: hech kim birovning o'yini tugashini kutmaydi."""
        if self.jim and self.asl == self.kod:                # botlarga qarshi yakka xona
            return self
        L = [self] + [o for o in XONA.values() if type(o) is Jonli and o is not self and o.asl == self.asl]
        o = next((o for o in L if u in o.W or u in o.Z or u in o.O), None) or next((o for o in L if o.joy_bor(u)), None)
        if not o:
            o = Jonli(self.bot, self.chat, u, self.nom, self.mavzu, self.mehmon, self.tur)
            o.jim, o.asl, XONA[o.kod] = True, self.asl, o
            o.v = fon(o._yasha())
        return o

    def kir(self, u, w):
        eski = self.W.get(u)
        if u not in self.Z and len(self.Z) >= 60:
            return "Maydon to‘la."
        self.W[u], self.tegdi = w, time.monotonic()
        self.Z[u] = hisob.nom(u)
        if u not in self.J:
            self._jamoaga(u)
        if eski and not eski.closed:
            asyncio.create_task(eski.close())
        if self.sim and u not in self.O:                     # o'yin ketyapti: kutmaydi, botning o'rniga kiradi
            i = self._bot_orni()
            if i is not None:
                self.O[i], self.nomlar[i], self.J[u] = u, self.Z[u], self.sim.P[i].tm
                self.sh[i] = (ombor.odam(u) or {}).get("shapka", "")
        if self.sim and u in self.O:                         # aloqa uzilib qaytgan yoki endi kirgan
            self.sim.P[self.O.index(u)].bot = False
        self.botlar = min(self.botlar, max(KOP - len(self.Z), 0))
        self.ov[u] = [0, 0, 0, 0.0, 0]
        self.tarqat(self.holat())
        self.ovoz_holati()
        if self.sim:
            self.tarqat(self._boshi(), u)

    def chiq(self, u, w):
        if self.W.get(u) is not w:
            return
        del self.W[u]
        self.ov.pop(u, None)
        if self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            p.bot, p.ix, p.iz = True, 0.0, 0.0               # o'rniga bot o'ynab turadi
        elif not self.sim:
            self.Z.pop(u, None)
            self.J.pop(u, None)
        self.tarqat(self.holat())
        self.ovoz_holati()

    # ------------------------------------------------------------ ovozli aloqa
    def ovoz_holati(self):
        L = [[u, self.Z.get(u) or hisob.nom(u), self.ov[u][0], int(ovoz_yopiq(u))] for u in self.W if u in self.ov]
        op = int(all(v[2] for v in self.ov.values() if v[1]))
        for u in list(self.W):
            self.tarqat({"t": "ovh", "L": L, "op": op, "a": int(u == ADMIN_ID)}, u)

    def _quloq(self, u):
        """Kim kimni eshitadi: jamoaviy o'yin ketayotganda faqat o'z jamoasi, navbatdagilar o'zaro."""
        if self.sim and self.sim.jamoa:
            return self.sim.P[self.O.index(u)].tm if u in self.O else 2
        return 0

    def ovoz(self, u, b):
        """Mikrofondan kelgan 60 ms bo'lak: o'zgartirilmay eshitadiganlarga uzatiladi, hech qayerda saqlanmaydi."""
        v = self.ov.get(u)
        if not v or not v[0] or not 2 <= len(b) <= 700 or b[0] not in (1, 2):
            return
        hozir = time.monotonic()
        if hozir - v[3] >= 1:
            v[3], v[4] = hozir, 0
        v[4] += 1
        if v[4] > 26:
            return
        q, p = self._quloq(u), struct.pack(">d", u) + b
        for x, w in list(self.W.items()):
            o = self.ov.get(x)
            if x != u and o and o[1] and not w.closed and w.navbat.qsize() < 14 and self._quloq(x) == q:
                w.navbat.put_nowait(p)

    def xabar_keldi(self, u, d):
        t = d.get("t")
        if t == "ov":
            if u in self.ov:
                self.ov[u][:3] = [int(bool(d.get("m")) and not ovoz_yopiq(u)), int(bool(d.get("e"))), int(bool(d.get("o")))]
                self.ovoz_holati()
            return
        if t == "ovb":
            if u == ADMIN_ID:
                ovoz_blok(int(d["u"]), bool(d.get("v")))
            return
        if t == "em":                                        # reaksiya: hammaga, kim yuborgani bilan
            v, hozir = int(d["v"]), time.monotonic()
            if 0 <= v < 10 and hozir - self.emo.get(u, -9) >= .8 and u in self.Z:
                self.emo[u] = hozir
                self.tarqat({"t": "em", "u": u, "n": self.Z[u], "j": self.J.get(u, 0), "i": self.O.index(u) if self.sim and u in self.O else -1, "v": v})
        elif self.sim and u in self.O and hasattr(self.sim, "xabar") and self.sim.xabar(self.sim.P[self.O.index(u)], d):
            pass
        elif t == "qurol" and self.sim and u in self.O and hasattr(self.sim, "qurol"):
            self.sim.qurol(self.sim.P[self.O.index(u)], hisob.tanlangan(u))
        elif t == "i" and self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            x, z = float(d["x"]), float(d["z"])
            n = max((x * x + z * z) ** .5, 1)
            p.ix, p.iz, p.seq, p.seqt = x / n, z / n, int(d["s"]), self.sim.vaqt
        elif t == "b" and self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            a = float(d["a"]) % 6.283185307
            if "v" in d and hasattr(self.sim, "zarb"):       # futbol: tepish (kuchi bilan) yoki chalish
                self.sim.chal(p, a) if d.get("c") else self.sim.zarb(p, a, float(d["v"]))
            else:
                self.sim.ot(p, a)
            p.seq, p.seqt = int(d["s"]), self.sim.vaqt
        elif t == "q" and self.sim and u in self.O and hasattr(self.sim, "tanla"):
            self.sim.tanla(self.sim.P[self.O.index(u)], int(d["v"]), bool(d.get("k")))
        elif t == "k" and self.sim and u in self.O and self.sim.faza == "play":      # do'kondan olingan kuch: har biri o'yinda bir marta
            v, p = d["v"], self.sim.P[self.O.index(u)]
            if v in hisob.KUCH and (u, v) not in self.ishlatdi and hisob.kuchlar(u)[v] > 0 and self.sim.kuch(p, v):
                self.ishlatdi.add((u, v))
                hisob.kuch_ol(u, v)
                self.sim.ev.append(["kuch", p.i, v])
        elif t == "bot" and u == self._ega() and not self.sim:
            self.botlar = max(min(self.botlar + (-1 if d.get("v") == -1 else 1), KOP - len(self.Z)), 0)
            self.tarqat(self.holat())
        elif t == "rejim" and self.tur not in JAMOAVIY and u == self._ega() and not self.sim:
            self.jamoa = not self.jamoa
            self.tarqat(self.holat())
        elif t == "jamoa" and self.jamoa and not self.sim and u in self.Z:
            self._jamoaga(u, int(bool(d["v"])))
            self.tarqat(self.holat())
        elif t == "xar" and self.tur == "jang" and u == self._ega() and not self.sim and (d["v"] in XARITALAR or d["v"] == ""):
            self.xar = d["v"]
            self.tarqat(self.holat())
        elif t == "rejj" and self.tur == "jang" and u == self._ega() and not self.sim:
            self.rej = "bomba" if d["v"] == "bomba" else "jang"
            self.tarqat(self.holat())
        elif t == "bosh" and u == self._ega() and not self.sim:
            L, _ = self.tarkib()
            if len(L) < 2:
                return self.tarqat({"t": "ayt", "m": "Kamida 2 kishi kerak. Do‘stingizni kuting yoki bot qo‘shing."}, u)
            self.O, self.nomlar = [x[0] for x in L], [x[1] for x in L]
            self.sim = self.Sim([x is None for x in self.O], self.jamoa, [x[2] for x in L], **({"xarita": self._xarita(), "rejim": self.rej} if self.tur == "jang" else {}))
            self.navb += 1
            self.ishlatdi, self.sh = set(), [(ombor.odam(x) or {}).get("shapka", "") if x else random.choice(["", "", *hisob.SHAPKA]) for x in self.O]
            if hasattr(self.sim, "qurol"):                   # har kim o'z quroli bilan boshlaydi
                for p, x in zip(self.sim.P, self.O):
                    if x:
                        self.sim.qurol(p, hisob.tanlangan(x))
                self.sim.ev.clear()
            self.tarqat(self._boshi())
        elif t == "ping":
            self.tarqat({"t": "pong", "v": d.get("v")}, u)

    def _boshi(self):
        s = self.sim
        return {"t": "bosh", "O": [[x or 0, self.nomlar[i], self.sh[i]] for i, x in enumerate(self.O)], "ish": [f"{u}{v}" for u, v in self.ishlatdi], "w": [p.wins for p in s.P], **s.boshi(), "r": s.round, "f": s.faza,
                "I": [[i[0], i[1], round(i[2], 2), round(i[3], 2)] for i in s.items], "P": s.surat(), "ft": round(s.ft, 2)}

    async def _oyna(self):
        s, bosh, n = self.sim, time.monotonic(), 0
        bosh_vaqt, m = s.vaqt, 3 if len(s.P) <= 6 else 4 if len(s.P) <= 10 else 5      # ko'pchilik bo'lsa, sekundiga kamroq surat yuboriladi
        while not s.tamom:
            if not self.W and s.vaqt - bosh_vaqt > 20:       # hamma chiqib ketdi
                self.sim, self.O, self.Z = None, [], {}
                return
            for _ in range(m):
                s.qadam()
            if getattr(s, "qayta", False):                   # tomonlar almashdi: sahifa hammasini qaytadan oladi
                s.qayta = False
                self.tarqat(self._boshi())
            d = {"t": "s", "P": s.surat(), "q": [[p.seq, round(s.vaqt - p.seqt, 3)] for p in s.P]}
            if hasattr(s, "qoshimcha"):
                d.update(s.qoshimcha())
            if s.ev:
                d["e"], s.ev = s.ev, []
            self.tarqat(d)
            n += m
            q = n / 60 - (time.monotonic() - bosh)
            if q < -1:                                       # server qotib qolsa, orqadagini quvmaydi
                bosh += -q
            await asyncio.sleep(max(q, 0))
        await self._natija(s)

    def _orin(self, i, p, s):
        return ("🔴", "🔵")[p.tm] if s.jamoa else orin(i)

    def _natija_matni(self, p, s):
        if s.jamoa:
            return f": {p.kos} {self.soz}" if p.kos else ""
        return f": {p.wins} raund, {p.kos} {self.soz}"

    async def _natija(self, s):
        odam = [u for u in self.O if u]
        yutgan = lambda p: p is s.tamom or s.jamoa and p.tm == s.tamom.tm
        L = sorted(range(len(s.P)), key=lambda i: s.tartib(s.P[i]) if hasattr(s, "tartib") else (not yutgan(s.P[i]), -s.P[i].wins, -s.P[i].kos))
        botga, J, Q, chat = len(odam) < 2, [], [], self.chat if self.guruh else 0
        yangi = {}
        for i, k in enumerate(L):
            u, p = self.O[k], s.P[k]
            if not u:
                J.append(f"{self._orin(i, p, s)} 🤖 {self.nomlar[k]}{self._natija_matni(p, s)}")
                continue
            yutdi = yutgan(p)
            n, R = ber(u, self.tur, (30 if yutdi else 15 if i == 1 and not s.jamoa else 10 if s.jamoa else 8) + (min(p.bonus, 60) if hasattr(p, "bonus") else min(p.kos, 10) * 2), yutdi, chat, botga)
            if yutdi and not botga:
                sandiq(u, R, chat)
                yutuq(u, self.tur, R)
            yangi[u], self.jami[str(u)] = n, self.jami.get(str(u), 0) + int(yutdi)
            J.append(f"{self._orin(i, p, s)} {ism(u, chat)}{self._natija_matni(p, s)}  +{n} 🪙")
            Q += [f"{ism(u, chat)}: {x}" for x in R]
        if s.jamoa:                                          # jamoalar alohida ro'yxatda
            g = s.tamom.tm
            J.insert(sum(p.tm == g for p in s.P), "")
            J.insert(0, f"🏆 <b>{tomon(self.tur)[g]} {'' if self.tur in TOMON else 'jamoasi '}yutdi!</b>" + (f"  Hisob {s.hisob[g]}:{s.hisob[1 - g]}" if hasattr(s, "hisob") else ""))
        self.tarqat({"t": "tamom", "g": s.tamom.i, "tanga": {str(u): n for u, n in yangi.items()}, "jami": {str(u): (ombor.odam(u) or {}).get("tanga", 0) for u in odam}, "kos": [p.kos for p in s.P], "w": [p.wins for p in s.P]})
        self.sim, self.O = None, []
        self.Z = {u: n for u, n in self.Z.items() if u in self.W}
        self.J = {u: t for u, t in self.J.items() if u in self.Z}
        kutgan = [u for u in self.Z if u not in odam]
        if kutgan:                                           # navbatda turganlar keyingi jangda birinchi
            self.Z = {u: self.Z[u] for u in kutgan + [u for u in self.Z if u in odam]}
        self.botlar = min(self.botlar, max(KOP - len(self.Z), 0))
        self.tarqat(self.holat())
        self.tegdi = time.monotonic()
        if self.jim:
            return
        if self.natija:                                      # guruhni to'ldirmaslik uchun oldingi natija o'chadi
            try:
                await self.bot.delete_message(self.chat, self.natija)
            except Exception:
                pass
        t = f"🏁 <b>{OYIN[self.tur]}</b>\n\n" + "\n".join(J[:24]) + ("\n\n" + "\n".join(Q[:8]) if Q else "")
        m = await yubor(self.bot, self.chat, t, KB([IB(text=self.belgi + " Maydonga kirish", url=self.link())] if self.guruh else [tugma(self.belgi + " Yana jang", self.kod, tur=self.tur)], [] if self.mehmon else [T("🎮 Boshqa o‘yin", "g:menyu" if self.guruh else "m:menyu")]), self.mavzu)
        self.natija, self.tegdi = m and m.message_id, time.monotonic()


class Sahna(Jonli):
    """Changalzor sahifasi: o'yin chatda ketadi, bu yerda uning nusxasi, tugmalari va ovozli aloqa."""
    def __init__(self, x):
        self.x, self.W, self.Z, self.ov, self.sim, self.O = x, {}, {}, {}, None, []
        self.tegdi, x.sahna, SAHNA[x.kod] = time.monotonic(), self, self

    def _jamoa(self):
        return self.x.rejim > 1

    def _quloq(self, u):
        return self.x.J.get(u, -1) if self._jamoa() and self.x.bosqich not in ("xona", "bosh") and XONA.get(self.x.kod) is self.x else 0

    def yangi(self, q):
        self.tarqat({"t": "bir", "q": q, "jamoa": self._jamoa()})

    def tugadi(self):
        self.tarqat({"t": "oxir"})
        if not self.W:
            SAHNA.pop(self.x.kod, None)

    def kir(self, u, w):
        eski = self.W.get(u)
        if not eski and len(self.W) >= 60:
            return "Sahifa to‘la."
        self.W[u], self.Z[u], self.ov[u] = w, hisob.nom(u), [0, 0, 0, 0.0, 0]
        if eski and not eski.closed:
            asyncio.create_task(eski.close())
        self.tarqat({"t": "chz", "jamoa": self._jamoa(), "L": list(self.x.oynada.values())}, u)
        self.ovoz_holati()

    def chiq(self, u, w):
        if self.W.get(u) is not w:
            return
        for d in (self.W, self.Z, self.ov):
            d.pop(u, None)
        self.ovoz_holati()
        if not self.W and XONA.get(self.x.kod) is not self.x:
            SAHNA.pop(self.x.kod, None)

    def xabar_keldi(self, u, d):
        if d.get("t") in ("ov", "ovb"):
            return super().xabar_keldi(u, d)
        if d.get("t") != "tug":
            return
        _, k, a = str(d["d"]).split(":", 2)
        if k != self.x.kod or not a or XONA.get(k) is not self.x:
            return self.tarqat({"t": "ayt", "m": "Bu o‘yin tugagan."}, u)

        async def javob(m=None, show_alert=False, **_):
            if m:
                self.tarqat({"t": "ayt", "m": m}, u)
        fon(self.x.tugma(SimpleNamespace(from_user=SimpleNamespace(id=u, full_name=self.Z.get(u, "")), data=d["d"], answer=javob), a))


async def _chz_surat(rq):
    """Taxta rasmi. Xona kodini bilgan odamgina oladi."""
    o = SAHNA.get(rq.match_info["k"])
    b = o and o.x.suratlar.get(int(rq.match_info["n"]))
    return web.Response(body=b, headers={"Content-Type": "image/jpeg", "Cache-Control": "private, max-age=3600"}) if b else web.Response(status=404)


# ================================================================ SAHIFA VA ULANISH
def kim(init):
    """Telegram imzosini tekshiradi. Odam yoki None."""
    d = None
    for t in _h["tokenlar"]:
        try:
            d = safe_parse_webapp_init_data(t, init or "")
            break
        except Exception:
            pass
    if not d or not d.user or time.time() - d.auth_date.timestamp() > 86400:
        return None
    u = SimpleNamespace(id=d.user.id, full_name=" ".join(filter(None, [d.user.first_name, d.user.last_name])), username=d.user.username)
    ombor.saqla(u)
    from . import odob
    if ombor.odam(u.id)["ban"] or odob.jazoda(u.id, u.id):
        return None
    return u


async def _ws(rq):
    w = web.WebSocketResponse(heartbeat=20, max_msg_size=8192, compress=False)
    await w.prepare(rq)
    w.navbat = asyncio.Queue()

    async def yoz():
        while not w.closed:
            x = await w.navbat.get()
            await (w.send_bytes(x) if type(x) is bytes else w.send_str(x))
    y = asyncio.create_task(yoz())
    o = u = None
    try:
        d = await asyncio.wait_for(w.receive_json(), 15)
        u = kim(d.get("init"))
        if not u:
            await w.send_json({"t": "yop", "m": "Sizni taniy olmadim. O‘yinni Telegramdagi tugma orqali oching."})
            return w
        k = str(d.get("k"))
        o = yakka_xona(u, k[6:]) if k.startswith("yakka_") and k[6:] in JAMOAVIY else XONA.get(k)
        if isinstance(o, Xona) or k in SAHNA:
            o = SAHNA.get(k) or Sahna(o)
        if not isinstance(o, Jonli):
            await w.send_json({"t": "yop", "m": "Bu maydon yopilgan. Botdan yangisini oching."})
            return w
        if type(o) is Jonli:
            o = o.maydon(u.id)
        w.navbat.put_nowait(json.dumps({"t": "men", "id": u.id}))
        x = o.kir(u.id, w)
        if x:
            await w.send_json({"t": "yop", "m": x})
            return w
        n, t0 = 0, time.monotonic()
        async for m in w:
            if m.type not in (WSMsgType.TEXT, WSMsgType.BINARY):
                continue
            n += 1
            if time.monotonic() - t0 > 5:
                n, t0 = 0, time.monotonic()
            if n > 400:                                      # juda ko'p xabar yuborsa
                continue
            try:
                if m.type == WSMsgType.BINARY:
                    o.ovoz(u.id, m.data)
                    continue
                o.xabar_keldi(u.id, json.loads(m.data))
            except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                pass
    except (asyncio.TimeoutError, TypeError, ValueError, ConnectionError):
        pass
    finally:
        y.cancel()
        if o and u:
            o.chiq(u.id, w)
        if not w.closed:
            await w.close()
    return w


async def _yakka(rq):
    """Botlarga qarshi o'yin telefonning o'zida ketadi. Mukofoti kunlik chegaradan oshmaydi."""
    try:
        d = json.loads(await rq.content.read(8192))
        u, tur = kim(d.get("init")), d.get("tur", "qoch")
        if tur not in TUR:
            raise ValueError
        yutdi, kos = bool(d["yutdi"]), min(max(int(d["kos"]), 0), 10)
    except (ValueError, KeyError, TypeError):
        return web.json_response({}, status=400)
    if not u:
        return web.json_response({}, status=403)
    if time.monotonic() - _h["dam"].get(u.id, -99) < 25:     # bitta o'yin bundan tez tugamaydi
        return web.json_response({"n": 0, "jami": ombor.odam(u.id)["tanga"]})
    _h["dam"][u.id] = time.monotonic()
    n, _ = ber(u.id, tur, (15 if yutdi else 4) + kos, yutdi, 0, True)
    return web.json_response({"n": n, "jami": ombor.odam(u.id)["tanga"]})


async def _hisob(rq):
    """Sahifadagi nik, do'kon va sovg'a."""
    try:
        d = json.loads(await rq.content.read(8192))
        u, a, v = kim(d.get("init")), str(d["a"]), str(d.get("v", ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        return web.json_response({}, status=400)
    if not u:
        return web.json_response({}, status=403)
    ok, m = hisob.amal(u.id, a, v)
    if ok and a == "nik":                                    # ochiq xonalarda ham yangilanadi
        for o in list(XONA.values()):
            if isinstance(o, Jonli) and u.id in o.Z:
                o.Z[u.id] = hisob.nom(u.id)
                o.tarqat(o.holat())
    return web.json_response({"ok": ok, "m": m, "h": hisob.holat(u.id)})


def _siqilgan(f):
    """Oldindan siqilgan katta fayl (Hilol Hotel modeli): server siqib o'tirmaydi, brauzer o'zi ochadi."""
    b = f.read_bytes()
    n = str(int.from_bytes(b[-4:], "little"))

    async def ber(rq):
        return web.Response(body=b, headers={"Content-Type": "application/octet-stream", "Content-Encoding": "gzip", "Cache-Control": "public, max-age=604800", "X-Hajm": n})
    return ber


def _ber(nom, tur, siq=True):
    async def f(rq):
        if nom not in _fayl:
            b = (SAHIFA / nom).read_bytes()
            _fayl[nom] = b, gzip.compress(b, 9) if siq else b
        z = siq and "gzip" in rq.headers.get("Accept-Encoding", "")
        return web.Response(body=_fayl[nom][z], headers={"Content-Type": tur, "Cache-Control": "no-cache" if nom.endswith("html") else "public, max-age=604800", **({"Content-Encoding": "gzip"} if z else {})})
    return f


async def server(port):
    """Bitta port: bot tirikligi, o'yin sahifasi va jonli aloqa."""
    async def bosh(rq):
        return web.Response(body=BELGI, content_type="text/plain")
    a = web.Application(client_max_size=16384)
    MIME = {".jpg": "image/jpeg", ".png": "image/png", ".glb": "model/gltf-binary", ".js": "text/javascript", ".bin": "application/octet-stream", ".webp": "image/webp"}
    a.add_routes([web.get(f"/jang/{f.name}", _ber(f"jang/{f.name}", MIME[f.suffix], f.suffix in (".js", ".glb"))) for f in sorted((SAHIFA / "jang").iterdir()) if f.suffix in MIME])
    a.add_routes([web.get(f"/jang/{f.stem}", _siqilgan(f)) for f in sorted((SAHIFA / "jang").glob("*.gz"))])       # oldindan siqilgan katta model
    a.add_routes([web.get("/changalzor", _ber("chz.html", "text/html; charset=utf-8")), web.get(r"/chz/{k:\w+}/{n:\d+}.jpg", _chz_surat)])
    a.add_routes([web.get("/qochqor", _ber("qoch.html", "text/html; charset=utf-8")), web.get("/qorjangi", _ber("qor.html", "text/html; charset=utf-8")), web.get("/tqq", _ber("tqq.html", "text/html; charset=utf-8")), web.get("/futbol", _ber("futbol.html", "text/html; charset=utf-8")), web.get("/otishma", _ber("jang.html", "text/html; charset=utf-8")), web.get("/three.min.js", _ber("three.min.js", "text/javascript")), web.get("/ws", _ws), web.post("/yakka", _yakka), web.post("/hisob", _hisob), web.route("*", "/{x:.*}", bosh)])
    r = web.AppRunner(a, access_log=None, shutdown_timeout=2)
    await r.setup()
    await web.TCPSite(r, "0.0.0.0", port).start()
    logging.info("Server porti: %s", port)
    return r
