from datetime import date

import streamlit as st

from database import ClinicRepository
from models import Patient
from ui.forms import tanggal_lahir_input
from ui.theme import (
    empty_state,
    format_tanggal,
    kpi_cards,
    page_header,
    profile_card,
    section_title,
)

_FLASH_KEY = "patients_flash"


def _show_flash() -> None:
    message = st.session_state.pop(_FLASH_KEY, None)
    if message:
        st.success(message)


def _set_flash(message: str) -> None:
    st.session_state[_FLASH_KEY] = message


def _patient_label(patient: Patient) -> str:
    return f"[{patient.no_rm}] {patient.nama}"


def _show_error(aksi: str, exc: Exception) -> None:
    st.error(f"Gagal {aksi}: {exc}")


def _parse_tanggal(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _nomor_rekam_berikutnya(patients: list[Patient]) -> str:
    """Menghitung nomor RM berikutnya dari daftar yang sudah dimuat."""
    tertinggi = 0
    for pasien in patients:
        try:
            tertinggi = max(tertinggi, int(pasien.no_rm[3:]))
        except (TypeError, ValueError):
            continue
    return f"RM-{tertinggi + 1:04d}"


def _render_add_form(repo: ClinicRepository, patients: list[Patient]) -> None:
    no_rm = _nomor_rekam_berikutnya(patients)

    with st.form("form_tambah_pasien", clear_on_submit=True):
        st.text_input("No. Rekam Medis", value=no_rm, disabled=True)
        nama = st.text_input("Nama lengkap *")
        kolom_kiri, kolom_kanan = st.columns(2)
        no_telepon = kolom_kiri.text_input("No. Telepon")
        jenis_kelamin = kolom_kanan.selectbox(
            "Jenis kelamin *", ["Laki-laki", "Perempuan"]
        )
        tanggal_lahir = tanggal_lahir_input("tambah_pasien")
        alamat = st.text_area("Alamat", height=80)
        submitted = st.form_submit_button(
            "Simpan Pasien", type="primary", width="stretch"
        )

    if not submitted:
        return

    if not nama.strip():
        st.error("Nama pasien wajib diisi.")
        return
    if tanggal_lahir is None:
        st.error("Tanggal lahir wajib diisi dengan tanggal yang valid.")
        return

    try:
        pasien = Patient(
            patient_id=None,
            no_rm=no_rm,
            nama=nama.strip(),
            alamat=alamat.strip(),
            no_telepon=no_telepon.strip(),
            tanggal_lahir=tanggal_lahir.isoformat(),
            jenis_kelamin=jenis_kelamin,
        )
        repo.add_patient(pasien)
    except Exception as exc:
        _show_error("menyimpan pasien", exc)
    else:
        _set_flash(f"Data pasien {pasien.nama} berhasil disimpan.")
        st.rerun()


def _render_edit_and_delete(
    repo: ClinicRepository, patients: list[Patient]
) -> None:
    opsi_pasien = {pasien.id: pasien for pasien in patients}
    pilihan_id = st.selectbox(
        "Pilih pasien",
        options=list(opsi_pasien),
        format_func=lambda patient_id: _patient_label(opsi_pasien[patient_id]),
        key="patient_edit_select",
    )
    pilihan = opsi_pasien[pilihan_id]

    profile_card(
        pilihan.nama,
        subtitle=f"Nomor rekam medis {pilihan.no_rm}",
        chips=[
            f"{pilihan.hitung_umur()} tahun",
            pilihan.jenis_kelamin,
        ],
        fields=[
            ("Tanggal lahir", format_tanggal(pilihan.tanggal_lahir)),
            ("No. telepon", pilihan.no_telepon or "-"),
            ("Alamat", pilihan.alamat or "-"),
        ],
    )
    st.write("")

    with st.form(f"form_edit_pasien_{pilihan.id}"):
        st.text_input("No. Rekam Medis", value=pilihan.no_rm, disabled=True)
        nama = st.text_input("Nama lengkap *", value=pilihan.nama)
        kolom_kiri, kolom_kanan = st.columns(2)
        no_telepon = kolom_kiri.text_input(
            "No. Telepon", value=pilihan.no_telepon
        )
        jenis_kelamin = kolom_kanan.selectbox(
            "Jenis kelamin *",
            ["Laki-laki", "Perempuan"],
            index=0 if pilihan.jenis_kelamin == "Laki-laki" else 1,
        )
        tanggal_lahir = tanggal_lahir_input(
            f"edit_pasien_{pilihan.id}",
            _parse_tanggal(pilihan.tanggal_lahir),
        )
        alamat = st.text_area("Alamat", value=pilihan.alamat, height=80)
        submitted = st.form_submit_button(
            "Simpan Perubahan", type="primary", width="stretch"
        )

    if submitted:
        if not nama.strip():
            st.error("Nama pasien wajib diisi.")
        elif tanggal_lahir is None:
            st.error("Tanggal lahir wajib diisi dengan tanggal yang valid.")
        else:
            try:
                pasien = Patient(
                    patient_id=pilihan.id,
                    no_rm=pilihan.no_rm,
                    nama=nama.strip(),
                    alamat=alamat.strip(),
                    no_telepon=no_telepon.strip(),
                    tanggal_lahir=tanggal_lahir.isoformat(),
                    jenis_kelamin=jenis_kelamin,
                )
                repo.update_patient(pasien)
            except Exception as exc:
                _show_error("memperbarui pasien", exc)
            else:
                _set_flash(f"Data pasien {pasien.nama} berhasil diperbarui.")
                st.rerun()

    st.divider()
    with st.expander("Hapus pasien"):
        st.warning(
            "Menghapus data pasien juga menghapus akun login dan seluruh "
            "janji pemeriksaan yang terkait."
        )
        konfirmasi = st.checkbox(
            f"Saya yakin ingin menghapus {pilihan.nama}.",
            key=f"confirm_delete_patient_{pilihan.id}",
        )
        if st.button(
            "Hapus Pasien",
            disabled=not konfirmasi,
            key=f"delete_patient_{pilihan.id}",
        ):
            try:
                repo.delete_patient(pilihan.id)
            except Exception as exc:
                _show_error("menghapus pasien", exc)
            else:
                _set_flash(f"Data pasien {pilihan.nama} berhasil dihapus.")
                st.rerun()


def _render_patient_table(patients: list[Patient], hasil: list[Patient]) -> None:
    if not hasil:
        empty_state(
            "search",
            "Tidak ada data pasien yang cocok",
            "Coba kata kunci lain atau tambahkan pasien baru melalui tab "
            "Tambah Pasien.",
        )
        return

    st.caption(f"Menampilkan {len(hasil)} dari {len(patients)} pasien.")
    st.dataframe(
        [
            {
                "No. RM": pasien.no_rm,
                "Nama": pasien.nama,
                "Jenis Kelamin": pasien.jenis_kelamin,
                "Tanggal Lahir": format_tanggal(pasien.tanggal_lahir),
                "Umur": pasien.hitung_umur(),
                "No. Telepon": pasien.no_telepon or "-",
                "Alamat": pasien.alamat or "-",
            }
            for pasien in hasil
        ],
        width="stretch",
        hide_index=True,
    )


def render_patients_page(repo: ClinicRepository) -> None:
    page_header(
        "🧑",
        "Manajemen Pasien",
        subtitle=(
            "Kelola data pasien. Akun login pasien dibuat mandiri melalui "
            "halaman login (tab Daftar Pasien)."
        ),
        eyebrow="Data Master",
    )
    _show_flash()

    try:
        patients = repo.get_all_patients() or []
    except Exception as exc:
        _show_error("memuat daftar pasien", exc)
        return

    kpi_cards(
        [
            {
                "label": "Total Pasien",
                "value": len(patients),
                "icon": "users",
                "tone": "teal",
                "hint": "Seluruh rekam medis",
            },
            {
                "label": "Laki-laki",
                "value": sum(
                    1
                    for pasien in patients
                    if pasien.jenis_kelamin == "Laki-laki"
                ),
                "icon": "user",
                "tone": "blue",
                "hint": "Pasien terdaftar",
            },
            {
                "label": "Perempuan",
                "value": sum(
                    1
                    for pasien in patients
                    if pasien.jenis_kelamin == "Perempuan"
                ),
                "icon": "user",
                "tone": "rose",
                "hint": "Pasien terdaftar",
            },
            {
                "label": "Rata-rata Umur",
                "value": (
                    round(
                        sum(pasien.hitung_umur() for pasien in patients)
                        / len(patients)
                    )
                    if patients
                    else 0
                ),
                "icon": "activity",
                "tone": "amber",
                "hint": "Tahun",
            },
        ]
    )

    tab_daftar, tab_tambah, tab_edit = st.tabs(
        ["Daftar Pasien", "Tambah Pasien", "Edit / Hapus"]
    )

    with tab_daftar:
        with st.container(key="kxcard_patient_list"):
            section_title("Pencarian & Daftar", "Cari berdasarkan nama/No. RM")
            keyword = st.text_input(
                "Cari nama atau No. RM",
                key="patient_search",
                placeholder="Contoh: Siti atau RM-0001",
            ).strip()
            if keyword:
                try:
                    hasil = repo.get_all_patients(keyword) or []
                except Exception as exc:
                    _show_error("mencari pasien", exc)
                    return
            else:
                # Daftar lengkap sudah dimuat di atas; hindari query ulang
                # ke database untuk kata kunci kosong.
                hasil = patients

            _render_patient_table(patients, hasil)

    with tab_tambah:
        section_title(
            "Tambah Pasien",
            "Nomor rekam medis dibuat otomatis oleh sistem",
        )
        _render_add_form(repo, patients)

    with tab_edit:
        if not patients:
            empty_state(
                "users",
                "Belum ada data pasien yang dapat diedit",
                "Tambahkan pasien terlebih dahulu melalui tab Tambah Pasien.",
            )
        else:
            _render_edit_and_delete(repo, patients)
