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


def _render_brand_panel() -> None:
    with st.container(key="kxlogin_brand"):
        st.markdown(
            '<div class="kx-brand-mark">'
            '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" '
            'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3'
            "c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5"
            'c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'
            '<path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/></svg></div>',
            unsafe_allow_html=True,
        )
        st.header("Sistem Manajemen Klinik")
        st.markdown(
            '<p class="kx-brand-tagline">Satu tempat untuk mengelola data '
            "pasien, jadwal dokter, janji temu, dan rekam pemeriksaan "
            "klinik Anda.</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            _feature(
                "calendar-check",
                "Janji temu terpadu",
                "Buat, pantau, dan batalkan jadwal tanpa bentrok slot.",
            )
            + _feature(
                "stethoscope",
                "Portal dokter",
                "Dokter melihat antrean hari ini dan mengisi hasil periksa.",
            )
            + _feature(
                "shield",
                "Akses berbasis role",
                "Admin, dokter, dan pasien hanya melihat menu sesuai haknya.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="kx-brand-note"><span>🔒 Password PBKDF2-SHA256</span>'
            "<span>🗄️ Basis data lokal SQLite</span>"
            "<span>⚡ Streamlit</span></div>",
            unsafe_allow_html=True,
        )


def _feature(icon: str, judul: str, teks: str) -> str:
    svg = _feature_icon(icon)
    return (
        f'<div class="kx-feat"><span class="kx-feat-icon">{svg}</span>'
        f'<div><div class="kx-feat-title">{judul}</div>'
        f'<div class="kx-feat-text">{teks}</div></div></div>'
    )


def _feature_icon(nama: str) -> str:
    paths = {
        "calendar-check": (
            '<path d="M8 2v4"/><path d="M16 2v4"/>'
            '<rect width="18" height="18" x="3" y="4" rx="2"/>'
            '<path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>'
        ),
        "stethoscope": (
            '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6'
            ' 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/>'
            '<path d="M8 15v1a6 6 0 0 0 6 6 6 6 0 0 0 6-6v-4"/>'
            '<circle cx="20" cy="10" r="2"/>'
        ),
        "shield": (
            '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01'
            'C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72'
            'a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        ),
    }
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'{paths.get(nama, paths["shield"])}</svg>'
    )


def render_login_page(auth_service: AuthService) -> None:
    kolom_brand, kolom_form = st.columns([1.05, 1], gap="large")

    with kolom_brand:
        _render_brand_panel()

    with kolom_form:
        with st.container(key="kxlogin_card"):
            st.markdown(
                '<div class="kx-card-eyebrow">Selamat datang</div>',
                unsafe_allow_html=True,
            )
            st.subheader("Masuk ke akun Anda")
            st.caption(
                "Gunakan akun admin/petugas, dokter, atau pasien yang sudah "
                "terdaftar."
            )
            _show_flash()

            tab_masuk, tab_daftar = st.tabs(["Masuk", "Daftar Pasien"])

            with tab_masuk:
                _render_login_tab(auth_service)
                st.caption(
                    "Akun admin default dibuat otomatis saat aplikasi pertama "
                    "kali dijalankan. Segera ganti password default melalui "
                    "menu **Akun Saya**."
                )

            with tab_daftar:
                st.caption(
                    "Registrasi ini khusus pasien. Nomor rekam medis dibuat "
                    "otomatis dan akun langsung terhubung ke data pasien."
                )
                _render_register_tab(auth_service)
