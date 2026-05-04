from telegram import Update, constants
from telegram.ext import ContextTypes
import asyncio
import aiosqlite
import logging
from bot.services.url_detector import detect_platform
from bot.services.media_service import download_media
from bot.keyboards.format_selector import build_format_selector
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.utils.formatters import format_size, generate_progress_bar
from bot.utils.file_manager import delete_file_safe, get_file_size
from bot.config import MAX_DOWNLOADS_PER_HOUR, DATABASE_PATH
import time

# To throttle progress updates
_last_update_time = {}

# Map platform to a friendly display name
PLATFORM_NAMES = {
    'youtube': '▶️ YouTube', 'tiktok': '🎵 TikTok', 'instagram': '📸 Instagram',
    'twitter': '🐦 X/Twitter', 'facebook': '👥 Facebook', 'vimeo': '🎬 Vimeo',
    'reddit': '🤖 Reddit', 'soundcloud': '🎶 SoundCloud', 'pinterest': '📌 Pinterest',
    'dailymotion': '🎥 Dailymotion', 'twitch': '🟣 Twitch', 'bandcamp': '🎸 Bandcamp',
}


async def url_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    url = update.message.text.strip()

    lang = await get_user_lang(user_id)

    if not await check_rate_limit(user_id, 'download', MAX_DOWNLOADS_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return

    platform = detect_platform(url)

    if platform == 'unsupported':
        await update.message.reply_text(t('error_unsupported', lang))
        return

    context.user_data['pending_url'] = url
    context.user_data['platform'] = platform

    platform_label = PLATFORM_NAMES.get(platform, platform.capitalize())
    keyboard = build_format_selector(lang)
    await update.message.reply_text(
        f"🔗 *{platform_label}* havolasi aniqlandi.\n\n{t('select_quality', lang)}",
        parse_mode='Markdown',
        reply_markup=keyboard
    )


async def cb_format(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    action = query.data
    if action == 'dl_cancel':
        await query.message.edit_text("❌ Bekor qilindi.")
        return

    url = context.user_data.get('pending_url')
    platform = context.user_data.get('platform', 'unknown')

    if not url:
        await query.answer("URL topilmadi. Qaytadan havola yuboring.", show_alert=True)
        return

    format_choice = action.replace('dl_', '')

    # Immediate visual feedback
    await query.message.edit_text(f"⏳ {t('downloading', lang)}")
    await context.bot.send_chat_action(chat_id=user_id, action=constants.ChatAction.UPLOAD_VIDEO)

    def progress_hook(d):
        if d['status'] == 'downloading':
            p = d.get('_percent_str', '0%').replace('%', '')
            try:
                percent = float(p)
            except:
                percent = 0
            
            now = time.time()
            last_time = _last_update_time.get(user_id, 0)
            
            if now - last_time > 3: # Update every 3 seconds to be safe
                _last_update_time[user_id] = now
                bar = generate_progress_bar(percent)
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                size = d.get('_total_bytes_str', d.get('_total_bytes_estimate_str', 'N/A'))
                
                text = (
                    f"⏳ *{t('downloading', lang)}*\n\n"
                    f"{bar} {percent:.1f}%\n\n"
                    f"📦 *Hajm:* {size}\n"
                    f"⚡ *Tezlik:* {speed}\n"
                    f"🕒 *Vaqt:* {eta}"
                )
                
                # We need to run this in a thread-safe way since this is a synchronous callback from yt-dlp
                async def update_msg():
                    try:
                        await query.message.edit_text(text, parse_mode='Markdown')
                    except:
                        pass
                
                # Schedule the coroutine — loop MUST be captured in outer async scope
                asyncio.run_coroutine_threadsafe(update_msg(), _loop)

    # Capture running loop (in async context) before passing to the sync yt-dlp callback
    _loop = asyncio.get_running_loop()
    filepath = None
    try:
        info = await download_media(url, format_choice, platform, progress_hook=progress_hook)
        filepath = info['filepath']
        filesize = await get_file_size(filepath)

        # Log to DB
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute(
                'INSERT INTO downloads (user_id, url, platform, format, file_size_bytes, duration_secs, title, success) VALUES (?, ?, ?, ?, ?, ?, ?, 1)',
                (user_id, url, platform, format_choice, filesize, info.get('duration', 0), info.get('title', ''))
            )
            await db.execute(
                'UPDATE users SET total_downloads = total_downloads + 1 WHERE telegram_id = ?',
                (user_id,)
            )
            await db.commit()

        # Send file with upload indicator
        caption = f"{'🎵' if format_choice == 'audio' else '🎬'} *{info.get('title', 'Media')}*\n📦 {format_size(filesize)}"

        if format_choice == 'audio':
            await context.bot.send_chat_action(chat_id=user_id, action=constants.ChatAction.UPLOAD_VOICE)
            with open(filepath, 'rb') as f:
                await context.bot.send_audio(
                    chat_id=user_id, audio=f, caption=caption,
                    parse_mode='Markdown', read_timeout=600, write_timeout=600
                )
        else:
            await context.bot.send_chat_action(chat_id=user_id, action=constants.ChatAction.UPLOAD_VIDEO)
            with open(filepath, 'rb') as f:
                await context.bot.send_video(
                    chat_id=user_id, video=f, caption=caption,
                    parse_mode='Markdown', supports_streaming=True,
                    read_timeout=600, write_timeout=600
                )

        await query.message.delete()

    except Exception as e:
        logging.error(f"Download error [{platform}]: {e}")
        import re
        err_str = re.sub(r'\x1b\[[0-9;]*[mGKF]', '', str(e)) # Strip ANSI codes
        if 'Private' in err_str or 'private' in err_str:
            err_msg = t('error_private', lang)
        elif 'filesize' in err_str.lower() or 'too large' in err_str.lower():
            err_msg = t('error_file_too_large', lang, size='?', max=50)
        else:
            err_msg = f"❌ Yuklab bo'lmadi.\n\n`{err_str[:150]}`"

        await query.message.edit_text(err_msg, parse_mode='Markdown')

        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute(
                'INSERT INTO downloads (user_id, url, platform, format, success, error_message) VALUES (?, ?, ?, ?, 0, ?)',
                (user_id, url, platform, format_choice, str(e)[:500])
            )
            await db.commit()
    finally:
        if filepath:
            await delete_file_safe(filepath)
