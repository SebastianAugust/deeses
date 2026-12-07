# data_bersih — data kos yang dirapikan (CariKos / DSS Kos Jatinangor)

Model teman (`../model_dss.py`) hanya disesuaikan nama kolomnya (lihat "Kolom" di bawah). Skrip pembuat data dan berkas antara (geokode, cache jarak, ukuran kamar asli) sudah tidak disimpan di repo; yang tersisa di folder ini hanya data akhir dan SQL yang sudah dijalankan.

## Kolom
- `harga`: harga per bulan. Kolom duplikat lama `C1` (sama persis) sudah dihapus.
- `luas_kamar_m2`: luas kamar (m²). Kolom duplikat lama `C4` (sama persis) sudah dihapus.
- `jarak_kampus_km`: jarak ke kampus terdekat = min(`jarak_unpad_km`, `jarak_itb_km`); dulu bernama `C2`.
- `C3`, `C5`–`C8` (skor sintetis/komposit lama) tidak ada di CSV ini dan tidak dipakai sebagai kriteria.
- Perubahan nama di tabel Supabase: `../../supabase/migrasi_rename_c_kolom.sql` fase 1 (menambah `jarak_kampus_km`), lalu `../../supabase/migrasi_drop_c2_c4.sql` (menghapus `C2` dan `C4`, setelah kode baru ter-deploy).

## Status data: sebagian SIMULASI / PERKIRAAN
Data kos ini untuk tugas kuliah dan **tidak semuanya terverifikasi**. Web, laporan, dan README harus menyebutnya.

| Kolom `koordinat_status` | Jumlah | Arti |
|---|---|---|
| `terverifikasi` | 8 | Dicek manual lewat Mamikos / Google Maps |
| `geokode` | 177 | Hasil pencarian nama di Google (titik bangunan, di Jatinangor, tidak bentrok antar-kos) |
| `perkiraan` | 169 | Titik meragukan: hanya area, atau satu titik dipakai banyak kos berbeda (dipakai koordinat lama), atau belum dikonfirmasi. Bisa meleset 1–2 km |

`alamat` hanya diisi untuk `terverifikasi` dan `geokode` (183 kos); yang lain kosong, bukan alamat karangan.
Catatan: hasil geokoder berasal dari Google; aturan penyimpanan koordinat/alamat hasil Google untuk proyek ini **belum diverifikasi**.

## Arti nilai 0 pada kolom fasilitas
`0` = **tidak tercantum** (bisa tidak ada, bisa tidak diketahui), bukan "pasti tidak ada". Contoh: 63 kos punya `k_mandi_dalam=0` tapi `shower=1`. Di web ditampilkan "-"; di SAW tetap dihitung 0. `termasuk_listrik=0` = "tidak termasuk".

## Yang dibersihkan
- **354 kos** dari 357 (Supabase 360): dibuang Haffair (Rancaekek), Fengsui (Cileunyi), Nasution (tutup permanen) dan 3 rumah kontrakan (hanya ada di Supabase).
- **Luas kamar**: dihitung ulang dari teks ukuran asli di xlsx asli (mis. "3x4"). 63 baris di data teman berbeda (banyak yang diisi 12 m² padahal ukurannya 3x3, 4x5, dst.). 4 kos tanpa ukuran masuk akal → kosong (`luas_status = tidak_tercantum`): Azahra Tipe A, Bumi Sadang Tipe A, Pondok Tirta Tipe A dan B.
- **Nama ganda**: yang kedua diberi " (2)" di kolom `nama` (3 kos), tanpa kolom baru.
- **Harga**: 55 harga berasal dari harga tahunan dibagi 12 → `basis_harga = tahun_dibagi_12` (selain itu `bulan`). Tidak semua kos bisa dibayar bulanan.
- **Jarak**: dikosongkan dulu di `migrasi.sql` (jarak lama dari koordinat lama), lalu diisi lagi oleh `jarak.sql` (jarak rute hasil hitung).

## Urutan yang sudah dijalankan (catatan)
1. Ekspor tabel `public.kos` dari Supabase ke CSV sebagai cadangan.
2. Supabase > SQL Editor: preflight di kepala `migrasi.sql`, lalu seluruh `migrasi.sql`. Hasil akhir: `jumlah = 354`, `nama_unik = 354`, `tanpa_status = 0`.
3. Jalankan `jarak.sql` di SQL Editor.
4. Ganti nama kolom: `supabase/migrasi_rename_c_kolom.sql` fase 1 (sebelum deploy kode baru). `C1`, `C3`, `C5`–`C8` sudah dihapus dari tabel.
5. Sesudah kode baru ter-deploy dan dicek: `supabase/migrasi_drop_c2_c4.sql` (menghapus `C2` dan `C4`; menggantikan fase 2 di file rename).

`migrasi.sql` dan `jarak.sql` sudah ditulis ulang memakai nama kolom baru (`luas_kamar_m2`, `jarak_kampus_km`); nilai datanya tidak berubah.

## Jarak
Jarak rute mobil lewat OSRM (data OpenStreetMap), ke Unpad (Tugu Makalangan/Gerlam, -6.9313996, 107.7761314) dan ITB Jatinangor (-6.9336088, 107.7682456); `jarak_kampus_km` = yang terdekat. Ini **perkiraan jarak rute**, tidak dikalibrasi dengan Google (dari sampel kecil OSRM ±15–45% lebih panjang, konsisten). Garis lurus tidak dipakai (2,5–4× terlalu pendek). Tampilkan dibulatkan 0,1 km dan berlabel "perkiraan".

## File
| File | Isi |
|---|---|
| `kos_bersih.csv` | data akhir (354 baris) |
| `migrasi.sql`, `jarak.sql` | perubahan untuk Supabase yang sudah dijalankan (tidak menyentuh foto/fasilitas) |
