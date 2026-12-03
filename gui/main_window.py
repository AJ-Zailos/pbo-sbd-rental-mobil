"""
MainWindow (QMainWindow) Sistem Manajemen Rental Mobil:
- Sidebar navigasi kiri terstruktur (tanpa tab tengah atas)
- Pemilih Strategi Tarif dinamis (Polymorphism / Strategy Pattern)
- Default Light Mode dengan dukungan toggle ke Dark Mode
"""
from typing import List
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)
from config.database import DatabaseConnection
from gui.base_page import BasePage
from gui.pages import (
    CustomerPage,
    FleetPage,
    MaintenancePage,
    RentalOperationsPage,
    SqlInspectorPage,
    SqlLogPage,
)
from gui.theme import DARK_THEME, LIGHT_THEME, build_qss
from patterns.pricing_strategy import (
    CorporateMemberPricingStrategy,
    StandardPricingStrategy,
    WeekendSurgePricingStrategy,
)
from services.rental_service import RentalService


class MainWindow(QMainWindow):
    """Jendela utama aplikasi desktop PySide6 Sistem Rental Mobil."""

    def __init__(self, service: RentalService, db: DatabaseConnection, mode_label: str = "IN-MEMORY DEMO"):
        super().__init__()
        self.service = service
        self.db = db
        self.mode_label = mode_label
        self._is_dark = False
        self._nav_buttons: List[QPushButton] = []
        self._pages: List[BasePage] = []

        self.setWindowTitle(f"Sistem Manajemen Rental Mobil — {mode_label}")
        self.resize(1220, 760)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar Rail
        sidebar = QFrame()
        sidebar.setObjectName("SidebarRail")
        sidebar.setFixedWidth(225)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 18, 14, 16)
        sb_layout.setSpacing(6)

        lbl_brand = QLabel("Rental Mobil")
        lbl_brand.setObjectName("BrandTitle")
        lbl_sub = QLabel(mode_label)
        lbl_sub.setObjectName("BrandSubtitle")
        lbl_sub.setWordWrap(True)
        sb_layout.addWidget(lbl_brand)
        sb_layout.addWidget(lbl_sub)
        sb_layout.addSpacing(12)

        lbl_ops = QLabel("OPERASIONAL")
        lbl_ops.setObjectName("SidebarSectionLabel")
        sb_layout.addWidget(lbl_ops)

        self.stack = QStackedWidget()

        page_specs = [
            ("Armada Kendaraan", FleetPage(self.service, self)),
            ("Sewa & Pengembalian", RentalOperationsPage(self.service, self)),
            ("Servis & Mutasi Cabang", MaintenancePage(self.service, self)),
            ("Pelanggan & Refund", CustomerPage(self.service, self)),
            ("Kode SQL SBD", SqlInspectorPage(self.service, self.db, self)),
            ("Log Eksekusi SQL", SqlLogPage(self.service, self.db, self)),
        ]

        for idx, (label, page) in enumerate(page_specs):
            if idx == 4:
                sb_layout.addSpacing(10)
                lbl_db = QLabel("BASIS DATA")
                lbl_db.setObjectName("SidebarSectionLabel")
                sb_layout.addWidget(lbl_db)

            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setProperty("active", idx == 0)
            btn.clicked.connect(lambda checked=False, i=idx: self.switch_page(i))
            sb_layout.addWidget(btn)
            self._nav_buttons.append(btn)
            self._pages.append(page)
            self.stack.addWidget(page)

        sb_layout.addStretch(1)

        # Pemilih Strategi Tarif (Polymorphism)
        lbl_strat = QLabel("STRATEGI TARIF")
        lbl_strat.setObjectName("SidebarSectionLabel")
        self.cmb_strategy = QComboBox()
        self.cmb_strategy.setObjectName("SidebarCombo")
        self.cmb_strategy.addItems(
            [
                "Standard Tariff (100%)",
                "Weekend / Peak (+15%)",
                "Corporate Member (-10%)",
            ]
        )
        self.cmb_strategy.currentIndexChanged.connect(self._on_strategy_changed)

        # Toggle Light / Dark Mode (Default Light Mode)
        self.btn_theme = QPushButton("Tampilan: Mode Terang")
        self.btn_theme.setObjectName("SidebarUtilityBtn")
        self.btn_theme.clicked.connect(self.toggle_theme)

        sb_layout.addWidget(lbl_strat)
        sb_layout.addWidget(self.cmb_strategy)
        sb_layout.addSpacing(6)
        sb_layout.addWidget(self.btn_theme)

        root.addWidget(sidebar)
        root.addWidget(self.stack, 1)

        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.set_status_message("Siap. Pilih menu di sebelah kiri atau jalankan simulasi 4 skenario.")

        # Terapkan Light Mode default & muat data awal
        self.apply_theme(is_dark=False)
        self.db.add_log_listener(lambda _entry: self._pages[-1].refresh())
        self.refresh_all()

    def switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._pages[index].refresh()

    def refresh_all(self) -> None:
        for page in self._pages:
            page.refresh()

    def set_status_message(self, msg: str, is_error: bool = False) -> None:
        prefix = "[DITOLAK] " if is_error else "[SIAP] "
        self.status_bar.showMessage(prefix + msg)

    def _on_strategy_changed(self, index: int) -> None:
        if index == 0:
            self.service.set_pricing_strategy(StandardPricingStrategy())
        elif index == 1:
            self.service.set_pricing_strategy(WeekendSurgePricingStrategy())
        elif index == 2:
            self.service.set_pricing_strategy(CorporateMemberPricingStrategy())
        self.refresh_all()
        self.set_status_message(f"Strategi tarif diubah ke: {self.service.pricing_strategy.strategy_name}")

    def apply_theme(self, is_dark: bool) -> None:
        self._is_dark = is_dark
        tokens = DARK_THEME if is_dark else LIGHT_THEME
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_qss(tokens))
        self.btn_theme.setText("Tampilan: Mode Gelap" if is_dark else "Tampilan: Mode Terang")

    def toggle_theme(self) -> None:
        self.apply_theme(not self._is_dark)
