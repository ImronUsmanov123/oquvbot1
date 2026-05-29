# 🎓 Pinnacle School — Telegram Marketing Bot

High-conversion marketing funnel bot:
**Instagram → Telegram → Trust → Result → Follow-up → Sale**

---

## 🚀 Tez ishga tushirish

### 1. Talablar
- Python 3.10+
- Telegram bot token (BotFather → `/newbot`)

### 2. O'rnatish
```bash
# Virtual environment (tavsiya etiladi)
python3 -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows

# Kutubxonalar
pip install -r requirements.txt
```

### 3. Konfiguratsiya
`.env.example` faylini `.env` ga ko'chiring va sozlang:
```bash
cp .env.example .env
nano .env
```

To'ldirilishi shart:
- `BOT_TOKEN` — BotFather'dan olingan token
- `ADMIN_ID` (ixtiyoriy) — sizning Telegram ID raqamingiz (statistika va fikrlar uchun)

Mediya (ixtiyoriy):
- `INTRO_IMAGE` — o'quv markaz rasmi (URL yoki Telegram `file_id`)
- `INTRO_VIDEO` — tanishuv videosi
- `RESULT_VIDEOS` — 8 ta natija videosi, vergul bilan ajratilgan

### 4. Ishga tushirish
```bash
python bot.py
```

---

## 📁 Loyiha tuzilishi

```
pinnacle_bot/
├── bot.py              # Asosiy bot logikasi
├── config.py           # Konfiguratsiya
├── database.py         # SQLite foydalanuvchi bazasi
├── requirements.txt    # Python kutubxonalari
├── .env.example        # Sozlamalar namunasi
├── data/               # SQLite ma'lumotlar bazasi (avtomatik yaratiladi)
├── materials/          # PDF va boshqa o'quv materiallari
└── README.md
```

---

## 🎯 Funksional jarayon (Funnel)

1. **`/start`** → Salomlashish
2. **Ro'yxatdan o'tish** → Ism + Telefon (`+998` validatsiya)
3. **Introduction** → Rasm + video + matn
4. **Natijalar bloki** → 8 ta video (ishonch yaratish)
5. **Maqsad tanlash** → Bepul dars / Onlayn dars
6. **Kontent yetkazib berish**:
   - 3 ta YouTube bepul dars, yoki
   - 6-iyun onlayn dars guruh linki
7. **Follow-up** (2 soatdan keyin avtomatik) → Fikr so'rash
8. **Fikrlar** → Bazaga saqlanadi + adminga yuboriladi

---

## 🛠 Buyruqlar

| Buyruq | Tavsif |
|--------|--------|
| `/start` | Botni qayta boshlash / ro'yxatdan o'tish |
| `/cancel` | Joriy amalni bekor qilish |
| `/stats` | Statistika (faqat admin) |

---

## 📊 Ma'lumotlar bazasi (SQLite)

`data/users.db` ichida 2 ta jadval:
- **users** — `tg_id, username, full_name, phone, goal, registered_at, last_activity`
- **feedback** — `id, tg_id, message, created_at`

Eksport qilish uchun:
```bash
sqlite3 data/users.db ".dump" > backup.sql
```

---

## 🎥 Mediya `file_id` qanday olinadi?

1. Botga rasm/video yuboring
2. Vaqtinchalik logger qo'shing yoki [@RawDataBot](https://t.me/RawDataBot) dan foydalaning
3. Olingan `file_id` ni `.env` ga joylashtiring

Yoki to'g'ridan-to'g'ri URL ishlatishingiz mumkin.

---

## 🔧 Ishlab chiqarishga chiqarish (Production)

### `systemd` xizmati sifatida (Linux)
`/etc/systemd/system/pinnacle-bot.service`:
```ini
[Unit]
Description=Pinnacle Telegram Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/pinnacle_bot
ExecStart=/opt/pinnacle_bot/venv/bin/python bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now pinnacle-bot
sudo journalctl -u pinnacle-bot -f
```

### Docker (ixtiyoriy)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "bot.py"]
```

---

## ✅ Xususiyatlar

- ✅ Telefon raqami validatsiyasi (`+998` faqat)
- ✅ Reply + Inline klaviaturalar (mobil-do'st)
- ✅ Avtomatik 2-soatlik follow-up (JobQueue)
- ✅ SQLite asosida foydalanuvchilar bazasi
- ✅ Error handling
- ✅ Admin statistika va fikrlar yo'naltirish
- ✅ Tez javob (async)
- ✅ Reentrant `/start` (qaytib kelgan foydalanuvchilar uchun)

---

## 📝 Litsenziya
Pinnacle School ichki foydalanish uchun.
