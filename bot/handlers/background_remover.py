from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, InputFile
from telegram.ext import ContextTypes
import aiosqlite
from bot.services.bg_remover_service import remove_background
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.config import MAX_BG_REMOVALS_PER_HOUR, DATABASE_PATH

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.caption and 'http' in update.message.caption:
        # It's a URL with photo, ignore here, URL handler might catch if it wasn't a photo filter
        # Since we use filters.PHOTO here, it catches photos. If caption has URL, maybe we should redirect.
        # For simplicity, we just assume they want BG removal if they send a photo.
        pass
        
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    
    keyboard = [
        [InlineKeyboardButton(t('bg_remove_btn', lang), callback_data='photo_bg')],
        [InlineKeyboardButton(t('other_action', lang), callback_data='photo_other')]
    ]
    
    # store file_id
    context.user_data['last_photo_id'] = update.message.photo[-1].file_id
    
    await update.message.reply_text(t('photo_action', lang), reply_markup=InlineKeyboardMarkup(keyboard))

async def cb_photo_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    
    if query.data == 'photo_other':
        await query.message.edit_text("OK")
        return
        
    if not await check_rate_limit(user_id, 'bg', MAX_BG_REMOVALS_PER_HOUR):
        await query.answer(t('error_rate_limit', lang, minutes=60), show_alert=True)
        return
        
    file_id = context.user_data.get('last_photo_id')
    if not file_id:
        await query.message.edit_text("Xatolik.")
        return
        
    await query.message.edit_text(t('processing', lang))
    
    try:
        new_file = await context.bot.get_file(file_id)
        image_bytes = await new_file.download_as_bytearray()
        
        png_bytes = await remove_background(image_bytes)
        
        from io import BytesIO
        await context.bot.send_document(
            chat_id=user_id,
            document=InputFile(BytesIO(png_bytes), filename='no_background.png'),
            caption=t('bg_success', lang),
            read_timeout=120,
            write_timeout=120
        )
        
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute('''
                INSERT INTO bg_removals (user_id, input_size_bytes, output_size_bytes, success)
                VALUES (?, ?, ?, 1)
            ''', (user_id, len(image_bytes), len(png_bytes)))
            await db.execute('UPDATE users SET total_bg_removed = total_bg_removed + 1 WHERE telegram_id = ?', (user_id,))
            await db.commit()
            
        await query.message.delete()
    except Exception as e:
        await query.message.edit_text(t('bg_error', lang))
        

async def cmd_bgremove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    await update.message.reply_text("🎨 Iltimos, menga rasm yuboring.")
