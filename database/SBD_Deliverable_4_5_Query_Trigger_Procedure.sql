-- ============================================================================
-- FILE      : SBD_Deliverable_4_5_Query_Trigger_Procedure.sql
-- DESKRIPSI : Deliverable SBD No. 4 (Kumpulan Query Kompleks: JOIN, Subquery,
--             Agregasi) & Deliverable SBD No. 5 (Trigger, Trigger Function,
--             dan Stored Procedure) untuk Sistem Rental Mobil
-- DBMS      : PostgreSQL (DBeaver)
-- PRASYARAT : Jalankan setelah TRD_Rental_Mobil_DDL_v1.sql dan
--             Studi_Kasus_4_Anggota_Rental_Mobil.sql selesai dieksekusi.
-- ============================================================================


-- ============================================================================
-- BAGIAN 1: KUMPULAN QUERY KOMPLEKS (DELIVERABLE SBD NO. 4)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: Multi-Table JOIN (6 Tabel)
-- Tujuan : Menampilkan riwayat transaksi penyewaan secara komprehensif dengan
--          menggabungkan data pelanggan, kendaraan, kategori, cabang, pegawai,
--          serta berita acara pengembalian (LEFT JOIN karena tidak semua sewa
--          sudah dikembalikan atau bisa berstatus cancelled).
-- ----------------------------------------------------------------------------
SELECT
    r.rental_id,
    c.full_name                                  AS nama_pelanggan,
    v.plate_number                               AS nomor_plat,
    v.brand || ' ' || v.model                    AS unit_kendaraan,
    cat.category_name                            AS kategori,
    b.branch_name                                AS cabang_saat_ini,
    e.full_name                                  AS petugas_layanan,
    r.start_date,
    r.end_date,
    (r.end_date - r.start_date) + 1              AS durasi_hari,
    r.total_price                                AS total_biaya_sewa,
    r.rental_status,
    vr.return_date,
    COALESCE(vr.late_days, 0)                    AS hari_terlambat,
    COALESCE(vr.penalty_fee, 0)                  AS denda_keterlambatan
FROM rental r
INNER JOIN customer c        ON r.customer_id = c.customer_id
INNER JOIN vehicle v         ON r.vehicle_id = v.vehicle_id
INNER JOIN category cat      ON v.category_id = cat.category_id
INNER JOIN branch b          ON v.branch_id = b.branch_id
INNER JOIN employee e        ON r.employee_id = e.employee_id
LEFT JOIN  vehicle_return vr ON r.rental_id = vr.rental_id
ORDER BY r.rental_id ASC;


-- ----------------------------------------------------------------------------
-- QUERY 2: JOIN + Agregasi (COUNT, SUM, AVG, GROUP BY, HAVING)
-- Tujuan : Menghitung jumlah transaksi, jumlah pembayaran sah ('paid'), total
--          pemasukan bersih (tidak menghitung pembayaran 'refunded'), dan
--          rata-rata nominal pembayaran per cabang.
-- ----------------------------------------------------------------------------
SELECT
    b.branch_id,
    b.branch_name,
    b.city,
    COUNT(DISTINCT r.rental_id)                  AS jumlah_transaksi_sewa,
    COUNT(p.payment_id)                          AS jumlah_pembayaran_lunas,
    COALESCE(SUM(p.amount), 0)                   AS total_pendapatan_lunas,
    ROUND(COALESCE(AVG(p.amount), 0), 2)         AS rata_rata_nominal_bayar
FROM branch b
LEFT JOIN vehicle v  ON b.branch_id = v.branch_id
LEFT JOIN rental r   ON v.vehicle_id = r.vehicle_id
LEFT JOIN payment p  ON r.rental_id = p.rental_id AND p.payment_status = 'paid'
GROUP BY b.branch_id, b.branch_name, b.city
HAVING COUNT(DISTINCT r.rental_id) >= 0
ORDER BY total_pendapatan_lunas DESC;


-- ----------------------------------------------------------------------------
-- QUERY 3: Scalar Subquery di Klausa SELECT & WHERE
-- Tujuan : Mengidentifikasi armada kelas atas yang memiliki tarif harian
--          (daily_rate) lebih mahal daripada rata-rata tarif seluruh armada,
--          sekaligus menampilkan selisih nominalnya terhadap rata-rata armada.
-- ----------------------------------------------------------------------------
SELECT
    v.vehicle_id,
    v.plate_number,
    v.brand || ' ' || v.model                    AS unit_kendaraan,
    cat.category_name,
    v.daily_rate,
    (SELECT ROUND(AVG(daily_rate), 2) FROM vehicle) AS rata_rata_tarif_armada,
    v.daily_rate - (SELECT ROUND(AVG(daily_rate), 2) FROM vehicle) AS selisih_di_atas_rata_rata
FROM vehicle v
INNER JOIN category cat ON v.category_id = cat.category_id
WHERE v.daily_rate > (SELECT AVG(daily_rate) FROM vehicle)
ORDER BY v.daily_rate DESC;


-- ----------------------------------------------------------------------------
-- QUERY 4: Subquery Agregasi (CTE / Derived Table) - Analisis Profitabilitas Unit
-- Tujuan : Menghitung laba bersih operasional setiap unit mobil dengan cara
--          mengurangkan total pendapatan pembayaran lunas ('paid') terhadap
--          total biaya perawatan bengkel (maintenance) masing-masing unit.
-- ----------------------------------------------------------------------------
WITH pendapatan_per_mobil AS (
    SELECT
        r.vehicle_id,
        COUNT(DISTINCT r.rental_id)              AS total_disewa,
        COALESCE(SUM(p.amount), 0)               AS total_pendapatan
    FROM rental r
    LEFT JOIN payment p
           ON r.rental_id = p.rental_id
          AND p.payment_status = 'paid'
    GROUP BY r.vehicle_id
),
biaya_servis_per_mobil AS (
    SELECT
        m.vehicle_id,
        COUNT(m.maintenance_id)                  AS frekuensi_servis,
        COALESCE(SUM(m.cost), 0)                 AS total_biaya_servis
    FROM maintenance m
    GROUP BY m.vehicle_id
)
SELECT
    v.vehicle_id,
    v.plate_number,
    v.brand || ' ' || v.model                    AS unit_kendaraan,
    v.status                                     AS status_saat_ini,
    COALESCE(pm.total_disewa, 0)                 AS total_disewa,
    COALESCE(pm.total_pendapatan, 0)             AS total_pendapatan,
    COALESCE(bs.frekuensi_servis, 0)             AS frekuensi_servis,
    COALESCE(bs.total_biaya_servis, 0)           AS total_biaya_servis,
    COALESCE(pm.total_pendapatan, 0) - COALESCE(bs.total_biaya_servis, 0) AS laba_bersih_unit
FROM vehicle v
LEFT JOIN pendapatan_per_mobil pm   ON v.vehicle_id = pm.vehicle_id
LEFT JOIN biaya_servis_per_mobil bs ON v.vehicle_id = bs.vehicle_id
ORDER BY laba_bersih_unit DESC;


-- ----------------------------------------------------------------------------
-- QUERY 5: Correlated Subquery dengan Operator NOT EXISTS
-- Tujuan : Menampilkan daftar kendaraan yang belum pernah memiliki catatan
--          servis di tabel maintenance sebagai dasar penjadwalan inspeksi rutin.
-- ----------------------------------------------------------------------------
SELECT
    v.vehicle_id,
    v.plate_number,
    v.brand || ' ' || v.model                    AS unit_kendaraan,
    v.year,
    b.branch_name,
    v.status
FROM vehicle v
INNER JOIN branch b ON v.branch_id = b.branch_id
WHERE NOT EXISTS (
    SELECT 1
    FROM maintenance m
    WHERE m.vehicle_id = v.vehicle_id
)
ORDER BY v.vehicle_id ASC;


-- ============================================================================
-- BAGIAN 2: TRIGGER & STORED PROCEDURE (DELIVERABLE SBD NO. 5)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. TRIGGER FUNCTION & TRIGGER: Hitung Otomatis Keterlambatan & Denda
-- Tujuan : Mengatasi keterbatasan generated column PostgreSQL yang tidak bisa
--          mereferensikan kolom lintas tabel. Saat baris dimasukkan ke tabel
--          vehicle_return, trigger ini otomatis mengambil end_date dan
--          daily_rate_applied dari tabel rental, lalu mengisi late_days dan
--          penalty_fee (tarif denda = 100% tarif harian per hari keterlambatan).
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_hitung_denda_pengembalian()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_end_date   date;
    v_daily_rate numeric(12,2);
BEGIN
    SELECT end_date, daily_rate_applied
    INTO v_end_date, v_daily_rate
    FROM rental
    WHERE rental_id = NEW.rental_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Transaksi rental dengan ID % tidak ditemukan.', NEW.rental_id;
    END IF;

    NEW.late_days := GREATEST(0, NEW.return_date - v_end_date);
    NEW.penalty_fee := NEW.late_days * v_daily_rate;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_hitung_denda_pengembalian ON vehicle_return;

CREATE TRIGGER trg_hitung_denda_pengembalian
BEFORE INSERT OR UPDATE OF return_date, rental_id
ON vehicle_return
FOR EACH ROW
EXECUTE FUNCTION fn_hitung_denda_pengembalian();


-- ----------------------------------------------------------------------------
-- 2. STORED PROCEDURE: Proses Pengembalian Kendaraan Terpadu (ACID)
-- Tujuan : Menyederhanakan transaksi pengembalian mobil dalam 1 panggilan CALL:
--          (1) Validasi status rental harus 'ongoing' (dengan kunci baris FOR UPDATE),
--          (2) Insert ke vehicle_return (trigger otomatis mengisi late_days & penalty_fee),
--          (3) Jika ada denda > 0, otomatis mencatat pelunasan denda ke tabel payment,
--          (4) Mengubah rental_status menjadi 'completed',
--          (5) Memulihkan status mobil di tabel vehicle menjadi 'available'.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_proses_pengembalian_mobil(
    p_rental_id      integer,
    p_return_date    date,
    p_condition_note text,
    p_payment_method varchar(20) DEFAULT 'transfer'
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_vehicle_id    integer;
    v_rental_status varchar(20);
    v_penalty_fee   numeric(12,2);
BEGIN
    SELECT vehicle_id, rental_status
    INTO v_vehicle_id, v_rental_status
    FROM rental
    WHERE rental_id = p_rental_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Rental ID % tidak ditemukan.', p_rental_id;
    END IF;

    IF v_rental_status <> 'ongoing' THEN
        RAISE EXCEPTION 'Rental ID % tidak berstatus ongoing (status saat ini: %).', p_rental_id, v_rental_status;
    END IF;

    -- 1. Catat pengembalian (Trigger trg_hitung_denda_pengembalian otomatis menghitung denda)
    INSERT INTO vehicle_return (rental_id, return_date, condition_note)
    VALUES (p_rental_id, p_return_date, p_condition_note)
    RETURNING penalty_fee INTO v_penalty_fee;

    -- 2. Catat pembayaran denda otomatis jika penalty_fee > 0
    IF v_penalty_fee > 0 THEN
        INSERT INTO payment (rental_id, amount, payment_method, payment_status)
        VALUES (p_rental_id, v_penalty_fee, p_payment_method, 'paid');
    END IF;

    -- 3. Selesaikan status penyewaan
    UPDATE rental
    SET rental_status = 'completed'
    WHERE rental_id = p_rental_id;

    -- 4. Kembalikan status armada menjadi available
    UPDATE vehicle
    SET status = 'available'
    WHERE vehicle_id = v_vehicle_id;
END;
$$;


-- ============================================================================
-- BAGIAN 3: SIMULASI PENGUJIAN TRIGGER & STORED PROCEDURE (SIAP DEMO)
-- Catatan: Menggunakan data unit ke-3 (Honda Brio RS, vehicle_id = 3) agar
--          tidak mengganggu hasil skenario Anggota 1-4 sebelumnya.
-- ============================================================================
BEGIN;

INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
VALUES (1, 3, 2, '2026-12-01', '2026-12-02', 350000.00, 'ongoing')
RETURNING rental_id, start_date, end_date, total_price, rental_status;

UPDATE vehicle
SET status = 'rented'
WHERE vehicle_id = 3;

INSERT INTO payment (rental_id, amount, payment_method, payment_status)
VALUES (3, 700000.00, 'qris', 'paid');

COMMIT;

-- Panggil Stored Procedure untuk pengembalian terlambat 1 hari (end_date: 2026-12-02, kembali: 2026-12-03)
-- Trigger otomatis menghitung late_days = 1 dan penalty_fee = Rp 350.000
CALL sp_proses_pengembalian_mobil(
    3,
    '2026-12-03',
    'Pengembalian via Stored Procedure: terlambat 1 hari, kondisi bodi baik',
    'qris'
);

-- Verifikasi hasil otomatis dari Trigger & Stored Procedure:
SELECT * FROM vehicle_return WHERE rental_id = 3;
SELECT * FROM payment WHERE rental_id = 3;
SELECT rental_id, rental_status FROM rental WHERE rental_id = 3;
SELECT vehicle_id, plate_number, status FROM vehicle WHERE vehicle_id = 3;
