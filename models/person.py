"""
Implementasi Pilar Inheritance & Encapsulation:
- Superclass abstrak `Person`
- Subclass `Customer` (tabel: customer) dan `Employee` (tabel: employee)
"""
from datetime import date
from typing import Any, Dict, Optional
from exceptions.errors import ValidationError
from models.base_entity import BaseEntity


class Person(BaseEntity):
    """Superclass abstrak untuk entitas manusia (Pelanggan & Pegawai)."""

    def __init__(self, full_name: str, phone: str, address: Optional[str] = None):
        self._full_name = ""
        self._phone = ""
        self._address = address
        self.full_name = full_name
        self.phone = phone

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        if not value or not value.strip():
            raise ValidationError("Nama lengkap tidak boleh kosong.")
        self._full_name = value.strip()

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        if not value or not value.strip():
            raise ValidationError("Nomor telepon wajib diisi.")
        self._phone = value.strip()

    @property
    def address(self) -> Optional[str]:
        return self._address

    @address.setter
    def address(self, value: Optional[str]) -> None:
        self._address = value.strip() if value else None

    def get_role_label(self) -> str:
        """Method polimorfik untuk label peran entitas."""
        return "Person"

    def validate(self) -> None:
        if not self._full_name or not self._phone:
            raise ValidationError("Data dasar Person tidak lengkap.")


class Customer(Person):
    """Representasi tabel fisik `customer`."""

    def __init__(
        self,
        full_name: str,
        nik: str,
        phone: str,
        driver_license_no: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
        customer_id: Optional[int] = None,
    ):
        super().__init__(full_name=full_name, phone=phone, address=address)
        self.customer_id = customer_id
        self._nik = ""
        self._driver_license_no = ""
        self._email = None

        self.nik = nik
        self.driver_license_no = driver_license_no
        self.email = email

    @property
    def nik(self) -> str:
        return self._nik

    @nik.setter
    def nik(self, value: str) -> None:
        cleaned = (value or "").strip()
        if len(cleaned) != 16 or not cleaned.isdigit():
            raise ValidationError("NIK harus terdiri dari tepat 16 digit angka (char(16)).")
        self._nik = cleaned

    @property
    def driver_license_no(self) -> str:
        return self._driver_license_no

    @driver_license_no.setter
    def driver_license_no(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValidationError("Nomor SIM wajib diisi.")
        self._driver_license_no = cleaned

    @property
    def email(self) -> Optional[str]:
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        if value is None or not value.strip():
            self._email = None
            return
        cleaned = value.strip()
        if "@" not in cleaned:
            raise ValidationError("Format email tidak valid.")
        self._email = cleaned

    def get_role_label(self) -> str:
        return f"Customer (NIK: {self._nik})"

    def validate(self) -> None:
        super().validate()
        if len(self._nik) != 16 or not self._nik.isdigit():
            raise ValidationError("NIK tidak valid.")
        if not self._driver_license_no:
            raise ValidationError("Nomor SIM tidak valid.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "customer_id": self.customer_id,
            "full_name": self.full_name,
            "nik": self.nik,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
            "driver_license_no": self.driver_license_no,
        }


class Employee(Person):
    """Representasi tabel fisik `employee`."""

    def __init__(
        self,
        branch_id: int,
        full_name: str,
        position: str,
        phone: str = "-",
        hire_date: Optional[date] = None,
        employee_id: Optional[int] = None,
    ):
        super().__init__(full_name=full_name, phone=phone, address=None)
        self.employee_id = employee_id
        self.branch_id = branch_id
        self._position = ""
        self.position = position
        self.hire_date = hire_date or date.today()

    @property
    def position(self) -> str:
        return self._position

    @position.setter
    def position(self, value: str) -> None:
        if not value or not value.strip():
            raise ValidationError("Jabatan pegawai wajib diisi.")
        self._position = value.strip()

    def get_role_label(self) -> str:
        return f"Employee - {self._position} (Cabang #{self.branch_id})"

    def validate(self) -> None:
        super().validate()
        if self.branch_id <= 0:
            raise ValidationError("branch_id tidak valid.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "employee_id": self.employee_id,
            "branch_id": self.branch_id,
            "full_name": self.full_name,
            "position": self.position,
            "phone": self.phone,
            "hire_date": self.hire_date.isoformat(),
        }
