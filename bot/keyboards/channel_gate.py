from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from bot.i18n.translation_manager import t

def _make_valid_url(link: str) -> str:
    link = link.strip()
    if link.startswith('@'):
        return f"https://t.me/{link[1:]}"
    if link.startswith('https://') or link.startswith('http://'):
        return link
    return f"https://t.me/{link}"

def build_channel_gate_keyboard(unsubscribed_channels, lang):
    keyboard = []
    for ch in unsubscribed_channels:
        btn = InlineKeyboardButton(text=f"📢 {ch['name']}", url=_make_valid_url(ch['invite_link']))
        keyboard.append([btn])
    
    check_btn = InlineKeyboardButton(text=t('check_subscription', lang), callback_data='sub_check')
    keyboard.append([check_btn])
    
    return InlineKeyboardMarkup(keyboard)
