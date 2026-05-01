import hashlib
import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_approved_user
from app.core.config import settings
from app.db import get_db
from app.models import Image, JobStatus, ProcessJob, ProcessResult, User
from app.schemas.image import ImageOut, ProcessJobOut, ProcessResultOut
from app.tasks import run_image_processing

router = APIRouter(prefix="/images", tags=["images"])


def ensure_dirs():
    Path(settings.storage_original_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.storage_result_dir).mkdir(parents=True, exist_ok=True)


@router.post("/upload", response_model=ImageOut)
async def upload_image(
    file: UploadFile = File(...),
    current: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    ensure_dirs()
    allowed = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    data = await file.read()
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large")

    ext = os.path.splitext(file.filename)[1] or ".bin"
    file_hash = hashlib.sha256(data).hexdigest()
    rel_path = f"{current.id}/{uuid4().hex}{ext}"
    full_path = Path(settings.storage_original_dir) / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_bytes(data)

    image = Image(
        owner_id=current.id,
        original_path=str(full_path),
        filename=file.filename,
        content_type=file.content_type,
        size_bytes=len(data),
        file_hash=file_hash,
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


@router.post("/process/{image_id}", response_model=ProcessJobOut)
def process_uploaded_image(
    image_id: int,
    process_type: str = Form(default="edge_detect"),
    current: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image or image.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Image not found")

    job = ProcessJob(image_id=image.id, process_type=process_type, status=JobStatus.QUEUED)
    db.add(job)
    db.commit()
    db.refresh(job)
    run_image_processing.delay(job.id)
    return job


@router.get("/jobs/{job_id}", response_model=ProcessJobOut)
def job_status(job_id: int, current: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    job = (
        db.query(ProcessJob)
        .join(Image, Image.id == ProcessJob.image_id)
        .filter(ProcessJob.id == job_id, Image.owner_id == current.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/mine", response_model=list[ImageOut])
def my_images(current: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    return db.query(Image).filter(Image.owner_id == current.id).order_by(Image.created_at.desc()).all()


@router.get("/{image_id}/preview")
def preview_image(image_id: int, current: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    image = db.query(Image).filter(Image.id == image_id, Image.owner_id == current.id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    if not Path(image.original_path).exists():
        raise HTTPException(status_code=404, detail="Image file missing")
    return FileResponse(image.original_path, media_type=image.content_type, filename=image.filename)


@router.get("/results/mine", response_model=list[ProcessResultOut])
def my_results(current: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    return (
        db.query(ProcessResult)
        .join(ProcessJob, ProcessJob.id == ProcessResult.job_id)
        .join(Image, Image.id == ProcessJob.image_id)
        .filter(Image.owner_id == current.id)
        .order_by(ProcessResult.finished_at.desc())
        .all()
    )


@router.get("/results/{result_id}/preview")
def preview_result(result_id: int, current: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    result = (
        db.query(ProcessResult)
        .join(ProcessJob, ProcessJob.id == ProcessResult.job_id)
        .join(Image, Image.id == ProcessJob.image_id)
        .filter(ProcessResult.id == result_id, Image.owner_id == current.id)
        .first()
    )
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    if not Path(result.result_path).exists():
        raise HTTPException(status_code=404, detail="Result file missing")
    return FileResponse(result.result_path, media_type="image/png")
