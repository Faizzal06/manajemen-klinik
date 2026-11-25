import unittest

from models import Account, AdminAccount, DoctorAccount, PatientAccount


class TestAccount(unittest.TestCase):
    """Pengujian inheritance dan polymorphism Account (Anggota 1)."""

    def test_account_adalah_abstract_class(self):
        with self.assertRaises(TypeError):
            Account(None, "admin", "Admin")

    def test_subclass_wajib_mengimplementasikan_method_abstrak(self):
        class TidakLengkap(Account):
            def get_role(self) -> str:
                return "tidak-lengkap"

        with self.assertRaises(TypeError):
            TidakLengkap(None, "tanpa.label", "Tanpa Label")

    def test_role_dan_label_setiap_akun(self):
        admin = AdminAccount(1, "admin", "Admin")
        dokter = DoctorAccount(2, "dokter.andi", "dr. Andi", doctor_id=10)
        pasien = PatientAccount(3, "budi", "Budi Santoso", patient_id=20)

        self.assertEqual(admin.get_role(), "admin")
        self.assertEqual(admin.get_role_label(), "Admin / Petugas")
        self.assertEqual(dokter.get_role(), "dokter")
        self.assertEqual(dokter.get_role_label(), "Dokter")
        self.assertEqual(pasien.get_role(), "pasien")
        self.assertEqual(pasien.get_role_label(), "Pasien")

    def test_menu_sidebar_sesuai_role(self):
        admin = AdminAccount(1, "admin", "Admin")
        dokter = DoctorAccount(2, "dokter.andi", "dr. Andi", doctor_id=10)
        pasien = PatientAccount(3, "budi", "Budi Santoso", patient_id=20)

        self.assertEqual(
            admin.get_menu_items(),
            [
                "Dashboard",
                "Manajemen Pasien",
                "Manajemen Dokter",
                "Janji & Pemeriksaan",
                "Riwayat Kunjungan",
                "Manajemen Akun",
                "Akun Saya",
            ],
        )
        self.assertEqual(
            dokter.get_menu_items(),
            [
                "Dashboard",
                "Janji Saya",
                "Pemeriksaan",
                "Riwayat Pasien",
                "Akun Saya",
            ],
        )
        self.assertEqual(
            pasien.get_menu_items(),
            ["Dashboard", "Akun Saya"],
        )

    def test_hak_akses_berbeda_tiap_role(self):
        admin = AdminAccount(1, "admin", "Admin")
        dokter = DoctorAccount(2, "dokter.andi", "dr. Andi", doctor_id=10)
        pasien = PatientAccount(3, "budi", "Budi Santoso", patient_id=20)

        self.assertTrue(admin.can_manage_patients())
        self.assertTrue(admin.can_manage_doctors())
        self.assertTrue(admin.can_manage_accounts())
        self.assertTrue(admin.can_examine())
        self.assertFalse(admin.can_book_for_self())

        self.assertFalse(dokter.can_manage_patients())
        self.assertFalse(dokter.can_manage_doctors())
        self.assertFalse(dokter.can_manage_accounts())
        self.assertTrue(dokter.can_examine())
        self.assertFalse(dokter.can_book_for_self())

        self.assertFalse(pasien.can_manage_patients())
        self.assertFalse(pasien.can_manage_doctors())
        self.assertFalse(pasien.can_manage_accounts())
        self.assertFalse(pasien.can_examine())
        self.assertTrue(pasien.can_book_for_self())

    def test_relasi_akun_ke_data_dokter_dan_pasien(self):
        dokter = DoctorAccount(2, "dokter.andi", "dr. Andi", doctor_id=10)
        pasien = PatientAccount(3, "budi", "Budi Santoso", patient_id=20)

        self.assertEqual(dokter.doctor_id, 10)
        self.assertEqual(pasien.patient_id, 20)

    def test_encapsulation_atribut_akun(self):
        akun = AdminAccount(1, "admin", "Admin", is_active=False)

        self.assertIn("_Account__username", vars(akun))
        self.assertEqual(akun._Account__username, "admin")
        self.assertFalse(akun.is_active)

        with self.assertRaises(AttributeError):
            akun.username = "admin.baru"

        with self.assertRaises(AttributeError):
            akun.is_active = True


if __name__ == "__main__":
    unittest.main()
