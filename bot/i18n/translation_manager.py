import json
import os
import time
import aiosqlite
from bot.config import DATABASE_PATH

_translations: dict = {}

# In-memory cache: {user_id: (lang, expiry_timestamp)}
_lang_cache: dict = {}
_LANG_CACHE_TTL = 600  # 10 minutes


def load_translations():
    global _translations
    base_dir = os.path.dirname(__file__)
    for lang in ['uz', 'ru', 'en']:
        path = os.path.join(base_dir, f'{lang}.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                _translations[lang] = json.load(f)
        except Exception as e:
            print(f"Failed to load translation {lang}: {e}")


def t(key: str, lang: str = 'uz', **kwargs) -> str:
    """Get translated string. Falls back to Uzbek then English."""
    string = (
        _translations.get(lang, {}).get(key)
        or _translations.get('uz', {}).get(key)
        or _translations.get('en', {}).get(key)
        or key
    )
    if kwargs:
        try:
            return string.format(**kwargs)
        except (KeyError, ValueError):
            return string
    return string


async def get_user_lang(user_id: int) -> str:
    """Get user language with in-memory caching — avoids DB hit on every message."""
    now = time.time()
    cached = _lang_cache.get(user_id)
    if cached and now < cached[1]:
        return cached[0]

    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT language_code FROM users WHERE telegram_id = ?', (user_id,))
        row = await cursor.fetchone()
        lang = row[0] if row else 'uz'

    _lang_cache[user_id] = (lang, now + _LANG_CACHE_TTL)
    return lang


def invalidate_lang_cache(user_id: int):
    """Call this when a user changes their language."""
    _lang_cache.pop(user_id, None)
