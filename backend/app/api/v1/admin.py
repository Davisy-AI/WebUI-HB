from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.security import get_password_hash
from app.db import get_db
from app.models import AuditLog, Image, ProcessJob, ProcessResult, User, UserRole, UserStatus
from app.schemas.auth import RegisterRequest, UserOut, UserUpdate

router = APIRouter(prefix="/admin", tags=["admin"])


def write_audit(db: Session, operator_id: int, action: str, target_type: str, target_id: str, detail: str = ""):
    db.add(
        AuditLog(
            operator_id=operator_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
    )


@router.get("/users", response_model=list[UserOut])
def list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()


@router.post("/users", response_model=UserOut)
def create_user(
    payload: RegisterRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    exists = db.query(User).filter(User.username == payload.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = User(
        username=payload.username,
        password_hash=get_password_hash(payload.password),
        role=UserRole.USER,
        status=UserStatus.APPROVED,
    )
    db.add(user)
    write_audit(db, admin.id, "create_user", "user", payload.username)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = payload.model_dump(exclude_none=True)

    # Keep admin accounts usable with the same status model as approved-only APIs.
    target_role = update_data.get("role", user.role)
    target_status = update_data.get("status", user.status)
    if target_role == UserRole.ADMIN and target_status != UserStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Admin status must be approved")

    for field, value in update_data.items():
        setattr(user, field, value)

    write_audit(db, admin.id, "update_user", "user", str(user.id), str(update_data))
    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    write_audit(db, admin.id, "delete_user", "user", str(user_id))
    db.commit()
    return {"ok": True}


@router.get("/images")
def admin_list_images(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(Image).order_by(Image.created_at.desc()).all()


@router.patch("/images/{image_id}")
def admin_update_image(
    image_id: int,
    filename: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    image.filename = filename
    write_audit(db, admin.id, "update_image", "image", str(image_id), filename)
    db.commit()
    return {"ok": True}


@router.delete("/images/{image_id}")
def admin_delete_image(image_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    db.delete(image)
    write_audit(db, admin.id, "delete_image", "image", str(image_id))
    db.commit()
    return {"ok": True}


@router.get("/results")
def admin_list_results(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return (
        db.query(ProcessResult)
        .join(ProcessJob, ProcessJob.id == ProcessResult.job_id)
        .order_by(ProcessResult.finished_at.desc())
        .all()
    )


@router.patch("/results/{result_id}")
def admin_update_result(
    result_id: int,
    summary: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    result = db.query(ProcessResult).filter(ProcessResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    result.summary = summary
    write_audit(db, admin.id, "update_result", "process_result", str(result_id), summary)
    db.commit()
    return {"ok": True}


@router.delete("/results/{result_id}")
def admin_delete_result(result_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    result = db.query(ProcessResult).filter(ProcessResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    db.delete(result)
    write_audit(db, admin.id, "delete_result", "process_result", str(result_id))
    db.commit()
    return {"ok": True}
