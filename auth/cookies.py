"""Penyimpanan token sesi login pada cookie browser."""

import json

import streamlit as st

from config import SESSION_COOKIE_DAYS, SESSION_COOKIE_NAME


def read_session_token() -> str | None:
    """Membaca token sesi dari cookie pada request awal."""
    try:
        token = st.context.cookies.get(SESSION_COOKIE_NAME)
    except Exception:
        # Di luar runtime Streamlit (misalnya unit test) cookie tidak ada.
        return None
    return token or None


def write_session_token(token: str) -> None:
    """Meminta browser menyimpan token sesi pada cookie."""
    _jalankan_skrip_cookie(token, SESSION_COOKIE_DAYS * 24 * 60 * 60)


def clear_session_token() -> None:
    """Menghapus cookie token sesi di browser."""
    _jalankan_skrip_cookie("", 0)


def _jalankan_skrip_cookie(token: str, max_age: int) -> None:
    """Menyisipkan JavaScript kecil untuk mengatur cookie.

    ``st.context.cookies`` bersifat read-only, sehingga penulisan cookie
    dilakukan dari sisi browser. Nilai di-encode JSON agar aman disisipkan.
    """
    nama = json.dumps(SESSION_COOKIE_NAME)
    nilai = json.dumps(token)
    st.html(
        f"<script>document.cookie = {nama} + '=' + {nilai}"
        f" + '; path=/; max-age={max_age}; SameSite=Lax';</script>",
        unsafe_allow_javascript=True,
    )
