"""Foydalanuvchilar bazasi (SQLite)."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone

from .sozlama import BOT_DIR, DATA_DIR

TZ = timezone(timedelta(hours=5))
_c = sqlite3.connect(DATA_DIR / "archhelp.db", check_same_thread=False)
_c.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT, ism TEXT, kelgan TEXT, oxirgi TEXT, faol INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ai(id INTEGER, kun TEXT, soni INTEGER, PRIMARY KEY(id,kun));
CREATE TABLE IF NOT EXISTS amal(kun TEXT, bolim TEXT, soni INTEGER, PRIMARY KEY(kun,bolim));
""")


if "til" not in [x[1] for x in _c.execute("PRAGMA table_info(users)")]:
    _c.execute("ALTER TABLE users ADD COLUMN til TEXT")
if "ban" not in [x[1] for x in _c.execute("PRAGMA table_info(users)")]:
    _c.execute("ALTER TABLE users ADD COLUMN ban INTEGER DEFAULT 0")
_c.execute("CREATE TABLE IF NOT EXISTS harakat(id INTEGER, vaqt TEXT, tur TEXT, PRIMARY KEY(id,vaqt,tur))")      # ketdi / qaytdi
_c.execute("CREATE TABLE IF NOT EXISTS test(id INTEGER, vaqt TEXT, mavzu TEXT, ball INTEGER, jami INTEGER)")
_c.execute("CREATE TABLE IF NOT EXISTS tarjima(til TEXT, uz TEXT, matn TEXT, PRIMARY KEY(til,uz))")
_c.execute("CREATE TABLE IF NOT EXISTS korilgan(id INTEGER, savol TEXT, PRIMARY KEY(id,savol))")
_c.execute("CREATE TABLE IF NOT EXISTS rasm(nom TEXT PRIMARY KEY, fid TEXT)")
_c.executescript("""
CREATE TABLE IF NOT EXISTS sozlama(id INTEGER PRIMARY KEY, eslat INTEGER DEFAULT 0, ism TEXT);
CREATE TABLE IF NOT EXISTS kun(id INTEGER, sana TEXT, togri INTEGER, PRIMARY KEY(id,sana));
CREATE TABLE IF NOT EXISTS duel(kod TEXT PRIMARY KEY, egasi INTEGER, ism TEXT, savol TEXT, vaqt TEXT);
CREATE TABLE IF NOT EXISTS duel_n(kod TEXT, id INTEGER, ism TEXT, boshi REAL, ball INTEGER, jami INTEGER, sekund INTEGER, PRIMARY KEY(kod,id));
CREATE TABLE IF NOT EXISTS sert(kod TEXT PRIMARY KEY, id INTEGER, ism TEXT, mavzu TEXT, ball INTEGER, jami INTEGER, sana TEXT, til TEXT);
CREATE TABLE IF NOT EXISTS holat(kalit TEXT PRIMARY KEY, qiymat TEXT);
""")
_c.commit()
_til = {}


def til(uid):
    if uid not in _til:
        x = _c.execute("SELECT til FROM users WHERE id=?", (uid,)).fetchone()
        _til[uid] = x[0] if x else None
    return _til[uid]


def til_yoz(u, t):
    y = saqla(u)
    _c.execute("UPDATE users SET til=? WHERE id=?", (t, u.id))
    _c.commit()
    _til[u.id] = t
    return y


def tarjima_ol(t, L):
    return {u: m for u in L for (m,) in _c.execute("SELECT matn FROM tarjima WHERE til=? AND uz=?", (t, u))}


def tarjima_yoz(t, d):
    _c.executemany("INSERT OR REPLACE INTO tarjima VALUES(?,?,?)", [(t, u, m) for u, m in d.items()])
    _c.commit()


def savol_korilgan(uid):
    return {x[0] for x in _c.execute("SELECT savol FROM korilgan WHERE id=?", (uid,))}


def savol_belgila(uid, s):
    _c.execute("INSERT OR IGNORE INTO korilgan VALUES(?,?)", (uid, s))
    _c.commit()


def savol_unut(uid, S):
    _c.executemany("DELETE FROM korilgan WHERE id=? AND savol=?", [(uid, s) for s in S])
    _c.commit()


def rasm_ol(nom):
    """Telegramga bir marta yuklangan rasm qayta yuklanmaydi."""
    x = _c.execute("SELECT fid FROM rasm WHERE nom=?", (nom,)).fetchone()
    return x and x[0]


def rasm_yoz(nom, fid):
    _c.execute("INSERT OR REPLACE INTO rasm VALUES(?,?)", (nom, fid))
    _c.commit()


# ---------------- o'yinlar: kun savoli, bellashuv, reyting, sertifikat
def _q(s, *a):
    return _c.execute(s, a).fetchall()


def _y(s, *a):
    _c.execute(s, a)
    _c.commit()


def holat(k, v=None):
    if v is None:
        x = _q("SELECT qiymat FROM holat WHERE kalit=?", k)
        return x[0][0] if x else None
    _y("INSERT OR REPLACE INTO holat VALUES(?,?)", k, v)


def soz(uid):
    x = _q("SELECT eslat,ism FROM sozlama WHERE id=?", uid)
    return x[0] if x else (0, None)


def soz_yoz(uid, eslat=None, ism=None):
    _c.execute("INSERT OR IGNORE INTO sozlama(id) VALUES(?)", (uid,))
    if eslat is not None:
        _c.execute("UPDATE sozlama SET eslat=? WHERE id=?", (eslat, uid))
    if ism is not None:
        _c.execute("UPDATE sozlama SET ism=? WHERE id=?", (ism, uid))
    _c.commit()


def eslatilsin(sana):
    return [x[0] for x in _q("SELECT s.id FROM sozlama s JOIN users u ON u.id=s.id WHERE s.eslat=1 AND u.faol=1 AND u.ban=0 AND s.id NOT IN (SELECT id FROM kun WHERE sana=?)", sana)]


def kun_yoz(uid, sana, togri):
    _y("INSERT OR IGNORE INTO kun VALUES(?,?,?)", uid, sana, int(togri))


def kun_javob(uid, sana):
    x = _q("SELECT togri FROM kun WHERE id=? AND sana=?", uid, sana)
    return x[0][0] if x else None


def kun_hammasi(sana):
    n, t = _q("SELECT COUNT(*),COALESCE(SUM(togri),0) FROM kun WHERE sana=?", sana)[0]
    return n, round(100 * t / n) if n else 0


def ketma_ket(uid, bugun):
    S = {x[0] for x in _q("SELECT sana FROM kun WHERE id=?", uid)}
    d = datetime.strptime(bugun, "%Y-%m-%d")
    if bugun not in S:
        d -= timedelta(days=1)
    n = 0
    while d.strftime("%Y-%m-%d") in S:
        n += 1
        d -= timedelta(days=1)
    return n


def hafta_boshi(oldin=0):
    d = datetime.now(TZ)
    return (d - timedelta(days=d.weekday() + 7 * oldin)).strftime("%Y-%m-%d")


def reyting(dan, gacha="9999"):
    """[(id, ism, ball)]: testlar, bellashuvlar va kun savolidagi to'g'ri javoblar."""
    return _q("""SELECT x.id, COALESCE(u.ism,''), SUM(b) s FROM (SELECT id,ball b FROM test WHERE vaqt>=? AND vaqt<? UNION ALL SELECT id,togri FROM kun WHERE sana>=? AND sana<?) x
        LEFT JOIN users u ON u.id=x.id GROUP BY x.id HAVING s>0 ORDER BY s DESC, x.id""", dan, gacha, dan, gacha)


def duel_yarat(kod, uid, ism, savol):
    _y("INSERT INTO duel VALUES(?,?,?,?,?)", kod, uid, ism, savol, _hozir())


def duel(kod):
    x = _q("SELECT kod,egasi,ism,savol FROM duel WHERE kod=?", kod)
    return x[0] if x else None


def duel_boshla(kod, uid, ism, hozir):
    _y("INSERT OR IGNORE INTO duel_n(kod,id,ism,boshi) VALUES(?,?,?,?)", kod, uid, ism, hozir)


def duel_tugat(kod, uid, ball, jami, hozir):
    _y("UPDATE duel_n SET ball=?,jami=?,sekund=CAST(?-boshi AS INTEGER) WHERE kod=? AND id=? AND ball IS NULL", ball, jami, hozir, kod, uid)


def duel_natija(kod):
    return _q("SELECT id,ism,ball,jami,sekund FROM duel_n WHERE kod=? AND ball IS NOT NULL ORDER BY ball DESC, sekund", kod)


def test_eng(uid, mavzu):
    x = _q("SELECT ball,jami FROM test WHERE id=? AND mavzu=? ORDER BY 1.0*ball/jami DESC, vaqt DESC LIMIT 1", uid, mavzu)
    return x[0] if x else None


def sert_ol(kod=None, uid=None, mavzu=None):
    s = "SELECT kod,id,ism,mavzu,ball,jami,sana,til FROM sert WHERE "
    return _q(s + "kod=?", kod) if kod else _q(s + "id=? AND mavzu=?", uid, mavzu) if mavzu else _q(s + "id=? ORDER BY rowid", uid)


def sert_yoz(*a):
    _y("INSERT OR REPLACE INTO sert VALUES(?,?,?,?,?,?,?,?)", *a)


def test_yoz(uid, mavzu, ball, jami):
    _c.execute("INSERT INTO test VALUES(?,?,?,?,?)", (uid, _hozir(), mavzu, ball, jami))
    _c.commit()


def test_hisob(uid):
    n, b, j, m = _c.execute("SELECT COUNT(*),SUM(ball),SUM(jami),MAX(100.0*ball/jami) FROM test WHERE id=?", (uid,)).fetchone()
    if not n:
        return None
    H = [x[0] for x in _c.execute("SELECT id FROM test GROUP BY id ORDER BY SUM(ball) DESC, id")]
    return dict(soni=n, urta=round(100 * b / j), eng=round(m), orin=H.index(uid) + 1, jami=len(H),
                mavzu=_c.execute("SELECT mavzu,SUM(ball),SUM(jami) FROM test WHERE id=? GROUP BY 1 ORDER BY 3 DESC", (uid,)).fetchall())


def kun():
    return datetime.now(TZ).strftime("%Y-%m-%d")


def _hozir():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")


def _aniq():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")


def eski_json():
    """Eski users.json dagi odamlarni bir marta ko'chiradi."""
    for p in (BOT_DIR / "users.json", BOT_DIR.parent / "users.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        for k, v in d.items():
            _c.execute("INSERT OR IGNORE INTO users(id,username,ism,kelgan,oxirgi) VALUES(?,?,?,?,?)",
                       (int(k), v.get("username"), v.get("first_name"), "", ""))
    _c.commit()


def saqla(u):
    """Odamni yozib qo'yadi. Birinchi marta kelgan bo'lsa "keldi", ketib qaytgan bo'lsa "qaytdi" qaytaradi."""
    x = _c.execute("SELECT faol FROM users WHERE id=?", (u.id,)).fetchone()
    tur = "keldi" if not x else None if x[0] else "qaytdi"
    if tur == "qaytdi":
        _c.execute("INSERT OR IGNORE INTO harakat VALUES(?,?,?)", (u.id, _aniq(), tur))
    _c.execute("""INSERT INTO users(id,username,ism,kelgan,oxirgi) VALUES(?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET username=excluded.username, ism=excluded.ism, oxirgi=excluded.oxirgi, faol=1""",
               (u.id, u.username, u.full_name or "", _hozir(), _hozir()))
    _c.commit()
    return tur


def amal(bolim):
    _c.execute("INSERT INTO amal VALUES(?,?,1) ON CONFLICT(kun,bolim) DO UPDATE SET soni=soni+1", (kun(), bolim))
    _c.commit()


def ai_soni(uid):
    r = _c.execute("SELECT soni FROM ai WHERE id=? AND kun=?", (uid, kun())).fetchone()
    return r[0] if r else 0


def ai_qosh(uid):
    _c.execute("INSERT INTO ai VALUES(?,?,1) ON CONFLICT(id,kun) DO UPDATE SET soni=soni+1", (uid, kun()))
    _c.commit()


def idlar(t=None):
    return [r[0] for r in _c.execute("SELECT id FROM users WHERE faol=1 AND ban=0 AND (? IS NULL OR COALESCE(til,'uz')=?)", (t, t))]


def ochir(uid):
    """Odam botni to'xtatgan. Hozirgina ketgan bo'lsa True."""
    x = _c.execute("UPDATE users SET faol=0 WHERE id=? AND faol=1", (uid,)).rowcount
    if x:
        _c.execute("INSERT OR IGNORE INTO harakat VALUES(?,?,'ketdi')", (uid, _aniq()))
    _c.commit()
    return bool(x)


# ---------------- admin panel
def odam(uid):
    x = _q("SELECT id,username,ism,kelgan,oxirgi,faol,til,ban FROM users WHERE id=?", uid)
    return dict(zip(("id", "username", "ism", "kelgan", "oxirgi", "faol", "til", "ban"), x[0])) if x else None


def odamlar(ketgan=False):
    """Yangi kelganlar oldinda; ketgan=True bo'lsa oxirgi ketganlar."""
    if ketgan:
        return _q("SELECT u.id,u.ism,u.username,u.faol,COALESCE(MAX(h.vaqt),'') v FROM users u LEFT JOIN harakat h ON h.id=u.id AND h.tur='ketdi' WHERE u.faol=0 GROUP BY u.id ORDER BY v DESC,u.id")
    return _q("SELECT id,ism,username,faol,kelgan FROM users ORDER BY kelgan DESC,id")


_ban = {x[0] for x in _c.execute("SELECT id FROM users WHERE ban=1")}


def banmi(uid):
    return uid in _ban


def ban_yoz(uid, b):
    _y("UPDATE users SET ban=? WHERE id=?", int(b), uid)
    (_ban.add if b else _ban.discard)(uid)


def sonlar(dan, gacha="9999"):
    q = lambda s, *a: _c.execute(s, a).fetchone()[0] or 0
    return dict(keldi=q("SELECT COUNT(*) FROM users WHERE kelgan>=? AND kelgan<?", dan, gacha), ketdi=q("SELECT COUNT(*) FROM harakat WHERE tur='ketdi' AND vaqt>=? AND vaqt<?", dan, gacha),
                qaytdi=q("SELECT COUNT(*) FROM harakat WHERE tur='qaytdi' AND vaqt>=? AND vaqt<?", dan, gacha), kirdi=q("SELECT COUNT(*) FROM users WHERE oxirgi>=? AND oxirgi<?", dan, gacha),
                test=q("SELECT COUNT(*) FROM test WHERE vaqt>=? AND vaqt<?", dan, gacha), kunjavob=q("SELECT COUNT(*) FROM kun WHERE sana>=? AND sana<?", dan, gacha))


def umumiy_son():
    q = lambda s: _c.execute(s).fetchone()[0] or 0
    return dict(jami=q("SELECT COUNT(*) FROM users"), faol=q("SELECT COUNT(*) FROM users WHERE faol=1"), ban=q("SELECT COUNT(*) FROM users WHERE ban=1"),
                til=dict(_q("SELECT COALESCE(til,'-'),COUNT(*) FROM users WHERE faol=1 GROUP BY 1")), sert=q("SELECT COUNT(*) FROM sert"), duel=q("SELECT COUNT(*) FROM duel"),
                duel_n=q("SELECT COUNT(*) FROM duel_n WHERE ball IS NOT NULL"), test=q("SELECT COUNT(*) FROM test"), testchi=q("SELECT COUNT(DISTINCT id) FROM test"), eslat=q("SELECT COUNT(*) FROM sozlama WHERE eslat=1"))


def bolimlar(dan, n=8):
    return _q("SELECT bolim,SUM(soni) FROM amal WHERE kun>=? GROUP BY 1 ORDER BY 2 DESC LIMIT ?", dan, n)


def test_mavzular():
    return _q("SELECT mavzu,COUNT(*),100.0*SUM(ball)/SUM(jami) FROM test GROUP BY 1 ORDER BY 2 DESC")


def jadval():
    return _q("SELECT u.id,u.ism,u.username,u.til,u.kelgan,u.oxirgi,u.faol,u.ban,(SELECT COUNT(*) FROM test t WHERE t.id=u.id),(SELECT COUNT(*) FROM sert s WHERE s.id=u.id) FROM users u ORDER BY u.kelgan,u.id")


def belgi():
    return _c.execute("SELECT COUNT(*),SUM(faol),SUM(unicode(COALESCE(til,'-'))),(SELECT COUNT(*) FROM test),(SELECT COUNT(*) FROM kun),(SELECT COUNT(*)+COUNT(ball) FROM duel_n),(SELECT GROUP_CONCAT(kod||ism) FROM sert),(SELECT SUM(eslat) FROM sozlama),SUM(ban),(SELECT COUNT(*) FROM harakat),(SELECT GROUP_CONCAT(kalit||qiymat) FROM holat) FROM users").fetchone()


def nusxa():
    _c.commit()
    k = sqlite3.connect(":memory:")
    _c.backup(k)
    k.execute("PRAGMA journal_mode=DELETE")
    b = k.serialize()
    k.close()
    return b


def qosh_fayldan(yol, birlashtir=False):
    """Zaxirani qo'shadi. birlashtir=True bo'lsa, hozirgi ma'lumot ustun turadi."""
    k = sqlite3.connect(yol)
    ust = [x[1] for x in k.execute("PRAGMA table_info(users)")]
    R = k.execute(f"SELECT id,username,ism,kelgan,oxirgi,faol,{'til' if 'til' in ust else 'NULL'},{'ban' if 'ban' in ust else '0'} FROM users").fetchall()
    T = k.execute("SELECT * FROM test").fetchall() if k.execute("SELECT 1 FROM sqlite_master WHERE name='test'").fetchone() else []
    A = k.execute("SELECT kun,bolim,soni FROM amal").fetchall()
    _c.executemany(f"INSERT OR {'IGNORE' if birlashtir else 'REPLACE'} INTO users(id,username,ism,kelgan,oxirgi,faol,til,ban) VALUES(?,?,?,?,?,?,?,?)", R)
    _c.executemany("UPDATE users SET til=? WHERE id=? AND til IS NULL", [(x[6], x[0]) for x in R if x[6]])
    bor = set(_c.execute("SELECT * FROM test").fetchall())
    _c.executemany("INSERT INTO test VALUES(?,?,?,?,?)", [x for x in T if x not in bor])
    for j, n in (("tarjima", 3), ("korilgan", 2), ("sozlama", 3), ("kun", 3), ("duel", 5), ("duel_n", 7), ("sert", 8), ("holat", 2), ("harakat", 3)):
        if k.execute("SELECT 1 FROM sqlite_master WHERE name=?", (j,)).fetchone():
            _c.executemany(f"INSERT OR IGNORE INTO {j} VALUES({','.join('?' * n)})", k.execute(f"SELECT * FROM {j}").fetchall())
    _til.clear()
    _ban.update(x[0] for x in _c.execute("SELECT id FROM users WHERE ban=1"))
    _c.executemany("INSERT OR IGNORE INTO amal VALUES(?,?,?)", A)
    _c.commit()
    k.close()
    return len(R)
