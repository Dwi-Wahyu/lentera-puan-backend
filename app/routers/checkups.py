from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.models.checkup import MedicalCheckup
from app.models.patient import Patient
from app.models.user import User, generate_cuid
from app.schemas.checkup import CreateCheckupRequest, UpdateCheckupRequest
from app.dependencies import get_current_user

router = APIRouter(prefix="/checkups", tags=["checkups"])

def sync_patient_summary(db: Session, patient_id: str):
    latest = db.query(MedicalCheckup).filter(
        MedicalCheckup.patientId == patient_id
    ).order_by(MedicalCheckup.date.desc()).first()

    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if latest:
        patient.lastCheckup = latest.date
        patient.nutritionStatus = latest.status
    else:
        patient.lastCheckup = None
        patient.nutritionStatus = "NORMAL"
    db.commit()

@router.post("", status_code=201)
def create_checkup(
    body: CreateCheckupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == body.patientId).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    checkup = MedicalCheckup(
        id=generate_cuid(),
        patientId=body.patientId,
        date=datetime.fromisoformat(body.date) if body.date else datetime.utcnow(),
        status=body.status,
        notes=body.notes,
    )
    db.add(checkup)
    db.commit()
    db.refresh(checkup)
    sync_patient_summary(db, body.patientId)
    return checkup

@router.get("/patient/{patient_id}")
def list_checkups_by_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(MedicalCheckup).filter(
        MedicalCheckup.patientId == patient_id
    ).order_by(MedicalCheckup.date.desc()).all()

@router.get("/{checkup_id}")
def get_checkup(
    checkup_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    checkup = db.query(MedicalCheckup).filter(MedicalCheckup.id == checkup_id).first()
    if not checkup:
        raise HTTPException(status_code=404, detail="Checkup not found")
    return {
        "id": checkup.id, "patientId": checkup.patientId,
        "date": checkup.date, "notes": checkup.notes, "status": checkup.status,
        "patient": {"id": checkup.patient.id, "name": checkup.patient.name}
    }

@router.patch("/{checkup_id}")
def update_checkup(
    checkup_id: str,
    body: UpdateCheckupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    checkup = db.query(MedicalCheckup).filter(MedicalCheckup.id == checkup_id).first()
    if not checkup:
        raise HTTPException(status_code=404, detail="Checkup not found")
    data = body.dict(exclude_unset=True)
    if "date" in data:
        data["date"] = datetime.fromisoformat(data["date"])
    for k, v in data.items():
        setattr(checkup, k, v)
    db.commit()
    db.refresh(checkup)
    sync_patient_summary(db, checkup.patientId)
    return checkup

@router.delete("/{checkup_id}")
def delete_checkup(
    checkup_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    checkup = db.query(MedicalCheckup).filter(MedicalCheckup.id == checkup_id).first()
    if not checkup:
        raise HTTPException(status_code=404, detail="Checkup not found")
    patient_id = checkup.patientId
    db.delete(checkup)
    db.commit()
    sync_patient_summary(db, patient_id)
    return {"success": True}
