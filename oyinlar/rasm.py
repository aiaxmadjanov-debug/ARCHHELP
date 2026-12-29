"""G'olib rasmi."""
import io
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_P = Path(__file__).parent
_F = _P.parent / "sert"
_f = lambda nom, n: ImageFont.truetype(str(_F / nom), n)
QALIN, ORTA = "Montserrat_700Bold.ttf", "Montserrat_500Medium.ttf"
_yoq = {}


def _bormi(h):
    """Shriftda bor harfmi: yo'q belgi (emoji, bezakli harf) bo'sh to'rtburchak bo'lib chiqmasin."""
    if h not in _yoq:
        f = _f(QALIN, 40)
        _yoq[h] = h == " " or bytes(f.getmask(h)) != bytes(f.getmask("\uffff"))
    return _yoq[h]


def toza(s, n=26):
    t = " ".join("".join(h for h in unicodedata.normalize("NFKC", s or "") if _bormi(h)).split())[:n].strip()
    return t if any(h.isalnum() for h in t) else "G‘olib"


def golib(ism, oyin, izoh):
    im = Image.open(_P / "golib.png").convert("RGB")
    d = ImageDraw.Draw(im)

    def yoz(y, t, nom, n, rang):
        f = _f(nom, n)
        while d.textlength(t, font=f) > 1000 and n > 20:
            n -= 2
            f = _f(nom, n)
        d.text((640, y), t, font=f, fill=rang, anchor="mm")
    yoz(412, "G‘OLIB", QALIN, 40, (255, 209, 102))
    yoz(496, toza(ism), QALIN, 92, (255, 255, 255))
    yoz(590, toza(oyin, 40), QALIN, 40, (255, 209, 102))
    yoz(648, toza(izoh, 60), ORTA, 30, (214, 206, 240))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()
