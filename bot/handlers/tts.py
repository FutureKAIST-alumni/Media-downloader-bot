from telegram import Update
from telegram.ext import ContextTypes
import aiosqlite
from bot.services.tts_service import text_to_speech
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.config import MAX_TTS_REQUESTS_PER_HOUR, MAX_TTS_CHARS, DATABASE_PATH

async def cmd_tts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    
    text = ' '.join(context.args)
    if not text and update.message.reply_to_message and update.message.reply_to_message.text:
        text = update.message.reply_to_message.text
        
    if not text:
        await update.message.reply_text(t('tts_empty', lang))
        return
        
    if len(text) > MAX_TTS_CHARS:
        await update.message.reply_text(t('tts_too_long', lang, max=MAX_TTS_CHARS))
        return
        
    if not await check_rate_limit(user_id, 'tts', MAX_TTS_REQUESTS_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return

    msg = await update.message.reply_text(t('tts_converting', lang))
    
    try:
        audio_bytes = await text_to_speech(text, lang)
        
        from telegram import InputFile
        from io import BytesIO
        await context.bot.send_voice(
            chat_id=user_id,
            voice=InputFile(BytesIO(audio_bytes), filename='speech.mp3'),
            caption=t('tts_length', lang, length=len(text)),
            read_timeout=120,
            write_timeout=120
        )
        
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute('''
                INSERT INTO tts_requests (user_id, text_length, lang, success)
                VALUES (?, ?, ?, 1)
            ''', (user_id, len(text), lang))
            await db.execute('UPDATE users SET total_tts = total_tts + 1 WHERE telegram_id = ?', (user_id,))
            await db.commit()
            
        await msg.delete()
        from bot.keyboards.main_menu import build_main_menu
        await update.message.reply_text("✅ Tayyor!", reply_markup=build_main_menu(lang))
    except Exception as e:
        from bot.keyboards.main_menu import build_main_menu
        await msg.edit_text(t('error_generic', lang))
        await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))

async def cb_tts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    
    text = context.user_data.get('last_wiki_summary')
    if not text:
        await query.answer(t('error_generic', lang))
        return
        
    await query.answer(t('tts_converting', lang))
    
    try:
        audio_bytes = await text_to_speech(text, lang)
        
        from telegram import InputFile
        from io import BytesIO
        await context.bot.send_voice(
            chat_id=user_id,
            voice=InputFile(BytesIO(audio_bytes), filename='speech.mp3'),
            caption=t('tts_length', lang, length=len(text)),
            read_timeout=120,
            write_timeout=120
        )
        
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute('''
                INSERT INTO tts_requests (user_id, text_length, lang, success)
                VALUES (?, ?, ?, 1)
            ''', (user_id, len(text), lang))
            await db.execute('UPDATE users SET total_tts = total_tts + 1 WHERE telegram_id = ?', (user_id,))
            await db.commit()
    except Exception as e:
        await context.bot.send_message(user_id, t('error_generic', lang))
