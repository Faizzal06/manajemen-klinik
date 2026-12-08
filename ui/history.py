import streamlit as st

from database import ClinicRepository
from models import Appointment
from ui.theme import (
    empty_state,
    format_hari_tanggal,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
    timeline,
)


def _urutan_terbaru(appointment: Appointment) -> tuple[str, str, int]:
    return (
        appointment.tanggal,
        appointment.waktu,
        appointment.id,
    )


def _timeline_item(appointment: Appointment) -> dict:
    return {
        "tanggal": (
            f"{format_hari_tanggal(appointment.tanggal)} • "
            f"{appointment.waktu}"
        ),
        "judul": appointment.patient.nama,
        "subjudul": (
            f"{appointment.doctor.nama} — {appointment.doctor.spesialisasi}"
        ),
        "status": appointment.status,
        "baris": [
            ("No. RM", appointment.patient.no_rm),
            ("Keluhan", appointment.keluhan or "-"),
            ("Diagnosis", appointment.diagnosis or "-"),
            ("Tindakan", appointment.tindakan or "-"),
        ],
    }


def render_history_page(repo: ClinicRepository) -> None:
    page_header(
        "📋",
        "Riwayat Kunjungan Pasien",
        subtitle=(
            "Riwayat kunjungan berisi janji yang sudah selesai diperiksa, "
            "lengkap dengan diagnosis dan tindakan."
        ),
        eyebrow="Rekam Medis",
    )

    try:
        patients = repo.get_all_patients() or []
        appointments = repo.get_all_appointments() or []
    except Exception as exc:
        st.error(f"Gagal memuat data riwayat: {exc}")
        return

    riwayat_selesai = [
        appointment
        for appointment in appointments
        if appointment.status == "Selesai"
    ]

    pasien_terlayani = {
        appointment.patient.id for appointment in riwayat_selesai
    }
    dokter_terlibat = {
        appointment.doctor.id for appointment in riwayat_selesai
    }

    kpi_cards(
        [
            {
                "label": "Kunjungan Selesai",
                "value": len(riwayat_selesai),
                "icon": "check-circle",
                "tone": "teal",
                "hint": "Pemeriksaan tuntas",
            },
            {
                "label": "Pasien Terdaftar",
                "value": len(patients),
                "icon": "users",
                "tone": "blue",
                "hint": "Seluruh rekam medis",
            },
            {
                "label": "Pasien Terlayani",
                "value": len(pasien_terlayani),
                "icon": "user",
                "tone": "violet",
                "hint": "Punya riwayat selesai",
            },
            {
                "label": "Dokter Terlibat",
                "value": len(dokter_terlibat),
                "icon": "stethoscope",
                "tone": "amber",
                "hint": "Menangani kunjungan",
            },
        ]
    )

    if not riwayat_selesai:
        empty_state(
            "file-text",
            "Belum ada kunjungan yang selesai",
            "Riwayat akan muncul setelah dokter atau admin menyimpan hasil "
            "pemeriksaan.",
        )
        return

    with st.container(key="kxcard_history_filter"):
        section_title(
            "Filter Riwayat",
            "Pilih pasien untuk melihat riwayatnya saja",
        )
        opsi_pasien = {"Semua Pasien": None}
        for patient in patients:
            opsi_pasien[f"[{patient.no_rm}] {patient.nama}"] = patient.id

        pilihan = st.selectbox(
            "Pilih pasien",
            options=list(opsi_pasien),
            key="history_patient_select",
        )
        patient_id = opsi_pasien[pilihan]

    with st.container(key="kxcard_history_list"):
        if patient_id is None:
            section_title(
                "Semua Riwayat",
                f"{len(riwayat_selesai)} kunjungan selesai",
            )
            riwayat = sorted(
                riwayat_selesai, key=_urutan_terbaru, reverse=True
            )
        else:
            pasien = next(
                (item for item in patients if item.id == patient_id), None
            )
            # Seluruh janji sudah dimuat; saring di memori agar tidak
            # menambah satu query lagi ke database remote.
            riwayat = sorted(
                [
                    appointment
                    for appointment in riwayat_selesai
                    if appointment.patient.id == patient_id
                ],
                key=_urutan_terbaru,
                reverse=True,
            )

            if pasien is not None and riwayat:
                terakhir = riwayat[0]
                profile_card(
                    pasien.nama,
                    subtitle=f"Nomor rekam medis {pasien.no_rm}",
                    chips=[
                        f"{pasien.hitung_umur()} tahun",
                        pasien.jenis_kelamin,
                        f"{len(riwayat)} kunjungan",
                    ],
                    fields=[
                        (
                            "Kunjungan terakhir",
                            format_hari_tanggal(terakhir.tanggal),
                        ),
                        ("No. telepon", pasien.no_telepon or "-"),
                        ("Alamat", pasien.alamat or "-"),
                    ],
                )
                st.write("")

            section_title(
                "Riwayat Pasien",
                f"{len(riwayat)} kunjungan selesai",
            )

        if not riwayat:
            empty_state(
                "file-text",
                "Belum ada riwayat kunjungan",
                "Pasien ini belum memiliki pemeriksaan yang selesai.",
            )
            return

        timeline([_timeline_item(appointment) for appointment in riwayat])
