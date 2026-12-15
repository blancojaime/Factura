"""Aplicación FastAPI: API REST + frontend estático (modalidad web y base del escritorio)."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, config, licencia as lic
from .db import SessionLocal, init_db
from .routers import ajustes, archivo, asistencia, auth, catalogos, contratos, licencia, memorandums, permisos, personal, reportes, sistema
from .services.proceso import ReglaNegocio


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as s:
        lic.cargar_archivo(s)
        s.commit()
    yield


app = FastAPI(title="JB-Personal", version=__version__, lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.exception_handler(ReglaNegocio)
async def regla(_: Request, e: ReglaNegocio):
    return JSONResponse({"detail": str(e)}, status_code=422)


@app.middleware("http")
async def modo_solo_lectura(request: Request, call_next):
    """Sin licencia vigente ni prueba: solo lectura (consultas, respaldos y activación siguen disponibles)."""
    if lic.requiere_bloqueo(request.method, request.url.path):
        bloq, msg = lic.bloqueado(SessionLocal)
        if bloq:
            return JSONResponse({"detail": msg}, status_code=402)
    return await call_next(request)


@app.middleware("http")
async def cabeceras(request: Request, call_next):
    r = await call_next(request)
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("X-Frame-Options", "DENY")
    r.headers.setdefault("Referrer-Policy", "no-referrer")
    if not request.url.path.startswith("/api/docs"):
        r.headers.setdefault("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-src 'self'; object-src 'self'")
    return r


for m in (auth, catalogos, personal, asistencia, permisos, reportes, sistema, licencia, ajustes, memorandums, contratos, archivo):
    app.include_router(m.router)


@app.middleware("http")
async def sin_cache_interfaz(request, call_next):
    """La interfaz (index, app.js, estilos) no se guarda en el navegador: tras actualizar el programa se ve la versión nueva al instante."""
    resp = await call_next(request)
    p = request.url.path
    if p == "/" or p.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp


@app.get("/api/salud")
def salud():
    return {"ok": True, "version": __version__}


if config.FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=config.FRONTEND_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        # los archivos de la interfaz llevan la versión en la URL: tras actualizar, el navegador nunca usa copias viejas
        html = (config.FRONTEND_DIR / "index.html").read_text(encoding="utf-8").replace('/static/app.js"', f'/static/app.js?v={__version__}"').replace('/static/styles.css"', f'/static/styles.css?v={__version__}"')
        return HTMLResponse(html, headers={"Cache-Control": "no-cache, must-revalidate"})
