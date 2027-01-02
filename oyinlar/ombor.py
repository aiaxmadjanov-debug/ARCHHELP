"""O'yinlar botining bazasi (SQLite): odamlar, tangalar, darajalar, reyting."""
import sqlite3
from datetime import datetime, timedelta, timezone

from archhelp.sozlama import DATA_DIR

TZ = timezone(timedelta(hours=5))
_c = sqlite3.connect(DATA_DIR / "oyin.db", check_same_thread=False)
SXEMA = """
CREATE TABLE IF NOT EXISTS odam(id INTEGER PRIMARY KEY, ism TEXT, username TEXT, kelgan TEXT, oxirgi TEXT, faol INTEGER DEFAULT 1, shaxsiy INTEGER DEFAULT 0,
  tanga INTEGER DEFAULT 0, xp INTEGER DEFAULT 0, nishon TEXT DEFAULT '', bor TEXT DEFAULT '', sovga TEXT DEFAULT '', ketma INTEGER DEFAULT 0, seriya INTEGER DEFAULT 0, rekord INTEGER DEFAULT 0, yutuq TEXT DEFAULT '', figura TEXT DEFAULT '', sardor INTEGER DEFAULT 0, ban INTEGER DEFAULT 0, nik TEXT DEFAULT '', shapka TEXT DEFAULT '', shbor TEXT DEFAULT '', qurol TEXT DEFAULT '', qurollar TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS kuch(id INTEGER, tur TEXT, soni INTEGER, PRIMARY KEY(id,tur));
CREATE TABLE IF NOT EXISTS sok(id INTEGER, chat INTEGER, soni INTEGER, oxirgi REAL, gacha REAL, jami INTEGER, PRIMARY KEY(id,chat));
CREATE TABLE IF NOT EXISTS taqiq(soz TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS harakat(id INTEGER, vaqt TEXT, tur TEXT, PRIMARY KEY(id,vaqt,tur));
CREATE TABLE IF NOT EXISTS kunlik(sana TEXT, tur TEXT, soni INTEGER, PRIMARY KEY(sana,tur));
CREATE TABLE IF NOT EXISTS tosh(id INTEGER, tur INTEGER, soni INTEGER, PRIMARY KEY(id,tur));
CREATE TABLE IF NOT EXISTS stat(id INTEGER, oyin TEXT, oynadi INTEGER, yutdi INTEGER, PRIMARY KEY(id,oyin));
CREATE TABLE IF NOT EXISTS hafta(id INTEGER, chat INTEGER, hafta TEXT, ball INTEGER, PRIMARY KEY(id,chat,hafta));
CREATE TABLE IF NOT EXISTS guruh(id INTEGER PRIMARY KEY, nom TEXT, kelgan TEXT, faol INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS toj(chat INTEGER PRIMARY KEY, id INTEGER, hafta TEXT);
CREATE TABLE IF NOT EXISTS chek(kalit TEXT, sana TEXT, soni INTEGER, PRIMARY KEY(kalit,sana));
CREATE TABLE IF NOT EXISTS vazifa(id INTEGER, sana TEXT, tur TEXT, soni INTEGER, PRIMARY KEY(id,sana,tur));
CREATE TABLE IF NOT EXISTS azo(id INTEGER PRIMARY KEY, holat INTEGER DEFAULT 1, chiqdi INTEGER DEFAULT 0, oxirgi TEXT);
CREATE TABLE IF NOT EXISTS holat(kalit TEXT PRIMARY KEY, qiymat TEXT);
"""
_c.executescript("PRAGMA journal_mode=WAL;" + SXEMA)
for _u in ("nik", "shapka", "shbor", "qurol", "qurollar", "ovoz"):                        # eski bazaga yangi ustunlar
    if _u not in [x[1] for x in _c.execute("PRAGMA table_info(odam)")]:
        _c.execute(f"ALTER TABLE odam ADD COLUMN {_u} TEXT DEFAULT ''")
OZGARDI = [0]


def q(s, *a):
    return _c.execute(s, a).fetchall()


def y(s, *a):
    n = _c.execute(s, a).rowcount
    _c.commit()
    OZGARDI[0] += 1
    return n


hozir = lambda: datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
bugun = lambda k=0: (datetime.now(TZ) - timedelta(days=k)).strftime("%Y-%m-%d")


def dushanba(oldin=0):
    d = datetime.now(TZ)
    return (d - timedelta(days=d.weekday() + 7 * oldin)).strftime("%Y-%m-%d")


def saqla(u, shaxsiy=False):
    """Odamni yozadi. Botga shaxsan birinchi marta kirsa "keldi", qaytsa "qaytdi" qaytaradi."""
    x = q("SELECT faol,shaxsiy FROM odam WHERE id=?", u.id)
    y("INSERT INTO odam(id,ism,username,kelgan,oxirgi,shaxsiy) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET ism=excluded.ism,username=excluded.username,oxirgi=excluded.oxirgi,shaxsiy=MAX(shaxsiy,excluded.shaxsiy)",
      u.id, u.full_name, u.username, hozir(), hozir(), int(shaxsiy))
    if not shaxsiy:
        return None
    tur = "keldi" if not x or not x[0][1] else "qaytdi" if not x[0][0] else None
    if tur == "qaytdi":
        y("UPDATE odam SET faol=1 WHERE id=?", u.id)
    if tur:
        harakat(u.id, tur)
    return tur


def ketdi(uid):
    x = bool(y("UPDATE odam SET faol=0 WHERE id=? AND faol=1 AND shaxsiy=1", uid))
    if x:
        harakat(uid, "ketdi")
    return x


def harakat(i, tur):
    """keldi / qaytdi / ketdi / guruh / guruhdan"""
    y("INSERT OR IGNORE INTO harakat VALUES(?,?,?)", i, datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"), tur)


def hodisa(tur):
    y("INSERT INTO kunlik VALUES(?,?,1) ON CONFLICT(sana,tur) DO UPDATE SET soni=soni+1", bugun(), tur)


def odam(uid):
    k = ("id", "ism", "username", "kelgan", "tanga", "xp", "nishon", "bor", "sovga", "ketma", "seriya", "rekord", "yutuq", "figura", "sardor", "faol", "oxirgi", "ban", "shaxsiy", "nik", "shapka", "shbor", "qurol", "qurollar", "ovoz")
    x = q(f"SELECT {','.join(k)} FROM odam WHERE id=?", uid)
    return dict(zip(k, x[0])) if x else None


def chek(kalit, chegara, n=1):
    """Kunlik cheklov: nechta berish mumkinligini qaytaradi va hisobga yozadi."""
    s = bugun()
    x = q("SELECT soni FROM chek WHERE kalit=? AND sana=?", kalit, s)
    n = max(min(n, chegara - (x[0][0] if x else 0)), 0)
    if n:
        y("DELETE FROM chek WHERE sana<?", s)
        y("INSERT INTO chek VALUES(?,?,?) ON CONFLICT(kalit,sana) DO UPDATE SET soni=soni+excluded.soni", kalit, s, n)
    return n


def stat(uid, oyin, yutdi):
    hodisa(oyin)
    y("INSERT INTO stat VALUES(?,?,1,?) ON CONFLICT(id,oyin) DO UPDATE SET oynadi=oynadi+1,yutdi=yutdi+excluded.yutdi", uid, oyin, int(yutdi))


def tanga(uid, n, chat=0):
    """Tanga va tajriba qo'shadi, haftalik reytingga yozadi. (oldingi xp, yangi xp)"""
    x = q("SELECT xp FROM odam WHERE id=?", uid)
    if not x:
        return 0, 0
    if n > 0:
        y("UPDATE odam SET tanga=tanga+?,xp=xp+? WHERE id=?", n, n, uid)
        for c in {0, chat}:
            y("INSERT INTO hafta VALUES(?,?,?,?) ON CONFLICT(id,chat,hafta) DO UPDATE SET ball=ball+excluded.ball", uid, c, dushanba(), n)
    return x[0][0], x[0][0] + max(n, 0)


def reyting(chat=0, hafta=None, n=10):
    return q("SELECT h.id,CASE WHEN o.nik<>'' THEN replace(o.nik,' ','_') ELSE o.ism END,o.nishon,h.ball FROM hafta h JOIN odam o ON o.id=h.id WHERE h.chat=? AND h.hafta=? ORDER BY h.ball DESC,h.id LIMIT ?", chat, hafta or dushanba(), n)


def guruh(chat, nom, faol=1):
    yangi = not q("SELECT 1 FROM guruh WHERE id=? AND faol=1", chat)
    if yangi == bool(faol):
        harakat(chat, "guruh" if faol else "guruhdan")
    y("INSERT INTO guruh(id,nom,kelgan,faol) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET nom=excluded.nom,faol=excluded.faol", chat, nom, hozir(), faol)
    return yangi


def holat(k, v=None):
    if v is None:
        x = q("SELECT qiymat FROM holat WHERE kalit=?", k)
        return x[0][0] if x else None
    y("INSERT OR REPLACE INTO holat VALUES(?,?)", k, v)


def nusxa():
    k = sqlite3.connect(":memory:")
    _c.backup(k)
    k.execute("PRAGMA journal_mode=DELETE")
    b = k.serialize()
    k.close()
    return b


def tikla(yol):
    """Zaxiradagi hamma jadvalni qaytaradi (umumiy ustunlar bo'yicha, shuning uchun eski zaxira ham o'qiladi)."""
    k = sqlite3.connect(yol)
    for (j,) in k.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
        bor = [x[1] for x in _c.execute(f"PRAGMA table_info({j})")]
        U = [x[1] for x in k.execute(f"PRAGMA table_info({j})") if x[1] in bor]
        if U:
            _c.executemany(f"INSERT OR REPLACE INTO {j}({','.join(U)}) VALUES({','.join('?' * len(U))})", k.execute(f"SELECT {','.join(U)} FROM {j}").fetchall())
    if not _c.execute("SELECT 1 FROM harakat LIMIT 1").fetchone():      # eski zaxirada bu jadval yo'q edi
        _c.execute("INSERT OR IGNORE INTO harakat SELECT id,kelgan||':00','keldi' FROM odam WHERE shaxsiy=1")
        _c.execute("INSERT OR IGNORE INTO harakat SELECT id,kelgan||':00','guruh' FROM guruh WHERE faol=1")
    _c.commit()
    k.close()
    return q("SELECT COUNT(*) FROM odam")[0][0]
