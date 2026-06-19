from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Request
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import os, uuid
from app.database import get_db
from app.models.crisis import CrisisReport, Evidence, InvestigationLog
from app.models.safehouse import SafeHouse
from app.models.patient import Patient
from app.models.user import User, generate_cuid
from app.schemas.crisis import CreateCrisisRequest, UpdateCrisisRequest, CreateInvestigationLogRequest
from app.dependencies import get_current_user, create_audit_log

router = APIRouter(prefix="/crisis", tags=["crisis"])

UPLOAD_DIR = "uploads/evidence"

@router.post("", status_code=201)
def create_crisis(
    body: CreateCrisisRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Use current_user.id if reporterId is not provided or to ensure it matches
    reporter_id = current_user.id

    if body.patientId:
        patient = db.query(Patient).filter(Patient.id == body.patientId).first()
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with ID {body.patientId} not found")

    if body.safeHouseId:
        sh = db.query(SafeHouse).filter(SafeHouse.id == body.safeHouseId).first()
        if not sh:
            raise HTTPException(status_code=404, detail=f"SafeHouse with ID {body.safeHouseId} not found")
        if sh.occupied >= sh.capacity:
            raise HTTPException(status_code=400, detail="SafeHouse is full")

    report = CrisisReport(
        id=generate_cuid(),
        patientId=body.patientId,
        reporterId=reporter_id,
        safeHouseId=body.safeHouseId,
        victimInitials=body.victimInitials,
        type=body.type,
        status=body.status or "BARU",
        priority=body.priority or "MEDIUM",
        description=body.description,
        date=datetime.fromisoformat(body.date) if body.date else datetime.utcnow(),
    )
    db.add(report)
    db.flush()

    if body.safeHouseId:
        sh = db.query(SafeHouse).filter(SafeHouse.id == body.safeHouseId).first()
        if sh:
            sh.occupied += 1

    initial_log = InvestigationLog(
        id=generate_cuid(),
        reportId=report.id,
        action="LAPORAN_DIBUAT",
        notes="Laporan krisis baru telah diterima oleh sistem."
    )
    db.add(initial_log)
    db.commit()
    db.refresh(report)
    create_audit_log(db, current_user.id, "CREATE_CRISIS_REPORT", "CRISIS", f'{{"id":"{report.id}"}}', request.client.host)
    return report

@router.get("")
def list_crisis(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(CrisisReport)
    if search:
        from sqlalchemy import or_
        q = q.filter(
            or_(
                CrisisReport.id.contains(search),
                CrisisReport.victimInitials.contains(search)
            )
        )
    if status:
        q = q.filter(CrisisReport.status == status)
    if priority:
        q = q.filter(CrisisReport.priority == priority)
    if type:
        q = q.filter(CrisisReport.type == type)
    reports = q.order_by(CrisisReport.createdAt.desc()).all()
    return [
        {
            **{c.name: getattr(r, c.name) for c in CrisisReport.__table__.columns},
            "reporter": {"id": r.reporter.id, "name": r.reporter.name},
            "patient": {"id": r.patient.id, "name": r.patient.name, "nik": r.patient.nik} if r.patient else None,
        }
        for r in reports
    ]

@router.get("/{report_id}")
def get_crisis(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(CrisisReport).filter(CrisisReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Crisis report not found")
    return {
        **{c.name: getattr(r, c.name) for c in CrisisReport.__table__.columns},
        "reporter": {"id": r.reporter.id, "name": r.reporter.name, "email": r.reporter.email, "role": r.reporter.role},
        "patient": {"id": r.patient.id, "name": r.patient.name, "nik": r.patient.nik} if r.patient else None,
        "safeHouse": {"id": r.safe_house.id, "name": r.safe_house.name, "capacity": r.safe_house.capacity, "occupied": r.safe_house.occupied} if r.safe_house else None,
        "evidences": [{"id": e.id, "url": e.url, "type": e.type, "reportId": e.reportId} for e in r.evidences],
        "logs": sorted([{"id": l.id, "action": l.action, "notes": l.notes, "createdAt": l.createdAt, "reportId": l.reportId} for l in r.logs], key=lambda x: x["createdAt"], reverse=True),
    }

@router.patch("/{report_id}")
def update_crisis(
    report_id: str,
    body: UpdateCrisisRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(CrisisReport).filter(CrisisReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Crisis report not found")

    data = body.dict(exclude_unset=True)
    new_safehouse_id = data.pop("safeHouseId", "UNCHANGED")

    # Handle safehouse change
    if new_safehouse_id != "UNCHANGED" and new_safehouse_id != r.safeHouseId:
        if r.safeHouseId:
            old_sh = db.query(SafeHouse).filter(SafeHouse.id == r.safeHouseId).first()
            if old_sh:
                old_sh.occupied = max(0, old_sh.occupied - 1)
        if new_safehouse_id:
            new_sh = db.query(SafeHouse).filter(SafeHouse.id == new_safehouse_id).first()
            if not new_sh:
                raise HTTPException(status_code=404, detail="New SafeHouse not found")
            if new_sh.occupied >= new_sh.capacity:
                raise HTTPException(status_code=400, detail="New SafeHouse is full")
            new_sh.occupied += 1
        r.safeHouseId = new_safehouse_id

    if "date" in data and data["date"]:
        data["date"] = datetime.fromisoformat(data["date"])

    for k, v in data.items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    create_audit_log(db, current_user.id, "UPDATE_CRISIS_REPORT", "CRISIS", f'{{"id":"{report_id}"}}', request.client.host)
    return r

@router.delete("/{report_id}")
def delete_crisis(
    report_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(CrisisReport).filter(CrisisReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Crisis report not found")
    if r.safeHouseId:
        sh = db.query(SafeHouse).filter(SafeHouse.id == r.safeHouseId).first()
        if sh:
            sh.occupied = max(0, sh.occupied - 1)
    db.delete(r)
    db.commit()
    create_audit_log(db, current_user.id, "DELETE_CRISIS_REPORT", "CRISIS", f'{{"id":"{report_id}"}}', request.client.host)
    return {"success": True}

@router.post("/{report_id}/logs", status_code=201)
def add_log(
    report_id: str,
    body: CreateInvestigationLogRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(CrisisReport).filter(CrisisReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Crisis report not found")
    log = InvestigationLog(
        id=generate_cuid(),
        reportId=report_id,
        action=body.action,
        notes=body.notes,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    create_audit_log(db, current_user.id, "ADD_INVESTIGATION_LOG", "CRISIS", f'{{"reportId":"{report_id}"}}', request.client.host)
    return log

@router.post("/{report_id}/evidence", status_code=201)
async def add_evidence(
    report_id: str,
    request: Request,
    type: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(CrisisReport).filter(CrisisReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Crisis report not found")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename)[1]
    filename = uuid.uuid4().hex + ext
    filepath = os.path.join(UPLOAD_DIR, filename)

    import aiofiles
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(await file.read())

    url = f"/uploads/evidence/{filename}"
    evidence = Evidence(
        id=generate_cuid(),
        reportId=report_id,
        url=url,
        type=type or file.content_type,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    create_audit_log(db, current_user.id, "UPLOAD_EVIDENCE", "CRISIS", f'{{"reportId":"{report_id}"}}', request.client.host)
    return evidence
