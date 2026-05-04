from telegram import InlineKeyboardMarkup, InlineKeyboardButton

def build_language_selector(current_lang):
    uz_text = "🇺🇿 O'zbek" + (" ✅" if current_lang == 'uz' else "")
    ru_text = "🇷🇺 Русский" + (" ✅" if current_lang == 'ru' else "")
    en_text = "🇬🇧 English" + (" ✅" if current_lang == 'en' else "")
    
    keyboard = [
        [InlineKeyboardButton(uz_text, callback_data='lang_uz')],
        [InlineKeyboardButton(ru_text, callback_data='lang_ru')],
        [InlineKeyboardButton(en_text, callback_data='lang_en')],
        [InlineKeyboardButton("🔙 Orqaga", callback_data='set_back')]
    ]
    return InlineKeyboardMarkup(keyboard)
