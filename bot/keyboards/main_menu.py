from telegram import ReplyKeyboardMarkup, KeyboardButton
from bot.i18n.translation_manager import t

def build_main_menu(lang):
    keyboard = [
        [KeyboardButton(text=t('menu_download', lang)), KeyboardButton(text=t('menu_bg', lang))],
        [KeyboardButton(text=t('menu_tts', lang)), KeyboardButton(text=t('menu_wiki', lang))],
        [KeyboardButton(text=t('menu_rate', lang)), KeyboardButton(text=t('menu_weather', lang))],
        [KeyboardButton(text=t('menu_ai', lang)), KeyboardButton(text=t('menu_settings', lang))],
        [KeyboardButton(text=t('menu_help', lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
