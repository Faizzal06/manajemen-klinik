import hashlib
import hmac
import re
import secrets

from config import MIN_PASSWORD_LENGTH, PASSWORD_HASH_ITERATIONS
from exceptions import InvalidAccountDataError

_ALGORITMA_HASH = "pbkdf2_sha256"
_POLA_USERNAME = re.compile(r"^[A-Za-z0-9._]{3,30}$")


def hash_password(password: str) -> str:
    """Membuat hash PBKDF2-HMAC-SHA256 dengan salt acak.

    Format yang dihasilkan:
    ``pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>``
    """
    if not isinstance(password, str):
        raise InvalidAccountDataError("Password harus berupa teks.")

    salt = secrets.token_bytes(16)
    hasil = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return (
        f"{_ALGORITMA_HASH}${PASSWORD_HASH_ITERATIONS}$"
        f"{salt.hex()}${hasil.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Memverifikasi password terhadap hash tersimpan secara aman."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False

    bagian = stored_hash.split("$")
    if len(bagian) != 4:
        return False

    algoritma, iterasi_teks, salt_hex, hash_hex = bagian
    if algoritma != _ALGORITMA_HASH:
        return False

    try:
        iterasi = int(iterasi_teks)
        salt = bytes.fromhex(salt_hex)
        hash_tersimpan = bytes.fromhex(hash_hex)
    except ValueError:
        return False

    if iterasi <= 0 or not salt or not hash_tersimpan:
        return False

    hasil = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterasi,
    )
    return hmac.compare_digest(hasil, hash_tersimpan)


def hash_session_token(token: str) -> str:
    """Membuat hash SHA-256 dari token sesi login.

    Token asli hanya disimpan di cookie browser; database menyimpan
    hash-nya sehingga token tidak dapat dipakai langsung bila database bocor.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def validate_username(username: str) -> None:
    """Validasi username: 3-30 karakter, hanya huruf, angka, titik, dan underscore."""
    if not isinstance(username, str):
        raise InvalidAccountDataError("Username harus berupa teks.")

    username = username.strip()
    if _POLA_USERNAME.fullmatch(username) is None:
        raise InvalidAccountDataError(
            "Username harus 3-30 karakter dan hanya boleh berisi huruf, "
            "angka, titik, atau underscore."
        )


def validate_password(password: str) -> None:
    """Validasi panjang password minimal MIN_PASSWORD_LENGTH karakter."""
    if not isinstance(password, str):
        raise InvalidAccountDataError("Password harus berupa teks.")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise InvalidAccountDataError(
            f"Password minimal {MIN_PASSWORD_LENGTH} karakter."
        )
