from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/channels")
async def channels_page(request: Request, token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c = await db.execute('SELECT id, channel_id, name, invite_link, is_active FROM required_channels')
        channels = await c.fetchall()
    return templates.TemplateResponse("channels.html", {"request": request, "channels": channels})

def _validate_channel_link(link: str) -> str:
    link = link.strip()
    if link.startswith('@'):
        return f"https://t.me/{link[1:]}"
    if not link.startswith('http'):
        return f"https://t.me/{link}"
    return link

@router.post("/channels")
async def add_channel(request: Request, channel_id: str = Form(...), name: str = Form(...), invite_link: str = Form(...), token: str = Depends(verify_token)):
    invite_link = _validate_channel_link(invite_link)
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('INSERT INTO required_channels (channel_id, name, invite_link) VALUES (?, ?, ?)', (channel_id, name, invite_link))
        await db.commit()
    return {"status": "success"}
    
@router.post("/channels/toggle")
async def toggle_channel(request: Request, channel_id: str = Form(...), is_active: int = Form(...), token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('UPDATE required_channels SET is_active=? WHERE channel_id=?', (is_active, channel_id))
        await db.commit()
    return {"status": "success"}

@router.post("/channels/delete")
async def delete_channel(request: Request, channel_id: str = Form(...), token: str = Depends(verify_token)):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute('DELETE FROM required_channels WHERE channel_id=?', (channel_id,))
        await db.commit()
    return {"status": "success"}
