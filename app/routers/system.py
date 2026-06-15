from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db
from app.models.system import SystemConfig
from app.models.user import User, AuditLog, generate_cuid
from app.models.patient import Patient
from app.models.crisis import CrisisReport
from app.models.safehouse import SafeHouse
from app.models.intervention import InterventionSession
from app.schemas.system import UpdateConfigRequest
from app.dependencies import get_current_user, require_roles, create_audit_log

router = APIRouter(prefix="/system", tags=["system"])

def get_or_create_config(db: Session) -> SystemConfig:
    config = db.query(SystemConfig).first()
    if not config:
        config = SystemConfig(id=generate_cuid())
        db.add(config)
        db.commit()
        db.refresh(config)
    return config

@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = datetime.utcnow() - timedelta(days=7)

    total_patients = db.query(Patient).count()
    active_crisis = db.query(CrisisReport).filter(CrisisReport.status != "SELESAI").count()
    total_users = db.query(User).count()
    unfinished_counseling = db.query(InterventionSession).filter(InterventionSession.status != "SELESAI").count()
    new_placements = db.query(CrisisReport).filter(
        CrisisReport.safeHouseId != None,
        CrisisReport.createdAt >= week_ago
    ).count()

    safehouses = db.query(SafeHouse).all()
    total_occupied = sum(s.occupied for s in safehouses)
    total_capacity = sum(s.capacity for s in safehouses)

    # daily active users (unique userId in AuditLog today)
    from sqlalchemy import func, distinct
    daily_active = db.query(func.count(distinct(AuditLog.userId))).filter(
        AuditLog.createdAt >= today
    ).scalar()

    recent_logs = db.query(AuditLog).order_by(AuditLog.createdAt.desc()).limit(5).all()

    return {
        "totalPatients": total_patients,
        "activeCrisis": active_crisis,
        "totalUsers": total_users,
        "dailyUserActivities": daily_active,
        "unfinishedCounseling": unfinished_counseling,
        "newPlacements": new_placements,
        "safehouseOccupancy": {
            "occupied": total_occupied,
            "capacity": total_capacity,
            "percentage": (total_occupied / total_capacity * 100) if total_capacity > 0 else 0,
        },
        "recentActivities": [
            {
                "id": log.id,
                "action": log.action,
                "resource": log.resource,
                "userName": log.user.name if log.user else "System",
                "createdAt": log.createdAt,
            }
            for log in recent_logs
        ]
    }

@router.get("/config")
def get_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    config = get_or_create_config(db)
    return config

@router.patch("/config")
def update_config(
    body: UpdateConfigRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("SUPER_ADMIN"))
):
    config = get_or_create_config(db)
    for k, v in body.dict(exclude_unset=True).items():
        setattr(config, k, v)
    db.commit()
    db.refresh(config)
    create_audit_log(db, current_user.id, "UPDATE_CONFIG", "SYSTEM_SETTINGS", "{}", request.client.host)
    return config

@router.get("/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("SUPER_ADMIN"))
):
    logs = db.query(AuditLog).order_by(AuditLog.createdAt.desc()).limit(100).all()
    return [
        {
            "id": log.id, "action": log.action, "resource": log.resource,
            "details": log.details, "ipAddress": log.ipAddress, "createdAt": log.createdAt,
            "userId": log.userId,
            "user": {"id": log.user.id, "name": log.user.name, "email": log.user.email} if log.user else None,
        }
        for log in logs
    ]
