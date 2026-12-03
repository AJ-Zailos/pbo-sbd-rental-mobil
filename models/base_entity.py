"""
Abstract Base Class (Pilar Abstraction) untuk seluruh entitas domain Sistem Rental Mobil.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseEntity(ABC):
    """Kelas abstrak induk bagi seluruh model domain."""

    @abstractmethod
    def validate(self) -> None:
        """Memvalidasi aturan bisnis & constraint atribut entitas."""

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Mengonversi objek entitas menjadi dictionary terstruktur."""
