"""
Entry point utama aplikasi Sistem Rental Mobil (PBO + SBD).
Mode eksekusi:
  python main.py           -> Menjalankan Desktop GUI (PySide6) dalam Mode Demo In-Memory
  python main.py --pg      -> Menjalankan Desktop GUI (PySide6) terhubung ke PostgreSQL lokal
  python main.py --cli     -> Menjalankan antarmuka terminal (CLI)
  python main.py --demo    -> Menjalankan simulasi otomatis 4 skenario anggota di terminal
"""
import sys

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from config.database import DatabaseConnection, HAS_PSYCOPG2
from repositories.memory_repositories import (
    InMemoryDataStore,
    MemoryCustomerRepository,
    MemoryRentalRepository,
    MemoryVehicleRepository,
)
from repositories.postgres_repositories import (
    PostgresCustomerRepository,
    PostgresRentalRepository,
    PostgresVehicleRepository,
)
from services.rental_service import RentalService
from ui.cli_app import RentalCLIApp


def create_service_and_db():
    use_postgres = "--pg" in sys.argv
    db = DatabaseConnection()
    if use_postgres and HAS_PSYCOPG2:
        try:
            db.connect()
            service = RentalService(
                vehicle_repo=PostgresVehicleRepository(db),
                customer_repo=PostgresCustomerRepository(db),
                rental_repo=PostgresRentalRepository(db),
            )
            return service, db, f"PostgreSQL ({db.connection_info})"
        except Exception as exc:
            print(f"[PERINGATAN] Gagal terhubung ke PostgreSQL ({exc}). Beralih ke In-Memory Mode...")

    store = InMemoryDataStore()
    service = RentalService(
        vehicle_repo=MemoryVehicleRepository(store),
        customer_repo=MemoryCustomerRepository(store),
        rental_repo=MemoryRentalRepository(store),
    )
    return service, db, "In-Memory Demo Mode"


def run_gui(service: RentalService, db: DatabaseConnection, mode_label: str) -> None:
    try:
        from PySide6.QtWidgets import QApplication
        from gui.main_window import MainWindow
    except ImportError as exc:
        print(f"[INFO] PySide6 belum terpasang ({exc}).")
        print("       Jalankan: pip install -r requirements.txt")
        print("       Beralih sementara ke antarmuka terminal (CLI)...")
        RentalCLIApp(service=service, mode_label=mode_label, db=db).run()
        return

    app = QApplication(sys.argv)
    window = MainWindow(service=service, db=db, mode_label=mode_label)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    service, db, mode_label = create_service_and_db()
    if "--demo" in sys.argv:
        RentalCLIApp(service=service, mode_label=mode_label, db=db).run_full_4_member_demo()
    elif "--cli" in sys.argv:
        RentalCLIApp(service=service, mode_label=mode_label, db=db).run()
    else:
        run_gui(service=service, db=db, mode_label=mode_label)
