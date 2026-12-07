"""Widget form reusable untuk antarmuka klinik."""

from calendar import monthrange
from datetime import date

import streamlit as st

NAMA_BULAN = (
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


def tanggal_lahir_input(
    key_prefix: str, nilai_awal: date | None = None
) -> date | None:
    """Input tanggal lahir memakai dropdown tanggal, bulan, dan tahun.

    Dropdown tahun dipakai agar seluruh tahun (1900 sampai tahun ini)
    dapat dipilih tanpa terbatas tampilan date picker bawaan. Nilai
    dikembalikan sebagai ``date``, atau ``None`` bila belum lengkap.
    """
    tahun_sekarang = date.today().year
    opsi_tahun = list(range(tahun_sekarang, 1899, -1))

    kolom_tanggal, kolom_bulan, kolom_tahun = st.columns(3)

    tahun = kolom_tahun.selectbox(
        "Tahun *",
        opsi_tahun,
        index=opsi_tahun.index(nilai_awal.year) if nilai_awal else None,
        placeholder="Pilih tahun",
        key=f"{key_prefix}_tahun",
    )
    bulan = kolom_bulan.selectbox(
        "Bulan *",
        list(range(1, 13)),
        format_func=lambda nomor: NAMA_BULAN[nomor - 1],
        index=nilai_awal.month - 1 if nilai_awal else None,
        placeholder="Pilih bulan",
        key=f"{key_prefix}_bulan",
    )

    # Jumlah hari menyesuaikan bulan/tahun agar tidak ada tanggal invalid.
    jumlah_hari = monthrange(tahun, bulan)[1] if tahun and bulan else 31
    key_tanggal = f"{key_prefix}_tanggal"
    nilai_tanggal = st.session_state.get(key_tanggal)
    if isinstance(nilai_tanggal, int) and nilai_tanggal > jumlah_hari:
        st.session_state[key_tanggal] = jumlah_hari

    tanggal = kolom_tanggal.selectbox(
        "Tanggal *",
        list(range(1, jumlah_hari + 1)),
        index=nilai_awal.day - 1 if nilai_awal else None,
        placeholder="Pilih tanggal",
        key=key_tanggal,
    )

    if tanggal is None or bulan is None or tahun is None:
        return None
    try:
        return date(tahun, bulan, tanggal)
    except ValueError:
        # Kombinasi tanggal tidak valid, mis. 31 Februari. Bisa terjadi
        # karena form baru dijalankan ulang setelah tombol submit ditekan.
        return None
