from telegram import Update
from telegram.ext import ContextTypes
import logging
import asyncio
from bot.services.ai_service import get_ai_response, clear_history
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.config import MAX_AI_MESSAGES_PER_HOUR
from telegram.constants import ChatAction


async def ai_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    message = update.message.text

    lang = await get_user_lang(user_id)

    if not await check_rate_limit(user_id, 'ai', MAX_AI_MESSAGES_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return

    # Send typing action immediately, then keep sending while waiting for AI
    chat_id = update.effective_chat.id

    async def keep_typing():
        """Send typing action every 4 seconds while AI is working."""
        try:
            while True:
                await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
                await asyncio.sleep(4)
        except asyncio.CancelledError:
            pass

    typing_task = asyncio.create_task(keep_typing())

    try:
        reply = await get_ai_response(user_id, message, lang)
    except Exception as e:
        logging.error(f"AI handler error: {e}")
        reply = t('error_generic', lang)
    finally:
        typing_task.cancel()

    from bot.keyboards.main_menu import build_main_menu
    await update.message.reply_text(reply, reply_markup=build_main_menu(lang))


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    await clear_history(user_id)
    await update.message.reply_text(t('ai_cleared', lang))
