from fastapi import APIRouter, Request, Depends, Form
from fastapi.templating import Jinja2Templates
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/users")
async def users_page(request: Request, token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c = await db.execute('SELECT telegram_id, username, first_name, last_name, language_code, joined_at, total_downloads, total_ai_msgs, is_banned FROM users ORDER BY joined_at DESC LIMIT 100')
        users = await c.fetchall()
    return templates.TemplateResponse("users.html", {"request": request, "users": users})

@router.post("/ban")
async def ban_user(request: Request, user_id: int = Form(...), reason: str = Form("Banned by Admin"), token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET is_banned=1, ban_reason=? WHERE telegram_id=?', (reason, user_id))
        await db.commit()
    return {"status": "success"}

@router.post("/unban")
async def unban_user(request: Request, user_id: int = Form(...), token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE users SET is_banned=0, ban_reason=NULL WHERE telegram_id=?', (user_id,))
        await db.commit()
    return {"status": "success"}
