from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/downloads")
async def downloads_page(request: Request, token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c = await db.execute('SELECT u.username, d.platform, d.format, d.file_size_bytes, d.title, d.downloaded_at, d.success FROM downloads d LEFT JOIN users u ON d.user_id = u.telegram_id ORDER BY d.downloaded_at DESC LIMIT 50')
        downloads = await c.fetchall()
    return templates.TemplateResponse("downloads.html", {"request": request, "downloads": downloads})
