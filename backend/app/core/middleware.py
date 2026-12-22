import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .config import config


class SameOriginMiddleware(BaseHTTPMiddleware):
    """Página de outro site não pode mudar nada aqui pelo navegador de quem está com o painel aberto."""

    async def dispatch(self, request: Request, call_next):
        origin = request.headers.get("Origin")
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin and origin not in config.cors_allowed_origins:
            return JSONResponse({"detail": "Origem não autorizada."}, status_code=403)
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        # Clickjacking + base-uri lockdown. Kept minimal so Swagger UI at /docs
        # (which loads its own scripts/styles) keeps working.
        response.headers["Content-Security-Policy"] = "frame-ancestors 'none'; base-uri 'none'"
        # HSTS only when cookies are already Secure (i.e. HTTPS/production).
        if config.auth_cookie_secure:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return response


class RequestContextHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
