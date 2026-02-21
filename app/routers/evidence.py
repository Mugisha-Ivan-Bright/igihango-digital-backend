import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db
from ..config import settings
import aiofiles

router = APIRouter(prefix="/evidence", tags=["Evidence"])


@router.get("/task/{task_id}", response_model=List[schemas.EvidenceOut])
def list_evidence(
    task_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if current_user.role == models.UserRole.EXEC_SEC and task.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")

    items = db.query(models.Evidence).filter(models.Evidence.task_id == task_id).all()
    return [_build_evidence_out(e) for e in items]


@router.post("/upload", response_model=schemas.EvidenceOut, status_code=201)
async def upload_evidence(
    task_id: int = Form(...),
    title: str = Form(...),
    description: str = Form(None),
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if current_user.role == models.UserRole.EXEC_SEC and task.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")

    # Determine file type
    content_type = file.content_type or ""
    if content_type.startswith("image"):
        file_type = models.FileType.PHOTO
    elif content_type.startswith("video"):
        file_type = models.FileType.VIDEO
    else:
        file_type = models.FileType.DOCUMENT

    # Save file
    ext = file.filename.split(".")[-1] if file.filename else "bin"
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_dir = os.path.join(settings.UPLOAD_DIR, "evidence")
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, filename)

    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    evidence = models.Evidence(
        task_id=task_id,
        uploaded_by=current_user.id,
        title=title,
        description=description,
        file_url=f"/uploads/evidence/{filename}",
        file_type=file_type,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return _build_evidence_out(evidence)


@router.patch("/{evidence_id}/verify", response_model=schemas.EvidenceOut)
def verify_evidence(
    evidence_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Only Mayor can verify evidence."""
    if current_user.role != models.UserRole.MAYOR:
        raise HTTPException(status_code=403, detail="Only Mayor can verify evidence")

    from datetime import datetime
    evidence = db.query(models.Evidence).filter(models.Evidence.id == evidence_id).first()
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    evidence.verified_by = current_user.id
    evidence.verified_at = datetime.utcnow()
    db.commit()
    db.refresh(evidence)
    return _build_evidence_out(evidence)


def _build_evidence_out(e: models.Evidence) -> schemas.EvidenceOut:
    return schemas.EvidenceOut(
        id=e.id,
        task_id=e.task_id,
        uploaded_by=e.uploaded_by,
        uploader_name=e.uploader.full_name if e.uploader else None,
        title=e.title,
        description=e.description,
        file_url=e.file_url,
        file_type=e.file_type,
        verified_by=e.verified_by,
        verified_at=e.verified_at,
        created_at=e.created_at,
    )
