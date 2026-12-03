-- ============================================================================
-- FILE      : SBD_Query_Kompleks_dan_Trigger_Rental_Mobil.sql
-- DESKRIPSI : Pelengkap Deliverable SBD No. 4 (Query Kompleks: JOIN, Subquery,
--             Agregasi) dan No. 5 (Trigger, Trigger Function, Stored Procedure)
-- DBMS      : PostgreSQL (DBeaver)
-- PRASYARAT : Jalankan setelah TRD_Rental_Mobil_DDL_v1.sql & Seed/Demo Data
-- ============================================================================

-- ============================================================================
-- BAGIAN A: KUMPULAN QUERY KOMPLEKS (DELIVERABLE SBD NO. 4)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: Multi-Table JOIN (6 Tabel)
-- Tujuan : Menampilkan laporan operasional detail seluruh transaksi penyewaan
--          yang menggabungkan data pelanggan, unit mobil, kategori, cabang,
--          petugas pencatat, serta status pengembalian (jika sudah kembali).
-- ----------------------------------------------------------------------------
SELECT
    r.rental_id,
    c.full_name                                  AS nama_pelanggan,
    v.plate_number                               AS nomor_plat,
    v.brand || ' ' || v.model                    AS unit_kendaraan,
    cat.category_name                            AS kategori,
    b.branch_name                                AS cabang_penempatan,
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
INNER JOIN customer c       ON r.customer_id = c.customer_id
INNER JOIN vehicle v        ON r.vehicle_id = v.vehicle_id
INNER JOIN category cat     ON v.category_id = cat.category_id
INNER JOIN branch b         ON v.branch_id = b.branch_id
INNER JOIN employee e       ON r.employee_id = e.employee_id
LEFT JOIN  vehicle_return vr ON r.rental_id = vr.rental_id
ORDER BY r.rental_id ASC;

-- ----------------------------------------------------------------------------
-- QUERY 2: JOIN + Agregasi (COUNT, SUM, AVG, GROUP BY, HAVING)
-- Tujuan : Menghitung total pemasukan terverifikasi ('paid'), jumlah transaksi,
--          dan rata-rata pembayaran per cabang untuk evaluasi kinerja cabang.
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
-- QUERY 3: Scalar Subquery di Klausa WHERE
-- Tujuan : Mengidentifikasi unit kendaraan kelas premium yang memiliki tarif
--          harian di atas rata-rata tarif harian seluruh armada perusahaan.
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
-- QUERY 4: Subquery Agregasi (Derived Table / CTE) - Analisis Profitabilitas Unit
-- Tujuan : Membandingkan total pendapatan pembayaran ('paid') dengan total biaya
--          perawatan bengkel (maintenance) untuk mengetahui laba bersih tiap mobil.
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
-- QUERY 5: Correlated Subquery dengan NOT EXISTS
-- Tujuan : Mencari daftar kendaraan yang belum pernah memiliki riwayat servis
--          di tabel maintenance agar tim operasional bisa menjadwalkan inspeksi.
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
-- BAGIAN B: TRIGGER & STORED PROCEDURE (DELIVERABLE SBD NO. 5)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. TRIGGER FUNCTION & TRIGGER: Perhitungan Otomatis Keterlambatan & Denda
-- Tujuan : Menghitung kolom late_days dan penalty_fee secara otomatis saat
--          baris baru dimasukkan atau diubah pada tabel vehicle_return, dengan
--          mengambil end_date dan daily_rate_applied dari tabel rental.
--          (Menjawab keterbatasan generated column lintas tabel di PostgreSQL)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_hitung_denda_pengembalian()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_end_date   date;
    v_daily_rate numeric(12,2);
BEGIN
    -- Ambil tanggal selesai sewa & tarif harian berlaku dari tabel rental
    SELECT end_date, daily_rate_applied
    INTO v_end_date, v_daily_rate
    FROM rental
    WHERE rental_id = NEW.rental_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Transaksi rental dengan ID % tidak ditemukan.', NEW.rental_id;
    END IF;

    -- Hitung jumlah hari terlambat (minimal 0 jika tepat waktu / lebih cepat)
    NEW.late_days := GREATEST(0, NEW.return_date - v_end_date);

    -- Hitung denda keterlambatan = late_days x 100% tarif harian berlaku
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
-- 2. STORED PROCEDURE: Proses Pengembalian Unit Otomatis & Terintegrasi
-- Tujuan : Membungkus alur pengembalian kendaraan ke dalam 1 prosedur atomik:
--          (1) Mencatat vehicle_return (trigger otomatis hitung denda),
--          (2) Mencatat pembayaran denda ke payment jika penalty_fee > 0,
--          (3) Mengubah rental_status menjadi 'completed',
--          (4) Mengubah status kendaraan menjadi 'available'.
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
    -- Validasi transaksi sewa & kunci baris (FOR UPDATE) guna mencegah race condition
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

    -- 1. Catat pengembalian (Trigger trg_hitung_denda_pengembalian mengisi late_days & penalty_fee)
    INSERT INTO vehicle_return (rental_id, return_date, condition_note)
    VALUES (p_rental_id, p_return_date, p_condition_note)
    RETURNING penalty_fee INTO v_penalty_fee;

    -- 2. Jika terdapat denda > 0, otomatis catat ke tabel payment
    IF v_penalty_fee > 0 THEN
        INSERT INTO payment (rental_id, amount, payment_method, payment_status)
        VALUES (p_rental_id, v_penalty_fee, p_payment_method, 'paid');
    END IF;

    -- 3. Perbarui status transaksi rental menjadi 'completed'
    UPDATE rental
    SET rental_status = 'completed'
    WHERE rental_id = p_rental_id;

    -- 4. Kembalikan status armada menjadi 'available'
    UPDATE vehicle
    SET status = 'available'
    WHERE vehicle_id = v_vehicle_id;
END;
$$;

-- ============================================================================
-- CONTOH PENGUJIAN TRIGGER & STORED PROCEDURE (OPSIONAL SAAT DEMO)
-- ============================================================================
-- INSERT INTO rental (customer_id, vehicle_id, employee_id, start_date, end_date, daily_rate_applied, rental_status)
-- VALUES (1, 3, 2, '2026-12-01', '2026-12-02', 350000.00, 'ongoing');
-- UPDATE vehicle SET status = 'rented' WHERE vehicle_id = 3;
--
-- -- Panggil Stored Procedure (terlambat 1 hari: 2026-12-03 -> otomatis denda Rp 350.000)
-- CALL sp_proses_pengembalian_mobil(3, '2026-12-03', 'Kembali terlambat 1 hari, kondisi bodi baik', 'qris');
--
-- -- Verifikasi hasil otomatis pada vehicle_return, payment, rental, dan vehicle:
-- SELECT * FROM vehicle_return WHERE rental_id = 3;
-- SELECT * FROM payment WHERE rental_id = 3;
