import re
from abc import ABC, abstractmethod

# Nomor telepon hanya menerima format lokal (08...) atau internasional (+62...).
# Nomor nasional terdiri dari 10-13 digit; spasi dan tanda hubung diperbolehkan
# saat input dan akan dinormalisasi.
_POLA_NO_TELEPON = re.compile(r"^(?:08\d{8,11}|\+628\d{8,11})$")


class Person(ABC):
    """Class induk (abstract) yang menyimpan informasi umum seseorang."""

    def __init__(self, person_id: int | None, nama: str, alamat: str, no_telepon: str):
        # Encapsulation: atribut private dan diisi lewat setter agar tervalidasi.
        self.id = person_id
        self.nama = nama
        self.alamat = alamat
        self.no_telepon = no_telepon

    # --- Properties (Getter & Setter) ---
    @property
    def id(self) -> int | None:
        return self.__id

    @id.setter
    def id(self, value: int | None) -> None:
        self.__id = value

    @property
    def nama(self) -> str:
        return self.__nama

    @nama.setter
    def nama(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Nama tidak boleh kosong.")
        self.__nama = value.strip()

    @property
    def alamat(self) -> str:
        return self.__alamat

    @alamat.setter
    def alamat(self, value: str) -> None:
        if value is None:
            self.__alamat = ""
            return
        if not isinstance(value, str):
            raise ValueError("Alamat harus berupa teks.")
        self.__alamat = value.strip()

    @property
    def no_telepon(self) -> str:
        return self.__no_telepon

    @no_telepon.setter
    def no_telepon(self, value: str) -> None:
        if value is None:
            self.__no_telepon = ""
            return
        if not isinstance(value, str):
            raise ValueError("Nomor telepon harus berupa teks.")

        # Normalisasi: buang spasi dan tanda hubung sebelum divalidasi.
        telepon = re.sub(r"[\s-]", "", value.strip())
        if not telepon:
            # Nomor telepon bersifat opsional.
            self.__no_telepon = ""
            return

        if _POLA_NO_TELEPON.fullmatch(telepon) is None:
            raise ValueError(
                "Nomor telepon harus berformat 08xxxxxxxxxx atau "
                "+62xxxxxxxxxx."
            )

        self.__no_telepon = telepon

    # --- Polymorphism Methods ---
    @abstractmethod
    def get_role(self) -> str:
        """Mengembalikan peran objek (misal: 'Pasien' atau 'Dokter')."""
        pass

    @abstractmethod
    def get_info(self) -> str:
        """Mengembalikan ringkasan informasi spesifik objek."""
        pass
