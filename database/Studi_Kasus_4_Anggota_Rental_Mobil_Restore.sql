-- ============================================================================
-- FILE      : Studi_Kasus_4_Anggota_Rental_Mobil.sql
-- DESKRIPSI : Data Awal (Seed Data) + 4 Skenario Studi Kasus Operasional
--             (1 Skenario per Anggota, siap demo setelah TRD_Rental_Mobil_DDL_v1.sql)
-- ============================================================================

-- ============================================================================
-- BAGIAN 0: SEED DATA MASTER (Jalankan sekali sebelum mencoba skenario 1-4)
-- ============================================================================
INSERT INTO category (category_name, description, seat_capacity) VALUES
    ('MPV', 'Mobil keluarga 7 penumpang nyaman untuk dalam & luar kota', 7),
    ('SUV', 'Mobil tangguh untuk perjalanan jauh dan medan beragam', 7),
    ('City Car', 'Mobil kompak hemat bahan bakar untuk perkotaan', 5)
RETURNING category_id, category_name;

INSERT INTO branch (branch_name, address, city, phone) VALUES
    ('Cabang Lippo Karawaci', 'Jl. Boulevard Palem Raya No. 10', 'Tangerang', '021-5461001'),
    ('Cabang Pondok Indah', 'Jl. Metro Pondok Indah No. 25', 'Jakarta Selatan', '021-7502002')
RETURNING branch_id, branch_name;

INSERT INTO employee (branch_id, full_name, position, phone, hire_date) VALUES
    (1, 'Andi Pratama', 'Rental Officer', '081210001001', '2024-03-01'),
    (2, 'Siti Rahma', 'Branch Admin', '081210001002', '2024-06-15')
RETURNING employee_id, full_name;

INSERT INTO vehicle (category_id, branch_id, plate_number, brand, model, year, color, daily_rate, status) VALUES
    (1, 1, 'B 1234 KWC', 'Toyota', 'Innova Zenix', 2024, 'Hitam', 600000.00, 'available'),
    (2, 1, 'B 5678 KWC', 'Mitsubishi', 'Pajero Sport', 2023, 'Putih', 850000.00, 'available'),
    (3, 2, 'B 9012 JKS', 'Honda', 'Brio RS', 2024, 'Merah', 350000.00, 'available')
RETURNING vehicle_id, plate_number, status;

INSERT INTO customer (full_name, nik, phone, email, address, driver_license_no) VALUES
    ('Budi Santoso', '3671011205950001', '081311112222', 'budi@email.com', 'Perumahan Karawaci Blok A2', 'SIM-A-100001'),
    ('Rina Wijaya', '3174022008980002', '081333334444', 'rina@email.com', 'Jl. Radio Dalam No. 8', 'SIM-A-100002')
RETURNING customer_id, full_name;

-- ============================================================================
-- ANGGOTA 1: Pemesanan & Serah Terima Unit dengan Koreksi Pembayaran (SAVEPOINT)
-- Masalah  : Mencegah double booking saat unit diserahkan & menangani salah
--            input pembayaran kasir tanpa mengulang transaksi sewa.
-- ============================================================================
BEGIN;

-- 1. Catat transaksi rental baru (total_price otomatis terhitung oleh GENERATED STORED)
INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
VALUES (1, 1, 1, '2026-11-20', '2026-11-22', 600000.00, 'ongoing')
RETURNING rental_id, start_date, end_date, total_price, rental_status;

-- 2. Kunci status mobil menjadi 'rented' agar tidak bisa dipesan orang lain
UPDATE vehicle
SET status = 'rented'
WHERE vehicle_id = 1 AND status = 'available'
RETURNING vehicle_id, plate_number, status;

-- 3. Buat titik aman sebelum pencatatan pembayaran
SAVEPOINT sp_sebelum_payment;

-- 4. Simulasi kasir salah input nominal (kurang nol)
INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 180000.00, 'qris', 'paid');

-- 5. Batalkan hanya langkah pembayaran yang keliru; data rental & status mobil tetap aman
ROLLBACK TO SAVEPOINT sp_sebelum_payment;

-- 6. Input ulang pembayaran yang benar (3 hari x 600.000 = 1.800.000)
INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 1800000.00, 'qris', 'paid')
RETURNING payment_id, rental_id, amount, payment_method, payment_status;

COMMIT;

-- ============================================================================
-- ANGGOTA 2: Pengembalian Terlambat, Pelunasan Denda, & Pemulihan Status Mobil
-- Masalah  : Mobil dikembalikan lewat 2 hari dari end_date dengan kondisi lecet;
--            harus dicatat tepat 1x (relasi 1:1 UNIQUE), denda dibayar, dan status
--            sewa serta mobil diperbarui serentak.
-- ============================================================================
BEGIN;

-- 1. Catat berita acara pengembalian (relasi 1:1 ke rental lewat UNIQUE rental_id)
INSERT INTO vehicle_return (rental_id, return_date, late_days, penalty_fee, condition_note)
VALUES (1, '2026-11-24', 2, 1200000.00, 'Terlambat 2 hari; baret tipis di bumper depan kiri')
RETURNING return_id, rental_id, late_days, penalty_fee;

-- 2. Catat pembayaran denda keterlambatan pada tabel payment (relasi 1:N ke rental)
INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 1200000.00, 'transfer', 'paid')
RETURNING payment_id, amount, payment_status;

-- 3. Ubah status transaksi rental menjadi 'completed'
UPDATE rental
SET rental_status = 'completed'
WHERE rental_id = 1;

-- 4. Kembalikan status kendaraan agar siap disewa lagi (atau masuk servis di skenario 3)
UPDATE vehicle
SET status = 'available'
WHERE vehicle_id = 1;

COMMIT;

-- ============================================================================
-- ANGGOTA 3: Penjadwalan Servis Bengkel & Mutasi Cabang Penempatan Armada
-- Masalah  : Unit pasca-sewa perlu perbaikan bumper & ganti oli sehingga tidak
--            boleh disewakan selama servis, lalu setelah selesai dipindahkan ke
--            cabang lain yang kekurangan unit.
-- ============================================================================
BEGIN;

-- 1. Catat jadwal & biaya perbaikan di tabel maintenance
INSERT INTO maintenance (vehicle_id, service_date, description, cost, workshop_name)
VALUES (1, '2026-11-25', 'Ganti oli mesin, servis rem, dan poles bumper depan kiri', 1350000.00, 'Bengkel Resmi Astra Karawaci')
RETURNING maintenance_id, vehicle_id, cost, workshop_name;

-- 2. Ubah status mobil menjadi 'maintenance' agar terkunci dari penyewaan
UPDATE vehicle
SET status = 'maintenance'
WHERE vehicle_id = 1
RETURNING vehicle_id, plate_number, status;

COMMIT;

-- Setelah servis selesai: mutasi unit ke Cabang Pondok Indah (branch_id = 2) & aktifkan kembali
UPDATE vehicle
SET branch_id     = 2,
    assigned_date = CURRENT_DATE,
    status        = 'available'
WHERE vehicle_id = 1
RETURNING vehicle_id, plate_number, branch_id, assigned_date, status;

-- ============================================================================
-- ANGGOTA 4: Pembaruan Data Pelanggan Lama (UPSERT) & Pembatalan Booking + Refund
-- Masalah  : Pelanggan lama mendaftar ulang dengan nomor HP & alamat baru (cegah
--            duplikasi NIK lewat ON CONFLICT), lalu melakukan booking namun batal
--            sebelum tanggal mulai sehingga dana di-refund dan unit dilepas lagi.
-- ============================================================================
-- 1. UPSERT data pelanggan berdasarkan NIK (tidak gagal kena UNIQUE constraint)
INSERT INTO customer (full_name, nik, phone, email, address, driver_license_no)
VALUES ('Rina Wijaya', '3174022008980002', '081988887777', 'rina@email.com', 'Jl. Kemang Raya No. 45', 'SIM-A-100002')
ON CONFLICT (nik) DO UPDATE
SET phone   = EXCLUDED.phone,
    address = EXCLUDED.address
RETURNING customer_id, full_name, phone, address;

-- 2. Pelanggan membuat booking & membayar DP/lunas lebih dulu
BEGIN;

INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
VALUES (2, 2, 1, '2026-11-28', '2026-11-30', 850000.00, 'booked')
RETURNING rental_id, total_price, rental_status;

UPDATE vehicle SET status = 'booked' WHERE vehicle_id = 2;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (2, 2550000.00, 'transfer', 'paid');

COMMIT;

-- 3. Pelanggan membatalkan booking sebelum start_date: batalkan sewa, refund bayar, lepas mobil
BEGIN;

UPDATE rental
SET rental_status = 'cancelled'
WHERE rental_id = 2 AND rental_status = 'booked';

UPDATE payment
SET payment_status = 'refunded'
WHERE rental_id = 2 AND payment_status = 'paid';

UPDATE vehicle
SET status = 'available'
WHERE vehicle_id = (SELECT vehicle_id FROM rental WHERE rental_id = 2);

COMMIT;
