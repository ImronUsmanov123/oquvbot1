"""
Pinnacle School — High-Conversion Marketing Funnel Bot
Instagram → Telegram → Trust → Result → Follow-up → Sale
"""
import asyncio
import logging
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from telegram import (
    Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton,
    InlineKeyboardButton, InlineKeyboardMarkup, InputMediaVideo,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler, filters,
)

import config
import database as db

logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("pinnacle-bot")

# Conversation states
ASK_NAME, ASK_PHONE = range(2)

PHONE_RE = re.compile(r"^\+998\d{9}$")


# ---------- Keyboards ----------
def phone_keyboard():
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Telefon raqamni yuborish", request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )


def main_menu():
    return ReplyKeyboardMarkup(
        [
            ["🎯 Maqsadni tanlash"],
            ["📚 Bepul darslar", "📅 Onlayn dars"],
            ["💬 Fikr qoldirish", "ℹ️ Biz haqimizda"],
        ],
        resize_keyboard=True,
    )


def goal_inline():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎥 Bepul YouTube darslik", callback_data="goal_youtube")],
        [InlineKeyboardButton("📅 6-iyun onlayn dars", callback_data="goal_lesson")],
    ])


# ---------- /start ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.upsert_user(user.id, user.username)
    existing = db.get_user(user.id)

    if existing and existing.get("phone"):
        await update.message.reply_text(
            f"👋 Qaytib kelganingizdan xursandmiz, {existing['full_name']}!\n\n"
            "Quyidagi menyudan foydalaning 👇",
            reply_markup=main_menu(),
        )
        return ConversationHandler.END

    await update.message.reply_text(
        "👋 *Pinnacle School Botiga xush kelibsiz!*\n\n"
        "📌 Botdan foydalanish uchun avval ro'yxatdan o'ting.\n\n"
        "✍️ Iltimos, *Ism Familiyangizni* kiriting:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=ReplyKeyboardRemove(),
    )
    return ASK_NAME


async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = (update.message.text or "").strip()
    if len(name) < 2 or len(name) > 80 or not re.match(r"^[A-Za-z\u0400-\u04FF\u0100-\u017F'\- ]+$", name):
        await update.message.reply_text(
            "⚠️ Iltimos, to'g'ri ism kiriting (faqat harflar, 2-80 belgi).\n"
            "Masalan: *Ali Valiyev*",
            parse_mode=ParseMode.MARKDOWN,
        )
        return ASK_NAME

    context.user_data["full_name"] = name
    await update.message.reply_text(
        f"Rahmat, *{name}* ✅\n\n"
        "📞 Endi telefon raqamingizni yuboring.\n"
        "Format: `+998901234567`\n\n"
        "👇 Pastdagi tugma orqali avtomatik yuborishingiz mumkin:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=phone_keyboard(),
    )
    return ASK_PHONE


async def ask_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    phone = None

    if msg.contact and msg.contact.phone_number:
        raw = msg.contact.phone_number.lstrip("+")
        phone = "+" + raw
        if not phone.startswith("+998"):
            await msg.reply_text("⚠️ Faqat O'zbekiston raqamlari qabul qilinadi (+998).")
            return ASK_PHONE
    elif msg.text:
        candidate = msg.text.strip().replace(" ", "").replace("-", "")
        if PHONE_RE.match(candidate):
            phone = candidate

    if not phone:
        await msg.reply_text(
            "⚠️ Noto'g'ri format!\n\n"
            "✅ To'g'ri namuna: `+998901234567`\n"
            "Yoki pastdagi 📱 tugmadan foydalaning.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=phone_keyboard(),
        )
        return ASK_PHONE

    user = update.effective_user
    db.upsert_user(user.id, user.username,
                   full_name=context.user_data.get("full_name"), phone=phone)

    await msg.reply_text(
        "✅ *Siz muvaffaqiyatli ro'yxatdan o'tdingiz!*\n\n"
        "Biroz kutib turing — sizga tanishtiruvni yuboramiz 🎬",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=ReplyKeyboardRemove(),
    )

    await send_introduction(update, context)
    await send_results_block(update, context)
    await send_goal_picker(update, context)

    return ConversationHandler.END


# ---------- Introduction ----------
async def send_introduction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    caption = (
        "🏫 *Pinnacle School bilan tanishing!*\n\n"
        "2022-yildan beri faoliyat yuritamiz va *5000+ o'quvchini* "
        "sertifikatga olib chiqdik 🚀\n\n"
        "*Yo'nalishlar:*\n"
        "• Ona tili va adabiyot\n"
        "• Turk tili\n"
        "• Majburiy blok fanlar\n\n"
        "👉 Biz sizni faqat o'qitmaymiz — *NATIJAga olib chiqamiz!*"
    )

    try:
        if config.INTRO_IMAGE:
            await context.bot.send_photo(chat_id, config.INTRO_IMAGE, caption=caption, parse_mode=ParseMode.MARKDOWN)
        else:
            await context.bot.send_message(chat_id, caption, parse_mode=ParseMode.MARKDOWN)

        if config.INTRO_VIDEO:
            await asyncio.sleep(1)
            await context.bot.send_video(chat_id, config.INTRO_VIDEO,
                                         caption="🎬 Tanishuv videosi")
    except Exception as e:
        log.exception("Intro yuborishda xato: %s", e)


# ---------- Results block (8 videos) ----------
async def send_results_block(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    videos = config.RESULT_VIDEOS
    if not videos:
        await context.bot.send_message(
            chat_id,
            "ℹ️ Natija videolari adminstrator tomonidan tez orada qo'shiladi.\n"
            "Hozircha biz haqimizdagi to'liq ma'lumotni quyida ko'rishingiz mumkin.",
        )
        return

    items = videos[:8]
    # Telegramda media group eng ko'pi bilan 10 ta element bo'la oladi.
    # Biz hammasini bitta albom (to'da) qilib yuboramiz.
    media_items = []
    link_items = []
    for v in items:
        if v.startswith("http") and not any(v.lower().endswith(ext) for ext in (".mp4", ".mov", ".m4v", ".webm")):
            # t.me/... yoki boshqa havola — albomga qo'shib bo'lmaydi
            link_items.append(v)
        else:
            media_items.append(InputMediaVideo(media=v))

    if media_items:
        try:
            # 10 talik bo'laklarga bo'lib yuboramiz (xavfsizlik uchun)
            for i in range(0, len(media_items), 10):
                await context.bot.send_media_group(chat_id, media=media_items[i:i+10])
                await asyncio.sleep(0.5)
        except Exception as e:
            log.warning("Media group yuborilmadi, bittalab yuboramiz: %s", e)
            for m in media_items:
                try:
                    await context.bot.send_video(chat_id, m.media)
                    await asyncio.sleep(0.4)
                except Exception as ex:
                    log.warning("Video yuborilmadi: %s", ex)

    for v in link_items:
        try:
            await context.bot.send_message(chat_id, v, disable_web_page_preview=False)
            await asyncio.sleep(0.4)
        except Exception as e:
            log.warning("Havola yuborilmadi: %s", e)

    await context.bot.send_message(
        chat_id,
        "O'quvchilarimiz erishgan natijalar va ularning fikri bilan tanishing🤗",
    )



# ---------- Goal picker ----------
async def send_goal_picker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await context.bot.send_message(
        chat_id,
        "🤔 *Botdan nima maqsadda foydalanmoqchisiz?*\n\nQuyidagidan birini tanlang 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=goal_inline(),
    )
    await context.bot.send_message(chat_id, "Asosiy menyu 👇", reply_markup=main_menu())


async def goal_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = update.effective_user

    if q.data == "goal_youtube":
        db.set_goal(user.id, "youtube")
        await q.edit_message_text("🎥 Ajoyib! Sizga bepul darslarni yuboraman 👇")
        await send_free_lessons(update, context)
        schedule_followup(context, user.id)
    elif q.data == "goal_lesson":
        db.set_goal(user.id, "lesson")
        await q.edit_message_text("📅 Zo'r! Onlayn dars haqida ma'lumot 👇")
        await send_online_lesson(update, context)
        schedule_followup(context, user.id)

# ---------- Free lessons (3 buttons) ----------
async def send_free_lessons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    buttons = [
        [InlineKeyboardButton(lesson["title"], url=lesson["url"])]
        for lesson in config.FREE_LESSONS
    ]
    await context.bot.send_message(
        chat_id,
        "📚 *Sizga 3 ta bepul dars:*\n\n"
        "Quyidagi tugmalardan birini tanlang 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(buttons),
    )


# ---------- Online lesson ----------
async def send_online_lesson(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = (
        "📅 *6-iyun — maxsus yopiq onlayn dars*\n\n"
        "📌 _\"Turk tilidan sertifikat: muammo va yechimlar\"_\n\n"
        "*Bu darsda:*\n"
        "• Imtihon savollari tahlili\n"
        "• Yutuqli strategiyalar\n"
        "• Eng muhim yechimlar\n\n"
        "⚠️ *Joylar cheklangan!*\n\n"
        f"👇 Qatnashish uchun guruhga qo'shiling:\n{config.LESSON_GROUP_LINK}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Guruhga qo'shilish", url=config.LESSON_GROUP_LINK)]
    ])
    await context.bot.send_message(chat_id, text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb)


# ---------- Follow-up scheduler ----------
def schedule_followup(context: ContextTypes.DEFAULT_TYPE, user_id: int):
    jq = context.application.job_queue
    if not jq:
        log.warning("JobQueue mavjud emas — follow-up rejalashtirilmadi.")
        return
    # Eski joblarni o'chiramiz
    for job in jq.get_jobs_by_name(f"followup_{user_id}"):
        job.schedule_removal()
    jq.run_once(followup_job, when=config.FOLLOWUP_DELAY,
                chat_id=user_id, name=f"followup_{user_id}")
    log.info("Follow-up rejalashtirildi: user=%s, %ss keyin", user_id, config.FOLLOWUP_DELAY)


async def followup_job(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.chat_id
    try:
        await context.bot.send_message(
            chat_id,
            "👀 *Darsni ko'rib chiqdingizmi?*\n\n"
            "Siz uchun foydali bo'ldimi? 🙂\n\n"
            "Agar foydali bo'lgan bo'lsa, fikringizni yozib qoldiring — "
            "biz uchun juda muhim 🤍\n\n"
            "👉 Sizning fikringiz boshqalarga ham yordam beradi.\n\n"
            "✍️ Fikringizni shu yerda yozib yuboring:",
            parse_mode=ParseMode.MARKDOWN,
        )
        context.application.bot_data.setdefault("awaiting_feedback", set()).add(chat_id)
    except Exception as e:
        log.warning("Follow-up yuborilmadi: %s", e)


# ---------- Menu handlers ----------
async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()

    # --- Admin: broadcast uchun vaqt kiritish ---
    if (update.effective_user.id == config.ADMIN_ID
            and context.user_data.get("awaiting_schedule_time")):
        dt = _parse_schedule_time(text)
        if not dt:
            await update.message.reply_text(
                "⚠️ Vaqt formati noto'g'ri.\n"
                "Namuna: `30.05.2026 18:30` yoki `+2h`",
                parse_mode=ParseMode.MARKDOWN,
            )
            return
        now = datetime.now(TASHKENT_TZ)
        if dt <= now:
            await update.message.reply_text("⚠️ Vaqt o'tmishda — kelajakdagi vaqtni kiriting.")
            return
        delay = (dt - now).total_seconds()
        chat_id = context.user_data.get("bc_chat_id")
        message_id = context.user_data.get("bc_message_id")
        if not chat_id or not message_id:
            await update.message.reply_text("⚠️ Xabar topilmadi. /broadcast dan boshlang.")
            context.user_data["awaiting_schedule_time"] = False
            return
        jq = context.application.job_queue
        if not jq:
            await update.message.reply_text("⚠️ JobQueue mavjud emas.")
            return
        jq.run_once(
            broadcast_job,
            when=delay,
            data={"from_chat_id": chat_id, "message_id": message_id},
            name=f"broadcast_{int(dt.timestamp())}",
        )
        context.user_data["awaiting_schedule_time"] = False
        context.user_data.pop("bc_chat_id", None)
        context.user_data.pop("bc_message_id", None)
        await update.message.reply_text(
            f"✅ Rejalashtirildi!\n"
            f"📅 *{dt.strftime('%d.%m.%Y %H:%M')}* (Toshkent vaqti)\n"
            f"⏳ ~{int(delay // 60)} daqiqadan keyin yuboriladi.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    awaiting = context.application.bot_data.setdefault("awaiting_feedback", set())


    if update.effective_user.id in awaiting and text not in {
        "🎯 Maqsadni tanlash", "📚 Bepul darslar", "📅 Onlayn dars",
        "💬 Fikr qoldirish", "ℹ️ Biz haqimizda"
    }:
        db.save_feedback(update.effective_user.id, text)
        awaiting.discard(update.effective_user.id)
        await update.message.reply_text(
            "🤍 Rahmat! Fikringiz qabul qilindi.\n"
            "Bizga ishonganingiz uchun tashakkur!",
            reply_markup=main_menu(),
        )
        if config.ADMIN_ID:
            try:
                u = db.get_user(update.effective_user.id) or {}
                await context.bot.send_message(
                    config.ADMIN_ID,
                    f"💬 Yangi fikr\n"
                    f"👤 {u.get('full_name')} ({u.get('phone')})\n"
                    f"🆔 {update.effective_user.id}\n\n{text}",
                )
            except Exception:
                pass
        return

    if text == "🎯 Maqsadni tanlash":
        await send_goal_picker(update, context)
    elif text == "📚 Bepul darslar":
        await send_free_lessons(update, context)
    elif text == "📅 Onlayn dars":
        await send_online_lesson(update, context)
    elif text == "💬 Fikr qoldirish":
        awaiting.add(update.effective_user.id)
        await update.message.reply_text("✍️ Fikringizni yozib yuboring:")
    elif text == "ℹ️ Biz haqimizda":
        await send_introduction(update, context)
    else:
        await update.message.reply_text(
            "Menyudan tanlang yoki /start bosing 👇",
            reply_markup=main_menu(),
        )

# ---------- Admin ----------
async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        return
    s = db.stats()
    await update.message.reply_text(
        f"📊 *Statistika*\n\n"
        f"👥 Jami: {s['total']}\n"
        f"✅ Ro'yxatdan o'tgan: {s['registered']}",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: barcha userlarni Excel-ochiladigan CSV sifatida yuboradi."""
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔️ Bu buyruq faqat admin uchun.")
        return

    csv_text = db.export_users_csv()
    if not csv_text or csv_text.count("\n") <= 1:
        await update.message.reply_text("ℹ️ Hozircha bazada foydalanuvchilar yo'q.")
        return

    from io import BytesIO
    bio = BytesIO(csv_text.encode("utf-8-sig"))
    bio.name = "pinnacle_users.csv"
    await update.message.reply_document(
        document=bio,
        caption="📥 *Foydalanuvchilar ro'yxati* (Excel-ochiladi)",
        parse_mode=ParseMode.MARKDOWN,
    )

# ---------- /upload — get file_id of any media ----------
async def cmd_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin sends /upload — then any video/photo/document returns its file_id."""
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔️ Bu buyruq faqat admin uchun.")
        return
    context.user_data["awaiting_upload"] = True
    await update.message.reply_text(
        "📤 *Upload rejimi yoqildi.*\n\n"
        "Endi menga *video, rasm yoki hujjat* yuboring — "
        "men sizga `file_id` ni qaytaraman.\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.MARKDOWN,
    )


async def handle_upload_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        return

    msg = update.message

    # --- 1) Broadcast capture: video_note (kruglyash) yoki /broadcast rejimi ---
    is_video_note = bool(msg.video_note)
    awaiting_bc = context.user_data.get("awaiting_broadcast")
    if is_video_note or awaiting_bc:
        context.user_data["awaiting_broadcast"] = False
        context.user_data["bc_chat_id"] = msg.chat_id
        context.user_data["bc_message_id"] = msg.message_id
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📤 Hozir yuborish", callback_data="bc_now")],
            [InlineKeyboardButton("⏰ Vaqt belgilash", callback_data="bc_schedule")],
            [InlineKeyboardButton("❌ Bekor qilish", callback_data="bc_cancel")],
        ])
        await msg.reply_text(
            "📡 *Broadcast tayyor*\n\n"
            "Yuborishni qachon xohlaysiz?\n"
            "• *Hozir yuborish* — barcha foydalanuvchilarga darhol jo'natiladi\n"
            "• *Vaqt belgilash* — kerakli sana/vaqtni kiritasiz (Toshkent vaqti)",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb,
        )
        return

    # --- 2) /upload rejimi: file_id qaytaradi ---
    if not context.user_data.get("awaiting_upload"):
        return

    file_id, kind = None, None
    if msg.video:
        file_id, kind = msg.video.file_id, "VIDEO"
    elif msg.photo:
        file_id, kind = msg.photo[-1].file_id, "PHOTO"
    elif msg.document:
        file_id, kind = msg.document.file_id, "DOCUMENT"
    elif msg.animation:
        file_id, kind = msg.animation.file_id, "ANIMATION"
    elif msg.audio:
        file_id, kind = msg.audio.file_id, "AUDIO"
    elif msg.voice:
        file_id, kind = msg.voice.file_id, "VOICE"

    if not file_id:
        await msg.reply_text("⚠️ Iltimos, video / rasm / hujjat yuboring.")
        return

    context.user_data["awaiting_upload"] = False
    await msg.reply_text(
        f"✅ *{kind} file_id qabul qilindi:*\n\n"
        f"`{file_id}`\n\n"
        f"📋 Nusxa olib `.env` faylga joylashtiring.",
        parse_mode=ParseMode.MARKDOWN,
    )


# ---------- Broadcast (kruglyash va boshqalarni hammaga yuborish) ----------
TASHKENT_TZ = ZoneInfo("Asia/Tashkent")


async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: /broadcast — keyin xohlagan kontent (video, kruglyash, rasm, matn) yuboriladi."""
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔️ Bu buyruq faqat admin uchun.")
        return
    context.user_data["awaiting_broadcast"] = True
    context.user_data["awaiting_upload"] = False
    context.user_data["awaiting_schedule_time"] = False
    await update.message.reply_text(
        "📡 *Broadcast rejimi yoqildi.*\n\n"
        "Endi yubormoqchi bo'lgan *xabaringizni* (video, kruglyash, rasm, matn) shu yerga jo'nating.\n\n"
        "💡 Eslatma: kruglyash (video_note) yuborsangiz, /broadcast yozmasdan ham menyu chiqadi.\n\n"
        "Bekor: /cancel",
        parse_mode=ParseMode.MARKDOWN,
    )


async def broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if update.effective_user.id != config.ADMIN_ID:
        return

    data = q.data
    chat_id = context.user_data.get("bc_chat_id")
    message_id = context.user_data.get("bc_message_id")

    if data == "bc_cancel":
        context.user_data.pop("bc_chat_id", None)
        context.user_data.pop("bc_message_id", None)
        context.user_data["awaiting_schedule_time"] = False
        await q.edit_message_text("❌ Broadcast bekor qilindi.")
        return

    if not chat_id or not message_id:
        await q.edit_message_text("⚠️ Yuboriladigan xabar topilmadi. Qaytadan /broadcast yuboring.")
        return

    if data == "bc_now":
        await q.edit_message_text("📤 Yuborilmoqda, kuting…")
        sent, failed = await _do_broadcast(context, chat_id, message_id)
        await context.bot.send_message(
            config.ADMIN_ID,
            f"✅ Broadcast yakunlandi.\n📤 Yuborildi: *{sent}*\n⚠️ Xato: *{failed}*",
            parse_mode=ParseMode.MARKDOWN,
        )
        context.user_data.pop("bc_chat_id", None)
        context.user_data.pop("bc_message_id", None)
        return

    if data == "bc_schedule":
        context.user_data["awaiting_schedule_time"] = True
        await q.edit_message_text(
            "⏰ *Vaqtni kiriting* (Toshkent vaqti).\n\n"
            "Format: `DD.MM.YYYY HH:MM`\n"
            "Masalan: `30.05.2026 18:30`\n\n"
            "Yoki nisbiy vaqt: `+2h` (2 soatdan keyin), `+30m` (30 daqiqa), `+1d` (1 kun).",
            parse_mode=ParseMode.MARKDOWN,
        )
        return


def _parse_schedule_time(text: str) -> datetime | None:
    text = text.strip()
    # Nisbiy: +2h / +30m / +1d
    m = re.match(r"^\+(\d+)\s*([mhd])$", text.lower())
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        delta = {"m": timedelta(minutes=n), "h": timedelta(hours=n), "d": timedelta(days=n)}[unit]
        return datetime.now(TASHKENT_TZ) + delta
    # Aniq sana
    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%y %H:%M", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
            return dt.replace(tzinfo=TASHKENT_TZ)
        except ValueError:
            continue
    return None


async def _do_broadcast(context: ContextTypes.DEFAULT_TYPE, from_chat_id: int, message_id: int):
    user_ids = db.get_all_user_ids()
    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await context.bot.copy_message(
                chat_id=uid,
                from_chat_id=from_chat_id,
                message_id=message_id,
            )
            sent += 1
            await asyncio.sleep(0.05)  # flood-protection
        except Exception as e:
            failed += 1
            log.warning("Broadcast %s ga yuborilmadi: %s", uid, e)
    return sent, failed


async def broadcast_job(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data or {}
    from_chat_id = data.get("from_chat_id")
    message_id = data.get("message_id")
    sent, failed = await _do_broadcast(context, from_chat_id, message_id)
    try:
        await context.bot.send_message(
            config.ADMIN_ID,
            f"⏰ Rejalashtirilgan broadcast yakunlandi.\n"
            f"📤 Yuborildi: *{sent}*\n⚠️ Xato: *{failed}*",
            parse_mode=ParseMode.MARKDOWN,
        )
    except Exception:
        pass


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["awaiting_upload"] = False
    context.user_data["awaiting_broadcast"] = False
    context.user_data["awaiting_schedule_time"] = False
    await update.message.reply_text("Bekor qilindi. /start", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END



# ---------- Error handler ----------
async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    log.exception("Bot xatosi: %s", context.error)


# ---------- Periodic announcements (botni "jonli" tutish) ----------
async def announcement_job(context: ContextTypes.DEFAULT_TYPE):
    msgs = config.ANNOUNCEMENTS
    if not msgs:
        return
    idx = context.application.bot_data.get("ann_idx", 0) % len(msgs)
    text = msgs[idx]
    context.application.bot_data["ann_idx"] = (idx + 1) % len(msgs)

    user_ids = db.get_all_user_ids()
    sent = failed = 0
    for uid in user_ids:
        try:
            await context.bot.send_message(uid, text, parse_mode=ParseMode.MARKDOWN)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            failed += 1
            log.warning("Announcement %s ga yuborilmadi: %s", uid, e)
    log.info("📢 Announcement #%s yakunlandi: sent=%s, failed=%s", idx, sent, failed)
    if config.ADMIN_ID:
        try:
            await context.bot.send_message(
                config.ADMIN_ID,
                f"📢 Avto-objavleniya #{idx+1}/{len(msgs)} yuborildi.\n"
                f"✅ {sent}  ⚠️ {failed}",
            )
        except Exception:
            pass


async def cmd_announce_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: /announce <matn> — yoki xabarga reply qilib /announce. Tasdiqlab, hammaga yuboradi."""
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔️ Bu buyruq faqat admin uchun.")
        return

    text = ""
    if context.args:
        text = update.message.text.split(None, 1)[1] if len(update.message.text.split(None, 1)) > 1 else ""
    elif update.message.reply_to_message and (update.message.reply_to_message.text or update.message.reply_to_message.caption):
        text = update.message.reply_to_message.text or update.message.reply_to_message.caption

    text = (text or "").strip()
    if not text:
        await update.message.reply_text(
            "✍️ Foydalanish:\n"
            "`/announce Sizning matningiz`\n"
            "yoki xabarga reply qilib `/announce` yozing.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    context.user_data["announce_text"] = text
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📤 Hammaga yuborish", callback_data="ann_publish")],
        [InlineKeyboardButton("❌ Bekor qilish", callback_data="ann_cancel")],
    ])
    preview = text if len(text) < 3500 else text[:3500] + "…"
    await update.message.reply_text(
        f"📢 *Oldindan ko'rish:*\n\n{preview}\n\n_Hammaga yuborilsinmi?_",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb,
    )


async def announce_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.from_user.id != config.ADMIN_ID:
        return
    if q.data == "ann_cancel":
        context.user_data.pop("announce_text", None)
        await q.edit_message_text("❌ Bekor qilindi.")
        return
    if q.data == "ann_publish":
        text = context.user_data.pop("announce_text", None)
        if not text:
            await q.edit_message_text("⚠️ Matn topilmadi. /announce dan qayta boshlang.")
            return
        await q.edit_message_text("📢 Yuborilmoqda…")
        user_ids = db.get_all_user_ids()
        sent = failed = 0
        for uid in user_ids:
            try:
                await context.bot.send_message(uid, text, parse_mode=ParseMode.MARKDOWN)
                sent += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                failed += 1
                log.warning("Announce %s ga yuborilmadi: %s", uid, e)
        await context.bot.send_message(
            config.ADMIN_ID,
            f"✅ Yuborildi: {sent}\n⚠️ Xato: {failed}",
        )


# ---------- Main ----------
def main():
    if not config.BOT_TOKEN:
        raise SystemExit("❌ BOT_TOKEN .env faylida ko'rsatilmagan!")

    db.init_db()
    app = Application.builder().token(config.BOT_TOKEN).build()

    # /start conversation
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            ASK_PHONE: [
                MessageHandler(filters.CONTACT, ask_phone),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_phone),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(conv)

    # Buyruqlar (har bittasi faqat bir marta)
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("export", cmd_export))
    app.add_handler(CommandHandler("upload", cmd_upload))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("announce", cmd_announce_now))
    app.add_handler(CommandHandler("cancel", cancel))

    # Inline callbacklar
    app.add_handler(CallbackQueryHandler(goal_callback, pattern="^goal_"))
    app.add_handler(CallbackQueryHandler(broadcast_callback, pattern="^bc_"))
    app.add_handler(CallbackQueryHandler(announce_callback, pattern="^ann_"))

    # Admin media catcher: /upload va /broadcast (kruglyash, video, rasm, hujjat...)
    app.add_handler(MessageHandler(
        filters.VIDEO | filters.VIDEO_NOTE | filters.PHOTO | filters.Document.ALL
        | filters.ANIMATION | filters.AUDIO | filters.VOICE,
        handle_upload_media,
    ))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router))
    app.add_error_handler(on_error)

    # Avtomatik objavleniyalar
    if app.job_queue and config.ANNOUNCEMENTS and config.ANNOUNCEMENT_INTERVAL > 0:
        app.job_queue.run_repeating(
            announcement_job,
            interval=config.ANNOUNCEMENT_INTERVAL,
            first=config.ANNOUNCEMENT_FIRST_DELAY,
            name="auto_announcements",
        )
        log.info("📢 Avto-objavleniyalar yoqildi: har %ss",
                 config.ANNOUNCEMENT_INTERVAL)

    log.info("🚀 Pinnacle Bot ishga tushdi…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
