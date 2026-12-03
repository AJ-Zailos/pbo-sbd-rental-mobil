# Laporan Penerapan 4 Pilar OOP dan Design Pattern (Deliverable PBO No. 8)

## 1. Penerapan 4 Pilar Object-Oriented Programming (OOP)

1. **Encapsulation (Enkapsulasi)**
   - **Lokasi Kode:** `models/person.py` (`Person`, `Customer`, `Employee`), `models/fleet.py` (`Vehicle`), `models/transaction.py` (`Rental`, `Payment`).
   - **Implementasi:** Atribut sensitif seperti `_nik`, `_daily_rate`, dan `_status` dilindungi dengan *access modifier* konvensi protected/private dan diakses melalui `@property` serta *setter* bervalidasi. Status armada hanya dapat diubah melalui *domain method* terkontrol (`lock_for_booking()`, `lock_for_rental()`, `send_to_maintenance()`, `release_to_available()`) guna mencegah perubahan status ilegal (misalnya menyewakan mobil yang berstatus `'rented'` atau `'maintenance'`).

2. **Inheritance (Pewarisan)**
   - **Lokasi Kode:** `models/base_entity.py` dan `models/person.py`.
   - **Implementasi:** Seluruh model mewarisi `BaseEntity`, sementara kelas `Customer` dan `Employee` mewarisi superclass abstrak `Person` untuk berbagi atribut umum (`full_name`, `phone`, `address`) dan menambahkan atribut spesifik masing-masing (`nik`, `driver_license_no` pada `Customer`; `branch_id`, `position`, `hire_date` pada `Employee`).

3. **Polymorphism (Polimorfisme)**
   - **Lokasi Kode:** `patterns/pricing_strategy.py` dan `models/person.py`.
   - **Implementasi:**
     - *Method Overriding:* `Customer.get_role_label()` dan `Employee.get_role_label()` menimpa perilaku `Person.get_role_label()`.
     - *Polymorphic Strategy:* `RentalService` memanggil `self.pricing_strategy.calculate_rental_total(...)` dan `calculate_late_penalty(...)` tanpa bergantung pada kelas konkret (`StandardPricingStrategy`, `WeekendSurgePricingStrategy`, atau `CorporateMemberPricingStrategy`).

4. **Abstraction (Abstraksi)**
   - **Lokasi Kode:** `models/base_entity.py` (`BaseEntity`), `patterns/pricing_strategy.py` (`PricingStrategy`), dan `repositories/base_repository.py` (`BaseRepository`).
   - **Implementasi:** Menggunakan modul `abc` (`ABC` dan `@abstractmethod`) untuk mendefinisikan kontrak perilaku minimum bagi entitas domain, strategi tarif, dan lapisan akses data.

## 2. Design Pattern yang Diterapkan

1. **Singleton Pattern (`config/database.py` — `DatabaseConnection`)**
   - Menjamin hanya terdapat satu pengelola konfigurasi dan koneksi database PostgreSQL di seluruh siklus hidup aplikasi serta menyediakan *context manager* `transaction()` untuk transaksi ACID.
2. **Repository / DAO Pattern (`repositories/`)**
   - Memisahkan logika bisnis pada `RentalService` dari detail sintaks SQL PostgreSQL (`PostgresVehicleRepository`, `PostgresCustomerRepository`, `PostgresRentalRepository`), sekaligus memungkinkan substitusi dengan `Memory*Repository` saat pengujian unit tanpa server database.
3. **Strategy Pattern (`patterns/pricing_strategy.py` — `PricingStrategy`)**
   - Membungkus variasi rumus perhitungan tarif sewa dan denda keterlambatan ke dalam kelas-kelas terpisah yang dapat diganti saat *runtime*.
4. **Factory Pattern (`patterns/entity_factory.py` — `EntityFactory`)**
   - Memusatkan konversi baris hasil query database (`RealDictRow`) maupun input pengguna menjadi objek domain yang sudah tervalidasi.
