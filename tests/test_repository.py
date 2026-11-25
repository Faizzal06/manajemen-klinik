import os
import tempfile
import unittest

from database import ClinicRepository, init_db
from exceptions import DoctorNotFoundError
from models import Appointment, Doctor, Patient


class TestClinicRepository(unittest.TestCase):
    """Skeleton pengujian CRUD repository (seluruh anggota)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)
        self.repo = ClinicRepository(self.db_path)

    def test_crud_pasien(self):
        # TODO: Uji tambah, cari, ubah, dan hapus pasien.
        pass

    def test_crud_dokter(self):
        dokter = Doctor(
            doctor_id=None,
            nama="Andi Pratama",
            alamat="Jl. Merdeka No. 1",
            no_telepon="081234567890",
            spesialisasi="Umum",
            jadwal_praktik="Senin - Jumat, 08.00 - 12.00",
        )

        doctor_id = self.repo.add_doctor(dokter)

        tersimpan = self.repo.get_doctor_by_id(doctor_id)
        self.assertEqual(tersimpan.nama, "Andi Pratama")
        self.assertEqual(tersimpan.spesialisasi, "Umum")
        self.assertEqual(len(self.repo.get_all_doctors()), 1)

        tersimpan.spesialisasi = "Anak"
        self.repo.update_doctor(tersimpan)
        self.assertEqual(self.repo.get_doctor_by_id(doctor_id).spesialisasi, "Anak")

        self.repo.delete_doctor(doctor_id)
        with self.assertRaises(DoctorNotFoundError):
            self.repo.get_doctor_by_id(doctor_id)

    def test_no_rm_duplikat_ditolak(self):
        # TODO: Uji DuplicateMedicalRecordError.
        pass

    def test_slot_waktu_terisi(self):
        pasien = Patient(
            patient_id=None,
            no_rm="RM-0001",
            nama="Budi Santoso",
            alamat="",
            no_telepon="",
            tanggal_lahir="2000-01-01",
            jenis_kelamin="Laki-laki",
        )
        self.repo.add_patient(pasien)
        dokter = Doctor(
            doctor_id=None,
            nama="Andi Pratama",
            alamat="",
            no_telepon="",
            spesialisasi="Umum",
            jadwal_praktik="Senin - Jumat, 08.00 - 12.00",
        )
        self.repo.add_doctor(dokter)
        janji = Appointment(
            appointment_id=None,
            patient=pasien,
            doctor=dokter,
            tanggal="2030-01-07",
            waktu="09:00",
            keluhan="Demam",
        )
        self.repo.create_appointment(janji)

        self.assertEqual(
            self.repo.get_booked_times(dokter.id, "2030-01-07"), ["09:00"]
        )

        self.repo.cancel_appointment(janji.id)

        self.assertEqual(
            self.repo.get_booked_times(dokter.id, "2030-01-07"), []
        )


if __name__ == "__main__":
    unittest.main()
