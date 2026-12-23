from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .db import engine as database
from .routers import admin, org, work

app = FastAPI(title="Agency OS", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.middleware("http")
async def require_app_header(request: Request, call_next):
    """Browsers will not let another website add this header, so it blocks forged requests."""
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-agency-os") != "1":
        return JSONResponse({"detail": "Request blocked: missing X-Agency-OS header."}, 403)
    return await call_next(request)


@app.get("/api/health")
def health():
    with database.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"ok": True}


for module in (admin, org, work):
    app.include_router(module.router, prefix="/api")
