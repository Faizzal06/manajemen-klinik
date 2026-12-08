"""Koneksi database: SQLite lokal atau Turso (libSQL) untuk deployment.

Aplikasi otomatis memakai Turso bila ``TURSO_DATABASE_URL`` tersedia
(dari variabel lingkungan atau ``st.secrets``). Tanpa konfigurasi itu,
aplikasi memakai SQLite lokal seperti biasa.

Semua operasi repository memakai pembungkus kecil di bawah agar hasil
query dapat diakses lewat nama kolom (``row["nama"]``) pada kedua
backend, karena libSQL tidak menyediakan ``row_factory``.
"""

import os
import sqlite3

DB_PATH = os.path.join("data", "clinic.db")
TURSO_URL_KEY = "TURSO_DATABASE_URL"
TURSO_TOKEN_KEY = "TURSO_AUTH_TOKEN"


class IntegrityError(sqlite3.IntegrityError):
    """Error constraint yang seragam untuk SQLite maupun libSQL."""


class Row:
    """Baris hasil query yang bisa diakses lewat indeks atau nama kolom."""

    __slots__ = ("_values", "_keys", "_index")

    def __init__(self, values, keys):
        self._values = tuple(values)
        self._keys = tuple(keys)
        self._index = {nama: posisi for posisi, nama in enumerate(self._keys)}

    def __getitem__(self, key):
        if isinstance(key, str):
            try:
                return self._values[self._index[key]]
            except KeyError:
                raise IndexError(f"Kolom '{key}' tidak ditemukan.") from None
        return self._values[key]

    def keys(self) -> list[str]:
        return list(self._keys)

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __eq__(self, other) -> bool:
        if isinstance(other, Row):
            return self._values == other._values
        if isinstance(other, (tuple, list)):
            return self._values == tuple(other)
        return NotImplemented

    def __repr__(self) -> str:
        isi = ", ".join(
            f"{nama}={nilai!r}" for nama, nilai in zip(self._keys, self._values)
        )
        return f"Row({isi})"


def _is_integrity_error(exc: Exception) -> bool:
    """Mendeteksi pelanggaran constraint dari pesan error driver mana pun."""
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    if "integrity" in type(exc).__name__.lower():
        return True
    pesan = str(exc).lower()
    return any(
        penanda in pesan
        for penanda in (
            "unique constraint",
            "constraint failed",
            "constraint violation",
            "integrity constraint",
        )
    )


def _jalankan(operasi, *args):
    """Menjalankan operasi driver sambil menyeragamkan error constraint."""
    try:
        return operasi(*args)
    except Exception as exc:
        if _is_integrity_error(exc):
            raise IntegrityError(str(exc)) from exc
        raise


def _pecah_skrip(script: str) -> list[str]:
    """Memisahkan skrip SQL menjadi pernyataan tanpa memecah string literal."""
    pernyataan = []
    buffer = []
    kutip = None
    for karakter in script:
        if kutip is not None:
            buffer.append(karakter)
            if karakter == kutip:
                kutip = None
        elif karakter in ("'", '"'):
            kutip = karakter
            buffer.append(karakter)
        elif karakter == ";":
            isi = "".join(buffer).strip()
            if isi:
                pernyataan.append(isi)
            buffer = []
        else:
            buffer.append(karakter)

    isi = "".join(buffer).strip()
    if isi:
        pernyataan.append(isi)
    return pernyataan


class Cursor:
    """Pembungkus cursor sqlite3/libSQL dengan hasil berupa ``Row``."""

    def __init__(self, raw):
        self._raw = raw

    def execute(self, sql: str, parameters=()):
        _jalankan(self._raw.execute, sql, parameters)
        return self

    def executemany(self, sql: str, parameters):
        _jalankan(self._raw.executemany, sql, parameters)
        return self

    def executescript(self, script: str) -> None:
        for pernyataan in _pecah_skrip(script):
            self.execute(pernyataan)

    def _kolom(self) -> list[str]:
        return [info[0] for info in (self._raw.description or ())]

    def _bungkus(self, baris):
        if baris is None:
            return None
        return Row(baris, self._kolom())

    def fetchone(self):
        return self._bungkus(self._raw.fetchone())

    def fetchall(self) -> list[Row]:
        kolom = self._kolom()
        return [Row(baris, kolom) for baris in self._raw.fetchall()]

    def fetchmany(self, size: int | None = None) -> list[Row]:
        kolom = self._kolom()
        baris = (
            self._raw.fetchmany(size)
            if size is not None
            else self._raw.fetchmany()
        )
        return [Row(item, kolom) for item in baris]

    @property
    def lastrowid(self):
        return self._raw.lastrowid

    @property
    def rowcount(self) -> int:
        return self._raw.rowcount

    @property
    def description(self):
        return self._raw.description

    def close(self) -> None:
        self._raw.close()

    def __iter__(self):
        return self

    def __next__(self):
        baris = self.fetchone()
        if baris is None:
            raise StopIteration
        return baris


class Connection:
    """Pembungkus koneksi dengan antarmuka yang sama untuk dua backend."""

    def __init__(self, raw, is_remote: bool = False):
        self._raw = raw
        self.is_remote = is_remote

    def cursor(self) -> Cursor:
        return Cursor(self._raw.cursor())

    def execute(self, sql: str, parameters=()) -> Cursor:
        return self.cursor().execute(sql, parameters)

    def executemany(self, sql: str, parameters) -> Cursor:
        return self.cursor().executemany(sql, parameters)

    def executescript(self, script: str) -> None:
        self.cursor().executescript(script)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()


def _baca_konfigurasi(nama: str) -> str | None:
    """Membaca konfigurasi dari environment atau Streamlit secrets."""
    nilai = os.environ.get(nama)
    if isinstance(nilai, str) and nilai.strip():
        return nilai.strip()

    try:
        import streamlit as st

        nilai = st.secrets.get(nama)
    except Exception:
        return None
    if isinstance(nilai, str) and nilai.strip():
        return nilai.strip()
    return None


def turso_config() -> tuple[str, str | None] | None:
    """URL dan token Turso; ``None`` bila Turso tidak dikonfigurasi."""
    url = _baca_konfigurasi(TURSO_URL_KEY)
    if not url:
        return None
    return url, _baca_konfigurasi(TURSO_TOKEN_KEY)


def database_mode() -> str:
    """Menandai backend aktif untuk ditampilkan di antarmuka."""
    return "turso" if turso_config() is not None else "sqlite"


def database_target() -> str:
    """Identitas database aktif, dipakai sebagai kunci cache inisialisasi.

    Nilai ini stabil selama konfigurasi tidak berubah sehingga pekerjaan
    berat (membuat tabel + akun admin) cukup dijalankan sekali per proses,
    bukan pada setiap interaksi pengguna.
    """
    konfigurasi = turso_config()
    if konfigurasi is not None:
        return f"turso:{konfigurasi[0]}"
    return f"sqlite:{os.path.abspath(DB_PATH)}"


def _koneksi_sqlite(db_path: str) -> Connection:
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    raw = sqlite3.connect(db_path)
    raw.row_factory = sqlite3.Row
    koneksi = Connection(raw)
    raw.execute("PRAGMA foreign_keys = ON;")
    return koneksi


def _koneksi_turso(url: str, token: str | None) -> Connection:
    try:
        import libsql
    except ImportError as exc:
        raise RuntimeError(
            "Paket 'libsql' belum terpasang. Jalankan "
            "'pip install -r requirements.txt' lalu coba lagi."
        ) from exc

    argumen = {"database": url}
    if token:
        argumen["auth_token"] = token
    raw = libsql.connect(**argumen)
    koneksi = Connection(raw, is_remote=True)
    try:
        # Turso sudah mengaktifkan foreign key; PRAGMA ini menjaga
        # perilaku yang sama bila server menolaknya.
        koneksi.execute("PRAGMA foreign_keys = ON;")
    except Exception:
        pass
    return koneksi


def get_connection(db_path: str | None = None) -> Connection:
    """Membuka koneksi database.

    ``db_path`` yang diberikan selalu memakai SQLite lokal (dipakai
    pengujian). Tanpa ``db_path``, koneksi mengikuti konfigurasi Turso
    bila tersedia, atau SQLite lokal sebagai default.
    """
    if db_path:
        return _koneksi_sqlite(db_path)

    konfigurasi = turso_config()
    if konfigurasi is not None:
        return _koneksi_turso(*konfigurasi)
    return _koneksi_sqlite(DB_PATH)
