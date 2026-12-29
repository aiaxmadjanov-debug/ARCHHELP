"""Arxitektura testi: savollar faqat ShNQ bandlaridan (tarjima/savol.txt), har javobda bandning asl matni ko'rsatiladi."""
import random
from functools import partial
from html import escape
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message

from . import baza, menyu, shnq, til

e = partial(escape, quote=False)
r = Router()
SONI = 10
MAVZU = {"🔀 Aralash": "", "🏠 Turar joy": "TJ", "🪜 Zina va yo‘laklar": "ZE", "🏫 Maktab va bog‘cha": "TA", "♿ Inklyuziv dizayn": "IN", "🗺 Shaharsozlik": "SH", "🅿️ Parking va tom": "PT", "🏭 Tibbiyot, sanoat, ombor": "IS"}
_M = list(MAVZU)
SAVOL = [dict(t=t, kod="SHNQ " + k, band=b, uz=u, ru=ru, en=en, v=v.split(";")) for t, k, b, u, ru, en, v in
         (l.split("¦") for l in (Path(__file__).parent / "tarjima" / "savol.txt").read_text(encoding="utf-8").splitlines() if l.strip())]
NATIJA, YANA = "🏆 Natijalarim", "🔁 Yana test"
mkb = menyu.kb([_M[:1]] + [_M[i:i + 2] for i in range(1, 7, 2)] + [_M[7:], [NATIJA], [menyu.BOSH]])


class Sinov(StatesGroup):
    mavzu = State()


def _v(s):
    return til._birlik(s, til.TIL.get()) if til.TIL.get() != "uz" else s


def _bosh(d):
    q = SAVOL[d["q"][d["i"]]]
    return q, f"📝 <b>{e(d['m'])}</b>  •  savol {d['i'] + 1}/{len(d['q'])}\n\n<b>{e(q[til.TIL.get()])}</b>"


async def savol_ber(m, d):
    q, t = _bosh(d)
    V = [IB(text=_v(q["v"][j]), callback_data=f"t:{d['s']}:{d['i']}:{j}") for j in d["o"][d["i"]]]
    await m.answer(t, reply_markup=InlineKeyboardMarkup(inline_keyboard=[V[:2], V[2:]]))


async def boshla(m, state, mavzu):
    k = [i for i, q in enumerate(SAVOL) if not MAVZU[mavzu] or q["t"] == MAVZU[mavzu]]
    eski = (await state.get_data()).get("korilgan", [])
    yangi = [i for i in k if i not in eski]                       # oldin tushmagan savollar birinchi
    if len(yangi) < SONI:
        eski = [i for i in eski if i not in k]
        yangi += random.sample([i for i in k if i not in yangi], min(SONI - len(yangi), len(k) - len(yangi)))
    q = random.sample(yangi, min(SONI, len(yangi)))
    d = dict(m=mavzu, q=q, o=[random.sample(range(4), 4) for _ in q], i=0, ok=0, x=[], javob=False, s=random.randrange(10 ** 6), korilgan=(eski + q)[-90:])
    await state.set_state(Sinov.mavzu)
    await state.set_data(d)
    await savol_ber(m, d)


@r.message(F.text == "📝 Arxitektura testi")
async def _kir(m: Message, state: FSMContext):
    k = (await state.get_data()).get("korilgan", [])
    await state.set_state(Sinov.mavzu)
    await state.set_data(dict(korilgan=k))
    await m.answer(f"📝 <b>Arxitektura testi</b>\n\nSavollar faqat amaldagi ShNQ bandlaridan tuzilgan: jami {len(SAVOL)} ta savol.\n"
                   "Har testda 10 ta savol. Javobdan keyin to‘g‘ri qiymat, band raqami va asl matni chiqadi.\n\nMavzuni tanlang:", reply_markup=mkb)


@r.message(F.text.in_(MAVZU))
async def _mavzu(m: Message, state: FSMContext):
    baza.amal("Test: " + m.text)
    await boshla(m, state, m.text)


@r.message(F.text == NATIJA)
async def _natija(m: Message):
    h = baza.test_hisob(m.from_user.id)
    if not h:
        return await m.answer("🏆 <b>Natijalarim</b>\n\nHali test ishlamagansiz. Mavzuni tanlab boshlang.", reply_markup=mkb)
    t = f"🏆 <b>Natijalarim</b>\n\n📝 Ishlangan testlar: {h['soni']}\n🎯 O‘rtacha natija: {h['urta']}%\n🥇 Eng yaxshi natija: {h['eng']}%\n👥 Botdagi o‘rningiz: {h['orin']} / {h['jami']}\n\n"
    await m.answer(t + "\n".join(f"{x}: {a} / {b} ({round(100 * a / b)}%)" for x, a, b in h["mavzu"]), reply_markup=mkb)


async def _holat(c, state):
    """callback 't:sessiya:savol:variant' -> (data, savol, variant); eskirgan tugma bo'lsa None"""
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
    q, t = _bosh(d)
    ok = j == 0
    await state.update_data(javob=True, ok=d["ok"] + ok, x=d["x"] + ([] if ok else [d["q"][d["i"]]]))
    await c.answer("✅" if ok else "❌")
    band, url = shnq.band(q["kod"], q["band"] + "-band")
    t += "\n\n" + (f"✅ <b>To‘g‘ri!</b> {e(_v(q['v'][0]))}" if ok else f"❌ <b>Noto‘g‘ri.</b> Siz tanladingiz: {e(_v(q['v'][j]))}\n✅ To‘g‘ri javob: <b>{e(_v(q['v'][0]))}</b>")
    t += f"\n\n🔖 <b>{q['kod']}, {q['band']}-band</b>\n<i>{e(band[:700] + (' …' if len(band) > 700 else ''))}</i>\n\n📊 Hisob: {d['ok'] + ok} / {d['i'] + 1}"
    oxir = d["i"] + 1 == len(d["q"])
    await c.message.edit_text(t, disable_web_page_preview=True, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [IB(text="🏁 Natijani ko‘rish" if oxir else "➡️ Keyingi savol", callback_data=f"t:{d['s']}:{d['i']}:k")], [IB(text="🔗 Rasmiy matn (Lex.uz)", url=url)]]))


async def _yakun(c, state, d):
    a, b = d["ok"], len(d["q"])
    p = round(100 * a / b)
    baza.test_yoz(c.from_user.id, d["m"], a, b)
    baho = "🥇 A’lo! ShNQ ni juda yaxshi bilasiz." if p >= 90 else "🥈 Yaxshi! Ozgina takrorlash qoldi." if p >= 70 else "🥉 O‘rtacha. Xatolaringizni ko‘rib chiqing." if p >= 50 else "📖 Bu mavzuni qayta o‘qib chiqing, keyin yana urinib ko‘ring."
    await state.update_data(i=-1, tugadi=True)
    tug = [[IB(text=YANA, callback_data="tyana")]]
    if d["x"]:
        tug.insert(0, [IB(text="❗ Xatolarim", callback_data="txato")])
    await c.message.answer(f"🏁 <b>Test tugadi!</b>\n\nMavzu: {e(d['m'])}\nNatija: <b>{a} / {b}</b> ({p}%)\n\n{baho}", reply_markup=InlineKeyboardMarkup(inline_keyboard=tug))


@r.callback_query(F.data == "tyana")
async def _yana(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await boshla(c.message, state, (await state.get_data()).get("m") or _M[0])


@r.callback_query(F.data == "txato")
async def _xato(c: CallbackQuery, state: FSMContext):
    await c.answer()
    x = (await state.get_data()).get("x")
    if not x:
        return await c.message.answer("Bu test eskirgan. Yangisini boshlang.")
    t = til.TIL.get()
    await c.message.answer("❗ <b>Xatolaringiz</b>\n\n" + "\n\n".join(f"{i}. {e(SAVOL[k][t])}\n✅ To‘g‘ri javob: <b>{e(_v(SAVOL[k]['v'][0]))}</b>\n🔖 <b>{SAVOL[k]['kod']}, {SAVOL[k]['band']}-band</b>" for i, k in enumerate(x, 1)))
