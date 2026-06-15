from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.models.intervention import InterventionSession
from app.models.patient import Patient
from app.models.crisis import CrisisReport
from app.models.user import User, generate_cuid
from app.schemas.intervention import CreateInterventionRequest, UpdateInterventionRequest
from app.dependencies import get_current_user

router = APIRouter(prefix="/interventions", tags=["interventions"])

def _serialize(session: InterventionSession):
    return {
        "id": session.id,
        "patientId": session.patientId,
        "reportId": session.reportId,
        "counselorId": session.counselorId,
        "date": session.date,
        "time": session.time,
        "type": session.type,
        "status": session.status,
        "patient": {"id": session.patient.id, "name": session.patient.name, "nik": session.patient.nik,
                    "category": session.patient.category, "nutritionStatus": session.patient.nutritionStatus},
        "report": {"id": session.report.id, "type": session.report.type, "status": session.report.status} if session.report else None,
        "counselor": {"id": session.counselor.id, "name": session.counselor.name},
    }

@router.post("", status_code=201)
def create_intervention(
    body: CreateInterventionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    counselor = db.query(User).filter(User.id == body.counselorId).first()
    if not counselor:
        raise HTTPException(status_code=404, detail="Counselor not found")
    patient = db.query(Patient).filter(Patient.id == body.patientId).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if body.reportId:
        report = db.query(CrisisReport).filter(CrisisReport.id == body.reportId).first()
        if not report:
            raise HTTPException(status_code=404, detail="Crisis report not found")
        if report.patientId != body.patientId:
            raise HTTPException(status_code=400, detail="Report does not belong to the selected patient")

    session = InterventionSession(
        id=generate_cuid(),
        patientId=body.patientId,
        reportId=body.reportId,
        counselorId=body.counselorId,
        date=datetime.fromisoformat(body.date),
        time=body.time,
        type=body.type,
        status=body.status or "MENDATANG",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return _serialize(session)

@router.get("")
def list_interventions(
    counselorId: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    patientId: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(InterventionSession)
    if counselorId:
        q = q.filter(InterventionSession.counselorId == counselorId)
    if status:
        q = q.filter(InterventionSession.status == status)
    if patientId:
        q = q.filter(InterventionSession.patientId == patientId)
    sessions = q.order_by(InterventionSession.date.asc()).all()
    return [_serialize(s) for s in sessions]

@router.get("/{session_id}")
def get_intervention(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(InterventionSession).filter(InterventionSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Intervention session not found")
    return _serialize(session)

@router.patch("/{session_id}")
def update_intervention(
    session_id: str,
    body: UpdateInterventionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(InterventionSession).filter(InterventionSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Intervention session not found")
    data = body.dict(exclude_unset=True)
    if "date" in data:
        data["date"] = datetime.fromisoformat(data["date"])
    for k, v in data.items():
        setattr(session, k, v)
    db.commit()
    db.refresh(session)
    return _serialize(session)

@router.delete("/{session_id}")
def delete_intervention(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(InterventionSession).filter(InterventionSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Intervention session not found")
    db.delete(session)
    db.commit()
    return {"success": True}
