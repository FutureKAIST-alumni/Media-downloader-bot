from fastapi import APIRouter, Request, Depends
from fastapi.responses import StreamingResponse
import asyncio, json
import aiosqlite
from bot.config import DATABASE_PATH
from admin_panel.auth import verify_token

router = APIRouter()

async def get_live_stats():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        c1 = await db.execute('SELECT COUNT(*) FROM users WHERE last_active >= datetime("now", "-5 minutes")')
        active_now = (await c1.fetchone())[0]
        
        c2 = await db.execute('SELECT COUNT(*) FROM downloads WHERE date(downloaded_at) = date("now")')
        downloads_today = (await c2.fetchone())[0]
        
        c3 = await db.execute('SELECT COUNT(*) FROM users WHERE date(joined_at) = date("now")')
        users_today = (await c3.fetchone())[0]
        
        c4 = await db.execute('SELECT COUNT(*) FROM conversations WHERE role="user" AND date(created_at) = date("now")')
        ai_today = (await c4.fetchone())[0]
        
    return {
        "active_now": active_now,
        "downloads_today": downloads_today,
        "users_today": users_today,
        "ai_today": ai_today
    }

async def live_stats_generator(request: Request):
    while True:
        if await request.is_disconnected():
            break
        stats = await get_live_stats()
        yield f"data: {json.dumps(stats)}\n\n"
        await asyncio.sleep(5)

@router.get("/stream")
async def stream_stats(request: Request, token: str = Depends(verify_token)):
    return StreamingResponse(
        live_stats_generator(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )
