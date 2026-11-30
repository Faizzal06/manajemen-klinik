import streamlit as st

from auth import AuthService
from exceptions import AuthenticationError, InvalidAccountDataError
from models import Account, DoctorAccount, PatientAccount

_FLASH_KEY = "account_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _render_profile(account: Account) -> None:
    st.subheader("Profil Singkat")

    kolom_username, kolom_role = st.columns(2)
    kolom_username.text_input(
        "Username", value=account.username, disabled=True
    )
    kolom_role.text_input(
        "Role", value=account.get_role_label(), disabled=True
    )

    kolom_nama, kolom_status = st.columns(2)
    kolom_nama.text_input("Nama", value=account.nama, disabled=True)
    kolom_status.text_input(
        "Status Akun",
        value="Aktif" if account.is_active else "Nonaktif",
        disabled=True,
    )

    if isinstance(account, PatientAccount):
        st.caption(
            f"Akun ini terhubung ke data pasien dengan ID {account.patient_id}."
        )
    elif isinstance(account, DoctorAccount):
        st.caption(
            f"Akun ini terhubung ke data dokter dengan ID {account.doctor_id}."
        )

    with st.expander("Hak akses menu"):
        for menu in account.get_menu_items():
            st.markdown(f"- {menu}")


def _render_change_password(account: Account, auth_service: AuthService) -> None:
    st.subheader("Ganti Password")
    st.caption(
        "Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak. "
        "Password lama tetap diperlukan untuk mengganti password."
    )

    with st.form("form_ganti_password", clear_on_submit=True):
        password_lama = st.text_input("Password lama *", type="password")
        kolom_baru, kolom_konfirmasi = st.columns(2)
        password_baru = kolom_baru.text_input(
            "Password baru *",
            type="password",
            placeholder="Minimal 8 karakter",
        )
        konfirmasi = kolom_konfirmasi.text_input(
            "Konfirmasi password baru *", type="password"
        )
        submitted = st.form_submit_button(
            "Simpan Password Baru", type="primary"
        )

    if not submitted:
        return

    if not password_lama:
        st.error("Password lama wajib diisi.")
        return
    if not password_baru:
        st.error("Password baru wajib diisi.")
        return
    if password_baru != konfirmasi:
        st.error("Konfirmasi password baru tidak cocok.")
        return
    if password_lama == password_baru:
        st.error("Password baru harus berbeda dari password lama.")
        return

    try:
        auth_service.change_password(
            account.id, password_lama, password_baru
        )
    except AuthenticationError as exc:
        st.error(str(exc))
    except InvalidAccountDataError as exc:
        st.error(f"Password baru tidak valid: {exc}")
    except Exception as exc:
        st.error(f"Gagal mengganti password: {exc}")
    else:
        _set_flash("Password berhasil diganti.")
        st.rerun()


def render_account_page(account: Account, auth_service: AuthService) -> None:
    st.header("👤 Akun Saya")
    _show_flash()

    _render_profile(account)
    st.divider()
    _render_change_password(account, auth_service)
