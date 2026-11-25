import streamlit as st

from database import ClinicRepository
from models import Appointment


def _appointment_rows(appointments: list[Appointment]) -> list[dict]:
    return [
        {
            "Tanggal": appointment.tanggal,
            "Waktu": appointment.waktu,
            "Pasien": appointment.patient.nama,
            "No. RM": appointment.patient.no_rm,
            "Dokter": appointment.doctor.nama,
            "Keluhan": appointment.keluhan or "-",
            "Diagnosis": appointment.diagnosis or "-",
            "Tindakan": appointment.tindakan or "-",
        }
        for appointment in appointments
    ]


def render_history_page(repo: ClinicRepository) -> None:
    st.header("📋 Riwayat Kunjungan Pasien")
    st.caption(
        "Riwayat kunjungan berisi janji yang sudah selesai diperiksa, "
        "lengkap dengan diagnosis dan tindakan."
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

    kolom_total, kolom_pasien = st.columns(2)
    kolom_total.metric("Total Kunjungan Selesai", len(riwayat_selesai))
    kolom_pasien.metric("Pasien Terdaftar", len(patients))

    if not riwayat_selesai:
        st.info("Belum ada kunjungan yang selesai.")
        return

    opsi_pasien = {"Semua Pasien": None}
    for patient in patients:
        opsi_pasien[f"[{patient.no_rm}] {patient.nama}"] = patient.id

    pilihan = st.selectbox(
        "Pilih pasien",
        options=list(opsi_pasien),
        key="history_patient_select",
    )
    patient_id = opsi_pasien[pilihan]

    if patient_id is None:
        riwayat = sorted(
            riwayat_selesai,
            key=lambda appointment: (
                appointment.tanggal,
                appointment.waktu,
                appointment.id,
            ),
            reverse=True,
        )
    else:
        try:
            riwayat = repo.get_patient_history(patient_id) or []
        except Exception as exc:
            st.error(f"Gagal memuat riwayat pasien: {exc}")
            return

    if not riwayat:
        st.info("Pasien ini belum memiliki riwayat kunjungan yang selesai.")
        return

    st.dataframe(
        _appointment_rows(riwayat),
        use_container_width=True,
        hide_index=True,
    )
