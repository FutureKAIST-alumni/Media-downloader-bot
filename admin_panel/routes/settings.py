from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse
import aiosqlite
import os
import shutil
from bot.config import DATABASE_PATH, BOT_NAME, BOT_USERNAME, ADMIN_IDS, TEMP_DIR, AUDIO_TEMP_DIR, BG_REMOVED_DIR
from admin_panel.auth import verify_token

router = APIRouter()
templates = Jinja2Templates(directory="admin_panel/templates")

@router.get("/settings")
async def settings_page(request: Request, token: str = Depends(verify_token)):
    return templates.TemplateResponse("settings.html", {
        "request": request, 
        "bot_name": BOT_NAME, 
        "bot_username": BOT_USERNAME, 
        "admin_ids": ",".join(map(str, ADMIN_IDS))
    })

@router.post("/settings/clear_temp")
async def clear_temp(request: Request, token: str = Depends(verify_token)):
    for d in [TEMP_DIR, AUDIO_TEMP_DIR, BG_REMOVED_DIR]:
        if os.path.exists(d):
            for f in os.listdir(d):
                try:
                    os.remove(os.path.join(d, f))
                except:
                    pass
    return {"status": "success"}

@router.get("/settings/backup")
async def backup_db(request: Request, token: str = Depends(verify_token)):
    return FileResponse(DATABASE_PATH, filename="bot_data.db")
