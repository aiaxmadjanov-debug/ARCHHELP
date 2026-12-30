"""O'yinchi hisobi: nik, tanga, o'yinda ishlatiladigan kuchlar, bosh kiyimlar va kunlik sovg'a. Bot ham, o'yin sahifalari ham shu yerdan oladi."""
import random
import re

from . import odob, ombor

KUCH = {"tez": ("⚡", "Tezlik", 25), "zarba": ("💥", "Zarba", 35), "qalqon": ("🛡", "Qalqon", 40)}      # belgi, nomi, narxi
SHAPKA = {"doppi": ("Do‘ppi", 150), "telpak": ("Telpak", 200), "kovboy": ("Kovboy", 300), "sehrgar": ("Sehrgar", 500), "toj": ("Oltin toj", 1000)}
QUROL = {"avtomat": ("Avtomat", 0, "Hamma masofada yaxshi"), "tezkor": ("Tezkor", 250, "Juda tez otadi, yaqin jangga"), "drobovik": ("Drobovik", 300, "Yaqindan bitta o‘q yetadi"),
         "burgut": ("Burgut", 600, "Aniq va kuchli, optik pritsel"), "snayper": ("Snayper", 800, "Uzoqdan, 5 baravar optika"), "pulemyot": ("Pulemyot", 1000, "80 ta o‘q, to‘xtamaydi")}      # otishma qurollari
SOVGA_KUCH, SOVGA_TANGA = 2, 50                              # birinchi marta nik qo'yganga: har kuchdan nechta va tanga


def kuchlar(uid):
    return {k: 0 for k in KUCH} | dict(ombor.q("SELECT tur,soni FROM kuch WHERE id=?", uid))


def kuch_ber(uid, tur, n=1):
    ombor.y("INSERT INTO kuch VALUES(?,?,?) ON CONFLICT(id,tur) DO UPDATE SET soni=soni+excluded.soni", uid, tur, n)


def kuch_ol(uid, tur):
    """Bittasini ishlatadi. Yo'q bo'lsa False."""
    return bool(ombor.y("UPDATE kuch SET soni=soni-1 WHERE id=? AND tur=? AND soni>0", uid, tur))


def nom(uid):
    """O'yinda ko'rinadigan ism."""
    o = ombor.odam(uid) or {}
    return o.get("nik") or (o.get("ism") or "").split(" ")[0][:14] or "O‘yinchi"


def nik_qoy(uid, s):
    """Nikni saqlaydi. Xato bo'lsa matn, bo'lmasa None qaytaradi."""
    s = " ".join(re.sub(r"[^\w \-.'‘’ʻʼ]", "", str(s)).split())[:40]
    if len(s) < 2:
        return "Kamida 2 ta harf yozing."
    if len(s) > 14:
        return "14 ta harfdan oshmasin."
    if not any(h.isalpha() for h in s):
        return "Ismda harf ham bo‘lsin."
    if odob.sokinish(s):
        return "Bunday so‘z mumkin emas. Boshqasini yozing."
    if any(x.casefold() == s.casefold() for x, in ombor.q("SELECT nik FROM odam WHERE nik<>'' AND id<>?", uid)):
        return "Bu nom band. Boshqasini yozing."
    yangi = not ombor.odam(uid)["nik"] and ombor.chek(f"nik{uid}", 1) and not ombor.q("SELECT 1 FROM kuch WHERE id=?", uid)
    ombor.y("UPDATE odam SET nik=? WHERE id=?", s, uid)
    if yangi:
        for k in KUCH:
            kuch_ber(uid, k, SOVGA_KUCH)
        ombor.tanga(uid, SOVGA_TANGA)
    return None


def sovga(uid):
    """Kunlik sovg'a: (tanga, kuch yoki None, ketma-ket kun). Bugun olgan bo'lsa None."""
    o = ombor.odam(uid)
    if o["sovga"] == ombor.bugun():
        return None
    k = o["ketma"] + 1 if o["sovga"] == ombor.bugun(1) else 1
    n, tur = random.randint(8, 15) + min(k, 10) * 2, random.choice(list(KUCH))
    ombor.y("UPDATE odam SET sovga=?,ketma=? WHERE id=?", ombor.bugun(), k, uid)
    ombor.tanga(uid, n)
    kuch_ber(uid, tur)
    return n, tur, k


def qurollar(uid):
    return ["avtomat"] + [k for k in (ombor.odam(uid) or {}).get("qurollar", "").split() if k in QUROL]


def tanlangan(uid):
    """Otishmada qo'lidagi qurol."""
    q = (ombor.odam(uid) or {}).get("qurol", "")
    return q if q in qurollar(uid) else "avtomat"


def holat(uid):
    o = ombor.odam(uid)
    return {"nik": o["nik"], "ism": nom(uid), "tanga": o["tanga"], "kuch": kuchlar(uid), "shapka": o["shapka"], "bor": o["shbor"].split(), "sovga": o["sovga"] != ombor.bugun(),
            "narx": {k: v[2] for k, v in KUCH.items()}, "qurol": tanlangan(uid), "qurollar": qurollar(uid), "qnarx": {k: list(v) for k, v in QUROL.items()}, "shnarx": {k: list(v) for k, v in SHAPKA.items()}}


def amal(uid, a, v):
    """Sahifadagi tugmalar. Xato yoki xabar matnini qaytaradi: (yaxshimi, matn)."""
    if a == "nik":
        x = nik_qoy(uid, v)
        return not x, x or ""
    if a == "sovga":
        x = sovga(uid)
        return (True, f"+{x[0]} tanga va 1 ta {KUCH[x[1]][0]} {KUCH[x[1]][1]}. Ketma-ket {x[2]}-kun!") if x else (False, "Bugungi sovg‘ani oldingiz. Ertaga yana keling!")
    if a == "ol" and v in KUCH:
        n = KUCH[v][2]
        if not ombor.y("UPDATE odam SET tanga=tanga-? WHERE id=? AND tanga>=?", n, uid, n):
            return False, f"Yana {n - ombor.odam(uid)['tanga']} tanga kerak. O‘ynab yig‘ing!"
        kuch_ber(uid, v)
        return True, f"{KUCH[v][1]} olindi"
    if a == "ishlat" and v in KUCH:
        return kuch_ol(uid, v), ""
    if a == "taq":
        o = ombor.odam(uid)
        if v == "" or v == o["shapka"]:
            ombor.y("UPDATE odam SET shapka='' WHERE id=?", uid)
            return True, "Yechildi"
        if v not in SHAPKA:
            return False, ""
        if v not in o["shbor"].split():
            n = SHAPKA[v][1]
            if not ombor.y("UPDATE odam SET tanga=tanga-?,shbor=shbor||' '||? WHERE id=? AND tanga>=?", n, v, uid, n):
                return False, f"Yana {n - o['tanga']} tanga kerak. O‘ynab yig‘ing!"
        ombor.y("UPDATE odam SET shapka=? WHERE id=?", v, uid)
        return True, f"{SHAPKA[v][0]} sizga yarashdi!"
    if a == "qurol" and v in QUROL:
        o = ombor.odam(uid)
        if v not in qurollar(uid):
            n = QUROL[v][1]
            if not ombor.y("UPDATE odam SET tanga=tanga-?,qurollar=qurollar||' '||? WHERE id=? AND tanga>=?", n, v, uid, n):
                return False, f"Yana {n - o['tanga']} tanga kerak. Boshiga otsangiz, ko‘proq tanga beriladi!"
        ombor.y("UPDATE odam SET qurol=? WHERE id=?", v, uid)
        return True, f"{QUROL[v][0]} qo‘lingizda!"
    return a == "kor", ""
