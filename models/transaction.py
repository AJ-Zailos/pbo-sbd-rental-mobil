"""
Model domain transaksi operasional:
- Rental (tabel: rental)
- Payment (tabel: payment)
- VehicleReturn (tabel: vehicle_return)
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Optional
from exceptions.errors import ValidationError
from models.base_entity import BaseEntity


class Rental(BaseEntity):
    """
    Representasi tabel fisik `rental`.
    Mencerminkan table-level constraint `chk_rental_dates` (end_date >= start_date)
    serta rumus generated column `total_price = ((end_date - start_date) + 1) * daily_rate_applied`.
    """

    VALID_STATUSES = ("booked", "ongoing", "completed", "cancelled")

    def __init__(
        self,
        customer_id: int,
        vehicle_id: int,
        employee_id: int,
        start_date: date,
        end_date: date,
        daily_rate_applied: Decimal,
        rental_status: str = "booked",
        rental_date: Optional[date] = None,
        rental_id: Optional[int] = None,
        total_price: Optional[Decimal] = None,
    ):
        self.rental_id = rental_id
        self.customer_id = customer_id
        self.vehicle_id = vehicle_id
        self.employee_id = employee_id
        self.rental_date = rental_date or date.today()
        self.start_date = start_date
        self.end_date = end_date
        self.daily_rate_applied = Decimal(str(daily_rate_applied))
        self.rental_status = rental_status
        self.validate()
        self.total_price = (
            Decimal(str(total_price))
            if total_price is not None
            else self.calculate_inclusive_total()
        )

    @property
    def duration_days(self) -> int:
        """Durasi sewa inklusif hari kalender: (end_date - start_date) + 1."""
        return (self.end_date - self.start_date).days + 1

    def calculate_inclusive_total(self) -> Decimal:
        """Menghitung total biaya sewa inklusif identik dengan PostgreSQL GENERATED STORED."""
        return Decimal(self.duration_days) * self.daily_rate_applied

    def validate(self) -> None:
        if self.end_date < self.start_date:
            raise ValidationError("Tanggal selesai (end_date) tidak boleh lebih awal dari tanggal mulai (start_date).")
        if self.daily_rate_applied <= Decimal("0"):
            raise ValidationError("Tarif harian yang diterapkan harus lebih dari 0.")
        if self.rental_status not in self.VALID_STATUSES:
            raise ValidationError(f"Status rental tidak valid: {self.rental_status}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rental_id": self.rental_id,
            "customer_id": self.customer_id,
            "vehicle_id": self.vehicle_id,
            "employee_id": self.employee_id,
            "rental_date": self.rental_date.isoformat(),
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "duration_days": self.duration_days,
            "daily_rate_applied": float(self.daily_rate_applied),
            "total_price": float(self.total_price),
            "rental_status": self.rental_status,
        }


class Payment(BaseEntity):
    """Representasi tabel fisik `payment` (Relasi 1:N terhadap `rental`)."""

    VALID_METHODS = ("cash", "transfer", "qris", "debit_card", "credit_card")
    VALID_STATUSES = ("pending", "paid", "failed", "refunded")

    def __init__(
        self,
        rental_id: int,
        amount: Decimal,
        payment_method: str,
        payment_status: str = "pending",
        payment_date: Optional[datetime] = None,
        payment_id: Optional[int] = None,
    ):
        self.payment_id = payment_id
        self.rental_id = rental_id
        self.payment_date = payment_date or datetime.now()
        self.amount = Decimal(str(amount))
        self.payment_method = payment_method
        self.payment_status = payment_status
        self.validate()

    def validate(self) -> None:
        if self.amount <= Decimal("0"):
            raise ValidationError("Nominal pembayaran (amount) harus lebih dari 0.")
        if self.payment_method not in self.VALID_METHODS:
            raise ValidationError(f"Metode pembayaran tidak valid: {self.payment_method}")
        if self.payment_status not in self.VALID_STATUSES:
            raise ValidationError(f"Status pembayaran tidak valid: {self.payment_status}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "payment_id": self.payment_id,
            "rental_id": self.rental_id,
            "payment_date": self.payment_date.isoformat(),
            "amount": float(self.amount),
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
        }


class VehicleReturn(BaseEntity):
    """Representasi tabel fisik `vehicle_return` (Relasi 1:1 terhadap `rental`)."""

    def __init__(
        self,
        rental_id: int,
        return_date: date,
        late_days: int = 0,
        penalty_fee: Decimal = Decimal("0"),
        condition_note: Optional[str] = None,
        return_id: Optional[int] = None,
    ):
        self.return_id = return_id
        self.rental_id = rental_id
        self.return_date = return_date
        self.late_days = late_days
        self.penalty_fee = Decimal(str(penalty_fee))
        self.condition_note = condition_note
        self.validate()

    def validate(self) -> None:
        if self.late_days < 0:
            raise ValidationError("Jumlah hari keterlambatan (late_days) tidak boleh negatif.")
        if self.penalty_fee < Decimal("0"):
            raise ValidationError("Denda keterlambatan (penalty_fee) tidak boleh negatif.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "return_id": self.return_id,
            "rental_id": self.rental_id,
            "return_date": self.return_date.isoformat(),
            "late_days": self.late_days,
            "penalty_fee": float(self.penalty_fee),
            "condition_note": self.condition_note,
        }
