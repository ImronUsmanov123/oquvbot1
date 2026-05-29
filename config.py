"""Pinnacle School Bot — konfiguratsiya."""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID") or 0)

INTRO_IMAGE = os.getenv("INTRO_IMAGE", "").strip()
INTRO_VIDEO = os.getenv("INTRO_VIDEO", "").strip()

RESULT_VIDEOS = [v.strip() for v in os.getenv("RESULT_VIDEOS", "").split(",") if v.strip()]

LESSON_GROUP_LINK = os.getenv("LESSON_GROUP_LINK", "https://t.me/+6jAxxGYSwaBhZTY6").strip()
FOLLOWUP_DELAY = int(os.getenv("FOLLOWUP_DELAY") or 7200)

# --- Avtomatik objavleniyalar (botni "jonli" tutib turish uchun) ---
# Interval (soniya). Default: 6 soat
ANNOUNCEMENT_INTERVAL = int(os.getenv("ANNOUNCEMENT_INTERVAL") or 21600)
# Birinchi objavleniya boshlanishigacha kutish (soniya). Default: 1 soat
ANNOUNCEMENT_FIRST_DELAY = int(os.getenv("ANNOUNCEMENT_FIRST_DELAY") or 3600)
# Xabarlar ro'yxati — .env da `||` bilan ajratib qo'shsa bo'ladi.
_ann_env = os.getenv("ANNOUNCEMENTS", "").strip()
if _ann_env:
    ANNOUNCEMENTS = [s.strip() for s in _ann_env.split("||") if s.strip()]
else:
    ANNOUNCEMENTS = []

# Bepul YouTube darslar
FREE_LESSONS = [
    {
        "title": "📊 Oxirgi imtihon tahlili",
        "url": "https://youtu.be/EXIZdF-Dv-Q",
        "desc": "Oxirgi sertifikat imtihoni savollari va batafsil tahlili.",
    },
    {
        "title": "✍️ Yozma bo'lim (maktub)",
        "url": "https://youtu.be/EXIZdF-Dv-Q",
        "desc": "Maktub yozish strategiyalari va namunalar.",
    },
    {
        "title": "🗺 Xarita darsi",
        "url": "https://youtu.be/EXIZdF-Dv-Q",
        "desc": "Xarita topshirig'ini hal qilish bo'yicha to'liq dars.",
    },
]

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "users.db")
