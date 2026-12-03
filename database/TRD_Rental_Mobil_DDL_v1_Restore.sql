-- ============================================================================
-- FILE      : TRD_Rental_Mobil_DDL_v1.sql
-- DESKRIPSI : Script SQL v1 - Pembuatan Tabel & Constraint (PostgreSQL)
-- SUMBER    : TRD - Rental Mobil (trd-rental-mobil-v2) & Materi Lab 8
-- URUTAN    : Tabel Induk -> Tabel Anak (9 Tabel, 9 Foreign Key)
-- ============================================================================

-- Opsional untuk reset struktur tabel (urut dari tabel anak ke induk):
-- DROP TABLE IF EXISTS maintenance;
-- DROP TABLE IF EXISTS vehicle_return;
-- DROP TABLE IF EXISTS payment;
-- DROP TABLE IF EXISTS rental;
-- DROP TABLE IF EXISTS customer;
-- DROP TABLE IF EXISTS vehicle;
-- DROP TABLE IF EXISTS employee;
-- DROP TABLE IF EXISTS branch;
-- DROP TABLE IF EXISTS category;

-- 1. CATEGORY (Tabel Induk)
CREATE TABLE category (
    category_id   integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_name varchar(50)  NOT NULL UNIQUE,
    description   text,
    seat_capacity integer      NOT NULL CHECK (seat_capacity > 0)
);

-- 2. BRANCH (Tabel Induk)
CREATE TABLE branch (
    branch_id   integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch_name varchar(100) NOT NULL,
    address     varchar(200),
    city        varchar(60)  NOT NULL,
    phone       varchar(20)
);

-- 3. EMPLOYEE (Tabel Anak dari BRANCH)
CREATE TABLE employee (
    employee_id integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch_id   integer      NOT NULL REFERENCES branch(branch_id) ON DELETE RESTRICT,
    full_name   varchar(100) NOT NULL,
    position    varchar(50)  NOT NULL,
    phone       varchar(20),
    hire_date   date         DEFAULT CURRENT_DATE
);

-- 4. VEHICLE (Tabel Anak dari CATEGORY & BRANCH)
--    * assigned_date adalah atribut relasi OWNS yang ikut ke tabel sisi N
CREATE TABLE vehicle (
    vehicle_id    integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_id   integer       NOT NULL REFERENCES category(category_id) ON DELETE RESTRICT,
    branch_id     integer       NOT NULL REFERENCES branch(branch_id) ON DELETE RESTRICT,
    plate_number  varchar(15)   NOT NULL UNIQUE,
    brand         varchar(50)   NOT NULL,
    model         varchar(50)   NOT NULL,
    year          smallint      CHECK (year >= 2000),
    color         varchar(30),
    daily_rate    numeric(12,2) NOT NULL CHECK (daily_rate > 0),
    status        varchar(20)   DEFAULT 'available'
                  CHECK (status IN ('available', 'booked', 'rented', 'maintenance')),
    assigned_date date          DEFAULT CURRENT_DATE
);

-- 5. CUSTOMER (Tabel Induk)
CREATE TABLE customer (
    customer_id       integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name         varchar(100) NOT NULL,
    nik               char(16)     NOT NULL UNIQUE,
    phone             varchar(20)  NOT NULL,
    email             varchar(100) UNIQUE,
    address           varchar(200),
    driver_license_no varchar(20)  NOT NULL UNIQUE
);

-- 6. RENTAL (Tabel Anak dari CUSTOMER, VEHICLE, & EMPLOYEE)
--    * daily_rate_applied adalah atribut relasi RENTED_IN yang ikut ke tabel sisi N
--    * total_price adalah generated column STORED (durasi inklusif x daily_rate_applied)
--    * table-level constraint: chk_rental_dates (end_date >= start_date)
CREATE TABLE rental (
    rental_id          integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id        integer       NOT NULL REFERENCES customer(customer_id) ON DELETE RESTRICT,
    vehicle_id         integer       NOT NULL REFERENCES vehicle(vehicle_id) ON DELETE RESTRICT,
    employee_id        integer       NOT NULL REFERENCES employee(employee_id) ON DELETE RESTRICT,
    rental_date        date          NOT NULL DEFAULT CURRENT_DATE,
    start_date         date          NOT NULL,
    end_date           date          NOT NULL,
    daily_rate_applied numeric(12,2) NOT NULL CHECK (daily_rate_applied > 0),
    total_price        numeric(14,2) GENERATED ALWAYS AS (((end_date - start_date) + 1) * daily_rate_applied) STORED,
    rental_status      varchar(20)   DEFAULT 'booked'
                       CHECK (rental_status IN ('booked', 'ongoing', 'completed', 'cancelled')),
    CONSTRAINT chk_rental_dates CHECK (end_date >= start_date)
);

-- 7. PAYMENT (Tabel Anak dari RENTAL - Relasi 1:N)
CREATE TABLE payment (
    payment_id     integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rental_id      integer       NOT NULL REFERENCES rental(rental_id) ON DELETE RESTRICT,
    payment_date   timestamp     NOT NULL DEFAULT now(),
    amount         numeric(12,2) NOT NULL CHECK (amount > 0),
    payment_method varchar(20)   NOT NULL
                   CHECK (payment_method IN ('cash', 'transfer', 'qris', 'debit_card', 'credit_card')),
    payment_status varchar(20)   DEFAULT 'pending'
                   CHECK (payment_status IN ('pending', 'paid', 'failed', 'refunded'))
);

-- 8. VEHICLE_RETURN (Tabel Anak dari RENTAL - Relasi 1:1 via UNIQUE FK)
CREATE TABLE vehicle_return (
    return_id      integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rental_id      integer       NOT NULL UNIQUE REFERENCES rental(rental_id) ON DELETE RESTRICT,
    return_date    date          NOT NULL,
    late_days      integer       DEFAULT 0 CHECK (late_days >= 0),
    penalty_fee    numeric(12,2) DEFAULT 0 CHECK (penalty_fee >= 0),
    condition_note text
);

-- 9. MAINTENANCE (Tabel Anak dari VEHICLE - Relasi 1:N)
CREATE TABLE maintenance (
    maintenance_id integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vehicle_id     integer       NOT NULL REFERENCES vehicle(vehicle_id) ON DELETE RESTRICT,
    service_date   date          NOT NULL,
    description    text,
    cost           numeric(12,2) DEFAULT 0 CHECK (cost >= 0),
    workshop_name  varchar(100)
);
