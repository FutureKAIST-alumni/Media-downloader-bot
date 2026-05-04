from telegram import Update
from telegram.ext import ContextTypes, ApplicationHandlerStop
import aiosqlite
from bot.config import ADMIN_IDS, DATABASE_PATH
from bot.i18n.translation_manager import get_user_lang, t
from bot.keyboards.channel_gate import build_channel_gate_keyboard
import time

# Simple in-memory cache for subscription status (user_id -> {'subscribed': bool, 'expiry': float})
_sub_cache = {}
CACHE_EXPIRY = 300 # 5 minutes

async def get_unsubscribed_channels(user_id: int, bot):
    unsubscribed = []
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT channel_id, name, invite_link FROM required_channels WHERE is_active=1')
        channels = await cursor.fetchall()
        
    def ensure_url(link: str) -> str:
        link = link.strip()
        if link.startswith('@'):
            return f"https://t.me/{link[1:]}"
        if not link.startswith('http'):
            return f"https://t.me/{link}"
        return link

    for ch_id, name, link in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch_id, user_id=user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                unsubscribed.append({'channel_id': ch_id, 'name': name, 'invite_link': ensure_url(link)})
        except Exception as e:
            # Most common reason is bot not being an admin in the channel
            import logging
            logging.error(f"Error checking sub for {ch_id}: {e}. Make sure bot is ADMIN in the channel.")
            unsubscribed.append({'channel_id': ch_id, 'name': name, 'invite_link': ensure_url(link)})
    return unsubscribed

async def global_subscription_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Stand-alone handler for Group -1 to check subscription globally."""
    if not update.effective_user or not update.effective_message:
        return
        
    user_id = update.effective_user.id
    
    # Skip admins
    if user_id in ADMIN_IDS:
        return
        
    # Check cache
    now = time.time()
    if user_id in _sub_cache and now < _sub_cache[user_id]['expiry']:
        if _sub_cache[user_id]['subscribed']:
            return # Subscribed, continue to next group
            
    # Not in cache or expired, check Telegram
    unsubscribed = await get_unsubscribed_channels(user_id, context.bot)
    
    if unsubscribed:
        # Update cache: not subscribed
        _sub_cache[user_id] = {'subscribed': False, 'expiry': now + 60} # Check again in 1 min
        
        lang = await get_user_lang(user_id)
        text = t('subscribe_required', lang)
        keyboard = build_channel_gate_keyboard(unsubscribed, lang)
        
        # Don't send duplicate messages if the last message was also a sub check
        # But for now, just send it
        await update.effective_message.reply_text(text, reply_markup=keyboard)
        
        # Stop propagation to other handlers
        raise ApplicationHandlerStop()
    
    # All good
    _sub_cache[user_id] = {'subscribed': True, 'expiry': now + CACHE_EXPIRY}
    
    # Update DB
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET is_subscribed = 1 WHERE telegram_id = ?', (user_id,))
        await db.commit()

def subscription_gate(next_handler):
    # Keep this for backward compatibility if needed, but we will use the global handler
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            await global_subscription_check(update, context)
            return await next_handler(update, context)
        except Exception as e:
            if isinstance(e, ApplicationHandlerStop):
                return
            raise e
    return wrapper

async def cb_sub_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    
    unsubscribed = await get_unsubscribed_channels(user_id, context.bot)
    
    if not unsubscribed:
        # Success!
        await query.answer("✅ Muvaffaqiyatli! Endi botdan foydalanishingiz mumkin.", show_alert=True)
        await query.message.delete()
        
        # Show main menu
        from bot.handlers.start import cmd_start
        await cmd_start(update, context)
        
        # Update DB
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute('UPDATE users SET is_subscribed = 1 WHERE telegram_id = ?', (user_id,))
            await db.commit()
    else:
        # Still not joined
        await query.answer("⚠️ Siz hali hamma kanallarga a'zo bo'lmadingiz!", show_alert=True)
