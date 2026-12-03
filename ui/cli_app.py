"""
Antarmuka konsol interaktif untuk operasional Sistem Rental Mobil.
Menangkap seluruh `RentalAppError` di satu tempat sehingga aplikasi tidak crash
dan menampilkan alasan penolakan yang jelas kepada pengguna.
"""
from datetime import date
from decimal import Decimal
from typing import Optional
from config.database import DatabaseConnection
from exceptions.errors import RentalAppError
from patterns.pricing_strategy import (
    CorporateMemberPricingStrategy,
    StandardPricingStrategy,
    WeekendSurgePricingStrategy,
)
from services.rental_service import RentalService


class RentalCLIApp:
    """Aplikasi konsol interaktif untuk operasional Sistem Rental Mobil."""

    def __init__(
        self,
        service: RentalService,
        mode_label: str = "IN-MEMORY DEMO",
        db: Optional[DatabaseConnection] = None,
    ):
        self.service = service
        self.mode_label = mode_label
        self.db = db

    def run(self) -> None:
        while True:
            print("\n" + "=" * 72)
            print(f"  SISTEM MANAJEMEN RENTAL MOBIL (OOP + PostgreSQL) [{self.mode_label}]")
            print(f"  Strategi Tarif Aktif: {self.service.pricing_strategy.strategy_name}")
            print("=" * 72)
            print("  1. Lihat Daftar Armada Kendaraan")
            print("  2. Lihat Daftar Pelanggan & Transaksi Rental")
            print("  3. [Anggota 1] Buat Transaksi Sewa & Serah Terima Unit")
            print("  4. [Anggota 2] Proses Pengembalian Mobil & Hitung Denda")
            print("  5. [Anggota 3] Jadwalkan Servis Bengkel & Mutasi Cabang")
            print("  6. [Anggota 4] UPSERT Pelanggan Lama & Pembatalan/Refund")
            print("  7. Ganti Strategi Tarif (Polymorphism / Strategy Pattern)")
            print("  8. Jalankan Simulasi Otomatis 4 Skenario Lengkap")
            print("  9. Lihat Log Transaksi SQL PostgreSQL")
            print("  0. Keluar")
            print("-" * 72)

            choice = input("Pilih menu [0-9]: ").strip()
            try:
                if choice == "1":
                    self._show_vehicles()
                elif choice == "2":
                    self._show_customers_and_rentals()
                elif choice == "3":
                    self._handle_create_rental()
                elif choice == "4":
                    self._handle_return_vehicle()
                elif choice == "5":
                    self._handle_maintenance_and_transfer()
                elif choice == "6":
                    self._handle_upsert_and_cancel()
                elif choice == "7":
                    self._handle_switch_strategy()
                elif choice == "8":
                    self.run_full_4_member_demo()
                elif choice == "9":
                    self._show_sql_logs()
                elif choice == "0":
                    print("Terima kasih. Aplikasi ditutup.")
                    break
                else:
                    print("[!] Pilihan tidak valid.")
            except RentalAppError as exc:
                print(f"[DITOLAK - {type(exc).__name__}] {exc}")
            except Exception as exc:
                print(f"[ERROR INPUT] {exc}")

    def _show_vehicles(self) -> None:
        print("\n--- DAFTAR ARMADA KENDARAAN ---")
        for v in self.service.list_vehicles():
            print(
                f"ID={v.vehicle_id} | {v.plate_number:<10} | {v.brand} {v.model:<13} | "
                f"Cabang={v.branch_id} | Rp {v.daily_rate:>10,.2f}/hari | Status={v.status}"
            )

    def _show_customers_and_rentals(self) -> None:
        print("\n--- DAFTAR PELANGGAN ---")
        for c in self.service.list_customers():
            print(f"ID={c.customer_id} | {c.full_name:<15} | NIK={c.nik} | HP={c.phone} | Alamat={c.address}")

        print("\n--- DAFTAR TRANSAKSI RENTAL ---")
        rentals = self.service.list_rentals()
        if not rentals:
            print("(Belum ada transaksi rental)")
        for r in rentals:
            print(
                f"Rental #{r.rental_id} | Cust={r.customer_id} | Veh={r.vehicle_id} | "
                f"{r.start_date} s.d. {r.end_date} ({r.duration_days} hari) | "
                f"Total=Rp {r.total_price:>10,.2f} | Status={r.rental_status}"
            )

    def _handle_create_rental(self) -> None:
        self._show_vehicles()
        cid = int(input("Customer ID: "))
        vid = int(input("Vehicle ID: "))
        eid = int(input("Employee ID [default 1]: ") or "1")
        s_date = date.fromisoformat(input("Tanggal Mulai (YYYY-MM-DD): ").strip())
        e_date = date.fromisoformat(input("Tanggal Selesai (YYYY-MM-DD): ").strip())
        amount = Decimal(input("Nominal Pembayaran (Rp): ").strip())
        method = input("Metode Bayar (cash/transfer/qris/debit_card/credit_card) [qris]: ").strip() or "qris"

        res = self.service.create_rental_transaction(cid, vid, eid, s_date, e_date, amount, method)
        r = res["rental"]
        print(f"[OK] Rental #{r.rental_id} berhasil! Total=Rp {r.total_price:,.2f}, Status Mobil={res['vehicle'].status}")

    def _handle_return_vehicle(self) -> None:
        rid = int(input("Rental ID yang dikembalikan: "))
        ret_date = date.fromisoformat(input("Tanggal Pengembalian Aktual (YYYY-MM-DD): ").strip())
        note = input("Catatan Kondisi Kendaraan: ").strip()
        res = self.service.complete_vehicle_return(rid, ret_date, note)
        vr = res["vehicle_return"]
        print(
            f"[OK] Pengembalian dicatat! Terlambat={vr.late_days} hari, "
            f"Denda=Rp {vr.penalty_fee:,.2f}, Status Rental={res['rental'].rental_status}"
        )

    def _handle_maintenance_and_transfer(self) -> None:
        vid = int(input("Vehicle ID untuk servis: "))
        srv_date = date.fromisoformat(input("Tanggal Servis (YYYY-MM-DD): ").strip())
        desc = input("Deskripsi Servis: ").strip()
        cost = Decimal(input("Biaya Servis (Rp): ").strip())
        workshop = input("Nama Bengkel: ").strip()
        self.service.send_vehicle_to_maintenance(vid, srv_date, desc, cost, workshop)
        print(f"[OK] Mobil #{vid} dikunci dalam status 'maintenance'.")

        target_branch = int(input("Pindahkan ke Branch ID tujuan setelah servis selesai: "))
        veh = self.service.finish_maintenance_and_transfer_branch(vid, target_branch)
        print(f"[OK] Mobil #{vid} dimutasi ke Cabang #{veh.branch_id} & status kembali '{veh.status}'.")

    def _handle_upsert_and_cancel(self) -> None:
        print("1) UPSERT Pelanggan (ON CONFLICT NIK)  2) Batalkan Booking & Refund")
        sub = input("Pilih [1/2]: ").strip()
        if sub == "1":
            name = input("Nama Lengkap: ").strip()
            nik = input("NIK (16 digit): ").strip()
            phone = input("No. HP Baru: ").strip()
            sim = input("No. SIM: ").strip()
            addr = input("Alamat Baru: ").strip()
            cust = self.service.register_or_update_customer(name, nik, phone, sim, address=addr)
            print(f"[OK] Data pelanggan tersimpan/diperbarui: {cust.to_dict()}")
        elif sub == "2":
            rid = int(input("Rental ID berstatus 'booked' yang dibatalkan: "))
            res = self.service.cancel_booking(rid)
            print(f"[OK] Rental #{rid} dibatalkan ({res['rental'].rental_status}), Payment={res['payment'].payment_status}")

    def _handle_switch_strategy(self) -> None:
        print("Pilih Strategi Tarif:")
        print("  1. Standard Tariff (100%)")
        print("  2. Weekend / Peak Season (+15%)")
        print("  3. Corporate Member (-10%)")
        opt = input("Pilih [1-3]: ").strip()
        if opt == "1":
            self.service.set_pricing_strategy(StandardPricingStrategy())
        elif opt == "2":
            self.service.set_pricing_strategy(WeekendSurgePricingStrategy())
        elif opt == "3":
            self.service.set_pricing_strategy(CorporateMemberPricingStrategy())
        print(f"[OK] Strategi aktif sekarang: {self.service.pricing_strategy.strategy_name}")

    def _show_sql_logs(self) -> None:
        print("\n--- LOG TRANSAKSI SQL ---")
        if not self.db or not self.db.sql_logs:
            print("(Belum ada log PostgreSQL — jalankan 'python main.py --pg' untuk mode live DB)")
            return
        for entry in self.db.sql_logs:
            status = "OK" if entry.ok else "ERR"
            print(f"[{entry.timestamp}] {entry.kind:<12} | {entry.duration_ms:>6.2f} ms | {status} | {entry.message}")

    def run_full_4_member_demo(self) -> None:
        """Menjalankan simulasi lengkap 4 studi kasus anggota secara berurutan."""
        print("\n=== SIMULASI LENGKAP 4 STUDI KASUS ANGGOTA ===")
        res1 = self.service.create_rental_transaction(
            customer_id=1,
            vehicle_id=1,
            employee_id=1,
            start_date=date(2026, 11, 20),
            end_date=date(2026, 11, 22),
            payment_amount=Decimal("1800000.00"),
            payment_method="qris",
        )
        print(f"[Anggota 1] Rental #{res1['rental'].rental_id} dibuat -> Total Rp {res1['rental'].total_price:,.2f}, Mobil={res1['vehicle'].status}")

        res2 = self.service.complete_vehicle_return(
            rental_id=res1["rental"].rental_id,
            return_date=date(2026, 11, 24),
            condition_note="Terlambat 2 hari; baret tipis di bumper depan kiri",
        )
        print(f"[Anggota 2] Pengembalian selesai -> Terlambat {res2['vehicle_return'].late_days} hari, Denda Rp {res2['vehicle_return'].penalty_fee:,.2f}")

        self.service.send_vehicle_to_maintenance(
            vehicle_id=1,
            service_date=date(2026, 11, 25),
            description="Ganti oli mesin, servis rem, poles bumper",
            cost=Decimal("1350000.00"),
            workshop_name="Bengkel Resmi Astra Karawaci",
        )
        veh3 = self.service.finish_maintenance_and_transfer_branch(vehicle_id=1, target_branch_id=2)
        print(f"[Anggota 3] Servis selesai & mutasi ke Cabang #{veh3.branch_id}, Status={veh3.status}")

        cust4 = self.service.register_or_update_customer(
            full_name="Rina Wijaya",
            nik="3174022008980002",
            phone="081988887777",
            driver_license_no="SIM-A-100002",
            email="rina@email.com",
            address="Jl. Kemang Raya No. 45",
        )
        res4_book = self.service.create_rental_transaction(
            customer_id=cust4.customer_id,
            vehicle_id=2,
            employee_id=1,
            start_date=date(2026, 11, 28),
            end_date=date(2026, 11, 30),
            payment_amount=Decimal("2550000.00"),
            payment_method="transfer",
            as_booking_only=True,
        )
        res4_cancel = self.service.cancel_booking(res4_book["rental"].rental_id)
        print(
            f"[Anggota 4] UPSERT HP={cust4.phone}, Booking #{res4_book['rental'].rental_id} dibatalkan -> "
            f"Rental={res4_cancel['rental'].rental_status}, Payment={res4_cancel['payment'].payment_status}"
        )
