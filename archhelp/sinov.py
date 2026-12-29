"""Arxitektura testi: savollar faqat ShNQ bandlaridan, har javobda bandning asl matni ko'rsatiladi.

Uch xil savol:
  a  tarjima/savol.txt      uch tilda yozilgan savollar
  v  shu savollardan        "loyihada shuncha olingan, ShNQ ga mosmi?"
  k  tarjima/savol_uz.txt   band matnida qiymati yashirilgan savollar (o'zbekcha; AI ulansa, boshqa tillarga o'girib beradi)
Rasmlar: rasm/<nom>.png, "_0" bilan tugagani "?" belgisiz varianti."""
import hashlib
import random
import re
from functools import partial
from html import escape
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import ai, baza, menyu, shnq, til

e = partial(escape, quote=False)
r = Router()
SONI = 10
MAVZU = {"🔀 Aralash": "", "🏠 Turar joy": "TJ", "🪜 Zina va yo‘laklar": "ZE", "🏫 Maktab va bog‘cha": "TA", "♿ Inklyuziv dizayn": "IN", "🗺 Shaharsozlik": "SH", "🅿️ Parking va tom": "PT", "🏭 Tibbiyot, sanoat, ombor": "IS", "🏗 Konstruksiya va tizimlar": "KM"}
_M = list(MAVZU)
NATIJA, YANA = "🏆 Natijalarim", "🔁 Yana test"
MOS = ["✅ Mos", "❌ Mos emas"]
_P = Path(__file__).parent
RASM = _P.parent / "rasm"
BOSH = "____"


def _oqi():
    q = lambda f: [l.split("¦") for l in (_P / "tarjima" / f).read_text(encoding="utf-8").splitlines() if l.strip()]
    S = [dict(x="a", t=t, kod="SHNQ " + k, band=b, uz=u, ru=ru, en=en, v=v.split(";"), r=ra) for t, k, b, u, ru, en, v, ra in q("savol.txt")]
    V = []
    for i, s in enumerate(S):
        m = [re.fullmatch(r"(\d+(?:,\d+)?) (m|m²|mm|%)", y) for y in s["v"]]
        katta = re.search(r"ko‘pi bilan|eng katta", s["uz"])
        if not all(m) or not (katta or "kamida" in s["uz"]):
            continue
        son = [float(y[1].replace(",", ".")) for y in m]
        mos = [y for y, z in zip(s["v"][1:], son[1:]) if (z < son[0] if katta else z > son[0])]
        nomos = [y for y in s["v"][1:] if y not in mos]
        ok = (len(V) % 2 == 0 and bool(mos)) or not nomos
        V.append(dict(s, x="v", o=(mos if ok else nomos)[-1 if katta == ok else 0], v=MOS if ok else MOS[::-1], tog=s["v"][0]))
    K = [dict(x="k", t=t, kod="SHNQ " + k, band=b, g=g, v=[f"{y} {bir}" if bir else y for y in v.split(";")], r=ra) for t, k, b, g, v, bir, ra in q("savol_uz.txt")]
    for s in S + V + K:
        s["id"] = hashlib.md5((s["x"] + s["kod"] + s["band"] + s.get("uz", s.get("g", "")) + s["v"][0]).encode()).hexdigest()[:8]
    return S + V + K


SAVOL = _oqi()


class Sinov(StatesGroup):
    mavzu = State()


def havza(mavzu=""):
    """Foydalanuvchi tilida beriladigan savollar."""
    hamma = til.TIL.get() == "uz" or ai.BOR
    return [i for i, q in enumerate(SAVOL) if (not MAVZU.get(mavzu) or q["t"] == MAVZU[mavzu]) and (hamma or q["x"] != "k")]


def mkb():
    M = [x for x in _M[1:] if havza(x)]
    return menyu.kb([_M[:1], ["☀️ Kun savoli", "⚔️ Bellashuv"]] + [M[i:i + 2] for i in range(0, len(M), 2)] + [["🏅 Haftalik reyting", NATIJA], ["🎓 Sertifikatlarim", menyu.BOSH]])


def _v(s):
    t = til.TIL.get()
    return s if t == "uz" else til.bolak(s, t) or til._birlik(s, t)


def _matn(q, tj, javob=None):
    """Savol matni; javob berilsa, bo'sh joy to'ldirilgan holda."""
    if q["x"] == "k":
        a, z = tj.split(BOSH, 1) if tj else q["g"].split("{}", 1)
        son = q["v"][0].split(" ")[0]
        ich = f"<b>{e(son)}</b>" if javob else "<b>[ ? ]</b>"
        s = f"{e(a)}{ich}{e(z)}"
        return f"<i>{s}</i>" if javob else f"📖 {q['kod']} «{e(shnq.nomi(q['kod']))}»\n✏️ Bo‘sh joyga qaysi qiymat to‘g‘ri keladi?\n\n{s}"
    s = f"<b>{e(q[til.TIL.get()])}</b>"
    if q["x"] == "v":
        s += f"\n\n🏗 Loyihada bu o‘lcham <b>{e(_v(q['o']))}</b> qabul qilingan. ShNQ talabiga mosmi?"
    return s


def _bosh(d, javob=None):
    q = SAVOL[d["q"][d["i"]]]
    return q, f"📝 <b>{e(d['m'])}</b>  •  savol {d['i'] + 1}/{len(d['q'])}\n\n" + _matn(q, d["tj"].get(q["id"]), javob)


async def savol_ber(m, d):
    q, t = _bosh(d)
    V = [IB(text=_v(q["v"][j]), callback_data=f"t:{d['s']}:{d['i']}:{j}") for j in d["o"][d["i"]]]
    await rasmli(m, q, t, InlineKeyboardMarkup(inline_keyboard=[V[:2], V[2:]] if V[2:] else [V]))


def tartib(q):
    return random.sample(range(4), 4) if len(q["v"]) > 2 else ([0, 1] if q["v"][0] == MOS[0] else [1, 0])


async def rasmli(m, q, t, kb):
    fid = baza.rasm_ol(q["r"])
    for f in ([fid] if fid else []) + [FSInputFile(RASM / f"{q['r']}.png")]:
        try:
            x = await m.answer_photo(f, caption=t, reply_markup=kb)
            if x.photo and not isinstance(f, str):
                baza.rasm_yoz(q["r"], x.photo[-1].file_id)
            return
        except Exception as x:
            ai.logging.warning("Rasm yuborilmadi (%s): %s", q["r"], x)
    await m.answer(t, reply_markup=kb)


async def boshla(m, state, mavzu, uid):
    H = havza(mavzu)
    kor = baza.savol_korilgan(uid)
    yangi = [i for i in H if SAVOL[i]["id"] not in kor]           # oldin tushmagan savollar birinchi
    n = min(SONI, len(H))
    if len(yangi) < n:
        baza.savol_unut(uid, [SAVOL[i]["id"] for i in H])         # hammasi ko'rilgan: boshidan
        yangi += random.sample([i for i in H if i not in yangi], n - len(yangi))
    q = random.sample(yangi, n)
    tj, t = {}, til.TIL.get()
    if t != "uz":                                                 # matnli savollarni AI tarjima qiladi, bo'lmasa o'rniga tayyor savol tushadi
        g = {SAVOL[i]["g"].replace("{}", BOSH): i for i in q if SAVOL[i]["x"] == "k"}
        D = await ai.tarjima(list(g), t) if g else {}
        tj = {SAVOL[i]["id"]: D[u] for u, i in g.items() if D.get(u, "").count(BOSH) == 1}
        q = [i for i in q if SAVOL[i]["x"] != "k" or SAVOL[i]["id"] in tj]
        zax = [i for i in H if SAVOL[i]["x"] != "k" and i not in q] or [i for i, s in enumerate(SAVOL) if s["x"] != "k" and i not in q]
        q += random.sample(zax, min(n - len(q), len(zax)))
    await ochish(m, state, mavzu, q, tj)


async def ochish(m, state, mavzu, q, tj=None, duel=None):
    d = dict(m=mavzu, q=q, tj=tj or {}, o=[tartib(SAVOL[i]) for i in q], i=0, ok=0, x=[], javob=False, s=random.randrange(10 ** 6), duel=duel)
    await state.set_state(Sinov.mavzu)
    await state.set_data(d)
    await savol_ber(m, d)


@r.message(F.text == "📝 Arxitektura testi")
async def _kir(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Sinov.mavzu)
    await m.answer(f"📝 <b>Arxitektura testi</b>\n\nSavollar faqat amaldagi ShNQ bandlaridan tuzilgan. Bazada {len(havza())} ta savol bor.\n"
                   "Har testda 10 ta savol. Javobdan keyin to‘g‘ri qiymat, band raqami va asl matni chiqadi.\n\nMavzuni tanlang:", reply_markup=mkb())


@r.message(F.text.in_(MAVZU))
async def _mavzu(m: Message, state: FSMContext):
    baza.amal("Test: " + m.text)
    await boshla(m, state, m.text if havza(m.text) else _M[0], m.from_user.id)


@r.message(F.text == NATIJA)
async def _natija(m: Message):
    h = baza.test_hisob(m.from_user.id)
    if not h:
        return await m.answer("🏆 <b>Natijalarim</b>\n\nHali test ishlamagansiz. Mavzuni tanlab boshlang.", reply_markup=mkb())
    H = {SAVOL[i]["id"] for i in havza()}
    t = (f"🏆 <b>Natijalarim</b>\n\n📝 Ishlangan testlar: {h['soni']}\n🎯 O‘rtacha natija: {h['urta']}%\n🥇 Eng yaxshi natija: {h['eng']}%\n"
         f"👀 Ko‘rgan savollaringiz: {len(H & baza.savol_korilgan(m.from_user.id))} / {len(H)}\n👥 Botdagi o‘rningiz: {h['orin']} / {h['jami']}\n\n")
    await m.answer(t + "\n".join(f"{x}: {a} / {b} ({round(100 * a / b)}%)" for x, a, b in h["mavzu"]), reply_markup=mkb())


async def _holat(c, state):
    """callback 't:sessiya:savol:variant' -> (data, variant); eskirgan tugma bo'lsa None"""
    _, s, i, j = c.data.split(":")
    d = await state.get_data()
    if str(d.get("s")) != s or d.get("i") != int(i):
        await c.answer("Bu test eskirgan. Yangisini boshlang.", show_alert=True)
        return None, None
    return d, j


@r.callback_query(F.data.startswith("t:"))
async def _javob(c: CallbackQuery, state: FSMContext):
    d, j = await _holat(c, state)
    if not d:
        return
    if j == "k":                                                 # keyingi savol yoki yakun
        if not d["javob"]:
            return await c.answer()
        await c.answer()
        try:
            await c.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        if d["i"] + 1 < len(d["q"]):
            d = await state.update_data(i=d["i"] + 1, javob=False)
            return await savol_ber(c.message, d)
        return await _yakun(c, state, d)
    if d["javob"]:
        return await c.answer("Bu savolga javob berilgan.")
    j = int(j)
    q, t = _bosh(d, javob=True)
    ok = j == 0
    await state.update_data(javob=True, ok=d["ok"] + ok, x=d["x"] + ([] if ok else [d["q"][d["i"]]]))
    baza.savol_belgila(c.from_user.id, q["id"])
    await c.answer("✅" if ok else "❌")
    t, url = izoh(t, q, j, f"\n\n📊 Hisob: {d['ok'] + ok} / {d['i'] + 1}")
    oxir = d["i"] + 1 == len(d["q"])
    kb = InlineKeyboardMarkup(inline_keyboard=[[IB(text="🏁 Natijani ko‘rish" if oxir else "➡️ Keyingi savol", callback_data=f"t:{d['s']}:{d['i']}:k")], [IB(text="🔗 Rasmiy matn (Lex.uz)", url=url)]])
    await tahrir(c.message, t, kb)


async def tahrir(m, t, kb):
    if m.photo:
        await m.edit_caption(caption=t, reply_markup=kb)
    else:
        await m.edit_text(t, disable_web_page_preview=True, reply_markup=kb)


def izoh(t, q, j, ox):
    """Javobdan keyingi matn: natija, band va uning asl matni."""
    ok = j == 0
    band, url = shnq.band(q["kod"], q["band"] + "-band")
    t += "\n\n" + (f"✅ <b>To‘g‘ri!</b> {e(_v(q['v'][0]))}" if ok else f"❌ <b>Noto‘g‘ri.</b> Siz tanladingiz: {e(_v(q['v'][j]))}\n✅ To‘g‘ri javob: <b>{e(_v(q['v'][0]))}</b>")
    if q["x"] == "v":
        t += f"\n📐 ShNQ bo‘yicha: <b>{e(_v(q['tog']))}</b>"
    t += f"\n\n🔖 <b>{q['kod']}, {q['band']}-band</b>"
    if q["x"] != "k" and band:                                    # rasm ostidagi matn 1024 belgidan oshmasligi kerak
        joy = 930 - len(re.sub("<[^>]+>", "", til.matn(t + ox)))
        t += f"\n<i>{e(band if len(band) <= joy else band[:joy].rsplit(' ', 1)[0] + ' …')}</i>"
    return t + ox, url


async def _yakun(c, state, d):
    a, b = d["ok"], len(d["q"])
    p = round(100 * a / b)
    baza.test_yoz(c.from_user.id, d["m"], a, b)
    baho = "🥇 A’lo! ShNQ ni juda yaxshi bilasiz." if p >= 90 else "🥈 Yaxshi! Ozgina takrorlash qoldi." if p >= 70 else "🥉 O‘rtacha. Xatolaringizni ko‘rib chiqing." if p >= 50 else "📖 Bu mavzuni qayta o‘qib chiqing, keyin yana urinib ko‘ring."
    await state.update_data(i=-1)
    tug = [[IB(text=YANA, callback_data="tyana")]]
    if d.get("duel"):
        tug = []
    elif p >= 90:
        tug.insert(0, [IB(text="🎓 Sertifikat olish", callback_data=f"sert:{_M.index(d['m'])}")])
    if d["x"]:
        tug.insert(0, [IB(text="❗ Xatolarim", callback_data="txato")])
    await c.message.answer(f"🏁 <b>Test tugadi!</b>\n\nMavzu: {e(d['m'])}\nNatija: <b>{a} / {b}</b> ({p}%)\n\n{baho}", reply_markup=InlineKeyboardMarkup(inline_keyboard=tug) if tug else mkb())
    if d.get("duel"):
        from . import oyin
        await oyin.tugadi(c, d["duel"], a, b)


@r.callback_query(F.data == "tyana")
async def _yana(c: CallbackQuery, state: FSMContext):
    await c.answer()
    m = (await state.get_data()).get("m")
    await boshla(c.message, state, m if m in MAVZU else _M[0], c.from_user.id)


@r.callback_query(F.data == "txato")
async def _xato(c: CallbackQuery, state: FSMContext):
    await c.answer()
    d = await state.get_data()
    if not d.get("x"):
        return await c.message.answer("Bu test eskirgan. Yangisini boshlang.")
    B, s = [], "❗ <b>Xatolaringiz</b>"
    for i, k in enumerate(d["x"], 1):
        q = SAVOL[k]
        tj = d["tj"].get(q["id"])
        x = _matn(q, tj, javob=True) if q["x"] == "k" else e(q[til.TIL.get()])
        y = f"{i}. {x}\n" + (f"✅ To‘g‘ri javob: <b>{e(_v(q.get('tog') or q['v'][0]))}</b>\n" if q["x"] != "k" else "") + f"🔖 <b>{q['kod']}, {q['band']}-band</b>"
        if len(s) + len(y) > 3700:
            B.append(s)
            s = y
        else:
            s += "\n\n" + y
    for x in B + [s]:
        await c.message.answer(x)
