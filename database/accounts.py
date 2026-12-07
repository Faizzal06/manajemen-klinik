import time

from models import (
    Account,
    AdminAccount,
    DoctorAccount,
    PatientAccount,
)
from exceptions import (
    AccountNotFoundError,
    DoctorNotFoundError,
    InvalidAccountDataError,
    PatientNotFoundError,
    UsernameAlreadyExistsError,
)
from .connection import IntegrityError, get_connection

# Query dasar akun beserta nama tampilan dari data pasien/dokter.
_QUERY_AKUN = """
    SELECT
        u.id,
        u.username,
        u.role,
        u.patient_id,
        u.doctor_id,
        u.is_active,
        COALESCE(p.nama, d.nama) AS nama
    FROM users u
    LEFT JOIN patients p ON p.id = u.patient_id
    LEFT JOIN doctors d ON d.id = u.doctor_id
"""


class AccountRepository:
    """Mengelola operasi database untuk tabel users (akun pengguna)."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def _connect(self):
        return get_connection(self.db_path) if self.db_path else get_connection()

    # ==========================================
    # CREATE
    # ==========================================
    def create_admin(self, username: str, password_hash: str) -> int:
        """Membuat akun admin dan mengembalikan ID akun."""
        username = (username or "").strip()
        if not username:
            raise InvalidAccountDataError("Username admin tidak boleh kosong.")

        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO users (username, password_hash, role)
                VALUES (?, ?, 'admin')
                RETURNING id
                """,
                (username, password_hash),
            )
            account_id = int(cursor.fetchone()[0])
            conn.commit()
            return account_id
        except IntegrityError as exc:
            pesan = str(exc).lower()
            if "users.username" in pesan:
                raise UsernameAlreadyExistsError(
                    f"Username '{username}' sudah digunakan."
                ) from exc
            raise InvalidAccountDataError(
                "Data akun admin tidak valid."
            ) from exc
        finally:
            conn.close()

    def create_patient_account(
        self,
        patient_id: int,
        username: str,
        password_hash: str,
        conn=None,
    ) -> int:
        """Membuat akun login pasien yang terhubung ke patient_id.

        Parameter ``conn`` dipakai oleh AuthService agar data pasien dan akun
        dapat disimpan dalam satu transaksi.
        """
        koneksi = conn if conn is not None else self._connect()
        try:
            cursor = koneksi.execute(
                """
                INSERT INTO users (username, password_hash, role, patient_id)
                VALUES (?, ?, 'pasien', ?)
                RETURNING id
                """,
                (username, password_hash, patient_id),
            )
            account_id = int(cursor.fetchone()[0])
            if conn is None:
                koneksi.commit()
            return account_id
        except IntegrityError as exc:
            pesan = str(exc).lower()
            if "users.username" in pesan:
                raise UsernameAlreadyExistsError(
                    f"Username '{username}' sudah digunakan."
                ) from exc
            if "users.patient_id" in pesan:
                raise InvalidAccountDataError(
                    "Pasien ini sudah memiliki akun login."
                ) from exc
            if "foreign key" in pesan:
                raise PatientNotFoundError(
                    f"Pasien dengan ID {patient_id} tidak ditemukan."
                ) from exc
            raise
        finally:
            if conn is None:
                koneksi.close()

    def create_doctor_account(
        self, doctor_id: int, username: str, password_hash: str
    ) -> int:
        """Membuat akun login untuk dokter dan mengembalikan ID akun."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO users (username, password_hash, role, doctor_id)
                VALUES (?, ?, 'dokter', ?)
                RETURNING id
                """,
                (username, password_hash, doctor_id),
            )
            account_id = int(cursor.fetchone()[0])
            conn.commit()
            return account_id
        except IntegrityError as exc:
            pesan = str(exc).lower()
            if "users.username" in pesan:
                raise UsernameAlreadyExistsError(
                    f"Username '{username}' sudah digunakan."
                ) from exc
            if "users.doctor_id" in pesan:
                raise InvalidAccountDataError(
                    "Dokter ini sudah memiliki akun login."
                ) from exc
            if "foreign key" in pesan:
                raise DoctorNotFoundError(
                    f"Dokter dengan ID {doctor_id} tidak ditemukan."
                ) from exc
            raise
        finally:
            conn.close()

    # ==========================================
    # READ
    # ==========================================
    def get_by_username(self, username: str) -> Account | None:
        """Mengambil akun berdasarkan username (case-insensitive)."""
        if not isinstance(username, str) or not username.strip():
            return None

        conn = self._connect()
        try:
            row = conn.execute(
                _QUERY_AKUN + " WHERE u.username = ?",
                (username.strip(),),
            ).fetchone()
            return self._row_to_account(row) if row is not None else None
        finally:
            conn.close()

    def get_by_id(self, account_id: int) -> Account:
        """Mengambil akun berdasarkan ID; raise AccountNotFoundError jika tidak ada."""
        conn = self._connect()
        try:
            row = conn.execute(
                _QUERY_AKUN + " WHERE u.id = ?",
                (account_id,),
            ).fetchone()
            if row is None:
                raise AccountNotFoundError(
                    f"Akun dengan ID {account_id} tidak ditemukan."
                )
            return self._row_to_account(row)
        finally:
            conn.close()

    def list_accounts(self) -> list[Account]:
        """Mengambil semua akun untuk halaman Manajemen Akun."""
        conn = self._connect()
        try:
            rows = conn.execute(
                _QUERY_AKUN
                + " ORDER BY u.role, u.username COLLATE NOCASE"
            ).fetchall()
            return [self._row_to_account(row) for row in rows]
        finally:
            conn.close()

    def count_admins(self) -> int:
        """Hitung akun admin aktif untuk mencegah admin terakhir dinonaktifkan."""
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT COUNT(*) AS jumlah FROM users
                WHERE role = 'admin' AND is_active = 1
                """
            ).fetchone()
            return int(row["jumlah"])
        finally:
            conn.close()

    def get_password_hash(self, account_id: int) -> str:
        """Mengambil password_hash akun untuk keperluan verifikasi login."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (account_id,),
            ).fetchone()
            if row is None:
                raise AccountNotFoundError(
                    f"Akun dengan ID {account_id} tidak ditemukan."
                )
            return row["password_hash"]
        finally:
            conn.close()

    # ==========================================
    # UPDATE / DELETE
    # ==========================================
    def update_password(self, account_id: int, password_hash: str) -> None:
        """Menyimpan password_hash baru."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (password_hash, account_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AccountNotFoundError(
                    f"Akun dengan ID {account_id} tidak ditemukan."
                )
        finally:
            conn.close()

    def set_active(self, account_id: int, is_active: bool) -> None:
        """Mengaktifkan atau menonaktifkan akun."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "UPDATE users SET is_active = ? WHERE id = ?",
                (1 if is_active else 0, account_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AccountNotFoundError(
                    f"Akun dengan ID {account_id} tidak ditemukan."
                )
        finally:
            conn.close()

    # ==========================================
    # SESI LOGIN TERSIMPAN (COOKIE)
    # ==========================================
    def create_login_session(
        self, account_id: int, token_hash: str, expires_at: int
    ) -> None:
        """Menyimpan token sesi login (sudah di-hash) untuk cookie."""
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO auth_sessions (token_hash, account_id, expires_at)
                VALUES (?, ?, ?)
                """,
                (token_hash, account_id, int(expires_at)),
            )
            conn.commit()
        finally:
            conn.close()

    def get_account_id_by_session(
        self, token_hash: str, now: int | None = None
    ) -> int | None:
        """Mengambil ID akun dari token sesi yang masih berlaku."""
        batas = int(time.time()) if now is None else int(now)
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT account_id FROM auth_sessions
                WHERE token_hash = ? AND expires_at > ?
                """,
                (token_hash, batas),
            ).fetchone()
            return int(row["account_id"]) if row is not None else None
        finally:
            conn.close()

    def delete_login_session(self, token_hash: str) -> None:
        """Menghapus satu token sesi (dipakai saat logout)."""
        conn = self._connect()
        try:
            conn.execute(
                "DELETE FROM auth_sessions WHERE token_hash = ?",
                (token_hash,),
            )
            conn.commit()
        finally:
            conn.close()

    def delete_expired_login_sessions(self, now: int | None = None) -> None:
        """Membersihkan token sesi yang sudah kedaluwarsa."""
        batas = int(time.time()) if now is None else int(now)
        conn = self._connect()
        try:
            conn.execute(
                "DELETE FROM auth_sessions WHERE expires_at <= ?",
                (batas,),
            )
            conn.commit()
        finally:
            conn.close()

    def delete_account_login_sessions(self, account_id: int) -> None:
        """Mencabut semua token sesi milik satu akun.

        Dipakai setelah password diubah agar sesi lama tidak tetap aktif.
        """
        conn = self._connect()
        try:
            conn.execute(
                "DELETE FROM auth_sessions WHERE account_id = ?",
                (account_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def _row_to_account(self, row) -> Account:
        """Mapping baris hasil query ke AdminAccount / DoctorAccount / PatientAccount."""
        role = row["role"]
        nama = row["nama"] or row["username"]

        if role == "admin":
            return AdminAccount(
                account_id=row["id"],
                username=row["username"],
                nama=nama,
                is_active=bool(row["is_active"]),
            )

        if role == "dokter":
            if row["doctor_id"] is None:
                raise InvalidAccountDataError(
                    "Akun dokter tidak terhubung ke data dokter."
                )
            return DoctorAccount(
                account_id=row["id"],
                username=row["username"],
                nama=nama,
                doctor_id=row["doctor_id"],
                is_active=bool(row["is_active"]),
            )

        if role == "pasien":
            if row["patient_id"] is None:
                raise InvalidAccountDataError(
                    "Akun pasien tidak terhubung ke data pasien."
                )
            return PatientAccount(
                account_id=row["id"],
                username=row["username"],
                nama=nama,
                patient_id=row["patient_id"],
                is_active=bool(row["is_active"]),
            )

        raise InvalidAccountDataError(
            f"Role akun '{role}' tidak dikenali."
        )
