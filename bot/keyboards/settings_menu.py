from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from bot.i18n.translation_manager import t

def build_settings_menu(lang, current_lang, current_format, notifications, is_admin=False):
    lang_btn = t('settings_lang', lang)
    quality_btn = t('settings_quality', lang)
    notif_btn = t('settings_notif', lang)
    
    keyboard = [
        [InlineKeyboardButton(lang_btn, callback_data='set_lang')],
        [InlineKeyboardButton(quality_btn, callback_data='set_quality')],
        [InlineKeyboardButton(notif_btn, callback_data='set_notif')],
        [InlineKeyboardButton(t('settings_stats', lang), callback_data='set_stats')],
        [InlineKeyboardButton(t('settings_clear_ai', lang), callback_data='set_clear_ai')]
    ]
    
    if is_admin:
        keyboard.append([InlineKeyboardButton("⚙️ Admin Panel (Stats)", callback_data='set_admin_panel')])
        
    return InlineKeyboardMarkup(keyboard)
