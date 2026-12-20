"""SonaM.1 FastAPI entrypoint: uvicorn app.main:app"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import router
from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware, SlidingWindowRateLimiter

app = FastAPI(title="SonaM.1", version=__version__,
              description="Independent AI Model Development & Research Platform")

app.add_middleware(RateLimitMiddleware,
                   limiter=SlidingWindowRateLimiter(settings.rate_limit_per_minute))

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "x-sonam-user-id", "x-sonam-api-key"],
)

app.include_router(router)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    # Never leak internals/paths/secrets in errors.
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/")
def root():
    return {"service": "SonaM.1", "version": __version__, "docs": "/docs", "health": "/api/v1/system/health"}
