from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.patient import Patient
from app.models.user import generate_cuid
from app.schemas.patient import CreatePatientRequest, UpdatePatientRequest
from app.dependencies import get_current_user, create_audit_log
from app.models.user import User

router = APIRouter(prefix="/patients", tags=["patients"])

@router.post("", status_code=201)
def create_patient(
    body: CreatePatientRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing = db.query(Patient).filter(Patient.nik == body.nik).first()
    if existing:
        raise HTTPException(status_code=409, detail="Patient with this NIK already exists")

    patient = Patient(
        id=generate_cuid(),
        name=body.name,
        nik=body.nik,
        category=body.category.value,
        nutritionStatus=body.nutritionStatus,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    create_audit_log(db, current_user.id, "CREATE_PATIENT", "PATIENT", f'{{"id":"{patient.id}"}}', request.client.host)
    return patient

@router.get("")
def list_patients(
    search: Optional[str] = Query(None),
    name: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    nutritionStatus: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from sqlalchemy import or_
    q = db.query(Patient)
    if search:
        q = q.filter(or_(Patient.name.contains(search), Patient.nik.contains(search)))
    if name:
        q = q.filter(Patient.name.contains(name))
    if category:
        q = q.filter(Patient.category == category)
    if nutritionStatus:
        q = q.filter(Patient.nutritionStatus == nutritionStatus)
    patients = q.order_by(Patient.createdAt.desc()).all()

    result = []
    for p in patients:
        pd = {
            "id": p.id, "name": p.name, "nik": p.nik, "category": p.category,
            "lastCheckup": p.lastCheckup, "nutritionStatus": p.nutritionStatus,
            "createdAt": p.createdAt, "updatedAt": p.updatedAt,
            "crisisReports": [{"id": r.id, "type": r.type, "victimInitials": r.victimInitials} for r in p.crisis_reports]
        }
        result.append(pd)
    return result

@router.get("/{patient_id}")
def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {
        "id": patient.id, "name": patient.name, "nik": patient.nik,
        "category": patient.category, "lastCheckup": patient.lastCheckup,
        "nutritionStatus": patient.nutritionStatus, "createdAt": patient.createdAt,
        "updatedAt": patient.updatedAt,
        "checkups": sorted([
            {"id": c.id, "date": c.date, "notes": c.notes, "status": c.status, "patientId": c.patientId}
            for c in patient.checkups
        ], key=lambda x: x["date"], reverse=True),
        "crisisReports": [
            {"id": r.id, "type": r.type, "status": r.status, "priority": r.priority,
             "victimInitials": r.victimInitials, "date": r.date, "createdAt": r.createdAt}
            for r in patient.crisis_reports
        ]
    }

@router.patch("/{patient_id}")
def update_patient(
    patient_id: str,
    body: UpdatePatientRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    data = body.dict(exclude_unset=True)
    if "category" in data and hasattr(data["category"], "value"):
        data["category"] = data["category"].value
    for k, v in data.items():
        setattr(patient, k, v)
    db.commit()
    db.refresh(patient)
    create_audit_log(db, current_user.id, "UPDATE_PATIENT", "PATIENT", f'{{"id":"{patient_id}"}}', request.client.host)
    return patient

@router.delete("/{patient_id}")
def delete_patient(
    patient_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    db.delete(patient)
    db.commit()
    create_audit_log(db, current_user.id, "DELETE_PATIENT", "PATIENT", f'{{"id":"{patient_id}"}}', request.client.host)
    return {"success": True}
