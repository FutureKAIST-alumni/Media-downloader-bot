import aiosqlite
import logging
from bot.config import DATABASE_PATH, REQUIRED_CHANNELS_STR, REQUIRED_CHANNEL_LINKS_STR

async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id     INTEGER UNIQUE NOT NULL,
            username        TEXT,
            first_name      TEXT NOT NULL,
            last_name       TEXT,
            language_code   TEXT DEFAULT 'uz',
            preferred_format TEXT DEFAULT 'best',
            notifications   INTEGER DEFAULT 1,
            is_banned       INTEGER DEFAULT 0,
            ban_reason      TEXT,
            is_subscribed   INTEGER DEFAULT 0,
            joined_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_active     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_downloads INTEGER DEFAULT 0,
            total_ai_msgs   INTEGER DEFAULT 0,
            total_tts       INTEGER DEFAULT 0,
            total_bg_removed INTEGER DEFAULT 0
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS downloads (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL REFERENCES users(telegram_id),
            url             TEXT NOT NULL,
            platform        TEXT,
            format          TEXT,
            file_size_bytes INTEGER,
            duration_secs   INTEGER,
            title           TEXT,
            watermark_free  INTEGER DEFAULT 1,
            success         INTEGER DEFAULT 1,
            error_message   TEXT,
            downloaded_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(telegram_id),
            role        TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content     TEXT NOT NULL,
            lang        TEXT DEFAULT 'uz',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS tts_requests (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(telegram_id),
            text_length INTEGER,
            lang        TEXT,
            success     INTEGER DEFAULT 1,
            requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS bg_removals (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL REFERENCES users(telegram_id),
            input_size_bytes INTEGER,
            output_size_bytes INTEGER,
            success         INTEGER DEFAULT 1,
            error_message   TEXT,
            processed_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            base        TEXT NOT NULL,
            target      TEXT NOT NULL,
            rate        REAL NOT NULL,
            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(base, target)
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS weather_requests (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(telegram_id),
            lat         REAL,
            lon         REAL,
            city        TEXT,
            success     INTEGER DEFAULT 1,
            requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS required_channels (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id  TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            invite_link TEXT NOT NULL,
            is_active   INTEGER DEFAULT 1,
            added_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS rate_limits (
            user_id     INTEGER NOT NULL,
            action_type TEXT NOT NULL,
            count       INTEGER DEFAULT 0,
            window_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, action_type)
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS admin_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id    INTEGER NOT NULL,
            action      TEXT NOT NULL,
            target      TEXT,
            detail      TEXT,
            performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')
        
        await db.execute('''
        CREATE TABLE IF NOT EXISTS broadcasts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id        INTEGER NOT NULL,
            message_text    TEXT NOT NULL,
            sent_count      INTEGER DEFAULT 0,
            failed_count    INTEGER DEFAULT 0,
            sent_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ''')

        # Populate required_channels from .env if empty
        cursor = await db.execute('SELECT COUNT(*) FROM required_channels')
        count = (await cursor.fetchone())[0]
        if count == 0 and REQUIRED_CHANNELS_STR:
            channels = REQUIRED_CHANNELS_STR.split(",")
            links = REQUIRED_CHANNEL_LINKS_STR.split(",")
            for i, ch_data in enumerate(channels):
                if ":" in ch_data:
                    ch_id, ch_name = ch_data.split(":", 1)
                    link = links[i] if i < len(links) else ""
                    await db.execute('''
                        INSERT INTO required_channels (channel_id, name, invite_link)
                        VALUES (?, ?, ?)
                    ''', (ch_id.strip(), ch_name.strip(), link.strip()))

        await db.commit()
    logging.info("Database initialized successfully.")
