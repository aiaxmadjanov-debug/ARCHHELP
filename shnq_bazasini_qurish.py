"""shnq_catalog papkasidagi matnlardan qidiruv bazasini (shnq/shnq_baza.db) yasaydi.
Yangi ShNQ qo'shilsa: lex_importer.py dan keyin shu faylni bir marta ishga tushiring."""
import json
import re
import sqlite3
from pathlib import Path

from archhelp.matn import sodda

B = Path(__file__).resolve().parent
K = B / "shnq_catalog"
AXLAT = ("Hujjatga taklif yuborish", "Audioni tinglash", "Hujjat elementidan havola olish", "Oldingi tahrirga qarang", "Hujjatning elektron")
BAND = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){0,3})\.\s+(?=\S)")
BOB = re.compile(r"^(\d+(?:-\d+)?-(?:bob|§|BOB|ilova|ILOVA)|§\s*\d+)\b\.?\s*(.*)")


UST = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def tekisla(t):
    """Lex.uz matnida daraja va indekslar alohida qatorga tushib qolgan: 'm\\n2\\n' -> 'm²'."""
    t = re.sub(r"(?<=\b[a-z]m|.\bm)[ ]?\n([23])\n[ ]?", lambda x: x[1].translate(UST) + " ", t)
    t = re.sub(r"(?<=\d)[ ]?\n(\d)\n(?=[.\-)])", lambda x: x[1].translate(UST), t)
    t = re.sub(r"\n(?=[a-zа-я,;.)%°])", " ", t)
    return re.sub(r" +([,;.)])", r"\1", re.sub(r"[ ]{2,}", " ", t))


def boklar(matn):
    bob = par = ""
    band, q, R = "", [], []

    def yop():
        t = tekisla("\n".join(q)).strip()
        if len(t) > 25:
            R.append((bob, par, band, t))
    for l in matn.splitlines():
        l = l.strip()
        if not l or l.startswith("====") or l.startswith(AXLAT) or set(l) <= set("|- "):
            continue
        b = BOB.match(l)
        if b and len(l) < 260:
            yop(); q = []; band = ""
            if "bob" in b[1].lower() or "ilova" in b[1].lower():
                bob, par = l, ""
            else:
                par = l
            continue
        x = BAND.match(l)
        if x:
            yop(); q = [l]; band = x[1]
            continue
        if sum(map(len, q)) > 2600:
            yop(); q = []
        if l.startswith("|"):
            l = " | ".join(c.strip() for c in l.strip("|").split("|") if c.strip())
        q.append(l)
    yop()
    return R


def qur():
    p = B / "shnq" / "shnq_baza.db"
    p.unlink(missing_ok=True)
    c = sqlite3.connect(p)
    c.executescript("""CREATE TABLE hujjat(id INTEGER PRIMARY KEY, kod TEXT, nom TEXT, url TEXT, ozgartirish INTEGER);
    CREATE TABLE band(id INTEGER PRIMARY KEY, hid INTEGER, bob TEXT, par TEXT, band TEXT, matn TEXT);
    CREATE VIRTUAL TABLE ind USING fts5(matn, sarlavha, content='', tokenize="unicode61 tokenchars ''''");""")
    n = 0
    for i, d in enumerate(json.loads((K / "catalog.json").read_text(encoding="utf-8-sig"))["documents"], 1):
        t = (K / d["text_file"]).read_text(encoding="utf-8", errors="replace").split("=" * 60)[-1]
        nom = re.sub(r"\s+", " ", d["title"]).strip()
        oz = bool(re.search(r"zgartirish|qo.shimcha", sodda(nom)))
        kod = d["code"].replace("ShNQ", "SHNQ")
        q = re.search(r"[“\"](.+?)[”\"]", nom)
        c.execute("INSERT INTO hujjat VALUES(?,?,?,?,?)", (i, kod, q[1] if q else nom, d["url"], oz))
        for bob, par, band, m in boklar(t):
            n += 1
            c.execute("INSERT INTO band VALUES(?,?,?,?,?,?)", (n, i, bob, par, band, m))
            c.execute("INSERT INTO ind(rowid,matn,sarlavha) VALUES(?,?,?)", (n, sodda(m), sodda(f"{kod} {q[1] if q else nom} {bob} {par}")))
    c.commit(); c.execute("INSERT INTO ind(ind) VALUES('optimize')"); c.commit(); c.execute("VACUUM"); c.close()
    print("Hujjat:", i, " Band:", n, " Hajm MB:", round(p.stat().st_size / 1e6, 1))


if __name__ == "__main__":
    qur()
