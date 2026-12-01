import streamlit as st

from auth import AuthService
from exceptions import AuthenticationError, InvalidAccountDataError
from models import Account, DoctorAccount, PatientAccount
from ui.theme import page_header, profile_card, section_title

_FLASH_KEY = "account_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _linked_data(account: Account) -> str:
    if isinstance(account, PatientAccount):
        return f"Data pasien ID {account.patient_id}"
    if isinstance(account, DoctorAccount):
        return f"Data dokter ID {account.doctor_id}"
    return "Tidak terhubung ke data pasien/dokter"


def _render_profile(account: Account) -> None:
    section_title("Profil Singkat", "Identitas akun yang sedang login")
    profile_card(
        account.nama,
        subtitle=f"@{account.username}",
        chips=[
            account.get_role_label(),
            "Aktif" if account.is_active else "Nonaktif",
        ],
        fields=[
            ("Username", account.username),
            ("Role", account.get_role_label()),
            ("Status akun", "Aktif" if account.is_active else "Nonaktif"),
            ("Terhubung ke", _linked_data(account)),
        ],
    )

    with st.expander("Hak akses menu"):
        for menu in account.get_menu_items():
            st.markdown(f"- {menu}")


def _render_change_password(account: Account, auth_service: AuthService) -> None:
    section_title(
        "Ganti Password",
        "Password lama tetap diperlukan untuk mengganti password",
    )
    st.caption(
        "Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak."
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
            "Simpan Password Baru", type="primary", width="stretch"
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
    page_header(
        "👤",
        "Akun Saya",
        subtitle="Lihat profil akun dan perbarui password Anda.",
        eyebrow="Pengaturan",
    )
    _show_flash()

    with st.container(key="kxcard_account_profile"):
        _render_profile(account)

    with st.container(key="kxcard_account_password"):
        _render_change_password(account, auth_service)
