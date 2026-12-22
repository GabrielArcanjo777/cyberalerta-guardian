import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app import api
from app.auth import create_auth_router
from app.core.config import config
from app.core.middleware import RequestContextHeadersMiddleware, SameOriginMiddleware, SecurityHeadersMiddleware

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="CyberAlerta Guardian", debug=False)
if config.is_development:
    # Sem login obrigatório, outro site poderia apontar o próprio domínio para cá e ler os casos.
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "host.docker.internal", "backend", "testserver"],
    )
app.add_middleware(SameOriginMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestContextHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(create_auth_router())
app.include_router(api.public)
app.include_router(api.private)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Erro inesperado")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health():
    return {"status": "ok", "service": "cyberalerta-guardian-backend"}
