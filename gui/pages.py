"""
Implementasi 6 halaman operasional pada PySide6 GUI (turunan BasePage):
1. FleetPage             : Daftar armada kendaraan, filter status, & simulasi 4 anggota
2. RentalOperationsPage  : [Anggota 1] Sewa/Booking & [Anggota 2] Pengembalian + Denda
3. MaintenancePage       : [Anggota 3] Servis Bengkel & Mutasi Cabang
4. CustomerPage          : [Anggota 4] UPSERT Pelanggan (NIK) & Pembatalan/Refund
5. SqlInspectorPage      : Penampil berkas SQL SBD & konsol query SELECT read-only
6. SqlLogPage            : Log transaksi SQL & pemanggilan Stored Procedure real-time
"""
import os
from datetime import date
from decimal import Decimal
from typing import Dict

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config.database import DatabaseConnection
from gui.base_page import BasePage
from services.rental_service import RentalService


def _make_readonly_item(text: str, align=Qt.AlignLeft | Qt.AlignVCenter, mono: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
    item.setTextAlignment(align)
    if mono:
        item.setFont(QFont("JetBrains Mono", 10))
    return item


# =============================================================================
# 1. HALAMAN ARMADA KENDARAAN
# =============================================================================
class FleetPage(BasePage):
    """Halaman utama pemantauan armada kendaraan & kesiapan operasional."""

    def __init__(self, service: RentalService, parent=None):
        super().__init__(service, parent)
        self.btn_demo = QPushButton("Jalankan Simulasi 4 Skenario Anggota")
        self.btn_demo.setObjectName("PrimaryBtn")
        self.btn_demo.clicked.connect(self._run_4_member_simulation)

        self.build_header(
            "Armada Kendaraan",
            "Pantau status unit per cabang, tarif harian, dan ketersediaan armada siap sewa.",
            right_widget=self.btn_demo,
        )

        # Single operational summary strip (bukan 4 kartu identik)
        strip = QFrame()
        strip.setObjectName("OperationalStrip")
        strip_layout = QHBoxLayout(strip)
        strip_layout.setContentsMargins(14, 10, 14, 10)
        strip_layout.setSpacing(16)

        self.lbl_readiness = QLabel("Kesiapan Armada: -")
        self.lbl_readiness.setStyleSheet("font-weight: 700; font-size: 13px;")
        self.lbl_strategy_info = QLabel("Strategi Tarif: Standard Tariff (100%)")
        self.lbl_strategy_info.setObjectName("MonoBadge")

        self.cmb_status_filter = QComboBox()
        self.cmb_status_filter.addItems(["Semua Status", "available", "booked", "rented", "maintenance"])
        self.cmb_status_filter.currentTextChanged.connect(self.refresh)

        strip_layout.addWidget(self.lbl_readiness)
        strip_layout.addWidget(self.lbl_strategy_info)
        strip_layout.addStretch(1)
        strip_layout.addWidget(QLabel("Filter Status:"))
        strip_layout.addWidget(self.cmb_status_filter)
        self.root_layout.addWidget(strip)

        # Tabel Armada
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Nomor Plat", "Kendaraan", "Tahun", "Cabang", "Tarif / Hari (Rp)", "Status"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for col in (0, 1, 3, 4, 5, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.root_layout.addWidget(self.table, 1)

    def refresh(self) -> None:
        all_vehicles = self.service.list_vehicles(only_available=False)
        avail_count = sum(1 for v in all_vehicles if v.is_available())
        self.lbl_readiness.setText(f"Armada Siap Sewa: {avail_count} dari {len(all_vehicles)} unit tersedia")
        self.lbl_strategy_info.setText(f"Tarif Aktif: {self.service.pricing_strategy.strategy_name}")

        selected_filter = self.cmb_status_filter.currentText()
        filtered = (
            all_vehicles
            if selected_filter == "Semua Status"
            else [v for v in all_vehicles if v.status == selected_filter]
        )

        self.table.setRowCount(len(filtered))
        for row_idx, v in enumerate(filtered):
            self.table.setRowHeight(row_idx, 36)
            self.table.setItem(row_idx, 0, _make_readonly_item(str(v.vehicle_id), Qt.AlignCenter, mono=True))
            self.table.setItem(row_idx, 1, _make_readonly_item(v.plate_number, Qt.AlignLeft | Qt.AlignVCenter, mono=True))
            self.table.setItem(row_idx, 2, _make_readonly_item(f"{v.brand} {v.model} ({v.color or '-'})"))
            self.table.setItem(row_idx, 3, _make_readonly_item(str(v.year or "-"), Qt.AlignCenter, mono=True))
            self.table.setItem(row_idx, 4, _make_readonly_item(f"Cabang #{v.branch_id}", Qt.AlignCenter))
            self.table.setItem(
                row_idx,
                5,
                _make_readonly_item(f"{v.daily_rate:,.2f}", Qt.AlignRight | Qt.AlignVCenter, mono=True),
            )
            status_item = _make_readonly_item(v.status.upper(), Qt.AlignCenter, mono=True)
            if v.status == "available":
                status_item.setForeground(QColor("#174A39"))
            elif v.status == "maintenance":
                status_item.setForeground(QColor("#991B1B"))
            elif v.status == "booked":
                status_item.setForeground(QColor("#854D0E"))
            else:
                status_item.setForeground(QColor("#1E40AF"))
            self.table.setItem(row_idx, 6, status_item)

    def _run_4_member_simulation(self) -> None:
        def execute_demo():
            res1 = self.service.create_rental_transaction(
                customer_id=1,
                vehicle_id=1,
                employee_id=1,
                start_date=date(2026, 11, 20),
                end_date=date(2026, 11, 22),
                payment_amount=self.service.pricing_strategy.calculate_rental_total(
                    Decimal("600000.00"), date(2026, 11, 20), date(2026, 11, 22)
                ),
                payment_method="qris",
            )
            self.service.complete_vehicle_return(
                rental_id=res1["rental"].rental_id,
                return_date=date(2026, 11, 24),
                condition_note="Terlambat 2 hari; baret tipis di bumper depan kiri",
            )
            self.service.send_vehicle_to_maintenance(
                vehicle_id=1,
                service_date=date(2026, 11, 25),
                description="Ganti oli mesin, servis rem, poles bumper",
                cost=Decimal("1350000.00"),
                workshop_name="Bengkel Resmi Astra Karawaci",
            )
            self.service.finish_maintenance_and_transfer_branch(vehicle_id=1, target_branch_id=2)
            cust4 = self.service.register_or_update_customer(
                full_name="Rina Wijaya",
                nik="3174022008980002",
                phone="081988887777",
                driver_license_no="SIM-A-100002",
                email="rina@email.com",
                address="Jl. Kemang Raya No. 45",
            )
            res4 = self.service.create_rental_transaction(
                customer_id=cust4.customer_id,
                vehicle_id=2,
                employee_id=1,
                start_date=date(2026, 11, 28),
                end_date=date(2026, 11, 30),
                payment_amount=self.service.pricing_strategy.calculate_rental_total(
                    Decimal("850000.00"), date(2026, 11, 28), date(2026, 11, 30)
                ),
                payment_method="transfer",
                as_booking_only=True,
            )
            self.service.cancel_booking(res4["rental"].rental_id)

        self.run_guarded(
            execute_demo,
            success_msg="Simulasi lengkap 4 skenario anggota berhasil dijalankan. Cek hasil di riwayat & Log SQL.",
        )


# =============================================================================
# 2. HALAMAN TRANSAKSI SEWA & PENGEMBALIAN (ANGGOTA 1 & ANGGOTA 2)
# =============================================================================
class RentalOperationsPage(BasePage):
    """Halaman transaksi penyewaan unit dan berita acara pengembalian + denda."""

    def __init__(self, service: RentalService, parent=None):
        super().__init__(service, parent)
        self.build_header(
            "Sewa & Pengembalian Unit",
            "Catat transaksi penyewaan baru (Anggota 1) serta pengembalian unit dan perhitungan denda otomatis (Anggota 2).",
        )

        forms_row = QHBoxLayout()
        forms_row.setSpacing(14)

        # Panel Kiri: Buat Transaksi Sewa (Anggota 1)
        left_panel = QFrame()
        left_panel.setObjectName("WorkPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 14, 16, 14)
        left_layout.setSpacing(10)

        lbl_l = QLabel("Buat Transaksi Sewa / Booking")
        lbl_l.setObjectName("SectionHeading")
        left_layout.addWidget(lbl_l)

        form_l = QFormLayout()
        form_l.setSpacing(8)
        self.cmb_customer = QComboBox()
        self.cmb_vehicle = QComboBox()
        self.dt_start = QDateEdit(QDate(2026, 12, 1))
        self.dt_start.setCalendarPopup(True)
        self.dt_start.setDisplayFormat("yyyy-MM-dd")
        self.dt_end = QDateEdit(QDate(2026, 12, 3))
        self.dt_end.setCalendarPopup(True)
        self.dt_end.setDisplayFormat("yyyy-MM-dd")
        self.cmb_method = QComboBox()
        self.cmb_method.addItems(["qris", "transfer", "cash", "debit_card", "credit_card"])
        self.chk_booking_only = QCheckBox("Simpan sebagai Booking ('booked') terlebih dahulu")

        self.lbl_estimated_total = QLabel("Estimasi Total: Rp 0.00")
        self.lbl_estimated_total.setObjectName("MonoBadge")

        form_l.addRow("Pelanggan:", self.cmb_customer)
        form_l.addRow("Unit Kendaraan:", self.cmb_vehicle)
        form_l.addRow("Tanggal Mulai:", self.dt_start)
        form_l.addRow("Tanggal Selesai:", self.dt_end)
        form_l.addRow("Metode Bayar:", self.cmb_method)
        form_l.addRow("", self.chk_booking_only)
        form_l.addRow("Tagihan Tarif:", self.lbl_estimated_total)
        left_layout.addLayout(form_l)

        btn_create_rental = QPushButton("Simpan Transaksi Sewa")
        btn_create_rental.setObjectName("PrimaryBtn")
        btn_create_rental.clicked.connect(self._on_create_rental)
        left_layout.addWidget(btn_create_rental)

        self.cmb_vehicle.currentIndexChanged.connect(self._recalculate_estimate)
        self.dt_start.dateChanged.connect(self._recalculate_estimate)
        self.dt_end.dateChanged.connect(self._recalculate_estimate)

        # Panel Kanan: Pengembalian & Denda (Anggota 2)
        right_panel = QFrame()
        right_panel.setObjectName("WorkPanel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 14, 16, 14)
        right_layout.setSpacing(10)

        lbl_r = QLabel("Pengembalian Unit & Hitung Denda")
        lbl_r.setObjectName("SectionHeading")
        right_layout.addWidget(lbl_r)

        form_r = QFormLayout()
        form_r.setSpacing(8)
        self.cmb_active_rental = QComboBox()
        self.dt_return = QDateEdit(QDate(2026, 12, 4))
        self.dt_return.setCalendarPopup(True)
        self.dt_return.setDisplayFormat("yyyy-MM-dd")
        self.txt_condition = QLineEdit()
        self.txt_condition.setPlaceholderText("Contoh: Kondisi bodi baik, bahan bakar penuh")
        self.cmb_penalty_method = QComboBox()
        self.cmb_penalty_method.addItems(["transfer", "qris", "cash", "debit_card", "credit_card"])

        form_r.addRow("Transaksi Aktif:", self.cmb_active_rental)
        form_r.addRow("Tanggal Kembali:", self.dt_return)
        form_r.addRow("Catatan Kondisi:", self.txt_condition)
        form_r.addRow("Metode Denda:", self.cmb_penalty_method)
        right_layout.addLayout(form_r)
        right_layout.addStretch(1)

        btn_return = QPushButton("Proses Pengembalian Unit")
        btn_return.setObjectName("PrimaryBtn")
        btn_return.clicked.connect(self._on_complete_return)
        right_layout.addWidget(btn_return)

        forms_row.addWidget(left_panel, 1)
        forms_row.addWidget(right_panel, 1)
        self.root_layout.addLayout(forms_row)

        # Tabel Riwayat Rental
        lbl_tbl = QLabel("Riwayat Transaksi Penyewaan")
        lbl_tbl.setObjectName("SectionHeading")
        self.root_layout.addWidget(lbl_tbl)

        self.tbl_rentals = QTableWidget(0, 7)
        self.tbl_rentals.setHorizontalHeaderLabels(
            ["Rental ID", "Customer ID", "Vehicle ID", "Mulai", "Selesai", "Total Biaya (Rp)", "Status"]
        )
        self.tbl_rentals.verticalHeader().setVisible(False)
        self.tbl_rentals.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl_rentals.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.root_layout.addWidget(self.tbl_rentals, 1)

    def _recalculate_estimate(self) -> None:
        vid = self.cmb_vehicle.currentData()
        if vid is None:
            self.lbl_estimated_total.setText("Estimasi Total: Rp 0.00")
            return
        veh = self.service.vehicle_repo.find_by_id(vid)
        if not veh:
            return
        s_date = self.dt_start.date().toPython()
        e_date = self.dt_end.date().toPython()
        if e_date < s_date:
            self.lbl_estimated_total.setText("Rentang tanggal tidak valid")
            return
        total = self.service.pricing_strategy.calculate_rental_total(veh.daily_rate, s_date, e_date)
        self.lbl_estimated_total.setText(f"Rp {total:,.2f} ({self.service.pricing_strategy.strategy_name})")

    def refresh(self) -> None:
        self.cmb_customer.blockSignals(True)
        self.cmb_customer.clear()
        for c in self.service.list_customers():
            self.cmb_customer.addItem(f"#{c.customer_id} — {c.full_name} ({c.nik})", c.customer_id)
        self.cmb_customer.blockSignals(False)

        self.cmb_vehicle.blockSignals(True)
        self.cmb_vehicle.clear()
        for v in self.service.list_vehicles(only_available=False):
            self.cmb_vehicle.addItem(
                f"#{v.vehicle_id} — {v.plate_number} ({v.brand} {v.model}) [{v.status}]", v.vehicle_id
            )
        self.cmb_vehicle.blockSignals(False)
        self._recalculate_estimate()

        rentals = self.service.list_rentals()
        self.cmb_active_rental.clear()
        for r in rentals:
            if r.rental_status in ("ongoing", "booked"):
                self.cmb_active_rental.addItem(
                    f"Rental #{r.rental_id} (Cust #{r.customer_id}, Mobil #{r.vehicle_id}, s.d. {r.end_date})",
                    r.rental_id,
                )

        self.tbl_rentals.setRowCount(len(rentals))
        for idx, r in enumerate(rentals):
            self.tbl_rentals.setRowHeight(idx, 34)
            self.tbl_rentals.setItem(idx, 0, _make_readonly_item(f"#{r.rental_id}", Qt.AlignCenter, mono=True))
            self.tbl_rentals.setItem(idx, 1, _make_readonly_item(f"Customer #{r.customer_id}", Qt.AlignCenter))
            self.tbl_rentals.setItem(idx, 2, _make_readonly_item(f"Vehicle #{r.vehicle_id}", Qt.AlignCenter))
            self.tbl_rentals.setItem(idx, 3, _make_readonly_item(r.start_date.isoformat(), Qt.AlignCenter, mono=True))
            self.tbl_rentals.setItem(idx, 4, _make_readonly_item(r.end_date.isoformat(), Qt.AlignCenter, mono=True))
            self.tbl_rentals.setItem(
                idx, 5, _make_readonly_item(f"{r.total_price:,.2f}", Qt.AlignRight | Qt.AlignVCenter, mono=True)
            )
            self.tbl_rentals.setItem(idx, 6, _make_readonly_item(r.rental_status.upper(), Qt.AlignCenter, mono=True))

    def _on_create_rental(self) -> None:
        cid = self.cmb_customer.currentData()
        vid = self.cmb_vehicle.currentData()
        s_date = self.dt_start.date().toPython()
        e_date = self.dt_end.date().toPython()
        method = self.cmb_method.currentText()
        booking_only = self.chk_booking_only.isChecked()

        def action():
            veh = self.service.vehicle_repo.find_by_id(vid)
            rate = veh.daily_rate if veh else Decimal("0")
            total = self.service.pricing_strategy.calculate_rental_total(rate, s_date, e_date)
            self.service.create_rental_transaction(
                customer_id=cid,
                vehicle_id=vid,
                employee_id=1,
                start_date=s_date,
                end_date=e_date,
                payment_amount=total,
                payment_method=method,
                as_booking_only=booking_only,
            )

        self.run_guarded(action, success_msg="Transaksi sewa berhasil dicatat & status unit diperbarui.")

    def _on_complete_return(self) -> None:
        rid = self.cmb_active_rental.currentData()
        if rid is None:
            self.notify("Tidak ada transaksi aktif untuk dikembalikan.", is_error=True)
            return
        ret_date = self.dt_return.date().toPython()
        note = self.txt_condition.text().strip() or "Pengembalian standar"
        method = self.cmb_penalty_method.currentText()

        result_holder = {}

        def action():
            res = self.service.complete_vehicle_return(
                rental_id=rid,
                return_date=ret_date,
                condition_note=note,
                penalty_payment_method=method,
            )
            result_holder["res"] = res

        if self.run_guarded(action):
            vr = result_holder["res"]["vehicle_return"]
            self.notify(
                f"Pengembalian Rental #{rid} selesai — terlambat {vr.late_days} hari, denda Rp {vr.penalty_fee:,.2f}."
            )


# =============================================================================
# 3. HALAMAN SERVIS BENGKEL & MUTASI CABANG (ANGGOTA 3)
# =============================================================================
class MaintenancePage(BasePage):
    """Halaman penjadwalan perawatan bengkel dan mutasi penempatan cabang."""

    def __init__(self, service: RentalService, parent=None):
        super().__init__(service, parent)
        self.build_header(
            "Servis & Mutasi Cabang",
            "Kunci unit ke status perawatan bengkel serta pindahkan penempatan armada antarcabang (Anggota 3).",
        )

        row = QHBoxLayout()
        row.setSpacing(14)

        # Panel 1: Jadwalkan Servis
        p1 = QFrame()
        p1.setObjectName("WorkPanel")
        l1 = QVBoxLayout(p1)
        l1.setContentsMargins(16, 14, 16, 14)
        l1.setSpacing(10)
        h1 = QLabel("Jadwalkan Perawatan Bengkel")
        h1.setObjectName("SectionHeading")
        l1.addWidget(h1)

        f1 = QFormLayout()
        self.cmb_maint_vehicle = QComboBox()
        self.dt_service = QDateEdit(QDate(2026, 12, 5))
        self.dt_service.setCalendarPopup(True)
        self.dt_service.setDisplayFormat("yyyy-MM-dd")
        self.txt_workshop = QLineEdit("Bengkel Resmi Astra Karawaci")
        self.txt_desc = QLineEdit("Ganti oli mesin, pengecekan rem, dan spooring")
        self.txt_cost = QLineEdit("850000")

        f1.addRow("Unit Kendaraan:", self.cmb_maint_vehicle)
        f1.addRow("Tanggal Servis:", self.dt_service)
        f1.addRow("Nama Bengkel:", self.txt_workshop)
        f1.addRow("Deskripsi:", self.txt_desc)
        f1.addRow("Biaya Servis (Rp):", self.txt_cost)
        l1.addLayout(f1)

        btn_maint = QPushButton("Kunci Unit ke Status Maintenance")
        btn_maint.setObjectName("PrimaryBtn")
        btn_maint.clicked.connect(self._on_schedule_maintenance)
        l1.addWidget(btn_maint)

        # Panel 2: Mutasi Cabang
        p2 = QFrame()
        p2.setObjectName("WorkPanel")
        l2 = QVBoxLayout(p2)
        l2.setContentsMargins(16, 14, 16, 14)
        l2.setSpacing(10)
        h2 = QLabel("Selesai Servis & Mutasi Cabang")
        h2.setObjectName("SectionHeading")
        l2.addWidget(h2)

        f2 = QFormLayout()
        self.cmb_transfer_vehicle = QComboBox()
        self.cmb_target_branch = QComboBox()
        self.cmb_target_branch.addItem("Cabang #1 — Lippo Karawaci (Tangerang)", 1)
        self.cmb_target_branch.addItem("Cabang #2 — Pondok Indah (Jakarta Selatan)", 2)

        f2.addRow("Unit Kendaraan:", self.cmb_transfer_vehicle)
        f2.addRow("Cabang Tujuan:", self.cmb_target_branch)
        l2.addLayout(f2)
        l2.addStretch(1)

        btn_transfer = QPushButton("Aktifkan & Mutasi ke Cabang Tujuan")
        btn_transfer.setObjectName("PrimaryBtn")
        btn_transfer.clicked.connect(self._on_transfer_branch)
        l2.addWidget(btn_transfer)

        row.addWidget(p1, 1)
        row.addWidget(p2, 1)
        self.root_layout.addLayout(row)
        self.root_layout.addStretch(1)

    def refresh(self) -> None:
        vehicles = self.service.list_vehicles(only_available=False)
        self.cmb_maint_vehicle.clear()
        self.cmb_transfer_vehicle.clear()
        for v in vehicles:
            label = f"#{v.vehicle_id} — {v.plate_number} ({v.brand} {v.model}) | Cabang #{v.branch_id} [{v.status}]"
            self.cmb_maint_vehicle.addItem(label, v.vehicle_id)
            self.cmb_transfer_vehicle.addItem(label, v.vehicle_id)

    def _on_schedule_maintenance(self) -> None:
        vid = self.cmb_maint_vehicle.currentData()
        srv_date = self.dt_service.date().toPython()
        workshop = self.txt_workshop.text().strip()
        desc = self.txt_desc.text().strip()
        cost = Decimal(self.txt_cost.text().strip())

        self.run_guarded(
            lambda: self.service.send_vehicle_to_maintenance(vid, srv_date, desc, cost, workshop),
            success_msg=f"Unit #{vid} dijadwalkan servis & status berubah menjadi 'maintenance'.",
        )

    def _on_transfer_branch(self) -> None:
        vid = self.cmb_transfer_vehicle.currentData()
        branch_id = self.cmb_target_branch.currentData()
        self.run_guarded(
            lambda: self.service.finish_maintenance_and_transfer_branch(vid, branch_id),
            success_msg=f"Unit #{vid} selesai servis, dimutasi ke Cabang #{branch_id}, dan berstatus 'available'.",
        )


# =============================================================================
# 4. HALAMAN PELANGGAN & PEMBATALAN BOOKING (ANGGOTA 4)
# =============================================================================
class CustomerPage(BasePage):
    """Halaman UPSERT data pelanggan (ON CONFLICT NIK) dan pembatalan booking + refund."""

    def __init__(self, service: RentalService, parent=None):
        super().__init__(service, parent)
        self.build_header(
            "Pelanggan & Pembatalan Booking",
            "Registrasi atau pembaruan kontak pelanggan berbasis NIK (UPSERT) serta pembatalan booking dengan refund otomatis (Anggota 4).",
        )

        row = QHBoxLayout()
        row.setSpacing(14)

        # Panel UPSERT Pelanggan
        p1 = QFrame()
        p1.setObjectName("WorkPanel")
        l1 = QVBoxLayout(p1)
        l1.setContentsMargins(16, 14, 16, 14)
        l1.setSpacing(8)
        h1 = QLabel("Registrasi / Perbarui Pelanggan (UPSERT NIK)")
        h1.setObjectName("SectionHeading")
        l1.addWidget(h1)

        f1 = QFormLayout()
        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Nama lengkap sesuai KTP")
        self.txt_nik = QLineEdit()
        self.txt_nik.setPlaceholderText("16 digit angka NIK")
        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("Nomor HP aktif")
        self.txt_sim = QLineEdit()
        self.txt_sim.setPlaceholderText("Contoh: SIM-A-100003")
        self.txt_email = QLineEdit()
        self.txt_email.setPlaceholderText("Opsional")
        self.txt_address = QLineEdit()
        self.txt_address.setPlaceholderText("Alamat domisili")

        f1.addRow("Nama Lengkap:", self.txt_name)
        f1.addRow("NIK (16 Digit):", self.txt_nik)
        f1.addRow("No. Telepon:", self.txt_phone)
        f1.addRow("Nomor SIM:", self.txt_sim)
        f1.addRow("Email:", self.txt_email)
        f1.addRow("Alamat:", self.txt_address)
        l1.addLayout(f1)

        btn_upsert = QPushButton("Simpan / Perbarui Data Pelanggan")
        btn_upsert.setObjectName("PrimaryBtn")
        btn_upsert.clicked.connect(self._on_upsert_customer)
        l1.addWidget(btn_upsert)

        # Panel Pembatalan Booking
        p2 = QFrame()
        p2.setObjectName("WorkPanel")
        l2 = QVBoxLayout(p2)
        l2.setContentsMargins(16, 14, 16, 14)
        l2.setSpacing(10)
        h2 = QLabel("Pembatalan Booking & Refund")
        h2.setObjectName("SectionHeading")
        l2.addWidget(h2)

        f2 = QFormLayout()
        self.cmb_booked_rental = QComboBox()
        f2.addRow("Booking Aktif:", self.cmb_booked_rental)
        l2.addLayout(f2)
        l2.addStretch(1)

        btn_cancel = QPushButton("Batalkan Booking & Refund Dana")
        btn_cancel.setObjectName("DangerBtn")
        btn_cancel.clicked.connect(self._on_cancel_booking)
        l2.addWidget(btn_cancel)

        row.addWidget(p1, 2)
        row.addWidget(p2, 1)
        self.root_layout.addLayout(row)

        # Tabel Pelanggan
        self.tbl_customers = QTableWidget(0, 6)
        self.tbl_customers.setHorizontalHeaderLabels(["ID", "Nama Lengkap", "NIK", "Telepon", "No. SIM", "Alamat"])
        self.tbl_customers.verticalHeader().setVisible(False)
        self.tbl_customers.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl_customers.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.root_layout.addWidget(self.tbl_customers, 1)

    def refresh(self) -> None:
        customers = self.service.list_customers()
        self.tbl_customers.setRowCount(len(customers))
        for idx, c in enumerate(customers):
            self.tbl_customers.setRowHeight(idx, 34)
            self.tbl_customers.setItem(idx, 0, _make_readonly_item(f"#{c.customer_id}", Qt.AlignCenter, mono=True))
            self.tbl_customers.setItem(idx, 1, _make_readonly_item(c.full_name))
            self.tbl_customers.setItem(idx, 2, _make_readonly_item(c.nik, Qt.AlignCenter, mono=True))
            self.tbl_customers.setItem(idx, 3, _make_readonly_item(c.phone, Qt.AlignCenter, mono=True))
            self.tbl_customers.setItem(idx, 4, _make_readonly_item(c.driver_license_no, Qt.AlignCenter, mono=True))
            self.tbl_customers.setItem(idx, 5, _make_readonly_item(c.address or "-"))

        self.cmb_booked_rental.clear()
        for r in self.service.list_rentals():
            if r.rental_status == "booked":
                self.cmb_booked_rental.addItem(
                    f"Rental #{r.rental_id} — Cust #{r.customer_id}, Mobil #{r.vehicle_id} (Rp {r.total_price:,.0f})",
                    r.rental_id,
                )

    def _on_upsert_customer(self) -> None:
        self.run_guarded(
            lambda: self.service.register_or_update_customer(
                full_name=self.txt_name.text(),
                nik=self.txt_nik.text(),
                phone=self.txt_phone.text(),
                driver_license_no=self.txt_sim.text(),
                email=self.txt_email.text() or None,
                address=self.txt_address.text() or None,
            ),
            success_msg="Data pelanggan berhasil disimpan / diperbarui via UPSERT NIK.",
        )

    def _on_cancel_booking(self) -> None:
        rid = self.cmb_booked_rental.currentData()
        if rid is None:
            self.notify("Tidak ada transaksi berstatus 'booked' untuk dibatalkan.", is_error=True)
            return
        self.run_guarded(
            lambda: self.service.cancel_booking(rid),
            success_msg=f"Booking #{rid} dibatalkan, pembayaran diubah menjadi 'refunded', dan unit kembali tersedia.",
        )


# =============================================================================
# 5. HALAMAN KODE SQL SBD & KONSOL QUERY
# =============================================================================
class SqlInspectorPage(BasePage):
    """Menampilkan skrip SQL SBD (DDL, 4 Studi Kasus ACID, Query Kompleks & Trigger)."""

    def __init__(self, service: RentalService, db: DatabaseConnection, parent=None):
        super().__init__(service, parent)
        self.db = db
        self.build_header(
            "Kode SQL & Konsol Query",
            "Inspeksi skrip DDL 9 tabel, transaksi ACID 4 anggota, serta uji query SELECT read-only ke PostgreSQL.",
        )

        splitter = QSplitter(Qt.Horizontal)

        # Kiri: Daftar Skrip SQL
        left_box = QFrame()
        left_box.setObjectName("WorkPanel")
        l_layout = QVBoxLayout(left_box)
        l_layout.setContentsMargins(14, 14, 14, 14)
        l_layout.setSpacing(8)

        lbl_pick = QLabel("Pilih Berkas Skrip SBD:")
        lbl_pick.setObjectName("FieldLabel")
        self.cmb_sql_files = QComboBox()
        self.sql_contents: Dict[str, str] = self._load_sql_files()
        for fname in self.sql_contents:
            self.cmb_sql_files.addItem(fname)
        self.cmb_sql_files.currentTextChanged.connect(self._on_file_selected)

        self.viewer = QPlainTextEdit()
        self.viewer.setObjectName("CodeEditor")
        self.viewer.setReadOnly(True)

        btn_copy = QPushButton("Salin Skrip ke Clipboard")
        btn_copy.setObjectName("SecondaryBtn")
        btn_copy.clicked.connect(self._copy_script)

        l_layout.addWidget(lbl_pick)
        l_layout.addWidget(self.cmb_sql_files)
        l_layout.addWidget(self.viewer, 1)
        l_layout.addWidget(btn_copy)

        # Kanan: Konsol Query SELECT Read-Only
        right_box = QFrame()
        right_box.setObjectName("WorkPanel")
        r_layout = QVBoxLayout(right_box)
        r_layout.setContentsMargins(14, 14, 14, 14)
        r_layout.setSpacing(8)

        lbl_console = QLabel("Konsol Query Read-Only (SELECT / WITH):")
        lbl_console.setObjectName("FieldLabel")
        self.console_input = QPlainTextEdit()
        self.console_input.setObjectName("CodeEditor")
        self.console_input.setMaximumHeight(130)
        self.console_input.setPlainText(
            "SELECT r.rental_id, c.full_name, v.plate_number, r.total_price, r.rental_status\n"
            "FROM rental r\n"
            "JOIN customer c ON r.customer_id = c.customer_id\n"
            "JOIN vehicle v ON r.vehicle_id = v.vehicle_id\n"
            "ORDER BY r.rental_id ASC;"
        )

        btn_exec = QPushButton("Jalankan Query SELECT")
        btn_exec.setObjectName("PrimaryBtn")
        btn_exec.clicked.connect(self._run_console_query)

        self.result_table = QTableWidget(0, 0)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setEditTriggers(QAbstractItemView.NoEditTriggers)

        r_layout.addWidget(lbl_console)
        r_layout.addWidget(self.console_input)
        r_layout.addWidget(btn_exec)
        r_layout.addWidget(self.result_table, 1)

        splitter.addWidget(left_box)
        splitter.addWidget(right_box)
        splitter.setSizes([520, 480])
        self.root_layout.addWidget(splitter, 1)

        if self.cmb_sql_files.count() > 0:
            self._on_file_selected(self.cmb_sql_files.currentText())

    def _load_sql_files(self) -> Dict[str, str]:
        db_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database")
        loaded = {}
        preferred = [
            "TRD_Rental_Mobil_DDL_v1.sql",
            "Studi_Kasus_4_Anggota_Rental_Mobil.sql",
            "SBD_Deliverable_4_5_Query_Trigger_Procedure.sql",
        ]
        for fname in preferred:
            fpath = os.path.join(db_dir, fname)
            if os.path.exists(fpath):
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    loaded[fname] = f.read()
        if not loaded:
            loaded["(Skrip SQL belum ditemukan di folder database/)"] = "-- Pastikan folder database/ berisi berkas .sql"
        return loaded

    def _on_file_selected(self, fname: str) -> None:
        self.viewer.setPlainText(self.sql_contents.get(fname, ""))

    def _copy_script(self) -> None:
        QApplication.clipboard().setText(self.viewer.toPlainText())
        self.notify("Skrip SQL disalin ke clipboard.")

    def _run_console_query(self) -> None:
        sql_text = self.console_input.toPlainText()
        rows_holder = {}

        def action():
            rows_holder["rows"] = self.db.execute_readonly_select(sql_text)

        if self.run_guarded(action):
            rows = rows_holder["rows"]
            if not rows:
                self.result_table.setRowCount(0)
                self.result_table.setColumnCount(0)
                self.notify("Query berhasil dijalankan (0 baris).")
                return
            cols = list(rows[0].keys())
            self.result_table.setColumnCount(len(cols))
            self.result_table.setHorizontalHeaderLabels(cols)
            self.result_table.setRowCount(len(rows))
            for r_idx, row in enumerate(rows):
                self.result_table.setRowHeight(r_idx, 32)
                for c_idx, col in enumerate(cols):
                    self.result_table.setItem(r_idx, c_idx, _make_readonly_item(str(row[col]), mono=True))
            self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            self.notify(f"Query berhasil: {len(rows)} baris ditampilkan.")


# =============================================================================
# 6. HALAMAN LOG TRANSAKSI SQL REAL-TIME
# =============================================================================
class SqlLogPage(BasePage):
    """Menampilkan log perintah SQL, transaksi ACID, dan pemanggilan Stored Procedure."""

    def __init__(self, service: RentalService, db: DatabaseConnection, parent=None):
        super().__init__(service, parent)
        self.db = db

        btn_clear = QPushButton("Bersihkan Log")
        btn_clear.setObjectName("SecondaryBtn")
        btn_clear.clicked.connect(self._clear_logs)

        self.build_header(
            "Log Eksekusi SQL",
            "Rekaman transaksi ACID (COMMIT / ROLLBACK), durasi eksekusi (ms), dan status aturan database.",
            right_widget=btn_clear,
        )

        self.tbl_logs = QTableWidget(0, 6)
        self.tbl_logs.setHorizontalHeaderLabels(["Waktu", "Jenis", "Target", "Durasi (ms)", "Status", "Ringkasan & SQL"])
        self.tbl_logs.verticalHeader().setVisible(False)
        self.tbl_logs.setEditTriggers(QAbstractItemView.NoEditTriggers)
        header = self.tbl_logs.horizontalHeader()
        header.setSectionResizeMode(5, QHeaderView.Stretch)
        for col in (0, 1, 2, 3, 4):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.root_layout.addWidget(self.tbl_logs, 1)

    def refresh(self) -> None:
        logs = list(reversed(self.db.sql_logs))
        self.tbl_logs.setRowCount(len(logs))
        for idx, entry in enumerate(logs):
            self.tbl_logs.setRowHeight(idx, 36)
            self.tbl_logs.setItem(idx, 0, _make_readonly_item(entry.timestamp, Qt.AlignCenter, mono=True))
            self.tbl_logs.setItem(idx, 1, _make_readonly_item(entry.kind, Qt.AlignCenter, mono=True))
            self.tbl_logs.setItem(idx, 2, _make_readonly_item(entry.target, Qt.AlignLeft | Qt.AlignVCenter, mono=True))
            self.tbl_logs.setItem(
                idx, 3, _make_readonly_item(f"{entry.duration_ms:.2f}", Qt.AlignRight | Qt.AlignVCenter, mono=True)
            )
            st_item = _make_readonly_item("OK" if entry.ok else "ERR", Qt.AlignCenter, mono=True)
            st_item.setForeground(QColor("#174A39" if entry.ok else "#991B1B"))
            self.tbl_logs.setItem(idx, 4, st_item)
            self.tbl_logs.setItem(idx, 5, _make_readonly_item(f"{entry.message}  |  {entry.sql}"))

    def _clear_logs(self) -> None:
        self.db.clear_logs()
        self.refresh()
        self.notify("Log SQL dibersihkan.")
