import streamlit as st

from auth import AuthService
from exceptions import UnauthorizedActionError
from models import Account, AdminAccount, DoctorAccount, PatientAccount
from ui.theme import (
    empty_state,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
)

_FLASH_KEY = "accounts_admin_flash"
_URUTAN_ROLE = {"admin": 0, "dokter": 1, "pasien": 2}


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _account_label(account: Account) -> str:
    return (
        f"{account.username} — {account.nama} "
        f"({account.get_role_label()})"
    )


def _linked_data(account: Account) -> str:
    if isinstance(account, PatientAccount):
        return f"Pasien ID {account.patient_id}"
    if isinstance(account, DoctorAccount):
        return f"Dokter ID {account.doctor_id}"
    return "-"


def _account_rows(accounts: list[Account]) -> list[dict]:
    return [
        {
            "Username": account.username,
            "Nama": account.nama,
            "Role": account.get_role_label(),
            "Status": "Aktif" if account.is_active else "Nonaktif",
            "Terhubung ke": _linked_data(account),
        }
        for account in accounts
    ]


def _account_profile(account: Account) -> None:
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
            ("Status", "Aktif" if account.is_active else "Nonaktif"),
            ("Terhubung ke", _linked_data(account)),
        ],
    )


def _render_account_list(accounts: list[Account]) -> None:
    if not accounts:
        empty_state(
            "users",
            "Belum ada akun pengguna",
            "Akun admin pertama dibuat otomatis saat aplikasi dijalankan.",
        )
        return

    keyword = st.text_input(
        "Cari username atau nama",
        key="accounts_admin_search",
        placeholder="Contoh: admin atau Siti",
    ).strip().lower()
    hasil = [
        account
        for account in accounts
        if not keyword
        or keyword in account.username.lower()
        or keyword in account.nama.lower()
    ]

    if not hasil:
        empty_state(
            "search",
            "Tidak ada akun yang cocok",
            "Coba kata kunci lain.",
        )
        return

    st.caption(f"Menampilkan {len(hasil)} dari {len(accounts)} akun.")
    st.dataframe(
        _account_rows(hasil),
        width="stretch",
        hide_index=True,
    )


def _render_reset_password(
    auth_service: AuthService, accounts: list[Account]
) -> None:
    st.caption(
        "Reset password oleh admin tidak memerlukan password lama. "
        "Sampaikan password baru kepada pemilik akun secara aman."
    )

    opsi = {account.id: account for account in accounts}
    pilihan_id = st.selectbox(
        "Pilih akun",
        options=list(opsi),
        format_func=lambda account_id: _account_label(opsi[account_id]),
        key="accounts_admin_reset_select",
    )
    pilihan = opsi[pilihan_id]
    _account_profile(pilihan)
    st.write("")

    with st.form("form_reset_password", clear_on_submit=True):
        password_baru = st.text_input(
            "Password baru *",
            type="password",
            placeholder="Minimal 8 karakter",
        )
        konfirmasi = st.text_input(
            "Konfirmasi password baru *", type="password"
        )
        submitted = st.form_submit_button(
            "Reset Password", type="primary", width="stretch"
        )

    if not submitted:
        return

    if not password_baru:
        st.error("Password baru wajib diisi.")
        return
    if password_baru != konfirmasi:
        st.error("Konfirmasi password baru tidak cocok.")
        return

    try:
        auth_service.reset_password(pilihan.id, password_baru)
    except Exception as exc:
        st.error(f"Gagal mereset password: {exc}")
    else:
        _set_flash(
            f"Password akun '{pilihan.username}' berhasil direset."
        )
        st.rerun()


def _render_activation(
    account: AdminAccount,
    auth_service: AuthService,
    accounts: list[Account],
) -> None:
    st.caption(
        "Akun nonaktif tidak dapat login, tetapi seluruh datanya tetap "
        "tersimpan. Admin tidak dapat menonaktifkan akunnya sendiri."
    )

    opsi = {item.id: item for item in accounts}
    pilihan_id = st.selectbox(
        "Pilih akun",
        options=list(opsi),
        format_func=lambda account_id: _account_label(opsi[account_id]),
        key="accounts_admin_active_select",
    )
    pilihan = opsi[pilihan_id]
    _account_profile(pilihan)
    st.write("")

    if pilihan.id == account.id:
        st.info("Anda tidak dapat menonaktifkan akun sendiri.")
        return

    if pilihan.is_active:
        konfirmasi = st.checkbox(
            f"Saya yakin ingin menonaktifkan akun '{pilihan.username}'.",
            key=f"accounts_admin_confirm_deactivate_{pilihan.id}",
        )
        if st.button(
            "Nonaktifkan Akun",
            disabled=not konfirmasi,
            key=f"accounts_admin_deactivate_{pilihan.id}",
            width="stretch",
        ):
            try:
                auth_service.set_account_active(
                    pilihan.id, False, actor_id=account.id
                )
            except UnauthorizedActionError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Gagal menonaktifkan akun: {exc}")
            else:
                _set_flash(
                    f"Akun '{pilihan.username}' berhasil dinonaktifkan."
                )
                st.rerun()
    else:
        if st.button(
            "Aktifkan Akun",
            type="primary",
            key=f"accounts_admin_activate_{pilihan.id}",
            width="stretch",
        ):
            try:
                auth_service.set_account_active(
                    pilihan.id, True, actor_id=account.id
                )
            except Exception as exc:
                st.error(f"Gagal mengaktifkan akun: {exc}")
            else:
                _set_flash(
                    f"Akun '{pilihan.username}' berhasil diaktifkan."
                )
                st.rerun()


def render_accounts_admin_page(
    account: AdminAccount, auth_service: AuthService
) -> None:
    page_header(
        "🔑",
        "Manajemen Akun",
        subtitle=(
            "Kelola akun pengguna: lihat daftar akun, reset password, serta "
            "aktifkan atau nonaktifkan akun."
        ),
        eyebrow="Administrasi",
    )
    _show_flash()

    if not account.can_manage_accounts():
        st.error("Anda tidak memiliki hak akses untuk mengelola akun.")
        return

    try:
        accounts = auth_service.list_accounts() or []
    except Exception as exc:
        st.error(f"Gagal memuat daftar akun: {exc}")
        return

    accounts = sorted(
        accounts,
        key=lambda item: (
            _URUTAN_ROLE.get(item.get_role(), 99),
            item.username.lower(),
        ),
    )

    jumlah_aktif = sum(1 for item in accounts if item.is_active)
    jumlah_admin = sum(1 for item in accounts if item.get_role() == "admin")
    jumlah_dokter = sum(1 for item in accounts if item.get_role() == "dokter")
    jumlah_pasien = sum(1 for item in accounts if item.get_role() == "pasien")

    kpi_cards(
        [
            {
                "label": "Total Akun",
                "value": len(accounts),
                "icon": "users",
                "tone": "teal",
                "hint": "Seluruh pengguna",
            },
            {
                "label": "Akun Aktif",
                "value": jumlah_aktif,
                "icon": "shield",
                "tone": "blue",
                "hint": "Dapat login",
            },
            {
                "label": "Admin / Dokter",
                "value": jumlah_admin + jumlah_dokter,
                "icon": "key",
                "tone": "amber",
                "hint": "Akun pengelola",
            },
            {
                "label": "Akun Pasien",
                "value": jumlah_pasien,
                "icon": "user",
                "tone": "violet",
                "hint": "Registrasi mandiri",
            },
        ]
    )

    tab_daftar, tab_reset, tab_status = st.tabs(
        ["Daftar Akun", "Reset Password", "Aktivasi Akun"]
    )

    with tab_daftar:
        with st.container(key="kxcard_accounts_list"):
            section_title(
                "Daftar Akun",
                f"{jumlah_aktif} aktif • {len(accounts) - jumlah_aktif} "
                "nonaktif",
            )
            _render_account_list(accounts)

    with tab_reset:
        if not accounts:
            empty_state(
                "lock",
                "Belum ada akun yang dapat direset passwordnya",
                "Tambahkan akun terlebih dahulu.",
            )
        else:
            with st.container(key="kxcard_accounts_reset"):
                section_title(
                    "Reset Password",
                    "Password baru langsung berlaku",
                )
                _render_reset_password(auth_service, accounts)

    with tab_status:
        if not accounts:
            empty_state(
                "shield",
                "Belum ada akun yang dapat diaktifkan/dinonaktifkan",
                "Tambahkan akun terlebih dahulu.",
            )
        else:
            with st.container(key="kxcard_accounts_status"):
                section_title(
                    "Aktivasi / Nonaktivasi Akun",
                    "Kontrol akses login pengguna",
                )
                _render_activation(account, auth_service, accounts)
