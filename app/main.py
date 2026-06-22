from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.support_routes import router as support_router
from app.db.__init__db import init_db


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Customer Support Agent",
    description="LangGraph-based AI agent for customer support automation",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

app.include_router(
    support_router,
    prefix="/api/support",
    tags=["Support Agent"],
)


@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "AI Customer Support Agent",
            "page": "agent",
        },
    )


@app.get("/agent", response_class=HTMLResponse)
def agent_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "AI Customer Support Agent",
            "page": "agent",
        },
    )


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "title": "Admin Dashboard",
            "page": "admin",
        },
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ai-customer-support-agent",
    }