"""
Superclass `BasePage(QWidget)` untuk seluruh halaman antarmuka GUI (Pilar Inheritance & Polymorphism).
MainWindow memanggil `page.refresh()` secara seragam tanpa mengetahui detail widget internal tiap halaman.
"""
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)
from exceptions.errors import RentalAppError
from services.rental_service import RentalService


class BasePage(QWidget):
    """Kelas dasar untuk setiap halaman kerja di dalam MainWindow."""

    def __init__(self, service: RentalService, parent=None):
        super().__init__(parent)
        self.service = service
        self._main_window = parent
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(24, 20, 24, 20)
        self.root_layout.setSpacing(14)

    def build_header(self, title: str, subtitle: str, right_widget: QWidget = None) -> None:
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        lbl_title = QLabel(title)
        lbl_title.setObjectName("PageTitle")
        lbl_sub = QLabel(subtitle)
        lbl_sub.setObjectName("PageSubtitle")
        text_col.addWidget(lbl_title)
        text_col.addWidget(lbl_sub)

        header_row.addLayout(text_col, 1)
        if right_widget is not None:
            header_row.addWidget(right_widget)
        self.root_layout.addLayout(header_row)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("max-height: 1px;")
        self.root_layout.addWidget(divider)

    def refresh(self) -> None:
        """Method polimorfik yang di-override oleh tiap halaman turunan."""

    def notify(self, message: str, is_error: bool = False) -> None:
        if self._main_window is not None and hasattr(self._main_window, "set_status_message"):
            self._main_window.set_status_message(message, is_error=is_error)

    def run_guarded(self, action_fn, success_msg: str = "") -> bool:
        """Menjalankan aksi service dan menerjemahkan RentalAppError menjadi pesan jelas."""
        try:
            action_fn()
            if success_msg:
                self.notify(success_msg, is_error=False)
            if self._main_window is not None and hasattr(self._main_window, "refresh_all"):
                self._main_window.refresh_all()
            else:
                self.refresh()
            return True
        except RentalAppError as exc:
            self.notify(f"{type(exc).__name__}: {exc}", is_error=True)
            QMessageBox.warning(self, f"Validasi / Aturan Bisnis ({type(exc).__name__})", str(exc))
            return False
        except Exception as exc:
            self.notify(f"Kesalahan input: {exc}", is_error=True)
            QMessageBox.critical(self, "Kesalahan Input", str(exc))
            return False
