from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models import JobStatus


class ImageOut(BaseModel):
    id: int
    owner_id: int
    original_path: str
    filename: str
    content_type: str
    size_bytes: int
    file_hash: str
    created_at: datetime

    class Config:
        from_attributes = True


class ProcessJobOut(BaseModel):
    id: int
    image_id: int
    process_type: str
    status: JobStatus
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ProcessResultOut(BaseModel):
    id: int
    job_id: int
    result_path: str
    summary: str
    finished_at: datetime

    class Config:
        from_attributes = True
