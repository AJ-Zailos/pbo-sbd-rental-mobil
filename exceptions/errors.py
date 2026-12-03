"""
Hierarki Custom Exception (Pilar Inheritance):
Memungkinkan lapisan UI / CLI menangkap seluruh error aplikasi melalui satu
superclass `RentalAppError`, sekaligus membedakan jenis kesalahan validasi,
data tidak ditemukan, pelanggaran aturan bisnis/trigger DB, atau koneksi DB.
"""


class RentalAppError(Exception):
    """Superclass seluruh exception pada Sistem Rental Mobil."""


class ValidationError(RentalAppError, ValueError):
    """Error validasi atribut domain sebelum menyentuh database."""


class NotFoundError(RentalAppError, LookupError):
    """Error ketika entitas (customer, vehicle, rental) tidak ditemukan."""


class BusinessRuleError(RentalAppError):
    """Error pelanggaran aturan bisnis atau RAISE EXCEPTION dari Trigger PostgreSQL."""


class DatabaseUnavailableError(RentalAppError):
    """Error ketika koneksi ke server PostgreSQL gagal atau tidak tersedia."""
