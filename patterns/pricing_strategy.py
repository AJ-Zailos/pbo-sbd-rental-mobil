"""
Strategy Pattern & Pilar Polymorphism:
Memisahkan algoritma perhitungan tarif sewa dan denda keterlambatan
sehingga kebijakan harga dapat diganti secara dinamis tanpa mengubah
kode RentalService.
"""
from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from exceptions.errors import ValidationError


class PricingStrategy(ABC):
    """Interface abstrak strategi perhitungan harga sewa & denda."""

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Nama strategi tarif."""

    @abstractmethod
    def calculate_rental_total(self, daily_rate: Decimal, start_date: date, end_date: date) -> Decimal:
        """Menghitung total biaya sewa berdasarkan rentang tanggal."""

    @abstractmethod
    def calculate_late_penalty(self, daily_rate: Decimal, end_date: date, return_date: date) -> tuple[int, Decimal]:
        """Menghitung (late_days, penalty_fee) saat pengembalian unit."""


class StandardPricingStrategy(PricingStrategy):
    """
    Strategi tarif standar perusahaan:
    - Durasi inklusif = (end_date - start_date) + 1
    - Denda keterlambatan = max(0, return_date - end_date) x 100% daily_rate
    (Selaras 100% dengan generated column & trigger PostgreSQL).
    """

    @property
    def strategy_name(self) -> str:
        return "Standard Tariff (100%)"

    def calculate_rental_total(self, daily_rate: Decimal, start_date: date, end_date: date) -> Decimal:
        if end_date < start_date:
            raise ValidationError("end_date tidak boleh lebih awal dari start_date.")
        days = (end_date - start_date).days + 1
        return (Decimal(days) * Decimal(str(daily_rate))).quantize(Decimal("0.01"))

    def calculate_late_penalty(self, daily_rate: Decimal, end_date: date, return_date: date) -> tuple[int, Decimal]:
        late_days = max(0, (return_date - end_date).days)
        penalty = (Decimal(late_days) * Decimal(str(daily_rate))).quantize(Decimal("0.01"))
        return late_days, penalty


class WeekendSurgePricingStrategy(PricingStrategy):
    """Strategi tarif akhir pekan / musim ramai (+15% tarif dasar, denda 125%/hari)."""

    @property
    def strategy_name(self) -> str:
        return "Weekend / Peak Season (+15%)"

    def calculate_rental_total(self, daily_rate: Decimal, start_date: date, end_date: date) -> Decimal:
        if end_date < start_date:
            raise ValidationError("end_date tidak boleh lebih awal dari start_date.")
        days = (end_date - start_date).days + 1
        surge_rate = Decimal(str(daily_rate)) * Decimal("1.15")
        return (Decimal(days) * surge_rate).quantize(Decimal("0.01"))

    def calculate_late_penalty(self, daily_rate: Decimal, end_date: date, return_date: date) -> tuple[int, Decimal]:
        late_days = max(0, (return_date - end_date).days)
        penalty = (Decimal(late_days) * Decimal(str(daily_rate)) * Decimal("1.25")).quantize(Decimal("0.01"))
        return late_days, penalty


class CorporateMemberPricingStrategy(PricingStrategy):
    """Strategi tarif pelanggan korporat / member loyal (diskon 10%, denda 100%/hari)."""

    @property
    def strategy_name(self) -> str:
        return "Corporate Member (-10%)"

    def calculate_rental_total(self, daily_rate: Decimal, start_date: date, end_date: date) -> Decimal:
        if end_date < start_date:
            raise ValidationError("end_date tidak boleh lebih awal dari start_date.")
        days = (end_date - start_date).days + 1
        discounted_rate = Decimal(str(daily_rate)) * Decimal("0.90")
        return (Decimal(days) * discounted_rate).quantize(Decimal("0.01"))

    def calculate_late_penalty(self, daily_rate: Decimal, end_date: date, return_date: date) -> tuple[int, Decimal]:
        late_days = max(0, (return_date - end_date).days)
        penalty = (Decimal(late_days) * Decimal(str(daily_rate))).quantize(Decimal("0.01"))
        return late_days, penalty
