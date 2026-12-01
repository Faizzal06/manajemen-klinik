from datetime import date, datetime, time, timedelta

import streamlit as st

from config import (
    BOOKING_DAYS_AHEAD,
    CLINIC_CLOSE_HOUR,
    CLINIC_OPEN_HOUR,
    SLOT_INTERVAL_MINUTES,
)
from database import ClinicRepository
from exceptions import AppointmentConflictError
from models import Appointment, Doctor, Patient
from ui.theme import (
    appointment_cards,
    empty_state,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
)

_FLASH_KEY = "appointments_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _show_error(aksi: str, exc: Exception) -> None:
    st.error(f"Gagal {aksi}: {exc}")


def _slot_waktu(tanggal: date | None = None) -> list[str]:
    """Membuat daftar slot waktu praktik dari konfigurasi klinik.

    Jika ``tanggal`` adalah hari ini, slot yang sudah lewat tidak
    ditampilkan agar pasien tidak membuat janji di masa lalu.
    """
    slot = []
    saat_ini = datetime.combine(date.today(), time(CLINIC_OPEN_HOUR, 0))
    batas = datetime.combine(date.today(), time(CLINIC_CLOSE_HOUR, 0))
    while saat_ini < batas:
        slot.append(saat_ini.strftime("%H:%M"))
        saat_ini += timedelta(minutes=SLOT_INTERVAL_MINUTES)

    if tanggal == date.today():
        sekarang = datetime.now().strftime("%H:%M")
        slot = [waktu for waktu in slot if waktu > sekarang]
    return slot


def _patient_label(patient: Patient) -> str:
    return f"[{patient.no_rm}] {patient.nama}"


def _doctor_label(doctor: Doctor) -> str:
    return f"{doctor.nama} — {doctor.spesialisasi}"


def _appointment_label(appointment: Appointment) -> str:
    return (
        f"{appointment.tanggal} {appointment.waktu} — "
        f"{appointment.patient.nama} dengan {appointment.doctor.nama} "
        f"({appointment.status})"
    )


def _appointment_rows(appointments: list[Appointment]) -> list[dict]:
    return [
        {
            "Tanggal": appointment.tanggal,
            "Waktu": appointment.waktu,
            "Pasien": appointment.patient.nama,
            "No. RM": appointment.patient.no_rm,
            "Dokter": appointment.doctor.nama,
            "Spesialisasi": appointment.doctor.spesialisasi,
            "Keluhan": appointment.keluhan or "-",
            "Diagnosis": appointment.diagnosis or "-",
            "Tindakan": appointment.tindakan or "-",
            "Status": appointment.status,
        }
        for appointment in appointments
    ]


def _appointment_preview(appointment: Appointment) -> dict:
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


def _render_appointment_list(appointments: list[Appointment]) -> None:
    if not appointments:
        empty_state(
            "calendar",
            "Belum ada janji temu",
            "Janji yang dibuat pasien atau admin akan tampil di sini.",
        )
        return

    daftar_tanggal = ["Semua"] + sorted(
        {appointment.tanggal for appointment in appointments}, reverse=True
    )
    daftar_status = ["Semua", "Terjadwal", "Selesai", "Dibatalkan"]

    kolom_tanggal, kolom_status, kolom_info = st.columns([1, 1, 1.2])
    filter_tanggal = kolom_tanggal.selectbox(
        "Filter tanggal", daftar_tanggal, key="admin_appointment_date"
    )
    filter_status = kolom_status.selectbox(
        "Filter status", daftar_status, key="admin_appointment_status"
    )

    hasil = [
        appointment
        for appointment in appointments
        if (filter_tanggal == "Semua" or appointment.tanggal == filter_tanggal)
        and (filter_status == "Semua" or appointment.status == filter_status)
    ]
    kolom_info.caption(f"Menampilkan {len(hasil)} dari {len(appointments)} janji.")

    if not hasil:
        empty_state(
            "search",
            "Tidak ada janji yang sesuai filter",
            "Ubah tanggal atau status untuk melihat janji lainnya.",
        )
        return

    st.dataframe(
        _appointment_rows(hasil),
        width="stretch",
        hide_index=True,
    )


def _render_booking_form(repo: ClinicRepository) -> None:
    with st.expander("➕ Buat Janji Temu", expanded=False):
        try:
            patients = repo.get_all_patients() or []
            doctors = repo.get_all_doctors() or []
        except Exception as exc:
            _show_error("memuat data pasien/dokter", exc)
            return

        if not patients:
            empty_state(
                "users",
                "Belum ada data pasien",
                "Tambahkan pasien terlebih dahulu melalui menu Manajemen "
                "Pasien.",
            )
            return
        if not doctors:
            empty_state(
                "stethoscope",
                "Belum ada data dokter",
                "Tambahkan dokter terlebih dahulu melalui menu Manajemen "
                "Dokter.",
            )
            return

        opsi_pasien = {patient.id: patient for patient in patients}
        opsi_dokter = {doctor.id: doctor for doctor in doctors}

        pilihan_pasien_id = st.selectbox(
            "Pasien *",
            options=list(opsi_pasien),
            format_func=lambda patient_id: _patient_label(
                opsi_pasien[patient_id]
            ),
            key="admin_booking_patient",
        )
        pilihan_dokter_id = st.selectbox(
            "Dokter *",
            options=list(opsi_dokter),
            format_func=lambda doctor_id: _doctor_label(
                opsi_dokter[doctor_id]
            ),
            key="admin_booking_doctor",
        )
        pasien = opsi_pasien[pilihan_pasien_id]
        dokter = opsi_dokter[pilihan_dokter_id]
        st.caption(f"Jadwal praktik: {dokter.jadwal_praktik}")

        tanggal = st.date_input(
            "Tanggal *",
            value=date.today(),
            min_value=date.today(),
            max_value=date.today() + timedelta(days=BOOKING_DAYS_AHEAD),
            key="admin_booking_date",
        )

        try:
            waktu_terisi = set(
                repo.get_booked_times(dokter.id, tanggal.isoformat()) or []
            )
        except Exception as exc:
            _show_error("memuat slot waktu", exc)
            waktu_terisi = set()

        slot_tersedia = [
            slot for slot in _slot_waktu(tanggal) if slot not in waktu_terisi
        ]
        if not slot_tersedia:
            st.warning(
                "Tidak ada slot waktu tersedia pada tanggal ini. "
                "Slot mungkin sudah lewat atau sudah terisi."
            )
            return

        waktu = st.selectbox(
            "Slot waktu *", slot_tersedia, key="admin_booking_time"
        )
        keluhan = st.text_area(
            "Keluhan", height=80, key="admin_booking_complaint"
        )

        if st.button(
            "Simpan Janji Temu",
            type="primary",
            key="admin_booking_submit",
            width="stretch",
        ):
            try:
                janji = Appointment(
                    appointment_id=None,
                    patient=pasien,
                    doctor=dokter,
                    tanggal=tanggal.isoformat(),
                    waktu=waktu,
                    keluhan=keluhan,
                )
                repo.create_appointment(janji)
            except AppointmentConflictError as exc:
                st.error(f"Jadwal bentrok: {exc}")
            except Exception as exc:
                _show_error("menyimpan janji", exc)
            else:
                _set_flash(
                    f"Janji {pasien.nama} dengan {dokter.nama} pada "
                    f"{tanggal.isoformat()} pukul {waktu} berhasil dibuat."
                )
                st.rerun()


def _render_cancel_form(
    repo: ClinicRepository, appointments: list[Appointment]
) -> None:
    with st.expander("❌ Batalkan Janji Temu", expanded=False):
        terjadwal = [
            appointment
            for appointment in appointments
            if appointment.status == "Terjadwal"
        ]
        if not terjadwal:
            empty_state(
                "check-circle",
                "Tidak ada janji yang dapat dibatalkan",
                "Hanya janji berstatus Terjadwal yang bisa dibatalkan.",
            )
            return

        opsi_janji = {appointment.id: appointment for appointment in terjadwal}
        pilihan_id = st.selectbox(
            "Pilih janji",
            options=list(opsi_janji),
            format_func=lambda appointment_id: _appointment_label(
                opsi_janji[appointment_id]
            ),
            key="admin_cancel_select",
        )
        pilihan = opsi_janji[pilihan_id]
        appointment_cards([_appointment_preview(pilihan)])

        konfirmasi = st.checkbox(
            f"Saya yakin ingin membatalkan janji {pilihan.patient.nama}.",
            key=f"admin_confirm_cancel_{pilihan.id}",
        )
        if st.button(
            "Batalkan Janji",
            disabled=not konfirmasi,
            key=f"admin_cancel_submit_{pilihan.id}",
            width="stretch",
        ):
            try:
                repo.cancel_appointment(pilihan.id)
            except Exception as exc:
                _show_error("membatalkan janji", exc)
            else:
                _set_flash(
                    f"Janji {pilihan.patient.nama} pada "
                    f"{pilihan.tanggal} pukul {pilihan.waktu} dibatalkan."
                )
                st.rerun()


def _render_examination_form(
    repo: ClinicRepository, appointments: list[Appointment]
) -> None:
    section_title(
        "Input Hasil Pemeriksaan",
        "Diagnosis dan tindakan akan menyelesaikan janji",
    )
    terjadwal = [
        appointment
        for appointment in appointments
        if appointment.status == "Terjadwal"
    ]
    if not terjadwal:
        empty_state(
            "check-circle",
            "Tidak ada janji yang menunggu pemeriksaan",
            "Semua janji sudah selesai atau dibatalkan.",
        )
        return

    opsi_janji = {appointment.id: appointment for appointment in terjadwal}
    pilihan_id = st.selectbox(
        "Pilih janji",
        options=list(opsi_janji),
        format_func=lambda appointment_id: _appointment_label(
            opsi_janji[appointment_id]
        ),
        key="admin_examination_select",
    )
    pilihan = opsi_janji[pilihan_id]

    profile_card(
        pilihan.patient.nama,
        subtitle=f"No. rekam medis {pilihan.patient.no_rm}",
        chips=[pilihan.status],
        fields=[
            ("Jadwal", f"{pilihan.tanggal} pukul {pilihan.waktu}"),
            ("Dokter", pilihan.doctor.nama),
            ("Keluhan", pilihan.keluhan or "-"),
        ],
    )
    st.write("")

    with st.form(f"form_pemeriksaan_admin_{pilihan.id}"):
        diagnosis = st.text_area(
            "Diagnosis *",
            height=100,
            key=f"admin_diagnosis_{pilihan.id}",
        )
        tindakan = st.text_area(
            "Tindakan *",
            height=100,
            key=f"admin_tindakan_{pilihan.id}",
        )
        submitted = st.form_submit_button(
            "Simpan Hasil Pemeriksaan", type="primary", width="stretch"
        )

    if not submitted:
        return

    try:
        repo.update_examination(pilihan.id, diagnosis, tindakan)
    except Exception as exc:
        _show_error("menyimpan hasil pemeriksaan", exc)
    else:
        _set_flash(
            f"Hasil pemeriksaan {pilihan.patient.nama} berhasil disimpan."
        )
        st.rerun()


def render_appointments_page(repo: ClinicRepository) -> None:
    page_header(
        "📅",
        "Janji Temu & Pemeriksaan",
        subtitle=(
            "Admin dapat membuat janji untuk pasien mana pun, membatalkan "
            "janji, serta mengisi hasil pemeriksaan."
        ),
        eyebrow="Operasional",
    )
    _show_flash()

    try:
        appointments = repo.get_all_appointments() or []
    except Exception as exc:
        _show_error("memuat janji temu", exc)
        return

    jumlah_terjadwal = sum(
        1 for appointment in appointments if appointment.status == "Terjadwal"
    )
    jumlah_selesai = sum(
        1 for appointment in appointments if appointment.status == "Selesai"
    )
    jumlah_dibatalkan = sum(
        1 for appointment in appointments if appointment.status == "Dibatalkan"
    )

    kpi_cards(
        [
            {
                "label": "Total Janji",
                "value": len(appointments),
                "icon": "calendar",
                "tone": "teal",
                "hint": "Seluruh riwayat janji",
            },
            {
                "label": "Terjadwal",
                "value": jumlah_terjadwal,
                "icon": "clock",
                "tone": "blue",
                "hint": "Menunggu pemeriksaan",
            },
            {
                "label": "Selesai",
                "value": jumlah_selesai,
                "icon": "check-circle",
                "tone": "teal",
                "hint": "Pemeriksaan tuntas",
            },
            {
                "label": "Dibatalkan",
                "value": jumlah_dibatalkan,
                "icon": "x-circle",
                "tone": "rose",
                "hint": "Tidak dilanjutkan",
            },
        ]
    )

    tab_janji, tab_pemeriksaan = st.tabs(
        ["Janji Temu", "Hasil Pemeriksaan"]
    )

    with tab_janji:
        with st.container(key="kxcard_appt_list"):
            section_title(
                "Daftar Janji Temu",
                "Gunakan filter untuk mempersempit data",
            )
            _render_appointment_list(appointments)

        _render_booking_form(repo)
        _render_cancel_form(repo, appointments)

    with tab_pemeriksaan:
        _render_examination_form(repo, appointments)
