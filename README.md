# Sistem Manajemen Klinik

Aplikasi web manajemen klinik berbasis **Python**, **Streamlit**, dan
**SQLite** dengan pendekatan **Pemrograman Berorientasi Objek (PBO)**.
Aplikasi mendukung tiga role, yaitu **Admin/Petugas**, **Dokter**, dan
**Pasien**, dengan autentikasi serta otorisasi berbasis role.

Proyek ini disusun mengikuti rencana pengerjaan Tugas Besar PBO sampai
**Pertemuan 14**: implementasi class, custom exception, autentikasi, CRUD,
integrasi antarmuka, portal pasien/dokter, manajemen akun, pengujian, dan
dokumentasi.

---

## 1. Fitur Utama

| Fitur | Keterangan |
|---|---|
| Login & logout | Autentikasi dengan username dan password; password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak. |
| Sesi login tersimpan | Login tetap aktif setelah refresh atau browser ditutup (cookie 30 hari) sampai pengguna logout. Token disimpan sebagai hash di database. |
| Registrasi pasien mandiri | Pasien membuat akun sendiri; nomor rekam medis (`RM-0001`, `RM-0002`, ...) dibuat otomatis dan terhubung ke akun. |
| Dashboard per role | Ringkasan klinik untuk admin, jadwal hari ini untuk dokter, serta ringkasan dan pintasan booking untuk pasien. |
| Manajemen pasien | Admin dapat menambah, melihat, mencari, mengubah, dan menghapus data pasien. |
| Manajemen dokter | Admin mengelola data dokter, spesialisasi, jadwal praktik (dropdown hari dan jam), dan membuat akun login dokter. |
| Pendaftaran pasien | Tanggal lahir dipilih melalui dropdown tanggal/bulan/tahun sehingga seluruh tahun dapat dipilih. |
| Janji pemeriksaan | Admin melihat/membuat/membatalkan seluruh janji; pasien membuat dan membatalkan janji miliknya; dokter melihat dan membatalkan janji miliknya. |
| Pemeriksaan | Dokter atau admin mencatat diagnosis dan tindakan; status janji berubah menjadi `Selesai`. |
| Riwayat kunjungan | Admin melihat seluruh riwayat; dokter melihat riwayat pasien yang ditanganinya; pasien melihat riwayatnya sendiri. |
| Manajemen akun | Admin melihat daftar akun, reset password, serta mengaktifkan/menonaktifkan akun. |
| Akun saya | Semua role dapat melihat profil singkat dan mengganti password sendiri. |
| Pencegahan bentrok | Slot waktu yang sudah terisi tidak ditampilkan; sistem tetap memvalidasi bentrok saat janji disimpan. |
| Slot mengikuti jadwal dokter | Pilihan slot waktu pada pembuatan janji hanya muncul pada hari dan jam praktik dokter yang dipilih. |
| Database online | Otomatis memakai Turso (libSQL) bila `TURSO_DATABASE_URL` dan `TURSO_AUTH_TOKEN` tersedia, sehingga data tetap ada saat deploy di Streamlit Cloud. Tanpa konfigurasi tersebut, aplikasi memakai SQLite lokal. |
| Performa database | Inisialisasi tabel hanya sekali per proses, statistik dashboard digabung dalam satu query, daftar janji dibatasi rentang tanggal, dan tabel `appointments` diberi indeks agar tetap ringan di Turso. |
| Sidebar mobile | Di layar kecil sidebar otomatis tertutup dan tombol **Menu** melayang di kiri atas untuk membukanya kembali. |

### Hak akses per role

| Kemampuan | Admin/Petugas | Dokter | Pasien |
|---|---|---|---|
| Login dan logout | Ya | Ya | Ya |
| Registrasi akun mandiri | - | - | Ya |
| Melihat dashboard | Ya | Ya | Ya |
| Mengelola data pasien | Ya | - | - |
| Mengelola data dokter | Ya | - | - |
| Membuat akun dokter | Ya | - | - |
| Melihat seluruh janji | Ya | - | - |
| Melihat janji milik sendiri | - | Ya | Ya |
| Membuat janji untuk pasien lain | Ya | - | - |
| Membuat janji untuk diri sendiri | - | - | Ya |
| Membatalkan janji | Semua janji | Janji sendiri | Janji sendiri |
| Mengisi hasil pemeriksaan | Ya | Janji sendiri | - |
| Melihat seluruh riwayat | Ya | - | - |
| Melihat riwayat pasien yang ditangani | - | Ya | - |
| Melihat riwayat sendiri | - | - | Ya |
| Mengelola akun pengguna | Ya | - | - |
| Mengganti password sendiri | Ya | Ya | Ya |

### Menu sidebar per role

| Admin/Petugas | Dokter | Pasien |
|---|---|---|
| Dashboard | Dashboard | Dashboard |
| Manajemen Pasien | Janji Saya | Akun Saya |
| Manajemen Dokter | Pemeriksaan | |
| Janji & Pemeriksaan | Riwayat Pasien | |
| Riwayat Kunjungan | Akun Saya | |
| Manajemen Akun | | |
| Akun Saya | | |

---

## 2. Teknologi

- **Python 3.10+** (menggunakan type hint modern seperti `int | None`).
- **Streamlit** untuk antarmuka web dan pengelolaan sesi login melalui
  `st.session_state`.
- **SQLite** untuk basis data lokal saat pengembangan.
- **Turso (libSQL)** untuk basis data online saat aplikasi di-deploy, dengan
  fallback otomatis ke SQLite lokal bila kredensial tidak tersedia.
- **`unittest`** untuk pengujian unit dan integrasi antarmuka.
- **`hashlib` + `secrets`** untuk PBKDF2-HMAC-SHA256 dengan salt acak.
- **`requirements.txt`** berisi `streamlit` dan `libsql`.

---

## 3. Struktur Proyek

```text
manajemen-klinik/
├── main.py                  # Entry point Streamlit, navigasi, dan router halaman
├── config.py                # Konfigurasi aplikasi, auth, dan slot janji
├── .streamlit/
│   ├── config.toml          # Tema Streamlit (warna, font, background)
│   └── secrets.toml.example # Contoh kredensial Turso
├── auth/
│   ├── security.py          # Hash password, verifikasi, validasi akun
│   ├── service.py           # Login, registrasi, reset/ganti password, seed admin
│   ├── cookies.py           # Baca/tulis token sesi pada cookie browser
│   └── session.py           # Sesi login Streamlit + pemulihan dari cookie
├── models/
│   ├── person.py            # Person (abstract)
│   ├── patient.py           # Patient(Person)
│   ├── doctor.py            # Doctor(Person)
│   ├── appointment.py       # Appointment
│   └── account.py           # Account (abstract) + Admin/Doctor/PatientAccount
├── database/
│   ├── connection.py        # Koneksi SQLite lokal atau Turso (libSQL)
│   ├── schema.py            # Pembuatan tabel
│   ├── operations.py        # ClinicRepository (pasien, dokter, janji)
│   └── accounts.py          # AccountRepository (tabel users + sesi)
├── exceptions/
│   └── clinic_exceptions.py # Custom exception
├── ui/
│   ├── login.py             # Halaman masuk dan daftar pasien
│   ├── dashboard.py         # Dashboard admin
│   ├── patients.py          # Manajemen pasien
│   ├── doctors.py           # Manajemen dokter + akun dokter
│   ├── appointments.py      # Janji & pemeriksaan (admin)
│   ├── history.py           # Riwayat kunjungan (admin)
│   ├── patient_portal.py    # Dashboard, booking, janji, riwayat pasien
│   ├── doctor_portal.py     # Dashboard, janji, pemeriksaan, riwayat dokter
│   ├── account.py           # Akun Saya (semua role)
│   ├── accounts_admin.py    # Manajemen akun (admin)
│   ├── forms.py             # Widget form reusable (tanggal lahir)
│   ├── jadwal.py            # Helper jadwal praktik dokter dan slot janji
│   └── theme.py             # Tema CSS dan komponen HTML reusable
├── tests/
│   ├── test_person.py
│   ├── test_patient.py
│   ├── test_doctor.py
│   ├── test_appointment.py
│   ├── test_account.py
│   ├── test_auth.py
│   ├── test_repository.py
│   ├── test_jadwal.py
│   ├── test_session.py
│   ├── test_connection.py  # Koneksi SQLite/Turso, Row, error constraint
│   └── test_ui.py           # Smoke test integrasi Streamlit (AppTest)
├── docs/
│   ├── Brief.md             # Brief proposal tugas besar
│   └── UML.md               # Class, ER, exception, dan activity diagram
├── data/
│   └── clinic.db            # Dibuat otomatis untuk mode SQLite lokal
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 4. Menjalankan Aplikasi

### 4.1 Prasyarat

- Python 3.10 atau lebih baru.
- `pip` tersedia.

### 4.2 Instalasi

```bash
pip install -r requirements.txt
```

Disarankan memakai virtual environment:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 4.3 Menjalankan

```bash
streamlit run main.py
```

Saat pertama kali dijalankan, aplikasi otomatis:

1. Membuat tabel `patients`, `doctors`, `appointments`, `users`, dan
   `auth_sessions` (di Turso bila kredensial tersedia, atau di
   `data/clinic.db` untuk mode lokal).
2. Membuat akun admin default:

```text
Username: admin
Password: admin123
```

> **Penting:** password default tersebut hanya untuk demonstrasi. Segera
> ganti melalui menu **Akun Saya** setelah login pertama.

### 4.4 Akses dari perangkat lain di jaringan lokal

```bash
streamlit run main.py --server.address 0.0.0.0
```

Lalu buka `http://<IP-komputer-server>:8501` dari ponsel atau komputer
lain yang berada di jaringan Wi-Fi yang sama. Streamlit bukan aplikasi
Android native; aplikasi diakses melalui browser.

### 4.5 Database online Turso untuk Streamlit Cloud

Streamlit Cloud tidak menyimpan file SQLite secara permanen. Agar data
pasien, dokter, dan janji tetap ada setelah aplikasi restart, gunakan
database Turso (libSQL).

1. Buat database dan token melalui Turso CLI:

```bash
turso db create manajemen-klinik
turso db show manajemen-klinik --url
turso db tokens create manajemen-klinik
```

2. Tambahkan secrets pada Streamlit Cloud
   (**App settings → Secrets**):

```toml
TURSO_DATABASE_URL = "libsql://nama-database-organisasi.turso.io"
TURSO_AUTH_TOKEN = "token-dari-turso"
```

3. Deploy aplikasi dengan entry point `main.py`. Tabel dan akun admin
   default dibuat otomatis pada koneksi pertama.

Untuk pengembangan lokal dengan Turso, salin
`.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`
lalu isi nilainya, atau set variabel lingkungan dengan nama yang sama:

```powershell
$env:TURSO_DATABASE_URL = "libsql://..."
$env:TURSO_AUTH_TOKEN = "..."
```

Tanpa kredensial Turso, aplikasi otomatis memakai `data/clinic.db`.
File `.streamlit/secrets.toml` sudah masuk `.gitignore` sehingga token
tidak ikut ter-commit. Indikator backend aktif tampil di bagian bawah
sidebar (**Database Turso online** atau **Database SQLite lokal**).

> Turso membutuhkan paket `libsql`. Streamlit Cloud (Linux) memiliki
> wheel untuk Python 3.10–3.14. Di Windows, wheel Python 3.14 belum
> tersedia, sehingga `requirements.txt` melewati paket ini pada
> kombinasi tersebut dan aplikasi otomatis memakai SQLite lokal.
> Untuk terhubung langsung ke Turso dari Windows, gunakan Python 3.12
> atau 3.13.

### 4.6 Optimasi performa dan tampilan mobile

Setiap query ke Turso adalah perjalanan jaringan, sehingga aplikasi
dioptimalkan agar tidak mengirim query berulang pada setiap interaksi:

- Pembuatan tabel dan akun admin default dijalankan sekali per proses
  dengan `st.cache_resource`, bukan pada setiap rerun Streamlit.
- Statistik dashboard diambil dalam satu query; grafik dan daftar janji
  hanya memuat janji sejak hari ini, bukan seluruh riwayat.
- Tabel `appointments` memiliki indeks `(doctor_id, tanggal)`,
  `(patient_id, tanggal)`, dan `(tanggal, status)` agar pencarian slot
  serta riwayat tidak memindai seluruh tabel.
- Halaman dokter memfilter status di SQL, dan riwayat pasien memakai
  data yang sudah dimuat sehingga tidak menambah query.
- Nomor rekam medis berikutnya dihitung dengan `MAX()` di database,
  bukan dengan memindahkan seluruh nomor ke aplikasi.

Di ponsel, sidebar dimulai dalam keadaan tertutup. Tombol **Menu**
berbentuk pil di kiri atas membuka sidebar, dan tombol panah di dalam
sidebar menutupnya kembali.

---

## 5. Menjalankan Pengujian

```bash
python -m unittest discover -s tests -v
```

Cakupan pengujian:

| File test | Fokus |
|---|---|
| `test_person.py` | Encapsulation `Person`, validasi nama/telepon, sifat abstract class. |
| `test_patient.py` | Inheritance `Patient`, validasi `no_rm`, jenis kelamin, umur, CRUD, registrasi akun. |
| `test_doctor.py` | Inheritance `Doctor`, validasi spesialisasi, jadwal praktik, akun dokter. |
| `test_appointment.py` | Pembuatan janji, bentrok jadwal, pembatalan, penyelesaian pemeriksaan, riwayat. |
| `test_account.py` | Inheritance dan polymorphism akun, menu, serta hak akses. |
| `test_auth.py` | Hash password, login, akun nonaktif, registrasi, ganti/reset password, proteksi admin. |
| `test_repository.py` | CRUD pasien/dokter/janji, pencarian, `no_rm` unik, slot terisi, statistik. |
| `test_jadwal.py` | Slot janji mengikuti hari/jam praktik dokter dan jam operasional klinik. |
| `test_session.py` | Token sesi cookie: hash tersimpan, kedaluwarsa, logout, akun nonaktif. |
| `test_connection.py` | Pemilihan backend SQLite/Turso, akses baris per nama kolom, dan error constraint. |
| `test_ui.py` | Integrasi halaman login, navigasi admin, registrasi pasien, dan login pasien. |

Pengujian memakai database sementara sehingga tidak mengganggu
`data/clinic.db`.

---

## 6. Rancangan Basis Data

| Tabel | Kolom penting |
|---|---|
| `patients` | `id`, `no_rm` (unik), `nama`, `alamat`, `no_telepon`, `tanggal_lahir`, `jenis_kelamin` |
| `doctors` | `id`, `nama`, `alamat`, `no_telepon`, `spesialisasi`, `jadwal_praktik` |
| `appointments` | `id`, `patient_id`, `doctor_id`, `tanggal`, `waktu`, `keluhan`, `diagnosis`, `tindakan`, `status` |
| `users` | `id`, `username` (unik, NOCASE), `password_hash`, `role`, `patient_id`, `doctor_id`, `is_active`, `created_at` |
| `auth_sessions` | `token_hash` (primary key), `account_id`, `expires_at`, `created_at` |

Relasi utama:

- Satu pasien memiliki banyak janji; satu dokter menangani banyak janji.
- Satu akun pasien terhubung ke satu data pasien (`users.patient_id` unik).
- Satu akun dokter terhubung ke satu data dokter (`users.doctor_id` unik).
- Akun admin tidak memiliki `patient_id` maupun `doctor_id`.
- Foreign key akun memakai `ON DELETE CASCADE`, sehingga akun ikut terhapus
  saat data pasien/dokter dihapus.
- Status janji: `Terjadwal`, `Selesai`, atau `Dibatalkan`.

Diagram lengkap tersedia di [`docs/UML.md`](docs/UML.md).

---

## 7. Penerapan Konsep PBO

1. **Encapsulation** — atribut penting disimpan private (name mangling)
   dan diakses melalui `@property`/setter yang memvalidasi data.
2. **Inheritance** — `Patient` dan `Doctor` mewarisi `Person`;
   `AdminAccount`, `DoctorAccount`, dan `PatientAccount` mewarisi
   `Account` (abstract).
3. **Polymorphism** — `get_role()`, `get_info()`, `get_role_label()`,
   `get_menu_items()`, dan hak akses diimplementasikan berbeda tiap
   subclass. Navigasi aplikasi dibangun dari hasil polymorphism ini.
4. **Custom Exception** — `AppointmentConflictError`,
   `AppointmentNotFoundError`, `PatientNotFoundError`,
   `DoctorNotFoundError`, `DuplicateMedicalRecordError`,
   `AuthenticationError`, `UsernameAlreadyExistsError`,
   `AccountNotFoundError`, `InvalidAccountDataError`, dan
   `UnauthorizedActionError`, semuanya turunan `ClinicError`.

---

## 8. Alur Login dan Booking Pasien

1. Aplikasi pertama kali dijalankan: tabel dibuat dan akun admin default
   disiapkan.
2. Pasien membuka halaman login, memilih tab **Daftar Pasien**, lalu
   mengisi data diri, username, dan password.
3. Sistem membuat `no_rm` otomatis, menyimpan pasien dan akun dalam satu
   transaksi.
4. Pasien login dan masuk ke dashboard pasien.
5. Pada tab **Buat Janji Temu**, pasien memilih dokter, tanggal, slot
   waktu, dan mengisi keluhan. Jadwal praktik dokter ditampilkan; slot
   yang sudah terisi atau sudah lewat tidak ditampilkan.
6. Pasien dapat melihat janji pada tab **Janji Saya** dan membatalkan
   janji yang masih `Terjadwal` serta belum lewat.
7. Dokter login, melihat janji miliknya, lalu mengisi diagnosis dan
   tindakan. Status janji berubah menjadi `Selesai`.
8. Pasien melihat diagnosis, tindakan, dan riwayat kunjungan pada tab
   **Riwayat Saya**.

---

## 9. Keamanan dan Batasan

- Password tidak disimpan sebagai teks biasa; digunakan PBKDF2-HMAC-SHA256
  dengan salt acak dan perbandingan hash `hmac.compare_digest`.
- Pesan login gagal dibuat generik agar tidak membocorkan username yang
  terdaftar.
- Setiap halaman memeriksa menu sesuai role; aksi pemeriksaan juga
  memeriksa kepemilikan janji dokter.
- Pasien hanya dapat melihat dan membatalkan janji miliknya sendiri.
- Admin tidak dapat menonaktifkan akunnya sendiri atau akun admin aktif
  terakhir.
- Login memakai `st.session_state`; menutup browser/tab berarti logout
  (belum ada "remember me" berbasis cookie).
- Registrasi mandiri selalu membuat data pasien baru; klaim rekam medis
  lama yang dibuat admin belum termasuk ruang lingkup.
- Jadwal praktik dokter masih berupa teks bebas. Sistem mencegah bentrok
  pada dokter, tanggal, dan jam yang sama, tetapi belum membatasi slot
  berdasarkan hari praktik.
- Reset password dilakukan oleh admin; belum ada reset melalui email/OTP.
- Aplikasi ditujukan untuk tugas besar dan demonstrasi lokal, bukan untuk
  penggunaan produksi.

---

## 10. Catatan Pengembangan

- Database lokal `data/clinic.db`, folder `__pycache__`, file `.pyc`, dan
  virtual environment sudah masuk `.gitignore`.
- Untuk mengulang demonstrasi dari data kosong, hentikan aplikasi lalu
  hapus `data/clinic.db`; aplikasi akan membuat ulang database dan akun
  admin default saat dijalankan kembali.
- File `docs/Brief.md` berisi brief proposal, sedangkan `docs/UML.md`
  berisi diagram Mermaid yang dapat dirender di GitHub atau VS Code.
