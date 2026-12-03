"""
In-Memory Repository Implementation (Pilar Polymorphism & Repository Pattern):
Memungkinkan seluruh skenario bisnis, GUI demo, & unit test dijalankan secara instan
tanpa server PostgreSQL eksternal, sambil mencatat ekuivalen SQL ke DatabaseConnection.
"""
from copy import deepcopy
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from config.database import DatabaseConnection
from exceptions.errors import BusinessRuleError, NotFoundError
from models.fleet import Branch, Category, Maintenance, Vehicle
from models.person import Customer, Employee
from models.transaction import Payment, Rental, VehicleReturn
from repositories.base_repository import BaseRepository


class InMemoryDataStore:
    """Penyimpanan data terpusat di memori dengan seed data master."""

    def __init__(self):
        self.categories: Dict[int, Category] = {
            1: Category("MPV", 7, "Mobil keluarga 7 penumpang", category_id=1),
            2: Category("SUV", 7, "Mobil tangguh untuk perjalanan jauh", category_id=2),
            3: Category("City Car", 5, "Mobil kompak hemat bahan bakar", category_id=3),
        }
        self.branches: Dict[int, Branch] = {
            1: Branch("Cabang Lippo Karawaci", "Tangerang", "Jl. Boulevard Palem Raya No. 10", "021-5461001", branch_id=1),
            2: Branch("Cabang Pondok Indah", "Jakarta Selatan", "Jl. Metro Pondok Indah No. 25", "021-7502002", branch_id=2),
        }
        self.employees: Dict[int, Employee] = {
            1: Employee(1, "Andi Pratama", "Rental Officer", "081210001001", date(2024, 3, 1), employee_id=1),
            2: Employee(2, "Siti Rahma", "Branch Admin", "081210001002", date(2024, 6, 15), employee_id=2),
        }
        self.vehicles: Dict[int, Vehicle] = {
            1: Vehicle(1, 1, "B 1234 KWC", "Toyota", "Innova Zenix", Decimal("600000.00"), 2024, "Hitam", "available", vehicle_id=1),
            2: Vehicle(2, 1, "B 5678 KWC", "Mitsubishi", "Pajero Sport", Decimal("850000.00"), 2023, "Putih", "available", vehicle_id=2),
            3: Vehicle(3, 2, "B 9012 JKS", "Honda", "Brio RS", Decimal("350000.00"), 2024, "Merah", "available", vehicle_id=3),
        }
        self.customers: Dict[int, Customer] = {
            1: Customer("Budi Santoso", "3671011205950001", "081311112222", "SIM-A-100001", "budi@email.com", "Perumahan Karawaci Blok A2", customer_id=1),
            2: Customer("Rina Wijaya", "3174022008980002", "081333334444", "SIM-A-100002", "rina@email.com", "Jl. Radio Dalam No. 8", customer_id=2),
        }
        self.rentals: Dict[int, Rental] = {}
        self.payments: Dict[int, Payment] = {}
        self.returns: Dict[int, VehicleReturn] = {}
        self.maintenances: Dict[int, Maintenance] = {}


class MemoryVehicleRepository(BaseRepository[Vehicle]):
    def __init__(self, store: InMemoryDataStore):
        self.store = store
        self.db = DatabaseConnection()

    def find_by_id(self, vehicle_id: int) -> Optional[Vehicle]:
        return self.store.vehicles.get(vehicle_id)

    def find_all(self) -> List[Vehicle]:
        return list(self.store.vehicles.values())

    def find_available(self) -> List[Vehicle]:
        return [v for v in self.store.vehicles.values() if v.is_available()]

    def transfer_branch(self, vehicle_id: int, target_branch_id: int) -> Vehicle:
        veh = self.find_by_id(vehicle_id)
        if not veh:
            raise NotFoundError(f"Vehicle ID {vehicle_id} tidak ditemukan.")
        veh.transfer_branch(target_branch_id)
        self.db.record_log(
            "UPDATE",
            f"UPDATE vehicle SET branch_id = {target_branch_id}, assigned_date = CURRENT_DATE, status = 'available' WHERE vehicle_id = {vehicle_id};",
            0.4,
            True,
            f"Unit {veh.plate_number} dimutasi ke Cabang #{target_branch_id}",
            target="vehicle",
        )
        return veh


class MemoryCustomerRepository(BaseRepository[Customer]):
    def __init__(self, store: InMemoryDataStore):
        self.store = store
        self.db = DatabaseConnection()

    def find_by_id(self, customer_id: int) -> Optional[Customer]:
        return self.store.customers.get(customer_id)

    def find_all(self) -> List[Customer]:
        return list(self.store.customers.values())

    def upsert_by_nik(self, customer: Customer) -> Customer:
        customer.validate()
        for existing in self.store.customers.values():
            if existing.nik == customer.nik:
                existing.full_name = customer.full_name
                existing.phone = customer.phone
                existing.address = customer.address
                self.db.record_log(
                    "UPSERT",
                    f"INSERT INTO customer (...) VALUES ('{customer.full_name}', '{customer.nik}', ...) ON CONFLICT (nik) DO UPDATE SET phone = '{customer.phone}', address = '{customer.address}';",
                    0.5,
                    True,
                    f"Data pelanggan NIK {customer.nik} diperbarui (ON CONFLICT)",
                    target="customer",
                )
                return existing
        new_id = max(self.store.customers.keys(), default=0) + 1
        customer.customer_id = new_id
        self.store.customers[new_id] = customer
        self.db.record_log(
            "INSERT",
            f"INSERT INTO customer (full_name, nik, phone, driver_license_no) VALUES ('{customer.full_name}', '{customer.nik}', '{customer.phone}', '{customer.driver_license_no}');",
            0.5,
            True,
            f"Pelanggan baru #{new_id} ({customer.full_name}) terdaftar",
            target="customer",
        )
        return customer


class MemoryRentalRepository(BaseRepository[Rental]):
    def __init__(self, store: InMemoryDataStore):
        self.store = store
        self.db = DatabaseConnection()

    def find_by_id(self, rental_id: int) -> Optional[Rental]:
        return self.store.rentals.get(rental_id)

    def find_all(self) -> List[Rental]:
        return list(self.store.rentals.values())

    def create_rental_with_payment(
        self,
        rental: Rental,
        payment: Payment,
        lock_vehicle_status: str = "rented",
    ) -> Dict[str, Any]:
        rental.validate()
        payment.validate()
        veh = self.store.vehicles.get(rental.vehicle_id)
        if not veh:
            raise NotFoundError(f"Vehicle ID {rental.vehicle_id} tidak ditemukan.")
        if not veh.is_available():
            self.db.record_log(
                "ROLLBACK",
                f"SELECT status FROM vehicle WHERE vehicle_id = {rental.vehicle_id} FOR UPDATE;",
                0.2,
                False,
                f"Ditolak: Mobil {veh.plate_number} berstatus '{veh.status}'",
                target="rental",
            )
            raise BusinessRuleError(f"Mobil {veh.plate_number} tidak tersedia (status: {veh.status}).")

        backup_vehicles = deepcopy(self.store.vehicles)
        backup_rentals = deepcopy(self.store.rentals)
        backup_payments = deepcopy(self.store.payments)

        try:
            new_rental_id = max(self.store.rentals.keys(), default=0) + 1
            rental.rental_id = new_rental_id
            self.store.rentals[new_rental_id] = rental

            if lock_vehicle_status == "booked":
                veh.lock_for_booking()
            else:
                veh.lock_for_rental()

            new_payment_id = max(self.store.payments.keys(), default=0) + 1
            payment.payment_id = new_payment_id
            payment.rental_id = new_rental_id
            self.store.payments[new_payment_id] = payment

            self.db.record_log(
                "COMMIT",
                f"BEGIN; INSERT INTO rental (...) VALUES ({rental.customer_id}, {rental.vehicle_id}, ...); UPDATE vehicle SET status = '{lock_vehicle_status}' WHERE vehicle_id = {rental.vehicle_id}; INSERT INTO payment (...) VALUES ({new_rental_id}, {payment.amount}, '{payment.payment_method}', 'paid'); COMMIT;",
                1.1,
                True,
                f"Rental #{new_rental_id} dibuat & unit {veh.plate_number} dikunci ('{lock_vehicle_status}')",
                target="rental + vehicle + payment",
            )
            return {"rental": rental, "vehicle": veh, "payment": payment}
        except Exception:
            self.store.vehicles = backup_vehicles
            self.store.rentals = backup_rentals
            self.store.payments = backup_payments
            raise

    def process_vehicle_return(
        self,
        vehicle_return: VehicleReturn,
        penalty_payment_method: str = "transfer",
    ) -> Dict[str, Any]:
        vehicle_return.validate()
        rental = self.find_by_id(vehicle_return.rental_id)
        if not rental:
            raise NotFoundError(f"Rental ID {vehicle_return.rental_id} tidak ditemukan.")
        for existing_ret in self.store.returns.values():
            if existing_ret.rental_id == vehicle_return.rental_id:
                self.db.record_log(
                    "ROLLBACK",
                    f"INSERT INTO vehicle_return (rental_id, return_date) VALUES ({vehicle_return.rental_id}, '{vehicle_return.return_date}');",
                    0.2,
                    False,
                    f"Pelanggaran UNIQUE(rental_id={vehicle_return.rental_id}) pada relasi 1:1",
                    target="vehicle_return",
                )
                raise BusinessRuleError(
                    f"Duplicate key: vehicle_return untuk rental_id={vehicle_return.rental_id} sudah ada (Relasi 1:1)."
                )

        new_ret_id = max(self.store.returns.keys(), default=0) + 1
        vehicle_return.return_id = new_ret_id
        self.store.returns[new_ret_id] = vehicle_return

        penalty_payment = None
        if vehicle_return.penalty_fee > Decimal("0"):
            new_pay_id = max(self.store.payments.keys(), default=0) + 1
            penalty_payment = Payment(
                payment_id=new_pay_id,
                rental_id=rental.rental_id,
                amount=vehicle_return.penalty_fee,
                payment_method=penalty_payment_method,
                payment_status="paid",
            )
            self.store.payments[new_pay_id] = penalty_payment

        rental.rental_status = "completed"
        veh = self.store.vehicles[rental.vehicle_id]
        veh.release_to_available()

        self.db.record_log(
            "CALL",
            f"CALL sp_proses_pengembalian_mobil({rental.rental_id}, '{vehicle_return.return_date}', '{vehicle_return.condition_note or ''}', '{penalty_payment_method}');",
            1.3,
            True,
            f"Rental #{rental.rental_id} selesai (terlambat {vehicle_return.late_days} hari, denda Rp {vehicle_return.penalty_fee:,.0f})",
            target="sp_proses_pengembalian_mobil",
        )
        return {
            "vehicle_return": vehicle_return,
            "penalty_payment": penalty_payment,
            "rental": rental,
            "vehicle": veh,
        }

    def schedule_maintenance(self, maintenance: Maintenance) -> Dict[str, Any]:
        maintenance.validate()
        veh = self.store.vehicles.get(maintenance.vehicle_id)
        if not veh:
            raise NotFoundError(f"Vehicle ID {maintenance.vehicle_id} tidak ditemukan.")
        veh.send_to_maintenance()
        new_m_id = max(self.store.maintenances.keys(), default=0) + 1
        maintenance.maintenance_id = new_m_id
        self.store.maintenances[new_m_id] = maintenance
        self.db.record_log(
            "COMMIT",
            f"BEGIN; INSERT INTO maintenance (vehicle_id, service_date, cost, workshop_name) VALUES ({maintenance.vehicle_id}, '{maintenance.service_date}', {maintenance.cost}, '{maintenance.workshop_name}'); UPDATE vehicle SET status = 'maintenance' WHERE vehicle_id = {maintenance.vehicle_id}; COMMIT;",
            0.8,
            True,
            f"Servis #{new_m_id} dijadwalkan & mobil {veh.plate_number} dikunci ('maintenance')",
            target="maintenance + vehicle",
        )
        return {"maintenance": maintenance, "vehicle": veh}

    def cancel_booking_and_refund(self, rental_id: int) -> Dict[str, Any]:
        rental = self.find_by_id(rental_id)
        if not rental:
            raise NotFoundError(f"Rental ID {rental_id} tidak ditemukan.")
        if rental.rental_status != "booked":
            raise BusinessRuleError("Hanya transaksi berstatus 'booked' yang bisa dibatalkan.")

        rental.rental_status = "cancelled"
        refunded_payment = None
        for pay in self.store.payments.values():
            if pay.rental_id == rental_id and pay.payment_status == "paid":
                pay.payment_status = "refunded"
                refunded_payment = pay

        veh = self.store.vehicles[rental.vehicle_id]
        veh.release_to_available()
        self.db.record_log(
            "COMMIT",
            f"BEGIN; UPDATE rental SET rental_status = 'cancelled' WHERE rental_id = {rental_id}; UPDATE payment SET payment_status = 'refunded' WHERE rental_id = {rental_id}; UPDATE vehicle SET status = 'available' WHERE vehicle_id = {rental.vehicle_id}; COMMIT;",
            0.9,
            True,
            f"Booking #{rental_id} dibatalkan, pembayaran refunded, unit {veh.plate_number} tersedia",
            target="rental + payment + vehicle",
        )
        return {"rental": rental, "payment": refunded_payment, "vehicle": veh}
