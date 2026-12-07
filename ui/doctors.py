from datetime import time

import streamlit as st

from auth import AuthService
from database import ClinicRepository
from models import Doctor
from ui.jadwal import HARI_PRAKTIK, opsi_jam
from ui.theme import (
    doctor_cards,
    empty_state,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
)

_FLASH_KEY = "doctors_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _doctor_label(doctor: Doctor) -> str:
    return f"{doctor.nama} — {doctor.spesialisasi}"


def _index_opsi(opsi: list[str], nilai: str, cadangan: str) -> int:
    if nilai in opsi:
        return opsi.index(nilai)
    if cadangan in opsi:
        return opsi.index(cadangan)
    return 0


def _jadwal_fields(
    key_prefix: str,
    hari_awal: set[str] | None = None,
    jam_awal: tuple[time, time] | None = None,
) -> tuple[list[str], str, str]:
    """Dropdown hari dan jam praktik; mengembalikan pilihan pengguna."""
    hari = st.multiselect(
        "Hari praktik *",
        options=list(HARI_PRAKTIK),
        default=[
            nama
            for nama in HARI_PRAKTIK
            if hari_awal and nama.lower() in hari_awal
        ],
        placeholder="Pilih hari praktik",
        key=f"{key_prefix}_hari",
    )

    opsi = opsi_jam()
    jam_mulai_awal = jam_awal[0].strftime("%H.%M") if jam_awal else "08.00"
    jam_selesai_awal = jam_awal[1].strftime("%H.%M") if jam_awal else "12.00"
    kolom_mulai, kolom_selesai = st.columns(2)
    jam_mulai = kolom_mulai.selectbox(
        "Jam mulai *",
        opsi,
        index=_index_opsi(opsi, jam_mulai_awal, "08.00"),
        key=f"{key_prefix}_mulai",
    )
    jam_selesai = kolom_selesai.selectbox(
        "Jam selesai *",
        opsi,
        index=_index_opsi(opsi, jam_selesai_awal, "12.00"),
        key=f"{key_prefix}_selesai",
    )
    return hari, jam_mulai, jam_selesai


def _susun_jadwal(hari: list[str], jam_mulai: str, jam_selesai: str) -> str:
    """Menggabungkan pilihan dropdown menjadi teks jadwal praktik."""
    hari_urut = [nama for nama in HARI_PRAKTIK if nama in hari]
    return f"{', '.join(hari_urut)}, {jam_mulai} - {jam_selesai}"


def _validasi_jadwal(
    hari: list[str], jam_mulai: str, jam_selesai: str
) -> bool:
    if not hari:
        st.error("Pilih minimal satu hari praktik.")
        return False
    if jam_selesai <= jam_mulai:
        st.error("Jam selesai harus lebih besar dari jam mulai.")
        return False
    return True


def _show_error(aksi: str, exc: Exception) -> None:
    st.error(f"Gagal {aksi}: {exc}")


def _render_add_form(repo: ClinicRepository) -> None:
    with st.form("form_tambah_dokter", clear_on_submit=True):
        nama = st.text_input("Nama lengkap *")
        kolom_kiri, kolom_kanan = st.columns(2)
        spesialisasi = kolom_kiri.text_input(
            "Spesialisasi *", placeholder="Umum, Anak, Penyakit Dalam, ..."
        )
        no_telepon = kolom_kanan.text_input("No. Telepon")
        alamat = st.text_area("Alamat", height=80)
        hari_praktik, jam_mulai, jam_selesai = _jadwal_fields("tambah_dokter")
        submitted = st.form_submit_button(
            "Simpan Dokter", type="primary", width="stretch"
        )

    if not submitted:
        return
    if not _validasi_jadwal(hari_praktik, jam_mulai, jam_selesai):
        return

    jadwal_praktik = _susun_jadwal(hari_praktik, jam_mulai, jam_selesai)
    try:
        dokter = Doctor(
            doctor_id=None,
            nama=nama.strip(),
            alamat=alamat.strip(),
            no_telepon=no_telepon.strip(),
            spesialisasi=spesialisasi,
            jadwal_praktik=jadwal_praktik,
        )
        repo.add_doctor(dokter)
    except Exception as exc:
        _show_error("menyimpan dokter", exc)
    else:
        _set_flash(f"Data dokter {dokter.nama} berhasil disimpan.")
        st.rerun()


def _render_edit_and_delete(
    repo: ClinicRepository, doctors: list[Doctor]
) -> None:
    opsi_dokter = {dokter.id: dokter for dokter in doctors}
    pilihan_id = st.selectbox(
        "Pilih dokter",
        options=list(opsi_dokter),
        format_func=lambda doctor_id: _doctor_label(opsi_dokter[doctor_id]),
        key="doctor_edit_select",
    )
    pilihan = opsi_dokter[pilihan_id]

    profile_card(
        pilihan.nama,
        subtitle=f"Spesialisasi {pilihan.spesialisasi}",
        chips=[pilihan.spesialisasi],
        fields=[
            ("Jadwal praktik", pilihan.jadwal_praktik),
            ("No. telepon", pilihan.no_telepon or "-"),
            ("Alamat", pilihan.alamat or "-"),
        ],
    )
    st.write("")

    with st.form(f"form_edit_dokter_{pilihan.id}"):
        nama = st.text_input("Nama lengkap *", value=pilihan.nama)
        kolom_kiri, kolom_kanan = st.columns(2)
        spesialisasi = kolom_kiri.text_input(
            "Spesialisasi *", value=pilihan.spesialisasi
        )
        no_telepon = kolom_kanan.text_input(
            "No. Telepon", value=pilihan.no_telepon
        )
        alamat = st.text_area("Alamat", value=pilihan.alamat, height=80)
        hari_praktik, jam_mulai, jam_selesai = _jadwal_fields(
            f"edit_dokter_{pilihan.id}",
            hari_awal=pilihan.hari_praktik,
            jam_awal=pilihan.jam_praktik,
        )
        submitted = st.form_submit_button(
            "Simpan Perubahan", type="primary", width="stretch"
        )

    if submitted and _validasi_jadwal(hari_praktik, jam_mulai, jam_selesai):
        jadwal_praktik = _susun_jadwal(hari_praktik, jam_mulai, jam_selesai)
        try:
            dokter = Doctor(
                doctor_id=pilihan.id,
                nama=nama.strip(),
                alamat=alamat.strip(),
                no_telepon=no_telepon.strip(),
                spesialisasi=spesialisasi,
                jadwal_praktik=jadwal_praktik,
            )
            repo.update_doctor(dokter)
        except Exception as exc:
            _show_error("memperbarui dokter", exc)
        else:
            _set_flash(f"Data dokter {dokter.nama} berhasil diperbarui.")
            st.rerun()

    st.divider()
    with st.expander("Hapus dokter"):
        st.warning(
            "Menghapus data dokter juga menghapus akun login dokter tersebut "
            "beserta seluruh janji yang terkait."
        )
        konfirmasi = st.checkbox(
            f"Saya yakin ingin menghapus {pilihan.nama}.",
            key=f"confirm_delete_doctor_{pilihan.id}",
        )
        if st.button(
            "Hapus Dokter",
            disabled=not konfirmasi,
            key=f"delete_doctor_{pilihan.id}",
        ):
            try:
                repo.delete_doctor(pilihan.id)
            except Exception as exc:
                _show_error("menghapus dokter", exc)
            else:
                _set_flash(f"Data dokter {pilihan.nama} berhasil dihapus.")
                st.rerun()


def _render_doctor_account_form(
    auth_service: AuthService, doctors: list[Doctor]
) -> None:
    st.caption(
        "Akun login dipakai dokter untuk masuk ke aplikasi. Satu dokter "
        "hanya dapat memiliki satu akun."
    )
    opsi_dokter = {dokter.id: dokter for dokter in doctors}
    pilihan_id = st.selectbox(
        "Pilih dokter",
        options=list(opsi_dokter),
        format_func=lambda doctor_id: _doctor_label(opsi_dokter[doctor_id]),
        key="doctor_account_select",
    )
    pilihan = opsi_dokter[pilihan_id]

    profile_card(
        pilihan.nama,
        subtitle=f"{pilihan.spesialisasi} • {pilihan.jadwal_praktik}",
        chips=[pilihan.spesialisasi],
        fields=[
            ("No. telepon", pilihan.no_telepon or "-"),
            ("Alamat", pilihan.alamat or "-"),
        ],
    )
    st.write("")

    with st.form("form_akun_dokter", clear_on_submit=True):
        username = st.text_input("Username *", placeholder="3-30 karakter")
        password = st.text_input(
            "Password awal *", type="password", placeholder="Minimal 8 karakter"
        )
        submitted = st.form_submit_button(
            "Buat Akun Login", type="primary", width="stretch"
        )

    if not submitted:
        return

    try:
        auth_service.create_doctor_account(pilihan.id, username, password)
    except Exception as exc:
        _show_error("membuat akun dokter", exc)
    else:
        _set_flash(f"Akun login untuk {pilihan.nama} berhasil dibuat.")
        st.rerun()


def _render_doctor_list(doctors: list[Doctor]) -> None:
    keyword = st.text_input(
        "Cari nama atau spesialisasi",
        key="doctor_search",
        placeholder="Contoh: Anak atau dr. Budi",
    ).strip().lower()
    hasil = [
        dokter
        for dokter in doctors
        if not keyword
        or keyword in dokter.nama.lower()
        or keyword in dokter.spesialisasi.lower()
    ]

    if not hasil:
        empty_state(
            "stethoscope",
            "Tidak ada dokter yang cocok",
            "Coba kata kunci lain atau tambahkan dokter baru melalui tab "
            "Tambah Dokter.",
        )
        return

    st.caption(f"Menampilkan {len(hasil)} dari {len(doctors)} dokter.")
    doctor_cards(
        [
            {
                "nama": dokter.nama,
                "spesialisasi": dokter.spesialisasi,
                "jadwal": dokter.jadwal_praktik,
                "telepon": dokter.no_telepon or "-",
                "alamat": dokter.alamat or "-",
            }
            for dokter in hasil
        ]
    )


def render_doctors_page(
    repo: ClinicRepository, auth_service: AuthService
) -> None:
    page_header(
        "🩺",
        "Manajemen Dokter",
        subtitle=(
            "Kelola data dokter, jadwal praktik, dan akun login dokter."
        ),
        eyebrow="Data Master",
    )
    _show_flash()

    try:
        doctors = repo.get_all_doctors() or []
    except Exception as exc:
        _show_error("memuat daftar dokter", exc)
        return

    kpi_cards(
        [
            {
                "label": "Total Dokter",
                "value": len(doctors),
                "icon": "stethoscope",
                "tone": "teal",
                "hint": "Terdaftar di klinik",
            },
            {
                "label": "Spesialisasi",
                "value": len({dokter.spesialisasi for dokter in doctors}),
                "icon": "shield",
                "tone": "blue",
                "hint": "Bidang layanan",
            },
            {
                "label": "Jadwal Praktik",
                "value": sum(1 for dokter in doctors if dokter.jadwal_praktik),
                "icon": "calendar",
                "tone": "amber",
                "hint": "Dokter dengan jadwal",
            },
        ]
    )

    tab_daftar, tab_tambah, tab_edit, tab_akun = st.tabs(
        ["Daftar Dokter", "Tambah Dokter", "Edit / Hapus", "Akun Login"]
    )

    with tab_daftar:
        with st.container(key="kxcard_doctor_list"):
            section_title("Tim Dokter", "Klik menu Edit / Hapus untuk ubah data")
            if not doctors:
                empty_state(
                    "stethoscope",
                    "Belum ada data dokter",
                    "Tambahkan dokter melalui tab Tambah Dokter.",
                )
            else:
                _render_doctor_list(doctors)

    with tab_tambah:
        section_title(
            "Tambah Dokter",
            "Lengkapi spesialisasi dan jadwal praktik",
        )
        _render_add_form(repo)

    with tab_edit:
        if not doctors:
            empty_state(
                "stethoscope",
                "Belum ada data dokter yang dapat diedit",
                "Tambahkan dokter terlebih dahulu.",
            )
        else:
            _render_edit_and_delete(repo, doctors)

    with tab_akun:
        if not doctors:
            empty_state(
                "key",
                "Belum ada dokter",
                "Tambahkan data dokter terlebih dahulu sebelum membuat akun.",
            )
        else:
            section_title(
                "Akun Login Dokter",
                "Satu dokter memiliki satu akun",
            )
            _render_doctor_account_form(auth_service, doctors)
