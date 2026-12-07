import streamlit as st

from config import SESSION_KEY
from exceptions import AccountNotFoundError
from models import Account
from .cookies import clear_session_token, read_session_token, write_session_token
from .service import AuthService

_TOKEN_KEY = "login_token"
_COOKIE_ACTION_KEY = "login_cookie_action"


def set_current_account(account: Account, auth_service: AuthService) -> None:
    """Menyimpan akun yang login dan menyiapkan cookie sesi tersimpan."""
    st.session_state[SESSION_KEY] = account.id
    token = auth_service.create_session_token(account.id)
    st.session_state[_TOKEN_KEY] = token
    st.session_state[_COOKIE_ACTION_KEY] = "simpan"


def _restore_from_cookie(auth_service: AuthService) -> Account | None:
    """Memulihkan akun dari cookie bila session browser masih kosong."""
    token = read_session_token()
    if not token:
        return None

    account = auth_service.get_account_by_session_token(token)
    if account is None:
        # Token kedaluwarsa/dicabut: bersihkan cookie saat sync berikutnya.
        st.session_state[_COOKIE_ACTION_KEY] = "hapus"
        return None
    st.session_state[_TOKEN_KEY] = token
    return account


def get_current_account(auth_service: AuthService) -> Account | None:
    """Mengambil akun yang sedang login dari session atau cookie."""
    account_id = st.session_state.get(SESSION_KEY)
    if account_id is None:
        akun_cookie = _restore_from_cookie(auth_service)
        if akun_cookie is None:
            return None
        account_id = akun_cookie.id
        st.session_state[SESSION_KEY] = account_id

    try:
        account = auth_service.get_account(account_id)
    except AccountNotFoundError:
        logout(auth_service)
        return None

    # Akun yang dinonaktifkan admin harus langsung kehilangan sesi.
    if not account.is_active:
        logout(auth_service)
        return None

    return account


def sync_session_cookie() -> None:
    """Menulis atau menghapus cookie setelah aksi login/logout."""
    aksi = st.session_state.pop(_COOKIE_ACTION_KEY, None)
    if aksi == "simpan":
        token = st.session_state.get(_TOKEN_KEY)
        if token:
            write_session_token(token)
    elif aksi == "hapus":
        clear_session_token()


def is_authenticated() -> bool:
    """Mengecek apakah session memiliki ID akun."""
    return SESSION_KEY in st.session_state


def logout(auth_service: AuthService | None = None) -> None:
    """Menghapus sesi login dari aplikasi, cookie, dan database."""
    token = st.session_state.pop(_TOKEN_KEY, None)
    if token is None:
        token = read_session_token()
    if token and auth_service is not None:
        auth_service.delete_session_token(token)

    st.session_state.pop(SESSION_KEY, None)
    st.session_state[_COOKIE_ACTION_KEY] = "hapus"
