import os
import tempfile
import unittest

from database import ClinicRepository, init_db
from exceptions import (
    AppointmentConflictError,
    AppointmentNotFoundError,
    DoctorNotFoundError,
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


def buat_janji(
    patient: Patient, doctor: Doctor, **perubahan
) -> Appointment:
    """Membuat objek Appointment valid sebagai dasar pengujian."""
    data = {
        "appointment_id": None,
        "patient": patient,
        "doctor": doctor,
        "tanggal": "2030-01-07",
        "waktu": "09:00",
        "keluhan": "Demam dan pusing",
    }
    data.update(perubahan)
    return Appointment(**data)


class TestAppointment(unittest.TestCase):
    """Pengujian class Appointment (Anggota 4)."""

    def setUp(self):
        self.pasien = buat_pasien()
        self.dokter = buat_dokter()

    def test_nilai_awal_janji(self):
        janji = buat_janji(self.pasien, self.dokter)

        self.assertIsNone(janji.id)
        self.assertIs(janji.patient, self.pasien)
        self.assertIs(janji.doctor, self.dokter)
        self.assertEqual(janji.tanggal, "2030-01-07")
        self.assertEqual(janji.waktu, "09:00")
        self.assertEqual(janji.keluhan, "Demam dan pusing")
        self.assertEqual(janji.diagnosis, "")
        self.assertEqual(janji.tindakan, "")
        self.assertEqual(janji.status, "Terjadwal")

    def test_tanggal_dirapikan(self):
        janji = buat_janji(
            self.pasien, self.dokter, tanggal="  2030-01-07  "
        )

        self.assertEqual(janji.tanggal, "2030-01-07")

    def test_tanggal_tidak_valid_ditolak(self):
        for tanggal in (
            "07-01-2030",
            "2030-13-01",
            "2030-1-7",
            "20300107",
            "",
            None,
        ):
            with self.subTest(tanggal=tanggal):
                with self.assertRaises(ValueError):
                    buat_janji(self.pasien, self.dokter, tanggal=tanggal)

    def test_waktu_dirapikan(self):
        janji = buat_janji(self.pasien, self.dokter, waktu="  08:30  ")

        self.assertEqual(janji.waktu, "08:30")

    def test_waktu_tidak_valid_ditolak(self):
        for waktu in ("8:30", "08.30", "25:00", "09:60", "", None):
            with self.subTest(waktu=waktu):
                with self.assertRaises(ValueError):
                    buat_janji(self.pasien, self.dokter, waktu=waktu)

    def test_status_tidak_valid_ditolak(self):
        for status in ("Menunggu", "terjadwal", "", None):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    buat_janji(self.pasien, self.dokter, status=status)

    def test_status_tidak_dapat_diubah_langsung(self):
        janji = buat_janji(self.pasien, self.dokter)

        with self.assertRaises(AttributeError):
            janji.status = "Selesai"

    def test_selesaikan_pemeriksaan(self):
        janji = buat_janji(self.pasien, self.dokter)

        janji.selesaikan_pemeriksaan("  Influenza  ", "  Istirahat  ")

        self.assertEqual(janji.diagnosis, "Influenza")
        self.assertEqual(janji.tindakan, "Istirahat")
        self.assertEqual(janji.status, "Selesai")

    def test_selesaikan_pemeriksaan_diagnosis_kosong_ditolak(self):
        janji = buat_janji(self.pasien, self.dokter)

        with self.assertRaises(ValueError):
            janji.selesaikan_pemeriksaan("   ", "Istirahat")

        self.assertEqual(janji.status, "Terjadwal")

    def test_selesaikan_pemeriksaan_tindakan_kosong_ditolak(self):
        janji = buat_janji(self.pasien, self.dokter)

        with self.assertRaises(ValueError):
            janji.selesaikan_pemeriksaan("Influenza", "   ")

        self.assertEqual(janji.status, "Terjadwal")

    def test_selesaikan_pemeriksaan_status_bukan_terjadwal_ditolak(self):
        janji = buat_janji(self.pasien, self.dokter, status="Selesai")

        with self.assertRaises(ValueError):
            janji.selesaikan_pemeriksaan("Influenza", "Istirahat")

    def test_batalkan_janji(self):
        janji = buat_janji(self.pasien, self.dokter)

        janji.batalkan_janji()

        self.assertEqual(janji.status, "Dibatalkan")

    def test_batalkan_janji_dua_kali_ditolak(self):
        janji = buat_janji(self.pasien, self.dokter)
        janji.batalkan_janji()

        with self.assertRaises(ValueError):
            janji.batalkan_janji()

    def test_batalkan_janji_selesai_ditolak(self):
        janji = buat_janji(self.pasien, self.dokter)
        janji.selesaikan_pemeriksaan("Influenza", "Istirahat")

        with self.assertRaises(ValueError):
            janji.batalkan_janji()

        self.assertEqual(janji.status, "Selesai")


class TestAppointmentRepository(unittest.TestCase):
    """Pengujian CRUD janji pada ClinicRepository (Anggota 4)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test_clinic.db")
        init_db(self.db_path)
        self.repo = ClinicRepository(self.db_path)

        self.pasien = buat_pasien()
        self.repo.add_patient(self.pasien)
        self.dokter = buat_dokter()
        self.repo.add_doctor(self.dokter)

    def test_tambah_dan_ambil_janji(self):
        janji = buat_janji(self.pasien, self.dokter)

        appointment_id = self.repo.create_appointment(janji)

        self.assertIsInstance(appointment_id, int)
        self.assertGreater(appointment_id, 0)
        self.assertEqual(janji.id, appointment_id)

        tersimpan = self.repo.get_appointment_by_id(appointment_id)
        self.assertEqual(tersimpan.id, appointment_id)
        self.assertEqual(tersimpan.tanggal, "2030-01-07")
        self.assertEqual(tersimpan.waktu, "09:00")
        self.assertEqual(tersimpan.keluhan, "Demam dan pusing")
        self.assertEqual(tersimpan.status, "Terjadwal")
        self.assertEqual(tersimpan.patient.id, self.pasien.id)
        self.assertEqual(tersimpan.patient.nama, "Budi Santoso")
        self.assertEqual(tersimpan.patient.no_rm, "RM-0001")
        self.assertEqual(tersimpan.doctor.id, self.dokter.id)
        self.assertEqual(tersimpan.doctor.nama, "Andi Pratama")
        self.assertEqual(tersimpan.doctor.spesialisasi, "Umum")

    def test_get_all_appointments_urut_tanggal_dan_waktu(self):
        self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-08",
                waktu="10:00",
            )
        )
        self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-07",
                waktu="13:00",
            )
        )
        self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-07",
                waktu="09:00",
            )
        )

        daftar = self.repo.get_all_appointments()

        self.assertEqual(
            [(janji.tanggal, janji.waktu) for janji in daftar],
            [
                ("2030-01-07", "09:00"),
                ("2030-01-07", "13:00"),
                ("2030-01-08", "10:00"),
            ],
        )

    def test_filter_janji_per_pasien_dan_dokter(self):
        pasien_kedua = buat_pasien(no_rm="RM-0002", nama="Ani Lestari")
        self.repo.add_patient(pasien_kedua)
        dokter_kedua = buat_dokter(nama="Budi Santoso", spesialisasi="Anak")
        self.repo.add_doctor(dokter_kedua)

        self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )
        self.repo.create_appointment(
            buat_janji(
                pasien_kedua,
                self.dokter,
                tanggal="2030-01-08",
            )
        )
        self.repo.create_appointment(
            buat_janji(
                self.pasien,
                dokter_kedua,
                tanggal="2030-01-09",
            )
        )

        janji_pasien = self.repo.get_appointments_by_patient(self.pasien.id)
        self.assertEqual(len(janji_pasien), 2)
        self.assertTrue(
            all(
                janji.patient.id == self.pasien.id
                for janji in janji_pasien
            )
        )

        janji_dokter = self.repo.get_appointments_by_doctor(self.dokter.id)
        self.assertEqual(len(janji_dokter), 2)
        self.assertTrue(
            all(
                janji.doctor.id == self.dokter.id
                for janji in janji_dokter
            )
        )

    def test_bentrok_jadwal_dokter_sama_ditolak(self):
        self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )

        with self.assertRaises(AppointmentConflictError):
            self.repo.create_appointment(
                buat_janji(
                    self.pasien,
                    self.dokter,
                    keluhan="Kontrol ulang",
                )
            )

        self.assertEqual(len(self.repo.get_all_appointments()), 1)

    def test_jadwal_sama_dokter_berbeda_diizinkan(self):
        dokter_kedua = buat_dokter(nama="Budi Santoso", spesialisasi="Anak")
        self.repo.add_doctor(dokter_kedua)

        self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, dokter_kedua)
        )

        self.assertGreater(appointment_id, 0)
        self.assertEqual(len(self.repo.get_all_appointments()), 2)

    def test_get_booked_times(self):
        dokter_kedua = buat_dokter(nama="Budi Santoso", spesialisasi="Anak")
        self.repo.add_doctor(dokter_kedua)

        self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter, waktu="10:00")
        )
        self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter, waktu="09:00")
        )
        self.repo.create_appointment(
            buat_janji(self.pasien, dokter_kedua, waktu="09:00")
        )
        self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-08",
                waktu="09:00",
            )
        )

        self.assertEqual(
            self.repo.get_booked_times(self.dokter.id, "2030-01-07"),
            ["09:00", "10:00"],
        )
        self.assertEqual(
            self.repo.get_booked_times(dokter_kedua.id, "2030-01-07"),
            ["09:00"],
        )
        self.assertEqual(
            self.repo.get_booked_times(self.dokter.id, "2030-01-09"), []
        )

    def test_janji_dibatalkan_membebaskan_slot(self):
        janji = buat_janji(self.pasien, self.dokter)
        self.repo.create_appointment(janji)
        self.assertIn(
            "09:00",
            self.repo.get_booked_times(self.dokter.id, "2030-01-07"),
        )

        self.repo.cancel_appointment(janji.id)

        self.assertEqual(
            self.repo.get_booked_times(self.dokter.id, "2030-01-07"), []
        )
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter, keluhan="Kontrol")
        )
        self.assertGreater(appointment_id, 0)

    def test_update_pemeriksaan(self):
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )

        self.repo.update_examination(
            appointment_id, "  Influenza  ", "  Istirahat  "
        )

        tersimpan = self.repo.get_appointment_by_id(appointment_id)
        self.assertEqual(tersimpan.diagnosis, "Influenza")
        self.assertEqual(tersimpan.tindakan, "Istirahat")
        self.assertEqual(tersimpan.status, "Selesai")

    def test_update_pemeriksaan_data_tidak_valid_ditolak(self):
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )

        with self.assertRaises(ValueError):
            self.repo.update_examination(appointment_id, "   ", "Istirahat")

        tersimpan = self.repo.get_appointment_by_id(appointment_id)
        self.assertEqual(tersimpan.status, "Terjadwal")
        self.assertEqual(tersimpan.diagnosis, "")

    def test_update_pemeriksaan_janji_selesai_ditolak(self):
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )
        self.repo.update_examination(appointment_id, "Influenza", "Istirahat")

        with self.assertRaises(ValueError):
            self.repo.update_examination(
                appointment_id, "Diagnosis baru", "Tindakan baru"
            )

    def test_update_pemeriksaan_janji_tidak_ditemukan(self):
        with self.assertRaises(AppointmentNotFoundError):
            self.repo.update_examination(9999, "Influenza", "Istirahat")

    def test_batalkan_janji(self):
        appointment_id = self.repo.create_appointment(
            buat_janji(self.pasien, self.dokter)
        )

        self.repo.cancel_appointment(appointment_id)

        tersimpan = self.repo.get_appointment_by_id(appointment_id)
        self.assertEqual(tersimpan.status, "Dibatalkan")

        with self.assertRaises(ValueError):
            self.repo.cancel_appointment(appointment_id)

    def test_batalkan_janji_tidak_ditemukan(self):
        with self.assertRaises(AppointmentNotFoundError):
            self.repo.cancel_appointment(9999)

    def test_ambil_janji_tidak_ditemukan(self):
        with self.assertRaises(AppointmentNotFoundError):
            self.repo.get_appointment_by_id(9999)

    def test_riwayat_pasien_hanya_selesai_dan_terbaru_dulu(self):
        pertama = self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-07",
                waktu="09:00",
            )
        )
        kedua = self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-08",
                waktu="09:00",
            )
        )
        ketiga = self.repo.create_appointment(
            buat_janji(
                self.pasien,
                self.dokter,
                tanggal="2030-01-09",
                waktu="09:00",
            )
        )
        self.repo.update_examination(pertama, "Influenza", "Istirahat")
        self.repo.update_examination(kedua, "Demam", "Obat penurun panas")
        self.repo.cancel_appointment(ketiga)

        riwayat = self.repo.get_patient_history(self.pasien.id)

        self.assertEqual(
            [janji.tanggal for janji in riwayat],
            ["2030-01-08", "2030-01-07"],
        )
        self.assertTrue(
            all(janji.status == "Selesai" for janji in riwayat)
        )

    def test_janji_pasien_belum_tersimpan_ditolak(self):
        pasien_baru = buat_pasien(no_rm="RM-0002", nama="Ani Lestari")

        with self.assertRaises(PatientNotFoundError):
            self.repo.create_appointment(
                buat_janji(pasien_baru, self.dokter)
            )

    def test_janji_dokter_belum_tersimpan_ditolak(self):
        dokter_baru = buat_dokter(nama="Budi Santoso")

        with self.assertRaises(DoctorNotFoundError):
            self.repo.create_appointment(
                buat_janji(self.pasien, dokter_baru)
            )


if __name__ == "__main__":
    unittest.main()
