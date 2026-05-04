import asyncio
import logging
import logging.handlers
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)
from bot.config import BOT_TOKEN, ADMIN_IDS, LOG_FILE, LOG_MAX_BYTES, LOG_BACKUP_COUNT, LOG_LEVEL
from bot.database import init_db
from bot.i18n.translation_manager import load_translations, get_user_lang, t
from bot.schedulers.exchange_updater import start_scheduler, refresh_exchange_rates
from bot.middlewares.subscription_gate import global_subscription_check, cb_sub_check as gate_cb_check
from bot.middlewares.user_tracker import track_user
from bot.middlewares.ban_checker import check_ban
from bot.handlers import (
    start, downloader, ai_assistant, background_remover,
    tts, wikipedia_handler, exchange_rates, weather, settings, admin
)

# --- Menu Router ---
# All menu button keys
_MENU_KEYS = [
    'menu_download', 'menu_bg', 'menu_tts', 'menu_wiki',
    'menu_rate', 'menu_weather', 'menu_ai', 'menu_settings', 'menu_help'
]


async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    # --- 1. Match menu button or specific keyboard buttons ---
    target_key = None
    for key in _MENU_KEYS:
        for l in ['uz', 'ru', 'en']:
            if text == t(key, l):
                target_key = key
                break
        if target_key:
            break

    type_city_texts = [t('type_city', l) for l in ['uz', 'ru', 'en']]
    is_type_city = text in type_city_texts
    is_back_btn = text == "🔙 Orqaga"

    # --- 2. If it is a menu button or keyboard command, clear states and execute ---
    if target_key or is_type_city or is_back_btn:
        context.user_data['awaiting_city'] = False
        context.user_data['awaiting_calc_currency'] = None
        if target_key not in ['menu_wiki', 'menu_tts']:
            context.user_data['last_command'] = None
            
        if is_back_btn:
            from bot.keyboards.main_menu import build_main_menu
            await update.message.reply_text("🏠 Asosiy menyu", reply_markup=build_main_menu(lang))
            return
            
        if is_type_city:
            context.user_data['awaiting_city'] = True
            await update.message.reply_text("🏙️ Shahar nomini yozing (masalan: Toshkent, London, Dubai):")
            return
            
        # --- Route to handler ---
        if target_key == 'menu_download':
            await update.message.reply_text(t('prompt_download', lang), parse_mode='Markdown')
        elif target_key == 'menu_bg':
            await update.message.reply_text(t('prompt_bg', lang), parse_mode='Markdown')
        elif target_key == 'menu_tts':
            context.user_data['last_command'] = 'menu_tts'
            await update.message.reply_text(t('prompt_tts', lang), parse_mode='Markdown')
        elif target_key == 'menu_wiki':
            context.user_data['last_command'] = 'menu_wiki'
            await update.message.reply_text(t('prompt_wiki', lang), parse_mode='Markdown')
        elif target_key == 'menu_rate':
            await exchange_rates.cmd_rate(update, context)
        elif target_key == 'menu_weather':
            await weather.cmd_weather(update, context)
        elif target_key == 'menu_ai':
            await update.message.reply_text(t('prompt_ai', lang), parse_mode='Markdown')
        elif target_key == 'menu_settings':
            await settings.cmd_settings(update, context)
        elif target_key == 'menu_help':
            await start.cmd_help(update, context)
            
        return

    # --- 3. If NOT a menu button, process active state ---
    # City weather mode
    if context.user_data.get('awaiting_city'):
        handled = await weather.city_weather_handler(update, context)
        if handled:
            return

    # Calculator mode
    from bot.handlers.exchange_rates import calc_input_handler
    if context.user_data.get('awaiting_calc_currency'):
        handled = await calc_input_handler(update, context)
        if handled:
            return

    # Wiki / TTS state routing
    last_cmd = context.user_data.get('last_command')
    if last_cmd == 'menu_wiki':
        context.args = text.split()
        return await wikipedia_handler.cmd_wiki(update, context)
    elif last_cmd == 'menu_tts':
        context.args = text.split()
        return await tts.cmd_tts(update, context)
        
    # Fallback to AI
    return await ai_assistant.ai_handler(update, context)

    # --- Route to handler ---
    if target_key == 'menu_download':
        await update.message.reply_text(t('prompt_download', lang), parse_mode='Markdown')
    elif target_key == 'menu_bg':
        await update.message.reply_text(t('prompt_bg', lang), parse_mode='Markdown')
    elif target_key == 'menu_tts':
        context.user_data['last_command'] = 'menu_tts'
        await update.message.reply_text(t('prompt_tts', lang), parse_mode='Markdown')
    elif target_key == 'menu_wiki':
        context.user_data['last_command'] = 'menu_wiki'
        await update.message.reply_text(t('prompt_wiki', lang), parse_mode='Markdown')
    elif target_key == 'menu_rate':
        await exchange_rates.cmd_rate(update, context)
    elif target_key == 'menu_weather':
        context.user_data['awaiting_city'] = False  # reset
        await weather.cmd_weather(update, context)
    elif target_key == 'menu_ai':
        await update.message.reply_text(t('prompt_ai', lang), parse_mode='Markdown')
    elif target_key == 'menu_settings':
        await settings.cmd_settings(update, context)
    elif target_key == 'menu_help':
        await start.cmd_help(update, context)


# --- Logging ---
import os
import re

class TokenFilter(logging.Filter):
    def __init__(self, token: str):
        super().__init__()
        self._token = token
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = str(record.msg).replace(self._token, '<BOT_TOKEN>')
        return True

os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

_token_filter = TokenFilter(BOT_TOKEN)
_file_handler = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT)
_file_handler.addFilter(_token_filter)
_stream_handler = logging.StreamHandler()
_stream_handler.addFilter(_token_filter)

logging.basicConfig(
    handlers=[_file_handler, _stream_handler],
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s'
)


async def post_init(application):
    await init_db()
    load_translations()
    start_scheduler()
    await refresh_exchange_rates()
    logging.info("✅ Bot initialized successfully.")


def main():
    from telegram.request import HTTPXRequest
    request = HTTPXRequest(
        connect_timeout=30, read_timeout=30,
        write_timeout=30, pool_timeout=30
    )
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .request(request)
        .concurrent_updates(True)
        .post_init(post_init)
        .build()
    )

    # ── Priority groups ───────────────────────────────────────────
    # Group -2: Track user (register/update in DB)
    app.add_handler(MessageHandler(filters.ALL, track_user, block=False), group=-2)
    # Group -1: Ban check + subscription gate
    app.add_handler(MessageHandler(filters.ALL, check_ban), group=-1)
    app.add_handler(MessageHandler(filters.ALL, global_subscription_check), group=-1)

    # ── Commands ──────────────────────────────────────────────────
    app.add_handler(CommandHandler("start", start.cmd_start))
    app.add_handler(CommandHandler("help", start.cmd_help))
    app.add_handler(CommandHandler("settings", settings.cmd_settings))
    app.add_handler(CommandHandler("clear", ai_assistant.cmd_clear))
    app.add_handler(CommandHandler("tts", tts.cmd_tts))
    app.add_handler(CommandHandler("wiki", wikipedia_handler.cmd_wiki))
    app.add_handler(CommandHandler("rate", exchange_rates.cmd_rate))
    app.add_handler(CommandHandler("weather", weather.cmd_weather))
    app.add_handler(CommandHandler("bgremove", background_remover.cmd_bgremove))

    # ── Admin commands ────────────────────────────────────────────
    app.add_handler(CommandHandler("admin", admin.cmd_admin))
    app.add_handler(CommandHandler("stats", admin.cmd_stats))
    app.add_handler(CommandHandler("broadcast", admin.cmd_broadcast))
    app.add_handler(CommandHandler("ban", admin.cmd_ban))
    app.add_handler(CommandHandler("unban", admin.cmd_unban))
    app.add_handler(CommandHandler("addchannel", admin.cmd_addchannel))
    app.add_handler(CommandHandler("removechannel", admin.cmd_removechannel))
    app.add_handler(CommandHandler("userinfo", admin.cmd_userinfo))
    app.add_handler(CommandHandler("logs", admin.cmd_logs))
    app.add_handler(CommandHandler("panel", admin.cmd_panel))

    # ── Media handlers ────────────────────────────────────────────
    # Photo → background removal
    app.add_handler(MessageHandler(filters.PHOTO, background_remover.photo_handler, block=False))
    # Location → weather
    app.add_handler(MessageHandler(filters.LOCATION, weather.location_handler, block=False))
    # URL → media download (only URLs, not wiki-style text)
    app.add_handler(MessageHandler(
        filters.TEXT & filters.Regex(r'https?://'),
        downloader.url_handler,
        block=False
    ))
    # Text → menu router / AI (everything that is NOT a URL)
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & ~filters.Regex(r'https?://'),
        menu_router,
        block=False
    ))

    # ── Callback queries ──────────────────────────────────────────
    app.add_handler(CallbackQueryHandler(start.cb_menu, pattern='^menu_'))
    app.add_handler(CallbackQueryHandler(downloader.cb_format, pattern='^dl_'))
    app.add_handler(CallbackQueryHandler(background_remover.cb_photo_action, pattern='^photo_'))
    app.add_handler(CallbackQueryHandler(settings.cb_settings, pattern='^set_'))
    app.add_handler(CallbackQueryHandler(settings.cb_language, pattern='^lang_'))
    app.add_handler(CallbackQueryHandler(exchange_rates.cb_rate, pattern='^rate_'))
    app.add_handler(CallbackQueryHandler(weather.cb_weather, pattern='^weather_'))
    app.add_handler(CallbackQueryHandler(wikipedia_handler.cb_wiki, pattern='^wiki_'))
    app.add_handler(CallbackQueryHandler(tts.cb_tts, pattern='^tts_'))
    app.add_handler(CallbackQueryHandler(gate_cb_check, pattern='^sub_check'))

    # ── Error handler ─────────────────────────────────────────────
    async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        err = context.error
        logging.error(f"Exception while handling an update: {err}")
        # Don't show internal errors for network timeouts
        if 'TimedOut' in type(err).__name__ or 'NetworkError' in type(err).__name__:
            return
        if update and isinstance(update, Update) and update.effective_message:
            try:
                await update.effective_message.reply_text("❌ Tizimda xatolik yuz berdi. Qaytadan urinib ko'ring.")
            except Exception:
                pass

    app.add_error_handler(error_handler)

    logging.info("🚀 Bot is running...")
    app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
