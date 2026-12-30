"""Loyiha faylini (DWG, DXF, PDF) varaqlarga ajratadi: har birining rasmi va ichidagi matnlari.

Alohida jarayon sifatida ishlaydi (loyiha.py chaqiradi): python chizma.py fayl.dwg chiqish_papkasi
Begona fayl shu yerda ochiladi, shuning uchun bu jarayonga bot kalitlari berilmaydi, vaqti va xotirasi cheklangan."""
import json
import math
import os
import re
import sys
import threading
import time
from pathlib import Path

VARAQ = 6              # ko'pi bilan nechta chizma olinadi
ENG = 1800             # rasmning uzun tomoni, piksel
XOTIRA = int(os.environ.get("CHIZMA_MB", "260"))


def qorovul():
    """Serverda xotira kam: chizma juda og'ir bo'lsa, bot emas, faqat shu jarayon to'xtaydi."""
    f = Path("/proc/self/statm")                                           # faqat Linuxda bor
    while f.exists():
        if int(f.read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE") > XOTIRA << 20:
            os._exit(7)
        time.sleep(.1)


def toza(s):
    s = re.sub(r"%%[uUoO]", "", s or "").replace("%%c", "⌀").replace("%%C", "⌀").replace("%%d", "°").replace("%%p", "±")
    return re.sub(r"\s+", " ", s).strip()


# ---------------- PDF
def pdf(fayl, papka):
    import numpy as np
    import pypdfium2 as pdfium
    from PIL import Image
    d = pdfium.PdfDocument(fayl)
    V = []
    for i in range(min(len(d), 12)):
        p = d[i]
        w, h = p.get_size()
        z = np.nonzero(np.asarray(p.render(scale=min(600 / max(w, h), 2)).to_pil().convert("L")) < 250)
        if len(z[0]) < 40:                                                 # bo'sh bet
            continue
        k = min(600 / max(w, h), 2)
        x0, x1 = max(0, z[1].min() / k - w * .01), min(w, z[1].max() / k + w * .01)      # chetidagi bo'sh joy kesiladi: chizma yirikroq chiqadi
        y0, y1 = max(0, z[0].min() / k - h * .01), min(h, z[0].max() / k + h * .01)
        a = np.asarray(p.render(scale=min(ENG / max(x1 - x0, y1 - y0), 8), crop=(x0, h - y1, w - x1, y0)).to_pil().convert("RGB")).astype(np.int16)
        och = (a.max(2) - a.min(2) > 70) & (a.max(2) > 150)                # sariq, och yashil yozuv oq fonda ko'rinmaydi
        a[och] = a[och] * .5
        Image.fromarray(a.astype(np.uint8)).save(papka / f"{len(V) + 1}.jpg", quality=85)
        T, Q = _pdf_matn(pdfium, p)
        C = [c for c in _pdf_chiziq(pdfium, p) if not any(q[0] <= min(x for x, _ in c[0]) and q[1] <= min(y for _, y in c[0]) and q[2] >= max(x for x, _ in c[0]) and q[3] >= max(y for _, y in c[0]) for q in Q)]
        M = [(round(100 * (x - x0) / (x1 - x0), 1), round(100 * (h - y - y0) / (y1 - y0), 1), s) for x, y, s in T]
        V.append(dict(rasm=f"{len(V) + 1}.jpg", nom=f"{i + 1}-bet", **_yozuv(M, _eshiklar(C, T, (x0, h - y1, x1, h - y0)))))
        if len(V) == VARAQ:
            break
    return dict(tur="PDF", jami=len(d), varaqlar=V)


def _pdf_matn(pdfium, p):
    """[(x, y, matn)] va SHX shrift bilan yozilgan matnlar egallagan joylar: AutoCAD ularni chiziq qilib chizadi, matnini izohga yozadi."""
    import ctypes
    c, tp, M, Q = pdfium.raw, p.get_textpage(), [], []
    for i in range(min(tp.count_rects(), 1500)):
        a, b, r, t = tp.get_rect(i)
        s = toza(tp.get_text_bounded(a, b, r, t))
        if s:
            M.append(((a + r) / 2, (b + t) / 2, s[:160]))
    for i in range(min(c.FPDFPage_GetAnnotCount(p), 1500)):
        a = c.FPDFPage_GetAnnot(p, i)
        n = c.FPDFAnnot_GetStringValue(a, b"Contents", None, 0)
        q = c.FS_RECTF()
        if 2 < n < 400 and c.FPDFAnnot_GetRect(a, q):
            b = ctypes.create_string_buffer(n)
            c.FPDFAnnot_GetStringValue(a, b"Contents", ctypes.cast(b, ctypes.POINTER(c.FPDF_WCHAR)), n)
            s = toza(b.raw.decode("utf-16-le", "ignore").rstrip("\0"))
            X, Y = sorted((q.left, q.right)), sorted((q.top, q.bottom))
            if s:
                M.append((sum(X) / 2, sum(Y) / 2, s[:160]))
                Q.append((X[0] - 2, Y[0] - 2, X[1] + 2, Y[1] + 2))
        c.FPDFPage_CloseAnnot(a)
    return M, Q


def _pdf_chiziq(pdfium, p, chek=60_000):
    """PDF dagi vektor chiziqlar, _elementlar() dagi kabi ko'rinishda. Skanerlangan PDF da bo'sh."""
    import ctypes
    c, C = pdfium.raw, []
    for o in p.get_objects(filter=[c.FPDF_PAGEOBJ_PATH], max_depth=4):
        m, N = o.get_matrix(), []
        a, b = ctypes.c_float(), ctypes.c_float()
        bez = []
        for i in range(c.FPDFPath_CountSegments(o)):
            g = c.FPDFPath_GetPathSegment(o, i)
            c.FPDFPathSegment_GetPoint(g, a, b)
            q, t = m.on_point(a.value, b.value), c.FPDFPathSegment_GetType(g)
            if t == c.FPDF_SEGMENT_MOVETO:
                if len(N) > 1:
                    C.append((N, None))
                N = [q]
            elif t == c.FPDF_SEGMENT_BEZIERTO:
                bez.append(q)
                if len(bez) == 3 and N:
                    z = [N[-1], *bez]
                    N += [tuple((1 - u) ** 3 * z[0][k] + 3 * u * (1 - u) ** 2 * z[1][k] + 3 * u * u * (1 - u) * z[2][k] + u ** 3 * z[3][k] for k in (0, 1)) for u in (.125, .25, .375, .5, .625, .75, .875, 1)]
                    bez = []
            else:
                N.append(q)
            if c.FPDFPathSegment_GetClose(g) and N:
                N.append(N[0])
        if len(N) > 1:
            C.append((N, None))
        if len(C) > chek:
            break
    return C


# ---------------- eshik qaysi xonalarni bog'laydi: AI bunda adashadi, shuning uchun geometriyadan hisoblanadi
def _bolak(N):
    """Chiziqni burchaklaridan bo'laklarga ajratadi: eshik tabaqasi va yoyi bitta polyline bo'lishi mumkin."""
    if len(N) < 5:
        return [N]
    R, q = [], [N[0]]
    for i in range(1, len(N)):
        q.append(N[i])
        if i + 1 < len(N):
            a = math.atan2(N[i][1] - N[i - 1][1], N[i][0] - N[i - 1][0])
            b = math.atan2(N[i + 1][1] - N[i][1], N[i + 1][0] - N[i][0])
            if abs((b - a + math.pi) % (2 * math.pi) - math.pi) > math.radians(32):
                R.append(q)
                q = [N[i]]
    return R + [q]


def _yoy(N):
    """Chorak aylana bo'lsa (markaz, radius, boshi, oxiri)."""
    if len(N) < 4:
        return None
    (ax, ay), (bx, by), (cx, cy) = N[0], N[len(N) // 2], N[-1]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    x = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    y = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - x, ay - y)
    v = math.hypot(ax - cx, ay - cy) / r if r else 0                       # chorak aylanada vatar = 1,414 r
    if not 1.2 < v < 1.6 or any(abs(math.hypot(p - x, q - y) / r - 1) > .04 for p, q in N):
        return None
    if (bx - x) * (ax + cx - 2 * x) + (by - y) * (ay + cy - 2 * y) < 0:     # 270 gradusli yoy
        return None
    return (x, y), r, N[0], N[-1]


def _eshiklar(C, X, g):
    """X: [(x, y, matn)]. Har bir hojatxona uchun eshigi ochiladigan xonalar: {nomi: [xonalar]}. Aniq bo'lmasa kiritilmaydi."""
    import numpy as np
    from PIL import Image, ImageDraw
    X = [(x, y, s) for x, y, s in X if len(s) < 40 and (HOJAT.search(s) or XONA.search(s)) and g[0] <= x <= g[2] and g[1] <= y <= g[3]]
    if not any(HOJAT.search(s) for *_, s in X):
        return {}
    ulch = max(g[2] - g[0], g[3] - g[1])
    k = 2400 / ulch
    W, H = int((g[2] - g[0]) * k) + 3, int((g[3] - g[1]) * k) + 3
    P = lambda x, y: ((x - g[0]) * k + 1, (g[3] - y) * k + 1)
    im = Image.new("L", (W, H), 0)
    d, D = ImageDraw.Draw(im), []
    for N, b in C:
        if b == "o":                                                       # o'lcham chiziqlari xonani bo'lib yubormasin
            continue
        for q in _bolak(N):
            y = _yoy(q)
            if y and ulch * .006 < y[1] < ulch * .16:
                D.append(y)
            else:
                d.line([P(*z) for z in q], fill=255, width=2)
    for (x, y), r, a, b in D:
        d.line([P(*a), P(x, y), P(*b)], fill=255, width=2)
    M = np.array(im) == 0
    L = _boya(M)
    joy = {}                                                               # soha -> undagi xona nomlari
    for x, y, s in X:
        u, v = map(int, P(x, y))
        n = 0
        for o in range(0, 14, 2):                                          # yozuv ustidan chiziq o'tgan bo'lishi mumkin
            n = next((int(L[v + j, u + i]) for i, j in ((0, 0), (o, 0), (-o, 0), (0, o), (0, -o)) if 0 <= v + j < H and 0 <= u + i < W and L[v + j, u + i]), 0)
            if n:
                break
        if n:
            joy.setdefault(n, set()).add(s)
    xona = lambda n: next(iter(joy[n])) if len(joy.get(n, ())) == 1 else None
    R = {}
    for (x, y), r, a, b in D:
        ichki = xona(int(L[tuple(map(int, P(x + (a[0] + b[0] - 2 * x) * .35, y + (a[1] + b[1] - 2 * y) * .35)))[::-1]]))
        T = []
        for p, q in ((a, b), (b, a)):                                      # x,y - p: yopiq eshik chizig'i bo'lishi mumkin, q tomonning teskarisiga yuramiz
            ux, uy = (x - q[0]) / r, (y - q[1]) / r
            mx, my = (x + p[0]) / 2, (y + p[1]) / 2
            boshi, n = False, None
            for j in range(1, int(r * k * .9)):
                u, v = map(int, P(mx + ux * j / k, my + uy * j / k))
                if not (0 <= u < W and 0 <= v < H):
                    break
                if not M[v, u]:
                    if boshi:                                              # devorga urildi
                        break
                    continue
                if j > 6 and not boshi:
                    break
                boshi, n = True, int(L[v, u])
            T.append(n)
        for n in T:
            t = xona(n) if n else None
            if ichki and t and t != ichki:
                for p, q in ((ichki, t), (t, ichki)):
                    if HOJAT.search(p):
                        R.setdefault(p, set()).add(q)
    ikki = [s for *_, s in X if HOJAT.search(s)]
    return {a: sorted(b) for a, b in R.items() if ikki.count(a) == 1}      # bir xil nomli ikkita sanuzelni ajratib bo'lmaydi


def _boya(M):
    """Bog'langan bo'sh sohalarni raqamlaydi (scipy'siz): har qatordagi bo'laklar union-find bilan birlashtiriladi."""
    import numpy as np
    H, W = M.shape
    ota, S, old = [0], [], []

    def top(i):
        while ota[i] != i:
            ota[i] = ota[ota[i]]
            i = ota[i]
        return i
    for y in range(H):
        z = np.flatnonzero(np.diff(np.concatenate(([0], M[y].view(np.int8), [0]))))
        yangi, j = [], 0
        for a, b in zip(z[::2].tolist(), z[1::2].tolist()):
            i = 0
            while j < len(old) and old[j][1] <= a:
                j += 1
            t = j
            while t < len(old) and old[t][0] < b:
                o = top(old[t][2])
                if i:
                    ota[max(i, o)] = min(i, o)
                    i = min(i, o)
                else:
                    i = o
                t += 1
            if not i:
                i = len(ota)
                ota.append(i)
            yangi.append((a, b, i))
        S.append(yangi)
        old = yangi
    L = np.zeros((H, W), np.int32)
    for y, q in enumerate(S):
        for a, b, i in q:
            L[y, a:b] = top(i)
    return L


def _yozuv(M, eshik):
    """Yozuvlar AI uchun matn ko'rinishida, eshiklar esa hisoblangan holda."""
    M = sorted(M, key=lambda t: (t[1] // 3, t[0]))
    return dict(matn="; ".join(f"({x},{y}) {s}" for x, y, s in M)[:9000], eshik=eshik)


# ---------------- DWG / DXF
HOJAT = re.compile(r"sanuz|san\.? ?uz|hojat|xojat|\bwc\b|toilet|bath|s/u\b|с/у|сан\.? ?уз|туалет|уборн|в/к", re.I)
ESHIK = re.compile(r"eshik|door|двер|dver", re.I)
OYNA = re.compile(r"oyna|deraza|window|окн|okn|glaz|glass", re.I)
OLCHAM = re.compile(r"dim|olcham|o'lcham|разм|size|axis|\bos\b|ось|оси", re.I)
XONA = re.compile(r"oshxona|mehmon|\bzal|yotoq|korid|yo.?lak|dahliz|\bhol|bolalar|kabinet|ombor|garderob|kux|кух|гост|\bзал|спал|корид|прихож|тамбур|холл|детск|кабин|кладов|гардер|kitchen|living|bed|hall|corridor|storage|office|closet|балкон|balkon|terras|xona", re.I)
RANG = {"o": "black", "e": "#e00000", "d": "#00963c", None: "black"}
BIRLIK = {1: .0254, 2: .3048, 4: .001, 5: .01, 6: 1.0, 14: .1}


def dwg(fayl, papka):
    import ezdxf
    from ezdxf import recover
    birlik, ins = None, set()
    if fayl.suffix.lower() == ".dwg":
        import ezdwg
        a = ezdwg.read(str(fayl))
        try:
            x = a.insunits
            x = x() if callable(x) else x
            birlik = x[0] if isinstance(x, (tuple, list)) else x
        except Exception:
            pass
        m = a.modelspace()                                                 # layoutdagi ramka va shtamp chizma ustiga aralashmasin
        ins = {str(q.dxf.get("name")) for q in m.query("INSERT")}
        (m if any(True for _ in m.iter_entities()) else a).export_dxf(str(papka / "a.dxf"))
        del a
        fayl = papka / "a.dxf"
    try:
        doc = ezdxf.readfile(fayl)
    except Exception:
        doc, _ = recover.readfile(fayl)
    if birlik is None:
        birlik = doc.header.get("$INSUNITS", 0)
    ms = doc.modelspace()
    if not len(ms):
        ms = next((doc.layout(n) for n in doc.layout_names_in_taborder() if len(doc.layout(n))), ms)
    xref = [b.name for b in doc.blocks if not b.name.startswith("*") and (len(b) == 0 or b.block.dxf.get("flags", 0) & 4) and any(e.dxf.get("name") == b.name for e in ms.query("INSERT"))]
    xref = sorted({*xref, *(n for n in ins if not n.startswith("*") and (n not in doc.blocks or len(doc.blocks.get(n)) == 0))})[:5]
    C, T = _elementlar(doc, ms)
    (papka / "a.dxf").unlink(missing_ok=True)
    if not C:
        return dict(tur="DWG", jami=0, varaqlar=[], xref=xref)
    V = []
    G = _varaqla(C, T)
    for i, (_, (x0, y0, x1, y1)) in enumerate(G[:VARAQ], 1):
        matn = _rasm(C, T, (x0, y0, x1, y1), papka / f"{i}.jpg")
        V.append(dict(rasm=f"{i}.jpg", **matn, nom=f"{i}-chizma", eni=round(x1 - x0, 2), boyi=round(y1 - y0, 2)))
    return dict(tur="DWG", jami=len(G), birlik=BIRLIK.get(birlik), varaqlar=V, xref=xref)


def _elementlar(doc, ms):
    """Hamma bloklar ochilgan holda: chiziqlar [(nuqtalar, "e" eshik | "d" deraza | "o" o'lcham | None)] va matnlar [(x, y, balandlik, burchak, matn)]."""
    from ezdxf import path
    from ezdxf.disassemble import recursive_decompose
    C, T = [], []
    ochiq = {q.dxf.name for q in doc.layers if q.is_off() or q.is_frozen()}

    def olcham(d):
        """O'lcham chizig'ining yozuvi, matni qo'lda o'zgartirilmagan bo'lsa ham."""
        try:
            m = d.get_measurement()
            m = m if isinstance(m, (int, float)) else m.magnitude
        except Exception:
            return None
        s = d.dxf.get("text", "") or "<>"
        if s.strip() == "":
            return None
        return toza(re.sub(r"\\[A-Za-z][^;]*;|[{}]", "", s).replace("<>", f"{m:.0f}" if m >= 20 else f"{m:.2f}".rstrip("0").rstrip(".")))

    def matn(e, t):
        if t == "MTEXT":
            s, h, a = e.plain_text(), e.dxf.char_height, e.get_rotation()
        else:
            s, h, a = e.dxf.text, e.dxf.height, e.dxf.get("rotation", 0)
        s = toza(s)
        if not s:
            return
        p = e.dxf.insert
        if t != "MTEXT" and (e.dxf.get("halign", 0) or e.dxf.get("valign", 0)) and e.dxf.hasattr("align_point"):
            p = e.dxf.align_point
        T.append((p.x, p.y, h or 1, a or 0, s, (e.dxf.get("attachment_point", 1) - 1) % 3 if t == "MTEXT" else min(e.dxf.get("halign", 0), 2)))

    def belgi(e, blok=""):
        s = f"{e.dxf.get('layer', '')} {blok}"
        return "e" if ESHIK.search(s) else "d" if OYNA.search(s) else "o" if OLCHAM.search(s) else None

    def bitta(e, b=None):
        t = e.dxftype()
        b = b or belgi(e)
        if t in ("TEXT", "MTEXT", "ATTRIB"):
            if not (t == "ATTRIB" and e.is_invisible):
                matn(e, t)
        elif t in ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "ELLIPSE", "SPLINE", "SOLID", "TRACE", "3DFACE"):
            try:
                p = path.make_path(e)
                k = e.dxf.radius * .004 if t in ("ARC", "CIRCLE") else None
                N = [(v.x, v.y) for v in p.flattening(max(k or 0, 1e-4) if k else max(_ulch(p) * .004, 1e-3), 4)]
            except Exception:
                return
            if len(N) > 1 and all(math.isfinite(z) for q in N for z in q):
                C.append((N, b))

    for e in ms:
        t = e.dxftype()
        if t in ("HATCH", "MPOLYGON", "VIEWPORT", "IMAGE", "WIPEOUT", "OLE2FRAME", "POINT", "XLINE", "RAY", "ATTDEF") or e.dxf.get("layer") in ochiq:
            continue
        try:
            if t == "DIMENSION":
                s = olcham(e)
                n = len(T)
                for x in e.virtual_entities():
                    bitta(x, "o")
                if s and len(T) == n:
                    p = e.dxf.get("text_midpoint") or e.dxf.get("defpoint")
                    T.append((p.x, p.y, 0, 0, s, 1))
            elif t in ("INSERT", "LEADER", "MULTILEADER", "MLINE", "ACAD_TABLE"):
                b = belgi(e, e.dxf.get("name", ""))
                for x in recursive_decompose([e]):
                    if x.dxftype() not in ("HATCH", "POINT", "ATTDEF") and x.dxf.get("layer") not in ochiq:
                        bitta(x, b)
            else:
                bitta(e)
        except Exception:
            continue
        if len(C) > 250_000:
            break
    aniq = {}                                                              # o'lcham yozuvi ikki marta chiqmasin
    for t in T:
        if t[2]:
            aniq.setdefault(t[4], []).append(t)
    kalit = lambda N: tuple(sorted((round(x, 2), round(y, 2)) for x, y in (N[0], N[-1])))
    olch = {kalit(N) for N, b in C if b == "o"}                            # ezdwg o'lchamni oddiy chiziq qilib ham beradi
    C = [(N, "o" if b is None and len(N) == 2 and kalit(N) in olch else b) for N, b in C]
    T = list({(round(t[0], 1), round(t[1], 1), t[4]): t for t in T}.values())
    return C, [t for t in T if t[2] or not any(math.hypot(t[0] - q[0], t[1] - q[1]) < q[2] * 6 for q in aniq.get(t[4], ()))]


def _ulch(p):
    a, b = p.start, p.end
    return max(abs(a.x - b.x), abs(a.y - b.y), 1e-6)


def _varaqla(C, T, chuqur=2):
    """Yozuvi o'qilmaydigan darajada katta guruh (ko'p kesim, tugun bir joyda) yana mayda chizmalarga bo'linadi."""
    G = []
    for b, g in _guruh(C, T):
        ich = lambda x, y: g[0] <= x <= g[2] and g[1] <= y <= g[3]
        t = [q for q in T if ich(q[0], q[1])]
        h = sorted(q[2] for q in t if q[2])
        if chuqur and h and h[len(h) // 2] * ENG / max(g[2] - g[0], g[3] - g[1]) < 7:
            c = [q for q in C if ich(*q[0][0]) and ich(*q[0][-1])]
            if len(c) > 30:
                q = _varaqla(c, t, chuqur - 1)
                if len(q) > 1:
                    G += q
                    continue
        G.append((b + 60 * sum(bool(XONA.search(q[4]) and len(q[4]) < 40) for q in t), g))      # xona nomlari bor chizma (reja) oldinga
    return sorted(G, key=lambda x: -x[0])


def _guruh(C, T):
    """Bitta faylda reja, fasad, kesim yonma-yon turadi: bir-biridan uzoq turganlarini alohida varaq qilamiz."""
    import numpy as np
    B = np.array([(min(x for x, _ in c), min(y for _, y in c), max(x for x, _ in c), max(y for _, y in c)) for c in [c for c, _ in C] + [((x, y), (x + h * min(len(s), 40) * (.7 if tek == 0 else .35), y + h)) for x, y, h, a, s, tek in T if h]])
    mx, my = (B[:, 0] + B[:, 2]) / 2, (B[:, 1] + B[:, 3]) / 2
    q = lambda v: np.percentile(v, [2, 98])
    (ax, bx), (ay, by) = q(mx), q(my)                                      # chetga tushib qolgan bitta-yarimta element masshtabni buzmasin
    ux, uy = max(bx - ax, 1e-6) * .5, max(by - ay, 1e-6) * .5
    ok = (mx > ax - ux) & (mx < bx + ux) & (my > ay - uy) & (my < by + uy)
    B = B[ok]
    x0, y0, x1, y1 = B[:, 0].min(), B[:, 1].min(), B[:, 2].max(), B[:, 3].max()
    N = 160
    k = max(x1 - x0, y1 - y0, 1e-6) / N
    M = np.zeros((N + 2, N + 2), bool)
    I = np.clip(((B - [x0, y0, x0, y0]) / k).astype(int), 0, N)
    uzun = (I[:, 2] - I[:, 0] > N * .8) & (I[:, 3] - I[:, 1] > N * .8)     # hammasini o'rab turgan ramka
    for a, b, c, d in I[~uzun] if (~uzun).sum() > 10 else I:
        if (c - a) * (d - b) > 400:                                        # katta to'rtburchakning faqat chetlari
            M[b:d + 1, [a, c]] = True
            M[[b, d], a:c + 1] = True
        else:
            M[b:d + 1, a:c + 1] = True
    D = M.copy()
    for s in (1, 2):
        for o in (0, 1):
            D |= np.roll(D, s, o) | np.roll(D, -s, o)
    nishon = np.zeros(D.shape, int)
    R = []
    for sy, sx in zip(*np.nonzero(D)):
        if nishon[sy, sx]:
            continue
        n = len(R) + 1
        S, nishon[sy, sx] = [(sy, sx)], n
        a = [sx, sy, sx, sy]
        while S:
            y, x = S.pop()
            a = [min(a[0], x), min(a[1], y), max(a[2], x), max(a[3], y)]
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < D.shape[0] and 0 <= xx < D.shape[1] and D[yy, xx] and not nishon[yy, xx]:
                    nishon[yy, xx] = n
                    S.append((yy, xx))
        R.append(a)
    G = []
    for a, b, c, d in R:
        g = (x0 + (a - 1) * k, y0 + (b - 1) * k, x0 + (c + 2) * k, y0 + (d + 2) * k)
        ich = (B[:, 0] >= g[0]) & (B[:, 1] >= g[1]) & (B[:, 2] <= g[2]) & (B[:, 3] <= g[3])
        t = sum(g[0] <= x <= g[2] and g[1] <= y <= g[3] for x, y, *_ in T)
        G.append((int(ich.sum()) + 5 * t, g))
    G.sort(key=lambda x: -x[0])
    eng = G[0][0]
    G = [(b, g) for b, g in G if b >= max(8, eng * .04)]
    ichida = lambda a, b: a != b and a[0] >= b[0] and a[1] >= b[1] and a[2] <= b[2] and a[3] <= b[3]
    return [(b, g) for b, g in G if not any(ichida(g, h) for _, h in G)] or G


def _rasm(C, T, g, chiqish):
    from PIL import Image, ImageDraw, ImageFont
    x0, y0, x1, y1 = g
    m = max(x1 - x0, y1 - y0) * .02
    x0, y0, x1, y1 = x0 - m, y0 - m, x1 + m, y1 + m
    k = ENG / max(x1 - x0, y1 - y0)
    im = Image.new("RGB", (max(60, int((x1 - x0) * k)), max(60, int((y1 - y0) * k))), "white")
    d = ImageDraw.Draw(im)
    for c, b in sorted(C, key=lambda c: c[1] or ""):
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in c):
            d.line([((x - x0) * k, (y1 - y) * k) for x, y in c], fill=RANG[b], width=2 if b is None else 4)
    shrift, S = Path(__file__).resolve().parent.parent / "sert" / "Montserrat_500Medium.ttf", {}
    H = sorted(t[2] for t in T if t[2])
    orta = H[len(H) // 2] if H else 0
    M = []
    for x, y, h, a, s, tek in T:
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        px = max(13, min(60, int((h or orta) * k * 1.25)))                 # juda mayda yozuv ham o'qilsin
        f = S.setdefault(px, ImageFont.truetype(str(shrift), px))
        X, Y = (x - x0) * k, (y1 - y) * k
        q = s[:80]
        if abs(a) % 180 > 45 and abs(a) % 180 < 135:
            w = int(f.getlength(q)) + 4
            t = Image.new("L", (w, px + 8), 0)
            ImageDraw.Draw(t).text((2, 0), q, font=f, fill=255)
            t = t.rotate(90, expand=True)
            im.paste("#0b3fb3", (int(X - px), int(Y - (w if tek == 0 else w / 2))), t)
        else:
            d.text((X, Y), q, font=f, fill="#0b3fb3", anchor=("l", "m", "r")[tek] + "s")
        M.append((round(100 * X / im.width), round(100 * Y / im.height), s[:160]))
    im.save(chiqish, quality=85)
    return _yozuv(M, _eshiklar(C, [(x + (h * len(s) * .35 if tek == 0 and abs(a) < 45 else 0), y + h / 2, s) for x, y, h, a, s, tek in T], g))


if __name__ == "__main__":
    threading.Thread(target=qorovul, daemon=True).start()
    fayl, papka = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        n = pdf(fayl, papka) if fayl.suffix.lower() == ".pdf" else dwg(fayl, papka)
    except Exception as x:
        n = dict(xato=f"{type(x).__name__}: {x}"[:300])
    (papka / "natija.json").write_text(json.dumps(n, ensure_ascii=False), encoding="utf-8")
