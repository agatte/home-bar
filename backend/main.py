"""FastAPI application — Home Bar."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from backend.api.routes.bottles import router as bottles_router
from backend.api.routes.health import router as health_router
from backend.api.routes.ingredients import router as ingredients_router
from backend.api.routes.recipes import router as recipes_router
from backend.api.routes.seed import router as seed_router
from backend.config import FRONTEND_DIST, settings
from backend.database import async_session, init_db
import backend.models  # noqa: F401 — registers models with Base.metadata
from backend.rate_limit import limiter
from backend.services.barcode_service import BarcodeService
from backend.services.cocktaildb_service import CocktailDBService
from backend.services.seed_data import seed_ingredients

app_logger = logging.getLogger("home_bar.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    app_logger.info("Starting Home Bar...")

    # Database
    await init_db()

    # Seed ingredient hierarchy
    async with async_session() as session:
        await seed_ingredients(session)

    # Services
    app.state.cocktaildb_service = CocktailDBService(
        api_key=settings.COCKTAILDB_API_KEY
    )
    app.state.barcode_service = BarcodeService()

    app_logger.info("Home Bar is ready — http://0.0.0.0:8001")
    yield

    # Shutdown
    app_logger.info("Shutting down Home Bar...")


app = FastAPI(
    title="Home Bar",
    description="Personal bar management — inventory, recipes, and party mode.",
    version="0.1.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
_CORS_ORIGINS = [
    "http://localhost:8001",
    "http://localhost:5173",  # Vite dev server
    f"http://{settings.LOCAL_IP}:8001",
    f"http://{settings.LOCAL_IP}:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routers (API routes BEFORE SPA catch-all) ---
app.include_router(health_router)
app.include_router(ingredients_router)
app.include_router(bottles_router)
app.include_router(recipes_router)
app.include_router(seed_router)

# --- SPA fallback (must come last) ---
if FRONTEND_DIST.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIST / "assets")),
        name="frontend-assets",
    )

    @app.get("/{path:path}")
    async def serve_frontend(path: str) -> FileResponse:
        """Serve React SPA — all non-API routes fall through to index.html."""
        file_path = FRONTEND_DIST / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
