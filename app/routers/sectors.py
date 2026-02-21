from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db

router = APIRouter(prefix="/sectors", tags=["Sectors"])


def _build_sector_out(sector: models.Sector, db: Session) -> schemas.SectorOut:
    exec_sec = db.query(models.User).filter(
        models.User.sector_id == sector.id,
        models.User.role == models.UserRole.EXEC_SEC,
    ).first()

    imihigo_list = db.query(models.Imihigo).filter(models.Imihigo.sector_id == sector.id).all()
    avg_progress = 0.0
    if imihigo_list:
        avg_progress = round(sum(i.progress for i in imihigo_list) / len(imihigo_list), 4)

    return schemas.SectorOut(
        id=sector.id,
        name=sector.name,
        district=sector.district,
        province=sector.province,
        population=sector.population,
        area_km2=sector.area_km2,
        imihigo_count=len(imihigo_list),
        average_progress=avg_progress,
        exec_secretary=schemas.UserOut(
            id=exec_sec.id,
            national_id=exec_sec.national_id,
            full_name=exec_sec.full_name,
            role=exec_sec.role,
            sector_id=exec_sec.sector_id,
            sector_name=sector.name,
            phone=exec_sec.phone,
            avatar_url=exec_sec.avatar_url,
            is_active=exec_sec.is_active,
        ) if exec_sec else None,
    )


@router.get("/", response_model=List[schemas.SectorOut])
def list_sectors(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Mayor: returns all sectors.
    Executive Secretary: returns only their own sector.
    """
    if current_user.role == models.UserRole.MAYOR:
        sectors = db.query(models.Sector).all()
    else:
        sectors = db.query(models.Sector).filter(
            models.Sector.id == current_user.sector_id
        ).all()

    return [_build_sector_out(s, db) for s in sectors]


@router.get("/{sector_id}", response_model=schemas.SectorOut)
def get_sector(
    sector_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Exec secs can only see their own sector
    if current_user.role == models.UserRole.EXEC_SEC and current_user.sector_id != sector_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access to this sector is restricted")

    sector = db.query(models.Sector).filter(models.Sector.id == sector_id).first()
    if not sector:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Sector not found")

    return _build_sector_out(sector, db)


@router.get("/stats/district", response_model=schemas.DistrictStats)
def get_district_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """District-wide aggregated stats — Mayor only."""
    if current_user.role == models.UserRole.EXEC_SEC:
        # Return sector-specific stats
        sector_id = current_user.sector_id
        imihigo = db.query(models.Imihigo).filter(models.Imihigo.sector_id == sector_id).all()
        tasks = db.query(models.Task).filter(models.Task.sector_id == sector_id).all()
        sectors_count = 1
    else:
        imihigo = db.query(models.Imihigo).all()
        tasks = db.query(models.Task).all()
        sectors_count = db.query(models.Sector).count()

    avg_progress = round(sum(i.progress for i in imihigo) / len(imihigo), 4) if imihigo else 0.0

    return schemas.DistrictStats(
        total_sectors=sectors_count,
        average_progress=avg_progress,
        total_imihigo=len(imihigo),
        total_tasks=len(tasks),
        completed_tasks=len([t for t in tasks if t.status in (models.TaskStatus.COMPLETED, models.TaskStatus.VERIFIED)]),
        red_flags=len([i for i in imihigo if i.status == models.ImihigoStatus.RED_FLAG]),
        on_track=len([i for i in imihigo if i.status == models.ImihigoStatus.ON_TRACK]),
        delayed=len([i for i in imihigo if i.status == models.ImihigoStatus.DELAYED]),
    )
