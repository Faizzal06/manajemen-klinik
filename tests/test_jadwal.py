import unittest
from datetime import date, time

from models import Doctor
from ui.jadwal import jadwal_praktik_hari, nama_hari, slot_waktu


def buat_dokter(jadwal: str) -> Doctor:
    """Membuat Doctor valid dengan jadwal praktik tertentu."""
    return Doctor(
        doctor_id=None,
        nama="Andi Pratama",
        alamat="",
        no_telepon="",
        spesialisasi="Umum",
        jadwal_praktik=jadwal,
    )


class TestJadwalPraktik(unittest.TestCase):
    """Pengujian helper jadwal untuk dropdown dokter dan slot janji."""

    def test_nama_hari_indonesia(self):
        self.assertEqual(nama_hari(date(2030, 1, 7)), "Senin")

    def test_slot_mengikuti_jam_praktik_dokter(self):
        dokter = buat_dokter("Senin, 10.00 - 12.00")

        self.assertEqual(
            slot_waktu(dokter, date(2030, 1, 7)),
            ["10:00", "10:30", "11:00", "11:30"],
        )

    def test_tidak_ada_slot_di_luar_hari_praktik(self):
        dokter = buat_dokter("Senin, 10.00 - 12.00")

        self.assertEqual(slot_waktu(dokter, date(2030, 1, 8)), [])

    def test_jam_praktik_dibatasi_jam_operasional_klinik(self):
        dokter = buat_dokter("Senin, 06.00 - 10.00")

        self.assertEqual(
            jadwal_praktik_hari(dokter, date(2030, 1, 7)),
            (time(8, 0), time(10, 0)),
        )


if __name__ == "__main__":
    unittest.main()
