import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv

from admin_panel.routes.dashboard import router as dashboard_router
from admin_panel.routes.users import router as users_router
from admin_panel.routes.downloads import router as downloads_router
from admin_panel.routes.broadcast import router as broadcast_router
from admin_panel.routes.channels import router as channels_router
from admin_panel.routes.settings import router as settings_router
from admin_panel.routes.stream import router as stream_router

load_dotenv()

app = FastAPI(title="MediaMind Admin Panel", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="admin_panel/static"), name="static")
templates = Jinja2Templates(directory="admin_panel/templates")

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/auth")
async def auth_endpoint(code: str):
    from admin_panel.auth import verify_login_code, ADMIN_PANEL_TOKEN
    from fastapi.responses import RedirectResponse
    
    if verify_login_code(code):
        response = RedirectResponse(url="/")
        response.set_cookie(key="session_token", value=ADMIN_PANEL_TOKEN, httponly=True)
        return response
    
    return HTMLResponse(content="<h2>Invalid or expired login link. Please request a new one from the bot.</h2>", status_code=403)

from admin_panel.auth import verify_token
from fastapi import Depends

@app.post("/api/verify-token")
async def verify_token_endpoint(token: str = Depends(verify_token)):
    return {"status": "ok"}

from fastapi import HTTPException
from fastapi.responses import JSONResponse, RedirectResponse

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401 and not request.url.path.startswith("/api/") and not request.url.path.startswith("/stream"):
        return RedirectResponse(url="/login")
    return JSONResponse(content={"detail": exc.detail}, status_code=exc.status_code)

app.include_router(dashboard_router)
app.include_router(users_router)
app.include_router(downloads_router)
app.include_router(broadcast_router)
app.include_router(channels_router)
app.include_router(settings_router)
app.include_router(stream_router)
