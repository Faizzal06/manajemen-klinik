"""Konfigurasi global Sistem Manajemen Klinik."""

APP_NAME = "Sistem Manajemen Klinik"

# --- Autentikasi ---
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"  # Password demo; wajib diganti sebelum presentasi.
MIN_PASSWORD_LENGTH = 8
PASSWORD_HASH_ITERATIONS = 260_000
SESSION_KEY = "account_id"

# --- Sesi login tersimpan (cookie) ---
SESSION_COOKIE_NAME = "kx_session"
SESSION_COOKIE_DAYS = 30

# --- Janji Temu ---
CLINIC_OPEN_HOUR = 8
CLINIC_CLOSE_HOUR = 17
SLOT_INTERVAL_MINUTES = 30
BOOKING_DAYS_AHEAD = 30
