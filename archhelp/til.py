"""Uch til: o'zbekcha, ruscha, inglizcha.

Kodning o'zi o'zbekcha yozilgan. Ruscha/inglizcha foydalanuvchiga chiqayotgan xabar qatorma-qator tarjima qilinadi,
u bosgan tugma esa o'zbekcha nomiga qaytariladi. Lug'atlar: tarjima/*.txt (o'zbekcha¦ruscha¦inglizcha)."""
import re
from contextvars import ContextVar
from pathlib import Path

from aiogram import BaseMiddleware, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup, Message, ReplyKeyboardMarkup

from . import baza, menyu
from .sozlama import ADMIN_ID

TIL = ContextVar("til", default="uz")
_N = {"ru": 0, "en": 1}
_P = Path(__file__).parent / "tarjima"
LUG, _SHABLON, _TUG = {}, [], {}
for _f in ("tugma", "matn", "bilim", "buyruq"):
    for _l in (_P / f"{_f}.txt").read_text(encoding="utf-8").splitlines():
        if _l.strip():
            _u, _r, _e = _l.split("¦")
            if "{}" in _u:
                _SHABLON.append((re.compile("^" + "(.+?)".join(map(re.escape, _u.split("{}"))) + "$"), (_r, _e), len(_u.replace("{}", "")), _u.count("{}")))
            else:
                LUG[_u] = (_r, _e)
            if _f == "tugma":
                _TUG[_u] = (_r, _e)
_SHABLON.sort(key=lambda x: (-x[2], -x[3]))
_KATTA = {k.upper(): v for k, v in _TUG.items()}
_TESK = {}


def _birlik(s, t):
    if t == "ru":
        for a, b in (("mm", "мм"), ("sm", "см"), ("m²", "м²"), ("m³", "м³"), ("m", "м"), ("kg", "кг"), ("kishi/ha", "чел./га")):
            s = re.sub(r"(?<=[\d ])" + re.escape(a) + r"(?![\w²³/])", b, s)
        return s.replace(" yoki ", " или ")
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    return re.sub(r"(?<=[\d ])sm(?!\w)", "cm", s).replace(" yoki ", " or ").replace("kishi/ha", "people/ha")


def bolak(s, t):
    """Bitta ibora tarjimasi yoki None."""
    i = _N[t]
    if s in LUG:
        return LUG[s][i]
    if s in _KATTA and s not in _TUG:
        return _KATTA[s][i].upper()
    m = re.match(r"^(<(b|i)>)(.*)(</\2>)$", s)
    if m and f"<{m[2]}>" not in m[3]:
        x = bolak(m[3], t)
        if x:
            return m[1] + x + m[4]
    for rg, v, _, _ in _SHABLON:
        m = rg.match(s)
        if m:
            q = v[i].split("{}")
            g = [bolak(x, t) or _birlik(x, t) for x in m.groups()]
            return "".join(a + b for a, b in zip(q, g + [""]))
    m = re.match(r"^((?:•|\d+\.|[^\w\s<(«\"'“]+)\s+)(\S.*)$", s)
    if m:
        x = bolak(m[2], t)
        if x:
            return m[1] + x
    if " / " in s:
        a, b = s.rsplit(" / ", 1)
        a, b = bolak(a, t), bolak(b, t)
        if a and b:
            return f"{a} / {b}"
    return None


def matn(s, t=None):
    t = t or TIL.get()
    if t == "uz" or not s:
        return s
    return "\n".join((bolak(q.strip(), t) or q) if q.strip() else q for q in s.split("\n"))


def bormi(s, t=None):
    t = t or TIL.get()
    return t == "uz" or bool(bolak(s.strip(), t))


def teskari_qosh(nomlar):
    """Tugma nomlarini tarjimadan o'zbekchaga qaytarish uchun ro'yxatga oladi."""
    for u in nomlar:
        for t in _N:
            x = bolak(u, t)
            if x and x != u:
                if _TESK.get(x, u) != u:
                    raise RuntimeError(f"Bir xil tarjima: {x!r}: {u!r} va {_TESK[x]!r}")
                _TESK[x] = u


teskari_qosh(_TUG)


def _kb(k, t):
    if isinstance(k, ReplyKeyboardMarkup):
        return k.model_copy(update=dict(input_field_placeholder=matn(k.input_field_placeholder, t),
                                        keyboard=[[b.model_copy(update={"text": matn(b.text, t)}) for b in q] for q in k.keyboard]))
    if isinstance(k, InlineKeyboardMarkup):
        return k.model_copy(update=dict(inline_keyboard=[[b.model_copy(update={"text": matn(b.text, t)}) for b in q] for q in k.inline_keyboard]))
    return k


async def chiqish(make_request, bot, method):
    """Botdan chiqayotgan har bir xabar shu yerdan o'tadi."""
    t = TIL.get()
    if getattr(method, "chat_id", None) == ADMIN_ID and getattr(method, "reply_markup", None) == menyu.bosh:      # adminga qo'shimcha tugma
        method = method.model_copy(update={"reply_markup": menyu.bosh_admin})
    if t != "uz":
        u = {}
        if isinstance(getattr(method, "text", None), str):
            u["text"] = matn(method.text, t)
        if isinstance(getattr(method, "caption", None), str):
            u["caption"] = matn(method.caption, t)
        if getattr(method, "reply_markup", None) is not None:
            u["reply_markup"] = _kb(method.reply_markup, t)
        if u:
            method = method.model_copy(update=u)
    return await make_request(bot, method)


class Til(BaseMiddleware):
    async def __call__(self, handler, ev, data):
        if ev.from_user:
            TIL.set(baza.til(ev.from_user.id) or "uz")
        if isinstance(ev, Message) and ev.text and ev.text in _TESK:          # klaviatura eski tilda qolgan bo'lsa ham ishlaydi
            ev = ev.model_copy(update={"text": _TESK[ev.text]})
        return await handler(ev, data)


# ---------------- ShNQ va bilim qidiruvi uchun ruscha/inglizcha so'zlar -> o'zbekcha
_QID = {"ширин": "kengligi eni", "высот": "balandligi", "длин": "uzunligi", "площад": "maydoni", "уклон": "qiyaligi nishabligi", "расстоян": "masofa", "лестни": "zinapoya", "марш": "marshi", "ступен": "pog'ona", "коридор": "yo'lak koridor",
        "двер": "eshik", "окн": "deraza", "окон": "deraza", "пандус": "pandus", "рамп": "rampa", "парков": "avtoturargoh", "паркинг": "avtoturargoh", "стоянк": "avtoturargoh", "крыш": "tom", "кровл": "tom", "квартир": "kvartira", "комнат": "xona", "кухн": "oshxona",
        "спальн": "yotoqxona", "санузел": "sanuzel", "туалет": "hojatxona", "школ": "maktab ta'lim", "класс": "sinf o'quv xona", "детск": "maktabgacha", "детсад": "maktabgacha", "больниц": "tibbiyot", "склад": "ombor", "эвакуац": "evakuatsiya", "пожар": "yong'in",
        "лифт": "lift", "балкон": "balkon", "огражден": "to'siq", "перил": "to'siq tutqich", "инвалид": "nogironligi", "коляс": "aravacha", "озелен": "ko'kalamzor", "этаж": "qavat", "подвал": "yerto'la", "фундамент": "zamin", "сейсм": "seysmik", "вентиляц": "ventilyatsiya",
        "отоплен": "isitish", "вод": "suv", "шум": "shovqin", "тротуар": "trotuar", "улиц": "ko'cha", "участ": "uchastka", "забор": "to'siq", "жил": "turar joy yashash", "спорт": "sport", "зал": "zal", "банк": "bank", "тормоз": "sekin", "медлен": "sekin", "ошибк": "xato",
        "width": "kengligi eni", "height": "balandligi", "length": "uzunligi", "area": "maydoni", "slope": "qiyaligi nishabligi", "distance": "masofa", "stair": "zinapoya", "step": "pog'ona", "corridor": "yo'lak koridor", "hallway": "dahliz", "door": "eshik", "window": "deraza",
        "ramp": "pandus rampa", "parking": "avtoturargoh", "roof": "tom", "apartment": "kvartira", "flat": "kvartira", "room": "xona", "kitchen": "oshxona", "bedroom": "yotoqxona", "bathroom": "sanuzel", "toilet": "hojatxona", "school": "maktab ta'lim", "classroom": "sinf o'quv xona",
        "kindergarten": "maktabgacha", "hospital": "tibbiyot", "warehouse": "ombor", "evacuation": "evakuatsiya", "escape": "evakuatsiya", "fire": "yong'in", "elevator": "lift", "balcony": "balkon", "railing": "to'siq", "fence": "to'siq", "wheelchair": "aravacha", "disabled": "nogironligi",
        "green": "ko'kalamzor", "floor": "qavat", "basement": "yerto'la", "seismic": "seysmik", "ventilation": "ventilyatsiya", "heating": "isitish", "water": "suv", "noise": "shovqin", "street": "ko'cha", "plot": "uchastka", "slow": "sekin", "gym": "sport zal", "hall": "zal"}


def savol(s, t=None):
    """'ширина лестницы' -> 'kengligi eni zinapoya'. Lug'atda yo'q so'zlar, agar boshqalari topilgan bo'lsa, tashlab ketiladi."""
    if (t or TIL.get()) == "uz":
        return s
    n, bor = [], False
    for w in re.findall(r"\d[.,]\d{2}[.,]\d{2}(?:-\d+)?|[\w']+", s.lower()):
        k = next((v for k, v in _QID.items() if w.startswith(k)), None)
        if k:
            bor = True
            n.append(k)
        elif re.match(r"\d", w):
            n.append(w)
    return " ".join(n) if bor or (n and re.match(r"\d[.,]\d\d", n[0])) else s


# ---------------- til tanlash
r = Router()
TANLA = "🌐 <b>Tilni tanlang / Выберите язык / Choose a language</b>"
tugma = InlineKeyboardMarkup(inline_keyboard=[[IB(text="🇺🇿 O‘zbekcha", callback_data="til:uz")], [IB(text="🇷🇺 Русский", callback_data="til:ru")], [IB(text="🇬🇧 English", callback_data="til:en")]])


@r.message(F.text == "🌐 Til / Язык / Language")
@r.message(Command("til", "language"))
async def _til(m: Message):
    await m.answer(TANLA, reply_markup=tugma)


@r.callback_query(F.data.startswith("til:"))
async def _tanladi(c: CallbackQuery, state):
    from . import admin, umumiy
    t = c.data[4:]
    if t not in ("uz", "ru", "en"):
        return await c.answer()
    admin.xabarla(baza.til_yoz(c.from_user, t), c.from_user)
    TIL.set(t)
    await state.clear()
    await c.answer(matn("✅ Til: O‘zbekcha"))
    try:
        await c.message.delete()
    except Exception:
        pass
    await umumiy.salom(c.message, c.from_user)
