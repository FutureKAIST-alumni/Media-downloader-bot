from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/broadcast")
async def broadcast_page(request: Request, token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c = await db.execute('SELECT admin_id, message_text, sent_count, failed_count, sent_at FROM broadcasts ORDER BY sent_at DESC LIMIT 20')
        broadcasts = await c.fetchall()
    return templates.TemplateResponse("broadcast.html", {"request": request, "broadcasts": broadcasts})

@router.post("/broadcast")
async def send_broadcast(request: Request, message: str = Form(...), token: str = Depends(verify_token)):
    # This just logs it or schedules it if we want, but since we are handling sending from Bot API,
    # the admin panel can actually send a signal to the bot or use its own request.
    # Because FastAPI and python-telegram-bot are different processes (or same if we run combined),
    # let's just save to DB and a cron or bot task can pick it up. For now, just save it.
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('INSERT INTO broadcasts (admin_id, message_text, sent_count, failed_count) VALUES (?, ?, 0, 0)', (0, message))
        await db.commit()
    return {"status": "queued"}
