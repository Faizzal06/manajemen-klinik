from datetime import date, datetime, timedelta

import streamlit as st

from database import ClinicRepository
from models import Appointment
from ui.theme import (
    appointment_cards,
    empty_state,
    format_hari_tanggal,
    kpi_cards,
    mini_bars,
    page_header,
    section_title,
)


def _belum_lewat(appointment: Appointment) -> bool:
    """True jika jadwal janji belum lewat."""
    try:
        jadwal = datetime.fromisoformat(
            f"{appointment.tanggal}T{appointment.waktu}"
        )
    except (TypeError, ValueError):
        return False
    return jadwal >= datetime.now()


def _card_item(appointment: Appointment) -> dict:
    return {
        "tanggal": appointment.tanggal,
        "waktu": appointment.waktu,
        "judul": appointment.patient.nama,
        "subjudul": (
            f"{appointment.doctor.nama} — {appointment.doctor.spesialisasi}"
        ),
        "status": appointment.status,
        "catatan": appointment.keluhan or "Tanpa keluhan",
        "meta": [f"No. RM {appointment.patient.no_rm}"],
    }


_NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")


def _hari_label(tanggal: date) -> str:
    return f"{_NAMA_HARI_PENDEK[tanggal.weekday()]} {tanggal.day}"


def render_dashboard(repo: ClinicRepository) -> None:
    """Dashboard ringkasan klinik untuk role Admin/Petugas."""
    page_header(
        "📊",
        "Dashboard Klinik",
        subtitle=(
            "Ringkasan operasional klinik per "
            f"{format_hari_tanggal(date.today().isoformat())}."
        ),
        eyebrow="Ringkasan Klinik",
    )

    try:
        counts = repo.get_dashboard_counts()
        appointments = repo.get_appointments_since(
            date.today().isoformat()
        ) or []
    except Exception as exc:
        st.error(f"Gagal memuat ringkasan dashboard: {exc}")
        return

    total_pasien = counts["patients"]
    total_dokter = counts["doctors"]
    janji_aktif = counts["active_appointments"]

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
    )[:8]

    kpi_cards(
        [
            {
                "label": "Total Pasien",
                "value": total_pasien,
                "icon": "users",
                "tone": "teal",
                "hint": "Terdaftar di rekam medis",
            },
            {
                "label": "Total Dokter",
                "value": total_dokter,
                "icon": "stethoscope",
                "tone": "blue",
                "hint": "Aktif melayani",
            },
            {
                "label": "Janji Aktif",
                "value": janji_aktif,
                "icon": "calendar",
                "tone": "amber",
                "hint": "Berstatus Terjadwal",
            },
            {
                "label": "Janji Hari Ini",
                "value": len(janji_hari_ini),
                "icon": "calendar-check",
                "tone": "violet",
                "hint": "Tidak termasuk yang dibatalkan",
            },
        ]
    )

    kolom_jadwal, kolom_tren = st.columns([1.85, 1], gap="medium")

    with kolom_jadwal:
        with st.container(key="kxcard_today"):
            section_title(
                "Jadwal Hari Ini",
                f"{len(janji_hari_ini)} janji tercatat",
            )
            if not janji_hari_ini:
                empty_state(
                    "calendar",
                    "Tidak ada janji hari ini",
                    "Jadwal pemeriksaan yang dibuat untuk hari ini akan "
                    "muncul di sini.",
                )
            else:
                appointment_cards(
                    [_card_item(janji) for janji in janji_hari_ini]
                )

    with kolom_tren:
        with st.container(key="kxcard_trend"):
            section_title("Tren 7 Hari", "janji ke depan")
            mulai = date.today()
            tanggal_tren = [
                mulai + timedelta(days=offset) for offset in range(7)
            ]
            jumlah_tren = [
                sum(
                    1
                    for appointment in appointments
                    if appointment.tanggal == tanggal.isoformat()
                    and appointment.status != "Dibatalkan"
                )
                for tanggal in tanggal_tren
            ]
            mini_bars(
                [_hari_label(tanggal) for tanggal in tanggal_tren],
                jumlah_tren,
            )
            st.caption(
                "Termasuk janji Terjadwal dan Selesai pada tujuh hari "
                "mendatang."
            )

    with st.container(key="kxcard_upcoming"):
        section_title(
            "Janji Terdekat",
            "Diurutkan berdasarkan tanggal dan waktu",
        )
        if not janji_terdekat:
            empty_state(
                "calendar-check",
                "Belum ada janji aktif yang akan datang",
                "Janji baru dari pasien atau admin akan tampil di sini "
                "secara otomatis.",
            )
        else:
            appointment_cards(
                [_card_item(appointment) for appointment in janji_terdekat]
            )
