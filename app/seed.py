from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models.user import User, AuditLog, generate_cuid
from app.models.patient import Patient
from app.models.checkup import MedicalCheckup
from app.models.safehouse import SafeHouse
from app.models.crisis import CrisisReport, Evidence, InvestigationLog
from app.models.intervention import InterventionSession
from app.models.system import SystemConfig
from passlib.context import CryptContext
from datetime import datetime

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def seed():
    db = SessionLocal()
    try:
        password_hashed = pwd_context.hash("password123")
        now = datetime.utcnow()

        # 1. Seed Users
        print("Seeding Users...")
        def get_or_create_user(email, name, role, nip, unit):
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    id=generate_cuid(),
                    email=email,
                    name=name,
                    password=password_hashed,
                    role=role,
                    nip=nip,
                    unit=unit,
                    createdAt=now,
                    updatedAt=now
                )
                db.add(user)
                db.flush()
            return user

        wahil = get_or_create_user("dp3a@lp.go.id", "Petugas DP3A", "DP3A", "198506122010012001", "Kantor Pusat")
        konselor = get_or_create_user("ahmad@lp.go.id", "Dr. Ahmad", "KONSELOR", "198506122010012003", "RSUD Kota")
        admin = get_or_create_user("admin@lp.go.id", "Super Admin", "SUPER_ADMIN", "197001012000011001", "IT Support & System")

        # 2. Seed Patients
        print("Seeding Patients...")
        def get_or_create_patient(nik, name, category, nutrition_status):
            patient = db.query(Patient).filter(Patient.nik == nik).first()
            if not patient:
                patient = Patient(
                    id=generate_cuid(),
                    name=name,
                    nik=nik,
                    category=category,
                    nutritionStatus=nutrition_status,
                    lastCheckup=now,
                    createdAt=now,
                    updatedAt=now
                )
                db.add(patient)
                db.flush()
            return patient

        patient1 = get_or_create_patient("3201010101010001", "Ani Suryani", "IBU_HAMIL", "NORMAL")
        patient2 = get_or_create_patient("3201010101010002", "Budi Kecil", "BALITA", "RISIKO_TINGGI")

        # 3. Seed Medical Checkups
        print("Seeding Medical Checkups...")
        checkup1 = MedicalCheckup(
            id=generate_cuid(),
            patientId=patient1.id,
            status="NORMAL",
            notes="Pemeriksaan rutin trimester 3",
            date=now
        )
        checkup2 = MedicalCheckup(
            id=generate_cuid(),
            patientId=patient2.id,
            status="PERLU_PERHATIAN",
            notes="Imunisasi dan cek berat badan",
            date=now
        )
        db.add_all([checkup1, checkup2])

        # 4. Seed Safe Houses
        print("Seeding Safe Houses...")
        sh1 = db.query(SafeHouse).filter(SafeHouse.name == "Rumah Aman Melati").first()
        if not sh1:
            sh1 = SafeHouse(
                id=generate_cuid(),
                name="Rumah Aman Melati",
                capacity=12,
                occupied=2,
                status="HAMPIR_PENUH",
                safetyLevel="TINGGI"
            )
            db.add(sh1)
            db.flush()
        
        sh2 = db.query(SafeHouse).filter(SafeHouse.name == "Shelter Mawar").first()
        if not sh2:
            sh2 = SafeHouse(
                id=generate_cuid(),
                name="Shelter Mawar",
                capacity=8,
                occupied=0,
                status="TERSEDIA",
                safetyLevel="SANGAT_TINGGI"
            )
            db.add(sh2)
            db.flush()

        # 5. Seed Crisis Reports
        print("Seeding Crisis Reports...")
        report1 = CrisisReport(
            id=generate_cuid(),
            victimInitials="AS",
            type="KDRT",
            status="BARU",
            priority="TINGGI",
            reporterId=wahil.id,
            patientId=patient1.id,
            safeHouseId=sh1.id,
            description="Laporan kekerasan dalam rumah tangga fisik. Korban saat ini tinggal di Rumah Aman Melati.",
            date=now,
            createdAt=now,
            updatedAt=now
        )
        report2 = CrisisReport(
            id=generate_cuid(),
            victimInitials="ML",
            type="KEKERASAN_SEKSUAL",
            status="INVESTIGASI",
            priority="SANGAT_TINGGI",
            reporterId=wahil.id,
            patientId=patient2.id,
            safeHouseId=sh1.id,
            description="Membutuhkan pendampingan hukum segera. Korban dievakuasi ke Rumah Aman Melati.",
            date=now,
            createdAt=now,
            updatedAt=now
        )
        report3 = CrisisReport(
            id=generate_cuid(),
            victimInitials="RH",
            type="ANCAMAN_KEAMANAN",
            status="BARU",
            priority="SANGAT_TINGGI",
            reporterId=wahil.id,
            description="Ancaman pembunuhan dari mantan pasangan.",
            date=now,
            createdAt=now,
            updatedAt=now
        )
        db.add_all([report1, report2, report3])
        db.flush()

        # 6. Seed Intervention Sessions
        print("Seeding Intervention Sessions...")
        int1 = InterventionSession(
            id=generate_cuid(),
            patientId=patient1.id,
            reportId=report1.id,
            counselorId=konselor.id,
            date=now,
            time="09:00 - 10:00",
            type="PSIKOLOGIS",
            status="SELESAI"
        )
        int2 = InterventionSession(
            id=generate_cuid(),
            patientId=patient2.id,
            reportId=report2.id,
            counselorId=admin.id,
            date=now,
            time="11:00 - 12:00",
            type="MEDIS",
            status="MENDATANG"
        )
        db.add_all([int1, int2])

        # 7. Seed System Config
        print("Seeding System Config...")
        config = db.query(SystemConfig).filter(SystemConfig.id == "default-config").first()
        if not config:
            config = SystemConfig(
                id="default-config",
                agencyName="Dinas Pemberdayaan Perempuan & Perlindungan Anak",
                region="Provinsi DKI Jakarta - Sektor Selatan",
                maintenanceMode=False,
                updatedAt=now
            )
            db.add(config)

        db.commit()
        print("Seeding completed successfully.")

    except Exception as e:
        db.rollback()
        print(f"Error seeding: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
