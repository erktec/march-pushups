"""
FastAPI main application entry point.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.db import init_db
from app.routes import auth, dashboard, pushups, management, profile
from app.templates_shared import templates

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    logger.info("Starting March Pushups application...")
    # Initialize database
    await init_db()
    yield
    logger.info("Shutting down application...")


app = FastAPI(
    title="March Pushups Challenge",
    description="Track pushups throughout March",
    version="0.1.0",
    lifespan=lifespan
)

# CORS middleware
import os
environment = os.getenv("ENVIRONMENT", "development")
if environment == "production":
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "").split(",")
    allowed_origins = [origin.strip() for origin in allowed_origins if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )
else:
    # Development: allow all
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")


# Exception handlers
def is_html_request(request: Request) -> bool:
    """Check if request expects HTML response."""
    accept = request.headers.get("accept", "")
    return "text/html" in accept.lower() or (request.url.path.startswith("/") and not request.url.path.startswith("/api/"))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions with custom error pages."""
    if not is_html_request(request):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail}
        )
    
    status_code = exc.status_code
    template_name = None
    
    if status_code == 404:
        template_name = "errors/404.html"
    elif status_code == 403:
        template_name = "errors/403.html"
    elif status_code == 401:
        template_name = "errors/401.html"
    elif status_code >= 500:
        template_name = "errors/500.html"
    else:
        template_name = "errors/500.html"
    
    try:
        return templates.TemplateResponse(
            template_name,
            {
                "request": request,
                "status_code": status_code,
                "detail": exc.detail
            },
            status_code=status_code
        )
    except Exception:
        return HTMLResponse(
            content=f"<h1>{status_code} Error</h1><p>{exc.detail}</p>",
            status_code=status_code
        )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions (500 errors)."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    if not is_html_request(request):
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )
    
    try:
        return templates.TemplateResponse(
            "errors/500.html",
            {
                "request": request,
                "status_code": 500,
                "detail": "An unexpected error occurred"
            },
            status_code=500
        )
    except Exception:
        return HTMLResponse(
            content="<h1>500 Internal Server Error</h1><p>An unexpected error occurred.</p>",
            status_code=500
        )


# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(pushups.router, prefix="/api/pushups", tags=["pushups"])
app.include_router(management.router, prefix="/api/management", tags=["management"])
app.include_router(profile.router, tags=["profile"])


# Frontend routes
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root page redirects to login."""
    return RedirectResponse(url="/login")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page."""
    return templates.TemplateResponse("auth/login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Registration page."""
    return templates.TemplateResponse("auth/register.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    """Dashboard page."""
    return templates.TemplateResponse("dashboard/dashboard.html", {"request": request})


@app.get("/management", response_class=HTMLResponse)
async def management_page(request: Request):
    """Management page."""
    return templates.TemplateResponse("management/management.html", {"request": request})


@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """Profile page."""
    return templates.TemplateResponse("profile/profile.html", {"request": request})


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


# Catch-all route for unmatched HTML paths
@app.get("/{path:path}", response_class=HTMLResponse)
async def catch_all(request: Request, path: str):
    """Catch-all route for unmatched HTML paths - returns 404."""
    if path.startswith("api/") or path.startswith("static/") or path == "health":
        raise HTTPException(status_code=404, detail="Not found")
    
    raise HTTPException(status_code=404, detail="Page not found")
