import os
import tempfile
import unittest

try:
    from streamlit.testing.v1 import AppTest
except ModuleNotFoundError:  # pragma: no cover - Streamlit wajib terpasang
    AppTest = None

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_PATH = os.path.join(PROJECT_ROOT, "main.py")


@unittest.skipIf(AppTest is None, "Streamlit AppTest tidak tersedia")
class TestAplikasiStreamlit(unittest.TestCase):
    """Pengujian integrasi antarmuka Streamlit (Anggota 1 & integrasi)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.cwd_lama = os.getcwd()
        os.chdir(self.temp_dir.name)
        self.addCleanup(lambda: os.chdir(self.cwd_lama))

        self.app = AppTest.from_file(MAIN_PATH, default_timeout=60)
        self.app.run()

    def _header_text(self) -> str:
        return " | ".join(header.value for header in self.app.header)

    def _pastikan_tanpa_exception(self) -> None:
        errors = [str(error.value) for error in self.app.exception]
        self.assertEqual(errors, [])

    def _login(self, username: str, password: str) -> None:
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Username"
        ).set_value(username)
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Password"
        ).set_value(password)
        next(
            button for button in self.app.button if button.label == "Masuk"
        ).click()
        self.app.run()

    def _goto(self, menu: str) -> None:
        self.app.sidebar.radio[0].set_value(menu)
        self.app.run()

    def test_halaman_login_tampil(self):
        self._pastikan_tanpa_exception()
        self.assertIn("Sistem Manajemen Klinik", self._header_text())
        self.assertEqual(
            [tab.label for tab in self.app.tabs],
            ["Masuk", "Daftar Pasien"],
        )

    def test_login_admin_dan_navigasi_halaman(self):
        self._login("admin", "admin123")
        self._pastikan_tanpa_exception()
        self.assertIn("Dashboard Klinik", self._header_text())

        for menu in (
            "Manajemen Pasien",
            "Manajemen Dokter",
            "Janji & Pemeriksaan",
            "Riwayat Kunjungan",
            "Manajemen Akun",
            "Akun Saya",
        ):
            self._goto(menu)
            self._pastikan_tanpa_exception()

        self._goto("Manajemen Akun")
        self.assertIn("Manajemen Akun", self._header_text())
        self.assertGreater(len(self.app.dataframe), 0)

    def test_registrasi_pasien_lalu_login(self):
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Username *"
        ).set_value("pasien.baru")
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Password *"
        ).set_value("rahasia123")
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Konfirmasi password *"
        ).set_value("rahasia123")
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "Nama lengkap *"
        ).set_value("Pasien Baru")
        next(
            widget
            for widget in self.app.text_input
            if widget.label == "No. Telepon"
        ).set_value("081234567890")
        next(
            widget
            for widget in self.app.selectbox
            if widget.key == "daftar_pasien_tanggal"
        ).set_value(1)
        next(
            widget
            for widget in self.app.selectbox
            if widget.key == "daftar_pasien_bulan"
        ).set_value(1)
        pilihan_tahun = next(
            widget
            for widget in self.app.selectbox
            if widget.key == "daftar_pasien_tahun"
        )
        self.assertIn("1900", pilihan_tahun.options)
        pilihan_tahun.set_value(2000)

        next(
            button for button in self.app.button if button.label == "Daftar"
        ).click()
        self.app.run()
        self._pastikan_tanpa_exception()
        self.assertTrue(
            any(
                "Registrasi berhasil" in message.value
                for message in self.app.success
            )
        )

        self._login("pasien.baru", "rahasia123")
        self._pastikan_tanpa_exception()
        self.assertIn("Dashboard Pasien", self._header_text())

        self._goto("Akun Saya")
        self._pastikan_tanpa_exception()
        self.assertIn("Akun Saya", self._header_text())


if __name__ == "__main__":
    unittest.main()
