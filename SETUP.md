# Setup & Running Guide

Ikuti langkah-langkah di bawah ini untuk menginstal, melakukan seeding, dan menjalankan aplikasi.

## 1. Persiapan Lingkungan

Pastikan Anda berada di direktori root project.

```bash
# Aktifkan virtual environment
source venv/bin/activate

# Install semua dependencies
pip install -r requirements.txt
```

## 2. Konfigurasi Database

Edit file `.env` dan pastikan `DATABASE_URL` mengarah ke database MySQL Anda.

```env
DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/DBNAME
JWT_SECRET=super-secret-key-change-me
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
PORT=3001
```

## 3. Menjalankan Seeder

Script seeder akan membuat data awal (users, patients, safehouses, dll) yang dibutuhkan aplikasi.

```bash
python -m app.seed
```

### Akun Bawaan (Default Credentials):
Semua password akun di bawah ini adalah: `password123`

| Role | Email | Nama |
|------|-------|------|
| SUPER_ADMIN | `admin@lp.go.id` | Super Admin |
| DP3A | `wahil@lp.go.id` | Jane Doe |
| KONSELOR | `ahmad@lp.go.id` | Dr. Ahmad |

## 4. Menjalankan Aplikasi

Jalankan server pengembangan dengan perintah berikut:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 3001 --reload
```

## 5. Akses Dokumentasi API

Setelah server berjalan, Anda dapat mengakses dokumentasi API interaktif (Swagger UI) di:
[http://localhost:3001/docs](http://localhost:3001/docs)

---

## Masalah Umum

### Error pada Bcrypt
Jika muncul error terkait versi `bcrypt` saat seeding, pastikan versi yang terinstall adalah `bcrypt==4.0.1`.

### Access Denied Database
Pastikan user database memiliki hak akses penuh ke database yang ditentukan di `.env`.
