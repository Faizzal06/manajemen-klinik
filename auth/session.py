import streamlit as st

from config import SESSION_KEY
from exceptions import AccountNotFoundError
from models import Account
from .service import AuthService


def set_current_account(account: Account) -> None:
    """Menyimpan ID akun yang sedang login ke session Streamlit."""
    st.session_state[SESSION_KEY] = account.id


def get_current_account(auth_service: AuthService) -> Account | None:
    """Mengambil akun yang sedang login dari session."""
    account_id = st.session_state.get(SESSION_KEY)
    if account_id is None:
        return None

    try:
        account = auth_service.get_account(account_id)
    except AccountNotFoundError:
        logout()
        return None

    # Akun yang dinonaktifkan admin harus langsung kehilangan sesi.
    if not account.is_active:
        logout()
        return None

    return account


def is_authenticated() -> bool:
    """Mengecek apakah session memiliki ID akun."""
    return SESSION_KEY in st.session_state


def logout() -> None:
    """Menghapus sesi login saat ini."""
    st.session_state.pop(SESSION_KEY, None)
