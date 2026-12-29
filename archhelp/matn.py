"""Matn yordamchilari: apostroflar, kirill -> lotin, qidiruv uchun soddalashtirish."""
import re

_APO = str.maketrans({c: "'" for c in "‘’ʻʼ`´′"})
_KIR = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l",
        "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "s", "ч": "ch", "ш": "sh",
        "щ": "sh", "ъ": "'", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h"}


def sodda(s):
    s = (s or "").lower().translate(_APO)
    return re.sub(r"\s+", " ", "".join(_KIR.get(c, c) for c in s)).strip()


def bolak(s, n=3900):
    """Telegram 4096 belgidan uzun xabarni qabul qilmaydi: qator chegarasidan bo'lamiz."""
    r = []
    while len(s) > n:
        i = s.rfind("\n", 0, n)
        i = i if i > n // 2 else n
        r.append(s[:i])
        s = s[i:].lstrip("\n")
    return r + [s]
