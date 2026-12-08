from models import Patient, Doctor, Appointment
from exceptions import (
    AppointmentConflictError,
    AppointmentNotFoundError,
    PatientNotFoundError,
    DoctorNotFoundError,
    DuplicateMedicalRecordError,
)
from .connection import IntegrityError, get_connection


# Query dasar untuk mengambil janji beserta objek pasien dan dokternya.
_QUERY_APPOINTMENT = """
    SELECT
        a.id AS appointment_id,
        a.tanggal,
        a.waktu,
        a.keluhan,
        a.diagnosis,
        a.tindakan,
        a.status,
        p.id AS patient_id,
        p.no_rm,
        p.nama AS patient_nama,
        p.alamat AS patient_alamat,
        p.no_telepon AS patient_telepon,
        p.tanggal_lahir,
        p.jenis_kelamin,
        d.id AS doctor_id,
        d.nama AS doctor_nama,
        d.alamat AS doctor_alamat,
        d.no_telepon AS doctor_telepon,
        d.spesialisasi,
        d.jadwal_praktik
    FROM appointments a
    JOIN patients p ON p.id = a.patient_id
    JOIN doctors d ON d.id = a.doctor_id
"""


class ClinicRepository:
    """Mengelola seluruh operasi CRUD SQLite untuk Pasien, Dokter, dan Janji."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def _connect(self):
        return get_connection(self.db_path) if self.db_path else get_connection()

    # ==========================================
    # CRUD PASIEN (Tanggung Jawab: Anggota 2)
    # ==========================================
    def _row_to_patient(self, row) -> Patient:
        """Mengubah satu baris tabel patients menjadi objek Patient."""
        return Patient(
            patient_id=row["id"],
            no_rm=row["no_rm"],
            nama=row["nama"],
            alamat=row["alamat"] or "",
            no_telepon=row["no_telepon"] or "",
            tanggal_lahir=row["tanggal_lahir"] or "",
            jenis_kelamin=row["jenis_kelamin"] or "",
        )

    def add_patient(self, patient: Patient, conn=None) -> int:
        """Menyimpan pasien baru dan mengembalikan ID hasil insert.

        Parameter ``conn`` dipakai oleh AuthService agar penyimpanan pasien
        dan akun login dapat berjalan dalam satu transaksi.
        """
        koneksi = conn if conn is not None else self._connect()
        try:
            cursor = koneksi.execute(
                """
                INSERT INTO patients
                    (no_rm, nama, alamat, no_telepon, tanggal_lahir, jenis_kelamin)
                VALUES (?, ?, ?, ?, ?, ?)
                RETURNING id
                """,
                (
                    patient.no_rm,
                    patient.nama,
                    patient.alamat,
                    patient.no_telepon,
                    patient.tanggal_lahir,
                    patient.jenis_kelamin,
                ),
            )
            patient.id = int(cursor.fetchone()[0])
            if conn is None:
                koneksi.commit()
            return patient.id
        except IntegrityError as exc:
            if "patients.no_rm" in str(exc).lower():
                raise DuplicateMedicalRecordError(
                    f"Nomor rekam medis '{patient.no_rm}' sudah terdaftar."
                ) from exc
            raise
        finally:
            if conn is None:
                koneksi.close()

    def get_all_patients(self, keyword: str = "") -> list[Patient]:
        """Mengambil seluruh pasien atau menyaring berdasarkan nama/no_rm."""
        keyword = (keyword or "").strip()
        conn = self._connect()
        try:
            if keyword:
                pola = f"%{keyword}%"
                rows = conn.execute(
                    """
                    SELECT * FROM patients
                    WHERE nama LIKE ? OR no_rm LIKE ?
                    ORDER BY nama COLLATE NOCASE, id
                    """,
                    (pola, pola),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM patients ORDER BY nama COLLATE NOCASE, id"
                ).fetchall()
            return [self._row_to_patient(row) for row in rows]
        finally:
            conn.close()

    def get_patient_by_id(self, patient_id: int) -> Patient:
        """Mengambil satu pasien; raise PatientNotFoundError jika tidak ada."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM patients WHERE id = ?", (patient_id,)
            ).fetchone()
            if row is None:
                raise PatientNotFoundError(
                    f"Pasien dengan ID {patient_id} tidak ditemukan."
                )
            return self._row_to_patient(row)
        finally:
            conn.close()

    def get_patient_by_no_rm(self, no_rm: str) -> Patient:
        """Mengambil pasien berdasarkan nomor rekam medis."""
        no_rm = (no_rm or "").strip().upper()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM patients WHERE no_rm = ?", (no_rm,)
            ).fetchone()
            if row is None:
                raise PatientNotFoundError(
                    f"Pasien dengan nomor rekam medis '{no_rm}' tidak ditemukan."
                )
            return self._row_to_patient(row)
        finally:
            conn.close()

    def next_no_rm(self, conn=None) -> str:
        """Membuat nomor rekam medis berikutnya dengan format RM-0001.

        Perhitungan dilakukan di database (satu baris hasil) agar tidak
        perlu memindahkan seluruh nomor rekam medis ke aplikasi.
        """
        koneksi = conn if conn is not None else self._connect()
        try:
            row = koneksi.execute(
                """
                SELECT COALESCE(MAX(CAST(SUBSTR(no_rm, 4) AS INTEGER)), 0)
                    AS nomor_tertinggi
                FROM patients
                WHERE no_rm LIKE 'RM-%'
                """
            ).fetchone()
        finally:
            if conn is None:
                koneksi.close()

        nomor_tertinggi = int(row["nomor_tertinggi"] or 0)
        return f"RM-{nomor_tertinggi + 1:04d}"

    def update_patient(self, patient: Patient) -> None:
        """Memperbarui data pasien; raise PatientNotFoundError jika tidak ada."""
        if patient.id is None:
            raise PatientNotFoundError("Data pasien belum memiliki ID.")

        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                UPDATE patients
                SET no_rm = ?, nama = ?, alamat = ?, no_telepon = ?,
                    tanggal_lahir = ?, jenis_kelamin = ?
                WHERE id = ?
                """,
                (
                    patient.no_rm,
                    patient.nama,
                    patient.alamat,
                    patient.no_telepon,
                    patient.tanggal_lahir,
                    patient.jenis_kelamin,
                    patient.id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise PatientNotFoundError(
                    f"Pasien dengan ID {patient.id} tidak ditemukan."
                )
        except IntegrityError as exc:
            if "patients.no_rm" in str(exc).lower():
                raise DuplicateMedicalRecordError(
                    f"Nomor rekam medis '{patient.no_rm}' sudah terdaftar."
                ) from exc
            raise
        finally:
            conn.close()

    def delete_patient(self, patient_id: int) -> None:
        """Menghapus pasien; raise PatientNotFoundError jika tidak ada."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "DELETE FROM patients WHERE id = ?", (patient_id,)
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise PatientNotFoundError(
                    f"Pasien dengan ID {patient_id} tidak ditemukan."
                )
        finally:
            conn.close()

    # ==========================================
    # CRUD DOKTER (Tanggung Jawab: Anggota 3)
    # ==========================================
    def _row_to_doctor(self, row) -> Doctor:
        """Mengubah satu baris tabel doctors menjadi objek Doctor."""
        return Doctor(
            doctor_id=row["id"],
            nama=row["nama"],
            alamat=row["alamat"] or "",
            no_telepon=row["no_telepon"] or "",
            spesialisasi=row["spesialisasi"],
            jadwal_praktik=row["jadwal_praktik"],
        )

    def add_doctor(self, doctor: Doctor) -> int:
        """Menyimpan dokter baru dan mengembalikan ID hasil insert."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO doctors (nama, alamat, no_telepon, spesialisasi, jadwal_praktik)
                VALUES (?, ?, ?, ?, ?)
                RETURNING id
                """,
                (
                    doctor.nama,
                    doctor.alamat,
                    doctor.no_telepon,
                    doctor.spesialisasi,
                    doctor.jadwal_praktik,
                ),
            )
            doctor.id = int(cursor.fetchone()[0])
            conn.commit()
            return doctor.id
        finally:
            conn.close()

    def get_all_doctors(self) -> list[Doctor]:
        """Mengambil seluruh dokter, diurutkan berdasarkan nama."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM doctors ORDER BY nama COLLATE NOCASE, id"
            ).fetchall()
            return [self._row_to_doctor(row) for row in rows]
        finally:
            conn.close()

    def get_doctor_by_id(self, doctor_id: int) -> Doctor:
        """Mengambil satu dokter; raise DoctorNotFoundError jika tidak ada."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM doctors WHERE id = ?", (doctor_id,)
            ).fetchone()
            if row is None:
                raise DoctorNotFoundError(
                    f"Dokter dengan ID {doctor_id} tidak ditemukan."
                )
            return self._row_to_doctor(row)
        finally:
            conn.close()

    def update_doctor(self, doctor: Doctor) -> None:
        """Memperbarui data dokter; raise DoctorNotFoundError jika tidak ada."""
        if doctor.id is None:
            raise DoctorNotFoundError("Data dokter belum memiliki ID.")

        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                UPDATE doctors
                SET nama = ?, alamat = ?, no_telepon = ?, spesialisasi = ?,
                    jadwal_praktik = ?
                WHERE id = ?
                """,
                (
                    doctor.nama,
                    doctor.alamat,
                    doctor.no_telepon,
                    doctor.spesialisasi,
                    doctor.jadwal_praktik,
                    doctor.id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise DoctorNotFoundError(
                    f"Dokter dengan ID {doctor.id} tidak ditemukan."
                )
        finally:
            conn.close()

    def delete_doctor(self, doctor_id: int) -> None:
        """Menghapus dokter; raise DoctorNotFoundError jika tidak ada."""
        conn = self._connect()
        try:
            cursor = conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise DoctorNotFoundError(
                    f"Dokter dengan ID {doctor_id} tidak ditemukan."
                )
        finally:
            conn.close()

    # ==========================================
    # CRUD JANJI & PEMERIKSAAN (Anggota 4)
    # ==========================================
    def _row_to_appointment(self, row) -> Appointment:
        """Mengubah satu baris join appointments menjadi objek Appointment."""
        patient = Patient(
            patient_id=row["patient_id"],
            no_rm=row["no_rm"],
            nama=row["patient_nama"],
            alamat=row["patient_alamat"] or "",
            no_telepon=row["patient_telepon"] or "",
            tanggal_lahir=row["tanggal_lahir"] or "",
            jenis_kelamin=row["jenis_kelamin"] or "",
        )
        doctor = Doctor(
            doctor_id=row["doctor_id"],
            nama=row["doctor_nama"],
            alamat=row["doctor_alamat"] or "",
            no_telepon=row["doctor_telepon"] or "",
            spesialisasi=row["spesialisasi"],
            jadwal_praktik=row["jadwal_praktik"],
        )
        return Appointment(
            appointment_id=row["appointment_id"],
            patient=patient,
            doctor=doctor,
            tanggal=row["tanggal"],
            waktu=row["waktu"],
            keluhan=row["keluhan"] or "",
            diagnosis=row["diagnosis"] or "",
            tindakan=row["tindakan"] or "",
            status=row["status"] or "Terjadwal",
        )

    def _fetch_appointments(
        self,
        where: str = "",
        params: tuple = (),
        order_by: str = "a.tanggal, a.waktu, a.id",
    ) -> list[Appointment]:
        """Mengambil janji dengan filter opsional dan mengembalikan objeknya."""
        conn = self._connect()
        try:
            query = _QUERY_APPOINTMENT
            if where:
                query += f" WHERE {where}"
            query += f" ORDER BY {order_by}"
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_appointment(row) for row in rows]
        finally:
            conn.close()

    def create_appointment(self, appointment: Appointment) -> int:
        """Menyimpan janji baru dan mengembalikan ID hasil insert.

        Raise AppointmentConflictError jika dokter sudah memiliki janji lain
        pada tanggal dan waktu yang sama (selain janji yang dibatalkan).
        """
        patient_id = appointment.patient.id if appointment.patient is not None else None
        doctor_id = appointment.doctor.id if appointment.doctor is not None else None

        if patient_id is None:
            raise PatientNotFoundError(
                "Data pasien belum tersimpan sehingga janji tidak dapat dibuat."
            )
        if doctor_id is None:
            raise DoctorNotFoundError(
                "Data dokter belum tersimpan sehingga janji tidak dapat dibuat."
            )

        conn = self._connect()
        try:
            bentrok = conn.execute(
                """
                SELECT 1 FROM appointments
                WHERE doctor_id = ? AND tanggal = ? AND waktu = ?
                  AND COALESCE(status, 'Terjadwal') <> 'Dibatalkan'
                LIMIT 1
                """,
                (doctor_id, appointment.tanggal, appointment.waktu),
            ).fetchone()
            if bentrok is not None:
                raise AppointmentConflictError(
                    f"Jadwal dokter {appointment.doctor.nama} pada "
                    f"{appointment.tanggal} pukul {appointment.waktu} "
                    "sudah terisi."
                )

            cursor = conn.execute(
                """
                INSERT INTO appointments
                    (patient_id, doctor_id, tanggal, waktu, keluhan,
                     diagnosis, tindakan, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id
                """,
                (
                    patient_id,
                    doctor_id,
                    appointment.tanggal,
                    appointment.waktu,
                    appointment.keluhan,
                    appointment.diagnosis,
                    appointment.tindakan,
                    appointment.status,
                ),
            )
            appointment.id = int(cursor.fetchone()[0])
            conn.commit()
            return appointment.id
        finally:
            conn.close()

    def get_all_appointments(self) -> list[Appointment]:
        """Mengambil seluruh janji, diurutkan berdasarkan tanggal dan waktu."""
        return self._fetch_appointments()

    def get_appointments_since(self, tanggal: str) -> list[Appointment]:
        """Mengambil janji tidak dibatalkan sejak ``tanggal`` (ISO).

        Dipakai dashboard agar tidak perlu memuat seluruh riwayat janji
        yang terus bertambah.
        """
        return self._fetch_appointments(
            "a.tanggal >= ? AND COALESCE(a.status, 'Terjadwal') <> 'Dibatalkan'",
            (tanggal,),
        )

    def get_appointment_by_id(self, appointment_id: int) -> Appointment:
        """Mengambil satu janji; raise AppointmentNotFoundError jika tidak ada."""
        appointments = self._fetch_appointments("a.id = ?", (appointment_id,))
        if not appointments:
            raise AppointmentNotFoundError(
                f"Janji dengan ID {appointment_id} tidak ditemukan."
            )
        return appointments[0]

    def get_appointments_by_patient(self, patient_id: int) -> list[Appointment]:
        """Mengambil janji milik pasien tertentu."""
        return self._fetch_appointments("a.patient_id = ?", (patient_id,))

    def get_appointments_by_doctor(
        self, doctor_id: int, status: str | None = None
    ) -> list[Appointment]:
        """Mengambil janji milik dokter, opsional disaring berdasarkan status.

        Pemfilteran status di SQL menghindari pengiriman seluruh riwayat
        dokter ketika halaman hanya membutuhkan satu status.
        """
        where = "a.doctor_id = ?"
        params: list = [doctor_id]
        if status:
            where += " AND COALESCE(a.status, 'Terjadwal') = ?"
            params.append(status)
        return self._fetch_appointments(where, tuple(params))

    def get_booked_times(self, doctor_id: int, tanggal: str) -> list[str]:
        """Mengambil slot waktu terisi pada dokter dan tanggal tertentu.

        Janji berstatus 'Dibatalkan' tidak dihitung sebagai slot terisi.
        """
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT waktu FROM appointments
                WHERE doctor_id = ? AND tanggal = ?
                  AND COALESCE(status, 'Terjadwal') <> 'Dibatalkan'
                ORDER BY waktu
                """,
                (doctor_id, tanggal),
            ).fetchall()
            return [row["waktu"] for row in rows]
        finally:
            conn.close()

    def update_examination(
        self, appointment_id: int, diagnosis: str, tindakan: str
    ) -> None:
        """Menyimpan hasil pemeriksaan dan mengubah status menjadi 'Selesai'."""
        appointment = self.get_appointment_by_id(appointment_id)
        appointment.selesaikan_pemeriksaan(diagnosis, tindakan)

        conn = self._connect()
        try:
            cursor = conn.execute(
                """
                UPDATE appointments
                SET diagnosis = ?, tindakan = ?, status = ?
                WHERE id = ?
                """,
                (
                    appointment.diagnosis,
                    appointment.tindakan,
                    appointment.status,
                    appointment_id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AppointmentNotFoundError(
                    f"Janji dengan ID {appointment_id} tidak ditemukan."
                )
        finally:
            conn.close()

    def cancel_appointment(self, appointment_id: int) -> None:
        """Membatalkan janji berstatus 'Terjadwal'."""
        appointment = self.get_appointment_by_id(appointment_id)
        appointment.batalkan_janji()

        conn = self._connect()
        try:
            cursor = conn.execute(
                "UPDATE appointments SET status = ? WHERE id = ?",
                (appointment.status, appointment_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AppointmentNotFoundError(
                    f"Janji dengan ID {appointment_id} tidak ditemukan."
                )
        finally:
            conn.close()

    def get_patient_history(self, patient_id: int) -> list[Appointment]:
        """Mengambil riwayat kunjungan selesai milik pasien, terbaru lebih dulu."""
        return self._fetch_appointments(
            "a.patient_id = ? AND COALESCE(a.status, 'Terjadwal') = 'Selesai'",
            (patient_id,),
            "a.tanggal DESC, a.waktu DESC, a.id DESC",
        )

    # ==========================================
    # STATISTIK DASHBOARD (Anggota 1)
    # ==========================================
    def get_dashboard_counts(self) -> dict[str, int]:
        """Statistik ringkas dashboard dalam satu query.

        Sebelumnya dashboard menjalankan tiga query COUNT terpisah. Satu
        query dengan subselect memangkas jumlah perjalanan ke database
        remote (Turso).
        """
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM patients) AS total_pasien,
                    (SELECT COUNT(*) FROM doctors) AS total_dokter,
                    (
                        SELECT COUNT(*) FROM appointments
                        WHERE COALESCE(status, 'Terjadwal') = 'Terjadwal'
                    ) AS janji_aktif
                """
            ).fetchone()
            return {
                "patients": int(row["total_pasien"]),
                "doctors": int(row["total_dokter"]),
                "active_appointments": int(row["janji_aktif"]),
            }
        finally:
            conn.close()

    def count_patients(self) -> int:
        """Hitung total pasien untuk dashboard admin."""
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) FROM patients").fetchone()
            return int(row[0])
        finally:
            conn.close()

    def count_doctors(self) -> int:
        """Hitung total dokter untuk dashboard admin."""
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) FROM doctors").fetchone()
            return int(row[0])
        finally:
            conn.close()

    def count_active_appointments(self) -> int:
        """Hitung janji berstatus 'Terjadwal'."""
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT COUNT(*) FROM appointments
                WHERE COALESCE(status, 'Terjadwal') = 'Terjadwal'
                """
            ).fetchone()
            return int(row[0])
        finally:
            conn.close()
