# Instruksi Migrasi: NestJS → FastAPI

## Proyek: lentera-puan-backend

> **Tujuan:** Bangun ulang backend identik secara fungsional menggunakan FastAPI + SQLAlchemy (MySQL) + Alembic. Semua endpoint, validasi, logika bisnis, dan response shape harus **identik** dengan NestJS agar frontend tidak perlu diubah.

---

## 0. Prasyarat

```bash
# Pastikan venv sudah aktif
source venv/bin/activate   # atau: venv\Scripts\activate (Windows)

# Install semua dependencies
pip install fastapi uvicorn[standard] sqlalchemy pymysql cryptography \
  alembic python-jose[cryptography] passlib[bcrypt] python-multipart \
  pydantic[email] python-dotenv aiofiles
```

---

## 1. Struktur Direktori Target

Buat struktur folder berikut di root project:

```
lentera-puan-fastapi/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── dependencies.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── patient.py
│   │   ├── crisis.py
│   │   ├── safehouse.py
│   │   ├── intervention.py
│   │   ├── checkup.py
│   │   └── system.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── patient.py
│   │   ├── crisis.py
│   │   ├── safehouse.py
│   │   ├── intervention.py
│   │   ├── checkup.py
│   │   └── system.py
│   └── routers/
│       ├── __init__.py
│       ├── auth.py
│       ├── users.py
│       ├── patients.py
│       ├── crisis.py
│       ├── safehouses.py
│       ├── interventions.py
│       ├── checkups.py
│       └── system.py
├── uploads/
│   └── evidence/
├── alembic/
├── alembic.ini
├── .env
└── requirements.txt
```

Buat semua direktori dan file `__init__.py`:

```bash
mkdir -p app/models app/schemas app/routers uploads/evidence
touch app/__init__.py app/models/__init__.py app/schemas/__init__.py app/routers/__init__.py
```

---

## 2. File `.env`

```env
DATABASE_URL=mysql+pymysql://USER:PASSWORD@HOST:3306/DBNAME
JWT_SECRET=super-secret-key-change-me
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
PORT=3001
```

---

## 3. `app/database.py` — Koneksi Database

```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

## 4. Models SQLAlchemy

### `app/models/user.py`

```python
from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid

def generate_cuid():
    return str(uuid.uuid4()).replace("-", "")[:25]

class User(Base):
    __tablename__ = "User"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=True)
    email = Column(String(255), unique=True, nullable=True)
    password = Column(String(255), nullable=True)
    role = Column(String(50), default="DP3A")
    nip = Column(String(100), unique=True, nullable=True)
    unit = Column(String(255), nullable=True)
    emailVerified = Column(DateTime, nullable=True)
    image = Column(String(255), nullable=True)
    createdAt = Column(DateTime, server_default=func.now())
    updatedAt = Column(DateTime, onupdate=func.now(), server_default=func.now())

    reports = relationship("CrisisReport", back_populates="reporter", foreign_keys="CrisisReport.reporterId")
    interventions = relationship("InterventionSession", back_populates="counselor")
    audit_logs = relationship("AuditLog", back_populates="user")


class AuditLog(Base):
    __tablename__ = "AuditLog"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    userId = Column(String(25), ForeignKey("User.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(255))
    resource = Column(String(255), nullable=True)
    details = Column(Text, nullable=True)
    ipAddress = Column(String(100), nullable=True)
    createdAt = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="audit_logs")
```

### `app/models/patient.py`

```python
from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class Patient(Base):
    __tablename__ = "Patient"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=False)
    nik = Column(String(50), unique=True, nullable=False)
    category = Column(String(50), nullable=False)
    lastCheckup = Column(DateTime, nullable=True)
    nutritionStatus = Column(String(50), default="NORMAL")
    createdAt = Column(DateTime, server_default=func.now())
    updatedAt = Column(DateTime, onupdate=func.now(), server_default=func.now())

    checkups = relationship("MedicalCheckup", back_populates="patient", cascade="all, delete")
    crisis_reports = relationship("CrisisReport", back_populates="patient")
    interventions = relationship("InterventionSession", back_populates="patient", cascade="all, delete")
```

### `app/models/checkup.py`

```python
from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class MedicalCheckup(Base):
    __tablename__ = "MedicalCheckup"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id", ondelete="CASCADE"), nullable=False)
    date = Column(DateTime, server_default=func.now())
    notes = Column(Text, nullable=True)
    status = Column(String(50), nullable=False)

    patient = relationship("Patient", back_populates="checkups")
```

### `app/models/safehouse.py`

```python
from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.user import generate_cuid

class SafeHouse(Base):
    __tablename__ = "SafeHouse"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=False)
    capacity = Column(Integer, nullable=False)
    occupied = Column(Integer, default=0)
    status = Column(String(50), default="TERSEDIA")
    safetyLevel = Column(String(50), default="MEDIUM")
    location = Column(String(500), nullable=True)

    residents = relationship("CrisisReport", back_populates="safe_house")
```

### `app/models/crisis.py`

```python
from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class CrisisReport(Base):
    __tablename__ = "CrisisReport"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id"), nullable=True)
    reporterId = Column(String(25), ForeignKey("User.id"), nullable=False)
    safeHouseId = Column(String(25), ForeignKey("SafeHouse.id"), nullable=True)
    date = Column(DateTime, server_default=func.now())
    victimInitials = Column(String(100), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), default="BARU")
    priority = Column(String(50), default="MEDIUM")
    description = Column(Text, nullable=True)
    createdAt = Column(DateTime, server_default=func.now())
    updatedAt = Column(DateTime, onupdate=func.now(), server_default=func.now())

    patient = relationship("Patient", back_populates="crisis_reports")
    reporter = relationship("User", back_populates="reports", foreign_keys=[reporterId])
    safe_house = relationship("SafeHouse", back_populates="residents")
    evidences = relationship("Evidence", back_populates="report", cascade="all, delete")
    logs = relationship("InvestigationLog", back_populates="report", cascade="all, delete")
    interventions = relationship("InterventionSession", back_populates="report")


class Evidence(Base):
    __tablename__ = "Evidence"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(500), nullable=False)
    type = Column(String(100), nullable=False)

    report = relationship("CrisisReport", back_populates="evidences")


class InvestigationLog(Base):
    __tablename__ = "InvestigationLog"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(255), nullable=False)
    notes = Column(Text, nullable=True)
    createdAt = Column(DateTime, server_default=func.now())

    report = relationship("CrisisReport", back_populates="logs")
```

### `app/models/intervention.py`

```python
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class InterventionSession(Base):
    __tablename__ = "InterventionSession"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id", ondelete="CASCADE"), nullable=False)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="SET NULL"), nullable=True)
    counselorId = Column(String(25), ForeignKey("User.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    time = Column(String(10), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), default="MENDATANG")

    patient = relationship("Patient", back_populates="interventions")
    report = relationship("CrisisReport", back_populates="interventions")
    counselor = relationship("User", back_populates="interventions")
```

### `app/models/system.py`

```python
from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class SystemConfig(Base):
    __tablename__ = "SystemConfig"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    agencyName = Column(String(255), default="Dinas Pemberdayaan Perempuan & Perlindungan Anak")
    region = Column(String(255), default="Provinsi DKI Jakarta - Sektor Selatan")
    maintenanceMode = Column(Boolean, default=False)
    updatedAt = Column(DateTime, onupdate=func.now(), server_default=func.now())
```

---

## 5. `app/dependencies.py` — Auth & Shared Dependencies

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
import os

SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-key-change-me")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

bearer_scheme = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

def require_roles(*roles: str):
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker

def create_audit_log(db: Session, user_id: str, action: str, resource: str, details: str, ip: str = None):
    from app.models.user import AuditLog
    from app.models.user import generate_cuid
    log = AuditLog(
        id=generate_cuid(),
        userId=user_id,
        action=action,
        resource=resource,
        details=details,
        ipAddress=ip
    )
    db.add(log)
    db.commit()
```

---

## 6. Schemas Pydantic

### `app/schemas/auth.py`

```python
from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserInToken(BaseModel):
    id: str
    name: Optional[str]
    email: Optional[str]
    role: str

    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    access_token: str
    user: UserInToken
```

### `app/schemas/user.py`

```python
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    DP3A = "DP3A"
    KESRE = "KESRE"
    KONSELOR = "KONSELOR"

class CreateUserRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole
    nip: Optional[str] = None
    unit: Optional[str] = None

class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None
    nip: Optional[str] = None
    unit: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    name: Optional[str]
    email: Optional[str]
    role: str
    nip: Optional[str]
    unit: Optional[str]

    class Config:
        from_attributes = True

class UserDetailResponse(UserResponse):
    createdAt: Optional[datetime]
```

### `app/schemas/patient.py`

```python
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class PatientCategory(str, Enum):
    IBU_HAMIL = "IBU_HAMIL"
    BALITA = "BALITA"
    UMUM = "UMUM"

class CreatePatientRequest(BaseModel):
    name: str
    nik: str
    category: PatientCategory
    nutritionStatus: Optional[str] = None

class UpdatePatientRequest(BaseModel):
    name: Optional[str] = None
    nik: Optional[str] = None
    category: Optional[PatientCategory] = None
    nutritionStatus: Optional[str] = None

class PatientResponse(BaseModel):
    id: str
    name: str
    nik: str
    category: str
    lastCheckup: Optional[datetime]
    nutritionStatus: Optional[str]
    createdAt: datetime
    updatedAt: datetime

    class Config:
        from_attributes = True
```

### `app/schemas/crisis.py`

```python
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CreateCrisisRequest(BaseModel):
    patientId: Optional[str] = None
    reporterId: str
    safeHouseId: Optional[str] = None
    date: Optional[str] = None
    victimInitials: str
    type: str
    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None

class UpdateCrisisRequest(BaseModel):
    patientId: Optional[str] = None
    reporterId: Optional[str] = None
    safeHouseId: Optional[str] = None
    date: Optional[str] = None
    victimInitials: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None

class CreateInvestigationLogRequest(BaseModel):
    action: str
    notes: Optional[str] = None
```

### `app/schemas/safehouse.py`

```python
from pydantic import BaseModel
from typing import Optional

class CreateSafeHouseRequest(BaseModel):
    name: str
    capacity: int
    occupied: Optional[int] = None
    safetyLevel: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None

class UpdateSafeHouseRequest(BaseModel):
    name: Optional[str] = None
    capacity: Optional[int] = None
    occupied: Optional[int] = None
    safetyLevel: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
```

### `app/schemas/intervention.py`

```python
from pydantic import BaseModel
from typing import Optional

class CreateInterventionRequest(BaseModel):
    patientId: str
    reportId: Optional[str] = None
    counselorId: str
    date: str       # ISO date string
    time: str
    type: str
    status: Optional[str] = None

class UpdateInterventionRequest(BaseModel):
    patientId: Optional[str] = None
    reportId: Optional[str] = None
    counselorId: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
```

### `app/schemas/checkup.py`

```python
from pydantic import BaseModel
from typing import Optional

class CreateCheckupRequest(BaseModel):
    patientId: str
    date: Optional[str] = None     # ISO date string
    status: str
    notes: Optional[str] = None

class UpdateCheckupRequest(BaseModel):
    date: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
```

### `app/schemas/system.py`

```python
from pydantic import BaseModel
from typing import Optional

class UpdateConfigRequest(BaseModel):
    agencyName: Optional[str] = None
    region: Optional[str] = None
    maintenanceMode: Optional[bool] = None
```

---

## 7. Routers

### `app/routers/auth.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from jose import jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, UserInToken
from app.dependencies import get_current_user
import os

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-key-change-me")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", 1440))

@router.post("/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not user.password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not pwd_context.verify(body.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "exp": datetime.utcnow() + timedelta(minutes=EXPIRE_MINUTES)
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {
        "access_token": token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
        }
    }

@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "userId": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
    }
```

### `app/routers/users.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from passlib.context import CryptContext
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    users = db.query(User).all()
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
```

### `app/routers/patients.py`

```python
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
```

### `app/routers/checkups.py`

```python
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
```

### `app/routers/safehouses.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.safehouse import SafeHouse
from app.models.user import User, generate_cuid
from app.schemas.safehouse import CreateSafeHouseRequest, UpdateSafeHouseRequest
from app.dependencies import get_current_user

router = APIRouter(prefix="/safehouses", tags=["safehouses"])

@router.post("", status_code=201)
def create_safehouse(
    body: CreateSafeHouseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = SafeHouse(id=generate_cuid(), **body.dict(exclude_unset=True))
    db.add(sh)
    db.commit()
    db.refresh(sh)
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
    return sh

@router.delete("/{safehouse_id}")
def delete_safehouse(
    safehouse_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sh = db.query(SafeHouse).filter(SafeHouse.id == safehouse_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="SafeHouse not found")
    db.delete(sh)
    db.commit()
    return {"success": True}
```

### `app/routers/crisis.py`

```python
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
    reporter = db.query(User).filter(User.id == body.reporterId).first()
    if not reporter:
        raise HTTPException(status_code=404, detail="Reporter not found")

    if body.patientId:
        patient = db.query(Patient).filter(Patient.id == body.patientId).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

    if body.safeHouseId:
        sh = db.query(SafeHouse).filter(SafeHouse.id == body.safeHouseId).first()
        if not sh:
            raise HTTPException(status_code=404, detail="SafeHouse not found")
        if sh.occupied >= sh.capacity:
            raise HTTPException(status_code=400, detail="SafeHouse is full")

    report = CrisisReport(
        id=generate_cuid(),
        patientId=body.patientId,
        reporterId=body.reporterId,
        safeHouseId=body.safeHouseId,
        victimInitials=body.victimInitials,
        type=body.type,
        status=body.status or "BARU",
        priority=body.priority or "MEDIUM",
        description=body.description,
        date=datetime.fromisoformat(body.date) if body.date else datetime.utcnow(),
    )
    db.add(report)
    db.flush()  # get report.id before commit

    if body.safeHouseId:
        sh = db.query(SafeHouse).filter(SafeHouse.id == body.safeHouseId).first()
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
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(CrisisReport)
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

    with open(filepath, "wb") as f:
        f.write(await file.read())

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
```

### `app/routers/interventions.py`

```python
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
```

### `app/routers/system.py`

```python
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
```

---

## 8. `app/main.py` — Entry Point

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv

load_dotenv()

# Import all models so SQLAlchemy registers them
from app.models.user import User, AuditLog
from app.models.patient import Patient
from app.models.checkup import MedicalCheckup
from app.models.safehouse import SafeHouse
from app.models.crisis import CrisisReport, Evidence, InvestigationLog
from app.models.intervention import InterventionSession
from app.models.system import SystemConfig
from app.database import engine, Base

# Create all tables
Base.metadata.create_all(bind=engine)

from app.routers import auth, users, patients, checkups, safehouses, crisis, interventions, system as system_router

app = FastAPI(
    title="LENTERA PUAN API",
    description="Backend API Specification for LENTERA PUAN (FastAPI + SQLAlchemy)",
    version="1.0",
)

# CORS — match NestJS config (allow all origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving: /uploads/evidence/...
os.makedirs("uploads/evidence", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include all routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(patients.router)
app.include_router(checkups.router)
app.include_router(safehouses.router)
app.include_router(crisis.router)
app.include_router(interventions.router)
app.include_router(system_router.router)

@app.get("/")
def root():
    return {"message": "LENTERA PUAN API is running"}
```

---

## 9. Alembic (Opsional — jika ingin manajemen migrasi)

```bash
alembic init alembic
```

Edit `alembic/env.py`, tambahkan di bagian atas setelah import:

```python
from app.database import Base
from app.models.user import User, AuditLog
from app.models.patient import Patient
from app.models.checkup import MedicalCheckup
from app.models.safehouse import SafeHouse
from app.models.crisis import CrisisReport, Evidence, InvestigationLog
from app.models.intervention import InterventionSession
from app.models.system import SystemConfig

target_metadata = Base.metadata
```

Lalu di `alembic.ini`, set:

```ini
sqlalchemy.url = mysql+pymysql://USER:PASSWORD@HOST:3306/DBNAME
```

Buat dan jalankan migrasi:

```bash
alembic revision --autogenerate -m "initial"
alembic upgrade head
```

> **Catatan:** Jika database MySQL sudah ada dengan tabel dari Prisma, **skip Alembic** — tabel sudah terbentuk. Cukup jalankan aplikasi langsung.

---

## 10. Jalankan Aplikasi

```bash
uvicorn app.main:app --host 0.0.0.0 --port 3001 --reload
```

Swagger docs tersedia di: `http://localhost:3001/docs`

---

## 11. Peta Endpoint Lengkap (Referensi)

| Method | Path                           | Auth | Role            |
| ------ | ------------------------------ | ---- | --------------- |
| POST   | `/auth/login`                  | ❌   | —               |
| GET    | `/auth/me`                     | ✅   | any             |
| POST   | `/users`                       | ✅   | SUPER_ADMIN     |
| GET    | `/users`                       | ✅   | any             |
| GET    | `/users/:id`                   | ✅   | any             |
| PATCH  | `/users/:id`                   | ✅   | SUPER_ADMIN     |
| DELETE | `/users/:id`                   | ✅   | SUPER_ADMIN     |
| POST   | `/patients`                    | ✅   | any             |
| GET    | `/patients`                    | ✅   | any             |
| GET    | `/patients/:id`                | ✅   | any             |
| PATCH  | `/patients/:id`                | ✅   | any             |
| DELETE | `/patients/:id`                | ✅   | any             |
| POST   | `/checkups`                    | ✅   | any             |
| GET    | `/checkups/patient/:patientId` | ✅   | any             |
| GET    | `/checkups/:id`                | ✅   | any             |
| PATCH  | `/checkups/:id`                | ✅   | any             |
| DELETE | `/checkups/:id`                | ✅   | any             |
| POST   | `/safehouses`                  | ✅   | any             |
| GET    | `/safehouses`                  | ✅   | any             |
| GET    | `/safehouses/:id`              | ✅   | any             |
| PATCH  | `/safehouses/:id`              | ✅   | any             |
| DELETE | `/safehouses/:id`              | ✅   | any             |
| POST   | `/crisis`                      | ✅   | any             |
| GET    | `/crisis`                      | ✅   | any             |
| GET    | `/crisis/:id`                  | ✅   | any             |
| PATCH  | `/crisis/:id`                  | ✅   | any             |
| DELETE | `/crisis/:id`                  | ✅   | any             |
| POST   | `/crisis/:id/logs`             | ✅   | any             |
| POST   | `/crisis/:id/evidence`         | ✅   | any (multipart) |
| POST   | `/interventions`               | ✅   | any             |
| GET    | `/interventions`               | ✅   | any             |
| GET    | `/interventions/:id`           | ✅   | any             |
| PATCH  | `/interventions/:id`           | ✅   | any             |
| DELETE | `/interventions/:id`           | ✅   | any             |
| GET    | `/system/stats`                | ✅   | any             |
| GET    | `/system/config`               | ✅   | any             |
| PATCH  | `/system/config`               | ✅   | SUPER_ADMIN     |
| GET    | `/system/audit-logs`           | ✅   | SUPER_ADMIN     |

---

## 12. HTTP Status Code Mapping

| NestJS Exception        | FastAPI HTTP Status |
| ----------------------- | ------------------- |
| `NotFoundException`     | 404                 |
| `ConflictException`     | 409                 |
| `UnauthorizedException` | 401                 |
| `BadRequestException`   | 400                 |
| `ForbiddenException`    | 403                 |

FastAPI secara default mengembalikan 422 untuk validasi Pydantic — ini identik dengan behavior NestJS `ValidationPipe`.

---

## 13. Checklist Verifikasi Frontend

Setelah server berjalan, pastikan:

- [ ] Response `POST /auth/login` memiliki field `access_token` dan `user` (bukan `token`)
- [ ] Response `GET /auth/me` memiliki field `userId`, `email`, `role`
- [ ] Response `GET /patients` menyertakan array `crisisReports` di setiap pasien
- [ ] Response `GET /crisis` menyertakan objek `reporter` dan `patient`
- [ ] Response `GET /crisis/:id` menyertakan array `evidences` dan `logs`
- [ ] Response `GET /safehouses` menyertakan `_count.residents`
- [ ] Response `GET /safehouses/:id` menyertakan array `residents` lengkap
- [ ] Response `GET /interventions` menyertakan objek `patient`, `report`, `counselor`
- [ ] Response `GET /system/stats` memiliki semua key (`totalPatients`, `activeCrisis`, `safehouseOccupancy`, `recentActivities`, dll)
- [ ] File upload evidence dapat diakses di `/uploads/evidence/<filename>`
- [ ] JWT token yang dibuat NestJS **tidak kompatibel** — user harus login ulang setelah migrasi
