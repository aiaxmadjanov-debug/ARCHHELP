"""Revit va AutoCAD bilim bazasi: ro'yxat, sahifalash, qidiruv, batafsil ma'lumot."""
import difflib
from functools import partial
from html import escape
from urllib.parse import quote_plus

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from knowledge.autocad_commands import AUTOCAD_COMMANDS
from knowledge.autocad_errors import AUTOCAD_ERRORS
from knowledge.autocad_settings import AUTOCAD_SETTINGS
from knowledge.autocad_tips import AUTOCAD_TIPS
from knowledge.revit_dimensions_qosh import REVIT_DIMENSIONS
from knowledge.revit_errors import REVIT_ERRORS
from knowledge.revit_families import REVIT_FAMILIES
from knowledge.revit_installation import REVIT_INSTALLATION
from knowledge.revit_tips import REVIT_TIPS
from knowledge.revit_tools import REVIT_TOOLS

from . import ai, baza, menyu, shnq, til
from .matn import bolak, sodda

e = partial(escape, quote=False)
r = Router()
SAHIFA = 12
OLDIN, KEYIN = "◀️ Oldingi", "Keyingi ▶️"


class Bilim(StatesGroup):
    royxat = State()


# tugma matni: (belgi, ma'lumot, qaytish menyusi, YouTube qidiruv so'zi)
BOLIM = {
    "❌ Revit xatolari": ("❌", REVIT_ERRORS, menyu.revit, "Revit {} error fix"),
    "⚙️ Revit o‘rnatish": ("⚙️", REVIT_INSTALLATION, menyu.revit, "Revit {}"),
    "💡 Revit maslahatlari": ("💡", REVIT_TIPS, menyu.revit, None),
    "🔧 Revit Tools": ("🔧", REVIT_TOOLS, menyu.revit, "Revit {} tool tutorial"),
    "🧩 Revit Families": ("🧩", REVIT_FAMILIES, menyu.revit, None),
    "📏 Revit o‘lchamlar": ("📏", REVIT_DIMENSIONS, menyu.revit, None),
    "🛠️ AutoCAD buyruqlari": ("🔹", AUTOCAD_COMMANDS, menyu.autocad, "AutoCAD {} command tutorial"),
    "❌ AutoCAD xatolari": ("🔴", AUTOCAD_ERRORS, menyu.autocad, "AutoCAD {} fix"),
    "💡 AutoCAD maslahatlari": ("🔸", AUTOCAD_TIPS, menyu.autocad, None),
    "📐 AutoCAD sozlamalari": ("🔘", AUTOCAD_SETTINGS, menyu.autocad, None),
}
QISQA = {"🛠️ AutoCAD buyruqlari", "🔧 Revit Tools", "📏 Revit o‘lchamlar"}
SARLAVHA = dict(kategoriya="📂 Kategoriya", shortcut="⚡ Qisqa buyruq", buyruq="⌨️ Buyruq", vazifasi="📖 Vazifasi", tushuntirish="📚 Tushuntirish",
                sabab="🔴 Sabab", yechim="🛠 Yechim", ishlatish="⌨️ Ishlatish", tavsiya="✅ Tavsiya", qadamlar="🪜 Qadamlar", misol="📌 Misol",
                arxitektura="🏗 Arxitekturada", foyda="🎯 Foydasi", maslahat="💡 Maslahat", parametr="📐 Parametr", qollanish="🏢 Qo‘llanishi",
                hujjat="📚 Hujjat", band="🔖 Band", izoh="📋 Izoh")


def yoqlar(bolim, nom):
    """Lug'atda tarjimasi yo'q qatorlar."""
    v = BOLIM[bolim][1][nom]
    if til.TIL.get() == "uz" or bolim in QISQA:
        return []
    return [str(y).strip() for k in SARLAVHA if k in v and k not in ("shortcut", "buyruq", "ishlatish") for y in (v[k] if isinstance(v[k], (list, tuple)) else str(v[k]).split("\n")) if str(y).strip() and not til.bormi(str(y))]


def batafsil(bolim, nom, tj=None):
    tj = tj or {}
    belgi, d, _, yt = BOLIM[bolim]
    v = d[nom]
    t = [f"{belgi} <b>{e(nom)}</b>"]
    if v.get("qiymat") is not None:
        q = v["qiymat"]
        t.append(f"📏 <b>Qiymat:</b> {e(str(q).replace('.', ',') if isinstance(q, float) else str(q))} {e(v.get('birlik') or '')} ({e(v.get('chegara') or '-')})")
    chet, uzb = til.TIL.get() != "uz", False
    for k, s in SARLAVHA.items():
        x = v.get(k)
        if not x:
            continue
        if chet and k not in ("shortcut", "buyruq", "ishlatish", "hujjat", "band", "kategoriya"):
            x = [tj.get(str(y).strip(), y) for y in x] if isinstance(x, (list, tuple)) else "\n".join(tj.get(y.strip(), y) for y in str(x).split("\n"))
            if not all(til.bormi(str(y)) or str(y).strip() in tj.values() for y in (x if isinstance(x, (list, tuple)) else str(x).split("\n"))):
                if bolim in QISQA:                          # asosiy ma'lumot tarjima qilingan, qo'shimcha o'zbekcha izoh chiqmaydi
                    continue
                uzb = True
        if isinstance(x, (list, tuple)):
            x = "\n".join((f"{i}. {y}" if k in ("yechim", "qadamlar") else f"• {y}") for i, y in enumerate(x, 1))
        t.append(f"<b>{s}:</b>\n{e(str(x))}")
    if uzb:
        t.append("ℹ️ Bu bo‘limning batafsil matni hozircha o‘zbekcha.")
    tug = []
    if yt:
        q = nom if nom.lower().startswith(("revit", "autocad", "autodesk")) else yt.split()[0] + " " + nom
        tug.append([InlineKeyboardButton(text="▶️ YouTube’da ko‘rish", url="https://www.youtube.com/results?search_query=" + quote_plus(q + yt.split("{}")[1]))])
    if "hujjat" in v:
        matn, url = shnq.band(v["hujjat"], v.get("band"))
        if matn:
            t.append(f"📜 <b>Band matni:</b>\n<i>{e(matn[:900] + (' …' if len(matn) > 900 else ''))}</i>")
        url = url or v.get("manba") or "https://lex.uz/"
        tug.append([InlineKeyboardButton(text="🔗 Rasmiy matn (Lex.uz)" if len(url) > 16 else "🔗 Lex.uz’dan qidirish", url=url)])
    return "\n\n".join(t), InlineKeyboardMarkup(inline_keyboard=tug) if tug else None


def kategoriyalar():
    return list(dict.fromkeys(v["kategoriya"] for v in REVIT_DIMENSIONS.values()))


def nomlar(bolim, kat=None):
    d = BOLIM[bolim][1]
    if bolim == "📏 Revit o‘lchamlar":
        return [k for k, v in d.items() if v["kategoriya"] == kat] if kat else []
    return list(d)


_IND = {b: {k: sodda(k + " " + str(v.get("shortcut", "")) + " " + str(v.get("parametr", "")) + " " + str(v.get("kategoriya", ""))) for k, v in x[1].items()} for b, x in BOLIM.items()}
_TOLIQ = {b: {k: sodda(" ".join(map(str, v.values()))) for k, v in x[1].items()} for b, x in BOLIM.items()}


def qidir(savol, bolimlar=None, n=10):
    """Nom bo'yicha, keyin ichki matn bo'yicha, oxirida o'xshash yozilishi bo'yicha qidiradi."""
    q = sodda(savol)
    soz = [w for w in q.split() if len(w) > 1]
    if not soz:
        return []
    R = []
    for b in bolimlar or BOLIM:
        for k, t in _IND[b].items():
            ks = sodda(k)
            ball = 100 if ks == q else 0
            w2 = t.split()
            m = sum(any(w == y for y in w2) * 1.0 or any(y.startswith(w) or (len(w) > 4 and w.startswith(y) and len(y) > 3) for y in w2) * .7 for w in soz)
            ball += 40 * m / len(soz)
            ball += 9 * sum(w in _TOLIQ[b][k] for w in soz) / len(soz)
            if ball < 30:
                ball += 22 * max(0, difflib.SequenceMatcher(None, q, ks).ratio() - .55) / .45
            if ball >= 9:
                R.append((ball, b, k))
    R.sort(key=lambda x: -x[0])
    return [(b, k) for s, b, k in R[:n] if s >= R[0][0] * .45]


def tugma(bolim, nom):
    return f"{BOLIM[bolim][0]} {nom}"


TESKARI = {tugma(b, k): (b, k) for b, x in BOLIM.items() for k in x[1]}


til.teskari_qosh(list(TESKARI) + [f"📂 {x}" for x in dict.fromkeys(v["kategoriya"] for v in REVIT_DIMENSIONS.values())])


async def royxat(m, state, bolim, p=0, kat=None):
    if bolim == "📏 Revit o‘lchamlar" and not kat:
        K = kategoriyalar()
        await state.update_data(b=bolim, p=0, kat=None)
        q = [[f"📂 {x}" for x in K[i:i + 2]] for i in range(0, len(K), 2)]
        return await m.answer(f"<b>{bolim}</b>\n\nJami {len(REVIT_DIMENSIONS)} ta parametr, ShNQ bandlari bilan.\nKategoriyani tanlang:",
                              reply_markup=menyu.kb(q + [[menyu.ORQAGA, menyu.BOSH]]))
    N = nomlar(bolim, kat)
    oxir = (len(N) - 1) // SAHIFA
    p = max(0, min(p, oxir))
    await state.update_data(b=bolim, p=p, kat=kat)
    qisqa = bolim == "🛠️ AutoCAD buyruqlari"
    S = [tugma(bolim, x) for x in N[p * SAHIFA:(p + 1) * SAHIFA]]
    q = [S[i:i + 3] for i in range(0, len(S), 3)] if qisqa else [[x] for x in S]
    nav = [x for x, y in ((OLDIN, p > 0), (KEYIN, p < oxir)) if y]
    t = f"<b>{bolim}</b>" + (f" / {e(kat)}" if kat else "") + f"\n\nJami: {len(N)} ta" + (f", sahifa {p + 1}/{oxir + 1}" if oxir else "")
    if not kat:
        t += "\n\n👇 Tanlang yoki kerakli so‘zni yozing, o‘zim topib beraman."
    await m.answer(t, reply_markup=menyu.kb(q + ([nav] if nav else []) + [[menyu.ORQAGA, menyu.BOSH]], "So‘z yozib qidiring"))


async def korsat(m, bolim, nom):
    L = yoqlar(bolim, nom)
    if L and ai.BOR:
        await m.bot.send_chat_action(m.chat.id, "typing")
    t, k = batafsil(bolim, nom, await ai.tarjima(L, til.TIL.get()) if L else None)
    B = bolak(t)
    for i, x in enumerate(B):
        await m.answer(x, reply_markup=k if i == len(B) - 1 else None, disable_web_page_preview=True)


@r.message(F.text == "🏗 Revit")
async def _revit(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("🏗 <b>Revit bo‘limi</b>\n\nKerakli bo‘limni tanlang:", reply_markup=menyu.revit)


@r.message(F.text.in_({"📐 AutoCAD", "🔧 AutoCAD"}))
async def _acad(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("📐 <b>AutoCAD bo‘limi</b>\n\nKerakli bo‘limni tanlang:", reply_markup=menyu.autocad)


@r.message(F.text.in_(BOLIM))
async def _bolim(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Bilim.royxat)
    baza.amal(m.text)
    await royxat(m, state, m.text)


@r.message(F.text.in_(TESKARI))
async def _batafsil(m: Message):
    await korsat(m, *TESKARI[m.text])


@r.message(Bilim.royxat, F.text, ~F.text.in_(menyu.ASOSIY), ~F.text.startswith("/"))
async def _ichida(m: Message, state: FSMContext):
    d = await state.get_data()
    b, p, kat = d["b"], d.get("p", 0), d.get("kat")
    if m.text == menyu.ORQAGA:
        if kat:
            return await royxat(m, state, b)
        await state.clear()
        return await m.answer("Kerakli bo‘limni tanlang:", reply_markup=BOLIM[b][2])
    if m.text in (OLDIN, KEYIN):
        return await royxat(m, state, b, p + (1 if m.text == KEYIN else -1), kat)
    if m.text.startswith("📂 ") and m.text[2:] in kategoriyalar():
        return await royxat(m, state, b, 0, m.text[2:])
    R = qidir(m.text, [b]) or qidir(til.savol(m.text), [b])
    if not R:
        return await m.answer("🔎 Bu bo‘limda topilmadi. Boshqacha yozib ko‘ring yoki ro‘yxatdan tanlang.")
    if len(R) == 1:
        return await korsat(m, *R[0])
    await m.answer(f"🔎 Topildi: {len(R)} ta. Tanlang:", reply_markup=menyu.kb([[tugma(*x)] for x in R] + [[menyu.ORQAGA, menyu.BOSH]]))
