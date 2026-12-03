"""
Repository / DAO Pattern (Pilar Abstraction):
Memisahkan logika akses database SQL dari logika bisnis aplikasi.
"""
from abc import ABC, abstractmethod
from typing import Generic, List, Optional, TypeVar

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """Antarmuka abstrak standar untuk seluruh repository entitas."""

    @abstractmethod
    def find_by_id(self, entity_id: int) -> Optional[T]:
        """Mengambil satu entitas berdasarkan Primary Key."""

    @abstractmethod
    def find_all(self) -> List[T]:
        """Mengambil seluruh daftar entitas."""
