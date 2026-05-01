from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import ALGORITHM
from app.db import get_db
from app.models import User, UserRole, UserStatus


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        subject = payload.get("sub")
        if not subject:
            raise unauthorized
    except JWTError as exc:
        raise unauthorized from exc

    user = db.query(User).filter(User.id == int(subject)).first()
    if not user:
        raise unauthorized
    if not user.is_active or user.status == UserStatus.DISABLED:
        raise HTTPException(status_code=403, detail="User disabled")
    return user


def require_admin(current: User = Depends(get_current_user)) -> User:
    if current.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin required")
    return current


def require_approved_user(current: User = Depends(get_current_user)) -> User:
    if current.status != UserStatus.APPROVED:
        raise HTTPException(status_code=403, detail="User not approved")
    return current
