"""
Deliverable PBO No. 9: Unit Test untuk Method-Method Kritis Sistem Rental Mobil.
Jalankan dengan perintah:
  pytest -v
  atau: python -m unittest discover -s tests -v
"""
import unittest
from datetime import date
from decimal import Decimal

from config.database import DatabaseConnection
from exceptions.errors import BusinessRuleError, NotFoundError, RentalAppError, ValidationError
from models.base_entity import BaseEntity
from models.fleet import Vehicle
from models.person import Customer, Employee, Person
from models.transaction import Rental
from patterns.entity_factory import EntityFactory
from patterns.pricing_strategy import (
    CorporateMemberPricingStrategy,
    StandardPricingStrategy,
    WeekendSurgePricingStrategy,
)
from repositories.memory_repositories import (
    InMemoryDataStore,
    MemoryCustomerRepository,
    MemoryRentalRepository,
    MemoryVehicleRepository,
)
from services.rental_service import RentalService


class TestRentalSystemCriticalMethods(unittest.TestCase):
    """Pengujian unit untuk kalkulasi tarif, denda, validasi constraint, dan transaksi bisnis."""

    def setUp(self):
        self.store = InMemoryDataStore()
        self.service = RentalService(
            vehicle_repo=MemoryVehicleRepository(self.store),
            customer_repo=MemoryCustomerRepository(self.store),
            rental_repo=MemoryRentalRepository(self.store),
            pricing_strategy=StandardPricingStrategy(),
        )

    def tearDown(self):
        DatabaseConnection.reset_instance()

    # UT-01: Perhitungan durasi & total harga sewa inklusif
    def test_01_inclusive_rental_duration_and_price(self):
        same_day = Rental(1, 1, 1, date(2026, 11, 20), date(2026, 11, 20), Decimal("600000.00"))
        self.assertEqual(same_day.duration_days, 1)
        self.assertEqual(same_day.total_price, Decimal("600000.00"))

        three_days = Rental(1, 1, 1, date(2026, 11, 20), date(2026, 11, 22), Decimal("600000.00"))
        self.assertEqual(three_days.duration_days, 3)
        self.assertEqual(three_days.total_price, Decimal("1800000.00"))

    # UT-02: Validasi constraint tanggal (chk_rental_dates: end_date >= start_date)
    def test_02_invalid_rental_date_range_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Rental(1, 1, 1, date(2026, 11, 25), date(2026, 11, 20), Decimal("600000.00"))

    # UT-03: Polymorphism & Strategy Pattern (Standard, Weekend Surge, Corporate)
    def test_03_pricing_strategies_polymorphism(self):
        rate = Decimal("600000.00")
        s_date, e_date = date(2026, 11, 20), date(2026, 11, 22)

        standard = StandardPricingStrategy()
        weekend = WeekendSurgePricingStrategy()
        corporate = CorporateMemberPricingStrategy()

        self.assertEqual(standard.calculate_rental_total(rate, s_date, e_date), Decimal("1800000.00"))
        self.assertEqual(weekend.calculate_rental_total(rate, s_date, e_date), Decimal("2070000.00"))
        self.assertEqual(corporate.calculate_rental_total(rate, s_date, e_date), Decimal("1620000.00"))

    # UT-04: Perhitungan denda keterlambatan (late_days & penalty_fee) & pencegahan return ganda (1:1)
    def test_04_late_return_penalty_and_unique_return_rule(self):
        res1 = self.service.create_rental_transaction(
            customer_id=1,
            vehicle_id=1,
            employee_id=1,
            start_date=date(2026, 11, 20),
            end_date=date(2026, 11, 22),
            payment_amount=Decimal("1800000.00"),
        )
        res2 = self.service.complete_vehicle_return(
            rental_id=res1["rental"].rental_id,
            return_date=date(2026, 11, 24),
            condition_note="Baret bumper depan",
        )
        self.assertEqual(res2["vehicle_return"].late_days, 2)
        self.assertEqual(res2["vehicle_return"].penalty_fee, Decimal("1200000.00"))
        self.assertEqual(res2["rental"].rental_status, "completed")
        self.assertEqual(res2["vehicle"].status, "available")

        # Percobaan pengembalian kedua untuk rental_id sama harus ditolak (Relasi 1:1)
        with self.assertRaises(BusinessRuleError):
            self.service.complete_vehicle_return(
                rental_id=res1["rental"].rental_id,
                return_date=date(2026, 11, 25),
                condition_note="Duplikat",
            )

    # UT-05: Pencegahan double booking & validasi enkapsulasi entitas
    def test_05_double_booking_prevented_and_entity_validation(self):
        self.service.create_rental_transaction(
            customer_id=1,
            vehicle_id=1,
            employee_id=1,
            start_date=date(2026, 11, 20),
            end_date=date(2026, 11, 22),
            payment_amount=Decimal("1800000.00"),
        )
        with self.assertRaises(BusinessRuleError):
            self.service.create_rental_transaction(
                customer_id=2,
                vehicle_id=1,
                employee_id=1,
                start_date=date(2026, 11, 21),
                end_date=date(2026, 11, 23),
                payment_amount=Decimal("1800000.00"),
            )

        with self.assertRaises(ValidationError):
            Customer("Test User", "12345", "08123456789", "SIM-001")

        with self.assertRaises(ValidationError):
            Vehicle(1, 1, "B 9999 XYZ", "Toyota", "Avanza", Decimal("-100000"))

    # UT-06: Skenario Anggota 3 (Maintenance & Mutasi Cabang) dan Anggota 4 (UPSERT & Cancel Refund)
    def test_06_maintenance_transfer_and_upsert_cancel_refund(self):
        self.service.send_vehicle_to_maintenance(
            vehicle_id=1,
            service_date=date(2026, 11, 25),
            description="Ganti oli & servis rem",
            cost=Decimal("1350000.00"),
            workshop_name="Astra Karawaci",
        )
        self.assertEqual(self.store.vehicles[1].status, "maintenance")

        transferred = self.service.finish_maintenance_and_transfer_branch(vehicle_id=1, target_branch_id=2)
        self.assertEqual(transferred.branch_id, 2)
        self.assertEqual(transferred.status, "available")

        updated_cust = self.service.register_or_update_customer(
            full_name="Rina Wijaya",
            nik="3174022008980002",
            phone="081988887777",
            driver_license_no="SIM-A-100002",
            address="Jl. Kemang Raya No. 45",
        )
        self.assertEqual(updated_cust.customer_id, 2)
        self.assertEqual(updated_cust.phone, "081988887777")

        booked = self.service.create_rental_transaction(
            customer_id=2,
            vehicle_id=2,
            employee_id=1,
            start_date=date(2026, 11, 28),
            end_date=date(2026, 11, 30),
            payment_amount=Decimal("2550000.00"),
            as_booking_only=True,
        )
        cancelled = self.service.cancel_booking(booked["rental"].rental_id)
        self.assertEqual(cancelled["rental"].rental_status, "cancelled")
        self.assertEqual(cancelled["payment"].payment_status, "refunded")
        self.assertEqual(cancelled["vehicle"].status, "available")

    # UT-07: Abstraction (ABC tidak dapat diinstansiasi) & Inheritance Polymorphism
    def test_07_abstraction_and_inheritance_polymorphism(self):
        with self.assertRaises(TypeError):
            BaseEntity()

        cust = self.store.customers[1]
        emp = self.store.employees[1]
        self.assertIsInstance(cust, Person)
        self.assertIsInstance(emp, Person)
        self.assertIn("Customer", cust.get_role_label())
        self.assertIn("Employee", emp.get_role_label())

    # UT-08: Singleton Pattern DatabaseConnection & Factory Pattern
    def test_08_singleton_and_entity_factory(self):
        db1 = DatabaseConnection(host="localhost", dbname="postgres")
        db2 = DatabaseConnection(host="otherhost", dbname="otherdb")
        self.assertIs(db1, db2)

        veh = EntityFactory.create_vehicle({
            "vehicle_id": 10,
            "category_id": 1,
            "branch_id": 1,
            "plate_number": "b 7777 tes",
            "brand": "Toyota",
            "model": "Avanza",
            "daily_rate": "400000.00",
        })
        self.assertEqual(veh.plate_number, "B 7777 TES")
        with self.assertRaises(NotFoundError):
            self.service.cancel_booking(999)


    # UT-09: GUI Design Tokens (Light & Dark Mode) dan SQL Logger
    def test_09_gui_theme_tokens_and_sql_logger(self):
        from gui.theme import DARK_THEME, LIGHT_THEME, build_qss

        light_qss = build_qss(LIGHT_THEME)
        dark_qss = build_qss(DARK_THEME)
        self.assertIn("#F7F8F7", light_qss)
        self.assertIn("#131715", dark_qss)

        # Pastikan aktivitas service tercatat di SQL Logger
        self.service.register_or_update_customer(
            full_name="Rina Wijaya",
            nik="3174022008980002",
            phone="081900001111",
            driver_license_no="SIM-A-100002",
        )
        db = DatabaseConnection()
        self.assertTrue(len(db.sql_logs) >= 1)
        self.assertEqual(db.sql_logs[-1].kind, "UPSERT")


if __name__ == "__main__":
    unittest.main()
