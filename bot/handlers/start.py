from telegram import Update
from telegram.ext import ContextTypes
import aiosqlite
from bot.keyboards.main_menu import build_main_menu
from bot.i18n.translation_manager import t, get_user_lang
from bot.config import DATABASE_PATH


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lang = await get_user_lang(user.id)

    # Check if returning user
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT joined_at, last_active FROM users WHERE telegram_id = ?', (user.id,))
        row = await cursor.fetchone()

    is_returning = row and row[0] != row[1]  # different timestamps = was active before

    if is_returning:
        text = t('welcome_back', lang, name=user.first_name)
    else:
        text = t('welcome', lang, name=user.first_name)

    keyboard = build_main_menu(lang)
    await update.message.reply_text(text, reply_markup=keyboard)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    help_text = (
        "📖 *MediaMind Bot — Yordam*\n\n"
        "🎬 *Yuklab olish* — YouTube, TikTok, Instagram, va boshqalar\n"
        "🎨 *Fonni o'chirish* — Rasm fonini avtomatik o'chirish\n"
        "🔊 *Ovozga aylantir* — Matnni ovozga aylantirish (TTS)\n"
        "📖 *Vikipediya* — Istalgan mavzuda qisqacha ma'lumot\n"
        "💱 *Valyuta kursi* — Dollar, Evro va boshqa valyutalar\n"
        "🌤️ *Ob-havo* — Joylashuv yoki shahar bo'yicha ob-havo\n"
        "🤖 *AI Yordamchi* — Sun'iy intellekt bilan suhbat\n\n"
        "❓ Muammo yuzaga kelsa, /start komandasini bosing."
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def cb_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
