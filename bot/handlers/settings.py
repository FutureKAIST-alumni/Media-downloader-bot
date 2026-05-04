from telegram import Update
from telegram.ext import ContextTypes
import aiosqlite
from bot.config import DATABASE_PATH
from bot.i18n.translation_manager import t, get_user_lang, invalidate_lang_cache
from bot.keyboards.settings_menu import build_settings_menu
from bot.keyboards.language_selector import build_language_selector
from bot.services.ai_service import clear_history

async def get_user_settings(user_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT language_code, preferred_format, notifications FROM users WHERE telegram_id = ?', (user_id,))
        row = await cursor.fetchone()
        if row:
            return {'lang': row[0], 'format': row[1], 'notif': row[2]}
    return {'lang': 'uz', 'format': 'best', 'notif': 1}

async def send_settings_menu(update: Update, user_id: int):
    from bot.config import ADMIN_IDS
    settings = await get_user_settings(user_id)
    lang = settings['lang']
    text = t('settings_header', lang)
    is_admin = user_id in ADMIN_IDS
    keyboard = build_settings_menu(lang, settings['lang'], settings['format'], settings['notif'], is_admin)
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=keyboard)
    else:
        await update.message.reply_text(text, reply_markup=keyboard)

async def cmd_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_settings_menu(update, update.effective_user.id)

async def cb_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    action = query.data
    
    settings = await get_user_settings(user_id)
    lang = settings['lang']
    
    if action == 'set_lang':
        keyboard = build_language_selector(lang)
        await query.message.edit_text("🌐 Tilni tanlang / Выберите язык / Select language:", reply_markup=keyboard)
    elif action == 'set_back':
        await send_settings_menu(update, user_id)
    elif action == 'set_quality':
        # Simplify, toggle logic here
        pass
    elif action == 'set_notif':
        new_notif = 0 if settings['notif'] == 1 else 1
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute('UPDATE users SET notifications=? WHERE telegram_id=?', (new_notif, user_id))
            await db.commit()
        await send_settings_menu(update, user_id)
    elif action == 'set_stats':
        async with aiosqlite.connect(DATABASE_PATH) as db:
            cursor = await db.execute('SELECT total_downloads, total_ai_msgs, total_tts, total_bg_removed FROM users WHERE telegram_id = ?', (user_id,))
            row = await cursor.fetchone()
            stats_text = f"📊 Stats:\nDownloads: {row[0]}\nAI: {row[1]}\nTTS: {row[2]}\nBG: {row[3]}"
        await query.answer(stats_text, show_alert=True)
    elif action == 'set_clear_ai':
        await clear_history(user_id)
        await query.answer(t('ai_cleared', lang), show_alert=True)
    elif action == 'set_admin_panel':
        from bot.config import ADMIN_IDS, ADMIN_PANEL_HOST, ADMIN_PANEL_PORT
        from admin_panel.auth import generate_login_code
        if user_id in ADMIN_IDS:
            code = generate_login_code()
            admin_url = f"🔗 Admin Panel: http://{ADMIN_PANEL_HOST}:{ADMIN_PANEL_PORT}/auth?code={code}"
            await query.answer("Admin Panel URL sent!", show_alert=False)
            await context.bot.send_message(chat_id=user_id, text=admin_url)
        else:
            await query.answer("Bu funksiya faqat adminlar uchun.", show_alert=True)

async def cb_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    new_lang = query.data.split('_')[1]
    
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET language_code=? WHERE telegram_id=?', (new_lang, user_id))
        await db.commit()
    
    # Clear cache so new lang takes effect immediately
    invalidate_lang_cache(user_id)
    
    # Send a new message to update the Reply Keyboard at the bottom
    from bot.keyboards.main_menu import build_main_menu
    
    if new_lang == 'uz':
        msg_text = "✅ Til muvaffaqiyatli o'zgartirildi!"
    elif new_lang == 'ru':
        msg_text = "✅ Язык успешно изменен!"
    else:
        msg_text = "✅ Language successfully changed!"
        
    await context.bot.send_message(
        chat_id=user_id,
        text=msg_text,
        reply_markup=build_main_menu(new_lang)
    )
    
    await query.answer("✅")
    await send_settings_menu(update, user_id)
