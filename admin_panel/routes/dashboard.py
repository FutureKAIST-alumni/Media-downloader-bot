from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/")
async def dashboard(request: Request, token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c1 = await db.execute('SELECT COUNT(*) FROM users')
        users_count = (await c1.fetchone())[0]
        
        c2 = await db.execute('SELECT COUNT(*) FROM downloads')
        downloads_count = (await c2.fetchone())[0]
        
        c3 = await db.execute('SELECT COUNT(*) FROM conversations WHERE role="user"')
        ai_msg_count = (await c3.fetchone())[0]
        
        c4 = await db.execute('SELECT COUNT(*) FROM users WHERE date(last_active) = date("now")')
        active_today = (await c4.fetchone())[0]

        # Recent users
        c5 = await db.execute('SELECT username, joined_at, total_downloads, is_banned, first_name, last_name, telegram_id FROM users ORDER BY joined_at DESC LIMIT 10')
        recent_users = await c5.fetchall()
        
        # Recent downloads
        c6 = await db.execute('SELECT u.username, d.platform, d.url, d.format, d.file_size_bytes, d.downloaded_at, d.success FROM downloads d LEFT JOIN users u ON d.user_id = u.telegram_id ORDER BY d.downloaded_at DESC LIMIT 10')
        recent_downloads = await c6.fetchall()

        # Last 7 days user signups
        c7 = await db.execute('''
            SELECT date(joined_at), COUNT(*) FROM users
            WHERE joined_at >= date("now", "-6 days")
            GROUP BY date(joined_at) ORDER BY date(joined_at)
        ''')
        signups_by_day = await c7.fetchall()

        # Language distribution
        c8 = await db.execute('''
            SELECT language_code, COUNT(*) FROM users GROUP BY language_code
        ''')
        lang_dist = await c8.fetchall()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "users_count": users_count,
        "downloads_count": downloads_count,
        "ai_msg_count": ai_msg_count,
        "active_today": active_today,
        "recent_users": recent_users,
        "recent_downloads": recent_downloads,
        "signups_by_day": signups_by_day,
        "lang_dist": lang_dist
    })
