from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.persistence.database import get_db
from app.persistence.models import User
from app.schemas import FileStatusResponse, UploadInitiateRequest, UploadInitiateResponse
from app.services.files.service import FileObjectNotFoundError
from app.services.queue.rq import RQQueueService, get_queue_service
from app.services.storage.minio import MinioStorage, get_storage
from app.services.uploads.service import (
    QueueingFailedError,
    UploadedObjectMissingError,
    complete_upload as complete_upload_workflow,
    initiate_upload as initiate_upload_workflow,
)

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("", response_model=UploadInitiateResponse, status_code=status.HTTP_201_CREATED)
def initiate_upload(
    payload: UploadInitiateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: MinioStorage = Depends(get_storage),
) -> UploadInitiateResponse:
    return initiate_upload_workflow(payload, user, db, storage)


@router.post("/{file_id}/complete", response_model=FileStatusResponse)
def complete_upload(
    file_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: MinioStorage = Depends(get_storage),
    queue_service: RQQueueService = Depends(get_queue_service),
) -> FileStatusResponse:
    try:
        return complete_upload_workflow(file_id, user, db, storage, queue_service)
    except FileObjectNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found") from exc
    except UploadedObjectMissingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded object not found") from exc
    except QueueingFailedError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
