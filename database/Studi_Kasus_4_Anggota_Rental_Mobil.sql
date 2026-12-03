TRUNCATE TABLE 
    maintenance, 
    vehicle_return, 
    payment, 
    rental, 
    customer, 
    vehicle, 
    employee, 
    branch, 
    category 
RESTART IDENTITY CASCADE;

-- ============================================================================
-- BAGIAN 0: SEED DATA MASTER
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
-- ============================================================================
BEGIN;

INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
VALUES (1, 1, 1, '2026-11-20', '2026-11-22', 600000.00, 'ongoing')
RETURNING rental_id, start_date, end_date, total_price, rental_status;

UPDATE vehicle
SET status = 'rented'
WHERE vehicle_id = 1 AND status = 'available'
RETURNING vehicle_id, plate_number, status;

SAVEPOINT sp_sebelum_payment;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 180000.00, 'qris', 'paid');

ROLLBACK TO SAVEPOINT sp_sebelum_payment;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 1800000.00, 'qris', 'paid')
RETURNING payment_id, rental_id, amount, payment_method, payment_status;

COMMIT;

-- ============================================================================
-- ANGGOTA 2: Pengembalian Terlambat, Pelunasan Denda, & Pemulihan Status Mobil
-- ============================================================================
BEGIN;

INSERT INTO vehicle_return (rental_id, return_date, late_days, penalty_fee, condition_note)
VALUES (1, '2026-11-24', 2, 1200000.00, 'Terlambat 2 hari; baret tipis di bumper depan kiri')
RETURNING return_id, rental_id, late_days, penalty_fee;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (1, 1200000.00, 'transfer', 'paid')
RETURNING payment_id, amount, payment_status;

UPDATE rental
SET rental_status = 'completed'
WHERE rental_id = 1;

UPDATE vehicle
SET status = 'available'
WHERE vehicle_id = 1;

COMMIT;

-- ============================================================================
-- ANGGOTA 3: Penjadwalan Servis Bengkel & Mutasi Cabang Penempatan Armada
-- ============================================================================
BEGIN;

INSERT INTO maintenance (vehicle_id, service_date, description, cost, workshop_name)
VALUES (1, '2026-11-25', 'Ganti oli mesin, servis rem, dan poles bumper depan kiri', 1350000.00, 'Bengkel Resmi Astra Karawaci')
RETURNING maintenance_id, vehicle_id, cost, workshop_name;

UPDATE vehicle
SET status = 'maintenance'
WHERE vehicle_id = 1
RETURNING vehicle_id, plate_number, status;

COMMIT;

UPDATE vehicle
SET branch_id     = 2,
    assigned_date = CURRENT_DATE,
    status        = 'available'
WHERE vehicle_id = 1
RETURNING vehicle_id, plate_number, branch_id, assigned_date, status;

-- ============================================================================
-- ANGGOTA 4: Pembaruan Data Pelanggan Lama (UPSERT) & Pembatalan Booking + Refund
-- ============================================================================
INSERT INTO customer (full_name, nik, phone, email, address, driver_license_no)
VALUES ('Rina Wijaya', '3174022008980002', '081988887777', 'rina@email.com', 'Jl. Kemang Raya No. 45', 'SIM-A-100002')
ON CONFLICT (nik) DO UPDATE
SET phone   = EXCLUDED.phone,
    address = EXCLUDED.address
RETURNING customer_id, full_name, phone, address;

BEGIN;

INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
VALUES (2, 2, 1, '2026-11-28', '2026-11-30', 850000.00, 'booked')
RETURNING rental_id, total_price, rental_status;

UPDATE vehicle SET status = 'booked' WHERE vehicle_id = 2;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (2, 2550000.00, 'transfer', 'paid');

COMMIT;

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