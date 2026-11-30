from datetime import date

import streamlit as st

from auth import AuthService, set_current_account
from exceptions import AuthenticationError, ClinicError

_FLASH_KEY = "login_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _render_login_tab(auth_service: AuthService) -> None:
    with st.form("form_login"):
        username = st.text_input(
            "Username", placeholder="Masukkan username Anda"
        )
        password = st.text_input(
            "Password", type="password", placeholder="Masukkan password"
        )
        submitted = st.form_submit_button(
            "Masuk", type="primary", width="stretch"
        )

    if not submitted:
        return

    try:
        account = auth_service.login(username, password)
    except AuthenticationError as exc:
        # Pesan dari AuthService sengaja generik agar tidak membocorkan
        # username yang terdaftar.
        st.error(str(exc))
    except ClinicError as exc:
        st.error(f"Login gagal: {exc}")
    else:
        set_current_account(account)
        st.rerun()


def _render_register_tab(auth_service: AuthService) -> None:
    with st.form("form_daftar_pasien", clear_on_submit=True):
        username = st.text_input(
            "Username *", placeholder="3-30 karakter"
        )
        kolom_password, kolom_konfirmasi = st.columns(2)
        password = kolom_password.text_input(
            "Password *",
            type="password",
            placeholder="Minimal 8 karakter",
        )
        konfirmasi = kolom_konfirmasi.text_input(
            "Konfirmasi password *", type="password"
        )
        nama = st.text_input("Nama lengkap *")
        kolom_telepon, kolom_jk = st.columns(2)
        no_telepon = kolom_telepon.text_input("No. Telepon")
        jenis_kelamin = kolom_jk.selectbox(
            "Jenis kelamin *", ["Laki-laki", "Perempuan"]
        )
        tanggal_lahir = st.date_input(
            "Tanggal lahir *",
            value=None,
            min_value=date(1900, 1, 1),
            max_value=date.today(),
        )
        alamat = st.text_area("Alamat", height=80)
        submitted = st.form_submit_button(
            "Daftar", type="primary", width="stretch"
        )

    if not submitted:
        return

    if not isinstance(username, str) or not username.strip():
        st.error("Username wajib diisi.")
        return
    if password != konfirmasi:
        st.error("Konfirmasi password tidak cocok.")
        return
    if tanggal_lahir is None:
        st.error("Tanggal lahir wajib diisi.")
        return

    try:
        auth_service.register_patient(
            username=username,
            password=password,
            nama=nama,
            alamat=alamat,
            no_telepon=no_telepon,
            tanggal_lahir=tanggal_lahir.isoformat(),
            jenis_kelamin=jenis_kelamin,
        )
    except (ClinicError, ValueError) as exc:
        st.error(f"Registrasi gagal: {exc}")
    else:
        _set_flash(
            "Registrasi berhasil. Silakan masuk melalui tab Masuk."
        )
        st.rerun()


def render_login_page(auth_service: AuthService) -> None:
    st.header("🏥 Sistem Manajemen Klinik")
    st.caption("Silakan masuk atau daftar sebagai pasien baru.")
    _show_flash()

    tab_masuk, tab_daftar = st.tabs(["Masuk", "Daftar Pasien"])

    with tab_masuk:
        _render_login_tab(auth_service)
        st.caption(
            "Akun admin default dibuat otomatis saat aplikasi pertama kali "
            "dijalankan. Segera ganti password default melalui menu "
            "**Akun Saya**."
        )

    with tab_daftar:
        st.caption(
            "Registrasi ini khusus pasien. Nomor rekam medis dibuat otomatis "
            "dan akun langsung terhubung ke data pasien."
        )
        _render_register_tab(auth_service)
