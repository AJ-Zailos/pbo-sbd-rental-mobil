"""
Model domain armada & cabang:
- Category (tabel: category)
- Branch (tabel: branch)
- Vehicle (tabel: vehicle) dengan enkapsulasi state transition
- Maintenance (tabel: maintenance)
"""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, Optional
from exceptions.errors import BusinessRuleError, ValidationError
from models.base_entity import BaseEntity


class Category(BaseEntity):
    """Representasi tabel fisik `category`."""

    def __init__(
        self,
        category_name: str,
        seat_capacity: int,
        description: Optional[str] = None,
        category_id: Optional[int] = None,
    ):
        self.category_id = category_id
        self.category_name = category_name
        self.seat_capacity = seat_capacity
        self.description = description
        self.validate()

    def validate(self) -> None:
        if not self.category_name or not self.category_name.strip():
            raise ValidationError("Nama kategori wajib diisi.")
        if self.seat_capacity <= 0:
            raise ValidationError("Kapasitas kursi harus lebih dari 0.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category_id": self.category_id,
            "category_name": self.category_name,
            "description": self.description,
            "seat_capacity": self.seat_capacity,
        }


class Branch(BaseEntity):
    """Representasi tabel fisik `branch`."""

    def __init__(
        self,
        branch_name: str,
        city: str,
        address: Optional[str] = None,
        phone: Optional[str] = None,
        branch_id: Optional[int] = None,
    ):
        self.branch_id = branch_id
        self.branch_name = branch_name
        self.city = city
        self.address = address
        self.phone = phone
        self.validate()

    def validate(self) -> None:
        if not self.branch_name or not self.branch_name.strip():
            raise ValidationError("Nama cabang wajib diisi.")
        if not self.city or not self.city.strip():
            raise ValidationError("Kota cabang wajib diisi.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "branch_name": self.branch_name,
            "address": self.address,
            "city": self.city,
            "phone": self.phone,
        }


class Vehicle(BaseEntity):
    """
    Representasi tabel fisik `vehicle`.
    Menerapkan enkapsulasi status armada ('available', 'booked', 'rented', 'maintenance')
    dan validasi tarif harian (> 0) serta tahun kendaraan (>= 2000).
    """

    VALID_STATUSES = ("available", "booked", "rented", "maintenance")

    def __init__(
        self,
        category_id: int,
        branch_id: int,
        plate_number: str,
        brand: str,
        model: str,
        daily_rate: Decimal,
        year: Optional[int] = 2024,
        color: Optional[str] = None,
        status: str = "available",
        assigned_date: Optional[date] = None,
        vehicle_id: Optional[int] = None,
    ):
        self.vehicle_id = vehicle_id
        self.category_id = category_id
        self.branch_id = branch_id
        self.plate_number = plate_number.strip().upper()
        self.brand = brand.strip()
        self.model = model.strip()
        self.year = year
        self.color = color
        self._daily_rate = Decimal("0")
        self._status = "available"
        self.assigned_date = assigned_date or date.today()

        self.daily_rate = Decimal(str(daily_rate))
        self.status = status
        self.validate()

    @property
    def daily_rate(self) -> Decimal:
        return self._daily_rate

    @daily_rate.setter
    def daily_rate(self, value: Decimal) -> None:
        rate = Decimal(str(value))
        if rate <= Decimal("0"):
            raise ValidationError("Tarif harian kendaraan (daily_rate) harus lebih dari 0.")
        self._daily_rate = rate

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        if value not in self.VALID_STATUSES:
            raise ValidationError(f"Status kendaraan tidak valid: {value}. Pilihan: {self.VALID_STATUSES}")
        self._status = value

    def is_available(self) -> bool:
        return self._status == "available"

    def lock_for_booking(self) -> None:
        if not self.is_available():
            raise BusinessRuleError(f"Mobil {self.plate_number} tidak tersedia (status: {self._status}).")
        self._status = "booked"

    def lock_for_rental(self) -> None:
        if self._status not in ("available", "booked"):
            raise BusinessRuleError(f"Mobil {self.plate_number} tidak dapat diserahterimakan (status: {self._status}).")
        self._status = "rented"

    def send_to_maintenance(self) -> None:
        if self._status == "rented":
            raise BusinessRuleError("Mobil sedang disewa ('rented'), tidak bisa langsung masuk bengkel.")
        self._status = "maintenance"

    def release_to_available(self) -> None:
        self._status = "available"

    def transfer_branch(self, target_branch_id: int, transfer_date: Optional[date] = None) -> None:
        """Mutasi penempatan cabang (Skenario Anggota 3)."""
        if target_branch_id <= 0:
            raise ValidationError("ID cabang tujuan tidak valid.")
        if self._status == "rented":
            raise BusinessRuleError("Tidak dapat memutasi cabang saat mobil masih disewa.")
        self.branch_id = target_branch_id
        self.assigned_date = transfer_date or date.today()
        self._status = "available"

    def validate(self) -> None:
        if not self.plate_number:
            raise ValidationError("Nomor plat wajib diisi.")
        if self.year is not None and self.year < 2000:
            raise ValidationError("Tahun produksi kendaraan minimal 2000.")
        if self._daily_rate <= Decimal("0"):
            raise ValidationError("Tarif harian harus positif.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "vehicle_id": self.vehicle_id,
            "category_id": self.category_id,
            "branch_id": self.branch_id,
            "plate_number": self.plate_number,
            "brand": self.brand,
            "model": self.model,
            "year": self.year,
            "color": self.color,
            "daily_rate": float(self._daily_rate),
            "status": self._status,
            "assigned_date": self.assigned_date.isoformat(),
        }


class Maintenance(BaseEntity):
    """Representasi tabel fisik `maintenance`."""

    def __init__(
        self,
        vehicle_id: int,
        service_date: date,
        description: str,
        cost: Decimal = Decimal("0"),
        workshop_name: Optional[str] = None,
        maintenance_id: Optional[int] = None,
    ):
        self.maintenance_id = maintenance_id
        self.vehicle_id = vehicle_id
        self.service_date = service_date
        self.description = description
        self.cost = Decimal(str(cost))
        self.workshop_name = workshop_name
        self.validate()

    def validate(self) -> None:
        if self.vehicle_id <= 0:
            raise ValidationError("vehicle_id tidak valid.")
        if self.cost < Decimal("0"):
            raise ValidationError("Biaya servis (cost) tidak boleh negatif.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "maintenance_id": self.maintenance_id,
            "vehicle_id": self.vehicle_id,
            "service_date": self.service_date.isoformat(),
            "description": self.description,
            "cost": float(self.cost),
            "workshop_name": self.workshop_name,
        }
