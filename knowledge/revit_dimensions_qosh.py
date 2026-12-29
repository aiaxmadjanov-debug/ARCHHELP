"""ShNQ matnidan olingan o'lchamlar. Har bir qiymat o'z bandida borligi tekshirilgan (2026-yil dekabr)."""
from .revit_dimensions import REVIT_DIMENSIONS as _D

_T, _M, _N, _P, _R = "SHNQ 2.08.01-24", "SHNQ 2.08.06-23", "SHNQ 2.07.02-24", "SHNQ 2.05.07-24", "SHNQ 2.03.10-24"
_G, _Y = "SHNQ 2.07.01-23", "SHNQ 2.07.06-24"
# nom | kategoriya | qiymat | birlik | chegara | hujjat | band | qo'llanishi | izoh
_Q = [
    ("Yashash xonasi balandligi", "Turar joy", 2.7, "m", "minimal", _T, "38", "Ko'p kvartirali uy: yashash xonalari va oshxona", "Poldan shiftgacha."),
    ("Yordamchi xona balandligi", "Turar joy", 2.4, "m", "minimal", _T, "38", "Ko'p kvartirali uy: yordamchi xonalar", ""),
    ("Yotoqxona eni", "Turar joy", 2.4, "m", "minimal", _T, "36", "Kvartira yotoqxonasi", ""),
    ("Umumiy xona eni", "Turar joy", 3, "m", "minimal", _T, "36", "Kvartira mehmonxonasi", ""),
    ("Umumiy xona maydoni", "Turar joy", 16, "m²", "minimal", _T, "35", "Ikki va undan ortiq xonali kvartira", "Bir xonali kvartirada xona kamida 14 m²."),
    ("Yotoqxona maydoni", "Turar joy", 8, "m²", "minimal", _T, "35", "Kvartira yotoqxonasi", "Ikki kishilik yotoqxona kamida 12 m². I iqlim zonasida 9 va 14 m²."),
    ("Oshxona maydoni", "Turar joy", 8, "m²", "minimal", _T, "35", "Ikki va undan ortiq xonali kvartira", "Bir xonali kvartirada 6 m², taxmonsimon oshxona 5 m²."),
    ("Texnik yerto'la balandligi", "Turar joy", 1.8, "m", "minimal", _T, "76", "Texnik yerto'la, poldan ora yopma ostigacha", ""),
    ("Kvartira dahlizi eni", "Yo'lak", 1.4, "m", "minimal", _T, "40", "Kvartira ichi", ""),
    ("Kvartira ichki yo'lagi eni", "Yo'lak", 1.1, "m", "minimal", _T, "40", "Yashash xonalariga olib boradigan yo'lak", "Yordamchi xonalarga yo'lak kamida 0,9 m."),
    ("Umumiy yo'lak — 40 m gacha", "Yo'lak", 1.4, "m", "minimal", _T, "176", "Turar joy binosi umumiy yo'lagi", "Zinapoyalar oralig'i yoki yo'lak oxirigacha 40 m gacha."),
    ("Umumiy yo'lak — 40 m dan uzun", "Yo'lak", 1.6, "m", "minimal", _T, "176", "Turar joy binosi umumiy yo'lagi", "Galereya eni kamida 1,2 m."),
    ("Jamoat binosi yo'lagi", "Yo'lak", 1.5, "m", "minimal", _N, "87", "Jamoat binosining evakuatsiya yo'lagi", ""),
    ("Maktab koridori", "Yo'lak", 1.8, "m", "minimal", _M, "202", "Rekreatsiya bo'lmagan koridor", ""),
    ("Maktab rekreatsiya koridori", "Yo'lak", 2.4, "m", "minimal", _M, "202", "O'quv xonalari bilan rekreatsiya koridori", "Bir tomonlama joylashganda 2,2 m ga ham yo'l qo'yiladi."),
    ("Maktab koridori — xonalar ikki tomonda", "Yo'lak", 2.8, "m", "minimal", _M, "202", "Umumiy o'rta ta'lim maktabi", "Boshqa o'quv binolarida 2,6 m."),
    ("Turar joy zina marshi — seksiyali", "Zina", 1.05, "m", "minimal", _T, "179", "Seksiyali uyning yashash qavatlariga zina", "Eng katta qiyalik: ikki qavatlida 1:1,5, uch va undan ko'p qavatlida 1:1,75."),
    ("Turar joy zina marshi — yo'lakli", "Zina", 1.2, "m", "minimal", _T, "179", "Yo'lakli uyning yashash qavatlariga zina", "Eng katta qiyalik 1:1,75."),
    ("Kvartira ichidagi zina eni", "Zina", 0.9, "m", "minimal", _T, "179", "Kvartira ichi, yerto'la va sokol zinasi", "Eng katta qiyalik 1:1,25."),
    ("Marshdagi pog'onalar soni", "Zina", "3–18", "ta", "talab", _T, "178", "Bitta zinapoya marshi", "Bir marshda pog'onalar bir xil o'lchamda bo'lishi shart."),
    ("Zina, balkon to'sig'i balandligi", "Zina", 1.2, "m", "minimal", _T, "180", "Turar joy: zina, pandus, balkon, lodjiya, tom", ""),
    ("Maktab zina marshi", "Zina", 1.35, "m", "minimal", _M, "199", "Ta'lim tashkiloti binosi", "Bolalar foydalanadigan zina to'sig'i kamida 1,2 m."),
    ("OTM zina marshi", "Zina", 1.5, "m", "minimal", _M, "199", "Oliy ta'lim o'quv korpusi", ""),
    ("Aravacha pandusi eni", "Pandus", 1, "m", "minimal", _N, "42", "Barcha obyektlar, o'rindiqli aravacha uchun", ""),
    ("Aravacha pandusi qiyaligi", "Pandus", "1:12,5", "(8 %)", "talab", _N, "42", "Barcha obyektlar, o'rindiqli aravacha uchun", "Ko'ndalang nishablik 1:50."),
    ("Pandus marshi ko'tarilishi", "Pandus", 0.8, "m", "maksimal", _N, "42", "Pandusning har bir marshi", "Balandroq bo'lsa oraliq maydoncha qilinadi."),
    ("Pandus maydonchasi uzunligi", "Pandus", 1.5, "m", "minimal", _N, "44", "Pandus boshi, oxiri va burilishi", ""),
    ("Kirish tamburi", "Eshik", "1,6 × 2,2", "m", "minimal", _N, "49", "Bino kirish eshigi oldidagi tambur", ""),
    ("Hojatxona eshigi (nogironlar uchun)", "Eshik", 0.9, "m", "minimal", _N, "150", "Hojatxona yoki kabina, to'liq ochilganda", "Tashqariga ochilishi kerak."),
    ("O'quv binosi xona eshigi", "Eshik", 0.9, "m", "minimal", _M, "203", "Ta'lim tashkiloti xonalari", "O'quv xonasi eshigi koridorga ochiladi."),
    ("O'quv xonasi eshigi — 35 kishigacha", "Eshik", 1.2, "m", "minimal", _N, "87", "35 kishigacha bo'lgan o'quv xonasi", "15 kishigacha bo'lgan xonada 0,9 m."),
    ("Eshik oldidagi aravacha joyi — itariladigan", "Eshik", "1,2 × 1,5", "m", "minimal", _N, "111", "Eshik itarib ochilganda (eni × uzunligi)", "Tortib ochilganda eni 1,5 m."),
    ("Ta'lim binosi xona balandligi", "Ta'lim", 3, "m", "minimal", _M, "7", "Poldan shiftgacha", ""),
    ("Maktab majlislar zali balandligi", "Ta'lim", 4.5, "m", "minimal", _M, "11", "Majlislar zali", ""),
    ("MTT alohida musiqa zali", "MTT", 55, "m²", "minimal", _M, "61", "Tayyorlov guruhlari 6 tadan ko'p bo'lganda", ""),
    ("Parking balandligi", "Parking", 2, "m", "minimal", _P, "29", "Pol bilan chiqib turgan konstruksiya osti orasi", "Eng baland avtomobildan kamida 0,2 m ortiq bo'lsin."),
    ("Parking rampasi — to'g'ri", "Parking", 18, "%", "maksimal", _P, "41", "Isitilmaydigan yopiq va ochiq turargoh", "Egri rampada 13 %. Yomg'ir va qordan himoyalanmagan rampada 10 % dan kichik."),
    ("Parking rampasi eni", "Parking", 3.5, "m", "minimal", _P, "41", "Rampaning yurish qismi", ""),
    ("Parking to'sig'i balandligi", "Parking", 1.2, "m", "minimal", _P, "13", "Ochiq qavatlar va tushib ketish xavfi bor joylar", "13¹-band, 2026-yil avgustda kiritilgan."),
    ("G'ildirak cheklagichi", "Parking", "0,1 × 0,15", "m", "minimal", _P, "55", "Devor va rampa chetlari (balandligi × eni)", ""),
    ("Tom to'sig'i balandligi", "Tom", 0.6, "m", "minimal", _R, "68", "3 qavatdan boshlab turar joy, 10 m dan baland jamoat va ishlab chiqarish binolari", ""),
    ("Foydalaniladigan tom to'sig'i", "Tom", 1.1, "m", "minimal", _R, "69", "Odam chiqadigan tom", "Turar joy uyida 1,2 m (SHNQ 2.08.01-24, 180-band)."),
    ("Tekis tom nishabligi", "Tom", "0–2,5", "%", "tasnif", _R, "14", "Tekis tom", "2,5–10 % yotiq nishabli tom hisoblanadi."),
    ("Tom suv quvurlari oralig'i", "Tom", 24, "m", "maksimal", _R, "32", "Tashqi uyushgan suv oqizish", ""),
    ("Uchastka chegarasidan uygacha", "Genplan", 3, "m", "minimal", _G, "100", "Tomorqali turar joy uchastkasi", "Xo'jalik binosigacha kamida 1 m."),
    ("Chiqindi maydonchasidan uygacha", "Genplan", 25, "m", "minimal", _G, "93", "Turar joy, bolalar maydonchasi, ta'lim va tibbiyot obyektlari", "Eng uzoq kirish joyigacha 100 m dan oshmasin."),
    ("Bino ostidan mashina o'tish joyi", "Genplan", "3,5 × 4,25", "m", "minimal", _M, "9", "Ta'lim binosidagi ikki yoqlama o'tish (eni × balandligi)", ""),
    ("Turar joy guruhiga yo'l eni", "Yo'l", 5.5, "m", "talab", _Y, "106", "3 mingdan ortiq aholi, ikki tasmali yo'l", "Piyodalar yo'lagi 1,5 m."),
    ("Boshi berk ko'cha uzunligi", "Yo'l", 150, "m", "maksimal", _Y, "106", "Piyodalar yo'lagi bilan birlashtirilgan tor ko'cha", "Eni kamida 3,5 m."),
    ("Boshi berk ko'cha aylanish maydonchasi", "Yo'l", "12 × 12", "m", "talab", _Y, "106", "Boshi berk ko'cha oxiri", "Yoki yo'l o'qi bo'yicha kamida 20 m radiusli halqa."),
]
_yangi = {n: dict(kategoriya=k, qiymat=q, birlik=b, chegara=c, hujjat=h, band=f"{bn}-band", qollanish=ql, izoh=i) for n, k, q, b, c, h, bn, ql, i in _Q}

_eski = {}
for _n, _v in _D.items():
    _v = dict(_v)
    if _v.get("birlik") == "hujjat":                         # raqamli me'yor emas, faqat hujjatga havola
        _v.update(kategoriya="Asosiy hujjatlar", qiymat=None, band=None, parametr=None)
    elif _n.startswith("MTT "):
        _v["band"] = "61-band"
    elif _v.get("band") == "3-jadval":
        _v["band"] = "114-band, 3-jadval"
    if "po'lat zina" in _n:                                  # 280-band faqat silos usti xonasiga tegishli
        _v["qollanish"] = "Silos usti xonasidan tashqi evakuatsiya zinasi"
        _v["izoh"] = "Umumiy zina normasi emas, faqat silos binolari uchun."
        _n = _n.replace("Maxsus tashqi po'lat zina", "Silos tashqi po'lat zinasi")
    _eski[_n] = _v

_tartib = ["Turar joy", "Zina", "Yo'lak", "Eshik", "Pandus", "Evakuatsiya", "Ta'lim", "MTT", "Yotoqxona", "Parking", "Tom", "Genplan", "Yo'l", "Rampa", "Konstruktiv reja", "Ventilyatsiya", "Asosiy hujjatlar"]
_h = {**_yangi, **_eski}
REVIT_DIMENSIONS = dict(sorted(_h.items(), key=lambda x: _tartib.index(x[1]["kategoriya"])))
