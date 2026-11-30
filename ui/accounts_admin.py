import streamlit as st

from auth import AuthService
from exceptions import UnauthorizedActionError
from models import Account, AdminAccount, DoctorAccount, PatientAccount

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


def _render_account_list(accounts: list[Account]) -> None:
    st.subheader("Daftar Akun")
    if not accounts:
        st.info("Belum ada akun pengguna.")
        return

    keyword = st.text_input(
        "Cari username atau nama", key="accounts_admin_search"
    ).strip().lower()
    hasil = [
        account
        for account in accounts
        if not keyword
        or keyword in account.username.lower()
        or keyword in account.nama.lower()
    ]

    if not hasil:
        st.info("Tidak ada akun yang cocok dengan pencarian.")
        return

    st.dataframe(
        _account_rows(hasil),
        width="stretch",
        hide_index=True,
    )


def _render_reset_password(
    auth_service: AuthService, accounts: list[Account]
) -> None:
    st.subheader("Reset Password")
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
    st.caption(
        f"Status akun: {'Aktif' if pilihan.is_active else 'Nonaktif'} • "
        f"{_linked_data(pilihan)}"
    )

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
            "Reset Password", type="primary"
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
    st.subheader("Aktivasi / Nonaktivasi Akun")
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

    st.markdown(
        f"**Username:** {pilihan.username}  \n"
        f"**Nama:** {pilihan.nama}  \n"
        f"**Role:** {pilihan.get_role_label()}  \n"
        f"**Status saat ini:** "
        f"{'Aktif' if pilihan.is_active else 'Nonaktif'}  \n"
        f"**Terhubung ke:** {_linked_data(pilihan)}"
    )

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
    st.header("🔑 Manajemen Akun")
    st.caption(
        "Kelola akun pengguna: lihat daftar akun, reset password, serta "
        "aktifkan atau nonaktifkan akun."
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
    kolom_total, kolom_aktif, kolom_nonaktif = st.columns(3)
    kolom_total.metric("Total Akun", len(accounts))
    kolom_aktif.metric("Akun Aktif", jumlah_aktif)
    kolom_nonaktif.metric("Akun Nonaktif", len(accounts) - jumlah_aktif)

    tab_daftar, tab_reset, tab_status = st.tabs(
        ["Daftar Akun", "Reset Password", "Aktivasi Akun"]
    )

    with tab_daftar:
        _render_account_list(accounts)

    with tab_reset:
        if not accounts:
            st.info("Belum ada akun yang dapat direset passwordnya.")
        else:
            _render_reset_password(auth_service, accounts)

    with tab_status:
        if not accounts:
            st.info("Belum ada akun yang dapat diaktifkan/dinonaktifkan.")
        else:
            _render_activation(account, auth_service, accounts)
