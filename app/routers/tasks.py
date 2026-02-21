from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _build_task_out(t: models.Task, db: Session) -> schemas.TaskOut:
    return schemas.TaskOut(
        id=t.id,
        imihigo_id=t.imihigo_id,
        sector_id=t.sector_id,
        title=t.title,
        description=t.description,
        assigned_to=t.assigned_to,
        assigned_name=t.assigned_user.full_name if t.assigned_user else None,
        status=t.status,
        priority=t.priority,
        due_date=t.due_date,
        evidence_count=len(t.evidence),
        created_at=t.created_at,
    )


@router.get("/", response_model=List[schemas.TaskOut])
def list_tasks(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == models.UserRole.EXEC_SEC:
        tasks = db.query(models.Task).filter(
            models.Task.sector_id == current_user.sector_id
        ).all()
    else:
        tasks = db.query(models.Task).all()
    return [_build_task_out(t, db) for t in tasks]


@router.get("/sector/{sector_id}", response_model=List[schemas.TaskOut])
def list_tasks_by_sector(
    sector_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == models.UserRole.EXEC_SEC and sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")
    tasks = db.query(models.Task).filter(models.Task.sector_id == sector_id).all()
    return [_build_task_out(t, db) for t in tasks]


@router.post("/", response_model=schemas.TaskOut, status_code=201)
def create_task(
    payload: schemas.TaskCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == models.UserRole.EXEC_SEC and payload.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Cannot create task for another sector")
    task = models.Task(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return _build_task_out(task, db)


@router.patch("/{task_id}/status", response_model=schemas.TaskOut)
def update_task_status(
    task_id: int,
    payload: schemas.TaskStatusUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if current_user.role == models.UserRole.EXEC_SEC and task.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")
    task.status = payload.status
    db.commit()
    db.refresh(task)
    return _build_task_out(task, db)
