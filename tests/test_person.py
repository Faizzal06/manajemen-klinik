import unittest

from models import Person


class OrangContoh(Person):
    """Class konkret minimal untuk menguji Person."""

    def get_role(self) -> str:
        return "Contoh"

    def get_info(self) -> str:
        return f"{self.nama} ({self.no_telepon or '-'})"


def buat_orang(**perubahan) -> OrangContoh:
    """Membuat objek Person konkret dengan data valid sebagai dasar pengujian."""
    data = {
        "person_id": None,
        "nama": "Budi Santoso",
        "alamat": "Jl. Melati No. 2",
        "no_telepon": "081234567890",
    }
    data.update(perubahan)
    return OrangContoh(**data)


class TestPerson(unittest.TestCase):
    """Pengujian class Person (Anggota 1)."""

    def test_person_adalah_abstract_class(self):
        with self.assertRaises(TypeError):
            Person(None, "Budi Santoso", "", "")

    def test_subclass_wajib_mengimplementasikan_method_abstrak(self):
        class TidakLengkap(Person):
            def get_role(self) -> str:
                return "Tidak Lengkap"

        with self.assertRaises(TypeError):
            TidakLengkap(None, "Budi Santoso", "", "")

    def test_encapsulation_atribut_private(self):
        orang = buat_orang()

        self.assertIn("_Person__nama", vars(orang))
        self.assertEqual(orang._Person__nama, "Budi Santoso")
        self.assertEqual(orang._Person__alamat, "Jl. Melati No. 2")
        self.assertEqual(orang._Person__no_telepon, "081234567890")

    def test_nama_dirapikan(self):
        orang = buat_orang(nama="  Budi Santoso  ")

        self.assertEqual(orang.nama, "Budi Santoso")

    def test_validasi_nama_tidak_boleh_kosong(self):
        for nama in ("", "   ", None, 123):
            with self.subTest(nama=nama):
                with self.assertRaises(ValueError):
                    buat_orang(nama=nama)

    def test_setter_nama_tidak_boleh_kosong(self):
        orang = buat_orang()

        with self.assertRaises(ValueError):
            orang.nama = "   "

        self.assertEqual(orang.nama, "Budi Santoso")

    def test_alamat_dirapikan_dan_boleh_kosong(self):
        self.assertEqual(buat_orang(alamat="  Jl. Baru  ").alamat, "Jl. Baru")
        self.assertEqual(buat_orang(alamat="").alamat, "")
        self.assertEqual(buat_orang(alamat=None).alamat, "")

    def test_alamat_bukan_teks_ditolak(self):
        with self.assertRaises(ValueError):
            buat_orang(alamat=123)

    def test_validasi_format_nomor_telepon(self):
        for no_telepon in (
            "1234567890",
            "6281234567890",
            "0812345",
            "0812345678901234",
            "0812.3456.7890",
            "abcdefghij",
            "+62812",
            81234567890,
        ):
            with self.subTest(no_telepon=no_telepon):
                with self.assertRaises(ValueError):
                    buat_orang(no_telepon=no_telepon)

    def test_nomor_telepon_valid_dinormalisasi(self):
        self.assertEqual(
            buat_orang(no_telepon="0812-3456-7890").no_telepon,
            "081234567890",
        )
        self.assertEqual(
            buat_orang(no_telepon="+62 812-3456-7890").no_telepon,
            "+6281234567890",
        )
        self.assertEqual(
            buat_orang(no_telepon="081234567890").no_telepon,
            "081234567890",
        )

    def test_nomor_telepon_boleh_kosong(self):
        self.assertEqual(buat_orang(no_telepon="").no_telepon, "")
        self.assertEqual(buat_orang(no_telepon="   ").no_telepon, "")
        self.assertEqual(buat_orang(no_telepon=None).no_telepon, "")

    def test_setter_no_telepon_tidak_valid_ditolak(self):
        orang = buat_orang()

        with self.assertRaises(ValueError):
            orang.no_telepon = "0812"

        self.assertEqual(orang.no_telepon, "081234567890")


if __name__ == "__main__":
    unittest.main()
