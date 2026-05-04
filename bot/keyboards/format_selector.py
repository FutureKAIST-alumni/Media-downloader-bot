from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from bot.i18n.translation_manager import t

def build_format_selector(lang):
    keyboard = [
        [InlineKeyboardButton(t('dl_best', lang), callback_data='dl_best'), InlineKeyboardButton(t('dl_720p', lang), callback_data='dl_720p')],
        [InlineKeyboardButton(t('dl_480p', lang), callback_data='dl_480p'), InlineKeyboardButton(t('dl_audio', lang), callback_data='dl_audio')],
        [InlineKeyboardButton(t('dl_info', lang), callback_data='dl_info'), InlineKeyboardButton(t('dl_cancel', lang), callback_data='dl_cancel')]
    ]
    return InlineKeyboardMarkup(keyboard)
