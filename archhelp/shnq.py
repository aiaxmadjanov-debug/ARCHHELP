"""ShNQ / QMQ qidiruvi: hujjatlar matni bo'yicha, band raqami va Lex.uz havolasi bilan."""
import re
import sqlite3
from functools import partial
from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import ai, baza, menyu, til
from .matn import bolak, sodda
from .sozlama import SHNQ_DB

e = partial(escape, quote=False)
r = Router()
_c = sqlite3.connect(SHNQ_DB.as_uri() + "?mode=ro", uri=True, check_same_thread=False)
SONI = _c.execute("SELECT COUNT(*) FROM hujjat WHERE ozgartirish=0").fetchone()[0]


class Shnq(StatesGroup):
    savol = State()


KERAKMAS = set("qachon yo'q bor joiz lozim ruxsat va yoki uchun bilan dan ga ni da bu shu qanday qancha qaysi necha nechta kerak boladi bo'ladi bo'lishi olish mumkin shart kerakmi nima qanaqa "
               "eng kam ko'p minimal maksimal ta metr shnq qmq ayting men menga haqida bo'yicha norma normasi talab talablari o'lchami o'lchamlari o'lcham bino binosi binolar".split())
SINONIM = {"yo'lak": ["yo'lak", "koridor", "dahliz"], "koridor": ["koridor", "yo'lak"], "ofis": ["ofis", "ma'muriy", "idora"], "zina": ["zina"], "zinapoya": ["zina"], "bog'cha": ["bog'cha", "maktabgacha"],
           "parkovka": ["avtoturargoh", "turargoh"], "parking": ["avtoturargoh", "turargoh"], "avtoturargoh": ["avtoturargoh", "turargoh"], "sanuzel": ["sanitariya", "hojatxona"], "hojatxona": ["hojatxona", "sanitariya"],
           "kasalxona": ["shifoxona", "statsionar", "tibbiyot"], "shifoxona": ["shifoxona", "statsionar", "tibbiyot"], "podval": ["yerto'la"], "sex": ["sex", "ishlab chiqarish"], "tsex": ["sex"], "krisha": ["tom"],
           "maktab": ["maktab", "ta'lim", "o'quv"], "sinf": ["sinf", "o'quv"], "uy": ["uy", "turar"], "pandus": ["pandus"], "lift": ["lift"], "oyna": ["deraza"], "kenglik": ["kenglik", "eni", "enli"], "eni": ["eni", "kenglik", "enli"]}
SOHA = [(r"maktab|bog'cha|universitet|litsey|sinf|o'quv|ta'lim", ["2.08.06"]), (r"shifoxona|kasalxona|poliklinika|tibb|palata|statsionar", ["2.08.05"]), (r"turar|kvartira|uy\b|uyda|yotoqxona|xonadon", ["2.08.01"]),
        (r"korxona|sex|tsex|ishlab chiqar|zavod|fabrika|tikuv", ["2.09.02"]), (r"parkovka|parking|turargoh|garaj", ["2.05.07"]), (r"nogiron|pandus|aravacha", ["2.07.02"]), (r"ombor|sklad", ["2.09.03"]), (r"\bbank", ["2.08.16"]),
        (r"seysm|zilzila", ["2.01.06"]), (r"poydevor|zamin|grunt", ["2.02.01"]), (r"\btom\b|tomqoplama|krovlya", ["2.03.10"]), (r"ventilyat|isitish|konditsi", ["2.04.05"]), (r"suv ta|kanalizat|oqova", ["2.04.01"]),
        (r"ko'cha|qizil chiziq|kvartal|mikrorayon|aholi punkt|shahar", ["2.07.01", "2.07.06"]), (r"shovqin", ["2.01.08"])]
QOSH = ["larining", "larida", "lariga", "larini", "laridan", "lardan", "larni", "larga", "larda", "larning", "lari", "lar", "sining", "ining", "sidan", "idan", "siga", "iga", "sida", "ida", "sini", "ini", "ning", "dagi", "dan", "ni", "ga", "da", "ligi", "lagi", "si", "i"]


def ozak(w):
    if w.endswith("lagi"):
        return w[:-2]                                           # yo'lagi -> yo'la
    if w.endswith("ligi"):
        return w[:-2]
    for q in QOSH:
        if w.endswith(q) and len(w) - len(q) >= 3:
            return w[:-len(q)]
    return w


def qidir(savol, n=6):
    s = sodda(savol)
    kod = re.search(r"\b(\d)[.,](\d{2})[.,](\d{2})\b", s)
    soz = [w.strip("'") for w in re.findall(r"[a-z0-9']+", re.sub(r"\d[.,]\d{2}[.,]\d{2}(-\d+)?", " ", s))]
    soz = [w for w in soz if len(w) > 1 and w not in KERAKMAS][:10]
    guruh = []
    for w in dict.fromkeys(soz):
        o = ozak(w)
        v = SINONIM.get(w) or SINONIM.get(o) or SINONIM.get(o + "k") or [o]
        guruh.append(list(dict.fromkeys([ozak(x) if len(x) > 4 else x for x in v] + [o])))
    if not guruh and not kod:
        return []
    fq = " OR ".join('"%s"*' % x.replace('"', "") for g in guruh for x in g) or '"%s"' % kod[0]
    R = _c.execute("""SELECT b.id,b.bob,b.par,b.band,b.matn,h.kod,h.nom,h.url,h.ozgartirish,-bm25(ind,1.0,.6) s FROM ind JOIN band b ON b.id=ind.rowid JOIN hujjat h ON h.id=b.hid
        WHERE ind MATCH ? """ + ("AND h.kod LIKE ?" if kod else "") + " ORDER BY s DESC LIMIT 400", (fq,) + ((f"%{kod[1]}.{kod[2]}.{kod[3]}%",) if kod else ())).fetchall()
    olch = bool(re.search(r"qancha|necha|o'lcham|keng|eni|baland|uzun|maydon|minimal|masofa|qalin|chuqur", s))
    soha = [k for x, k in SOHA if re.search(x, s)]
    J = []
    for x in R:
        m = sodda(x[4])
        t = m + " " + sodda(f"{x[1]} {x[2]} {x[6]}")
        bor = [max((1. if re.search(r"(?<![a-z'])" + re.escape(y), m) else .45 if y in t else 0) for y in g) for g in guruh] or [1]
        ball = x[9] * .12 + 10 * (sum(bor) / len(bor)) ** 2
        if olch and re.search(r"\d+(?:[.,]\d+)?\s*(?:m\b|mm|sm|m2|m²|metr|foiz|%)", m):
            ball += 2.2
        if len(guruh) > 1:                                  # so'zlar bir-biriga yaqin turganmi
            P = [[a.start() for y in g for a in re.finditer(r"(?<![a-z'])" + re.escape(y), m)] for g in guruh]
            P = [p for p in P if p]
            if len(P) > 1:
                d = min(max(min(abs(a - b) for b in p) for p in P[1:]) for a in P[0])
                ball += 3 * max(0, 1 - d / 160)
        if soha:
            ball += 3.5 if any(k in x[5] for q in soha for k in q) else 0
        if x[8]:
            ball -= 1.
        if not x[3]:
            ball -= .8
        J.append((ball, x))
    J.sort(key=lambda a: -a[0])
    return [x for b, x in J[:n] if b >= max(4, J[0][0] * .55)]


def nomi(kod, uz=80):
    n = (_c.execute("SELECT nom FROM hujjat WHERE kod=? AND ozgartirish=0", (kod,)).fetchone() or [""])[0]
    return n if len(n) <= uz else n[:uz].rsplit(" ", 1)[0] + "…"


def band(kod, nomer):
    """Bitta bandning asl matni va hujjat havolasi."""
    h = _c.execute("SELECT id,url FROM hujjat WHERE kod=? AND ozgartirish=0", (kod,)).fetchone()
    if not h:
        return None, None
    n = re.match(r"(\d+)-band", nomer or "")
    k = _c.execute("SELECT matn FROM band WHERE hid=? AND band=? ORDER BY id", (h[0], n[1])).fetchone() if n else None
    return (re.sub(r"\n?Oldingi tahrirga qarang\.?", "", k[0]).strip() if k else None), h[1]


def parcha(x, savol, uz=900):
    m = x[4]
    if len(m) > uz:                                         # savolga eng yaqin joyini ko'rsatamiz
        oz = [ozak(w) for w in sodda(savol).split() if w not in KERAKMAS and len(w) > 2]
        q = m.split("\n")
        b = [sum(o in sodda(l) for o in oz) for l in q]
        i = b.index(max(b))
        a = z = i
        while sum(len(l) for l in q[a:z + 1]) < uz and (a > 0 or z < len(q) - 1):
            if z < len(q) - 1: z += 1
            elif a > 0: a -= 1
        m = ("… " if a else "") + "\n".join(q[a:z + 1])[:uz + 300] + (" …" if z < len(q) - 1 else "")
    return m


def yozuv(x, savol, i):
    joy = f"{x[3]}-band" if x[3] else (x[2] or x[1] or "matn")[:80]
    return (f"<b>{i}. {e(x[5])}</b> «{e(x[6][:90])}»{' (o‘zgartirish hujjati)' if x[8] else ''}\n🔖 <b>{e(joy)}</b>\n{e(parcha(x, savol))}\n<a href=\"{x[7]}\">🔗 Lex.uz’da ochish</a>")


@r.message(F.text == "📚 SHNQ / QMQ")
async def _bosh(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Shnq.savol)
    await m.answer(f"📚 <b>SHNQ / QMQ qidiruvi</b>\n\nBazada {SONI} ta me’yoriy hujjat va ularning o‘zgartirishlari bor. Savolingizni yozing, tegishli bandlarni topib beraman.\n\nMasalan:\n• Kvartirada yo‘lak eni qancha?\n"
                   "• Maktabda sinf xonasi balandligi\n• Pandus qiyaligi\n• 2.05.07 avtoturargoh o‘rni o‘lchami", reply_markup=menyu.kb([["📋 Hujjatlar ro‘yxati"], [menyu.BOSH]], "Savolingizni yozing"))


@r.message(F.text == "📋 Hujjatlar ro‘yxati")
async def _royxat(m: Message):
    R = _c.execute("SELECT kod,nom,url FROM hujjat WHERE ozgartirish=0 ORDER BY kod").fetchall()
    for x in bolak(f"📋 <b>Bazadagi hujjatlar</b> ({len(R)} ta)\n\n" + "\n".join(f"• <a href=\"{u}\">{e(k)}</a> {e(n if len(n) < 95 else n[:92].rsplit(' ', 1)[0] + '…')}" for k, n, u in R)):
        await m.answer(x, disable_web_page_preview=True)


@r.message(Shnq.savol, F.text, ~F.text.in_(menyu.CHIQISH), ~F.text.startswith("/"))
async def _savol(m: Message, state: FSMContext):
    q = til.savol(m.text)
    R = qidir(q)
    baza.amal("SHNQ")
    if not R:
        return await m.answer("❌ Bu savol bo‘yicha bazadan mos band topilmadi. Boshqacharoq yozib ko‘ring.\n\nBazada yo‘q hujjatlarni lex.uz saytidan qidiring.")
    await state.update_data(q=q, asl=m.text, ids=[x[0] for x in R])
    t = [f"📚 <b>Topilgan bandlar</b>\n"] + [yozuv(x, q, i) for i, x in enumerate(R[:3], 1)]
    tug = []
    if len(R) > 3: tug.append(IB(text="➕ Yana", callback_data="shnq_yana"))
    if ai.BOR: tug.append(IB(text="🤖 Qisqa javob", callback_data="shnq_ai"))
    B = bolak("\n\n".join(t) + "\n\n⚠️ Loyihada qo‘llashdan oldin Lex.uz’dagi amaldagi tahrirni tekshiring.")
    for i, x in enumerate(B):
        await m.answer(x, disable_web_page_preview=True, reply_markup=InlineKeyboardMarkup(inline_keyboard=[tug]) if tug and i == len(B) - 1 else None)


async def _olingan(state):
    d = await state.get_data()
    I = d.get("ids") or []
    R = {x[0]: x for x in _c.execute(f"SELECT b.id,b.bob,b.par,b.band,b.matn,h.kod,h.nom,h.url,h.ozgartirish FROM band b JOIN hujjat h ON h.id=b.hid WHERE b.id IN ({','.join('?' * len(I))})", I)}
    return d.get("q", ""), [R[i] for i in I if i in R]


@r.callback_query(F.data == "shnq_yana")
async def _yana(c: CallbackQuery, state: FSMContext):
    await c.answer()
    q, R = await _olingan(state)
    if len(R) <= 3:
        return await c.message.answer("Savolni qayta yozing.")
    for x in bolak("\n\n".join(yozuv(x, q, i) for i, x in enumerate(R[3:], 4))):
        await c.message.answer(x, disable_web_page_preview=True)


@r.callback_query(F.data == "shnq_ai")
async def _ai(c: CallbackQuery, state: FSMContext):
    q, R = await _olingan(state)
    if not R:
        return await c.answer("Savolni qayta yozing.", show_alert=True)
    await c.answer("🤖 O‘ylayapman...")
    ctx = "\n\n".join(f"[{x[5]} | {x[3] or x[2] or x[1]}]\n{x[4][:3500]}" for x in R)
    t, ok = await ai.javob(c.from_user.id, [{"role": "user", "content": f"SAVOL: {(await state.get_data()).get('asl', q)}\n\nME'YORIY PARCHALAR:\n{ctx}"}], ai.SHNQ_QOIDA)
    for x in bolak(("🤖 <b>Qisqa javob</b>\n\n" if ok else "") + e(t) + ("\n\n⚠️ Javobni yuqoridagi band matni bilan solishtiring." if ok else "")):
        await c.message.answer(x)
