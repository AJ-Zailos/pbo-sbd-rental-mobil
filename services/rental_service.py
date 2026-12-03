"""
Service Layer (Business Logic) Sistem Rental Mobil:
Mengorkestrasi entitas domain, PricingStrategy (Polymorphism), dan Repository
untuk menjalankan 4 skenario studi kasus operasional secara terstruktur.
"""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from exceptions.errors import BusinessRuleError, NotFoundError, ValidationError
from models.fleet import Maintenance, Vehicle
from models.person import Customer
from models.transaction import Payment, Rental, VehicleReturn
from patterns.pricing_strategy import PricingStrategy, StandardPricingStrategy


class RentalService:
    """Layanan bisnis utama aplikasi Sistem Rental Mobil."""

    def __init__(
        self,
        vehicle_repo,
        customer_repo,
        rental_repo,
        pricing_strategy: Optional[PricingStrategy] = None,
    ):
        self.vehicle_repo = vehicle_repo
        self.customer_repo = customer_repo
        self.rental_repo = rental_repo
        self.pricing_strategy: PricingStrategy = pricing_strategy or StandardPricingStrategy()

    def set_pricing_strategy(self, strategy: PricingStrategy) -> None:
        """Mengganti strategi perhitungan harga secara dinamis (Strategy Pattern)."""
        self.pricing_strategy = strategy

    def list_vehicles(self, only_available: bool = False) -> List[Vehicle]:
        return self.vehicle_repo.find_available() if only_available else self.vehicle_repo.find_all()

    def list_customers(self) -> List[Customer]:
        return self.customer_repo.find_all()

    def list_rentals(self) -> List[Rental]:
        return self.rental_repo.find_all()

    # SKENARIO ANGGOTA 1: Pemesanan, Penguncian Unit & Verifikasi Pembayaran
    def create_rental_transaction(
        self,
        customer_id: int,
        vehicle_id: int,
        employee_id: int,
        start_date: date,
        end_date: date,
        payment_amount: Decimal,
        payment_method: str = "qris",
        as_booking_only: bool = False,
    ) -> Dict[str, Any]:
        vehicle = self.vehicle_repo.find_by_id(vehicle_id)
        if not vehicle:
            raise NotFoundError(f"Kendaraan ID {vehicle_id} tidak ditemukan.")
        if not vehicle.is_available():
            raise BusinessRuleError(f"Kendaraan {vehicle.plate_number} sedang tidak tersedia (status: {vehicle.status}).")

        expected_total = self.pricing_strategy.calculate_rental_total(
            vehicle.daily_rate, start_date, end_date
        )
        paid = Decimal(str(payment_amount)).quantize(Decimal("0.01"))
        if paid != expected_total:
            raise ValidationError(
                f"Nominal pembayaran tidak sesuai! Seharusnya Rp {expected_total:,.2f}, "
                f"tetapi diinput Rp {paid:,.2f}."
            )

        days = (end_date - start_date).days + 1
        effective_daily_rate = (expected_total / Decimal(days)).quantize(Decimal("0.01"))

        rental = Rental(
            customer_id=customer_id,
            vehicle_id=vehicle_id,
            employee_id=employee_id,
            start_date=start_date,
            end_date=end_date,
            daily_rate_applied=effective_daily_rate,
            rental_status="booked" if as_booking_only else "ongoing",
            total_price=expected_total,
        )
        payment = Payment(
            rental_id=0,
            amount=paid,
            payment_method=payment_method,
            payment_status="paid",
        )
        lock_status = "booked" if as_booking_only else "rented"
        return self.rental_repo.create_rental_with_payment(
            rental=rental,
            payment=payment,
            lock_vehicle_status=lock_status,
        )

    # SKENARIO ANGGOTA 2: Pengembalian Mobil Terlambat & Pelunasan Denda
    def complete_vehicle_return(
        self,
        rental_id: int,
        return_date: date,
        condition_note: str,
        penalty_payment_method: str = "transfer",
    ) -> Dict[str, Any]:
        rental = self.rental_repo.find_by_id(rental_id)
        if not rental:
            raise NotFoundError(f"Transaksi rental ID {rental_id} tidak ditemukan.")

        late_days, penalty_fee = self.pricing_strategy.calculate_late_penalty(
            daily_rate=rental.daily_rate_applied,
            end_date=rental.end_date,
            return_date=return_date,
        )
        vehicle_return = VehicleReturn(
            rental_id=rental_id,
            return_date=return_date,
            late_days=late_days,
            penalty_fee=penalty_fee,
            condition_note=condition_note,
        )
        return self.rental_repo.process_vehicle_return(
            vehicle_return=vehicle_return,
            penalty_payment_method=penalty_payment_method,
        )

    # SKENARIO ANGGOTA 3: Penjadwalan Servis Bengkel & Mutasi Cabang
    def send_vehicle_to_maintenance(
        self,
        vehicle_id: int,
        service_date: date,
        description: str,
        cost: Decimal,
        workshop_name: str,
    ) -> Dict[str, Any]:
        maintenance = Maintenance(
            vehicle_id=vehicle_id,
            service_date=service_date,
            description=description,
            cost=Decimal(str(cost)),
            workshop_name=workshop_name,
        )
        return self.rental_repo.schedule_maintenance(maintenance)

    def finish_maintenance_and_transfer_branch(
        self,
        vehicle_id: int,
        target_branch_id: int,
    ) -> Vehicle:
        return self.vehicle_repo.transfer_branch(vehicle_id, target_branch_id)

    # SKENARIO ANGGOTA 4: UPSERT Pelanggan Lama & Pembatalan Booking + Refund
    def register_or_update_customer(
        self,
        full_name: str,
        nik: str,
        phone: str,
        driver_license_no: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
    ) -> Customer:
        customer = Customer(
            full_name=full_name,
            nik=nik,
            phone=phone,
            driver_license_no=driver_license_no,
            email=email,
            address=address,
        )
        return self.customer_repo.upsert_by_nik(customer)

    def cancel_booking(self, rental_id: int) -> Dict[str, Any]:
        return self.rental_repo.cancel_booking_and_refund(rental_id)
