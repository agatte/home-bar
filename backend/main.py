"""FastAPI application — Home Bar."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

import backend.models  # noqa: F401 — registers models with Base.metadata
from backend.api.routes.bottles import router as bottles_router
from backend.api.routes.health import router as health_router
from backend.api.routes.ingredients import router as ingredients_router
from backend.api.routes.orders import router as orders_router
from backend.api.routes.party import router as party_router
from backend.api.routes.preferences import router as preferences_router
from backend.api.routes.recipes import router as recipes_router
from backend.api.routes.seed import router as seed_router
from backend.api.routes.suggestions import router as suggestions_router
from backend.config import FRONTEND_DIST, settings
from backend.database import async_session, init_db
from backend.rate_limit import limiter
from backend.services import party_service
from backend.services.barcode_service import BarcodeService
from backend.services.cocktaildb_service import CocktailDBService
from backend.services.house_recipes import update_catalogue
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
        await update_catalogue(session)
        # A restart stops the in-process fade. Leave the party open for the host.
        current = await party_service.get_current(session)
        if current.get("last_call"):
            await party_service.set_last_call(session, False)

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
    f"http://{settings.LOCAL_IP}:8000",  # Home Hub — iframe embedding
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
app.include_router(suggestions_router)
app.include_router(party_router)
app.include_router(orders_router)
app.include_router(preferences_router)

# --- SPA fallback (must come last) ---
if FRONTEND_DIST.exists():
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import Response

    _INDEX_HTML = (FRONTEND_DIST / "index.html").read_bytes()

    class _SPAMiddleware(BaseHTTPMiddleware):
        """Serve React SPA for non-API routes that don't match a static file."""

        async def dispatch(self, request, call_next):
            response = await call_next(request)
            path = request.url.path
            if path.startswith("/api") or path == "/health":
                response.headers["Cache-Control"] = "no-store"
            elif path in ("/sw.js", "/manifest.webmanifest", "/index.html"):
                response.headers["Cache-Control"] = "no-cache"
                if path == "/manifest.webmanifest" and response.status_code == 200:
                    response.headers["Content-Type"] = "application/manifest+json"
            # If the response is 404 and it's NOT an API/health route,
            # serve the SPA index.html for client-side routing
            if (
                response.status_code == 404
                and not path.startswith("/api")
                and path != "/health"
                and not path.startswith("/assets/")
                and path not in ("/sw.js", "/manifest.webmanifest")
            ):
                return Response(
                    content=_INDEX_HTML,
                    headers={"Cache-Control": "no-cache"},
                    media_type="text/html",
                    status_code=200,
                )
            return response

    app.add_middleware(_SPAMiddleware)

    # Serve static files (assets, favicon, etc.)
    app.mount(
        "/",
        StaticFiles(directory=str(FRONTEND_DIST)),
        name="frontend",
    )
