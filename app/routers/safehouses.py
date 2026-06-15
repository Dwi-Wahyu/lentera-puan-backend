from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.safehouse import SafeHouse
from app.models.user import User, generate_cuid
from app.schemas.safehouse import CreateSafeHouseRequest, UpdateSafeHouseRequest
from app.dependencies import get_current_user, create_audit_log

router = APIRouter(prefix="/safehouses", tags=["safehouses"])

@router.post("", status_code=201)
def create_safehouse(
    body: CreateSafeHouseRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = SafeHouse(id=generate_cuid(), **body.dict(exclude_unset=True))
    db.add(sh)
    db.commit()
    db.refresh(sh)
    create_audit_log(db, current_user.id, "CREATE_SAFEHOUSE", "SAFEHOUSE", f'{{"id":"{sh.id}", "name":"{sh.name}"}}', request.client.host)
    return sh

@router.get("")
def list_safehouses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    safehouses = db.query(SafeHouse).all()
    result = []
    for sh in safehouses:
        d = {
            "id": sh.id, "name": sh.name, "capacity": sh.capacity,
            "occupied": sh.occupied, "status": sh.status,
            "safetyLevel": sh.safetyLevel, "location": sh.location,
            "_count": {"residents": len(sh.residents)}
        }
        result.append(d)
    return result

@router.get("/{safehouse_id}")
def get_safehouse(
    safehouse_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = db.query(SafeHouse).filter(SafeHouse.id == safehouse_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="SafeHouse not found")
    return {
        "id": sh.id, "name": sh.name, "capacity": sh.capacity,
        "occupied": sh.occupied, "status": sh.status,
        "safetyLevel": sh.safetyLevel, "location": sh.location,
        "residents": [
            {
                "id": r.id, "victimInitials": r.victimInitials, "type": r.type,
                "status": r.status, "priority": r.priority, "date": r.date,
                "patient": {"id": r.patient.id, "name": r.patient.name, "nik": r.patient.nik} if r.patient else None,
                "reporter": {"id": r.reporter.id, "name": r.reporter.name}
            }
            for r in sh.residents
        ]
    }

@router.patch("/{safehouse_id}")
def update_safehouse(
    safehouse_id: str,
    body: UpdateSafeHouseRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = db.query(SafeHouse).filter(SafeHouse.id == safehouse_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="SafeHouse not found")
    for k, v in body.dict(exclude_unset=True).items():
        setattr(sh, k, v)
    db.commit()
    db.refresh(sh)
    create_audit_log(db, current_user.id, "UPDATE_SAFEHOUSE", "SAFEHOUSE", f'{{"id":"{safehouse_id}"}}', request.client.host)
    return sh

@router.delete("/{safehouse_id}")
def delete_safehouse(
    safehouse_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = db.query(SafeHouse).filter(SafeHouse.id == safehouse_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="SafeHouse not found")
    db.delete(sh)
    db.commit()
    create_audit_log(db, current_user.id, "DELETE_SAFEHOUSE", "SAFEHOUSE", f'{{"id":"{safehouse_id}"}}', request.client.host)
    return {"success": True}
