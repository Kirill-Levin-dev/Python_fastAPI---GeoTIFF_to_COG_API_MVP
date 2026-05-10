from fastapi import FastAPI, HTTPException

from app.api.routes import auth, files, health, uploads
from app.api.routes.auth import login, register
from app.api.routes.files import access_cog, get_file_status, list_files
from app.api.routes.uploads import complete_upload, initiate_upload
from app.core.security import decode_access_token, get_current_user


def create_app() -> FastAPI:
    api = FastAPI(title="GeoTIFF COG API")
    api.include_router(health.router)
    api.include_router(auth.router)
    api.include_router(uploads.router)
    api.include_router(files.router)
    return api


app = create_app()

__all__ = [
    "HTTPException",
    "access_cog",
    "app",
    "complete_upload",
    "create_app",
    "decode_access_token",
    "get_current_user",
    "get_file_status",
    "initiate_upload",
    "list_files",
    "login",
    "register",
]
