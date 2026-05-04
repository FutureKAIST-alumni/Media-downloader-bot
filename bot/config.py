import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
BOT_NAME = os.getenv("BOT_NAME", "MediaMind Bot")
BOT_USERNAME = os.getenv("BOT_USERNAME", "@MediaMindBot")

_admin_ids_str = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in _admin_ids_str.split(",") if x.strip()]

REQUIRED_CHANNELS_STR = os.getenv("REQUIRED_CHANNELS", "")
REQUIRED_CHANNEL_LINKS_STR = os.getenv("REQUIRED_CHANNEL_LINKS", "")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
AI_PROVIDER = os.getenv("AI_PROVIDER", "google" if GOOGLE_API_KEY else "anthropic")
AI_MODEL = os.getenv("AI_MODEL", "gemini-1.5-flash" if AI_PROVIDER == "google" else "claude-3-5-sonnet-20240620")
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "1024"))
AI_SYSTEM_PROMPT_UZ = os.getenv("AI_SYSTEM_PROMPT_UZ", "")
AI_SYSTEM_PROMPT_RU = os.getenv("AI_SYSTEM_PROMPT_RU", "")
AI_SYSTEM_PROMPT_EN = os.getenv("AI_SYSTEM_PROMPT_EN", "")

REMOVE_BG_API_KEY = os.getenv("REMOVE_BG_API_KEY", "")
USE_LOCAL_BG_REMOVAL = os.getenv("USE_LOCAL_BG_REMOVAL", "true").lower() == "true"

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

EXCHANGE_API_BASE_URL = os.getenv(
    "EXCHANGE_API_BASE_URL", 
    "https://open.er-api.com/v6/latest"
)
EXCHANGE_BASE_CURRENCY = os.getenv("EXCHANGE_BASE_CURRENCY", "USD")
_targets = os.getenv("EXCHANGE_TARGET_CURRENCIES", "UZS,RUB,EUR,GBP,JPY,CNY,KRW,AED,KZT,TRY")
EXCHANGE_TARGET_CURRENCIES = [x.strip() for x in _targets.split(",") if x.strip()]
EXCHANGE_UPDATE_HOUR = int(os.getenv("EXCHANGE_UPDATE_HOUR", "0"))

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
MAX_VIDEO_DURATION_MINUTES = int(os.getenv("MAX_VIDEO_DURATION_MINUTES", "30"))
MAX_CONCURRENT_DOWNLOADS = int(os.getenv("MAX_CONCURRENT_DOWNLOADS", "3"))
DOWNLOAD_TIMEOUT_SECONDS = int(os.getenv("DOWNLOAD_TIMEOUT_SECONDS", "180"))
TEMP_DIR = os.getenv("TEMP_DIR", "./downloads")
AUDIO_TEMP_DIR = os.getenv("AUDIO_TEMP_DIR", "./audio_outputs")
BG_REMOVED_DIR = os.getenv("BG_REMOVED_DIR", "./bg_removed")

TTS_SLOW_MODE = os.getenv("TTS_SLOW_MODE", "false").lower() == "true"
TTS_DEFAULT_LANG = os.getenv("TTS_DEFAULT_LANG", "uz")
MAX_TTS_CHARS = int(os.getenv("MAX_TTS_CHARS", "3000"))

WIKI_SUMMARY_SENTENCES = int(os.getenv("WIKI_SUMMARY_SENTENCES", "5"))
WIKI_DEFAULT_LANG = os.getenv("WIKI_DEFAULT_LANG", "uz")

MAX_DOWNLOADS_PER_HOUR = int(os.getenv("MAX_DOWNLOADS_PER_HOUR", "10"))
MAX_AI_MESSAGES_PER_HOUR = int(os.getenv("MAX_AI_MESSAGES_PER_HOUR", "30"))
MAX_BG_REMOVALS_PER_HOUR = int(os.getenv("MAX_BG_REMOVALS_PER_HOUR", "5"))
MAX_TTS_REQUESTS_PER_HOUR = int(os.getenv("MAX_TTS_REQUESTS_PER_HOUR", "15"))
MAX_WIKI_REQUESTS_PER_HOUR = int(os.getenv("MAX_WIKI_REQUESTS_PER_HOUR", "20"))
MAX_WEATHER_REQUESTS_PER_HOUR = int(os.getenv("MAX_WEATHER_REQUESTS_PER_HOUR", "10"))

DATABASE_PATH = os.getenv("DATABASE_PATH", "./bot_data.db")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "./logs/bot.log")
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "10485760"))
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))

ADMIN_PANEL_HOST = os.getenv("ADMIN_PANEL_HOST", "127.0.0.1")
ADMIN_PANEL_PORT = int(os.getenv("ADMIN_PANEL_PORT", "8000"))
ADMIN_PANEL_TOKEN = os.getenv("ADMIN_PANEL_TOKEN", "your_very_secret_admin_token_here")
ADMIN_PANEL_LOG_FILE = os.getenv("ADMIN_PANEL_LOG_FILE", "./logs/admin.log")
ADMIN_PANEL_TITLE = os.getenv("ADMIN_PANEL_TITLE", "MediaMind Admin Panel")
