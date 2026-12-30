"""Jonli o'yinlar: Telegram ichida ochiladigan sahifa (Mini App), xonalar va real vaqtda aloqa (WebSocket)."""
import asyncio
import gzip
import json
import logging
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

from aiohttp import WSMsgType, web
from aiogram.types import WebAppInfo
from aiogram.utils.web_app import safe_parse_webapp_init_data

from archhelp.server import BELGI, MANZIL

from . import ombor
from .asos import FAOL, IB, KB, MEN, OYIN, T, XONA, ber, fon, havola, ism, kod, orin, sandiq, tahrir, yubor, yutuq
from .qoch_sim import QochSim
from .qor_sim import QorSim
from .tqq_sim import TqqSim

SAHIFA = Path(__file__).with_name("sahifa")
KOP = 6
TUR = {                                                      # dvigatel, manzil, belgi, qisqa ta'rif, botlar ismi, "nechta ..." matni
    "qoch": (QochSim, "qochqor", "🐏", "Raqiblarni kallalab tog‘dan tushiring. Oxirgi qolgan yutadi!", ["Shoxdor", "Momiq", "Bo‘ron", "Tosh kalla", "Qoraqosh"], "ta tushirdi"),
    "qor": (QorSim, "qorjangi", "❄️", "Qor otib raqiblarni qorboboga aylantiring. Yakka yoki 2 jamoa bo‘lib!", ["Jasur", "Nilufar", "Bekzod", "Malika", "Doston"], "ta muzlatdi"),
    "tqq": (TqqSim, "tqq", "✊", "Hamma bir vaqtda tanlaydi, qo‘llar to‘qnashadi. Har kimda 3 jon, oxirgi qolgan yutadi!", ["Aziz", "Lola", "Javohir", "Zilola", "Otabek"], "ta chiqardi"),
}
_h = {"tokenlar": [], "dam": {}}
_fayl = {}


def ulash(token):
    """Sahifani shu bot orqali ochgan odamlar taniladi."""
    if token and token not in _h["tokenlar"]:
        _h["tokenlar"].append(token)


def tugma(matn, k="", yakka=False, tur="qoch"):
    """Shaxsiy chat uchun: sahifani ochadigan tugma."""
    return IB(text=matn, web_app=WebAppInfo(url=f"{MANZIL or 'https://archhelp.onrender.com'}/{TUR[tur][1]}" + (f"?k={k}" if k else "?yakka=1" if yakka else "")))


def xona_havolasi(k, mehmon="", tur="qoch"):
    """@BotFather da asosiy sahifa yoqilgan bo'lsa, bitta bosishda ochiladi. Bo'lmasa, botga kirib ochiladi."""
    if mehmon:
        return f"https://t.me/{mehmon}?start={tur}_{k}"
    return havola(f"{tur}_{k}", "startapp" if MEN.get("sahifa") else "start")


class Jonli:
    """Bitta xona: kutish, o'yin, natija, yana o'yin."""
    def __init__(self, bot, chat, egasi, nom="", mavzu=None, mehmon="", tur="qoch"):
        self.tur, self.jamoa = tur, False
        self.Sim, _, self.belgi, self.tarif, self.botnom, self.soz = TUR[tur]
        self.mehmon = mehmon                                 # boshqa bot (ARCHHELP) orqali ochilgan bo'lsa, uning username'i
        self.bot, self.chat, self.egasi, self.nom, self.mavzu, self.kod = bot, chat, egasi, nom, mavzu, kod()
        self.guruh, self.W, self.Z, self.botlar, self.sim, self.O = chat < 0, {}, {}, 0, None, []      # W: odam -> ulanish, Z: odam -> ism, O: o'rin -> odam yoki None
        self.v = self.xabar = self.natija = None
        self.C, self.bosqich, self.tegdi, self.jami = [chat], "xona", time.monotonic(), {}

    # ------------------------------------------------------------ Telegram tomoni
    def link(self):
        return xona_havolasi(self.kod, self.mehmon, self.tur)

    async def matn(self, m):
        """Chatga yozilgan xabar: jonli o'yinga aloqasi yo'q."""

    def xona_matni(self):
        L = "\n".join(f"{self.belgi} {x}" for x in self.Z.values()) or "Hali hech kim kirmadi"
        return (f"<b>{OYIN[self.tur].upper()}</b>\n\n{self.tarif}\n\n👥 <b>Maydonda ({len(self.Z)}/{KOP}):</b>\n{L}\n\n"
                "👇 Tugmani bosing, har kim o‘z telefonidan o‘ynaydi.",
                KB([IB(text=self.belgi + " Maydonga kirish", url=self.link())] if self.guruh else [tugma(self.belgi + " Maydonga kirish", self.kod, tur=self.tur)],
                   [] if self.guruh else [IB(text="📤 Do‘stlarga yuborish", url=f"https://t.me/share/url?url={quote(self.link(), safe='')}&text=" + quote(OYIN[self.tur] + ": seni jangga chaqiraman!"))]))

    def boshla(self):
        eski = FAOL.get(self.chat)
        if eski and eski.v:
            eski.v.cancel()
        FAOL[self.chat] = XONA[self.kod] = self
        self.v = fon(self._yasha())
        return self

    async def _yasha(self):
        try:
            m = await yubor(self.bot, self.chat, *self.xona_matni(), self.mavzu)
            self.xabar, n = m and m.message_id, 0
            while time.monotonic() - self.tegdi < 600:       # 10 daqiqa hech kim bo'lmasa yopiladi
                if self.sim:
                    await self._oyna()
                    continue
                await asyncio.sleep(1)
                if self.W:
                    self.tegdi = time.monotonic()
                if len(self.Z) != n and self.xabar and not self.natija:
                    n = len(self.Z)
                    await self._yangila()
            await self._yop("⌛ Xona yopildi. Yana o‘ynash uchun yangisini oching.")
        except asyncio.CancelledError:
            await asyncio.shield(self._yop("🛑 O‘yin to‘xtatildi."))
            raise
        finally:
            XONA.pop(self.kod, None)
            if FAOL.get(self.chat) is self:
                del FAOL[self.chat]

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

    def holat(self):
        """Kutish xonasi."""
        return {"t": "xona", "ega": self._ega(), "L": [[u, n] for u, n in self.Z.items()], "b": self.botlar, "kop": KOP, "g": self.nom if self.guruh else "", "oyin": bool(self.sim), "tur": self.tur, "jamoa": self.jamoa, "jami": self.jami}

    def _ega(self):
        return self.egasi if self.egasi in self.W else next(iter(self.W), self.egasi)

    def kir(self, u, w):
        eski = self.W.get(u)
        if u not in self.Z and len(self.Z) >= KOP + 6:
            return "Maydon to‘la."
        self.W[u], self.tegdi = w, time.monotonic()
        self.Z[u] = (ombor.odam(u) or {}).get("ism", "O‘yinchi").split(" ")[0][:14] or "O‘yinchi"
        if eski and not eski.closed:
            asyncio.create_task(eski.close())
        if self.sim and u in self.O:                         # aloqa uzilib qaytgan
            self.sim.P[self.O.index(u)].bot = False
        self.botlar = min(self.botlar, max(KOP - len(self.Z), 0))
        self.tarqat(self.holat())
        if self.sim:
            self.tarqat(self._boshi(), u)

    def chiq(self, u, w):
        if self.W.get(u) is not w:
            return
        del self.W[u]
        if self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            p.bot, p.ix, p.iz = True, 0.0, 0.0               # o'rniga bot o'ynab turadi
        elif not self.sim:
            self.Z.pop(u, None)
        self.tarqat(self.holat())

    def xabar_keldi(self, u, d):
        t = d.get("t")
        if t == "i" and self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            x, z = float(d["x"]), float(d["z"])
            n = max((x * x + z * z) ** .5, 1)
            p.ix, p.iz, p.seq, p.seqt = x / n, z / n, int(d["s"]), self.sim.vaqt
        elif t == "b" and self.sim and u in self.O:
            p = self.sim.P[self.O.index(u)]
            self.sim.ot(p, float(d["a"]) % 6.283185307)
            p.seq, p.seqt = int(d["s"]), self.sim.vaqt
        elif t == "q" and self.sim and u in self.O and hasattr(self.sim, "tanla"):
            self.sim.tanla(self.sim.P[self.O.index(u)], int(d["v"]), bool(d.get("k")))
        elif t == "bot" and u == self._ega() and not self.sim:
            self.botlar = (self.botlar + 1) % (max(KOP - len(self.Z), 0) + 1)
            self.tarqat(self.holat())
        elif t == "rejim" and self.tur == "qor" and u == self._ega() and not self.sim:
            self.jamoa = not self.jamoa
            self.tarqat(self.holat())
        elif t == "bosh" and u == self._ega() and not self.sim:
            odam = [x for x in self.Z if x in self.W][:KOP]
            b = min(self.botlar, KOP - len(odam))
            if len(odam) + b < 2:
                return self.tarqat({"t": "ayt", "m": "Kamida 2 kishi kerak. Do‘stingizni kuting yoki bot qo‘shing."}, u)
            self.O = odam + [None] * b
            self.sim = self.Sim([x is None for x in self.O], self.jamoa)
            self.tarqat(self._boshi())
        elif t == "ping":
            self.tarqat({"t": "pong", "v": d.get("v")}, u)

    def _boshi(self):
        s = self.sim
        return {"t": "bosh", "O": [[x or 0, self.Z.get(x, "O‘yinchi") if x else self.botnom[i % 5]] for i, x in enumerate(self.O)], "w": [p.wins for p in s.P], **s.boshi(), "r": s.round, "f": s.faza,
                "I": [[i[0], i[1], round(i[2], 2), round(i[3], 2)] for i in s.items], "P": s.surat(), "ft": round(s.ft, 2)}

    async def _oyna(self):
        s, bosh, n = self.sim, time.monotonic(), 0
        bosh_vaqt = s.vaqt
        while not s.tamom:
            if not self.W and s.vaqt - bosh_vaqt > 20:       # hamma chiqib ketdi
                self.sim, self.O, self.Z = None, [], {}
                return
            for _ in range(3):
                s.qadam()
            d = {"t": "s", "P": s.surat(), "q": [[p.seq, round(s.vaqt - p.seqt, 3)] for p in s.P]}
            if s.ev:
                d["e"], s.ev = s.ev, []
            self.tarqat(d)
            n += 3
            q = n / 60 - (time.monotonic() - bosh)
            if q < -1:                                       # server qotib qolsa, orqadagini quvmaydi
                bosh += -q
            await asyncio.sleep(max(q, 0))
        await self._natija(s)

    async def _natija(self, s):
        odam = [u for u in self.O if u]
        yutgan = lambda p: p is s.tamom or getattr(s, "jamoa", False) and p.tm == s.tamom.tm
        L = sorted(range(len(s.P)), key=lambda i: s.tartib(s.P[i]) if hasattr(s, "tartib") else (-s.P[i].wins, -s.P[i].kos))
        botga, J, Q, chat = len(odam) < 2, [], [], self.chat if self.guruh else 0
        yangi = {}
        for i, k in enumerate(L):
            u, p = self.O[k], s.P[k]
            if not u:
                J.append(f"{orin(i)} 🤖 {self._boshi()['O'][k][1]}: {p.wins} raund")
                continue
            yutdi = yutgan(p)
            n, R = ber(u, self.tur, (30 if yutdi else 15 if i == 1 else 8) + min(p.kos, 10) * 2, yutdi, chat, botga)
            if yutdi and not botga:
                sandiq(u, R, chat)
                yutuq(u, self.tur, R)
            yangi[u], self.jami[str(u)] = n, self.jami.get(str(u), 0) + int(yutdi)
            J.append(f"{orin(i)} {ism(u, chat)}: {p.wins} raund, {p.kos} {self.soz}  +{n} 🪙")
            Q += [f"{ism(u, chat)}: {x}" for x in R]
        self.tarqat({"t": "tamom", "g": s.tamom.i, "tanga": {str(u): n for u, n in yangi.items()}, "jami": {str(u): (ombor.odam(u) or {}).get("tanga", 0) for u in odam}, "kos": [p.kos for p in s.P], "w": [p.wins for p in s.P]})
        self.sim, self.O = None, []
        self.Z = {u: n for u, n in self.Z.items() if u in self.W}
        self.botlar = min(self.botlar, max(KOP - len(self.Z), 0))
        self.tarqat(self.holat())
        if self.natija:                                      # guruhni to'ldirmaslik uchun oldingi natija o'chadi
            try:
                await self.bot.delete_message(self.chat, self.natija)
            except Exception:
                pass
        t = f"🏁 <b>{OYIN[self.tur]}</b>\n\n" + "\n".join(J) + ("\n\n" + "\n".join(Q[:8]) if Q else "")
        m = await yubor(self.bot, self.chat, t, KB([IB(text=self.belgi + " Maydonga kirish", url=self.link())] if self.guruh else [tugma(self.belgi + " Yana jang", self.kod, tur=self.tur)], [] if self.mehmon else [T("🎮 Boshqa o‘yin", "g:menyu" if self.guruh else "m:menyu")]), self.mavzu)
        self.natija, self.tegdi = m and m.message_id, time.monotonic()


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
            await w.send_str(await w.navbat.get())
    y = asyncio.create_task(yoz())
    o = u = None
    try:
        d = await asyncio.wait_for(w.receive_json(), 15)
        u = kim(d.get("init"))
        if not u:
            await w.send_json({"t": "yop", "m": "Sizni taniy olmadim. O‘yinni Telegramdagi tugma orqali oching."})
            return w
        o = XONA.get(str(d.get("k")))
        if not isinstance(o, Jonli):
            await w.send_json({"t": "yop", "m": "Bu maydon yopilgan. Botdan yangisini oching."})
            return w
        w.navbat.put_nowait(json.dumps({"t": "men", "id": u.id}))
        x = o.kir(u.id, w)
        if x:
            await w.send_json({"t": "yop", "m": x})
            return w
        n, t0 = 0, time.monotonic()
        async for m in w:
            if m.type != WSMsgType.TEXT:
                continue
            n += 1
            if time.monotonic() - t0 > 5:
                n, t0 = 0, time.monotonic()
            if n > 400:                                      # juda ko'p xabar yuborsa
                continue
            try:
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


def _ber(nom, tur):
    async def f(rq):
        if nom not in _fayl:
            b = (SAHIFA / nom).read_bytes()
            _fayl[nom] = b, gzip.compress(b, 9)
        z = "gzip" in rq.headers.get("Accept-Encoding", "")
        return web.Response(body=_fayl[nom][z], headers={"Content-Type": tur, "Cache-Control": "no-cache" if nom.endswith("html") else "public, max-age=604800", **({"Content-Encoding": "gzip"} if z else {})})
    return f


async def server(port):
    """Bitta port: bot tirikligi, o'yin sahifasi va jonli aloqa."""
    async def bosh(rq):
        return web.Response(body=BELGI, content_type="text/plain")
    a = web.Application(client_max_size=16384)
    a.add_routes([web.get("/qochqor", _ber("qoch.html", "text/html; charset=utf-8")), web.get("/qorjangi", _ber("qor.html", "text/html; charset=utf-8")), web.get("/tqq", _ber("tqq.html", "text/html; charset=utf-8")), web.get("/three.min.js", _ber("three.min.js", "text/javascript")), web.get("/ws", _ws), web.post("/yakka", _yakka), web.route("*", "/{x:.*}", bosh)])
    r = web.AppRunner(a, access_log=None, shutdown_timeout=2)
    await r.setup()
    await web.TCPSite(r, "0.0.0.0", port).start()
    logging.info("Server porti: %s", port)
    return r
