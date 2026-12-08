import streamlit as st

from auth import AuthService, get_current_account, logout, sync_session_cookie
from database import (
    AccountRepository,
    ClinicRepository,
    database_mode,
    database_target,
    init_db,
)
from models import Account
from ui import (
    render_account_page,
    render_accounts_admin_page,
    render_appointments_page,
    render_dashboard,
    render_doctor_appointments_page,
    render_doctor_dashboard,
    render_doctor_history_page,
    render_doctors_page,
    render_examination_page,
    render_history_page,
    render_login_page,
    render_patient_dashboard,
    render_patients_page,
)
from ui.theme import footer, inject_theme, sidebar_brand, sidebar_user

_MENU_ICONS = {
    "Dashboard": ":material/dashboard:",
    "Manajemen Pasien": ":material/groups:",
    "Manajemen Dokter": ":material/medical_services:",
    "Janji & Pemeriksaan": ":material/calendar_month:",
    "Janji Saya": ":material/calendar_month:",
    "Pemeriksaan": ":material/medical_services:",
    "Riwayat Kunjungan": ":material/description:",
    "Riwayat Pasien": ":material/description:",
    "Manajemen Akun": ":material/key:",
    "Akun Saya": ":material/person:",
}


@st.cache_resource(show_spinner=False)
def _siapkan_database(target: str) -> None:
    """Membuat tabel dan admin default sekali per database per proses.

    Sebelumnya DDL dijalankan pada setiap rerun Streamlit. Pada Turso,
    setiap pernyataan DDL adalah perjalanan jaringan (dan penulisan),
    sehingga halaman terasa berat. ``target`` menjadi kunci cache agar
    inisialisasi hanya berjalan sekali, tetapi tetap diulang bila lokasi
    database berganti (misalnya saat pengujian).
    """
    init_db()
    AuthService(AccountRepository(), ClinicRepository()).ensure_default_admin()


def render_sidebar(account: Account, auth_service: AuthService) -> str:
    """Menampilkan identitas pengguna dan menu sesuai role."""
    sidebar_brand()
    sidebar_user(account.nama, account.get_role_label(), account.username)
    st.sidebar.divider()

    menu = st.sidebar.radio(
        "Navigasi",
        account.get_menu_items(),
        format_func=lambda item: f"{_MENU_ICONS.get(item, '•')}  {item}",
        label_visibility="collapsed",
        width="stretch",
    )

    st.sidebar.divider()
    if st.sidebar.button("Keluar", width="stretch", icon=":material/logout:"):
        logout(auth_service)
        st.rerun()

    st.sidebar.caption(
        "☁️ Database Turso online"
        if database_mode() == "turso"
        else "🗄️ Database SQLite lokal"
    )
    return menu


def render_page(
    menu: str,
    account: Account,
    repo: ClinicRepository,
    auth_service: AuthService,
) -> None:
    """Menjalankan halaman berdasarkan menu yang dipilih."""
    # Pertahanan tambahan: menu di luar hak akses role tidak boleh dibuka.
    if menu not in account.get_menu_items():
        st.error("Anda tidak memiliki hak akses ke halaman ini.")
        return

    if menu == "Dashboard":
        if account.get_role() == "admin":
            render_dashboard(repo)
        elif account.get_role() == "dokter":
            render_doctor_dashboard(repo, account)
        else:
            render_patient_dashboard(repo, account)
    elif menu == "Manajemen Pasien":
        render_patients_page(repo)
    elif menu == "Manajemen Dokter":
        render_doctors_page(repo, auth_service)
    elif menu == "Janji & Pemeriksaan":
        render_appointments_page(repo)
    elif menu == "Janji Saya":
        render_doctor_appointments_page(repo, account)
    elif menu == "Pemeriksaan":
        render_examination_page(repo, account)
    elif menu == "Riwayat Kunjungan":
        render_history_page(repo)
    elif menu == "Riwayat Pasien":
        render_doctor_history_page(repo, account)
    elif menu == "Manajemen Akun":
        render_accounts_admin_page(account, auth_service)
    elif menu == "Akun Saya":
        render_account_page(account, auth_service)


def main() -> None:
    st.set_page_config(
        page_title="Sistem Manajemen Klinik",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="auto",
    )
    inject_theme()

    # Inisialisasi database saat aplikasi dijalankan (di-cache per proses).
    try:
        _siapkan_database(database_target())
    except Exception as exc:
        st.error(
            "Database gagal disiapkan. Periksa TURSO_DATABASE_URL dan "
            f"TURSO_AUTH_TOKEN pada secrets deployment.\n\n{exc}"
        )
        st.stop()

    repo = ClinicRepository()
    account_repo = AccountRepository()
    auth_service = AuthService(account_repo, repo)

    account = get_current_account(auth_service)
    sync_session_cookie()
    if account is None:
        render_login_page(auth_service)
        st.stop()

    menu = render_sidebar(account, auth_service)
    render_page(menu, account, repo, auth_service)
    footer()


if __name__ == "__main__":
    main()
