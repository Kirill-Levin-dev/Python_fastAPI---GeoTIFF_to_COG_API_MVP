from sqlalchemy.orm import Session

from app.persistence.models import ProcessingStatus, User
from app.services.files.service import owned_file
from app.services.titiler.client import TiTilerClient, TiTilerResponse


class CogUnavailableError(Exception):
    pass


def cog_info_response(file_id: str, user: User, db: Session, titiler: TiTilerClient) -> TiTilerResponse:
    file_obj = owned_file(db, file_id, user)
    if (
        file_obj.processing_status != ProcessingStatus.SUCCEEDED
        or not file_obj.cog_bucket
        or not file_obj.cog_object_key
    ):
        raise CogUnavailableError(file_id)
    return titiler.cog_info(f"s3://{file_obj.cog_bucket}/{file_obj.cog_object_key}")
