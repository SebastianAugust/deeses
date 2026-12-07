-- =============================================================================
-- migrasi_drop_c2_c4.sql
-- Hapus kolom lama "C2" dan "C4" dari tabel public.kos.
--
-- !!! JALANKAN HANYA SETELAH KODE BARU TER-DEPLOY DAN DICEK JALAN !!!
-- Kode baru membaca jarak_kampus_km (pengganti "C2") dan luas_kamar_m2 (pengganti "C4").
-- Kode lama yang masih membaca "C2"/"C4" akan kehilangan nilai jarak/luas begitu
-- perintah ini dijalankan. Cek dulu di web: hasil peringkat, detail kos, piece
-- "Dekat salah satu kampus" dan "Luas kamar".
--
-- TIDAK dijalankan otomatis. Jalankan sendiri di Supabase > SQL Editor.
-- Langkah wajib sebelumnya: ekspor tabel public.kos ke CSV (cadangan).
--
-- Latar belakang (diverifikasi atas data Supabase, 354 baris):
--   "C2" = jarak_kampus_km   (selisih 0)
--   "C4" = luas_kamar_m2     (selisih 0; 4 baris kosong = luas_status 'tidak_tercantum')
--   "C1", "C3", "C5"–"C8" sudah dihapus dari tabel sebelumnya.
--
-- File ini menggantikan FASE 2 di migrasi_rename_c_kolom.sql (yang juga menghapus
-- "C1"; kolom itu sudah tidak ada sehingga perintah di sana akan gagal).
-- =============================================================================


-- 1. Cek ulang sebelum menghapus (data bisa berubah sejak verifikasi terakhir).
select count(*) as jumlah_baris from public.kos;                            -- 354

select count(*) as jarak_beda from public.kos
where jarak_kampus_km is distinct from "C2";                                -- harus 0

select count(*) as luas_beda from public.kos
where luas_kamar_m2 is distinct from "C4";                                  -- harus 0

-- Catat tipe kolom lama (dipakai bila perlu rollback). Simpan hasilnya.
select column_name, data_type, numeric_precision, numeric_scale
from information_schema.columns
where table_schema = 'public' and table_name = 'kos'
  and column_name in ('C2', 'C4', 'jarak_kampus_km', 'luas_kamar_m2')
order by column_name;

-- Bila jarak_beda atau luas_beda bukan 0: BERHENTI, jangan lanjut ke langkah 2.


-- 2. Hapus kolom lama.
-- Tanpa CASCADE dengan sengaja: bila ada view/fungsi yang masih memakai kolom lama,
-- perintah ini gagal (bukan diam-diam ikut menghapus objek lain).
begin;

alter table public.kos drop column "C2", drop column "C4";

commit;

-- Verifikasi: harus 0 baris.
select column_name from information_schema.columns
where table_schema = 'public' and table_name = 'kos'
  and column_name in ('C2', 'C4', 'c2', 'c4');


-- =============================================================================
-- ROLLBACK — hanya bila perlu kembali ke kode lama yang membaca "C2"/"C4"
-- =============================================================================
-- Menambah kembali kolom numeric lalu mengisinya dari kolom baru. Sesuaikan tipe
-- dengan hasil query di langkah 1 bila tipe aslinya bukan numeric. Kolom yang
-- ditambah kembali muncul di urutan paling akhir tabel.
--
-- begin;
--
-- alter table public.kos
--   add column if not exists "C2" numeric,
--   add column if not exists "C4" numeric;
--
-- update public.kos set
--   "C2" = jarak_kampus_km,
--   "C4" = luas_kamar_m2;
--
-- commit;
--
-- -- Verifikasi rollback: keduanya harus 0.
-- select count(*) filter (where "C2" is distinct from jarak_kampus_km) as c2_beda,
--        count(*) filter (where "C4" is distinct from luas_kamar_m2)   as c4_beda
-- from public.kos;
