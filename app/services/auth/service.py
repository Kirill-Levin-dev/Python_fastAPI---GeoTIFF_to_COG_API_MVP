from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.persistence.models import User
from app.schemas import Token, UserCreate, UserLogin


class DuplicateUserError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def register_user(payload: UserCreate, db: Session) -> User:
    user = User(username=payload.username, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateUserError from exc
    db.refresh(user)
    return user


def login_user(payload: UserLogin, db: Session) -> Token:
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise InvalidCredentialsError
    return Token(access_token=create_access_token(user.id))
