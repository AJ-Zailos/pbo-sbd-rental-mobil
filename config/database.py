"""
Singleton Pattern untuk manajemen koneksi database PostgreSQL, transaksi ACID,
dan pencatatan Log SQL setiap query/procedure yang dieksekusi aplikasi.
"""
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, List, Optional

from exceptions.errors import BusinessRuleError, DatabaseUnavailableError

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None
    RealDictCursor = None
    HAS_PSYCOPG2 = False


@dataclass(frozen=True)
class SqlLogEntry:
    """Catatan setiap perintah SQL / transaksi yang dieksekusi aplikasi."""
    timestamp: str
    kind: str
    target: str
    sql: str
    duration_ms: float
    ok: bool
    message: str


class DatabaseConnection:
    """Singleton class untuk koneksi, transaksi ACID PostgreSQL, & SQL Logger."""

    _instance: Optional["DatabaseConnection"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        dbname: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
    ):
        if self._initialized:
            return
        self._host = host or os.getenv("DB_HOST", "localhost")
        self._port = int(port or os.getenv("DB_PORT", "5432"))
        self._dbname = dbname or os.getenv("DB_NAME", "postgres")
        self._user = user or os.getenv("DB_USER", "postgres")
        self._password = password or os.getenv("DB_PASSWORD", "postgres")
        self._conn = None
        self._sql_logs: List[SqlLogEntry] = []
        self._listeners: List[Callable[[SqlLogEntry], None]] = []
        self._initialized = True

    @property
    def connection_info(self) -> str:
        return f"postgresql://{self._user}@{self._host}:{self._port}/{self._dbname}"

    @property
    def sql_logs(self) -> List[SqlLogEntry]:
        return list(self._sql_logs)

    def add_log_listener(self, callback: Callable[[SqlLogEntry], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def clear_logs(self) -> None:
        self._sql_logs.clear()

    def record_log(
        self,
        kind: str,
        sql: str,
        duration_ms: float,
        ok: bool,
        message: str,
        target: str = "database",
    ) -> SqlLogEntry:
        entry = SqlLogEntry(
            timestamp=datetime.now().strftime("%H:%M:%S"),
            kind=kind,
            target=target,
            sql=" ".join(sql.strip().split()),
            duration_ms=round(duration_ms, 2),
            ok=ok,
            message=message,
        )
        self._sql_logs.append(entry)
        for listener in self._listeners:
            try:
                listener(entry)
            except Exception:
                pass
        return entry

    def connect(self):
        """Membuka atau mengembalikan koneksi aktif ke PostgreSQL."""
        if not HAS_PSYCOPG2:
            raise DatabaseUnavailableError(
                "Library 'psycopg2-binary' belum terpasang. Jalankan: pip install -r requirements.txt"
            )
        try:
            if self._conn is None or self._conn.closed != 0:
                self._conn = psycopg2.connect(
                    host=self._host,
                    port=self._port,
                    dbname=self._dbname,
                    user=self._user,
                    password=self._password,
                )
                self._conn.autocommit = False
            return self._conn
        except Exception as exc:
            raise DatabaseUnavailableError(f"Gagal terhubung ke PostgreSQL: {exc}") from exc

    @contextmanager
    def transaction(self, target: str = "acid_transaction", sql_preview: str = "BEGIN ... COMMIT"):
        """
        Context manager transaksi ACID (BEGIN ... COMMIT / ROLLBACK).
        Menerjemahkan error PostgreSQL (trigger RAISE EXCEPTION / constraint) menjadi BusinessRuleError.
        """
        conn = self.connect()
        start_ts = time.perf_counter()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur
            conn.commit()
            elapsed = (time.perf_counter() - start_ts) * 1000
            self.record_log("COMMIT", sql_preview, elapsed, True, "Transaksi berhasil (COMMIT)", target=target)
        except Exception as exc:
            conn.rollback()
            elapsed = (time.perf_counter() - start_ts) * 1000
            self.record_log("ROLLBACK", sql_preview, elapsed, False, str(exc), target=target)
            if HAS_PSYCOPG2 and isinstance(exc, psycopg2.Error):
                raise BusinessRuleError(f"Aturan database menolak transaksi: {exc.pgerror or exc}") from exc
            raise

    def execute_readonly_select(self, sql: str) -> List[dict]:
        """Menjalankan query SELECT read-only dari halaman Kode SQL."""
        cleaned = sql.strip().rstrip(";")
        if not cleaned.lower().startswith(("select", "with")):
            raise BusinessRuleError("Konsol inspeksi hanya mengizinkan perintah SELECT atau WITH (read-only).")
        conn = self.connect()
        start_ts = time.perf_counter()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(cleaned + ";")
                rows = [dict(r) for r in cur.fetchall()]
            conn.commit()
            elapsed = (time.perf_counter() - start_ts) * 1000
            self.record_log("SELECT", cleaned + ";", elapsed, True, f"{len(rows)} baris dikembalikan", target="sql_console")
            return rows
        except Exception as exc:
            conn.rollback()
            elapsed = (time.perf_counter() - start_ts) * 1000
            self.record_log("ERROR", cleaned + ";", elapsed, False, str(exc), target="sql_console")
            raise BusinessRuleError(f"Eksekusi query gagal: {exc}") from exc

    def close(self):
        if self._conn is not None and self._conn.closed == 0:
            self._conn.close()
            self._conn = None

    @classmethod
    def reset_instance(cls):
        """Reset instance Singleton untuk isolasi unit test."""
        if cls._instance is not None:
            cls._instance.close()
        cls._instance = None
