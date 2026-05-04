from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from bot.config import ADMIN_IDS

def admin_only(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        if update.effective_user.id not in ADMIN_IDS:
            return
        return await func(update, context, *args, **kwargs)
    return wrapper
