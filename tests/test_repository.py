import os
import tempfile
import unittest

from database import ClinicRepository, init_db
from exceptions import (
    DoctorNotFoundError,
    DuplicateMedicalRecordError,
    PatientNotFoundError,
)
from models import Appointment, Doctor, Patient


def buat_pasien(**perubahan) -> Patient:
    """Membuat objek Patient valid sebagai dasar pengujian."""
    data = {
        "patient_id": None,
        "no_rm": "RM-0001",
        "nama": "Budi Santoso",
        "alamat": "Jl. Melati No. 2",
        "no_telepon": "081234567891",
        "tanggal_lahir": "2000-01-01",
        "jenis_kelamin": "Laki-laki",
    }
    data.update(perubahan)
    return Patient(**data)


def buat_dokter(**perubahan) -> Doctor:
    """Membuat objek Doctor valid sebagai dasar pengujian."""
    data = {
        "doctor_id": None,
        "nama": "Andi Pratama",
        "alamat": "Jl. Merdeka No. 1",
        "no_telepon": "081234567890",
        "spesialisasi": "Umum",
        "jadwal_praktik": "Senin - Jumat, 08.00 - 12.00",
    }
    data.update(perubahan)
    return Doctor(**data)


class TestClinicRepository(unittest.TestCase):
    """Pengujian CRUD repository (seluruh anggota)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)
        self.repo = ClinicRepository(self.db_path)

    def test_crud_pasien(self):
        pasien = buat_pasien()

        patient_id = self.repo.add_patient(pasien)
        self.assertGreater(patient_id, 0)
        self.assertEqual(pasien.id, patient_id)

        tersimpan = self.repo.get_patient_by_id(patient_id)
        self.assertEqual(tersimpan.nama, "Budi Santoso")
        self.assertEqual(tersimpan.no_rm, "RM-0001")

        self.assertEqual(
            self.repo.get_patient_by_no_rm("rm-0001").id, patient_id
        )
        self.assertEqual(len(self.repo.get_all_patients("budi")), 1)
        self.assertEqual(self.repo.get_all_patients("tidak ada"), [])

        tersimpan.nama = "Budi Santoso Baru"
        tersimpan.alamat = "Jl. Baru No. 3"
        self.repo.update_patient(tersimpan)
        diperbarui = self.repo.get_patient_by_id(patient_id)
        self.assertEqual(diperbarui.nama, "Budi Santoso Baru")
        self.assertEqual(diperbarui.alamat, "Jl. Baru No. 3")

        self.repo.delete_patient(patient_id)
        with self.assertRaises(PatientNotFoundError):
            self.repo.get_patient_by_id(patient_id)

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
        self.repo.add_patient(buat_pasien())

        with self.assertRaises(DuplicateMedicalRecordError):
            self.repo.add_patient(buat_pasien(nama="Ani Lestari"))

        self.assertEqual(len(self.repo.get_all_patients()), 1)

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

    def test_statistik_dashboard(self):
        self.assertEqual(self.repo.count_patients(), 0)
        self.assertEqual(self.repo.count_doctors(), 0)
        self.assertEqual(self.repo.count_active_appointments(), 0)

        pasien = buat_pasien()
        self.repo.add_patient(pasien)
        dokter = buat_dokter()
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

        self.assertEqual(self.repo.count_patients(), 1)
        self.assertEqual(self.repo.count_doctors(), 1)
        self.assertEqual(self.repo.count_active_appointments(), 1)

        self.repo.cancel_appointment(janji.id)
        self.assertEqual(self.repo.count_active_appointments(), 0)

    def test_statistik_dashboard_satu_query(self):
        pasien = buat_pasien()
        self.repo.add_patient(pasien)
        dokter = buat_dokter()
        self.repo.add_doctor(dokter)
        self.repo.create_appointment(
            Appointment(
                appointment_id=None,
                patient=pasien,
                doctor=dokter,
                tanggal="2030-01-07",
                waktu="09:00",
            )
        )

        jumlah = self.repo.get_dashboard_counts()

        self.assertEqual(
            jumlah,
            {"patients": 1, "doctors": 1, "active_appointments": 1},
        )

    def test_appointments_since_melewati_batal_dan_tanggal_lampau(self):
        pasien = buat_pasien()
        self.repo.add_patient(pasien)
        dokter = buat_dokter()
        self.repo.add_doctor(dokter)
        for tanggal, waktu in (
            ("2020-01-01", "08:00"),
            ("2030-01-07", "09:00"),
            ("2030-01-08", "10:00"),
        ):
            self.repo.create_appointment(
                Appointment(
                    appointment_id=None,
                    patient=pasien,
                    doctor=dokter,
                    tanggal=tanggal,
                    waktu=waktu,
                )
            )

        daftar = self.repo.get_appointments_since("2030-01-01")

        self.assertEqual(
            [janji.tanggal for janji in daftar],
            ["2030-01-07", "2030-01-08"],
        )

    def test_appointments_by_doctor_disaring_status(self):
        pasien = buat_pasien()
        self.repo.add_patient(pasien)
        dokter = buat_dokter()
        self.repo.add_doctor(dokter)
        terjadwal = Appointment(
            appointment_id=None,
            patient=pasien,
            doctor=dokter,
            tanggal="2030-01-07",
            waktu="09:00",
        )
        selesai = Appointment(
            appointment_id=None,
            patient=pasien,
            doctor=dokter,
            tanggal="2030-01-08",
            waktu="10:00",
        )
        self.repo.create_appointment(terjadwal)
        self.repo.create_appointment(selesai)
        self.repo.update_examination(selesai.id, "Flu", "Istirahat")

        hasil = self.repo.get_appointments_by_doctor(
            dokter.id, status="Selesai"
        )

        self.assertEqual([janji.id for janji in hasil], [selesai.id])


if __name__ == "__main__":
    unittest.main()
