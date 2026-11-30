import os
import sys
import tempfile
import types
import unittest

try:
    import streamlit  # noqa: F401
except ModuleNotFoundError:
    # auth/__init__.py mengimpor session.py yang membutuhkan Streamlit.
    # Stub minimal ini menjaga unit test tetap dapat berjalan tanpa dependency UI.
    sys.modules["streamlit"] = types.ModuleType("streamlit")

from auth.security import (
    hash_password,
    validate_password,
    validate_username,
    verify_password,
)
from auth.service import AuthService
from config import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    MIN_PASSWORD_LENGTH,
)
from database import AccountRepository, ClinicRepository, get_connection, init_db
from exceptions import (
    AccountNotFoundError,
    AuthenticationError,
    InvalidAccountDataError,
    UnauthorizedActionError,
    UsernameAlreadyExistsError,
)
from models import AdminAccount, PatientAccount


class TestSecurity(unittest.TestCase):
    """Pengujian hash password dan validasi data akun (Anggota 1)."""

    def test_hash_password_dan_verifikasi(self):
        stored_hash = hash_password("rahasia123")

        self.assertNotEqual(stored_hash, "rahasia123")
        self.assertTrue(stored_hash.startswith("pbkdf2_sha256$"))
        self.assertEqual(len(stored_hash.split("$")), 4)
        self.assertTrue(verify_password("rahasia123", stored_hash))
        self.assertFalse(verify_password("rahasia456", stored_hash))

    def test_hash_memakai_salt_acak(self):
        hash_pertama = hash_password("rahasia123")
        hash_kedua = hash_password("rahasia123")

        self.assertNotEqual(hash_pertama, hash_kedua)
        self.assertTrue(verify_password("rahasia123", hash_pertama))
        self.assertTrue(verify_password("rahasia123", hash_kedua))

    def test_verify_password_hash_rusak(self):
        for stored_hash in (
            "",
            "bukan-hash",
            "pbkdf2_sha256$260000$saltsalah$hashsalah",
            "sha256$260000$00$00",
            "pbkdf2_sha256$0$00$00",
            None,
        ):
            with self.subTest(stored_hash=stored_hash):
                self.assertFalse(verify_password("rahasia123", stored_hash))

    def test_verify_password_bukan_teks(self):
        self.assertFalse(verify_password(None, hash_password("rahasia123")))

    def test_validate_username(self):
        for username in ("budi", "budi.santoso", "budi_santoso", "user123"):
            with self.subTest(username=username):
                validate_username(username)

    def test_validate_username_tidak_valid(self):
        for username in ("", "ab", "a" * 31, "budi santoso", "budi@mail", None):
            with self.subTest(username=username):
                with self.assertRaises(InvalidAccountDataError):
                    validate_username(username)

    def test_validate_password(self):
        validate_password("a" * MIN_PASSWORD_LENGTH)

    def test_validate_password_terlalu_pendek(self):
        for password in ("", "a" * (MIN_PASSWORD_LENGTH - 1), None):
            with self.subTest(password=password):
                with self.assertRaises(InvalidAccountDataError):
                    validate_password(password)


class TestAuthService(unittest.TestCase):
    """Pengujian autentikasi, seed admin, dan pengelolaan akun (Anggota 1)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)
        self.repo = ClinicRepository(self.db_path)
        self.account_repo = AccountRepository(self.db_path)
        self.auth_service = AuthService(self.account_repo, self.repo)

    def _hitung(self, tabel: str) -> int:
        conn = get_connection(self.db_path)
        try:
            return conn.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0]
        finally:
            conn.close()

    def _daftar_pasien(
        self,
        username: str = "budi.santoso",
        password: str = "rahasia123",
        nama: str = "Budi Santoso",
    ) -> PatientAccount:
        return self.auth_service.register_patient(
            username=username,
            password=password,
            nama=nama,
            alamat="Jl. Melati No. 2",
            no_telepon="081234567890",
            tanggal_lahir="2000-01-01",
            jenis_kelamin="Laki-laki",
        )

    def test_seed_admin_default_hanya_sekali(self):
        self.assertTrue(self.auth_service.ensure_default_admin())
        self.assertFalse(self.auth_service.ensure_default_admin())

        akun = self.account_repo.get_by_username(DEFAULT_ADMIN_USERNAME)
        self.assertIsInstance(akun, AdminAccount)
        self.assertEqual(akun.username, DEFAULT_ADMIN_USERNAME)
        self.assertEqual(akun.nama, DEFAULT_ADMIN_USERNAME)
        self.assertTrue(akun.is_active)
        self.assertEqual(self._hitung("users"), 1)

    def test_login_berhasil(self):
        self.auth_service.ensure_default_admin()

        akun = self.auth_service.login(
            DEFAULT_ADMIN_USERNAME.upper(), DEFAULT_ADMIN_PASSWORD
        )

        self.assertIsInstance(akun, AdminAccount)
        self.assertEqual(akun.username, DEFAULT_ADMIN_USERNAME)

    def test_login_password_salah(self):
        self.auth_service.ensure_default_admin()

        with self.assertRaises(AuthenticationError):
            self.auth_service.login(DEFAULT_ADMIN_USERNAME, "password-salah")

    def test_login_username_tidak_terdaftar(self):
        with self.assertRaises(AuthenticationError):
            self.auth_service.login("tidak.ada", "rahasia123")

    def test_login_input_kosong(self):
        for username, password in (("", "rahasia123"), ("admin", ""), (None, None)):
            with self.subTest(username=username, password=password):
                with self.assertRaises(AuthenticationError):
                    self.auth_service.login(username, password)

    def test_login_akun_nonaktif(self):
        akun = self._daftar_pasien()
        self.auth_service.set_account_active(akun.id, False)

        with self.assertRaises(AuthenticationError):
            self.auth_service.login("budi.santoso", "rahasia123")

    def test_registrasi_pasien_membuat_no_rm_berurutan(self):
        pertama = self._daftar_pasien()
        kedua = self._daftar_pasien(
            username="ani.lestari", nama="Ani Lestari"
        )

        self.assertIsInstance(pertama, PatientAccount)
        self.assertGreater(pertama.patient_id, 0)
        self.assertEqual(
            self.repo.get_patient_by_id(pertama.patient_id).no_rm, "RM-0001"
        )
        self.assertEqual(
            self.repo.get_patient_by_id(kedua.patient_id).no_rm, "RM-0002"
        )
        self.assertEqual(self._hitung("users"), 2)

    def test_password_tersimpan_sebagai_hash(self):
        akun = self._daftar_pasien()
        stored_hash = self.account_repo.get_password_hash(akun.id)

        self.assertNotEqual(stored_hash, "rahasia123")
        self.assertTrue(verify_password("rahasia123", stored_hash))

    def test_username_duplikat_ditolak(self):
        self._daftar_pasien()

        with self.assertRaises(UsernameAlreadyExistsError):
            self._daftar_pasien(username="BUDI.SANTOSO", nama="Budi Lain")

        # Transaksi registrasi kedua harus di-rollback seluruhnya.
        self.assertEqual(self._hitung("patients"), 1)
        self.assertEqual(self._hitung("users"), 1)

    def test_change_password(self):
        akun = self._daftar_pasien()

        self.auth_service.change_password(
            akun.id, "rahasia123", "rahasia456"
        )

        self.assertEqual(
            self.auth_service.login("budi.santoso", "rahasia456").id,
            akun.id,
        )
        with self.assertRaises(AuthenticationError):
            self.auth_service.login("budi.santoso", "rahasia123")

    def test_change_password_lama_salah(self):
        akun = self._daftar_pasien()

        with self.assertRaises(AuthenticationError):
            self.auth_service.change_password(
                akun.id, "password-salah", "rahasia456"
            )

        # Password lama tetap berlaku.
        self.assertEqual(
            self.auth_service.login("budi.santoso", "rahasia123").id,
            akun.id,
        )

    def test_change_password_baru_terlalu_pendek(self):
        akun = self._daftar_pasien()

        with self.assertRaises(InvalidAccountDataError):
            self.auth_service.change_password(akun.id, "rahasia123", "pendek")

    def test_reset_password(self):
        akun = self._daftar_pasien()

        self.auth_service.reset_password(akun.id, "passwordbaru")

        self.assertEqual(
            self.auth_service.login("budi.santoso", "passwordbaru").id,
            akun.id,
        )

    def test_reset_password_akun_tidak_ditemukan(self):
        with self.assertRaises(AccountNotFoundError):
            self.auth_service.reset_password(9999, "passwordbaru")

    def test_admin_terakhir_tidak_boleh_dinonaktifkan(self):
        self.auth_service.ensure_default_admin()
        admin = self.account_repo.get_by_username(DEFAULT_ADMIN_USERNAME)

        with self.assertRaises(UnauthorizedActionError):
            self.auth_service.set_account_active(admin.id, False)

        self.assertTrue(self.account_repo.get_by_id(admin.id).is_active)
        self.assertEqual(self.account_repo.count_admins(), 1)

    def test_admin_tidak_boleh_menonaktifkan_akun_sendiri(self):
        self.auth_service.ensure_default_admin()
        admin = self.account_repo.get_by_username(DEFAULT_ADMIN_USERNAME)

        with self.assertRaises(UnauthorizedActionError):
            self.auth_service.set_account_active(
                admin.id, False, actor_id=admin.id
            )

        self.assertTrue(self.account_repo.get_by_id(admin.id).is_active)

    def test_admin_dapat_menonaktifkan_admin_lain(self):
        self.auth_service.ensure_default_admin()
        admin_utama = self.account_repo.get_by_username(DEFAULT_ADMIN_USERNAME)
        admin_kedua_id = self.account_repo.create_admin(
            "admin.kedua", hash_password("rahasia123")
        )

        self.auth_service.set_account_active(
            admin_kedua_id, False, actor_id=admin_utama.id
        )

        self.assertFalse(
            self.account_repo.get_by_id(admin_kedua_id).is_active
        )
        self.assertEqual(self.account_repo.count_admins(), 1)

    def test_akun_dapat_dinonaktifkan_dan_diaktifkan_kembali(self):
        akun = self._daftar_pasien()

        self.auth_service.set_account_active(akun.id, False)
        self.assertFalse(self.account_repo.get_by_id(akun.id).is_active)

        self.auth_service.set_account_active(akun.id, True)
        self.assertTrue(self.auth_service.login("budi.santoso", "rahasia123"))

    def test_get_account_dan_akun_tidak_ditemukan(self):
        akun = self._daftar_pasien()

        self.assertEqual(
            self.auth_service.get_account(akun.id).username, akun.username
        )

        with self.assertRaises(AccountNotFoundError):
            self.auth_service.get_account(9999)

    def test_list_accounts_dan_count_admins(self):
        self.auth_service.ensure_default_admin()
        self._daftar_pasien()

        daftar = self.auth_service.list_accounts()

        self.assertEqual(len(daftar), 2)
        self.assertEqual(
            [akun.get_role() for akun in daftar],
            ["admin", "pasien"],
        )
        self.assertEqual(self.account_repo.count_admins(), 1)

    def test_get_by_username_mengambil_nama_pasien(self):
        self._daftar_pasien()

        akun = self.account_repo.get_by_username("BUDI.SANTOSO")

        self.assertIsInstance(akun, PatientAccount)
        self.assertEqual(akun.nama, "Budi Santoso")

    def test_create_admin_username_duplikat(self):
        self.account_repo.create_admin("admin", hash_password("admin123"))

        with self.assertRaises(UsernameAlreadyExistsError):
            self.account_repo.create_admin("ADMIN", hash_password("admin123"))


if __name__ == "__main__":
    unittest.main()
