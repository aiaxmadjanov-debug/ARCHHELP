"""Hisoblagichlar. Har bir hisob: savollar ro'yxati + formula."""
import math
import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from . import baza, menyu

r = Router()
QAYTA, ORTGA = "🔄 Qayta hisoblash", "⬅️ Ortga"
CHIZIQ = "━━━━━━━━━━━━━━\n"


class Hisob(StatesGroup):
    menyu = State()
    armatura = State()
    savol = State()


class Xato(Exception):
    pass


# ------------------------------------------------------------ qiymatlarni o'qish
_BIR = {"mm": .001, "sm": .01, "cm": .01, "dm": .1, "m": 1., "м": 1., "мм": .001, "см": .01}


def uzunlik(s, bir="m"):
    """'4', '4,5 m', '450 sm', '4500mm' -> metr"""
    x = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*([a-zа-я]*)\.?\s*", (s or "").lower())
    if not x or (x[2] and x[2] not in _BIR):
        raise Xato("Son kiriting. Masalan: <b>4,5</b> yoki <b>450 sm</b>")
    v = float(x[1].replace(",", "."))
    if v <= 0:
        raise Xato("Qiymat 0 dan katta bo‘lishi kerak.")
    if not x[2] and bir == "m" and v >= 100:
        raise Xato(f"{x[1]} metr juda katta. Millimetr bo‘lsa, birligini yozing: <b>{x[1]} mm</b>")
    return v * _BIR[x[2] or bir]


def son(s, butun=False, nol=False):
    x = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(?:dona|ta|%|l/m²|mm)?\s*", (s or "").lower())
    v = float(x[1].replace(",", ".")) if x else -1
    if v < 0 or (v == 0 and not nol) or (butun and v != int(v)):
        raise Xato("Butun son kiriting. Masalan: <b>4</b>" if butun else "Son kiriting. Masalan: <b>2,5</b>")
    return int(v) if butun else v


def olcham3(s):
    x = re.findall(r"\d+(?:[.,]\d+)?", s or "")
    if len(x) != 3:
        raise Xato("Uchta o‘lchamni mm da yozing. Masalan: <b>250×120×65</b>")
    v = tuple(float(y.replace(",", ".")) for y in x)
    if min(v) < 20 or max(v) > 2000:
        raise Xato("O‘lchamlar mm da bo‘lishi kerak (20–2000). Masalan: <b>250×120×65</b>")
    return v


# ------------------------------------------------------------ savol turlari
def M(k, t, bir="m", agar=None): return dict(k=k, t=t, tur=lambda s: uzunlik(s, bir), agar=agar)
def N(k, t, agar=None, tug=None): return dict(k=k, t=t, tur=lambda s: son(s, True), agar=agar, tug=tug)
def N0(k, t): return dict(k=k, t=t, tur=lambda s: 0 if s.startswith("❌") else son(s, True, True), tug=[["❌ Yo‘q", "1"], ["2", "3"]])
def S(k, t, tug=None, agar=None): return dict(k=k, t=t, tur=lambda s: son(s), tug=tug, agar=agar)


def T(k, t, variant, agar=None):
    def tur(s):
        if s not in variant:
            raise Xato("Tugmalardan birini tanlang 👇")
        return variant[s] if isinstance(variant, dict) else s
    V = list(variant)
    return dict(k=k, t=t, tur=tur, tug=[V[i:i + 2] for i in range(0, len(V), 2)], agar=agar)


def O3(k, t, variant):
    V = [f"{a}×{b}×{c} mm" for a, b, c in variant]
    return dict(k=k, t=t + "\n\nBoshqa o‘lcham bo‘lsa, o‘zingiz yozing: 250×120×65", tur=olcham3, tug=[V[i:i + 2] for i in range(0, len(V), 2)])


def D(k, t, agar=None):
    V = [6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32]

    def tur(s):
        v = son(s.replace("Ø", "").replace("ø", ""), True)
        if v not in V + [36, 40]:
            raise Xato("Bunday diametr yo‘q. Tugmalardan tanlang 👇")
        return v
    return dict(k=k, t=t, tur=tur, tug=[[f"Ø{x}" for x in V[i:i + 4]] for i in range(0, len(V), 4)], agar=agar)


def Q(k, t, agar=None):
    def tur(s):
        v = son(s)
        if not 50 <= v <= 600:
            raise Xato("Qadam 50–600 mm oralig‘ida bo‘ladi. Masalan: <b>200</b>")
        return v
    return dict(k=k, t=t, tur=tur, tug=[["100 mm", "150 mm", "200 mm"], ["250 mm", "300 mm"]], agar=agar)


def H(k="him", t="🛡 Himoya qatlami necha mm?"):
    def tur(s):
        v = son(s)
        if not 10 <= v <= 100:
            raise Xato("Himoya qatlami 10–100 mm oralig‘ida bo‘ladi. Masalan: <b>30</b>")
        return v
    return dict(k=k, t=t, tur=tur, tug=[["20", "25", "30"], ["40", "50", "70"]])


f2 = lambda x: f"{x:,.2f}".replace(",", " ").replace(".", ",")
f0 = lambda x: f"{x:,.0f}".replace(",", " ")
fg = lambda x: f"{x:g}".replace(".", ",")

# ------------------------------------------------------------ devor hisoblari
DEVOR = [M("L", "📏 Devor uzunligini kiriting.\nMasalan: 6 m"), M("H", "📐 Devor balandligini kiriting.\nMasalan: 3 m"),
         N0("en", "🚪 Nechta eshik bor?"), M("ew", "🚪 Eshik enini kiriting.\nMasalan: 0,9 m", agar=lambda d: d["en"]),
         M("eh", "🚪 Eshik balandligini kiriting.\nMasalan: 2,1 m", agar=lambda d: d["en"]),
         N0("dn", "🪟 Nechta deraza bor?"), M("dw", "🪟 Deraza enini kiriting.\nMasalan: 1,5 m", agar=lambda d: d["dn"]),
         M("dh", "🪟 Deraza balandligini kiriting.\nMasalan: 1,5 m", agar=lambda d: d["dn"])]


def _devor(d):
    A = d["L"] * d["H"]
    E = d["en"] * d.get("ew", 0) * d.get("eh", 0)
    W = d["dn"] * d.get("dw", 0) * d.get("dh", 0)
    if E + W >= A:
        raise Xato("Eshik va derazalar maydoni devordan katta chiqdi. O‘lchamlarni tekshiring.")
    t = f"📏 Devor: {f2(d['L'])} × {f2(d['H'])} m = {f2(A)} m²\n"
    if E: t += f"🚪 Eshiklar: {d['en']} ta, {f2(E)} m²\n"
    if W: t += f"🪟 Derazalar: {d['dn']} ta, {f2(W)} m²\n"
    return A - E - W, t + f"📐 <b>Sof maydon: {f2(A - E - W)} m²</b>\n\n"


def gisht(d):
    A, t = _devor(d)
    l, b, h = d["o"]
    yarim = {"0.5 g‘isht": 1, "1 g‘isht": 2, "1.5 g‘isht": 3, "2 g‘isht": 4}[d["q"]]
    m2 = yarim / ((l + 10) * (h + 10) / 1e6)
    qal = {1: b, 2: l, 3: l + b + 10, 4: 2 * l + 10}[yarim]
    n = A * m2
    qor = A * qal / 1000 - n * l * b * h / 1e9
    return (t + f"🧱 G‘isht: {fg(l)}×{fg(b)}×{fg(h)} mm\n📏 Qalinlik: {d['q']} ({fg(qal)} mm)\n🔢 1 m² ga: {f0(m2)} dona (choki 10 mm)\n\n" + CHIZIQ +
            f"Asosiy: {f0(n)} dona\n➕ 5% zaxira: {f0(math.ceil(n * .05))} dona\n✅ <b>JAMI: {f0(math.ceil(n * 1.05))} dona g‘isht</b>\n🪣 Qorishma: ≈ {f2(qor)} m³")


def blok(nom, chok, izoh):
    def f(d):
        A, t = _devor(d)
        l, h, b = d["o"]
        m2 = 1 / ((l + chok[0]) * (h + chok[1]) / 1e6)
        n = A * m2
        return (t + f"🧱 Blok: {fg(l)}×{fg(h)}×{fg(b)} mm (devor qalinligi {fg(b)} mm)\n🔢 1 m² ga: {f2(m2)} dona ({izoh})\n\n" + CHIZIQ +
                f"Asosiy: {f0(math.ceil(n))} dona\n➕ 5% zaxira: {f0(math.ceil(n * .05))} dona\n✅ <b>JAMI: {f0(math.ceil(n * 1.05))} dona {nom}</b>\n📦 Hajmi: {f2(math.ceil(n * 1.05) * l * h * b / 1e9)} m³")
    return f


BLOK_T = "📦 Blok o‘lchamini tanlang (uzunlik×balandlik×qalinlik):"

# ------------------------------------------------------------ oddiy hisoblar


def maydon(d):
    s = d["s"]
    if s == "⬛ To‘rtburchak":
        A, P, t = d["a"] * d["b"], 2 * (d["a"] + d["b"]), f"{f2(d['a'])} × {f2(d['b'])} m"
    elif s == "🔺 Uchburchak":
        a, b, c = d["a"], d["b"], d["c"]
        if a + b <= c or a + c <= b or b + c <= a:
            raise Xato("Bunday tomonli uchburchak bo‘lmaydi: ikki tomon yig‘indisi uchinchisidan katta bo‘lishi kerak.")
        p = (a + b + c) / 2
        A, P, t = math.sqrt(p * (p - a) * (p - b) * (p - c)), a + b + c, f"tomonlari {f2(a)}, {f2(b)}, {f2(c)} m"
    elif s == "⚪ Doira":
        A, P, t = math.pi * d["a"] ** 2 / 4, math.pi * d["a"], f"diametri {f2(d['a'])} m"
    else:
        A, P, t = (d["a"] + d["b"]) / 2 * d["c"], None, f"asoslari {f2(d['a'])} va {f2(d['b'])} m, balandligi {f2(d['c'])} m"
    return f"{s}: {t}\n\n✅ <b>Maydon: {f2(A)} m²</b>" + (f"\n📏 Perimetr: {f2(P)} m" if P else "") + f"\n🌱 {f2(A / 100)} sotix"


def hajm(d):
    if d["s"] == "🛢 Silindr":
        V, t = math.pi * d["a"] ** 2 / 4 * d["c"], f"Ø{f2(d['a'])} m, balandligi {f2(d['c'])} m"
    else:
        V, t = d["a"] * d["b"] * d["c"], f"{f2(d['a'])} × {f2(d['b'])} × {f2(d['c'])} m"
    return f"{d['s']}: {t}\n\n✅ <b>Hajm: {f2(V)} m³</b>\n💧 {f0(V * 1000)} litr"


BT = {"🏠 Plita / pol": ("uzunligi", "eni", "qalinligi"), "🧱 Lenta poydevor": ("umumiy uzunligi", "eni", "balandligi"),
      "🏛 Ustun kesimi": ("balandligi", "kesim eni", "kesim bo‘yi"), "📐 To‘sin kesimi": ("uzunligi", "eni", "balandligi")}


def beton(d):
    V = d["a"] * d["b"] * d["c"] * d["n"]
    x = BT[d["s"]]
    return (f"{d['s']}\n" + "".join(f"📏 {k.capitalize()}: {f2(d[y])} m\n" for k, y in zip(x, "abc")) + f"🔢 Soni: {d['n']} ta\n\n" + CHIZIQ +
            f"Sof hajm: {f2(V)} m³\n➕ 5% zaxira: {f2(V * .05)} m³\n✅ <b>KERAKLI BETON: {f2(V * 1.05)} m³</b>\n⚖️ Og‘irligi: ≈ {f2(V * 2.4)} t (2400 kg/m³)")


def boyoq(d):
    A, t = _devor(d)
    L = A * d["qat"] * d["sarf"]
    return t + f"🎨 Qatlam: {d['qat']}\n🪣 Sarf: {fg(d['sarf'])} l/m² (bir qatlamga)\n\n" + CHIZIQ + f"✅ <b>Bo‘yoq: {f2(L * 1.05)} litr</b> (5% zaxira bilan)\n\nℹ️ Aniq sarf bo‘yoq qadog‘ida yozilgan bo‘ladi."


def zina(d):
    Hm = d["H"] * 1000
    n = max(2, round(Hm / d["h"]))
    h = Hm / n
    b = round((630 - 2 * h) / 10) * 10
    yur = (n - 1) * b
    bur = math.degrees(math.atan(h / b))
    ok = 145 <= h <= 175 and 270 <= b <= 330
    return (f"📏 Qavat balandligi: {f2(d['H'])} m\n\n" + CHIZIQ + f"✅ <b>Ko‘tarilishlar soni: {n} ta</b>\n📐 Zinapoya balandligi: <b>{fg(round(h, 1))} mm</b>\n📐 Zinapoya eni: <b>{b} mm</b>\n"
            f"📏 Bir marshli bo‘lsa, uzunligi: {f2(yur / 1000)} m\n📏 Ikki marshli bo‘lsa, har marsh: ≈ {f2((math.ceil(n / 2) - 1) * b / 1000)} m + maydoncha\n↗️ Qiyaligi: {f0(bur)}°\n"
            f"🧮 2h + b = {fg(round(2 * h + b))} mm (qulay oraliq 600–640)\n\n" + ("👍 Zina qulay." if ok else "⚠️ Zina tik yoki noqulay chiqdi, balandlikni kichikroq tanlab ko‘ring.") +
            "\n\nℹ️ Evakuatsiya zinalari uchun talabni «📚 SHNQ / QMQ» bo‘limidan tekshiring.")


def masshtab(d):
    m = d["m"]
    if d["s"].startswith("🏠"):
        return f"Haqiqiy o‘lcham: {f2(d['x'])} m, masshtab 1:{m}\n\n✅ <b>Chizmada: {fg(round(d['x'] * 1000 / m, 2))} mm</b>"
    return f"Chizmada: {fg(round(d['x'] * 1000, 2))} mm, masshtab 1:{m}\n\n✅ <b>Haqiqiy o‘lcham: {f2(d['x'] * m)} m</b>"


# ------------------------------------------------------------ armatura
kgm = lambda dm: dm * dm / 162
ARM_IZOH = "\n\n⚠️ Bu material miqdori hisobi. Ustma-ust ulash (naxlyost) kirmagan. Diametr, qadam va sonini konstruktor yuk hisobiga ko‘ra belgilaydi."


def _yakun(qism):
    m = sum(q[2] for q in qism)
    kg = sum(q[2] * kgm(q[1]) for q in qism)
    t = "".join(f"🔹 <b>{n}, Ø{dm}</b>\n{iz}\nJami: {f2(L)} m, {f2(L * kgm(dm))} kg\n\n" for n, dm, L, iz in qism)
    return t + CHIZIQ + f"Sof: {f2(m)} m, {f2(kg)} kg\n✅ <b>5% zaxira bilan: {f2(m * 1.05)} m, {f2(kg * 1.05)} kg</b>" + ARM_IZOH


def _tor(L, B, him, dm1, q1, dm2, q2, qav=1, nom=("Asosiy", "Ko‘ndalang")):
    a, b = L * 1000 - 2 * him, B * 1000 - 2 * him
    if a <= 0 or b <= 0:
        raise Xato("Himoya qatlami konstruksiya o‘lchamiga nisbatan juda katta.")
    n1, n2 = (math.ceil(b / q1) + 1) * qav, (math.ceil(a / q2) + 1) * qav
    return _yakun([(nom[0], dm1, n1 * a / 1000, f"{n1} dona × {f2(a / 1000)} m, qadam {fg(q1)} mm"), (nom[1], dm2, n2 * b / 1000, f"{n2} dona × {f2(b / 1000)} m, qadam {fg(q2)} mm")])


def plita(d):
    return f"📐 Plita: {f2(d['L'])} × {f2(d['B'])} m, himoya {fg(d['him'])} mm, {d['qav']} qavat to‘r\n\n" + _tor(d["L"], d["B"], d["him"], d["d1"], d["q1"], d["d2"], d["q2"], d["qav"])


def devor_arm(d):
    return f"🧱 Devor: {f2(d['L'])} × {f2(d['B'])} m, himoya {fg(d['him'])} mm, {d['qav']} qator to‘r\n\n" + _tor(d["L"], d["B"], d["him"], d["d1"], d["q1"], d["d2"], d["q2"], d["qav"], ("Gorizontal", "Vertikal"))


def setka(d):
    return f"🕸 Setka: {f2(d['L'])} × {f2(d['B'])} m\n\n" + _tor(d["L"], d["B"], d["him"], d["d1"], d["q1"], d["d1"], d["q1"], 1, ("1-yo‘nalish", "2-yo‘nalish"))


def karkas(d):
    a, b, h = d["L"] * 1000 - 2 * d["him"], d["B"] * 1000 - 2 * d["him"], d["H"] * 1000 - 2 * d["him"]
    if min(a, b, h) <= 0:
        raise Xato("Himoya qatlami konstruksiya o‘lchamiga nisbatan juda katta.")
    n = d["n"]
    x = math.ceil(a / d["q2"]) + 1
    lx = (2 * (b + h) + 20 * d["d2"]) / 1000
    return (f"📐 O‘lcham: {f2(d['L'])} × {f2(d['B'])} × {f2(d['H'])} m, {n} dona, himoya {fg(d['him'])} mm\n\n" +
            _yakun([("Bo‘ylama", d["d1"], d["nb"] * a / 1000 * n, f"{d['nb']} dona × {f2(a / 1000)} m" + (f" × {n}" if n > 1 else "")),
                    ("Xomut", d["d2"], x * lx * n, f"{x} dona × {f2(lx)} m (ilgaklari bilan)" + (f" × {n}" if n > 1 else "") + f", qadam {fg(d['q2'])} mm")]))


QAV = {"1 qavat": 1, "2 qavat": 2}
_KAR = lambda a, b, c: [M("L", f"📏 {a}\nMasalan: 6 m"), M("B", f"📐 {b}\nMasalan: 400 mm"), M("H", f"📐 {c}\nMasalan: 400 mm"), H(),
                        D("d1", "🔩 Bo‘ylama armatura diametri:"), N("nb", "🔢 Kesimda nechta bo‘ylama sterjen?", tug=[["4", "6", "8"], ["10", "12"]]),
                        D("d2", "🔗 Xomut diametri:"), Q("q2", "📏 Xomut qadami:"), N("n", "🔢 Bunday elementdan nechta?", tug=[["1", "2", "4"]])]
ARM = {
    "🏠 Plita": ([M("L", "📏 Plita uzunligi:\nMasalan: 6 m"), M("B", "📐 Plita eni:\nMasalan: 4 m"), H(), T("qav", "🕸 To‘r necha qavat?", QAV), D("d1", "🔩 Asosiy armatura diametri:"), Q("q1", "📏 Asosiy armatura qadami:"),
                  D("d2", "🔩 Ko‘ndalang armatura diametri:"), Q("q2", "📏 Ko‘ndalang armatura qadami:")], plita),
    "🏗 Poydevor": (_KAR("Poydevor (lenta) uzunligi:", "Eni:", "Balandligi:"), karkas),
    "📐 To‘sin": (_KAR("To‘sin uzunligi:", "Kesim eni:", "Kesim balandligi:"), karkas),
    "🏛 Ustun": (_KAR("Ustun balandligi:", "Kesim eni:", "Kesim bo‘yi:"), karkas),
    "🧱 Devor": ([M("L", "📏 Devor uzunligi:\nMasalan: 6 m"), M("B", "📐 Devor balandligi:\nMasalan: 3 m"), H(), T("qav", "🕸 To‘r necha qator?", QAV), D("d1", "🔩 Gorizontal armatura diametri:"), Q("q1", "📏 Gorizontal qadam:"),
                  D("d2", "🔩 Vertikal armatura diametri:"), Q("q2", "📏 Vertikal qadam:")], devor_arm),
    "🕸 Setka": ([M("L", "📏 Setka uzunligi:\nMasalan: 6 m"), M("B", "📐 Setka eni:\nMasalan: 2 m"), H(), D("d1", "🔩 Diametri:"), Q("q1", "📏 Katak qadami:")], setka),
}
HIS = {
    "🧱 G‘isht": (DEVOR + [O3("o", "📦 G‘isht o‘lchamini tanlang:", [(250, 120, 65), (250, 120, 88), (250, 120, 138)]), T("q", "🧱 Devor qalinligi:", ["0.5 g‘isht", "1 g‘isht", "1.5 g‘isht", "2 g‘isht"])], gisht),
    "🟫 Gazoblok": (DEVOR + [O3("o", BLOK_T, [(625, 250, x) for x in (100, 125, 150, 200, 250, 300, 350, 400)])], blok("gazoblok", (2, 2), "yelim choki 2 mm")),
    "🟨 Penoblok": (DEVOR + [O3("o", BLOK_T, [(600, 300, x) for x in (100, 150, 200, 300)])], blok("penoblok", (3, 3), "choki 3 mm")),
    "🧱 Keramoblok": (DEVOR + [O3("o", BLOK_T, [(250, 219, 380), (250, 219, 510), (250, 219, 250), (380, 219, 250)])], blok("keramoblok", (0, 12), "gorizontal choki 12 mm")),
    "🟪 Shlakoblok": (DEVOR + [O3("o", BLOK_T, [(390, 188, 190), (390, 188, 90)])], blok("shlakoblok", (10, 12), "choki 10–12 mm")),
    "🧱 Beton": ([T("s", "🏗 Nima quyasiz?", list(BT)), M("a", lambda d: f"📏 {BT[d['s']][0].capitalize()}:\nMasalan: 6 m"), M("b", lambda d: f"📐 {BT[d['s']][1].capitalize()}:\nMasalan: 400 mm yoki 4 m"),
                  M("c", lambda d: f"📐 {BT[d['s']][2].capitalize()}:\nMasalan: 200 mm"), N("n", "🔢 Nechta?", tug=[["1", "2", "4"]])], beton),
    "📐 Maydon": ([T("s", "Shaklni tanlang:", ["⬛ To‘rtburchak", "🔺 Uchburchak", "⚪ Doira", "⏢ Trapetsiya"]),
                   M("a", lambda d: {"⚪ Doira": "Diametri:", "⬛ To‘rtburchak": "Uzunligi:", "🔺 Uchburchak": "1-tomoni:"}.get(d["s"], "Pastki asosi:") + "\nMasalan: 5 m"),
                   M("b", lambda d: {"⬛ To‘rtburchak": "Eni:", "🔺 Uchburchak": "2-tomoni:"}.get(d["s"], "Yuqori asosi:") + "\nMasalan: 4 m", agar=lambda d: d["s"] != "⚪ Doira"),
                   M("c", lambda d: "3-tomoni:\nMasalan: 3 m" if d["s"] == "🔺 Uchburchak" else "Balandligi:\nMasalan: 3 m", agar=lambda d: d["s"] in ("🔺 Uchburchak", "⏢ Trapetsiya"))], maydon),
    "📦 Hajm": ([T("s", "Shaklni tanlang:", ["📦 To‘g‘ri burchakli", "🛢 Silindr"]), M("a", lambda d: ("Diametri:" if d["s"] == "🛢 Silindr" else "Uzunligi:") + "\nMasalan: 3 m"),
                 M("b", "Eni:\nMasalan: 2 m", agar=lambda d: d["s"] != "🛢 Silindr"), M("c", "Balandligi:\nMasalan: 1,5 m")], hajm),
    "🎨 Bo‘yoq": (DEVOR + [N("qat", "🎨 Necha qatlam bo‘yaladi?", tug=[["1", "2", "3"]]), S("sarf", "🪣 1 m² ga bir qatlam sarfi (litr). Qadog‘ida yozilgan:", [["0.10", "0.12", "0.15"], ["0.20", "0.25"]])], boyoq),
    "🪜 Zina": ([M("H", "📏 Qavat balandligini kiriting (poldan polgacha).\nMasalan: 3,3 m"), S("h", "📐 Bitta zinapoya balandligi (mm):", [["150", "160", "165"], ["170", "175"]])], zina),
    "📏 Masshtab": ([T("s", "Nimani topamiz?", ["🏠 Haqiqiydan chizmaga", "📄 Chizmadan haqiqiyga"]), T("m", "Masshtabni tanlang:", {f"1:{x}": x for x in (10, 20, 25, 50, 100, 200, 500, 1000, 2000)}),
                     dict(k="x", t=lambda d: "Haqiqiy o‘lcham:\nMasalan: 6 m" if d["s"][0] == "🏠" else "Chizmadagi o‘lcham (mm):\nMasalan: 60", tur=None)], masshtab),
}
HAMMA = {**{("h", k): v for k, v in HIS.items()}, **{("a", k): v for k, v in ARM.items()}}
_H = list(HIS)
hmenyu = menyu.kb([_H[i:i + 2] for i in range(0, 10, 2)] + [_H[10:] + ["🔩 Armatura"], [menyu.BOSH]])
amenyu = menyu.kb([list(ARM)[i:i + 2] for i in range(0, 6, 2)] + [[ORTGA, menyu.BOSH]])


async def sora(m, state):
    d = await state.get_data()
    Sv, f = HAMMA[d["g"], d["n"]]
    J = d["j"]
    i = d["i"]
    while i < len(Sv) and Sv[i].get("agar") and not Sv[i]["agar"](J):
        i += 1
    if i < len(Sv):
        await state.update_data(i=i)
        q = Sv[i]
        t = q["t"](J) if callable(q["t"]) else q["t"]
        return await m.answer(t, reply_markup=menyu.kb((q.get("tug") or []) + [[ORTGA, menyu.BOSH]]))
    try:
        t = f(J)
    except Xato as x:
        t = f"❌ {x}"
    baza.amal("Hisob: " + d["n"])
    await state.update_data(i=0, j={}, tamom=True)
    await m.answer(f"<b>{d['n'].upper()} HISOBI</b>\n\n{t}", reply_markup=menyu.kb([[QAYTA], [ORTGA, menyu.BOSH]]))


async def boshla(m, state, g, n):
    await state.set_state(Hisob.savol)
    await state.set_data(dict(g=g, n=n, i=0, j={}, tamom=False))
    await sora(m, state)


async def ochiq(m, state, g="h"):
    await state.clear()
    await state.set_state(Hisob.menyu if g == "h" else Hisob.armatura)
    await m.answer("🧮 <b>Hisoblagich</b>\n\nKerakli hisobni tanlang:" if g == "h" else "🔩 <b>Armatura hisobi</b>\n\nKonstruksiyani tanlang:", reply_markup=hmenyu if g == "h" else amenyu)


@r.message(F.text.in_({"🧮 Hisoblagich", "📐 Hisoblagich"}))
async def _h(m: Message, state: FSMContext):
    await ochiq(m, state)


@r.message(F.text == "🔩 Armatura")
async def _a(m: Message, state: FSMContext):
    await ochiq(m, state, "a")


@r.message(Hisob.armatura, F.text == ORTGA)
async def _aort(m: Message, state: FSMContext):
    await ochiq(m, state)


@r.message(Hisob.armatura, F.text.in_(ARM))
async def _ab(m: Message, state: FSMContext):
    await boshla(m, state, "a", m.text)


@r.message(Hisob.savol, F.text, ~F.text.in_(menyu.ASOSIY), ~F.text.startswith("/"))
async def _s(m: Message, state: FSMContext):
    d = await state.get_data()
    if m.text == ORTGA:
        return await ochiq(m, state, d["g"])
    if m.text == QAYTA:
        return await boshla(m, state, d["g"], d["n"])
    if d.get("tamom"):
        if m.text in HIS and d["g"] == "h":
            return await boshla(m, state, "h", m.text)
        return await m.answer("Yana hisoblash uchun «🔄 Qayta hisoblash» ni bosing.")
    q = HAMMA[d["g"], d["n"]][0][d["i"]]
    J = d["j"]
    try:
        tur = q["tur"] or (lambda s: uzunlik(s, "m" if J["s"][0] == "🏠" else "mm"))
        v = tur(m.text.strip())
    except Xato as x:
        return await m.answer(f"❌ {x}")
    J[q["k"]] = v
    await state.update_data(j=J, i=d["i"] + 1)
    await sora(m, state)


@r.message(F.text.in_(HIS))
async def _hb(m: Message, state: FSMContext):
    await boshla(m, state, "h", m.text)
