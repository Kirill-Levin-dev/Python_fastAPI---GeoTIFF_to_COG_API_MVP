from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.persistence.database import get_db
from app.persistence.models import User
from app.schemas import Token, UserCreate, UserLogin, UserRead
from app.services.auth.service import DuplicateUserError, InvalidCredentialsError, login_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    try:
        return register_user(payload, db)
    except DuplicateUserError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists") from exc


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> Token:
    try:
        return login_user(payload, db)
    except InvalidCredentialsError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


@router.post("/token", response_model=Token)
async def token(request: Request, db: Session = Depends(get_db)) -> Token:
    # Swagger UI OAuth2 password flow uses application/x-www-form-urlencoded by default.
    body = (await request.body()).decode("utf-8", errors="replace")
    form = parse_qs(body)
    username = (form.get("username") or [""])[0]
    password = (form.get("password") or [""])[0]
    try:
        return login_user(UserLogin(username=username, password=password), db)
    except InvalidCredentialsError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
