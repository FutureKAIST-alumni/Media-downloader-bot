from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, constants
from telegram.ext import ContextTypes
import logging
from bot.services.wiki_service import search_wikipedia
from bot.services.tts_service import text_to_speech
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.config import MAX_WIKI_REQUESTS_PER_HOUR
from bot.keyboards.main_menu import build_main_menu


async def cmd_wiki(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    # Support both /wiki <query> and plain text after clicking Vikipediya button
    if context.args:
        query = ' '.join(context.args).strip('<> ')
    else:
        query = update.message.text.strip('<> ')

    if not query or query == '/wiki':
        await update.message.reply_text("📖 Mavzuni kiriting: /wiki <mavzu>")
        return

    if not await check_rate_limit(user_id, 'wiki', MAX_WIKI_REQUESTS_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.TYPING)
    msg = await update.message.reply_text(t('processing', lang))

    import httpx
    try:
        res = await search_wikipedia(query, lang)
    except httpx.TimeoutException as e:
        logging.error(f"Wiki search timeout: {e}")
        await msg.edit_text("⏳ " + t('wiki_network_error', lang) + " (Timeout)")
        await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))
        return
    except httpx.RequestError as e:
        logging.error(f"Wiki search network error: {e}")
        await msg.edit_text("❌ " + t('wiki_network_error', lang) + " (Network error)")
        await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))
        return
    except Exception as e:
        logging.error(f"Wiki search invalid response or error: {e}")
        await msg.edit_text("❌ " + t('wiki_network_error', lang) + " (API error)")
        await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))
        return

    if not res:
        await msg.edit_text(t('wiki_not_found', lang, query=query))
        await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))
        return

    # Build rich response
    text = (
        f"📖 *{res['title']}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{res['summary']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 _{t('wiki_source', lang, wiki_lang=res['lang_used'])}_"
    )

    keyboard = [
        [InlineKeyboardButton(f"🔗 {t('full_article', lang)}", url=res['url'])],
        [InlineKeyboardButton(f"🔊 {t('tts_btn', lang)}", callback_data=f"wiki_tts")],
    ]

    # Store summary for TTS
    context.user_data['last_wiki_summary'] = res['summary']
    context.user_data['last_wiki_lang'] = res['lang_used']

    # Truncate if too long for Telegram
    if len(text) > 4000:
        text = text[:3950] + '...'

    try:
        await msg.edit_text(text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        # Markdown parse error — send plain text
        await msg.edit_text(f"📖 {res['title']}\n\n{res['summary']}", reply_markup=InlineKeyboardMarkup(keyboard))

    await update.message.reply_text("🏠", reply_markup=build_main_menu(lang))

async def cb_wiki(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    if query.data == 'wiki_tts':
        summary = context.user_data.get('last_wiki_summary')
        if not summary:
            await query.answer("❌ Matn topilmadi.", show_alert=True)
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.RECORD_VOICE)
        try:
            audio_bytes = await text_to_speech(summary, lang)
            await context.bot.send_voice(
                chat_id=user_id,
                voice=audio_bytes,
                caption=f"🔊 {context.user_data.get('last_wiki_summary', '')[:100]}...",
                read_timeout=120,
                write_timeout=120
            )
        except Exception as e:
            logging.error(f"Wiki TTS error: {e}")
            await context.bot.send_message(user_id, t('error_generic', lang))
