import re
from datetime import time

from .person import Person

# Nama hari yang dikenali pada pengecekan jadwal praktik.
# Nilai tuple berisi variasi penulisan yang dianggap sama.
_HARI_PRAKTIK = {
    "senin": ("senin",),
    "selasa": ("selasa",),
    "rabu": ("rabu",),
    "kamis": ("kamis",),
    "jumat": ("jumat", "jum'at", "jumaat"),
    "sabtu": ("sabtu",),
    "minggu": ("minggu", "ahad"),
}

# Urutan hari untuk memperluas rentang seperti "Senin - Jumat".
_URUTAN_HARI = (
    "senin",
    "selasa",
    "rabu",
    "kamis",
    "jumat",
    "sabtu",
    "minggu",
)

# Variasi penulisan yang dipetakan ke nama hari utama.
_ALIAS_HARI = {
    "jum'at": "jumat",
    "jumaat": "jumat",
    "ahad": "minggu",
}

# Pola pencarian nama hari dan rentang hari pada teks jadwal.
_VARIASI_HARI = sorted(
    {variasi for daftar in _HARI_PRAKTIK.values() for variasi in daftar},
    key=len,
    reverse=True,
)
_ALTERNASI_HARI = "|".join(re.escape(variasi) for variasi in _VARIASI_HARI)
_POLA_HARI = re.compile(rf"\b(?:{_ALTERNASI_HARI})\b")
_POLA_RENTANG_HARI = re.compile(
    rf"\b({_ALTERNASI_HARI})\b\s*(?:-|–|—|s/d|sampai|hingga)\s*"
    rf"\b({_ALTERNASI_HARI})\b"
)
_POLA_JAM = re.compile(r"\b(\d{1,2})[.:](\d{2})\b")


def hari_dari_jadwal(jadwal: str) -> set[str]:
    """Membaca nama hari praktik dari teks jadwal.

    Rentang hari seperti "Senin - Jumat" diperluas menjadi seluruh hari
    di antaranya. Hasil selalu berupa nama hari utama dalam huruf kecil.
    """
    if not isinstance(jadwal, str):
        return set()

    teks = jadwal.lower()
    hasil = {
        _ALIAS_HARI.get(variasi, variasi)
        for variasi in _POLA_HARI.findall(teks)
    }
    for awal, akhir in _POLA_RENTANG_HARI.findall(teks):
        awal = _ALIAS_HARI.get(awal, awal)
        akhir = _ALIAS_HARI.get(akhir, akhir)
        if awal not in _URUTAN_HARI or akhir not in _URUTAN_HARI:
            continue
        indeks_awal = _URUTAN_HARI.index(awal)
        indeks_akhir = _URUTAN_HARI.index(akhir)
        if indeks_awal > indeks_akhir:
            indeks_awal, indeks_akhir = indeks_akhir, indeks_awal
        hasil.update(_URUTAN_HARI[indeks_awal : indeks_akhir + 1])
    return hasil


def jam_dari_jadwal(jadwal: str) -> tuple[time, time] | None:
    """Membaca jam mulai dan selesai praktik dari teks jadwal.

    Mengembalikan ``None`` jika teks tidak memuat dua jam yang valid
    dengan jam selesai setelah jam mulai.
    """
    if not isinstance(jadwal, str):
        return None

    cocok = _POLA_JAM.findall(jadwal)
    if len(cocok) < 2:
        return None
    try:
        mulai = time(int(cocok[0][0]), int(cocok[0][1]))
        selesai = time(int(cocok[1][0]), int(cocok[1][1]))
    except ValueError:
        return None
    if selesai <= mulai:
        return None
    return mulai, selesai


class Doctor(Person):
    """Class turunan dari Person untuk mengelola data dokter."""

    def __init__(
        self,
        doctor_id: int | None,
        nama: str,
        alamat: str,
        no_telepon: str,
        spesialisasi: str,
        jadwal_praktik: str,
    ):
        super().__init__(doctor_id, nama, alamat, no_telepon)
        # Lewat setter agar validasi data dokter selalu dijalankan.
        self.spesialisasi = spesialisasi
        self.jadwal_praktik = jadwal_praktik

    # --- Properties ---
    @property
    def spesialisasi(self) -> str:
        return self.__spesialisasi

    @spesialisasi.setter
    def spesialisasi(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Spesialisasi dokter tidak boleh kosong.")
        self.__spesialisasi = value.strip()

    @property
    def jadwal_praktik(self) -> str:
        return self.__jadwal_praktik

    @jadwal_praktik.setter
    def jadwal_praktik(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Jadwal praktik dokter tidak boleh kosong.")
        self.__jadwal_praktik = value.strip()

    @property
    def hari_praktik(self) -> set[str]:
        """Kumpulan nama hari praktik (huruf kecil) dari jadwal."""
        return hari_dari_jadwal(self.jadwal_praktik)

    @property
    def jam_praktik(self) -> tuple[time, time] | None:
        """Jam mulai dan selesai praktik, atau None jika tidak terbaca."""
        return jam_dari_jadwal(self.jadwal_praktik)

    # --- Implementasi Polymorphism ---
    def get_role(self) -> str:
        return "Dokter"

    def get_info(self) -> str:
        return (
            f"dr. {self.nama} - Spesialis {self.spesialisasi} "
            f"({self.jadwal_praktik})"
        )

    def cek_ketersediaan(self, hari: str) -> bool:
        """Cek apakah dokter praktik pada nama hari tertentu.

        Pencocokan dilakukan tanpa membedakan huruf besar/kecil dan
        mengenali rentang hari, sehingga "Senin - Jumat" juga dianggap
        praktik pada hari Rabu. Hari yang tidak dikenali dianggap tidak
        tersedia (False).
        """
        if not isinstance(hari, str):
            return False

        nama_hari = hari.strip().lower()
        nama_hari = _ALIAS_HARI.get(nama_hari, nama_hari)
        if nama_hari not in _HARI_PRAKTIK:
            return False
        return nama_hari in self.hari_praktik
