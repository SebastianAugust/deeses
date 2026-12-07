-- =============================================================================
-- migrasi_rename_c_kolom.sql
-- Hapus kolom duplikat "C1" dan "C4", ganti nama "C2" menjadi jarak_kampus_km
-- pada tabel public.kos.
--
-- CATATAN: FASE 2 di bawah sudah digantikan supabase/migrasi_drop_c2_c4.sql. Kolom "C1"
-- sudah dihapus dari tabel, jadi FASE 2 di sini akan gagal; pakai file itu.
--
-- TIDAK dijalankan otomatis. Jalankan sendiri di Supabase > SQL Editor, per fase,
-- dan BACA hasil setiap query verifikasi sebelum lanjut.
--
-- Latar belakang (diverifikasi atas data_bersih/kos_bersih.csv, 354 baris):
--   "C1" = harga                                  (354/354 identik)
--   "C4" = luas_kamar_m2                          (354/354 identik)
--   "C2" = least(jarak_unpad_km, jarak_itb_km)    -> dipindah ke jarak_kampus_km
--
-- Urutan:
--   0. Ekspor tabel public.kos ke CSV (cadangan).
--   1. FASE 1  -> SEBELUM deploy kode baru. Aman: kolom lama tetap ada, kode lama
--                 (yang masih membaca "C2"/"C4") tetap jalan.
--   2. Deploy kode baru (membaca jarak_kampus_km dan luas_kamar_m2), cek web jalan:
--      hasil peringkat, detail kos, piece "Dekat salah satu kampus" dan "Luas kamar".
--   3. FASE 2  -> SETELAH kode baru ter-deploy dan dicek jalan. Menghapus kolom lama.
-- =============================================================================


-- =============================================================================
-- FASE 1 — jalankan SEBELUM deploy kode baru
-- =============================================================================

-- 1a. Catat tipe kolom lama (dipakai bila perlu rollback fase 2). Simpan hasilnya.
select column_name, data_type, numeric_precision, numeric_scale
from information_schema.columns
where table_schema = 'public' and table_name = 'kos'
  and column_name in ('C1', 'C2', 'C4', 'harga', 'luas_kamar_m2', 'jarak_kampus_km')
order by column_name;

-- 1b. Tambah kolom baru dan salin nilainya.
begin;

alter table public.kos add column if not exists jarak_kampus_km numeric;

update public.kos set jarak_kampus_km = "C2";

commit;

-- 1c. Verifikasi (semua harus sesuai komentar sebelum lanjut ke deploy).
select count(*) as jumlah_baris from public.kos;                            -- 354

select count(*) as jarak_beda from public.kos
where jarak_kampus_km is distinct from "C2";                                -- harus 0

select count(*) as luas_beda from public.kos
where luas_kamar_m2 is distinct from "C4";                                  -- harus 0

select count(*) as harga_beda from public.kos
where harga is distinct from "C1";                                          -- harus 0

-- Informasi saja: jarak_kampus_km seharusnya = yang terdekat dari dua kampus.
select count(*) as bukan_minimum from public.kos
where jarak_kampus_km is distinct from least(jarak_unpad_km, jarak_itb_km); -- diharapkan 0

-- Bila luas_beda atau harga_beda bukan 0: BERHENTI. Jangan lanjut ke fase 2;
-- cek dulu baris mana yang berbeda, misalnya:
--   select id, nama, luas_kamar_m2, "C4" from public.kos where luas_kamar_m2 is distinct from "C4";
--   select id, nama, harga, "C1"         from public.kos where harga is distinct from "C1";


-- =============================================================================
-- FASE 2 — jalankan SETELAH kode baru ter-deploy dan dicek jalan
-- =============================================================================
-- Ulangi dulu verifikasi 1c (data bisa berubah di antara fase 1 dan fase 2);
-- semua hitungan "_beda" harus tetap 0.
--
-- Tanpa CASCADE dengan sengaja: bila ada view/fungsi yang masih memakai kolom lama,
-- perintah ini gagal (bukan diam-diam ikut menghapus objek lain).

begin;

alter table public.kos
  drop column "C1",
  drop column "C2",
  drop column "C4";

commit;

-- Verifikasi fase 2: harus 0 baris.
select column_name from information_schema.columns
where table_schema = 'public' and table_name = 'kos'
  and column_name in ('C1', 'C2', 'C4', 'c1', 'c2', 'c4');


-- =============================================================================
-- ROLLBACK FASE 2 — hanya bila perlu kembali ke kode lama
-- =============================================================================
-- Mengembalikan kolom lama dan mengisinya dari kolom baru. Sesuaikan tipe di bawah
-- dengan hasil query 1a bila tipe aslinya bukan numeric. Kolom yang ditambah kembali
-- muncul di urutan paling akhir tabel (urutan kolom tidak memengaruhi `select *` di kode).
--
-- begin;
--
-- alter table public.kos
--   add column if not exists "C1" numeric,
--   add column if not exists "C2" numeric,
--   add column if not exists "C4" numeric;
--
-- update public.kos set
--   "C1" = harga,
--   "C2" = jarak_kampus_km,
--   "C4" = luas_kamar_m2;
--
-- commit;
--
-- -- Verifikasi rollback: ketiganya harus 0.
-- select count(*) filter (where "C1" is distinct from harga)           as c1_beda,
--        count(*) filter (where "C2" is distinct from jarak_kampus_km) as c2_beda,
--        count(*) filter (where "C4" is distinct from luas_kamar_m2)   as c4_beda
-- from public.kos;
--
-- Rollback FASE 1 (bila belum masuk fase 2 dan ingin membatalkan semuanya):
--   alter table public.kos drop column jarak_kampus_km;
