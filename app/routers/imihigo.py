from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db

router = APIRouter(prefix="/imihigo", tags=["Imihigo"])


def _build_imihigo_out(i: models.Imihigo) -> schemas.ImihigoOut:
    return schemas.ImihigoOut(
        id=i.id,
        sector_id=i.sector_id,
        sector_name=i.sector.name if i.sector else None,
        title=i.title,
        description=i.description,
        category=i.category,
        target_value=i.target_value,
        current_value=i.current_value,
        unit=i.unit,
        deadline=i.deadline,
        status=i.status,
        progress=i.progress,
        created_at=i.created_at,
    )


@router.get("/", response_model=List[schemas.ImihigoOut])
def list_imihigo(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == models.UserRole.EXEC_SEC:
        items = db.query(models.Imihigo).filter(
            models.Imihigo.sector_id == current_user.sector_id
        ).all()
    else:
        items = db.query(models.Imihigo).all()
    return [_build_imihigo_out(i) for i in items]


@router.get("/{imihigo_id}", response_model=schemas.ImihigoOut)
def get_imihigo(
    imihigo_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(models.Imihigo).filter(models.Imihigo.id == imihigo_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Imihigo not found")
    if current_user.role == models.UserRole.EXEC_SEC and item.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")
    return _build_imihigo_out(item)


@router.post("/", response_model=schemas.ImihigoOut, status_code=201)
def create_imihigo(
    payload: schemas.ImihigoCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Exec sec can only create for their sector
    if current_user.role == models.UserRole.EXEC_SEC and payload.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Cannot create imihigo for another sector")
    item = models.Imihigo(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return _build_imihigo_out(item)


@router.patch("/{imihigo_id}", response_model=schemas.ImihigoOut)
def update_imihigo(
    imihigo_id: int,
    payload: schemas.ImihigoUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(models.Imihigo).filter(models.Imihigo.id == imihigo_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Imihigo not found")
    if current_user.role == models.UserRole.EXEC_SEC and item.sector_id != current_user.sector_id:
        raise HTTPException(status_code=403, detail="Access restricted")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return _build_imihigo_out(item)
