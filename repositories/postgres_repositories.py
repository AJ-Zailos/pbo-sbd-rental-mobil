"""
Implementasi konkret Repository Pattern untuk PostgreSQL (menggunakan DatabaseConnection Singleton).
Terhubung langsung ke 9 tabel fisik & Stored Procedure `sp_proses_pengembalian_mobil`.
"""
from decimal import Decimal
from typing import Any, Dict, List, Optional
from config.database import DatabaseConnection
from exceptions.errors import BusinessRuleError, NotFoundError
from models.fleet import Maintenance, Vehicle
from models.person import Customer
from models.transaction import Payment, Rental, VehicleReturn
from patterns.entity_factory import EntityFactory
from repositories.base_repository import BaseRepository


class PostgresVehicleRepository(BaseRepository[Vehicle]):
    """Akses data tabel `vehicle` di PostgreSQL."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def find_by_id(self, vehicle_id: int) -> Optional[Vehicle]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM vehicle WHERE vehicle_id = %s;", (vehicle_id,))
            row = cur.fetchone()
            return EntityFactory.create_vehicle(dict(row)) if row else None

    def find_all(self) -> List[Vehicle]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM vehicle ORDER BY vehicle_id ASC;")
            return [EntityFactory.create_vehicle(dict(r)) for r in cur.fetchall()]

    def find_available(self) -> List[Vehicle]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM vehicle WHERE status = 'available' ORDER BY vehicle_id ASC;")
            return [EntityFactory.create_vehicle(dict(r)) for r in cur.fetchall()]

    def transfer_branch(self, vehicle_id: int, target_branch_id: int) -> Vehicle:
        """Mutasi cabang penempatan unit (Skenario Anggota 3)."""
        with self.db.transaction() as cur:
            cur.execute(
                """
                UPDATE vehicle
                SET branch_id = %s,
                    assigned_date = CURRENT_DATE,
                    status = 'available'
                WHERE vehicle_id = %s
                RETURNING *;
                """,
                (target_branch_id, vehicle_id),
            )
            row = cur.fetchone()
            if not row:
                raise NotFoundError(f"Vehicle ID {vehicle_id} tidak ditemukan.")
            return EntityFactory.create_vehicle(dict(row))


class PostgresCustomerRepository(BaseRepository[Customer]):
    """Akses data tabel `customer` di PostgreSQL, termasuk fitur UPSERT NIK."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def find_by_id(self, customer_id: int) -> Optional[Customer]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM customer WHERE customer_id = %s;", (customer_id,))
            row = cur.fetchone()
            return EntityFactory.create_customer(dict(row)) if row else None

    def find_all(self) -> List[Customer]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM customer ORDER BY customer_id ASC;")
            return [EntityFactory.create_customer(dict(r)) for r in cur.fetchall()]

    def upsert_by_nik(self, customer: Customer) -> Customer:
        """Implementasi PostgreSQL UPSERT (Skenario Anggota 4)."""
        customer.validate()
        with self.db.transaction() as cur:
            cur.execute(
                """
                INSERT INTO customer (full_name, nik, phone, email, address, driver_license_no)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (nik) DO UPDATE
                SET full_name = EXCLUDED.full_name,
                    phone = EXCLUDED.phone,
                    address = EXCLUDED.address
                RETURNING *;
                """,
                (
                    customer.full_name,
                    customer.nik,
                    customer.phone,
                    customer.email,
                    customer.address,
                    customer.driver_license_no,
                ),
            )
            return EntityFactory.create_customer(dict(cur.fetchone()))


class PostgresRentalRepository(BaseRepository[Rental]):
    """Repository transaksional ACID untuk operasi lintas tabel di PostgreSQL."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def find_by_id(self, rental_id: int) -> Optional[Rental]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM rental WHERE rental_id = %s;", (rental_id,))
            row = cur.fetchone()
            return EntityFactory.create_rental(dict(row)) if row else None

    def find_all(self) -> List[Rental]:
        with self.db.transaction() as cur:
            cur.execute("SELECT * FROM rental ORDER BY rental_id ASC;")
            return [EntityFactory.create_rental(dict(r)) for r in cur.fetchall()]

    def create_rental_with_payment(
        self,
        rental: Rental,
        payment: Payment,
        lock_vehicle_status: str = "rented",
    ) -> Dict[str, Any]:
        """Skenario Anggota 1: Insert rental, kunci status mobil, dan catat payment dalam 1 transaksi ACID."""
        rental.validate()
        payment.validate()
        with self.db.transaction() as cur:
            cur.execute("SELECT status FROM vehicle WHERE vehicle_id = %s FOR UPDATE;", (rental.vehicle_id,))
            veh = cur.fetchone()
            if not veh:
                raise NotFoundError(f"Vehicle ID {rental.vehicle_id} tidak ditemukan.")
            if veh["status"] != "available":
                raise BusinessRuleError(f"Mobil tidak tersedia (status saat ini: {veh['status']}).")

            cur.execute(
                """
                INSERT INTO rental (
                    customer_id, vehicle_id, employee_id, start_date, end_date,
                    daily_rate_applied, rental_status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *;
                """,
                (
                    rental.customer_id,
                    rental.vehicle_id,
                    rental.employee_id,
                    rental.start_date,
                    rental.end_date,
                    rental.daily_rate_applied,
                    rental.rental_status,
                ),
            )
            created_rental = EntityFactory.create_rental(dict(cur.fetchone()))

            cur.execute(
                "UPDATE vehicle SET status = %s WHERE vehicle_id = %s RETURNING *;",
                (lock_vehicle_status, rental.vehicle_id),
            )
            updated_vehicle = EntityFactory.create_vehicle(dict(cur.fetchone()))

            cur.execute(
                """
                INSERT INTO payment (rental_id, amount, payment_method, payment_status)
                VALUES (%s, %s, %s, %s)
                RETURNING *;
                """,
                (created_rental.rental_id, payment.amount, payment.payment_method, payment.payment_status),
            )
            created_payment = EntityFactory.create_payment(dict(cur.fetchone()))

            return {"rental": created_rental, "vehicle": updated_vehicle, "payment": created_payment}

    def process_vehicle_return(
        self,
        vehicle_return: VehicleReturn,
        penalty_payment_method: str = "transfer",
    ) -> Dict[str, Any]:
        """Skenario Anggota 2: Catat pengembalian (relasi 1:1 UNIQUE), denda, dan pulihkan status unit."""
        vehicle_return.validate()
        with self.db.transaction() as cur:
            cur.execute(
                "SELECT vehicle_id, rental_status FROM rental WHERE rental_id = %s FOR UPDATE;",
                (vehicle_return.rental_id,),
            )
            r_row = cur.fetchone()
            if not r_row:
                raise NotFoundError(f"Rental ID {vehicle_return.rental_id} tidak ditemukan.")
            if r_row["rental_status"] not in ("ongoing", "booked"):
                raise BusinessRuleError(f"Rental sudah selesai/dibatalkan (status: {r_row['rental_status']}).")

            cur.execute(
                """
                INSERT INTO vehicle_return (rental_id, return_date, late_days, penalty_fee, condition_note)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING *;
                """,
                (
                    vehicle_return.rental_id,
                    vehicle_return.return_date,
                    vehicle_return.late_days,
                    vehicle_return.penalty_fee,
                    vehicle_return.condition_note,
                ),
            )
            saved_return = EntityFactory.create_vehicle_return(dict(cur.fetchone()))

            penalty_payment = None
            if saved_return.penalty_fee > Decimal("0"):
                cur.execute(
                    """
                    INSERT INTO payment (rental_id, amount, payment_method, payment_status)
                    VALUES (%s, %s, %s, 'paid')
                    RETURNING *;
                    """,
                    (saved_return.rental_id, saved_return.penalty_fee, penalty_payment_method),
                )
                penalty_payment = EntityFactory.create_payment(dict(cur.fetchone()))

            cur.execute(
                "UPDATE rental SET rental_status = 'completed' WHERE rental_id = %s RETURNING *;",
                (saved_return.rental_id,),
            )
            updated_rental = EntityFactory.create_rental(dict(cur.fetchone()))

            cur.execute(
                "UPDATE vehicle SET status = 'available' WHERE vehicle_id = %s RETURNING *;",
                (r_row["vehicle_id"],),
            )
            updated_vehicle = EntityFactory.create_vehicle(dict(cur.fetchone()))

            return {
                "vehicle_return": saved_return,
                "penalty_payment": penalty_payment,
                "rental": updated_rental,
                "vehicle": updated_vehicle,
            }

    def schedule_maintenance(self, maintenance: Maintenance) -> Dict[str, Any]:
        """Skenario Anggota 3: Catat jadwal servis & kunci status mobil menjadi 'maintenance'."""
        maintenance.validate()
        with self.db.transaction() as cur:
            cur.execute(
                """
                INSERT INTO maintenance (vehicle_id, service_date, description, cost, workshop_name)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING *;
                """,
                (
                    maintenance.vehicle_id,
                    maintenance.service_date,
                    maintenance.description,
                    maintenance.cost,
                    maintenance.workshop_name,
                ),
            )
            saved_maint = EntityFactory.create_maintenance(dict(cur.fetchone()))

            cur.execute(
                "UPDATE vehicle SET status = 'maintenance' WHERE vehicle_id = %s RETURNING *;",
                (maintenance.vehicle_id,),
            )
            updated_vehicle = EntityFactory.create_vehicle(dict(cur.fetchone()))

            return {"maintenance": saved_maint, "vehicle": updated_vehicle}

    def cancel_booking_and_refund(self, rental_id: int) -> Dict[str, Any]:
        """Skenario Anggota 4: Batalkan booking, refund pembayaran, dan lepas status mobil."""
        with self.db.transaction() as cur:
            cur.execute(
                "SELECT vehicle_id, rental_status FROM rental WHERE rental_id = %s FOR UPDATE;",
                (rental_id,),
            )
            r_row = cur.fetchone()
            if not r_row:
                raise NotFoundError(f"Rental ID {rental_id} tidak ditemukan.")
            if r_row["rental_status"] != "booked":
                raise BusinessRuleError("Hanya transaksi berstatus 'booked' yang dapat dibatalkan.")

            cur.execute(
                "UPDATE rental SET rental_status = 'cancelled' WHERE rental_id = %s RETURNING *;",
                (rental_id,),
            )
            updated_rental = EntityFactory.create_rental(dict(cur.fetchone()))

            cur.execute(
                """
                UPDATE payment
                SET payment_status = 'refunded'
                WHERE rental_id = %s AND payment_status = 'paid'
                RETURNING *;
                """,
                (rental_id,),
            )
            pay_row = cur.fetchone()
            refunded_payment = EntityFactory.create_payment(dict(pay_row)) if pay_row else None

            cur.execute(
                "UPDATE vehicle SET status = 'available' WHERE vehicle_id = %s RETURNING *;",
                (r_row["vehicle_id"],),
            )
            updated_vehicle = EntityFactory.create_vehicle(dict(cur.fetchone()))

            return {"rental": updated_rental, "payment": refunded_payment, "vehicle": updated_vehicle}
