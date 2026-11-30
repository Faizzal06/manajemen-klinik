from datetime import date, datetime

import streamlit as st

from database import ClinicRepository
from models import Appointment

_NAMA_BULAN = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)


def _format_tanggal(tanggal_iso: str) -> str:
    """Mengubah tanggal ISO menjadi format Indonesia yang mudah dibaca."""
    try:
        tanggal = date.fromisoformat(tanggal_iso)
    except (TypeError, ValueError):
        return tanggal_iso or "-"
    return f"{tanggal.day} {_NAMA_BULAN[tanggal.month - 1]} {tanggal.year}"


def _belum_lewat(appointment: Appointment) -> bool:
    """True jika jadwal janji belum lewat."""
    try:
        jadwal = datetime.fromisoformat(
            f"{appointment.tanggal}T{appointment.waktu}"
        )
    except (TypeError, ValueError):
        return False
    return jadwal >= datetime.now()


def _appointment_rows(appointments: list[Appointment]) -> list[dict]:
    return [
        {
            "Tanggal": _format_tanggal(appointment.tanggal),
            "Waktu": appointment.waktu,
            "Pasien": appointment.patient.nama,
            "No. RM": appointment.patient.no_rm,
            "Dokter": appointment.doctor.nama,
            "Spesialisasi": appointment.doctor.spesialisasi,
            "Keluhan": appointment.keluhan or "-",
            "Status": appointment.status,
        }
        for appointment in appointments
    ]


def render_dashboard(repo: ClinicRepository) -> None:
    """Dashboard ringkasan klinik untuk role Admin/Petugas."""
    st.header("📊 Dashboard Klinik")
    st.caption(
        f"Ringkasan operasional klinik per {_format_tanggal(date.today().isoformat())}."
    )

    try:
        total_pasien = repo.count_patients()
        total_dokter = repo.count_doctors()
        janji_aktif = repo.count_active_appointments()
        appointments = repo.get_all_appointments() or []
    except Exception as exc:
        st.error(f"Gagal memuat ringkasan dashboard: {exc}")
        return

    hari_ini = date.today().isoformat()
    janji_hari_ini = sorted(
        [
            appointment
            for appointment in appointments
            if appointment.tanggal == hari_ini
            and appointment.status != "Dibatalkan"
        ],
        key=lambda appointment: (appointment.waktu, appointment.id),
    )
    janji_terdekat = sorted(
        [
            appointment
            for appointment in appointments
            if appointment.tanggal >= hari_ini
            and appointment.status == "Terjadwal"
            and _belum_lewat(appointment)
        ],
        key=lambda appointment: (
            appointment.tanggal,
            appointment.waktu,
            appointment.id,
        ),
    )[:10]

    kolom_pasien, kolom_dokter, kolom_aktif, kolom_hari_ini = st.columns(4)
    kolom_pasien.metric("Total Pasien", total_pasien)
    kolom_dokter.metric("Total Dokter", total_dokter)
    kolom_aktif.metric("Janji Aktif", janji_aktif)
    kolom_hari_ini.metric("Janji Hari Ini", len(janji_hari_ini))

    st.divider()

    st.subheader("🗓️ Jadwal Hari Ini")
    if not janji_hari_ini:
        st.info("Tidak ada janji pemeriksaan pada hari ini.")
    else:
        st.dataframe(
            _appointment_rows(janji_hari_ini),
            width="stretch",
            hide_index=True,
        )

    st.subheader("⏭️ Janji Terdekat")
    if not janji_terdekat:
        st.info("Belum ada janji aktif yang akan datang.")
    else:
        st.dataframe(
            _appointment_rows(janji_terdekat),
            width="stretch",
            hide_index=True,
        )
