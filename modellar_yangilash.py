"""3D modellar bazasini yangilash: kanallarning ochiq sahifasidan (t.me/s/...) yangi postlarni qo'shadi. Telegram akkaunt kerak emas.

Ishga tushirish: python modellar_yangilash.py      Keyin serverga_yuklash.bat
Uzilib qolsa, qayta ishga tushiring: bor postlar ikki marta qo'shilmaydi."""
import asyncio
import re
import sqlite3
import sys

from archhelp import moslik, saytlar
from archhelp.sozlama import MODEL_DB, MODEL_KANALLAR


def sarlavha(t):
    t = re.sub(r"<br\s*/?>.*", "", t or "", flags=re.S)
    return re.sub(r"\.(rar|zip|7z|max)$", "", saytlar.html.unescape(re.sub(r"<[^>]+>", "", t)).strip(), flags=re.I)[:200] or "3D Model"


async def main(eng=None):
    c = sqlite3.connect(MODEL_DB)
    K = dict.fromkeys(MODEL_KANALLAR, 0) | dict(c.execute("SELECT channel,MAX(message_id) FROM models GROUP BY 1").fetchall())      # yangi kanal boshidan o'qiladi
    q, jami, xato = asyncio.Semaphore(6), 0, 0
    async with saytlar.sessiya(20) as s:
        async def sahifa(k, b):
            for _ in range(3):
                async with q:
                    h = await saytlar.ol(s, f"https://t.me/s/{k}" + (f"?before={b}" if b else ""), "text")
                if h:
                    return saytlar.postlar(h)
            return None

        async def post(p):
            async with q:
                b = await saytlar.ol(s, p[3])
            try:
                return (p[0], p[1], sarlavha(p[2]), f"{moslik.phash(moslik.och(b)):016x}", "", p[4] or "")
            except Exception:
                return None
        for k, oxirgi in K.items():
            bosh = await sahifa(k, 0)
            if not bosh:
                print(k, "ochilmadi")
                xato += 1
                continue
            yangi = max(p[1] for p in bosh)
            B = list(range(oxirgi + 21, yangi + 21, 20))[:eng]
            P = {}
            for i in range(0, len(B), 24):                                            # bo'lib-bo'lib, uzilsa ham yozilgani qoladi
                G = await asyncio.gather(*(sahifa(k, b) for b in B[i:i + 24]))
                xato += sum(x is None for x in G)
                P = {p[1]: p for g in G for p in g or [] if p[1] > oxirgi and p[3] and saytlar.maxmi(p[2])}
                R = [x for x in await asyncio.gather(*map(post, P.values())) if x]
                n = c.executemany("INSERT OR IGNORE INTO models(channel,message_id,title,phash,model_files,date) VALUES(?,?,?,?,?,?)", R).rowcount
                c.commit()
                jami += n
                print(f"{k}: {min(i + 24, len(B))}/{len(B)} sahifa, +{n}", flush=True)
    print(f"Tayyor. Yangi postlar: {jami}, ochilmagan sahifalar: {xato}. Bazada jami: {c.execute('SELECT COUNT(*) FROM models').fetchone()[0]}")
    c.execute("PRAGMA wal_checkpoint(TRUNCATE)")                                       # bot bazani faqat asosiy fayldan o'qiydi
    c.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
