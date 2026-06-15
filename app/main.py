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
