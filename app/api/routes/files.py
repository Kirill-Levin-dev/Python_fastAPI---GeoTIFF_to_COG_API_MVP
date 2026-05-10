from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.persistence.database import get_db
from app.persistence.models import User
from app.schemas import FileListResponse, FileStatusResponse
from app.services.files.cog import CogUnavailableError, cog_info_response
from app.services.files.service import FileObjectNotFoundError, file_status, list_file_statuses
from app.services.titiler.client import TiTilerClient, get_titiler_client

router = APIRouter(prefix="/files", tags=["files"])


@router.get("", response_model=FileListResponse)
def list_files(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> FileListResponse:
    return list_file_statuses(db, user)


@router.get("/{file_id}/status", response_model=FileStatusResponse)
def get_file_status(
    file_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileStatusResponse:
    try:
        return file_status(db, file_id, user)
    except FileObjectNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found") from exc


@router.get("/{file_id}/cog")
def access_cog(
    file_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    titiler: TiTilerClient = Depends(get_titiler_client),
) -> Response:
    try:
        titiler_response = cog_info_response(file_id, user, db, titiler)
        return Response(
            content=titiler_response.content,
            status_code=titiler_response.status_code,
            media_type=titiler_response.media_type,
            headers=titiler_response.headers,
        )
    except FileObjectNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found") from exc
    except CogUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="COG is not available") from exc
