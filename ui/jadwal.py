"""Helper jadwal praktik dokter untuk form dokter dan janji temu."""

from datetime import date, datetime, time, timedelta

from config import CLINIC_CLOSE_HOUR, CLINIC_OPEN_HOUR, SLOT_INTERVAL_MINUTES
from models import Doctor

HARI_PRAKTIK = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


def nama_hari(tanggal: date) -> str:
    """Nama hari Indonesia untuk sebuah tanggal."""
    return HARI_PRAKTIK[tanggal.weekday()]


def opsi_jam() -> list[str]:
    """Pilihan jam format HH.MM dari jam buka sampai jam tutup klinik."""
    opsi = []
    saat = datetime.combine(date.today(), time(CLINIC_OPEN_HOUR, 0))
    batas = datetime.combine(date.today(), time(CLINIC_CLOSE_HOUR, 0))
    while saat <= batas:
        opsi.append(saat.strftime("%H.%M"))
        saat += timedelta(minutes=SLOT_INTERVAL_MINUTES)
    return opsi


def jadwal_praktik_hari(
    dokter: Doctor, tanggal: date
) -> tuple[time, time] | None:
    """Jam praktik dokter pada tanggal, atau None jika tidak praktik."""
    if not dokter.cek_ketersediaan(nama_hari(tanggal)):
        return None

    jam = dokter.jam_praktik or (
        time(CLINIC_OPEN_HOUR, 0),
        time(CLINIC_CLOSE_HOUR, 0),
    )
    mulai = max(jam[0], time(CLINIC_OPEN_HOUR, 0))
    selesai = min(jam[1], time(CLINIC_CLOSE_HOUR, 0))
    if selesai <= mulai:
        return None
    return mulai, selesai


def slot_waktu(dokter: Doctor, tanggal: date) -> list[str]:
    """Slot waktu praktik dokter pada tanggal tertentu.

    Slot mengikuti jam praktik dokter dan dibatasi jam operasional
    klinik. Jika tanggal adalah hari ini, slot yang sudah lewat tidak
    ditampilkan agar pasien tidak membuat janji di masa lalu.
    """
    jadwal = jadwal_praktik_hari(dokter, tanggal)
    if jadwal is None:
        return []

    slot = []
    saat = datetime.combine(tanggal, jadwal[0])
    batas = datetime.combine(tanggal, jadwal[1])
    while saat < batas:
        slot.append(saat.strftime("%H:%M"))
        saat += timedelta(minutes=SLOT_INTERVAL_MINUTES)

    if tanggal == date.today():
        sekarang = datetime.now().strftime("%H:%M")
        slot = [waktu for waktu in slot if waktu > sekarang]
    return slot
