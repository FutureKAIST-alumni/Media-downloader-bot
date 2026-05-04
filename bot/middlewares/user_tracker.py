import time
import aiosqlite
from telegram import Update
from telegram.ext import ContextTypes
from bot.config import DATABASE_PATH

# In-memory set of recently-tracked users: {user_id: next_update_timestamp}
# Only write to DB at most once per 5 minutes per user
_tracker_cache: dict[int, float] = {}
_TRACK_INTERVAL = 300  # 5 minutes


async def track_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user:
        return

    user = update.effective_user
    user_id = user.id
    now = time.time()

    # Skip DB write if we've tracked this user recently
    next_update = _tracker_cache.get(user_id, 0)
    if now < next_update:
        return

    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            '''INSERT INTO users (telegram_id, username, first_name, last_name, language_code)
               VALUES (?, ?, ?, ?, 'uz')
               ON CONFLICT(telegram_id) DO UPDATE SET
                   username=excluded.username,
                   first_name=excluded.first_name,
                   last_name=excluded.last_name,
                   last_active=CURRENT_TIMESTAMP''',
            (user_id, user.username, user.first_name, user.last_name)
        )
        await db.commit()

    _tracker_cache[user_id] = now + _TRACK_INTERVAL
