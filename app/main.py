import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.middleware import LoggingMiddleware, RequestIDMiddleware
from app.routers import auth, chat, users
from app.routers.chat import limiter

logger = logging.getLogger(__name__)


async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "error": "rate_limit_exceeded",
            "detail": "Too many requests. Max is 10 per minute per IP. Please slow down.",
        },
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    logger.info("startup", extra={
        "event": "startup",
        "environment": settings.environment,
        "model": settings.default_model,
    })
    yield
    logger.info("shutdown", extra={"event": "shutdown"})


app = FastAPI(
    title="Authed Chat API",
    description="Day 11 — JWT auth added on top of Day 10's protected chat.",
    lifespan=lifespan,
)

# slowapi reads the limiter from app.state.limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

# Middleware runs in reverse order — RequestIDMiddleware runs first, then LoggingMiddleware.
app.add_middleware(LoggingMiddleware)
app.add_middleware(RequestIDMiddleware)

# Routers
app.include_router(auth.router)    # POST /auth/register, POST /auth/login
app.include_router(users.router)   # GET /users/me
app.include_router(chat.router)    # POST /chat, GET /chat/sessions/{id}, DELETE /chat/sessions/{id}
