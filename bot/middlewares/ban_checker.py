from telegram import Update
from telegram.ext import ContextTypes
from telegram.ext import ApplicationHandlerStop
import aiosqlite
from bot.config import DATABASE_PATH

async def check_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user:
        return
        
    user_id = update.effective_user.id
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT is_banned, ban_reason FROM users WHERE telegram_id = ?', (user_id,))
        row = await cursor.fetchone()
        if row and row[0] == 1:
            reason = row[1] or "No reason provided."
            # Only reply once if they send a message
            if update.message:
                await update.message.reply_text(f"⛔ Siz bloklangansiz.\nSabab: {reason}")
            raise ApplicationHandlerStop()
