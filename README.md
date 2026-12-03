<img width="1915" height="823" alt="image" src="https://github.com/user-attachments/assets/a0cf5b83-17b6-4463-8b63-587f6f25fcb6" /># Sistem Manajemen Rental Mobil (PBO Python GUI & SBD PostgreSQL)

Aplikasi desktop berorientasi objek (**Python 3 + PySide6 GUI**) untuk mengelola operasional penyewaan mobil multi-cabang yang terintegrasi penuh dengan basis data relasional **PostgreSQL** (9 tabel, 4 skenario transaksi ACID, 5 *query* kompleks, *Trigger* denda otomatis, dan *Stored Procedure* pengembalian unit).

Proyek ini disusun untuk memenuhi tugas akhir mata kuliah **Pemrograman Berorientasi Objek (PBO)** dan **Sistem Basis Data (SBD)** — Program Studi Informatika, Universitas Pelita Harapan (UPH).

---

## Anggota Kelompok

| No | NIM | Nama Lengkap | Fokus Kontribusi |
| :--- | :--- | :--- | :--- |
| 1 | 01082250010 | Janssen Oenadi | Arsitektur OOP, Singleton & ACID DB, PySide6 GUI, Integrasi SBD–PBO |
| 2 | 01082250022 | Jerry Destin | Model Domain Armada & Transaksi, Skenario Pengembalian & Denda |
| 3 | 01082250028 | Gerardo Arsenio Goeslaw | Strategy Pattern Tarif, Repository Pattern, Skenario Servis & Mutasi |
| 4 | 01082250027 | Justin Aviel Wiryosudirjo | Factory Pattern, Skenario UPSERT Pelanggan & Refund, Unit Testing |

---

## Fitur Utama Aplikasi

1. **Armada Kendaraan (`FleetPage`):** Pemantauan status unit (`available`, `booked`, `rented`, `maintenance`), filter status armada, dan eksekusi simulasi otomatis 4 skenario studi kasus anggota.
2. **Sewa & Pengembalian Unit (`RentalOperationsPage`):** Pencatatan transaksi penyewaan/booking dengan kalkulasi durasi inklusif otomatis serta berita acara pengembalian unit dan perhitungan denda keterlambatan.
3. **Servis & Mutasi Cabang (`MaintenancePage`):** Penjadwalan perawatan bengkel (mengunci status mobil ke `maintenance`) serta mutasi penempatan armada antarcabang.
4. **Pelanggan & Pembatalan Booking (`CustomerPage`):** Registrasi dan pembaruan data pelanggan berbasis NIK (`UPSERT` / `ON CONFLICT`) serta pembatalan booking dengan status pembayaran `refunded`.
5. **Kode SQL SBD & Konsol Query (`SqlInspectorPage`):** Inspeksi skrip DDL 9 tabel, studi kasus transaksi ACID, *trigger/stored procedure*, serta eksekusi *query* `SELECT` *read-only* langsung ke PostgreSQL.
6. **Log Eksekusi SQL (`SqlLogPage`):** Pencatatan *real-time* setiap perintah SQL, transaksi `COMMIT`/`ROLLBACK`, dan durasi eksekusi dalam milidetik (`ms`).

---

## Penerapan 4 Pilar OOP & Design Pattern

* **Encapsulation:** Perlindungan atribut sensitif (`_nik`, `_daily_rate`, `_status`, `_conn`) melalui `@property` bervalidasi dan *domain method* terkontrol (`lock_for_booking()`, `lock_for_rental()`, `send_to_maintenance()`, `transfer_branch()`).
* **Inheritance:** Pewarisan hierarki entitas (`BaseEntity` → `Person` → `Customer` & `Employee`), hierarki halaman GUI (`BasePage` → 6 halaman operasional), dan hierarki *custom exception* (`RentalAppError` → `ValidationError`, `NotFoundError`, `BusinessRuleError`, `DatabaseUnavailableError`).
* **Polymorphism:** Pergantian algoritma perhitungan tarif dan denda secara dinamis saat aplikasi berjalan melalui antarmuka `PricingStrategy` (`StandardPricingStrategy`, `WeekendSurgePricingStrategy`, `CorporateMemberPricingStrategy`), serta *overriding* `get_role_label()` dan `BasePage.refresh()`.
* **Abstraction:** Definisi kontrak abstrak menggunakan modul `abc` (`BaseEntity`, `PricingStrategy`, `BaseRepository`).
* **Design Pattern:** **Singleton** (`DatabaseConnection`), **Repository / DAO** (`Postgres*Repository` & `Memory*Repository`), **Strategy** (`PricingStrategy`), dan **Factory** (`EntityFactory`).

---

## Struktur Direktori

```text
RentalMobil_PBO/
├── config/
│   └── database.py              # Singleton koneksi PostgreSQL, transaksi ACID, & SQL Logger
├── exceptions/
│   └── errors.py                # Hierarki custom exception aplikasi
├── models/
│   ├── base_entity.py           # Abstract Base Class entitas domain
│   ├── fleet.py                 # Category, Branch, Vehicle, Maintenance
│   ├── person.py                # Person, Customer, Employee
│   └── transaction.py           # Rental, Payment, VehicleReturn
├── patterns/
│   ├── entity_factory.py        # Factory Pattern konversi data ke objek domain
│   └── pricing_strategy.py      # Strategy Pattern variasi tarif & denda
├── repositories/
│   ├── base_repository.py       # Antarmuka abstrak Repository
│   ├── memory_repositories.py   # Implementasi In-Memory untuk demo & unit test
│   └── postgres_repositories.py # Implementasi SQL PostgreSQL (ACID)
├── services/
│   └── rental_service.py        # Lapisan logika bisnis utama
├── gui/
│   ├── theme.py                 # Design tokens (Light Mode & Dark Mode)
│   ├── base_page.py             # Superclass halaman GUI & error guard
│   ├── pages.py                 # 6 halaman operasional & inspeksi SQL
│   └── main_window.py           # Jendela utama PySide6 & navigasi sidebar
├── ui/
│   └── cli_app.py               # Antarmuka konsol (CLI) alternatif
├── tests/
│   └── test_rental_system.py    # 9 Unit Test otomatis metode kritis
├── database/
│   ├── TRD_Rental_Mobil_DDL_v1.sql
│   ├── Studi_Kasus_4_Anggota_Rental_Mobil.sql
│   └── SBD_Deliverable_4_5_Query_Trigger_Procedure.sql
├── docs/
│   ├── class_diagram.puml
│   └── class_diagram.png
├── main.py
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Cara Instalasi & Menjalankan Aplikasi

1. **Pasang seluruh dependensi Python:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Siapkan Database PostgreSQL (untuk mode live database):**
   * Jalankan secara berurutan skrip di folder `database/` melalui DBeaver atau `psql`:
     1. `database/TRD_Rental_Mobil_DDL_v1.sql`
     2. `database/Studi_Kasus_4_Anggota_Rental_Mobil.sql`
     3. `database/SBD_Deliverable_4_5_Query_Trigger_Procedure.sql`
   * Salin `.env.example` menjadi `.env`, lalu sesuaikan `DB_PASSWORD` dengan password PostgreSQL lokal.

3. **Jalankan Desktop GUI (PySide6):**
   * **Mode Live PostgreSQL:**
     ```bash
     python main.py --pg
     ```
   * **Mode Demo In-Memory (tanpa server database):**
     ```bash
     python main.py
     ```
   * **Mode Terminal / CLI (opsional):**
     ```bash
     python main.py --cli
     ```

4. **Jalankan Unit Test (9 Kasus Uji):**
   ```bash
   python -m unittest discover -s tests -v
   ```
