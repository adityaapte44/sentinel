"""Shared FastAPI dependencies: DB session, current user, and role-based access control."""
import uuid
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.models.enums import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# Role hierarchy used for "at least this level" checks across the app.
ROLE_RANK = {
    UserRole.INSPECTOR: 1,
    UserRole.ENGINEER: 2,
    UserRole.MANAGER: 3,
    UserRole.EXECUTIVE: 4,
    UserRole.ADMINISTRATOR: 5,
}


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise credentials_exception
    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_roles(*allowed: UserRole) -> Callable[[User], User]:
    """Dependency factory: raises 403 unless current_user.role is one of `allowed`."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed and current_user.role != UserRole.ADMINISTRATOR:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role permissions")
        return current_user

    return _checker


def require_min_role(minimum: UserRole) -> Callable[[User], User]:
    """Dependency factory: raises 403 unless current_user's role rank >= minimum's rank."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if ROLE_RANK[current_user.role] < ROLE_RANK[minimum]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role permissions")
        return current_user

    return _checker
