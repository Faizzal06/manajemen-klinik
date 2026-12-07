import os
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from database import AccountRepository, ClinicRepository, get_connection, init_db
from database.connection import (
    IntegrityError,
    Row,
    _pecah_skrip,
    database_mode,
)
from models import Appointment, Doctor, Patient


class _FakeLibsql:
    """Meniru libsql yang mengembalikan baris berupa tuple (tanpa row_factory)."""

    def __init__(self):
        self.database = None

    def connect(self, database=None, auth_token=None):
        self.database = database
        self.auth_token = auth_token
        return sqlite3.connect(self.path)

    def set_path(self, path: str) -> None:
        self.path = path


class TestKoneksiDatabase(unittest.TestCase):
    """Pengujian lapisan koneksi SQLite lokal dan Turso/libSQL."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)

    def test_row_bisa_diakses_nama_dan_indeks(self):
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT 1 AS nomor, 'Andi' AS nama"
            ).fetchone()
        finally:
            conn.close()

        self.assertIsInstance(row, Row)
        self.assertEqual(row["nomor"], 1)
        self.assertEqual(row["nama"], "Andi")
        self.assertEqual(row[0], 1)
        self.assertEqual(row[1], "Andi")
        self.assertEqual(row.keys(), ["nomor", "nama"])

    def test_nama_kolom_tidak_ada_menghasilkan_index_error(self):
        row = Row(("isi",), ("kolom",))

        with self.assertRaises(IndexError):
            row["tidak_ada"]

    def test_koneksi_lokal_tetap_sqlite(self):
        conn = get_connection(self.db_path)
        try:
            self.assertFalse(conn.is_remote)
        finally:
            conn.close()

    def test_db_path_menimpa_konfigurasi_turso(self):
        fake = _FakeLibsql()
        fake.set_path(self.db_path)
        with (
            patch.dict(
                os.environ,
                {
                    "TURSO_DATABASE_URL": "libsql://contoh.turso.io",
                    "TURSO_AUTH_TOKEN": "token",
                },
            ),
            patch.dict(sys.modules, {"libsql": fake}),
        ):
            conn = get_connection(self.db_path)
            try:
                self.assertFalse(conn.is_remote)
            finally:
                conn.close()

    def test_konfigurasi_turso_memakai_backend_remote(self):
        fake = _FakeLibsql()
        fake.set_path(self.db_path)
        with (
            patch.dict(
                os.environ,
                {
                    "TURSO_DATABASE_URL": "libsql://contoh.turso.io",
                    "TURSO_AUTH_TOKEN": "token-rahasia",
                },
            ),
            patch.dict(sys.modules, {"libsql": fake}),
        ):
            self.assertEqual(database_mode(), "turso")
            conn = get_connection()
            try:
                self.assertTrue(conn.is_remote)
            finally:
                conn.close()

        self.assertEqual(fake.database, "libsql://contoh.turso.io")
        self.assertEqual(fake.auth_token, "token-rahasia")

    def test_baris_remote_tetap_bisa_diakses_nama_kolom(self):
        fake = _FakeLibsql()
        fake.set_path(self.db_path)
        with (
            patch.dict(
                os.environ,
                {
                    "TURSO_DATABASE_URL": "libsql://contoh.turso.io",
                    "TURSO_AUTH_TOKEN": "token",
                },
            ),
            patch.dict(sys.modules, {"libsql": fake}),
        ):
            conn = get_connection()
            try:
                conn.execute(
                    "INSERT INTO doctors "
                    "(nama, alamat, no_telepon, spesialisasi, jadwal_praktik) "
                    "VALUES (?, ?, ?, ?, ?)",
                    ("Andi", "", "", "Umum", "Senin, 08.00 - 12.00"),
                )
                conn.commit()
                doctor_id = conn.execute(
                    "SELECT id FROM doctors WHERE nama = ?", ("Andi",)
                ).fetchone()["id"]
                repo = ClinicRepository()
                dokter = repo.get_doctor_by_id(doctor_id)
            finally:
                conn.close()

        self.assertEqual(dokter.nama, "Andi")

    def test_alur_repository_pada_backend_remote(self):
        fake = _FakeLibsql()
        fake.set_path(self.db_path)
        with (
            patch.dict(
                os.environ,
                {
                    "TURSO_DATABASE_URL": "libsql://contoh.turso.io",
                    "TURSO_AUTH_TOKEN": "token",
                },
            ),
            patch.dict(sys.modules, {"libsql": fake}),
        ):
            repo = ClinicRepository()
            pasien = Patient(
                patient_id=None,
                no_rm="RM-0001",
                nama="Budi",
                alamat="",
                no_telepon="",
                tanggal_lahir="2000-01-01",
                jenis_kelamin="Laki-laki",
            )
            dokter = Doctor(
                doctor_id=None,
                nama="Andi",
                alamat="",
                no_telepon="",
                spesialisasi="Umum",
                jadwal_praktik="Senin, 08.00 - 12.00",
            )
            patient_id = repo.add_patient(pasien)
            doctor_id = repo.add_doctor(dokter)
            janji = Appointment(
                appointment_id=None,
                patient=pasien,
                doctor=dokter,
                tanggal="2030-01-07",
                waktu="08:00",
            )
            appointment_id = repo.create_appointment(janji)
            account_id = AccountRepository().create_admin(
                "admin.uji", "hash-palsu"
            )
            jumlah_janji = len(repo.get_all_appointments())

        self.assertGreater(patient_id, 0)
        self.assertGreater(doctor_id, 0)
        self.assertGreater(appointment_id, 0)
        self.assertGreater(account_id, 0)
        self.assertEqual(jumlah_janji, 1)

    def test_error_constraint_diseragamkan(self):
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "INSERT INTO doctors "
                "(nama, alamat, no_telepon, spesialisasi, jadwal_praktik) "
                "VALUES ('Andi', '', '', 'Umum', 'Senin, 08.00 - 12.00')"
            )
            conn.commit()
            with self.assertRaises(IntegrityError):
                conn.execute(
                    "INSERT INTO doctors "
                    "(id, nama, alamat, no_telepon, spesialisasi, "
                    "jadwal_praktik) VALUES (1, 'Budi', '', '', 'Anak', "
                    "'Selasa, 08.00 - 12.00')"
                )
        finally:
            conn.rollback()
            conn.close()

    def test_pecah_skrip_tidak_memecah_titik_koma_dalam_teks(self):
        skrip = "INSERT INTO x VALUES ('a;b'); SELECT 'c';"

        self.assertEqual(
            _pecah_skrip(skrip),
            ["INSERT INTO x VALUES ('a;b')", "SELECT 'c'"],
        )

    def test_akun_repository_memakai_koneksi_lokal(self):
        account_repo = AccountRepository(self.db_path)

        account_id = account_repo.create_admin("admin.uji", "hash-palsu")

        self.assertGreater(account_id, 0)


if __name__ == "__main__":
    unittest.main()
