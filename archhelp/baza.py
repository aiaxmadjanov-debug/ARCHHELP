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
_c.execute("CREATE TABLE IF NOT EXISTS test(id INTEGER, vaqt TEXT, mavzu TEXT, ball INTEGER, jami INTEGER)")
_c.execute("CREATE TABLE IF NOT EXISTS tarjima(til TEXT, uz TEXT, matn TEXT, PRIMARY KEY(til,uz))")
_c.execute("CREATE TABLE IF NOT EXISTS korilgan(id INTEGER, savol TEXT, PRIMARY KEY(id,savol))")
_c.execute("CREATE TABLE IF NOT EXISTS rasm(nom TEXT PRIMARY KEY, fid TEXT)")
_c.commit()
_til = {}


def til(uid):
    if uid not in _til:
        x = _c.execute("SELECT til FROM users WHERE id=?", (uid,)).fetchone()
        _til[uid] = x[0] if x else None
    return _til[uid]


def til_yoz(u, t):
    saqla(u)
    _c.execute("UPDATE users SET til=? WHERE id=?", (t, u.id))
    _c.commit()
    _til[u.id] = t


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
    _c.execute("""INSERT INTO users(id,username,ism,kelgan,oxirgi) VALUES(?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET username=excluded.username, ism=excluded.ism, oxirgi=excluded.oxirgi, faol=1""",
               (u.id, u.username, u.first_name or "", _hozir(), _hozir()))
    _c.commit()


def amal(bolim):
    _c.execute("INSERT INTO amal VALUES(?,?,1) ON CONFLICT(kun,bolim) DO UPDATE SET soni=soni+1", (kun(), bolim))
    _c.commit()


def ai_soni(uid):
    r = _c.execute("SELECT soni FROM ai WHERE id=? AND kun=?", (uid, kun())).fetchone()
    return r[0] if r else 0


def ai_qosh(uid):
    _c.execute("INSERT INTO ai VALUES(?,?,1) ON CONFLICT(id,kun) DO UPDATE SET soni=soni+1", (uid, kun()))
    _c.commit()


def idlar():
    return [r[0] for r in _c.execute("SELECT id FROM users WHERE faol=1")]


def ochir(uid):
    _c.execute("UPDATE users SET faol=0 WHERE id=?", (uid,))
    _c.commit()


def hisobot():
    q = lambda s, *a: _c.execute(s, a).fetchone()[0]
    hafta = (datetime.now(TZ) - timedelta(days=7)).strftime("%Y-%m-%d")
    return dict(jami=q("SELECT COUNT(*) FROM users"), bugun=q("SELECT COUNT(*) FROM users WHERE oxirgi>=?", kun()),
                hafta=q("SELECT COUNT(*) FROM users WHERE oxirgi>=?", hafta), yangi=q("SELECT COUNT(*) FROM users WHERE kelgan>=?", kun()),
                bolim=_c.execute("SELECT bolim,SUM(soni) s FROM amal WHERE kun>=? GROUP BY 1 ORDER BY 2 DESC LIMIT 8", (hafta,)).fetchall())


def belgi():
    return _c.execute("SELECT COUNT(*),SUM(faol),SUM(unicode(COALESCE(til,'-'))),(SELECT COUNT(*) FROM test) FROM users").fetchone()


def nusxa():
    _c.commit()
    k = sqlite3.connect(":memory:")
    _c.backup(k)
    k.execute("PRAGMA journal_mode=DELETE")
    b = k.serialize()
    k.close()
    return b


def qosh_fayldan(yol):
    k = sqlite3.connect(yol)
    ust = [x[1] for x in k.execute("PRAGMA table_info(users)")]
    R = k.execute(f"SELECT id,username,ism,kelgan,oxirgi,faol,{'til' if 'til' in ust else 'NULL'} FROM users").fetchall()
    T = k.execute("SELECT * FROM test").fetchall() if k.execute("SELECT 1 FROM sqlite_master WHERE name='test'").fetchone() else []
    A = k.execute("SELECT kun,bolim,soni FROM amal").fetchall()
    _c.executemany("INSERT OR REPLACE INTO users(id,username,ism,kelgan,oxirgi,faol,til) VALUES(?,?,?,?,?,?,?)", R)
    if not _c.execute("SELECT COUNT(*) FROM test").fetchone()[0]:
        _c.executemany("INSERT INTO test VALUES(?,?,?,?,?)", T)
    for j, n in (("tarjima", 3), ("korilgan", 2)):
        if k.execute("SELECT 1 FROM sqlite_master WHERE name=?", (j,)).fetchone():
            _c.executemany(f"INSERT OR IGNORE INTO {j} VALUES({','.join('?' * n)})", k.execute(f"SELECT * FROM {j}").fetchall())
    _til.clear()
    _c.executemany("INSERT OR IGNORE INTO amal VALUES(?,?,?)", A)
    _c.commit()
    k.close()
    return len(R)
