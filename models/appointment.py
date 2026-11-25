import re
from datetime import date, time

from .patient import Patient
from .doctor import Doctor

# Status yang diizinkan untuk sebuah janji temu.
_STATUS_VALID = ("Terjadwal", "Selesai", "Dibatalkan")

# Format waktu slot praktik: HH:MM (contoh: 08:00, 13:30).
_POLA_WAKTU = re.compile(r"^\d{2}:\d{2}$")


class Appointment:
    """Class untuk mengelola janji temu dan catatan pemeriksaan."""

    def __init__(
        self,
        appointment_id: int | None,
        patient: Patient,
        doctor: Doctor,
        tanggal: str,
        waktu: str,
        keluhan: str = "",
        diagnosis: str = "",
        tindakan: str = "",
        status: str = "Terjadwal",
    ):
        # Encapsulation: atribut private dan validasi melalui helper.
        self.__id = appointment_id
        self.__patient = patient
        self.__doctor = doctor
        self.__tanggal = self._validasi_tanggal(tanggal)
        self.__waktu = self._validasi_waktu(waktu)
        self.__keluhan = self._normalisasi_teks(keluhan)
        self.__diagnosis = self._normalisasi_teks(diagnosis)
        self.__tindakan = self._normalisasi_teks(tindakan)
        self.__status = self._validasi_status(status)

    # --- Validasi Internal ---
    @staticmethod
    def _normalisasi_teks(value: str) -> str:
        """Mengubah teks menjadi string rapi tanpa spasi di awal/akhir."""
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError("Teks janji temu harus berupa string.")
        return value.strip()

    @staticmethod
    def _validasi_tanggal(value: str) -> str:
        """Memastikan tanggal janji berformat ISO YYYY-MM-DD."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Tanggal janji wajib diisi dengan format YYYY-MM-DD.")

        tanggal_teks = value.strip()
        try:
            tanggal = date.fromisoformat(tanggal_teks)
        except ValueError as exc:
            raise ValueError(
                "Tanggal janji harus berformat YYYY-MM-DD."
            ) from exc

        # fromisoformat() menerima beberapa variasi; samakan ke format baku.
        if tanggal.isoformat() != tanggal_teks:
            raise ValueError("Tanggal janji harus berformat YYYY-MM-DD.")
        return tanggal_teks

    @staticmethod
    def _validasi_waktu(value: str) -> str:
        """Memastikan waktu janji berformat HH:MM dan merupakan jam valid."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Waktu janji wajib diisi dengan format HH:MM.")

        waktu_teks = value.strip()
        if _POLA_WAKTU.fullmatch(waktu_teks) is None:
            raise ValueError("Waktu janji harus berformat HH:MM.")

        try:
            time.fromisoformat(waktu_teks)
        except ValueError as exc:
            raise ValueError("Waktu janji tidak valid.") from exc
        return waktu_teks

    @staticmethod
    def _validasi_status(value: str) -> str:
        """Memastikan status janji termasuk status yang diizinkan."""
        if not isinstance(value, str) or value.strip() not in _STATUS_VALID:
            raise ValueError(
                "Status janji harus salah satu dari: "
                + ", ".join(_STATUS_VALID)
                + "."
            )
        return value.strip()

    # --- Properties ---
    @property
    def id(self) -> int | None:
        return self.__id

    @id.setter
    def id(self, value: int | None) -> None:
        self.__id = value

    @property
    def patient(self) -> Patient:
        return self.__patient

    @property
    def doctor(self) -> Doctor:
        return self.__doctor

    @property
    def tanggal(self) -> str:
        return self.__tanggal

    @property
    def waktu(self) -> str:
        return self.__waktu

    @property
    def keluhan(self) -> str:
        return self.__keluhan

    @keluhan.setter
    def keluhan(self, value: str) -> None:
        self.__keluhan = self._normalisasi_teks(value)

    @property
    def diagnosis(self) -> str:
        return self.__diagnosis

    @diagnosis.setter
    def diagnosis(self, value: str) -> None:
        self.__diagnosis = self._normalisasi_teks(value)

    @property
    def tindakan(self) -> str:
        return self.__tindakan

    @tindakan.setter
    def tindakan(self, value: str) -> None:
        self.__tindakan = self._normalisasi_teks(value)

    @property
    def status(self) -> str:
        return self.__status

    # --- Business Logic Methods ---
    def selesaikan_pemeriksaan(self, diagnosis: str, tindakan: str) -> None:
        """Menyimpan hasil pemeriksaan dan mengubah status menjadi 'Selesai'."""
        if self.__status != "Terjadwal":
            raise ValueError(
                "Hanya janji berstatus 'Terjadwal' yang dapat diselesaikan."
            )
        if not isinstance(diagnosis, str) or not diagnosis.strip():
            raise ValueError("Diagnosis wajib diisi sebelum janji diselesaikan.")
        if not isinstance(tindakan, str) or not tindakan.strip():
            raise ValueError("Tindakan wajib diisi sebelum janji diselesaikan.")

        self.__diagnosis = diagnosis.strip()
        self.__tindakan = tindakan.strip()
        self.__status = "Selesai"

    def batalkan_janji(self) -> None:
        """Membatalkan janji yang masih berstatus 'Terjadwal'."""
        if self.__status != "Terjadwal":
            raise ValueError(
                "Hanya janji berstatus 'Terjadwal' yang dapat dibatalkan."
            )
        self.__status = "Dibatalkan"
