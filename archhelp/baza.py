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
    return _c.execute("SELECT COUNT(*),SUM(faol) FROM users").fetchone()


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
    R = k.execute("SELECT id,username,ism,kelgan,oxirgi,faol FROM users").fetchall()
    A = k.execute("SELECT kun,bolim,soni FROM amal").fetchall()
    k.close()
    _c.executemany("INSERT OR REPLACE INTO users VALUES(?,?,?,?,?,?)", R)
    _c.executemany("INSERT OR IGNORE INTO amal VALUES(?,?,?)", A)
    _c.commit()
    return len(R)
