# Metode dan Data — CariKos (DSS Kos Jatinangor)

Dokumen ini hanya menjelaskan apa yang **benar-benar ada** di kode dan data per 6 Desember 2026:

- Mesin web: `src/lib/peringkat.ts`, `src/lib/dss/*` (bobot, filter, metode, ranking, spearman), `src/lib/repo/mapper.ts`, `src/lib/validasi.ts`.
- Katalog kriteria ("lego"): `src/config/kriteria.ts`.
- Model pembanding (Python, milik teman): `dss-model-kos-jatinangor/model_dss.py`.
- Data: `dss-model-kos-jatinangor/data_bersih/kos_bersih.csv` (354 baris) dan `data_bersih/README.md`.

Mesin web dan model Python sudah dibandingkan pada 18 rakitan kriteria memakai data asli. Hasilnya ada di bagian 9.

---

## 1. Alur perhitungan

```
semua kos
  └─ hanya kos yang punya id, tipe penghuni valid (putra/putri/campur), dan harga
      └─ F1: harga ≤ budget
          └─ F2: tipe penghuni sama dengan yang dicari
              └─ kandidat
                  ├─ kandidat yang datanya kosong di ≥ 1 kriteria terpasang → dikecualikan (dihitung jumlahnya)
                  └─ kandidat berdata lengkap
                      → bobot rank-sum (dari urutan kriteria)
                      → normalisasi min-max (atas kandidat berdata lengkap saja)
                      → SAW (peringkat utama) + TOPSIS (pembanding)
                      → urutan dan pemutus seri → peringkat 1..n
                      → korelasi Spearman SAW vs TOPSIS
```

- **F1 (budget):** kos lolos bila `harga ≤ budget` (`src/lib/dss/filter.ts`, `filter_kos` di Python).
- **F2 (tipe penghuni):** tipe harus sama persis. Ada opsi agar pencari putra/putri ikut melihat kos campur (`ikutkanCampur` di web, `allow_campur` di Python), tetapi nilai bawaannya `false` (`IKUTKAN_CAMPUR_DEFAULT = false`). Keputusan grup soal ini **belum final** (komentar di `src/config/kriteria.ts`).
- Python juga punya filter F3 "fasilitas wajib" (`fasilitas_wajib`), tetapi web tidak memakainya dan UI belum punya fitur ini.
- Masukan API `POST /api/rank`: `{budget, tipe, kriteria}`. Validasinya (`src/lib/validasi.ts`): budget angka positif, tipe salah satu dari putra/putri/campur, kriteria berisi 1–12 kode unik yang dikenal dan datanya tersedia.

## 2. Bobot rank-sum

Pengguna mengurutkan piece yang dipasang; urutan = prioritas. Bobot dihitung dari urutan itu (`src/lib/dss/bobot.ts`, `hitung_bobot_ranksum` di Python):

$$w_r = \frac{2\,(n - r + 1)}{n\,(n + 1)}$$

- `r` = posisi (1 = terpenting), `n` = **jumlah piece yang terpasang** (bukan angka tetap).
- Σw = 1. Untuk n = 1 bobotnya 1.
- Contoh n = 3: 3/6, 2/6, 1/6 = 0,5; 0,3333; 0,1667. Contoh n = 4: 0,4; 0,3; 0,2; 0,1. Untuk n = 12 (maksimum): 12/78 = 0,1538 sampai 1/78 = 0,0128.

## 3. Normalisasi min-max (cost vs benefit)

Dihitung per kriteria, **atas kandidat berdata lengkap** hasil filter (`normalisasiMinMax` di `src/lib/dss/metode.ts`, `normalisasi_minmax` di Python):

| Jenis | Rumus | Arti |
|---|---|---|
| cost (makin kecil makin baik: harga, jarak) | r = (max − x) / (max − min) | nilai terkecil → 1 |
| benefit (makin besar makin baik: luas, fasilitas) | r = (x − min) / (max − min) | nilai terbesar → 1 |
| max = min | r = 1 untuk semua | kriteria tidak membedakan kandidat |

Hasilnya selalu searah "1 = terbaik". Karena min dan max diambil dari kandidat, **skor bersifat relatif**: kos yang sama bisa mendapat skor berbeda bila budget atau tipe penghuni diubah.

## 4. SAW (peringkat utama)

$$\text{SAW}_i = \sum_j w_j \, r_{ij}$$

Peringkat yang ditampilkan di web adalah peringkat SAW.

## 5. TOPSIS (pembanding) dan korelasi Spearman

TOPSIS yang dipakai adalah **varian min-max**, bukan TOPSIS standar Hwang & Yoon yang memakai normalisasi vektor (komentar di `src/lib/dss/metode.ts`). Matriksnya sama dengan SAW, jadi perbedaan SAW dan TOPSIS murni berasal dari cara agregasinya:

1. v_ij = w_j · r_ij (r sudah searah "1 = terbaik", jadi semua kolom diperlakukan sebagai benefit).
2. Solusi ideal positif A⁺_j = max_i v_ij, solusi ideal negatif A⁻_j = min_i v_ij.
3. d⁺_i = √Σ_j (v_ij − A⁺_j)², d⁻_i = √Σ_j (v_ij − A⁻_j)².
4. C_i = d⁻_i / (d⁺_i + d⁻_i).

Kasus tepi: 0 kandidat → tidak ada hasil; 1 kandidat → C = 1; d⁺ + d⁻ = 0 (semua kandidat identik) → C = 1.

**Korelasi Spearman** (`src/lib/dss/spearman.ts`; `scipy.stats.spearmanr` di Python) mengukur seberapa sama urutan SAW dan urutan TOPSIS pada kandidat yang sama. Skor dibulatkan 9 desimal, diberi peringkat rata-rata (nilai seri mendapat rata-rata posisinya), lalu dihitung korelasi Pearson atas peringkat itu. Hasilnya `null` bila kandidat kurang dari 3 atau salah satu skor konstan. Spearman di sini adalah **cek konsistensi antar-metode**, bukan ukuran "benar/salahnya" rekomendasi. Nilai ditampilkan 4 desimal.

## 6. Aturan seri (peringkat unik 1..n)

Urutan peringkat SAW (`urutkanSaw` di `src/lib/dss/ranking.ts`; `sort_values` di `rank_kos`):

1. skor SAW turun,
2. skor TOPSIS turun,
3. harga naik (lebih murah menang),
4. id naik.

Skor SAW dan TOPSIS **dibandingkan setelah dibulatkan 9 desimal**, supaya galat floating point tidak memecah seri palsu (contoh nyata di bagian 8: 0,9999999999999999 dianggap sama dengan 1). Pembulatan 4 desimal hanya untuk tampilan. Web juga menghitung peringkat TOPSIS dengan urutan TOPSIS → SAW → harga → id.

Pemutus seri id (langkah 4) membandingkan id secara **numerik**, di web maupun di Python (`bandingId` di `src/lib/dss/ranking.ts`; kolom `_id_num` di `model_dss.py`). Di web: bila kedua id bilangan bulat aman, keduanya dibandingkan sebagai angka ("649566" sebelum "15839048"); selain itu dibandingkan sebagai teks, dan id numerik didahulukan dari id non-numerik. Semua id di `kos_bersih.csv` numerik, jadi hasil web dan Python sama. Langkah ini hanya berpengaruh bila dua kos seri penuh (SAW, TOPSIS, dan harga sama); lihat bagian 9.

## 7. Data kosong, arti nilai 0, dan sistem "lego"

### 7.1 Data kosong: dikecualikan dan dihitung, tidak diimputasi

- Kandidat yang nilainya kosong (null/NaN/bukan angka) di **salah satu kriteria yang dipasang** dikecualikan dari perhitungan. Nilainya tidak ditebak (tidak diimputasi).
- `jumlah_tanpa_data` menghitung kos yang dikecualikan (satu kos dihitung sekali). `tanpa_data_per_kriteria` menghitung per kriteria (satu kos bisa tercatat di beberapa kriteria).
- Kos hanya dikecualikan bila kriteria yang kosong itu **dipasang**. Contoh: 4 kos campur tanpa luas kamar tetap ikut dinilai bila piece "Luas kamar" tidak dipasang.
- Di web, nilai biner selain 0/1 juga dianggap kosong (`keBoolean` di `mapper.ts`). Di `kos_bersih.csv` semua kolom biner hanya berisi 0 atau 1, dan satu-satunya kolom kriteria yang punya data kosong adalah luas (`C4`/`luas_kamar_m2`, 4 kos).

### 7.2 Arti nilai 0 pada kolom fasilitas = "tidak tercantum"

Menurut `data_bersih/README.md`, nilai `0` berarti **tidak tercantum** di iklan (bisa tidak ada, bisa tidak diketahui), bukan "pasti tidak ada". Contoh dari data: 63 kos punya `k_mandi_dalam = 0` tetapi `shower = 1` (dihitung ulang dari `kos_bersih.csv`; README menyebut 65). Di SAW nilai 0 tetap dihitung 0 dan kos **tidak** dikecualikan, karena 0 dan "tidak tercantum" tidak bisa dibedakan. Pengecualian: `termasuk_listrik = 0` berarti "tidak termasuk".

### 7.3 Sistem "lego" (katalog piece)

- Satu-satunya sumber katalog: `src/config/kriteria.ts`. Ada 29 piece dalam 6 kategori: Biaya, Lokasi, Kamar, Keamanan, Fasilitas bersama, Aturan.
- **21 piece tersedia** (kolomnya ada di data dan nilainya tidak konstan): harga, listrik termasuk, bisa bayar per bulan; lebih dekat ke Unpad, lebih dekat ke ITB, dekat salah satu kampus (C2); luas kamar (C4), kamar mandi dalam, AC, air panas, jendela, shower, kloset duduk, TV; CCTV, penjaga; parkir motor, parkir mobil, Wi-Fi, ruang tamu, ruang jemur.
- **8 piece belum tersedia** karena kolomnya belum ada: deposit, jarak ke minimarket, jarak ke pasar, furnitur, akses 24 jam, dapur, jam malam, aturan tamu. Piece ini tidak tampil di UI dan ditolak API. Kategori Aturan tidak tampil karena belum punya piece yang tersedia.
- Pengguna memasang **1–12 piece** (`MAKS_KRITERIA = 12`). Di atas 8 piece (`BATAS_PERINGATAN_KRITERIA`) UI memberi peringatan bahwa bobot terbawah sudah sangat kecil.
- Rakitan awal: harga, AC, kamar mandi dalam, CCTV. Piece jarak dan luas sengaja tidak jadi default karena nilainya perkiraan.
- Sengaja **bukan** piece: C1 (sama persis dengan `harga`), C3 (proksi sintetis dari C2), C5–C8 (skor komposit yang isinya tidak sesuai label), dan `pembayaran_per_tahun`. Komentar di katalog menyebut alasannya "hampir semua kos menerimanya"; di data, 251 dari 354 kos (70,9 %) bernilai 1.

## 8. Contoh perhitungan dengan data asli

Filter: tipe **putra**, budget **Rp 500.000**. Hanya 3 kos yang lolos, dan ketiganya berharga Rp 500.000. Kriteria yang dipasang (urut prioritas): 1. Lebih dekat ke Unpad (`jarak_unpad_km`, cost), 2. Luas kamar (`C4`, benefit), 3. Harga (cost). Bobot n = 3: **0,5; 0,3333; 0,1667**.

| Kos (id) | Jarak ke Unpad (km) | Luas (m²) | Harga | Status koordinat |
|---|---|---|---|---|
| A: Kost Wisma Merpati Tipe B (48491628) | 0,98 | 12 | Rp 500.000 | geokode |
| B: Kost Pondok Zahara Adento Tipe A (63586920) | 1,08 | 9 | Rp 500.000 | perkiraan |
| C: Kost Pak Amung Hegarmanah (71389570) | 5,07 | 7,5 | Rp 500.000 | perkiraan |

**Normalisasi**

- Jarak (cost): min 0,98; max 5,07; rentang 4,09. A = (5,07 − 0,98)/4,09 = 1; B = (5,07 − 1,08)/4,09 = 3,99/4,09 = 0,9756; C = 0.
- Luas (benefit): min 7,5; max 12; rentang 4,5. A = 1; B = (9 − 7,5)/4,5 = 0,3333; C = 0.
- Harga: max = min = 500.000, jadi semua bernilai 1 (harga tidak membedakan ketiga kos).

**SAW**

- A = 0,5·1 + 0,3333·1 + 0,1667·1 = **1**. Di floating point hasilnya 0,9999999999999999; setelah dibulatkan 9 desimal untuk perbandingan menjadi 1.
- B = 0,5·0,9756 + 0,3333·0,3333 + 0,1667·1 = 0,4878 + 0,1111 + 0,1667 = **0,7656** (nilai eksak 2818/3681 = 0,765553…).
- C = 0 + 0 + 0,1667 = **0,1667**.

**TOPSIS**

- Matriks terbobot v: A = (0,5; 0,3333; 0,1667), B = (0,4878; 0,1111; 0,1667), C = (0; 0; 0,1667).
- A⁺ = (0,5; 0,3333; 0,1667), A⁻ = (0; 0; 0,1667).
- A: d⁺ = 0; d⁻ = √(0,5² + 0,3333²) = 0,6009 → C = **1**.
- B: d⁺ = √(0,0122² + 0,2222²) = 0,2226; d⁻ = √(0,4878² + 0,1111²) = 0,5003 → C = 0,5003 / (0,2226 + 0,5003) = **0,6921**.
- C: d⁺ = 0,6009; d⁻ = 0 → C = **0**.

**Hasil:** peringkat SAW A (1) → B (2) → C (3); peringkat TOPSIS sama; Spearman = **1** (n = 3). Tidak ada seri, jadi pemutus harga/id tidak dipakai.

**Verifikasi:** angka di atas dihitung dan dicocokkan dengan tiga mesin: `rank_kos` di `model_dss.py`, mesin web `urutkanKos` (`src/lib/peringkat.ts`, lewat mapper baris yang sama), dan mesin eksak independen `audit/out_v2/skrip/dss_exact.py` (Decimal 60 digit). Skor mentah web dan Python identik bit per bit untuk contoh ini.

Catatan: titik B dan C berstatus "perkiraan", jadi jarak ke Unpad keduanya bisa meleset (lihat bagian 10).

## 9. Kesesuaian mesin web dan model Python

Dicek pada 18 rakitan (putra/putri/campur, budget Rp 600.000–Rp 3.500.000, 3–6 piece, termasuk "Lebih dekat ke Unpad/ITB", C2, dan C4) dengan data `kos_bersih.csv`. Skrip: `dss-model-kos-jatinangor/audit/out_v3/skrip/jalankan_paritas.ps1`; hasil lengkap: `audit/out_v3/paritas/hasil_paritas.md`.

- Kandidat, jumlah data kosong (total dan per kriteria), bobot, skor SAW, TOPSIS, dan skor per kriteria: **sama di 18/18 rakitan** (selisih maksimum 2,2·10⁻¹⁶, toleransi 10⁻⁹). Spearman juga sama di 18/18.
- Urutan peringkat: **sama di 18/18**. Termasuk rakitan **campur ≤ Rp 1.000.000** (kriteria harga, AC, kamar mandi dalam, CCTV = rakitan awal), yang di posisi 91–94 berisi empat kos seri penuh (SAW 0,414285717…, TOPSIS 0,239543554…, harga Rp 833.333,33); keempatnya diputus dengan id numerik di kedua sisi (649566 lebih dulu), lihat bagian 6.
- Catatan: empat skrip audit lama di `dss-model-kos-jatinangor/audit/` (`golden_test.py`, `audit_data.py`, `bandingkan.py`, `sensitivitas.py`, dijalankan oleh `run_all.ps1`) dibuat untuk model lama (kriteria C3/C5–C8, berkas xlsx lama, dan fungsi `normalisasi_minmax` versi lama), sehingga kini gagal dijalankan (lihat `audit/out_v2/skrip_lama_v2.txt`). Skrip itu sudah usang dan tidak dipakai lagi; pengecekan kesesuaian memakai skrip `audit/out_v3` di atas.
- Pembulatan tampilan 4 desimal bisa berbeda tepat di batas setengah: satu kos (id 18641054, rakitan putri ≤ Rp 1.500.000: listrik, bayar per bulan, harga) memiliki SAW 0,46845; web menampilkan 0,4685 (pembulatan setengah ke atas), Python 0,4684 (`round` Python atas nilai biner 0,46844999…). Peringkat tidak terpengaruh.

## 10. Keterbatasan data

Sumber: `data_bersih/README.md`, dicek ulang terhadap `kos_bersih.csv`.

- **Sebagian data simulasi/perkiraan.** Data untuk tugas kuliah dan tidak semuanya terverifikasi. 354 kos (dari 357 di data teman; 360 di Supabase) setelah membuang kos di luar Jatinangor, kos tutup, dan rumah kontrakan.
- **Status koordinat** (`koordinat_status`): `terverifikasi` 8 kos (dicek manual lewat Mamikos/Google Maps), `geokode` 177 kos (hasil pencarian nama), `perkiraan` 169 kos (titik meragukan; bisa meleset 1–2 km). Alamat hanya terisi untuk 183 kos (177 geokode + 6 terverifikasi); sisanya kosong, bukan alamat karangan. Aturan penyimpanan koordinat/alamat hasil geokoder Google untuk proyek ini belum diverifikasi.
- **Jarak** (`jarak_unpad_km`, `jarak_itb_km`, `C2`): **perkiraan jarak rute** mobil lewat OSRM (data OpenStreetMap) dari titik lat/lng ke Unpad (Tugu Makalangan/Gerlam) dan ITB Jatinangor. Tidak dikalibrasi dengan Google; dari sampel kecil, OSRM ±15–45 % lebih panjang. Garis lurus tidak dipakai. `C2` = jarak ke kampus yang lebih dekat (38,7 % kos lebih dekat ke ITB). Jarak ditampilkan dibulatkan 0,1 km dan berlabel "perkiraan". Karena 169 titik berstatus perkiraan, ketiga piece jarak bisa tidak akurat untuk kos tersebut.
- **Luas kamar** (`C4` = `luas_kamar_m2`): dihitung ulang dari teks ukuran asli (mis. "3x4"); 63 baris di data teman berbeda (banyak yang diisi 12 m² padahal ukurannya lain). 4 kos (Azahra Tipe A, Bumi Sadang Tipe A, Pondok Tirta Tipe A dan B; semuanya campur) tidak punya ukuran yang masuk akal → kosong (`luas_status = tidak_tercantum`) dan dikecualikan bila piece luas dipasang.
- **Harga:** 55 kos berasal dari harga tahunan dibagi 12 (`basis_harga = tahun_dibagi_12`); tidak semua kos bisa dibayar bulanan.
- **Fasilitas biner:** 0 = tidak tercantum (bagian 7.2), sehingga kos yang iklannya kurang lengkap bisa dirugikan.
- **Skor relatif:** karena min-max dihitung atas kandidat, skor hanya bermakna dibandingkan kandidat lain dalam pencarian yang sama.
