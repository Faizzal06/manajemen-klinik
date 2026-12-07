import secrets
import time

from config import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    SESSION_COOKIE_DAYS,
)
from database import AccountRepository, ClinicRepository, get_connection
from exceptions import (
    AccountNotFoundError,
    AuthenticationError,
    UnauthorizedActionError,
)
from models import Account, Patient, PatientAccount

from .security import (
    hash_password,
    hash_session_token,
    validate_password,
    validate_username,
    verify_password,
)


class AuthService:
    """Layanan autentikasi, registrasi, dan pengelolaan akun pengguna."""

    def __init__(
        self,
        account_repo: AccountRepository,
        clinic_repo: ClinicRepository,
    ):
        self._account_repo = account_repo
        self._clinic_repo = clinic_repo

    def ensure_default_admin(self) -> bool:
        """Membuat akun admin default jika belum ada satu pun admin aktif."""
        if self._account_repo.count_admins() > 0:
            return False

        # Hindari error duplikat bila username admin default sudah terpakai
        # (misalnya akun admin tersebut sedang nonaktif).
        if self._account_repo.get_by_username(DEFAULT_ADMIN_USERNAME) is not None:
            return False

        self._account_repo.create_admin(
            DEFAULT_ADMIN_USERNAME,
            hash_password(DEFAULT_ADMIN_PASSWORD),
        )
        return True

    def login(self, username: str, password: str) -> Account:
        """Memverifikasi kredensial dan mengembalikan akun yang login."""
        username = username.strip() if isinstance(username, str) else ""
        if not username or not isinstance(password, str) or not password:
            raise AuthenticationError("Username atau password salah.")

        account = self._account_repo.get_by_username(username)
        if account is None:
            raise AuthenticationError("Username atau password salah.")

        stored_hash = self._account_repo.get_password_hash(account.id)
        if not verify_password(password, stored_hash):
            raise AuthenticationError("Username atau password salah.")

        if not account.is_active:
            raise AuthenticationError(
                "Akun tidak aktif. Silakan hubungi admin."
            )

        return account

    # --- Sesi login tersimpan (cookie) ---
    def create_session_token(self, account_id: int) -> str:
        """Membuat token sesi login yang aman untuk disimpan di cookie."""
        self._account_repo.get_by_id(account_id)
        self._account_repo.delete_expired_login_sessions()

        token = secrets.token_urlsafe(32)
        expires_at = int(time.time()) + SESSION_COOKIE_DAYS * 24 * 60 * 60
        self._account_repo.create_login_session(
            account_id, hash_session_token(token), expires_at
        )
        return token

    def get_account_by_session_token(self, token: str) -> Account | None:
        """Mengembalikan akun aktif pemilik token, atau None jika tidak valid."""
        if not isinstance(token, str) or not token:
            return None

        account_id = self._account_repo.get_account_id_by_session(
            hash_session_token(token)
        )
        if account_id is None:
            return None
        try:
            account = self._account_repo.get_by_id(account_id)
        except AccountNotFoundError:
            return None
        return account if account.is_active else None

    def delete_session_token(self, token: str) -> None:
        """Mencabut token sesi login (dipakai saat logout)."""
        if isinstance(token, str) and token:
            self._account_repo.delete_login_session(
                hash_session_token(token)
            )

    def register_patient(
        self,
        username: str,
        password: str,
        nama: str,
        alamat: str,
        no_telepon: str,
        tanggal_lahir: str,
        jenis_kelamin: str,
    ) -> PatientAccount:
        """Mendaftarkan pasien baru beserta akun login dalam satu transaksi.

        ``no_rm`` dibuat otomatis. Jika pembuatan akun gagal, data pasien
        ikut dibatalkan sehingga tidak ada pasien tanpa akun.
        """
        username = username.strip() if isinstance(username, str) else ""
        validate_username(username)
        validate_password(password)

        nama = (nama or "").strip()
        if not nama:
            raise ValueError("Nama pasien tidak boleh kosong.")

        password_hash = hash_password(password)

        conn = (
            get_connection(self._clinic_repo.db_path)
            if self._clinic_repo.db_path
            else get_connection()
        )
        try:
            patient = Patient(
                patient_id=None,
                no_rm=self._clinic_repo.next_no_rm(conn=conn),
                nama=nama,
                alamat=(alamat or "").strip(),
                no_telepon=(no_telepon or "").strip(),
                tanggal_lahir=tanggal_lahir,
                jenis_kelamin=jenis_kelamin,
            )
            patient_id = self._clinic_repo.add_patient(patient, conn=conn)
            account_id = self._account_repo.create_patient_account(
                patient_id, username, password_hash, conn=conn
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        return PatientAccount(
            account_id=account_id,
            username=username,
            nama=patient.nama,
            patient_id=patient_id,
        )

    def create_doctor_account(
        self, doctor_id: int, username: str, password: str
    ) -> int:
        """Membuat akun login dokter setelah validasi data akun.

        Raise DoctorNotFoundError jika data dokter tidak ada, serta
        UsernameAlreadyExistsError / InvalidAccountDataError jika data akun
        tidak valid atau sudah dipakai.
        """
        self._clinic_repo.get_doctor_by_id(doctor_id)

        username = username.strip() if isinstance(username, str) else ""
        validate_username(username)
        validate_password(password)

        password_hash = hash_password(password)
        return self._account_repo.create_doctor_account(
            doctor_id, username, password_hash
        )

    def change_password(
        self, account_id: int, old_password: str, new_password: str
    ) -> None:
        """Mengganti password sendiri setelah memverifikasi password lama."""
        self._account_repo.get_by_id(account_id)
        stored_hash = self._account_repo.get_password_hash(account_id)

        if not verify_password(old_password, stored_hash):
            raise AuthenticationError("Password lama tidak sesuai.")

        validate_password(new_password)
        self._account_repo.update_password(
            account_id, hash_password(new_password)
        )
        # Sesi tersimpan lama tidak boleh tetap berlaku setelah password ganti.
        self._account_repo.delete_account_login_sessions(account_id)

    def reset_password(self, account_id: int, new_password: str) -> None:
        """Reset password oleh admin tanpa meminta password lama."""
        self._account_repo.get_by_id(account_id)
        validate_password(new_password)
        self._account_repo.update_password(
            account_id, hash_password(new_password)
        )
        self._account_repo.delete_account_login_sessions(account_id)

    def set_account_active(
        self,
        account_id: int,
        is_active: bool,
        actor_id: int | None = None,
    ) -> None:
        """Aktifkan/nonaktifkan akun.

        ``actor_id`` adalah akun yang melakukan aksi. Bila diisi, admin tidak
        diizinkan menonaktifkan akunnya sendiri. Selain itu, akun admin aktif
        terakhir juga tidak boleh dinonaktifkan.
        """
        account = self._account_repo.get_by_id(account_id)
        is_active = bool(is_active)

        if not is_active:
            if actor_id is not None and actor_id == account_id:
                raise UnauthorizedActionError(
                    "Anda tidak dapat menonaktifkan akun sendiri."
                )
            if (
                account.get_role() == "admin"
                and self._account_repo.count_admins() <= 1
            ):
                raise UnauthorizedActionError(
                    "Akun admin aktif terakhir tidak boleh dinonaktifkan."
                )

        self._account_repo.set_active(account_id, is_active)

    def get_account(self, account_id: int) -> Account:
        """Mengambil akun berdasarkan ID."""
        return self._account_repo.get_by_id(account_id)

    def list_accounts(self) -> list[Account]:
        """Mengambil seluruh akun untuk halaman Manajemen Akun."""
        return self._account_repo.list_accounts()
