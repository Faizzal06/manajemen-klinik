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
from models import Appointment, Patient, PatientAccount
from ui.theme import (
    appointment_cards,
    empty_state,
    format_hari_tanggal,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
    timeline,
)

_FLASH_KEY = "patient_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _show_error(aksi: str, exc: Exception) -> None:
    st.error(f"Gagal {aksi}: {exc}")


def _load_appointments(repo: ClinicRepository, patient_id: int) -> list:
    try:
        return repo.get_appointments_by_patient(patient_id) or []
    except Exception as exc:
        _show_error("memuat janji", exc)
        return []


def _sort_key(appointment) -> tuple[str, str]:
    return (appointment.tanggal, appointment.waktu)


def _jadwal_belum_lewat(appointment) -> bool:
    """True jika tanggal dan waktu janji belum lewat."""
    try:
        jadwal = datetime.fromisoformat(
            f"{appointment.tanggal}T{appointment.waktu}"
        )
    except (TypeError, ValueError):
        return False
    return jadwal >= datetime.now()


def _doctor_name(appointment) -> str:
    doctor = getattr(appointment, "doctor", None)
    return doctor.nama if doctor is not None else "-"


def _appointment_card(appointment) -> dict:
    doctor = getattr(appointment, "doctor", None)
    spesialisasi = doctor.spesialisasi if doctor is not None else "-"
    return {
        "tanggal": appointment.tanggal,
        "waktu": appointment.waktu,
        "judul": _doctor_name(appointment),
        "subjudul": f"Spesialisasi {spesialisasi}",
        "status": appointment.status,
        "catatan": appointment.keluhan or "Tanpa keluhan",
    }


def _timeline_item(appointment) -> dict:
    return {
        "tanggal": (
            f"{format_hari_tanggal(appointment.tanggal)} • "
            f"{appointment.waktu}"
        ),
        "judul": _doctor_name(appointment),
        "subjudul": "Hasil pemeriksaan",
        "status": appointment.status,
        "baris": [
            ("Keluhan", appointment.keluhan or "-"),
            ("Diagnosis", appointment.diagnosis or "-"),
            ("Tindakan", appointment.tindakan or "-"),
        ],
    }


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


def _render_data_diri(patient: Patient) -> None:
    profile_card(
        patient.nama,
        subtitle=f"Nomor rekam medis {patient.no_rm}",
        chips=[
            f"{patient.hitung_umur()} tahun",
            patient.jenis_kelamin,
        ],
        fields=[
            ("Tanggal lahir", format_hari_tanggal(patient.tanggal_lahir)),
            ("No. telepon", patient.no_telepon or "-"),
            ("Alamat", patient.alamat or "-"),
        ],
    )


def _render_booking_tab(repo: ClinicRepository, patient: Patient | None) -> None:
    if patient is None:
        empty_state(
            "alert",
            "Data pasien belum tersedia",
            "Janji belum dapat dibuat karena profil pasien gagal dimuat.",
        )
        return

    try:
        doctors = repo.get_all_doctors() or []
    except Exception as exc:
        _show_error("memuat daftar dokter", exc)
        return

    if not doctors:
        empty_state(
            "stethoscope",
            "Belum ada dokter yang tersedia",
            "Silakan hubungi admin klinik untuk informasi jadwal dokter.",
        )
        return

    opsi_dokter = {dokter.id: dokter for dokter in doctors}
    pilihan_id = st.selectbox(
        "Pilih dokter",
        options=list(opsi_dokter),
        format_func=lambda doctor_id: (
            f"{opsi_dokter[doctor_id].nama} — "
            f"{opsi_dokter[doctor_id].spesialisasi}"
        ),
        key="patient_booking_doctor",
    )
    dokter = opsi_dokter[pilihan_id]
    st.caption(f"Jadwal praktik: {dokter.jadwal_praktik}")

    tanggal = st.date_input(
        "Tanggal",
        value=date.today(),
        min_value=date.today(),
        max_value=date.today() + timedelta(days=BOOKING_DAYS_AHEAD),
        key="patient_booking_date",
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
        "Slot waktu", slot_tersedia, key="patient_booking_time"
    )
    keluhan = st.text_area(
        "Keluhan", height=80, key="patient_booking_complaint"
    )

    if st.button(
        "Simpan Janji Temu",
        type="primary",
        width="stretch",
    ):
        try:
            janji = Appointment(
                appointment_id=None,
                patient=patient,
                doctor=dokter,
                tanggal=tanggal.isoformat(),
                waktu=waktu,
                keluhan=keluhan.strip(),
            )
            repo.create_appointment(janji)
        except AppointmentConflictError as exc:
            st.error(f"Jadwal bentrok: {exc}")
        except Exception as exc:
            _show_error("menyimpan janji", exc)
        else:
            _set_flash(
                f"Janji dengan {dokter.nama} pada "
                f"{tanggal.isoformat()} pukul {waktu} berhasil dibuat."
            )
            st.rerun()


def _render_cancel_section(
    repo: ClinicRepository, appointments: list[Appointment]
) -> None:
    janji_bisa_dibatalkan = [
        appointment
        for appointment in sorted(appointments, key=_sort_key)
        if appointment.status == "Terjadwal"
        and _jadwal_belum_lewat(appointment)
    ]
    if not janji_bisa_dibatalkan:
        st.caption(
            "Tidak ada janji aktif yang belum lewat sehingga tidak ada "
            "janji yang dapat dibatalkan."
        )
        return

    with st.expander("Batalkan Janji"):
        opsi_janji = {
            appointment.id: appointment
            for appointment in janji_bisa_dibatalkan
        }
        pilihan_id = st.selectbox(
            "Pilih janji",
            options=list(opsi_janji),
            format_func=lambda appointment_id: (
                f"{opsi_janji[appointment_id].tanggal} "
                f"{opsi_janji[appointment_id].waktu} — "
                f"{_doctor_name(opsi_janji[appointment_id])}"
            ),
            key="patient_cancel_select",
        )
        pilihan = opsi_janji[pilihan_id]
        appointment_cards([_appointment_card(pilihan)])
        konfirmasi = st.checkbox(
            f"Saya yakin ingin membatalkan janji pada "
            f"{pilihan.tanggal} pukul {pilihan.waktu}.",
            key=f"patient_confirm_cancel_{pilihan.id}",
        )
        if st.button(
            "Batalkan Janji",
            disabled=not konfirmasi,
            key=f"patient_cancel_submit_{pilihan.id}",
            width="stretch",
        ):
            try:
                repo.cancel_appointment(pilihan.id)
            except Exception as exc:
                _show_error("membatalkan janji", exc)
            else:
                _set_flash(
                    f"Janji pada {pilihan.tanggal} pukul "
                    f"{pilihan.waktu} berhasil dibatalkan."
                )
                st.rerun()


def render_patient_dashboard(
    repo: ClinicRepository, account: PatientAccount
) -> None:
    page_header(
        "🏠",
        f"Dashboard Pasien — {account.nama}",
        subtitle="Pantau jadwal, buat janji baru, dan lihat riwayat Anda.",
        eyebrow="Portal Pasien",
    )
    _show_flash()

    try:
        patient = repo.get_patient_by_id(account.patient_id)
    except Exception as exc:
        st.warning(f"Data profil pasien belum dapat dimuat: {exc}")
        patient = None

    appointments = _load_appointments(repo, account.patient_id)
    janji_aktif = [
        appointment
        for appointment in appointments
        if appointment.status == "Terjadwal"
    ]
    kunjungan_selesai = [
        appointment
        for appointment in appointments
        if appointment.status == "Selesai"
    ]

    try:
        jumlah_dokter = len(repo.get_all_doctors() or [])
    except Exception:
        jumlah_dokter = 0

    kpi_cards(
        [
            {
                "label": "Janji Aktif",
                "value": len(janji_aktif),
                "icon": "calendar",
                "tone": "teal",
                "hint": "Menunggu jadwal",
            },
            {
                "label": "Kunjungan Selesai",
                "value": len(kunjungan_selesai),
                "icon": "check-circle",
                "tone": "blue",
                "hint": "Riwayat pemeriksaan",
            },
            {
                "label": "Dokter Tersedia",
                "value": jumlah_dokter,
                "icon": "stethoscope",
                "tone": "amber",
                "hint": "Siap melayani",
            },
        ]
    )

    if patient is not None:
        _render_data_diri(patient)
        st.write("")

    tab_booking, tab_janji, tab_riwayat = st.tabs(
        ["Buat Janji Temu", "Janji Saya", "Riwayat Saya"]
    )

    with tab_booking:
        with st.container(key="kxcard_patient_booking"):
            section_title(
                "Buat Janji Temu",
                "Pilih dokter, tanggal, dan slot yang tersedia",
            )
            _render_booking_tab(repo, patient)

    with tab_janji:
        with st.container(key="kxcard_patient_appts"):
            section_title(
                "Janji Saya",
                f"{len(appointments)} janji tercatat",
            )
            if not appointments:
                empty_state(
                    "calendar",
                    "Belum ada janji temu",
                    "Buat janji baru melalui tab Buat Janji Temu.",
                )
            else:
                appointment_cards(
                    [
                        _appointment_card(appointment)
                        for appointment in sorted(
                            appointments, key=_sort_key
                        )
                    ]
                )
                st.write("")
                _render_cancel_section(repo, appointments)

    with tab_riwayat:
        with st.container(key="kxcard_patient_history"):
            riwayat = sorted(
                kunjungan_selesai,
                key=_sort_key,
                reverse=True,
            )
            section_title(
                "Riwayat Saya",
                f"{len(riwayat)} kunjungan selesai",
            )
            if not riwayat:
                empty_state(
                    "file-text",
                    "Belum ada kunjungan yang selesai",
                    "Riwayat akan muncul setelah dokter menyimpan hasil "
                    "pemeriksaan.",
                )
            else:
                timeline(
                    [_timeline_item(appointment) for appointment in riwayat]
                )
