"""So'kinish nazorati: xabarni o'chiradi, 3 marta ogohlantiradi, uchinchisida 1 soatga yozishdan cheklaydi."""
import logging
import re
import time
from datetime import datetime, timedelta

from aiogram.types import ChatPermissions, Message

from archhelp.sozlama import ADMIN_ID

from . import ombor
from .asos import ism, yubor

CHEK, JAZO = 3, 3600                                         # ogohlantirishlar soni, jazo (soniya)
ESKI = 7 * 86400                                             # shuncha vaqt so'kinmasa, hisob noldan
_KIR = dict(zip("абвгдезийклмнопрстуфхэқҳ", "abvgdeziyklmnoprstufxeqh")) | {"ў": "o'", "ғ": "g'", "ё": "yo", "ж": "j", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ы": "i", "ь": "", "ъ": "", "ю": "yu", "я": "ya", "і": "i"}
_LEET = str.maketrans("013@$", "oieas")

# Har biri alohida so'zga boshidan tekshiriladi (h -> x, takror harflar bittaga, tutuq belgisiz).
_SOZ = re.compile("^(?:" + "|".join([
    # o'zbekcha
    r"s[iy]?k(?:aman|ay(?:in|lik)?|asan|adi|ib\w*|t[iu]r\w*|vor\w*|e?yman)$", r"s[iy]k(?:i|ib\w*|ish(?:a|di|ay|gan|aman)?|d[iu]m|iy|il(?:gan|di)|sin|kan|t[iu]m|ar|gur\w*)?$",
    r"[qk][ou]to[qgk]\w*", r"ko?tvach\w*", r"kotin(?:g|gni|ga|gdan)$", r"jala[bp](?:lar|san|ni|ga|cha|ning|xona\w*)?$", r"jalo[bp](?:lar)?$", r"[qk]anji[qgk]\w*", r"fo[xg]ish\w*", r"xar[ao]m(?:i|zod\w*|zad\w*)$",
    r"[qk]iz(?:i)?talo[qgk]\w*", r"choch[oa][qgk]\w*", r"tasho[qgk]\w*", r"aming(?:ni|dan)$", r"dalbay?[ey]?[ob]\w*", r"dalba(?:n|yo|e)\w*",
    # ruscha
    r"(?:na|po|o|ni|do|a)?xuy(?:a|e|i|u|n\w*|l\w*|ov\w*|es\w*|zna\w*)?$", r"(?:na|po|o|a)xu(?:ya|e[ltn])\w*", r"xue(?:sos|plet|viy|vo|voe|via)\w*", r"\w{0,4}pizd\w*", r"p[ie]zdes\w*", r"p[ie]d[aeo]?r(?:as\w*|ila\w*|i|ok|a|ov|y)?$", r"pidoras\w*",
    r"bl[yi]a(?:t|d)?(?:i|stvo|ina)?$", r"suk[aiu]$", r"such(?:ka|ara|ki|onok)$", r"(?:za|do|u|ot|na|pro|raz|po|viy?|s)?(?:y[eo]b|eb)(?:at|al|an|ut|lan|la|lo|uch|osh|ana|ani|aniy|anat|anut)\w*$", r"(?:za|u|do|raz)yo?b\w*", r"dolb[oa][yei]?[eo]b\w*",
    r"uy?ebo[kc]\w*", r"vyeba?l\w*|veba[lt]\w*", r"muda[kc]\w*", r"mudil\w*", r"g[ao]ndon\w*", r"shlyu[xsh]\w*", r"zalup\w*", r"droch\w*",
    # inglizcha
    r"(?:mo(?:t[xh]|z)er)?f(?:uck|ck|uk)(?:er|ing|ed|u|you|of)?s?$", r"bitch\w*", r"ash?x?ole\w*", r"cunt\w*", r"wxore\w*"]) + ")")
_OYIB = re.compile(r"\b(?:ona|opa|singl|xotin|ena|oyi|buvi|aya)\w*ng\w*\s+(?:s[iy]?k(?:a[ymsd]|ib|t[iu]r|ey|d[iu]m)\w*|ami(?:ga|ni|dan|ng\w*)?\b|emg\w*)")
_OQ = {"yoban", "eban"}                           # beozor so'zlar
_KOT = re.compile(r"^k[ou]'t(?:ing\w*|i|ini|iga|lar)?$")      # tutuq belgisi bilan: "ko'tar" ushlanmaydi


def tozala(s):
    s = "".join(_KIR.get(h, h) for h in (s or "").lower())
    s = re.sub(r"[ʻ`´’‘ʼ]", "'", s)
    s = re.sub(r"(?<=[a-z])[013@$](?=[a-z])|(?<![\w])[@$](?=[a-z]{2})", lambda m: m[0].translate(_LEET), s)
    return re.sub(r"(?<![\w'])((?:[a-z][\s._\-*]+){2,}[a-z])(?![\w'])", lambda m: re.sub(r"[\s._\-*]+", "", m[1]), s)      # s.i.k yoki s i k


def _qosh():
    return [x[0] for x in ombor.q("SELECT soz FROM taqiq")]


def _soda(w):
    return re.sub(r"(.)\1+", r"\1", w.replace("'", "").replace("h", "x").replace("sx", "sh").replace("cx", "ch"))


def sokinish(matn):
    """Matnda so'kinish bormi."""
    t = tozala(matn)
    W = re.findall(r"[a-z']+", t)
    Q = _qosh()
    for w in W:
        s = _soda(w)
        if s in _OQ:
            continue
        if w == "amingga" or _KOT.match(w.strip("'")) or _SOZ.match(s) or any(s == q or len(q) > 4 and s.startswith(q) for q in Q):
            return True
    return bool(_OYIB.search(" ".join(_soda(w) for w in W)))


# ================================================================ OGOHLANTIRISH
_AYTILDI = {}


def jazoda(uid, chat):
    """Jazo tugashiga necha daqiqa qoldi (0 - jazo yo'q)."""
    x = ombor.q("SELECT gacha FROM sok WHERE id=? AND chat=?", uid, chat)
    q = (x[0][0] or 0) - time.time() if x else 0
    return int(q // 60) + 1 if q > 0 else 0


def _hisobla(uid, chat):
    """Hisobni bittaga oshiradi: (nechanchi ogohlantirish, jazomi)."""
    h = time.time()
    x = ombor.q("SELECT soni,oxirgi FROM sok WHERE id=? AND chat=?", uid, chat)
    n = (x[0][0] if x and h - x[0][1] < ESKI else 0) + 1
    jazo = n >= CHEK
    qamoq = h + JAZO if jazo and uid != ADMIN_ID else 0
    ombor.y("INSERT INTO sok VALUES(?,?,?,?,?,1) ON CONFLICT(id,chat) DO UPDATE SET soni=excluded.soni,oxirgi=excluded.oxirgi,gacha=excluded.gacha,jami=jami+1", uid, chat, 0 if jazo else n, h, qamoq)
    ombor.hodisa("sokinish")
    return n, jazo


def yoqiqmi(chat):
    return ombor.holat(f"odob{chat}") != "0"


async def tekshir(m: Message):
    """So'kinish bo'lsa chorasini ko'radi va True qaytaradi."""
    if not sokinish(m.text or m.caption or ""):
        return False
    u, guruh, bot = m.from_user, m.chat.type != "private", m.bot
    if guruh and not yoqiqmi(m.chat.id):
        return False
    try:
        await m.delete()
        ochdi = True
    except Exception as x:
        logging.warning("So'kinish o'chirilmadi: %s", x)
        ochdi = False
    if guruh:
        ombor.saqla(u)
        ombor.guruh(m.chat.id, m.chat.title)
    n, jazo = _hisobla(u.id, m.chat.id)
    mavzu = m.message_thread_id if m.is_topic_message else None
    nom = f'<a href="tg://user?id={u.id}">{ism(u.id)}</a>'
    t = f"⚠️ {nom}, so‘kinish mumkin emas!" + (" Xabaringiz o‘chirildi." if ochdi else "") + f"\n\n{'🟥' * n}{'⬜' * (CHEK - n)}  Ogohlantirish: <b>{n} / {CHEK}</b>"
    if not jazo:
        t += "\n" + (f"Yana {CHEK - n} marta takrorlansa, 1 soatga cheklanasiz." if n < CHEK - 1 else "Bu oxirgi ogohlantirish! Keyingisida 1 soatga cheklanasiz.")
    else:
        cheklandi = False
        if guruh and u.id != ADMIN_ID:
            try:
                cheklandi = await bot.restrict_chat_member(m.chat.id, u.id, ChatPermissions(can_send_messages=False), until_date=datetime.now(ombor.TZ) + timedelta(seconds=JAZO))
            except Exception as x:
                logging.warning("Cheklanmadi: %s", x)
        t += "\n🔇 3-ogohlantirish. " + ("1 soat guruhga yoza olmaysiz." if cheklandi else "Siz bot adminisiz, shuning uchun cheklanmadingiz 🙂" if u.id == ADMIN_ID else "1 soat o‘yinlarda qatnasha olmaysiz.")
        from . import panel
        panel.navbat("sokinish", u.id, u.full_name, u.username, m.chat.title if guruh else None)
    await yubor(bot, m.chat.id, t, None, mavzu)
    if guruh and not ochdi and time.time() - _AYTILDI.get(m.chat.id, 0) > 86400:
        _AYTILDI[m.chat.id] = time.time()
        await yubor(bot, m.chat.id, "ℹ️ So‘kingan xabarlarni o‘chirishim uchun meni guruhga <b>admin</b> qiling va ikki huquq bering: xabarlarni o‘chirish, foydalanuvchini cheklash.", None, mavzu)
    return True
