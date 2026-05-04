from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, constants
from telegram.ext import ContextTypes
import aiosqlite
import logging
from bot.services.weather_service import get_forecast, get_forecast_by_city, get_weather_emoji
from bot.i18n.translation_manager import t, get_user_lang
from bot.middlewares.rate_limiter import check_rate_limit
from bot.config import MAX_WEATHER_REQUESTS_PER_HOUR, DATABASE_PATH
from bot.keyboards.main_menu import build_main_menu


def _build_weather_text(data: dict, lang: str) -> str:
    """Build a rich weather message from forecast API response."""
    current = data['list'][0]
    city = data.get('city', {}).get('name', 'Unknown')
    country = data.get('city', {}).get('country', '')
    description = current.get('weather', [{}])[0].get('description', '').capitalize()
    emoji = get_weather_emoji(current.get('weather', [{}])[0].get('main', ''))
    temp = current['main']['temp']
    feels_like = current['main']['feels_like']
    humidity = current['main']['humidity']
    wind = current['wind']['speed']
    visibility = current.get('visibility', 0) // 1000
    date = current.get('dt_txt', '')[:10]

    lines = [
        f"{emoji} *{city}, {country}*",
        f"📅 {date}",
        f"",
        f"🌡 *Hozir:* {temp:.1f}°C (His: {feels_like:.1f}°C)",
        f"☁️ *Holat:* {description}",
        f"💧 *Namlik:* {humidity}%",
        f"💨 *Shamol:* {wind} m/s",
        f"👁 *Ko'rinish:* {visibility} km",
    ]

    # Add today's forecast summary (next 4 slots = 12 hours)
    forecast_slots = data['list'][1:5]
    if forecast_slots:
        lines.append("")
        lines.append("📊 *Bugungi prognoz:*")
        for slot in forecast_slots:
            time_str = slot['dt_txt'][11:16]
            t_val = slot['main']['temp']
            desc = slot.get('weather', [{}])[0].get('description', '').capitalize()
            slot_emoji = get_weather_emoji(slot.get('weather', [{}])[0].get('main', ''))
            lines.append(f"  {time_str} — {slot_emoji} {t_val:.0f}°C, {desc}")

    return "\n".join(lines)


async def cmd_weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    text = t('weather_request_location', lang)
    keyboard = [
        [KeyboardButton(text=t('share_location', lang), request_location=True)],
        [KeyboardButton(text=t('type_city', lang))],
        [KeyboardButton(text="🔙 Orqaga")]
    ]
    await update.message.reply_text(
        text,
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
    )
    context.user_data['awaiting_city'] = False


async def location_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    if not await check_rate_limit(user_id, 'weather', MAX_WEATHER_REQUESTS_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.FIND_LOCATION)
    lat = update.message.location.latitude
    lon = update.message.location.longitude

    try:
        data = await get_forecast(lat, lon, lang)
        if 'list' not in data:
            await update.message.reply_text(t('error_generic', lang))
            return

        text = _build_weather_text(data, lang)
        city = data.get('city', {}).get('name', 'Unknown')

        await update.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=build_main_menu(lang)
        )

        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute(
                'INSERT INTO weather_requests (user_id, lat, lon, city, success) VALUES (?, ?, ?, ?, 1)',
                (user_id, lat, lon, city)
            )
            await db.commit()
    except Exception as e:
        logging.error(f"Weather location error: {e}")
        await update.message.reply_text(t('error_generic', lang), reply_markup=build_main_menu(lang))


async def city_weather_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle city name input for weather."""
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)

    if not context.user_data.get('awaiting_city'):
        return False  # Not in city mode, signal to caller

    city = update.message.text.strip()
    # State is NOT cleared. The user can type another city immediately.

    if not await check_rate_limit(user_id, 'weather', MAX_WEATHER_REQUESTS_PER_HOUR):
        await update.message.reply_text(t('error_rate_limit', lang, minutes=60))
        return True

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.FIND_LOCATION)
    msg = await update.message.reply_text(t('processing', lang))

    try:
        data = await get_forecast_by_city(city, lang)
        if 'list' not in data:
            error_msg = data.get('message', 'City not found')
            await msg.edit_text(f"❌ Shahar topilmadi: '{city}'. To'g'ri nom kiriting.")
            return True

        text = _build_weather_text(data, lang)
        await msg.edit_text(text, parse_mode='Markdown')
        # Do not send the main menu keyboard yet because the user might want to enter another city

        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute(
                'INSERT INTO weather_requests (user_id, city, success) VALUES (?, ?, 1)',
                (user_id, city)
            )
            await db.commit()
    except Exception as e:
        logging.error(f"Weather city error: {e}")
        await msg.edit_text(t('error_generic', lang))
    return True


async def cb_weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
