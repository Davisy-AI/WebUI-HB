from pathlib import Path
from uuid import uuid4

from app.celery_app import celery_app
from app.core.config import settings
from app.db import SessionLocal
from app.models import Image, JobStatus, ProcessJob, ProcessResult
from app.services.image_processor import process_image


@celery_app.task(name="app.tasks.run_image_processing")
def run_image_processing(job_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.query(ProcessJob).filter(ProcessJob.id == job_id).first()
        if not job:
            return
        image = db.query(Image).filter(Image.id == job.image_id).first()
        if not image:
            job.status = JobStatus.FAILED
            job.error_message = "Image not found"
            db.commit()
            return

        job.status = JobStatus.RUNNING
        db.commit()

        output_rel = f"{image.owner_id}/{uuid4().hex}_{Path(image.filename).name}"
        output_path = str(Path(settings.storage_result_dir) / output_rel)
        summary = process_image(image.original_path, output_path, job.process_type)

        result = db.query(ProcessResult).filter(ProcessResult.job_id == job.id).first()
        if not result:
            result = ProcessResult(job_id=job.id, result_path=output_path, summary=summary)
            db.add(result)
        else:
            result.result_path = output_path
            result.summary = summary

        job.status = JobStatus.SUCCESS
        job.error_message = None
        db.commit()
    except Exception as exc:  # noqa: BLE001
        job = db.query(ProcessJob).filter(ProcessJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            db.commit()
    finally:
        db.close()
