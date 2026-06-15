# LENTERA PUAN Backend API

Backend API untuk sistem manajemen **LENTERA PUAN**, sebuah platform yang dirancang untuk mengelola laporan krisis, data kesehatan pasien (Ibu Hamil & Balita), rumah aman, dan sesi intervensi bagi korban kekerasan.

## Tech Stack & Libraries

Backend ini dibangun menggunakan **FastAPI** dengan arsitektur yang modular dan performa tinggi.

- **Framework:** [FastAPI](https://fastapi.tiangolo.com/) - Web framework modern dan cepat.
- **ORM:** [SQLAlchemy 2.0](https://www.sqlalchemy.org/) - SQL Toolkit dan Object Relational Mapper.
- **Database:** MySQL - Relational database untuk penyimpanan data persisten.
- **Validation:** [Pydantic v2](https://docs.pydantic.dev/) - Validasi data dan pengaturan schema menggunakan tipe data Python.
- **Authentication:** [python-jose](https://python-jose.readthedocs.io/) (JWT) & [Passlib](https://passlib.readthedocs.io/) (Bcrypt) - Untuk keamanan token dan hashing password.
- **Migrations:** [Alembic](https://alembic.sqlalchemy.org/) - Manajemen migrasi database.
- **Utility:**
  - `python-dotenv`: Manajemen variabel lingkungan.
  - `python-multipart`: Untuk menangani upload file bukti (evidence).
  - `aiofiles`: Penanganan file asinkron.

## Skema Database (Models)

Sistem menggunakan model data berikut yang saling berelasi:

- **User & AuditLog:** Manajemen pengguna (Super Admin, DP3A, Konselor, Kesre) dan pencatatan aktivitas sistem.
- **Patient:** Data dasar pasien termasuk kategori (Ibu Hamil/Balita) dan status gizi.
- **MedicalCheckup:** Riwayat pemeriksaan kesehatan berkala bagi pasien.
- **SafeHouse:** Pengelolaan lokasi penampungan aman, kapasitas, dan status okupansi.
- **CrisisReport:** Inti dari sistem laporan kekerasan, mencakup data korban, status investigasi, dan prioritas.
- **Evidence:** File pendukung atau bukti terkait laporan krisis tertentu.
- **InvestigationLog:** Catatan kronologis penanganan laporan krisis.
- **InterventionSession:** Jadwal pendampingan psikologis atau medis.
- **SystemConfig:** Pengaturan global aplikasi (Mode pemeliharaan, Nama instansi).

## Validasi Data (Schemas)

Validasi dilakukan secara ketat di setiap layer input/output menggunakan **Pydantic Schemas**:

- **Strict Typing:** Penggunaan Enum untuk Role User, Kategori Pasien, dan Status Laporan.
- **Serialization:** Mengontrol output JSON agar sesuai dengan kebutuhan frontend.
- **Error Handling:** FastAPI secara otomatis mengembalikan HTTP 422 jika data input tidak valid sesuai schema.

## Daftar Endpoint API

### 1. Autentikasi

| Method | Endpoint      | Deskripsi                                 |
| ------ | ------------- | ----------------------------------------- |
| POST   | `/auth/login` | Login user dan dapatkan JWT token         |
| GET    | `/auth/me`    | Dapatkan informasi user yang sedang login |

### 2. Manajemen User

| Method | Endpoint      | Deskripsi                     |
| ------ | ------------- | ----------------------------- |
| GET    | `/users`      | List semua user               |
| POST   | `/users`      | Tambah user baru (Admin Only) |
| GET    | `/users/{id}` | Detail user tertentu          |
| PATCH  | `/users/{id}` | Update data user              |
| DELETE | `/users/{id}` | Hapus user                    |

### 3. Manajemen Pasien & Checkup

| Method | Endpoint                  | Deskripsi                           |
| ------ | ------------------------- | ----------------------------------- |
| GET    | `/patients`               | List pasien dengan filter pencarian |
| POST   | `/patients`               | Registrasi pasien baru              |
| GET    | `/patients/{id}`          | Detail pasien & riwayat checkup     |
| POST   | `/checkups`               | Tambah catatan pemeriksaan baru     |
| GET    | `/checkups/patient/{pid}` | List riwayat pemeriksaan per pasien |

### 4. Laporan Krisis & Investigasi

| Method | Endpoint                | Deskripsi                                      |
| ------ | ----------------------- | ---------------------------------------------- |
| GET    | `/crisis`               | List laporan krisis (filter: status, priority) |
| POST   | `/crisis`               | Buat laporan krisis baru                       |
| GET    | `/crisis/{id}`          | Detail laporan, log, dan bukti                 |
| POST   | `/crisis/{id}/logs`     | Tambah catatan investigasi                     |
| POST   | `/crisis/{id}/evidence` | Upload file bukti (Multipart Form)             |

### 5. Rumah Aman (Safe House)

| Method | Endpoint           | Deskripsi                         |
| ------ | ------------------ | --------------------------------- |
| GET    | `/safehouses`      | List semua rumah aman             |
| POST   | `/safehouses`      | Tambah rumah aman baru            |
| GET    | `/safehouses/{id}` | Detail rumah aman & list penghuni |

### 6. Intervensi & Konseling

| Method | Endpoint              | Deskripsi                              |
| ------ | --------------------- | -------------------------------------- |
| GET    | `/interventions`      | Jadwal sesi intervensi                 |
| POST   | `/interventions`      | Buat jadwal sesi baru                  |
| PATCH  | `/interventions/{id}` | Update status sesi (Selesai/Mendatang) |

### 7. Sistem & Dashboard

| Method | Endpoint             | Deskripsi                            |
| ------ | -------------------- | ------------------------------------ |
| GET    | `/system/stats`      | Data statistik untuk dashboard utama |
| GET    | `/system/audit-logs` | Log aktivitas user (Admin Only)      |
| GET    | `/system/config`     | Konfigurasi sistem saat ini          |

## Struktur Direktori

```text
app/
├── main.py           # Inisialisasi FastAPI & Router
├── database.py       # Engine SQLAlchemy & Get_DB Session
├── dependencies.py   # Auth Middleware & Role Checker
├── seed.py           # Script untuk inisialisasi data awal
├── models/           # Layer Database (SQLAlchemy Classes)
├── schemas/          # Layer Validasi (Pydantic Models)
└── routers/          # Layer Controller (Endpoint Logic)
```
