"""Otishma maydoni: ikki baza, uylar, tosiqlar. Bitta ro'yxat ham serverga, ham sahifaga (sahifa/jang.html yig'ilganda ichiga yoziladi).
Quti: (x0, y0, z0, x1, y1, z1, tur). Maydon markazga nisbatan burilgan holda bir xil: ikkala jamoaga imkoniyat teng."""
X, Z = 22.0, 33.0                                            # maydonning yarim eni va yarim bo'yi
QUTI, BOCHKA, ROM = [], [], []                               # ROM: eshik va deraza romlari, faqat ko'rinish uchun


def q(x0, y0, z0, x1, y1, z1, t, juft=True):
    QUTI.append((x0, y0, z0, x1, y1, z1, t))
    if juft:
        QUTI.append((-x1, y0, -z1, -x0, y1, -z0, t))


def devor(x0, z0, x1, z1, t, h=3.1, teshik=()):
    """Devor: teshik = (boshi, oxiri, past, baland) eshik yoki deraza. Uzun o'qi bo'yicha."""
    uz = x1 - x0 > z1 - z0
    a, b = (x0, x1) if uz else (z0, z1)

    def bol(s, e, y0, y1):
        if e - s > .02 and y1 - y0 > .02:
            q(*((s, y0, z0, e, y1, z1) if uz else (x0, y0, s, x1, y1, e)), t)
    def rom(s, e, y0, y1):
        for m in (1, -1):
            r = (s, y0, z0 - .04, e, y1, z1 + .04) if uz else (x0 - .04, y0, s, x1 + .04, y1, e)
            ROM.append(r if m > 0 else (-r[3], r[1], -r[5], -r[0], r[4], -r[2]))

    for s, e, p, y in sorted(teshik):
        if y < h and t != "beton":
            rom(s - .09, s + .02, max(p - .06, 0), y + .1)
            rom(e - .02, e + .09, max(p - .06, 0), y + .1)
            rom(s - .14, e + .14, y - .01, y + .11)
            if p:
                rom(s - .16, e + .16, p - .09, p + .015)
        bol(a, s, 0, h)
        bol(s, e, 0, p)
        bol(s, e, y, h)
        a = e
    bol(a, b, 0, h)


E, D = (0, 2.3), (1.0, 2.05)                                 # eshik va deraza balandligi
# chegara
for s in (-1, 1):
    q(s * X - .3, 0, -Z - .3, s * X + .3, 5, Z + .3, "beton", False)
    q(-X - .3, 0, s * Z - .3, X + .3, 5, s * Z + .3, "beton", False)
# baza: old devor va uchta chiqish
devor(-22, 22.75, 22, 23.25, "beton", 3.2, [(-16.4, -13.6, *E), (-2.4, 2.4, 0, 3.2), (13.6, 16.4, *E)])
q(-12, 0, 28, -5, 3.1, 32.7, "gisht")                        # kazarma
q(-12.2, 3.1, 27.8, -4.8, 3.35, 32.7, "tom")
q(4.2, 0, 27.2, 5.4, 1.2, 28.4, "yogoch"); q(4.2, 1.2, 27.2, 5.4, 2.4, 28.4, "yogoch"); q(5.5, 0, 27.5, 6.7, 1.2, 28.7, "yogoch")
q(-3.4, 0, 20, -.6, 1.05, 20.8, "qop"); q(.9, 0, 19.2, 3.6, 1.05, 20, "qop")
q(-20.6, 0, 26, -19.4, 1.2, 27.2, "yogoch")
# harbiy chodirlar, tuproqli himoya bloklari
q(-21.4, 0, 27.6, -17.6, 2.5, 32.5, "chodir"); q(17.7, 0, 28.6, 21.4, 2.5, 32.6, "chodir")
q(-12.4, 0, 24.8, -8.8, 1.35, 25.9, "gesko"); q(3.2, 0, 23.6, 6.8, 1.35, 24.7, "gesko"); q(-20.9, 0, 23.4, -18.4, 1.35, 24.5, "gesko")
q(-7.6, 0, 13.2, -5.0, 1.35, 14.3, "gesko")
# hovlidagi tapchan
q(17.3, 0, 7.4, 19.7, .72, 9.4, "tapchan")
# kuzatuv minorasi va zinasi
q(8, 2.75, 24, 11.5, 3, 27.4, "yogoch")
for x, z in ((8, 24), (11.25, 24), (8, 27.15), (11.25, 27.15)):
    q(x, 0, z, x + .25, 2.75, z + .25, "yogoch")
q(8, 3, 24, 11.5, 3.95, 24.15, "yogoch"); q(8, 3, 24, 8.15, 3.95, 27.4, "yogoch"); q(8, 3, 27.25, 11.5, 3.95, 27.4, "yogoch")
for i in range(8):
    q(11.5 + i * .5, 0, 25, 12 + i * .5, 3 - (i + 1) * .333, 26.4, "yogoch")
# katta uy: kirsa bo'ladi, tomiga zina bor
devor(-17, 6, -8, 6.3, "gisht", 3.1, [(-15.9, -14.1, *D), (-11.4, -9.6, *E)])
devor(-17, 15.7, -8, 16, "gisht", 3.1, [(-15.9, -14.1, *E), (-11.4, -9.6, *D)])
devor(-8.3, 6.3, -8, 15.7, "gisht", 3.1, [(7.1, 8.6, *D), (9.6, 11.4, *E), (13, 14.5, *D)])
devor(-17, 6.3, -16.7, 15.7, "gisht", 3.1, [(8, 9.5, *D), (12.6, 14.1, *D)])
devor(-12.6, 6.3, -12.4, 11.6, "suvoq", 3.1, [(8.1, 9.9, *E)])
q(-17, 3.1, 6, -8, 3.35, 16, "tom")
for a in ((-17, 6, -8, 6.25), (-17, 15.75, -8, 16), (-8.25, 6, -8, 16), (-17, 8.2, -16.75, 16)):
    q(a[0], 3.35, a[1], a[2], 4.25, a[3], "suvoq")
for i in range(9):
    q(-18.6, 0, 6.2 + (8 - i) * .55, -17, 3.35 - (8 - i) * .372, 6.75 + (8 - i) * .55, "beton")
q(-10.6, 0, 13.6, -9.4, 1.0, 14.8, "yogoch"); q(-16, 0, 10.2, -14.6, .85, 11.4, "yogoch")
# kichik uy
devor(9, 8, 16, 8.3, "suvoq", 2.9, [(11.6, 13.4, *E)])
devor(9, 14.7, 16, 15, "suvoq", 2.9, [(10, 11.6, *D), (13.6, 15, *D)])
devor(9, 8.3, 9.3, 14.7, "suvoq", 2.9, [(9.6, 11.4, *E), (12.6, 13.9, *D)])
devor(15.7, 8.3, 16, 14.7, "suvoq", 2.9, [(11.1, 12.9, *E)])
q(8.8, 2.9, 7.8, 16.2, 3.15, 15.2, "tom")
q(13.7, 0, 9, 14.9, 1.1, 10.2, "yogoch")
# o'rta: yodgorlik, konteynerlar, mashinalar, qoplar
q(-1.7, 0, -1.7, 1.7, .9, 1.7, "beton", False); q(-.6, .9, -.6, .6, 4.2, .6, "beton", False)
q(-13.5, 0, 1.2, -7.2, 2.5, 3.6, "metall"); q(5.2, 0, 2.2, 9.5, 1.35, 4.2, "mashina"); q(6.2, 1.35, 2.35, 8.6, 2.0, 4.05, "mashina")
q(-4.8, 0, 5.6, -2, 1.05, 6.4, "qop"); q(2.2, 0, 8.4, 5, 1.05, 9.2, "qop"); q(-1.4, 0, 11.8, 1.4, 1.05, 12.6, "qop")
q(-6, 0, 10.4, -4.8, 1.2, 11.6, "yogoch"); q(-6.1, 1.2, 10.5, -5, 2.3, 11.6, "yogoch"); q(-4.7, 0, 10.6, -4, .6, 11.4, "yogoch")
q(17.6, 0, 1.2, 20.6, 1.05, 2, "qop"); q(18.2, 0, 11, 19.4, 1.2, 12.2, "yogoch"); q(5.2, 0, 14.6, 6.4, 1.2, 15.8, "yogoch"); q(5.4, 0, 15.9, 6.4, .6, 16.7, "yogoch")
q(-20.8, 0, 17.4, -18, 1.05, 18.2, "qop"); q(9.4, 0, 18.6, 12.2, 1.05, 19.4, "qop")
q(-9.4, 0, 18.4, -5.2, 1.35, 20.3, "mashina"); q(-8.5, 1.35, 18.55, -6.2, 2.0, 20.15, "mashina")
for x, z in ((20.4, 5), (-3.2, 16.6), (18.8, 19.6), (-20.4, 6.4), (7.4, 17.4), (-20.6, 20.6), (20.6, 13.4), (1.2, 26)):         # daraxt tanasi
    q(x - .22, 0, z - .22, x + .22, 3.4, z + .22, "daraxt")
for x, z in ((3.6, 4.8), (-6.4, 6.6), (7.6, 12), (-14.8, 4.6), (17.4, 16.6), (-2.6, 21.6), (-19.5, 1)):      # portlaydigan bochkalar
    BOCHKA += [(x, z), (-x, -z)]

TUGILISH = [(-1.5, 30), (1.5, 30), (-3.5, 26.5), (3, 25.5), (0, 27.5), (7, 30.5), (-15, 30), (-16.5, 26.5), (15, 30), (16.2, 27.8)]      # 1-jamoa (z > 0), 0-jamoaniki teskarisi
