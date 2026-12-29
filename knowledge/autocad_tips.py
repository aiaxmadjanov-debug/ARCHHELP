AUTOCAD_TIPS = {

    "AutoCADni tezlashtirish": {
        "tushuntirish":
            "Katta DWG fayllarda AutoCAD sekinlashishi mumkin.",
        "qadamlar": [
            "PURGE buyrug‘i bilan keraksiz elementlarni o‘chiring.",
            "AUDIT orqali chizmani tekshiring.",
            "OVERKILL orqali takroriy chiziqlarni tozalang.",
            "Keraksiz XREF va og‘ir bloklarni kamaytiring."
        ],
        "misol":
            "500 MB DWG faylni PURGE va OVERKILL orqali yengillashtirish mumkin.",
        "maslahat":
            "Katta loyihalarni muntazam tozalab turing."
    },

    "Layerlarni to‘g‘ri tashkil qilish": {
        "tushuntirish":
            "Har bir chizma elementi alohida va mantiqiy Layerda bo‘lishi kerak.",
        "qadamlar": [
            "Devorlar uchun alohida Layer yarating.",
            "Eshik va derazalarni alohida Layerga ajrating.",
            "O‘lcham va matnlar uchun alohida Layer ishlating.",
            "Keraksiz Layerlarni Freeze yoki Off qiling."
        ],
        "misol":
            "A-WALL, A-DOOR, A-WINDOW, A-DIMS kabi tizim.",
        "maslahat":
            "Layer nomlarini loyiha boshida standartlashtiring."
    },

    "Layer 0 dan to‘g‘ri foydalanish": {
        "tushuntirish":
            "Block yaratishda Layer 0 maxsus ahamiyatga ega.",
        "qadamlar": [
            "Block geometriyasini Layer 0 da yarating.",
            "Properties uchun ByLayer va ByBlock ishlating.",
            "Blockni kerakli Layerga joylashtiring."
        ],
        "misol":
            "Eshik Blockini Layer 0 da yaratib, A-DOOR Layeriga qo‘yish.",
        "maslahat":
            "Blocklarni tartibli yaratish keyinchalik boshqarishni osonlashtiradi."
    },

    "Model Space va Layoutni to‘g‘ri ishlatish": {
        "tushuntirish":
            "Model Space loyiha geometriyasi uchun, Layout esa chop etish uchun ishlatiladi.",
        "qadamlar": [
            "Modelni 1:1 masshtabda chizing.",
            "Layout yarating.",
            "Viewport oching.",
            "Kerakli scale ni belgilang.",
            "Viewportni Lock qiling."
        ],
        "misol":
            "Model 1:1, Layout viewport 1:100.",
        "maslahat":
            "Modelni 1:100 qilib chizmang."
    },

    "Object Snapni to‘g‘ri ishlatish": {
        "tushuntirish":
            "Object Snap obyektlarning aniq nuqtalariga ulanish imkonini beradi.",
        "qadamlar": [
            "F3 orqali Object Snapni yoqing.",
            "Endpointni belgilang.",
            "Midpointni belgilang.",
            "Center va Intersection kerak bo‘lsa yoqing."
        ],
        "misol":
            "Devorni boshqa devorning Endpoint nuqtasiga aniq ulash.",
        "maslahat":
            "Aniq arxitektura chizmalarida OSNAP juda muhim."
    },

    "Unitsni to‘g‘ri sozlash": {
        "tushuntirish":
            "Chizma boshida birliklarni to‘g‘ri o‘rnatish kerak.",
        "qadamlar": [
            "UNITS buyrug‘ini yozing.",
            "Type ni Decimal qiling.",
            "Insertion Scale ni Millimeters qiling.",
            "OK bosing."
        ],
        "misol":
            "Arxitektura loyihasida millimetrdan foydalanish.",
        "maslahat":
            "Har bir yangi loyiha boshida UNITSni tekshiring."
    },

    "PURGE bilan tozalash": {
        "tushuntirish":
            "PURGE ishlatilmayotgan Layer, Block, Linetype va boshqa ma’lumotlarni tozalaydi.",
        "qadamlar": [
            "PURGE buyrug‘ini yozing.",
            "Purge All ni tanlang.",
            "Keraksiz elementlarni tozalang.",
            "Zarur bo‘lsa jarayonni qaytaring."
        ],
        "misol":
            "Eski Block va Layerlarni olib tashlash.",
        "maslahat":
            "Loyihani topshirishdan oldin PURGE qilish foydali."
    },

    "AUDIT bilan DWGni tekshirish": {
        "tushuntirish":
            "AUDIT DWG ichidagi xatolarni aniqlash va tuzatishga yordam beradi.",
        "qadamlar": [
            "AUDIT buyrug‘ini yozing.",
            "Yes tanlang.",
            "AutoCAD faylni tekshiradi.",
            "Topilgan muammolarni tuzatadi."
        ],
        "misol":
            "DWG ochilganda xatolar chiqsa AUDIT ishlatish.",
        "maslahat":
            "AUDITdan keyin faylni qayta saqlang."
    },

    "OVERKILL bilan takroriy chiziqlarni tozalash": {
        "tushuntirish":
            "OVERKILL bir-birining ustiga tushgan yoki takrorlangan geometriyani tozalaydi.",
        "qadamlar": [
            "OVERKILL buyrug‘ini yozing.",
            "Kerakli obyektlarni tanlang.",
            "Enter bosing.",
            "Sozlamalarni tekshiring."
        ],
        "misol":
            "Bir devor chizig‘i tasodifan bir necha marta chizilgan bo‘lsa.",
        "maslahat":
            "Katta DWGlarni yengillashtirishda foydali."
    },

    "PDFga sifatli chiqarish": {
        "tushuntirish":
            "PDF sifati Plot sozlamalariga bog‘liq.",
        "qadamlar": [
            "PLOT buyrug‘ini oching.",
            "DWG To PDF.pc3 ni tanlang.",
            "Paper Size ni tanlang.",
            "Plot Area ni belgilang.",
            "Scale va Lineweightlarni tekshiring.",
            "Preview orqali tekshiring."
        ],
        "misol":
            "A3 formatda 1:100 plan chiqarish.",
        "maslahat":
            "PDF chiqarishdan oldin Previewni tekshiring."
    },

    "Viewportni qulflash": {
        "tushuntirish":
            "Viewport Lock scale tasodifan o‘zgarib ketishining oldini oladi.",
        "qadamlar": [
            "Layoutga o‘ting.",
            "Viewportni tanlang.",
            "Display Locked qiymatini Yes qiling."
        ],
        "misol":
            "1:100 viewportni Lock qilish.",
        "maslahat":
            "Tayyor Layoutdagi viewportlarni Lock qiling."
    },

    "Template DWT yaratish": {
        "tushuntirish":
            "DWT loyiha standartlarini oldindan tayyorlab qo‘yish imkonini beradi.",
        "qadamlar": [
            "Layerlarni yarating.",
            "Text Style sozlang.",
            "Dimension Style yarating.",
            "Layoutlarni tayyorlang.",
            "Faylni DWT sifatida saqlang."
        ],
        "misol":
            "Arxitektura loyihalari uchun standart A3 yoki A1 template.",
        "maslahat":
            "Bir xil turdagi loyihalarda vaqtni tejaydi."
    },

    "Chizmani 1:1 chizish": {
        "tushuntirish":
            "AutoCAD Model Space'da geometriya real o‘lchamda chiziladi.",
        "qadamlar": [
            "UNITSni tekshiring.",
            "Haqiqiy o‘lchamni kiriting.",
            "Modelda scale ishlatmang.",
            "Scale ni Layoutda boshqaring."
        ],
        "misol":
            "5000 mm devor Model Space'da 5000 mm bo‘ladi.",
        "maslahat":
            "Model o‘lchami bilan chop etish masshtabini aralashtirmang."
    },

    "REGEN va REGENALL": {
        "tushuntirish":
            "REGEN chizma ko‘rinishini qayta hisoblaydi.",
        "qadamlar": [
            "REGEN yozing.",
            "Muammo qolsa REGENALL yozing."
        ],
        "misol":
            "Circle yoki Hatch noto‘g‘ri ko‘ringanda.",
        "maslahat":
            "Ko‘rinishdagi g‘alati muammolarda sinab ko‘ring."
    },

    "AutoSave va Recovery": {
        "tushuntirish":
            "AutoSave va Recovery ma’lumot yo‘qolishining oldini olishga yordam beradi.",
        "qadamlar": [
            "OPTIONS ni oching.",
            "Open and Save bo‘limiga kiring.",
            "Automatic Save ni yoqing.",
            "Backup nusxalarni saqlashni yoqing."
        ],
        "misol":
            "Har 10 daqiqada avtomatik saqlash.",
        "maslahat":
            "Muhim loyihalarda AutoSave yoqilgan bo‘lsin."
    }
}
