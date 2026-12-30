from urllib.parse import quote_plus

from aiogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from .sozlama import ADMIN_URL, KANAL_URL

ORQAGA = "⬅️ Orqaga"
BOSH = "🏠 Bosh menyu"


# bo'lim ochadigan tugmalar: qaysi bo'limda turilgan bo'lsa ham ishlashi kerak
ASOSIY = {"📋 Loyiha tahlili", "🏗 Revit", "📐 AutoCAD", "🔧 AutoCAD", "🧮 Hisoblagich", "📐 Hisoblagich", "📚 SHNQ / QMQ", "🤖 AI yordamchi", "🔎 3D MODEL TOPISH", "🔩 Armatura",
          "❌ Revit xatolari", "⚙️ Revit o‘rnatish", "💡 Revit maslahatlari", "🔧 Revit Tools", "🧩 Revit Families", "📏 Revit o‘lchamlar",
          "🛠️ AutoCAD buyruqlari", "❌ AutoCAD xatolari", "💡 AutoCAD maslahatlari", "📐 AutoCAD sozlamalari", "📋 Hujjatlar ro‘yxati", "📝 Arxitektura testi", "🌐 Til / Язык / Language", "☀️ Kun savoli", "⚔️ Bellashuv", "🏅 Haftalik reyting", "🎓 Sertifikatlarim", "🏆 Natijalarim", "👑 Admin panel"}

CHIQISH = ASOSIY | {ORQAGA, "⬅️ Ortga", "◀️ Oldingi", "Keyingi ▶️", "🔄 Qayta hisoblash"}      # erkin matn deb qabul qilinmaydi


def kb(qatorlar, yozish=None):
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t) for t in q] for q in qatorlar],
                               resize_keyboard=True, input_field_placeholder=yozish)


bosh = kb([["📋 Loyiha tahlili"], ["🏗 Revit", "📐 AutoCAD"], ["🧮 Hisoblagich", "📚 SHNQ / QMQ"], ["📝 Arxitektura testi", "🔎 3D MODEL TOPISH"], ["🤖 AI yordamchi", "🎥 Videodarsliklar"],
           ["📞 Admin bilan bog‘lanish", "🌐 Til / Язык / Language"]])
bosh_admin = bosh.model_copy(update={"keyboard": [[KeyboardButton(text="👑 Admin panel")]] + bosh.keyboard})
revit = kb([["❌ Revit xatolari", "⚙️ Revit o‘rnatish"], ["💡 Revit maslahatlari", "🔧 Revit Tools"],
            ["🧩 Revit Families", "📏 Revit o‘lchamlar"], [BOSH]])
autocad = kb([["🛠️ AutoCAD buyruqlari"], ["❌ AutoCAD xatolari", "💡 AutoCAD maslahatlari"], ["📐 AutoCAD sozlamalari"], [BOSH]])


def _yt(nom, q):
    return IB(text=nom, url="https://www.youtube.com/results?search_query=" + quote_plus(q))


video = InlineKeyboardMarkup(inline_keyboard=[
    [IB(text="⭐ AutoCAD o‘rnatish", url="https://t.me/autocadrvt/204"), IB(text="⭐ Revit o‘rnatish", url="https://t.me/autocadrvt/3")],
    [_yt("📐 AutoCAD noldan", "AutoCAD darslari o'zbek tilida"), _yt("🏗 Revit noldan", "Revit darslari o'zbek tilida")],
    [_yt("📐 AutoCAD qavat rejasi", "AutoCAD floor plan tutorial"), _yt("🏗 Revit uy loyihasi", "Revit house modeling tutorial")],
    [_yt("🧩 Revit Family yaratish", "Revit family creation tutorial"), _yt("🖨 PDF va Layout", "AutoCAD layout viewport plot pdf tutorial")],
    [_yt("🎨 3ds Max interyer", "3ds Max interior modeling corona render tutorial"), _yt("🌳 D5 Render", "D5 Render exterior tutorial")]])
obuna = InlineKeyboardMarkup(inline_keyboard=[[IB(text="📢 Kanalga a’zo bo‘lish", url=KANAL_URL)],
                                              [IB(text="✅ Tekshirish", callback_data="obuna")]])
admin = InlineKeyboardMarkup(inline_keyboard=[[IB(text="📩 Admin bilan bog‘lanish", url=ADMIN_URL)]])
