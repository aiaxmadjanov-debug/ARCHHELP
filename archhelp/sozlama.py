"""Sozlamalar: hammasi .env faylidan yoki server muhitidan olinadi."""
import os
from pathlib import Path
from dotenv import load_dotenv

BOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BOT_DIR / ".env")
load_dotenv(BOT_DIR.parent / ".env")          # birinchisida yo'q kalitlar shu yerdan olinadi


def _son(nom, odatiy):
    try:
        return int(os.getenv(nom, "") or odatiy)
    except ValueError:
        return odatiy


BOT_TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()      # birinchi navbatda shu ishlatiladi, javob bermasa OpenAI
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-flash-lite-latest"
OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL") or "gpt-5.6-luna"
ADMIN_ID = _son("ADMIN_ID", 8050206263)
ADMINLAR = list(dict.fromkeys([ADMIN_ID, 8050206263]))      # zaxira avval hozirgi, keyin eski admin chatidan qidiriladi
AI_KUNLIK = _son("AI_KUNLIK", 15)              # bitta odamga bir kunda nechta AI savol
KANAL = os.getenv("KANAL", "@autocadrvt")
KANAL_URL = "https://t.me/" + KANAL.lstrip("@")
ADMIN_URL = os.getenv("ADMIN_URL", "https://t.me/ArchHelpBot_support")
# 3ds Max modellari qidiriladigan ochiq kanallar. Yangisini shu ro'yxatga qo'shing, keyin: python modellar_yangilash.py
MODEL_KANALLAR = ["my_3dsky", "blocks_01", "red_models", "Free3dmodels", "promodel_3dsky", "Exterior_3dmax_modellar", "Uzbekcha_3d_modellar"]
PORT = os.getenv("PORT")                       # faqat serverda bo'ladi
DATA_DIR = Path(os.getenv("DATA_DIR") or BOT_DIR / "malumot")
DATA_DIR.mkdir(parents=True, exist_ok=True)
SHNQ_DB = BOT_DIR / "shnq" / "shnq_baza.db"
MODEL_DB = BOT_DIR / "model_search" / "model_index.db"
