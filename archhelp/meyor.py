"""Loyihadan o'qilgan o'lchamlarni ShNQ talablari bilan solishtirish. Bu yerda AI yo'q: son bilan son taqqoslanadi.

Turar joy qoidalari SHNQ 2.08.01-24 dan. Band raqami bazadagi matnga mos kelishini sinov tekshiradi (har bir qoidada band matnidan parcha bor)."""
import re

from .matn import sodda
from .shnq import _c

TJ = "SHNQ 2.08.01-24"
# tur, o'lcham, eng kami (m, m²), band, talab matni, band ichidagi parcha
XONA = [
    ("umumiy", "maydon", 16, 35, "Mehmonxona (umumiy xona) maydoni kamida 16 m²", "umumiy xona (mehmonxona) — 16 m²"),
    ("yotoqxona", "maydon", 8, 35, "Yotoqxona maydoni kamida 8 m² (ikki kishilik 12 m²)", "yotoqxonalar — 8 m²"),
    ("oshxona", "maydon", 8, 35, "Oshxona maydoni kamida 8 m² (bir xonali kvartirada 6 m²)", "ikki va undan ortiq xonali — 8 m²"),
    ("umumiy", "eni", 3, 36, "Mehmonxona eni kamida 3 m", "umumiy xonaning eni esa 3 m"),
    ("yotoqxona", "eni", 2.4, 36, "Yotoqxona eni kamida 2,4 m", "Yotoqxonaning eni 2,4 m"),
    ("oshxona", "eni", 1.7, 39, "Oshxona eni kamida 1,7 m (jihoz ikki tomonda bo‘lsa 2,2 m)", "1,7 m dan, ikki tomonida joylashganda esa 2,2 m"),
    ("dahliz", "eni", 1.4, 40, "Dahliz eni kamida 1,4 m", "Dahlizning eni 1,4 m"),
    ("yolak", "eni", 1.1, 40, "Yashash xonalariga olib boradigan yo‘lak eni kamida 1,1 m (yordamchi xonalarga 0,9 m)", "ichki yo'laklari — 1,1 m"),
    ("hojatxona", "eni", 1.6, 43, "Hojatxona eni kamida 1,6 m", "eni 1,6 m dan"),
    ("sanuzel", "eni", 2.2, 43, "Birlashtirilgan sanuzel eni kamida 2,2 m", "sanuzellarning eni esa 2,2 m"),
    ("umumiy_yolak", "eni", 1.4, 176, "Umumiy yo‘lak eni kamida 1,4 m (uzunligi 40 m dan oshsa 1,6 m)", "40 m gacha bo'lganda — 1,4 m"),
]
UMUMIY = [
    ("xona_balandligi", "Xona balandligi", 2.7, 38, "Yashash xonasi va oshxona balandligi kamida 2,7 m", "kamida 2,7 m"),
    ("tosiq_balandligi", "To‘siq balandligi", 1.2, 180, "Zina, balkon, terrasa to‘siqlari kamida 1,2 m", "1,2 m dan kam bo'lmasligi"),
    ("umumiy_zina_eni", "Umumiy zina eni", 1.05, 179, "Umumiy zina marshi eni kamida 1,05 m (yo‘lakli uyda 1,2 m)", "1,05"),
    ("ichki_zina_eni", "Ichki zina eni", .9, 179, "Kvartira ichidagi zina marshi eni kamida 0,9 m", "0,9 | 1:1,25"),
    ("pandus_eni", "Pandus eni", 1.2, 181, "Pandus eni kamida 1,2 m", "eni 1,2 m dan kam"),
    ("kirish_balandligi", "Kirish poli balandligi", .15, 145, "Kirish xonasi poli trotuardan kamida 0,15 m baland", "0,15 m baland"),
    ("avtoturargoh_balandligi", "Avtoturargoh balandligi", 2.7, 95, "Ichki avtoturargoh balandligi kamida 2,7 m", "2,7 m"),
]
KVARTIRA = {1: 28, 2: 48, 3: 64, 4: 80, 5: 96, 6: 114}      # 34-band, 1-jadval
YASHASH = {"umumiy", "yotoqxona"}

# bino turi: (nomi, asosiy hujjat, qo'shimcha hujjatlar)
BINO = {
    "kvartira": ("🏢 Ko‘p qavatli turar joy", "2.08.01", []),
    "hovli": ("🏡 Hovli uy, kottej", "2.08.01", []),
    "talim": ("🏫 Maktab, bog‘cha, o‘quv binosi", "2.08.06", ["2.07.02"]),
    "tibbiyot": ("🏥 Tibbiyot binosi", "2.08.05", ["2.07.02"]),
    "ishlab": ("🏭 Ishlab chiqarish, ofis", "2.09.02", ["2.07.02"]),
    "turargoh": ("🚗 Avtoturargoh", "2.05.07", ["2.07.02"]),
}


def son(x):
    try:
        x = float(str(x).replace(",", ".").replace("m²", "").replace("m", "").strip())
    except (TypeError, ValueError):
        return None
    return x if 0 < x < 1e6 else None


def f(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def turar_joy(d):
    """O'qilgan ma'lumotdan (dict) natijalar: [dict(holat, joy, bor, talab, kod, band)]. holat: xato | mos | noaniq"""
    N = []

    def qosh(ok, joy, bor, talab, band):
        N.append(dict(holat="noaniq" if ok is None else "mos" if ok else "xato", joy=joy, bor=bor, talab=talab, kod=TJ, band=str(band)))

    X = [x for x in d.get("xonalar") or [] if isinstance(x, dict)]
    yashash = sum(x.get("tur") in YASHASH for x in X)
    for x in X:
        t, joy = x.get("tur"), str(x.get("nom") or x.get("tur") or "xona")[:40]
        S, eni, boyi = son(x.get("maydon")), son(x.get("eni")), son(x.get("boyi"))
        if eni and boyi:
            eni, boyi = min(eni, boyi), max(eni, boyi)
            if S and not .7 < S / (eni * boyi) < 1.15:                       # o'lcham bilan maydon to'g'ri kelmayapti: xato o'qilgan
                qosh(None, joy, f"{f(eni)} × {f(boyi)} m, lekin maydoni {f(S)} m²", "O‘lcham va maydon bir-biriga mos emas, chizmani tekshiring", "")
                continue
            S = S or eni * boyi
        if t in ("yolak", "umumiy_yolak", "dahliz"):
            eni = eni or boyi                                                # yo'lakda bitta o'lcham yozilgan bo'lsa, u eni
        for tur, nima, kam, band, talab, _ in XONA:
            if tur != t:
                continue
            q = S if nima == "maydon" else eni
            if tur == "oshxona" and nima == "maydon" and yashash == 1:
                kam, talab = 6, "Bir xonali kvartirada oshxona maydoni kamida 6 m²"
            if tur == "umumiy" and nima == "maydon" and yashash == 1:
                kam, talab = 14, "Bir xonali kvartirada xona maydoni kamida 14 m²"
            if q is None:
                qosh(None, joy, "o‘lchami yozilmagan", talab, band)
            else:
                qosh(q >= kam - .005, joy, f"{'maydoni' if nima == 'maydon' else 'eni'} {f(q)} {'m²' if nima == 'maydon' else 'm'}", talab, band)
        if t in YASHASH | {"oshxona"}:
            der, ds = x.get("deraza"), son(x.get("deraza_maydon"))
            if der is False:
                qosh(False, joy, "deraza yo‘q", "Yashash xonasi va oshxonada tabiiy yorug‘lik bo‘lishi, deraza yuzasi polning kamida 1/10 qismi bo‘lishi kerak", 326)
            elif ds and S:
                qosh(ds >= S / 10 - .02, joy, f"deraza {f(ds)} m², pol {f(S)} m²", f"Deraza yuzasi polning kamida 1/10 qismi: {f(S / 10)} m²", 326)
        if t in ("hojatxona", "sanuzel"):
            K = [sodda(str(k)) for k in x.get("kirish") or []]
            yomon = [k for k in K if re.search(r"oshxona|kuxn|kitchen|mehmon|umumiy xona|zal|gostin|living", k)]
            if yomon:
                qosh(False, joy, f"eshigi {yomon[0]}ga ochiladi", "Oshxona va yashash xonasidan hojatxonaga bevosita kirish mumkin emas", 46)
            elif K:
                qosh(True, joy, f"kirish: {K[0]}", "Oshxona va yashash xonasidan hojatxonaga bevosita kirish mumkin emas", 46)
            else:
                qosh(None, joy, "eshigi qayerga ochilishi aniqlanmadi", "Oshxona va yashash xonasidan hojatxonaga bevosita kirish mumkin emas", 46)
    U = d.get("umumiy") if isinstance(d.get("umumiy"), dict) else {}
    for k, nom, kam, band, talab, _ in UMUMIY:
        q = son(U.get(k))
        if q is not None:
            qosh(q >= kam - .005, nom, f"{f(q)} m", talab, band)
    q = son(U.get("yuqori_qavat_poli"))
    if q and q >= 13:
        qosh(bool(U.get("lift")), "Umumiy", f"yuqori qavat poli {f(q)} m, lift {'bor' if U.get('lift') else 'ko‘rinmadi'}", "Yuqori qavat poli 13 m va undan baland bo‘lsa lift kerak", 222)
    q = son(U.get("kvartira_maydoni"))
    if q and yashash in KVARTIRA:
        qosh(q >= KVARTIRA[yashash], "Kvartira", f"{yashash} xonali, {f(q)} m²", f"{yashash} xonali kvartira kamida {KVARTIRA[yashash]} m² (ijtimoiy uylar uchun)", 34)
    return N


# ---------------- qolgan bandlar: matni AI ga beriladi, javobi esa shu matn bilan solishtiriladi
_MUHANDIS = re.compile(r"kabel|elektr|quvur|kanalizats|oqova|ventilyats|isitish tizim|qozon|gaz |nasos|signalizats|konditsi|sovutish|kuchlanish|issiqlik punkt|simi\b|armatura|montaj|sprinkler|dispetcher|akt\b|litsenz|loyihalash topshirig'i bilan belgilan")
_SON = re.compile(r"\d+(?:[.,]\d+)?\s*(?:x\s*\d|m²|m2|m\b|sm\b|mm\b|%|foiz|metr)|1:\d")
_KODDA = {str(x[3]) for x in XONA + UMUMIY} | {"34", "46", "222", "326"}


def bandlar(tur, belgi=70_000):
    """Shu bino turi uchun chizmada tekshirsa bo'ladigan bandlar: {id: (kod, band, matn)}"""
    _, asosiy, qoshimcha = BINO[tur]
    R = {}
    for kod in [asosiy, *qoshimcha]:
        h = _c.execute("SELECT id,kod FROM hujjat WHERE ozgartirish=0 AND kod LIKE ? ORDER BY id LIMIT 1", (f"%{kod}%",)).fetchone()
        jami = 0
        for bob, band, m in _c.execute("SELECT bob,band,matn FROM band WHERE hid=? ORDER BY id", (h[0],)) if h else ():
            s = sodda(m)
            if not band or not _SON.search(m) or _MUHANDIS.search(s) or (kod == "2.08.01" and (band in _KODDA or re.match(r"(1|2|5|6|7|10|12|13)-bob|\d+-ILOVA", bob or ""))):
                continue
            m = re.sub(r"\n?Oldingi tahrirga qarang\.?|\([^()]*buyrug[^()]*\)", "", m).strip()[:900]
            jami += len(m)
            if jami > belgi // (1 if kod == asosiy else 3):
                break
            R[f"K{len(R) + 1}"] = (h[1], band, m)
    return R


def sonlar(m):
    return {round(float(x.replace(",", ".")), 3) for x in re.findall(r"\d+(?:[.,]\d+)?", m)}


def _zich(s):
    return re.sub(r"[^\w,:/]+", "", re.sub(r"(?<=\d)\.(?=\d)", ",", sodda(s)))


def yozilgan(a, S):
    """a (metr) chizmadagi sonlar orasida bormi: 0.8, 80 yoki 800 ko'rinishida, qiyalik bo'lsa 1:8."""
    return any(abs(a * k - s) <= .0051 * k ** .5 for s in S for k in (1, 100, 1000)) or a < 1 and any(s > 1 and abs(a - 1 / s) < .002 for s in S)


def tozala(k, S):
    """AI o'qigan, lekin chizma yozuvlarida umuman yo'q sonlar olib tashlanadi: ular o'ylab topilgan yoki xato o'qilgan."""
    for x in k.get("xonalar") or []:
        if isinstance(x, dict):
            for q in ("maydon", "eni", "boyi", "deraza_maydon", "eshik_eni"):
                if son(x.get(q)) and not yozilgan(son(x[q]), S):
                    x[q] = None
    U = k.get("umumiy")
    for q in U if isinstance(U, dict) else ():
        if q not in ("qavatlar", "lift") and son(U[q]) and not yozilgan(son(U[q]), S):
            U[q] = None


def ai_natija(J, B, xonalar=(), S=None):
    """AI topganlaridan faqat isbotlanadiganlari: iqtibosi ShNQ matnida so'zma-so'z bor, talab soni o'sha iqtibosda yozilgan, taqqoslashni esa kod qiladi."""
    N, zich = {}, {i: _zich(m) for i, (_, _, m) in B.items()}
    for x in J if isinstance(J, list) else []:
        if not isinstance(x, dict):
            continue
        a, b = son(next((v for k, v in x.items() if str(k).startswith("loyiha")), None)), son(x.get("talab_son"))
        belgi, iq = str(x.get("belgi") or "")[:2], " ".join(str(x.get("iqtibos") or "").split()).strip(' "«».…')
        joy, nima, bir = str(x.get("joy") or "Umumiy")[:50], str(x.get("nima") or "")[:60], str(x.get("birlik") or "m")[:8]
        z = _zich(iq)
        if a is None or b is None or S and not yozilgan(a, S) or belgi not in (">=", "<=") or not 15 <= len(iq) <= 400 or len(z) < 12:
            continue
        i = str(x.get("id")).strip("[] ")
        i = i if z in zich.get(i, "") else next((k for k, m in zich.items() if z in m), None)      # AI raqamni adashtirsa ham, band iqtibosidan topiladi
        if i is None:
            continue
        Q, nisbat = sonlar(iq), a < 1 and b < 1 and "1:" in iq
        if not any(abs(b * k - s) < .002 for s in Q for k in (1, 100, 1000)) and not (nisbat and any(abs(b - 1 / s) < .002 for s in Q if s > 1)):
            continue
        if sodda(joy) in xonalar and re.search(r"\beni|kengli|maydon|baland|deraza", sodda(nima)):      # xona o'lchamlarini yuqorida kod tekshirgan
            continue
        kod, band, _ = B[i]
        if (band, a, b) in N:                                              # bir xil topilma bir necha xonada
            if joy not in N[band, a, b]["joylar"]:
                N[band, a, b]["joylar"].append(joy)
            continue
        c = min(.005, b * .01)
        qiymat = f"1:{f(1 / a)}" if nisbat else f"{f(a)} {bir}"
        N[band, a, b] = dict(holat="mos" if (a >= b - c if belgi == ">=" else a <= b + c) else "xato", joylar=[joy], bor=f"{nima} {qiymat}".strip(), talab=f"«{iq[:260]}»", kod=kod, band=band, ai=True)
    for x in N.values():
        q = x.pop("joylar")
        x["joy"] = ", ".join(q[:3]) + (" ..." if len(q) > 3 else "")
    return list(N.values())
