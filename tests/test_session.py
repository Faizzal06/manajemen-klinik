import os
import tempfile
import unittest

from auth.service import AuthService
from auth.security import hash_session_token
from database import AccountRepository, ClinicRepository, get_connection, init_db


class TestSessionToken(unittest.TestCase):
    """Pengujian token sesi login tersimpan (cookie)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)
        self.account_repo = AccountRepository(self.db_path)
        self.auth_service = AuthService(
            self.account_repo, ClinicRepository(self.db_path)
        )
        self.account_id = self.account_repo.create_admin(
            "admin.uji", "hash-palsu"
        )

    def test_token_dapat_dipulihkan(self):
        token = self.auth_service.create_session_token(self.account_id)

        akun = self.auth_service.get_account_by_session_token(token)

        self.assertIsNotNone(akun)
        self.assertEqual(akun.id, self.account_id)

    def test_token_disimpan_sebagai_hash(self):
        token = self.auth_service.create_session_token(self.account_id)

        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT token_hash FROM auth_sessions"
            ).fetchone()
        finally:
            conn.close()

        self.assertNotEqual(row["token_hash"], token)
        self.assertEqual(row["token_hash"], hash_session_token(token))

    def test_token_tidak_valid_ditolak(self):
        self.assertIsNone(
            self.auth_service.get_account_by_session_token("token-palsu")
        )

    def test_token_kedaluwarsa_ditolak(self):
        token = self.auth_service.create_session_token(self.account_id)
        conn = get_connection(self.db_path)
        try:
            conn.execute("UPDATE auth_sessions SET expires_at = 0")
            conn.commit()
        finally:
            conn.close()

        self.assertIsNone(
            self.auth_service.get_account_by_session_token(token)
        )

    def test_logout_mencabut_token(self):
        token = self.auth_service.create_session_token(self.account_id)

        self.auth_service.delete_session_token(token)

        self.assertIsNone(
            self.auth_service.get_account_by_session_token(token)
        )

    def test_akun_nonaktif_tidak_dipulihkan(self):
        token = self.auth_service.create_session_token(self.account_id)
        self.account_repo.set_active(self.account_id, False)

        self.assertIsNone(
            self.auth_service.get_account_by_session_token(token)
        )

    def test_reset_password_mencabut_sesi_lama(self):
        token = self.auth_service.create_session_token(self.account_id)

        self.auth_service.reset_password(self.account_id, "password-baru")

        self.assertIsNone(
            self.auth_service.get_account_by_session_token(token)
        )


if __name__ == "__main__":
    unittest.main()
