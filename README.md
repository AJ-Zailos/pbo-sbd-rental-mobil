# Sistem Manajemen Rental Mobil (PBO Python GUI + SBD PostgreSQL)

Aplikasi desktop berorientasi objek (OOP) dengan antarmuka **PySide6 GUI** (default *Light Mode* + dukungan *Dark Mode*) yang terintegrasi penuh dengan skema database PostgreSQL 9 tabel (`category`, `branch`, `employee`, `vehicle`, `customer`, `rental`, `payment`, `vehicle_return`, `maintenance`).

## Struktur Direktori
- `config/` : Singleton `DatabaseConnection` untuk koneksi, transaksi ACID, & SQL Logger.
- `exceptions/` : Hierarki custom exception (`RentalAppError`, `ValidationError`, `NotFoundError`, `BusinessRuleError`, `DatabaseUnavailableError`).
- `models/` : Entitas domain bervalidasi (`BaseEntity`, `Person`, `Customer`, `Employee`, `Category`, `Branch`, `Vehicle`, `Maintenance`, `Rental`, `Payment`, `VehicleReturn`).
- `patterns/` : `PricingStrategy` (Strategy Pattern) & `EntityFactory` (Factory Pattern).
- `repositories/` : Repository/DAO Pattern (`Postgres*Repository` & `Memory*Repository`).
- `services/` : `RentalService` berisi alur bisnis 4 studi kasus anggota.
- `gui/` : Antarmuka desktop PySide6 (`MainWindow`, `BasePage`, 6 halaman operasional & inspeksi SQL, `theme.py`).
- `ui/` : Antarmuka terminal cadangan (`RentalCLIApp`).
- `tests/` : Unit test otomatis (`test_rental_system.py` — 8 test case).
- `database/` : Skrip SQL DDL 9 tabel, Studi Kasus 4 Anggota, dan Query Kompleks + Trigger/Stored Procedure.
- `docs/` : Class Diagram UML (`UML_CLASS_DIAGRAM.md`).

## Cara Menjalankan
1. **Instalasi Library:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Jalankan Desktop GUI (Mode Demo In-Memory):**
   ```bash
   python main.py
   ```
3. **Jalankan Desktop GUI Terhubung ke PostgreSQL Lokal:**
   ```bash
   python main.py --pg
   ```
4. **Jalankan Unit Test (Deliverable PBO No. 9):**
   ```bash
   pytest -v
   ```
