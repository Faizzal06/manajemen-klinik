from datetime import date

import streamlit as st

from database import ClinicRepository
from exceptions import UnauthorizedActionError
from models import DoctorAccount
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

_FLASH_KEY = "doctor_portal_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _load_appointments(repo: ClinicRepository, doctor_id: int) -> list:
    try:
        return repo.get_appointments_by_doctor(doctor_id) or []
    except Exception as exc:
        st.error(f"Gagal memuat janji dokter: {exc}")
        return []


def _sort_key(appointment) -> tuple[str, str]:
    return (appointment.tanggal, appointment.waktu)


def _patient_name(appointment) -> str:
    patient = getattr(appointment, "patient", None)
    return patient.nama if patient is not None else "-"


def _format_appointment_label(appointment) -> str:
    return (
        f"{appointment.tanggal} {appointment.waktu} — "
        f"{_patient_name(appointment)} ({appointment.status})"
    )


def _appointment_rows(appointments: list) -> list[dict]:
    return [
        {
            "Tanggal": appointment.tanggal,
            "Waktu": appointment.waktu,
            "Pasien": _patient_name(appointment),
            "Keluhan": appointment.keluhan or "-",
            "Diagnosis": appointment.diagnosis or "-",
            "Tindakan": appointment.tindakan or "-",
            "Status": appointment.status,
        }
        for appointment in appointments
    ]


def _appointment_card(appointment) -> dict:
    patient = getattr(appointment, "patient", None)
    no_rm = patient.no_rm if patient is not None else "-"
    return {
        "tanggal": appointment.tanggal,
        "waktu": appointment.waktu,
        "judul": _patient_name(appointment),
        "subjudul": "Pemeriksaan pasien",
        "status": appointment.status,
        "catatan": appointment.keluhan or "Tanpa keluhan",
        "meta": [f"No. RM {no_rm}"],
    }


def _timeline_item(appointment) -> dict:
    return {
        "tanggal": (
            f"{format_hari_tanggal(appointment.tanggal)} • "
            f"{appointment.waktu}"
        ),
        "judul": _patient_name(appointment),
        "subjudul": appointment.diagnosis or "Pemeriksaan selesai",
        "status": appointment.status,
        "baris": [
            ("Keluhan", appointment.keluhan or "-"),
            ("Diagnosis", appointment.diagnosis or "-"),
            ("Tindakan", appointment.tindakan or "-"),
        ],
    }


def render_doctor_dashboard(
    repo: ClinicRepository, account: DoctorAccount
) -> None:
    page_header(
        "🏠",
        f"Dashboard Dokter — {account.nama}",
        subtitle="Ringkasan antrean dan aktivitas pemeriksaan Anda.",
        eyebrow="Portal Dokter",
    )

    try:
        dokter = repo.get_doctor_by_id(account.doctor_id)
    except Exception as exc:
        st.warning(f"Data profil dokter belum dapat dimuat: {exc}")
        dokter = None

    appointments = _load_appointments(repo, account.doctor_id)
    hari_ini = date.today().isoformat()
    janji_hari_ini = sorted(
        [
            appointment
            for appointment in appointments
            if appointment.tanggal == hari_ini
            and appointment.status != "Dibatalkan"
        ],
        key=_sort_key,
    )
    menunggu = sorted(
        [
            appointment
            for appointment in appointments
            if appointment.status == "Terjadwal"
        ],
        key=_sort_key,
    )
    selesai = [
        appointment
        for appointment in appointments
        if appointment.status == "Selesai"
    ]

    kpi_cards(
        [
            {
                "label": "Janji Hari Ini",
                "value": len(janji_hari_ini),
                "icon": "calendar-check",
                "tone": "teal",
                "hint": "Tidak termasuk batal",
            },
            {
                "label": "Menunggu Periksa",
                "value": len(menunggu),
                "icon": "clock",
                "tone": "amber",
                "hint": "Status Terjadwal",
            },
            {
                "label": "Pemeriksaan Selesai",
                "value": len(selesai),
                "icon": "check-circle",
                "tone": "blue",
                "hint": "Total riwayat Anda",
            },
        ]
    )

    if dokter is not None:
        profile_card(
            dokter.nama,
            subtitle=f"Spesialisasi {dokter.spesialisasi}",
            chips=[dokter.spesialisasi],
            fields=[
                ("Jadwal praktik", dokter.jadwal_praktik),
                ("No. telepon", dokter.no_telepon or "-"),
                ("Alamat", dokter.alamat or "-"),
            ],
        )
        st.write("")

    with st.container(key="kxcard_doctor_today"):
        section_title(
            "Jadwal Hari Ini",
            f"{len(janji_hari_ini)} janji tercatat",
        )
        if not janji_hari_ini:
            empty_state(
                "calendar",
                "Tidak ada janji pemeriksaan hari ini",
                "Antrean pasien untuk hari ini akan tampil di sini.",
            )
        else:
            appointment_cards(
                [_appointment_card(janji) for janji in janji_hari_ini]
            )

    with st.container(key="kxcard_doctor_queue"):
        section_title(
            "Antrean Menunggu",
            "Diurutkan dari jadwal terdekat",
        )
        if not menunggu:
            empty_state(
                "check-circle",
                "Tidak ada antrean menunggu",
                "Semua janji sudah selesai atau dibatalkan.",
            )
        else:
            appointment_cards(
                [_appointment_card(janji) for janji in menunggu[:6]]
            )


def render_doctor_appointments_page(
    repo: ClinicRepository, account: DoctorAccount
) -> None:
    page_header(
        "📅",
        "Janji Saya",
        subtitle=(
            "Daftar janji yang ditangani oleh dokter yang sedang login. "
            "Gunakan menu Pemeriksaan untuk mengisi hasil pemeriksaan."
        ),
        eyebrow="Portal Dokter",
    )
    _show_flash()

    appointments = _load_appointments(repo, account.doctor_id)
    if not appointments:
        empty_state(
            "calendar",
            "Belum ada janji untuk dokter ini",
            "Janji yang dibuat pasien atau admin akan tampil di sini.",
        )
        return

    appointments = sorted(appointments, key=_sort_key)
    daftar_tanggal = ["Semua"] + sorted(
        {appointment.tanggal for appointment in appointments}, reverse=True
    )
    daftar_status = ["Semua", "Terjadwal", "Selesai", "Dibatalkan"]

    with st.container(key="kxcard_doctor_appts"):
        section_title(
            "Daftar Janji",
            "Filter berdasarkan tanggal dan status",
        )
        kolom_tanggal, kolom_status, kolom_info = st.columns([1, 1, 1.1])
        filter_tanggal = kolom_tanggal.selectbox(
            "Filter tanggal", daftar_tanggal
        )
        filter_status = kolom_status.selectbox("Filter status", daftar_status)

        hasil_filter = [
            appointment
            for appointment in appointments
            if (
                filter_tanggal == "Semua"
                or appointment.tanggal == filter_tanggal
            )
            and (
                filter_status == "Semua"
                or appointment.status == filter_status
            )
        ]

        if not hasil_filter:
            empty_state(
                "search",
                "Tidak ada janji yang sesuai filter",
                "Ubah tanggal atau status untuk melihat janji lainnya.",
            )
            return

        kolom_info.caption(
            f"Menampilkan {len(hasil_filter)} dari {len(appointments)} janji."
        )
        st.dataframe(
            _appointment_rows(hasil_filter),
            width="stretch",
            hide_index=True,
        )

    with st.container(key="kxcard_doctor_detail"):
        section_title("Detail Janji", "Pilih janji untuk melihat detail")
        opsi_janji = {
            appointment.id: appointment for appointment in hasil_filter
        }
        pilihan_id = st.selectbox(
            "Pilih janji",
            options=list(opsi_janji),
            format_func=lambda appointment_id: _format_appointment_label(
                opsi_janji[appointment_id]
            ),
            key="doctor_appointment_detail",
        )
        pilihan = opsi_janji[pilihan_id]
        appointment_cards([_appointment_card(pilihan)])

        if pilihan.diagnosis or pilihan.tindakan:
            st.caption(
                f"Diagnosis: {pilihan.diagnosis or '-'} • "
                f"Tindakan: {pilihan.tindakan or '-'}"
            )

        if pilihan.status != "Terjadwal":
            st.caption(
                "Hanya janji berstatus Terjadwal yang dapat diperiksa atau "
                "dibatalkan."
            )
            return

        if st.button(
            "Pilih untuk Pemeriksaan",
            type="primary",
            key=f"doctor_select_exam_{pilihan.id}",
            width="stretch",
        ):
            st.session_state["selected_appointment_id"] = pilihan.id
            st.success(
                "Janji dipilih. Buka menu **Pemeriksaan** untuk mengisi "
                "diagnosis dan tindakan."
            )

    with st.expander("Batalkan janji"):
        st.warning("Janji yang dibatalkan tidak dapat dikembalikan.")
        konfirmasi = st.checkbox(
            f"Saya yakin ingin membatalkan janji {pilihan.patient.nama}.",
            key=f"doctor_confirm_cancel_{pilihan.id}",
        )
        if st.button(
            "Batalkan Janji",
            disabled=not konfirmasi,
            key=f"doctor_cancel_{pilihan.id}",
            width="stretch",
        ):
            try:
                repo.cancel_appointment(pilihan.id)
            except Exception as exc:
                st.error(f"Gagal membatalkan janji: {exc}")
            else:
                st.session_state.pop("selected_appointment_id", None)
                _set_flash(
                    f"Janji {pilihan.patient.nama} pada "
                    f"{pilihan.tanggal} pukul {pilihan.waktu} dibatalkan."
                )
                st.rerun()


def render_doctor_history_page(
    repo: ClinicRepository, account: DoctorAccount
) -> None:
    page_header(
        "📋",
        "Riwayat Pasien",
        subtitle=(
            "Riwayat pemeriksaan pasien yang pernah ditangani oleh dokter "
            "ini."
        ),
        eyebrow="Portal Dokter",
    )

    appointments = _load_appointments(repo, account.doctor_id)
    riwayat_selesai = [
        appointment
        for appointment in appointments
        if appointment.status == "Selesai"
    ]

    pasien_unik: dict[int, object] = {}
    for appointment in riwayat_selesai:
        patient = getattr(appointment, "patient", None)
        if patient is not None:
            pasien_unik[patient.id] = patient

    if not pasien_unik:
        empty_state(
            "file-text",
            "Belum ada pasien dengan pemeriksaan selesai",
            "Riwayat akan muncul setelah Anda menyimpan hasil pemeriksaan.",
        )
        return

    kpi_cards(
        [
            {
                "label": "Pasien Ditangani",
                "value": len(pasien_unik),
                "icon": "users",
                "tone": "teal",
                "hint": "Pasien unik",
            },
            {
                "label": "Pemeriksaan Selesai",
                "value": len(riwayat_selesai),
                "icon": "check-circle",
                "tone": "blue",
                "hint": "Total kunjungan",
            },
        ]
    )

    with st.container(key="kxcard_doctor_history"):
        section_title(
            "Riwayat Pasien",
            "Pilih pasien untuk melihat seluruh kunjungannya",
        )
        pilihan_id = st.selectbox(
            "Pilih pasien",
            options=list(pasien_unik),
            format_func=lambda patient_id: (
                f"{pasien_unik[patient_id].nama} "
                f"({pasien_unik[patient_id].no_rm})"
            ),
            key="doctor_history_patient",
        )
        pilihan_pasien = pasien_unik[pilihan_id]

        riwayat_pasien = sorted(
            [
                appointment
                for appointment in riwayat_selesai
                if getattr(appointment, "patient", None) is not None
                and appointment.patient.id == pilihan_pasien.id
            ],
            key=_sort_key,
            reverse=True,
        )

        profile_card(
            pilihan_pasien.nama,
            subtitle=f"Nomor rekam medis {pilihan_pasien.no_rm}",
            chips=[
                f"{pilihan_pasien.hitung_umur()} tahun",
                pilihan_pasien.jenis_kelamin,
                f"{len(riwayat_pasien)} kunjungan",
            ],
            fields=[
                (
                    "Kunjungan terakhir",
                    format_hari_tanggal(riwayat_pasien[0].tanggal),
                ),
                ("No. telepon", pilihan_pasien.no_telepon or "-"),
                ("Alamat", pilihan_pasien.alamat or "-"),
            ],
        )
        st.write("")
        timeline(
            [_timeline_item(appointment) for appointment in riwayat_pasien]
        )


def render_examination_page(
    repo: ClinicRepository, account: DoctorAccount
) -> None:
    page_header(
        "🩺",
        "Pemeriksaan",
        subtitle=(
            "Pilih janji milik Anda yang masih berstatus Terjadwal, lalu isi "
            "diagnosis dan tindakan. Status janji akan berubah menjadi "
            "Selesai."
        ),
        eyebrow="Portal Dokter",
    )
    _show_flash()

    try:
        appointments = repo.get_appointments_by_doctor(account.doctor_id) or []
    except Exception as exc:
        st.error(f"Gagal memuat janji dokter: {exc}")
        return

    terjadwal = sorted(
        [
            appointment
            for appointment in appointments
            if appointment.status == "Terjadwal"
        ],
        key=_sort_key,
    )
    if not terjadwal:
        empty_state(
            "check-circle",
            "Tidak ada janji yang dapat diperiksa",
            "Semua janji sudah selesai atau tidak ada janji berstatus "
            "Terjadwal saat ini.",
        )
        return

    opsi_janji = {appointment.id: appointment for appointment in terjadwal}
    daftar_id = list(opsi_janji)
    selected_id = st.session_state.get("selected_appointment_id")
    default_index = (
        daftar_id.index(selected_id) if selected_id in daftar_id else 0
    )

    with st.container(key="kxcard_examination"):
        section_title(
            "Formulir Pemeriksaan",
            "Diagnosis dan tindakan wajib diisi",
        )
        pilihan_id = st.selectbox(
            "Pilih janji",
            options=daftar_id,
            index=default_index,
            format_func=lambda appointment_id: _format_appointment_label(
                opsi_janji[appointment_id]
            ),
            key="examination_appointment_select",
        )
        pilihan = opsi_janji[pilihan_id]

        profile_card(
            _patient_name(pilihan),
            subtitle=(
                f"No. rekam medis {pilihan.patient.no_rm} • "
                f"{pilihan.tanggal} pukul {pilihan.waktu}"
            ),
            chips=[pilihan.status, pilihan.doctor.spesialisasi],
            fields=[
                ("Dokter", pilihan.doctor.nama),
                ("Keluhan", pilihan.keluhan or "-"),
            ],
        )
        st.write("")

        with st.form(f"form_pemeriksaan_dokter_{pilihan.id}"):
            diagnosis = st.text_area(
                "Diagnosis *",
                height=100,
                key=f"examination_diagnosis_{pilihan.id}",
            )
            tindakan = st.text_area(
                "Tindakan *",
                height=100,
                key=f"examination_tindakan_{pilihan.id}",
            )
            submitted = st.form_submit_button(
                "Simpan Hasil Pemeriksaan",
                type="primary",
                width="stretch",
            )

    if not submitted:
        return

    try:
        if getattr(pilihan.doctor, "id", None) != account.doctor_id:
            raise UnauthorizedActionError(
                "Janji ini bukan milik dokter yang sedang login."
            )
        repo.update_examination(pilihan.id, diagnosis, tindakan)
    except Exception as exc:
        st.error(f"Gagal menyimpan hasil pemeriksaan: {exc}")
    else:
        st.session_state.pop("selected_appointment_id", None)
        _set_flash(
            f"Hasil pemeriksaan {pilihan.patient.nama} berhasil disimpan."
        )
        st.rerun()
