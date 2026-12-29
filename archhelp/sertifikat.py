"""Sertifikat rasmi: tayyor fon (sert/fon.png) ustiga ism, natija va tekshirish QR kodi yoziladi."""
import io
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont

_P = Path(__file__).resolve().parent.parent / "sert"
N, O, K = "#16263D", "#9A6F28", "#4A5872"
SOZ = {"uz": ("SERTIFIKAT", "Ushbu sertifikat egasi", "ShNQ bo‘yicha arxitektura testidan muvaffaqiyatli o‘tdi", "Mavzu", "Natija", "Sana", "Raqam", "ARCHHELP Telegram botining o‘quv testi natijasi. Rasmiy malaka hujjati emas.", "Tekshirish"),
       "ru": ("СЕРТИФИКАТ", "Настоящим подтверждается, что", "успешно прошёл(-ла) тест по архитектуре на знание ШНК", "Тема", "Результат", "Дата", "Номер", "Результат учебного теста Telegram-бота ARCHHELP. Не является официальным документом о квалификации.", "Проверка"),
       "en": ("CERTIFICATE", "This is to certify that", "has successfully passed the architecture quiz on SHNQ codes", "Topic", "Result", "Date", "Number", "Result of a study quiz in the ARCHHELP Telegram bot. Not an official qualification document.", "Verify")}


def _f(nom, n):
    return ImageFont.truetype(str(_P / {"p": "PlayfairDisplay_700Bold", "m": "Montserrat_500Medium", "b": "Montserrat_700Bold"}[nom]).__add__(".ttf"), n)


def chiz(ism, mavzu, ball, jami, sana, kod, t, havola):
    im = Image.open(_P / "fon.png").convert("RGB")
    d = ImageDraw.Draw(im)
    s = SOZ[t]

    def yoz(x, y, m, nom, n, rang, eni=1500, oraliq=0):
        while n > 18:
            f = _f(nom, n)
            w = d.textlength(m, font=f) + oraliq * (len(m) - 1)
            if w <= eni:
                break
            n -= 2
        if not oraliq:
            return d.text((x, y), m, font=f, fill=rang, anchor="mm")
        a = x - w / 2
        for h in m:
            d.text((a, y), h, font=f, fill=rang, anchor="lm")
            a += d.textlength(h, font=f) + oraliq
    yoz(1000, 318, s[0], "p", 118, N, oraliq=16)
    yoz(1000, 438, s[1], "m", 36, K)
    yoz(1000, 542, ism, "b" if "Ҳ" in ism or "ҳ" in ism else "p", 96, O, 1560)
    d.line((520, 616, 1480, 616), fill="#B8893B", width=3)
    yoz(1000, 672, s[2], "m", 38, N, 1560)
    for i, (a, b) in enumerate(((s[3], mavzu), (s[4], f"{ball} / {jami}  ({round(100 * ball / jami)}%)"), (s[5], sana), (s[6], kod))):
        x = (370, 790, 1210, 1630)[i]
        yoz(x, 772, a.upper(), "m", 24, K, 380, 3)
        if i == 0 and d.textlength(b, font=_f("b", 30)) > 385:      # uzun mavzu ikki qatorga
            w = b.split(" ")
            k = min(range(1, len(w)), key=lambda j: abs(len(" ".join(w[:j])) - len(" ".join(w[j:]))))
            yoz(x, 810, " ".join(w[:k]), "b", 27, N, 385)
            yoz(x, 843, " ".join(w[k:]), "b", 27, N, 385)
        else:
            yoz(x, 822, b, "b", 38, N, 385)
    for x in (580, 1000, 1420):
        d.line((x, 750, x, 850), fill="#D9CBAA", width=2)
    q = io.BytesIO()
    segno.make(havola, error="m").save(q, kind="png", scale=8, border=1, dark=N, light="#FBF8F1")
    qr = Image.open(q).convert("RGB")
    n = 196
    im.paste(qr.resize((n, n), Image.NEAREST), (1000 - n // 2, 926))
    d.rectangle((1000 - n // 2 - 8, 918, 1000 + n // 2 + 8, 926 + n + 8), outline="#B8893B", width=3)
    yoz(1000, 1158, f"{s[8]}: {kod}", "m", 24, K)
    yoz(1000, 1290, s[7], "m", 25, K, 1500)
    return im


def png(*a):
    b = io.BytesIO()
    chiz(*a).save(b, "PNG", optimize=True)
    return b.getvalue()


def pdf(*a):
    b = io.BytesIO()
    chiz(*a).save(b, "PDF", resolution=171)                  # A4, yotiq
    return b.getvalue()
