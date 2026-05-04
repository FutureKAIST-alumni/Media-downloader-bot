from telegram import Update
from telegram.ext import ContextTypes
import asyncio
import aiosqlite
import os
from bot.utils.decorators import admin_only
from bot.config import DATABASE_PATH, ADMIN_PANEL_HOST, ADMIN_PANEL_PORT, ADMIN_PANEL_TOKEN, BOT_TOKEN

@admin_only
async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Admin Menu:\n/stats - Stats\n/broadcast [msg] - Broadcast\n/ban [id] [reason] - Ban user\n/unban [id] - Unban\n/addchannel [id] [name] [link] - Add required channel\n/removechannel [id] - Remove channel\n/userinfo [id] - User info\n/logs - Get logs\n/panel - Admin Panel URL")

@admin_only
async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # User counts
        c = await db.execute('SELECT COUNT(*) FROM users')
        total_users = (await c.fetchone())[0]
        c = await db.execute('SELECT COUNT(*) FROM users WHERE is_banned=1')
        banned_users = (await c.fetchone())[0]
        
        # Download stats
        c = await db.execute('SELECT COUNT(*) FROM downloads WHERE success=1')
        total_downloads = (await c.fetchone())[0]
        c = await db.execute('SELECT platform, COUNT(*) as cnt FROM downloads WHERE success=1 GROUP BY platform ORDER BY cnt DESC LIMIT 5')
        platforms = await c.fetchall()
        
        # Service stats
        c = await db.execute('SELECT COUNT(*) FROM tts_requests WHERE success=1')
        total_tts = (await c.fetchone())[0]
        c = await db.execute('SELECT COUNT(*) FROM bg_removals WHERE success=1')
        total_bg = (await c.fetchone())[0]

    platform_text = "\n".join([f"  • {p[0].capitalize()}: {p[1]}" for p in platforms])
    
    text = (
        f"📊 *Bot Statistikasi*\n\n"
        f"👤 *Foydalanuvchilar:* {total_users} (🚫 {banned_users})\n"
        f"🎬 *Yuklamalar:* {total_downloads}\n"
        f"{platform_text}\n\n"
        f"🔊 *TTS:* {total_tts}\n"
        f"🎨 *BG o'chirish:* {total_bg}"
    )
    await update.message.reply_text(text, parse_mode='Markdown')

@admin_only
async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = ' '.join(context.args)
    if not message:
        await update.message.reply_text("Message is empty.")
        return
        
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute('SELECT telegram_id FROM users WHERE is_banned=0')
        users = await cursor.fetchall()
        
    sent, failed = 0, 0
    status_msg = await update.message.reply_text(f'📢 Yuborilmoqda... 0/{len(users)}')
    
    for i, user in enumerate(users):
        try:
            # We use try/except for each user
            await context.bot.send_message(user[0], message, parse_mode='Markdown')
            sent += 1
        except Exception:
            failed += 1
        
        if (i + 1) % 20 == 0:
            percent = ((i + 1) / len(users)) * 100
            await status_msg.edit_text(f'📢 Yuborilmoqda: {percent:.1f}%\n✅ {sent} | ❌ {failed}')
        await asyncio.sleep(0.05)
        
    await status_msg.edit_text(f'🏁 *Xabar yuborish tugadi!*\n\n✅ Muvaffaqiyatli: {sent}\n❌ Xato: {failed}', parse_mode='Markdown')
    
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('INSERT INTO broadcasts (admin_id, message_text, sent_count, failed_count) VALUES (?, ?, ?, ?)', (update.effective_user.id, message, sent, failed))
        await db.commit()

@admin_only
async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /ban [id] [reason]")
        return
    user_id = int(context.args[0])
    reason = ' '.join(context.args[1:]) or "Banned by admin"
    
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET is_banned=1, ban_reason=? WHERE telegram_id=?', (reason, user_id))
        await db.commit()
    await update.message.reply_text(f"User {user_id} banned.")

@admin_only
async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return
    user_id = int(context.args[0])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET is_banned=0, ban_reason=NULL WHERE telegram_id=?', (user_id,))
        await db.commit()
    await update.message.reply_text(f"User {user_id} unbanned.")

def _validate_channel_link(link: str) -> str:
    link = link.strip()
    if link.startswith('@'):
        return f"https://t.me/{link[1:]}"
    if not link.startswith('http'):
        return f"https://t.me/{link}"
    return link

@admin_only
async def cmd_addchannel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 3:
        await update.message.reply_text("Usage: /addchannel [id] [name] [link]")
        return
    channel_id = context.args[0]
    link = context.args[-1]
    name = ' '.join(context.args[1:-1])
    link = _validate_channel_link(link)
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('INSERT INTO required_channels (channel_id, name, invite_link) VALUES (?, ?, ?)', (channel_id, name, link))
        await db.commit()
    await update.message.reply_text("Channel added.")

@admin_only
async def cmd_removechannel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return
    channel_id = context.args[0]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('DELETE FROM required_channels WHERE channel_id=?', (channel_id,))
        await db.commit()
    await update.message.reply_text("Channel removed.")

@admin_only
async def cmd_userinfo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return
    user_id = int(context.args[0])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        c = await db.execute('SELECT * FROM users WHERE telegram_id=?', (user_id,))
        row = await c.fetchone()
    if row:
        text = (
            f"👤 *Foydalanuvchi ma'lumoti*\n\n"
            f"🆔 ID: `{row['telegram_id']}`\n"
            f"👤 Ism: {row['first_name']} {row['last_name'] or ''}\n"
            f"🔗 Username: @{row['username'] or 'yoq'}\n"
            f"🌐 Til: {row['language_code']}\n"
            f"📅 Qo'shildi: {row['joined_at']}\n"
            f"🕒 Oxirgi faollik: {row['last_active']}\n\n"
            f"📊 *Faollik:*\n"
            f"🎬 Yuklamalar: {row['total_downloads']}\n"
            f"🤖 AI xabarlar: {row['total_ai_msgs']}\n"
            f"🔊 TTS: {row['total_tts']}\n"
            f"🎨 BG o'chirish: {row['total_bg_removed']}\n\n"
            f"🚫 Holat: {'Banned' if row['is_banned'] else 'Active'}"
        )
        if row['is_banned']:
            text += f"\n📝 Sabab: {row['ban_reason']}"
        await update.message.reply_text(text, parse_mode='Markdown')
    else:
        await update.message.reply_text("Foydalanuvchi topilmadi.")

@admin_only
async def cmd_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # tail logs
    from bot.config import LOG_FILE
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            lines = f.readlines()[-100:]
            text = "".join(lines)
            text = text.replace(BOT_TOKEN, '<BOT_TOKEN>')
            text = text.replace(ADMIN_PANEL_TOKEN, '<ADMIN_TOKEN>')
            if len(text) > 4000:
                text = text[-4000:]
            await update.message.reply_text(f"```text\n{text}\n```", parse_mode='Markdown')
    else:
        await update.message.reply_text("No logs found.")

@admin_only
async def cmd_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"🔗 Admin Panel: http://{ADMIN_PANEL_HOST}:{ADMIN_PANEL_PORT}",
        parse_mode='Markdown'
    )
