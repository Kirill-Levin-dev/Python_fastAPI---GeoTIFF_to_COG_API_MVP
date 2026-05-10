import pytest
from sqlalchemy import select

import app.main as main_module
from app.core.security import decode_access_token, verify_password
from app.persistence.models import User
from app.schemas import UserCreate, UserLogin


def test_registration_login_and_protected_endpoint(db_session):
    db, _ = db_session
    user = main_module.register(UserCreate(username="alice", password="password123"), db=db)
    assert user.username == "alice"
    assert user.password_hash != "password123"

    with pytest.raises(main_module.HTTPException) as exc:
        main_module.register(UserCreate(username="alice", password="password123"), db=db)
    assert exc.value.status_code == 409

    user = db.scalar(select(User).where(User.username == "alice"))
    assert user is not None
    assert user.password_hash != "password123"
    assert verify_password("password123", user.password_hash)

    with pytest.raises(main_module.HTTPException) as exc:
        main_module.login(UserLogin(username="alice", password="wrongpass"), db=db)
    assert exc.value.status_code == 401

    token = main_module.login(UserLogin(username="alice", password="password123"), db=db).access_token

    current_user = main_module.get_current_user(token=token, db=db)
    assert current_user.username == "alice"


def test_invalid_bearer_token_rejected():
    with pytest.raises(main_module.HTTPException) as exc:
        decode_access_token("invalid")
    assert exc.value.status_code == 401
