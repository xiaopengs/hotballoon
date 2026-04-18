from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pathlib import Path
import time
import logging

from api.routes import router as routes_router
from api.upload import router as upload_router
from api.auth import router as auth_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("hotballoon")

app = FastAPI(
    title="HotBalloon API",
    description="户外路线共享平台 - 骑行/徒步路线发现与分享",
    version="0.1.0",
)

# CORS — allow all origins for dev / mini-program
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests with timing."""
    start = time.time()
    method = request.method
    path = request.url.path
    logger.info(f"--> {method} {path}")
    try:
        response = await call_next(request)
        duration = round((time.time() - start) * 1000, 1)
        logger.info(f"<-- {method} {path} [{response.status_code}] {duration}ms")
        return response
    except Exception as exc:
        duration = round((time.time() - start) * 1000, 1)
        logger.error(f"<-- {method} {path} [500] {duration}ms - {exc}")
        return JSONResponse(
            status_code=500,
            content={"code": 1, "message": "Internal server error", "data": None},
        )


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": 1, "message": "Internal server error", "data": None},
    )


# API routes
app.include_router(routes_router, prefix="/api", tags=["routes"])
app.include_router(upload_router, prefix="/api", tags=["upload"])
app.include_router(auth_router, prefix="/api", tags=["auth"])

# Static files (frontend)
BASE_DIR = Path(__file__).parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    async def root():
        index_file = FRONTEND_DIR / "index.html"
        if index_file.exists():
            return index_file.read_text(encoding="utf-8")
        return {"message": "HotBalloon API running. Frontend not found."}
else:
    @app.get("/")
    async def root():
        return {"message": "HotBalloon API running"}


@app.get("/api/health")
async def api_health():
    return {"code": 0, "data": {"status": "ok", "service": "hotballoon"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
