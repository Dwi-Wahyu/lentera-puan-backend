from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from typing import Optional
from app.database import get_db
from app.models.user import User, generate_cuid
from app.schemas.user import CreateUserRequest, UpdateUserRequest
from app.dependencies import get_current_user, require_roles, create_audit_log

router = APIRouter(prefix="/users", tags=["users"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@router.post("", status_code=201)
def create_user(
    body: CreateUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("SUPER_ADMIN"))
):
    conditions = [User.email == body.email]
    if body.nip:
        conditions.append(User.nip == body.nip)
    from sqlalchemy import or_
    existing = db.query(User).filter(or_(*conditions)).first()
    if existing:
        raise HTTPException(status_code=409, detail="User with this email or NIP already exists")

    hashed = pwd_context.hash(body.password)
    user = User(
        id=generate_cuid(),
        name=body.name,
        email=body.email,
        password=hashed,
        role=body.role.value,
        nip=body.nip,
        unit=body.unit,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    create_audit_log(db, current_user.id, "CREATE_USER", "USER", f'{{"id":"{user.id}"}}', request.client.host)
    return {
        "id": user.id, "name": user.name, "email": user.email,
        "role": user.role, "nip": user.nip, "unit": user.unit,
        "createdAt": user.createdAt,
    }

@router.get("")
def list_users(
    search: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(User)
    if search:
        from sqlalchemy import or_
        q = q.filter(
            or_(
                User.name.contains(search),
                User.nip.contains(search),
                User.email.contains(search)
            )
        )
    if role:
        q = q.filter(User.role == role)
    users = q.all()
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role, "nip": u.nip, "unit": u.unit} for u in users]

@router.get("/{user_id}")
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role, "nip": user.nip, "unit": user.unit, "createdAt": user.createdAt}

@router.patch("/{user_id}")
def update_user(
    user_id: str,
    body: UpdateUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("SUPER_ADMIN"))
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    data = body.dict(exclude_unset=True)
    if "password" in data:
        data["password"] = pwd_context.hash(data["password"])
    if "role" in data:
        data["role"] = data["role"].value if hasattr(data["role"], "value") else data["role"]
    for k, v in data.items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    create_audit_log(db, current_user.id, "UPDATE_USER", "USER", f'{{"id":"{user_id}"}}', request.client.host)
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role, "nip": user.nip, "unit": user.unit}

@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("SUPER_ADMIN"))
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    create_audit_log(db, current_user.id, "DELETE_USER", "USER", f'{{"id":"{user_id}"}}', request.client.host)
    return {"success": True}
