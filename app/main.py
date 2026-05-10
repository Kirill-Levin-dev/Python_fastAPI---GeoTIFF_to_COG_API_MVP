from fastapi import FastAPI

from app.api.routes import auth, files, health, uploads


def create_app() -> FastAPI:
    api = FastAPI(title="GeoTIFF COG API")
    api.include_router(health.router)
    api.include_router(auth.router)
    api.include_router(uploads.router)
    api.include_router(files.router)
    return api


app = create_app()
