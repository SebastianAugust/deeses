# Laporan malam — 6 Desember 2026

**Ringkasan.** Perubahan M1–M7 di `model_dss.py` **diterapkan dan dipertahankan**. Golden dinamis sudah dibuat ulang dengan `kos_bersih.csv`; 18/18 skenario cocok dengan model. Paritas Python vs web pada 18 rakitan: **skor identik di 18/18** (selisih maks. 2,2·10⁻¹⁶) dan **urutan identik di 17/18**. Satu rakitan berbeda hanya karena pemutus seri id: web membandingkan id sebagai teks, Python sebagai angka. Model asli (`.bak`) berbeda di rakitan yang sama, jadi penyebabnya **bukan** M1–M7. `src/` tidak diubah. Build lulus, tes 232/232 lulus (8 tes baru). Tidak ada commit, push, deploy, penulisan database, atau penghapusan file.

---

## 1. Baseline (sebelum perubahan apa pun)

| Langkah | Hasil |
|---|---|
| `npm run build` | **Lulus** (Next.js 16.4.6, Turbopack; 12 halaman/route) |
| `npm test` (vitest) | **Lulus**: 12 file, 224 tes |
| `python model_dss.py` (venv audit) | **Jalan** (exit 0), masih membaca `kos_scored.csv` lama: 74 kandidat, Spearman `{'rho': 0.9241, 'p_value': 0.0}`, #1 Kost Pondok Darul Ulum II (SAW 0,8852) |
| Cadangan | `dss-model-kos-jatinangor/model_dss.py.bak` (hash SHA-256 sama dengan aslinya; 221 baris) |

## 2. Perubahan model (`dss-model-kos-jatinangor/model_dss.py`) — semua DIPERTAHANKAN

| # | Perubahan | Status / catatan |
|---|---|---|
| M1 | `saw = np.round(saw_raw, 9); topsis = np.round(topsis_raw, 9)`; dipakai untuk cek Spearman, kolom urut, dan keluaran (tampilan tetap 4 desimal) | Diterapkan. Efek: di 144 skenario acak `uji_model_v2.py`, urutan model vs mesin eksak kini **0 beda** (audit v2 mencatat 16) |
| M2 | `_id_num = pd.to_numeric(id)` sebagai pemutus seri terakhir | Diterapkan. Perilakunya sama dengan sebelumnya karena pandas sudah membaca `id` sebagai int64. Berbeda dengan web (lihat §4) |
| M3 | Hapus hanya alias `"C1"` | Diterapkan; `C2` dan `C4` tetap ada |
| M4 | `np.divide(d_neg, denom, out=np.ones_like(d_neg), where=denom != 0)` | Diterapkan (hasil sama, tanpa peringatan pembagian nol) |
| M5 | Validasi kolom `id, nama, harga, tipe_penghuni, *kriteria` → `ValueError("Kolom tidak ada di data: [...]")` | Diterapkan dan diuji (mis. tanpa `jarak_itb_km` → `ValueError`) |
| M6 | `tanpa_data_per_kriteria` dihitung sebelum `dropna`, ada di kedua `return` | Diterapkan. Bentuk sama dengan web (`Record<kode, number>`); kuncinya nama kolom model (mis. `C4`), di web kode piece (mis. `luas`). Nilainya cocok di 18/18 rakitan |
| M7 | Spearman hanya `{"rho": …}`; `bobot` tanpa pembulatan | Diterapkan seperti instruksi. **Keputusan:** web mengirim `spearman` sebagai angka biasa, bukan objek. Wadah `{"rho"}` dipertahankan karena keluaran Python bukan kontrak API, dan skrip audit (`golden_dinamis_v2.py`, `uji_model_v2.py`) membaca `["rho"]`. Nilai dan aturan `null`-nya sama dengan web. `bobot` tanpa pembulatan sama dengan `kriteria_dipakai` di web |
| `__main__` | Jalur CSV → `Path(__file__).resolve().parent / "data_bersih" / "kos_bersih.csv"` | "`../data_bersih` relatif ke file" ditafsirkan sebagai folder `data_bersih` di samping `model_dss.py`, satu-satunya lokasi yang ada |

Tidak ada perubahan lain. Diff: 22 baris ditambah, 13 dihapus. Variabel `p_val` dari `spearmanr` masih di-unpack tetapi tidak dipakai (tidak berbahaya). Keluaran `__main__` sekarang dengan data bersih: 74 kandidat, Spearman `{'rho': 0.8973}`, #1 Kost Pondok Darul Ulum II (SAW 0,8828, TOPSIS 0,8122).

## 3. Audit (Fase 2)

### 3.1 `audit\run_all.ps1` (dijalankan apa adanya)

| Langkah | Hasil | Penyebab |
|---|---|---|
| `model_dss.py` | OK | — |
| `golden_test.py` | GAGAL (`normalisasi_minmax() missing 1 required positional argument`) | API model sudah berubah sebelum malam ini |
| `audit_data.py` | GAGAL (`dataset_kos_mamikos.xlsx` tidak ada) | xlsx sudah dihapus dari repo |
| `bandingkan.py` | GAGAL (`Kriteria 'C1' tidak ada di katalog`) | Memakai kriteria komposit C1–C8 |
| `sensitivitas.py` | GAGAL (`AssertionError`) | Model 8 kriteria lama |

**Ketiga kegagalan terakhir dan `golden_test.py` juga terjadi dengan `model_dss.py.bak`** (diuji di salinan scratchpad; `bandingkan.py` di sana gagal di `C3`). Jadi semuanya sudah ada sebelum malam ini dan tercatat di `AUDIT_V2.md` ("Skrip audit lama rusak"). Skrip v1 ini **tidak** diarahkan ke `kos_bersih.csv` karena butuh kolom C3/C5–C8 dan xlsx yang tidak ada di data bersih; mengarahkannya tidak akan memperbaikinya. `golden_test.py` menulis ulang `audit/golden_test.json`, tetapi isinya identik (tidak ada di `git diff`).

### 3.2 Skrip v2 diarahkan ke `data_bersih\kos_bersih.csv` (hanya di folder audit)

- `out_v2/skrip/golden_dinamis_v2.py`: jalur data diubah; piece `luas` dipetakan ke `C4` (sesuai `sumber` di `src/config/kriteria.ts`; nilainya identik dengan `luas_kamar_m2`); ditambah 7 skenario. **`out_v2/golden_dinamis.json` dibuat ulang** (584 KB → 990 KB).
- `out_v2/skrip/uji_model_v2.py`: jalur data.
- `out_v2/skrip/sensitivitas_v2.py`: jalur data, `dropna` atas kriteria terpasang (sebelumnya tidak perlu; kini ada 4 luas kosong), teks "357 kos" menjadi `len(DF)`.
- Tidak diubah: `audit_data_v2.py`, `cek_jarak_luas_v2.py`, `cek_koord_ganda.py`. Ketiganya audit asal-usul `kos_scored.csv` vs dataset v1/xlsx lama (menerima path sebagai argumen), bukan masukan model.

**Golden dinamis vs model (setelah M1–M7):**

| Skenario | Lolos filter | Dinilai | Tanpa data | Urutan id sama | Maks Δ 4 desimal | Spearman cocok |
|---|---|---|---|---|---|---|
| n01_harga | 61 | 61 | 0 | ya | 0 | ya |
| n02_jarak_luas | 41 | 41 | 0 | ya | 0 | ya |
| n02_seri_banyak (pemutus id menentukan) | 141 | 141 | 0 | ya | 0 | ya |
| n03_satu / dua / nol kandidat | 1 / 2 / 0 | 1 / 2 / 0 | 0 | ya | 0 | ya (null) |
| n04_default_app (lama) | 74 | 74 | 0 | ya | 0 | ya |
| n04_nilai_kosong (disuntikkan) | 98 | 93 | 5 | ya | 0 | ya |
| n08_campur_ikut | 239 | 235 | 4 | ya | 0 | ya |
| n12_penuh | 57 | 57 | 0 | ya | 0 | ya |
| **n01_jarak_unpad** (baru) | 98 | 98 | 0 | ya | 0 | ya |
| **n01_jarak_itb** (baru) | 98 | 98 | 0 | ya | 0 | ya |
| **n01_jarak_kampus_c2** (baru) | 121 | 121 | 0 | ya | 0 | ya |
| **n01_luas_c4** (baru) | 121 | 117 | 4 | ya | 0 | ya |
| **n03_unpad_itb_terpisah** (baru) | 41 | 41 | 0 | ya | 0 | ya |
| **n04_c2_c4_campur** (baru) | 141 | 137 | 4 | ya | 0 | ya |
| **n04_default_app_sekarang** (baru) | 74 | 74 | 0 | ya | 0 | ya |
| n03_kolom_konstan | 5 | 5 | 0 | ya | 0 | ya |

**`uji_model_v2.py` (144 skenario acak, data bersih):** jumlah kandidat sama 144/144; maks |Δ SAW|, |Δ TOPSIS| vs Decimal-60 = 2,2·10⁻¹⁶; **urutan beda 0**; rank unik 144/144; JSON valid 144/144. Ada 125 skenario dengan seri penuh; di **26** di antaranya urutan berubah bila id dibanding sebagai teks (cara web). Alias `harga`+`C1` kini ditolak.

**`sensitivitas_v2.py`:** SET4 (24 urutan) dan SET8 (40.320 urutan) jalan; ρ minimum 0,650–0,930, median 0,944–0,975. Rinciannya ada di `out_v2/sensitivitas_v2.txt`.

## 4. Paritas Python vs web (Fase 3)

Cara: baris `kos_bersih.csv` dikirim sebagai baris "mirip Supabase" ke mesin web yang **asli** (`petakanBaris` → `validasiRankRequest` → `urutkanKos` → `keRankResponse`), dijalankan lewat vitest dengan config di luar `tests/`. Hasilnya dibandingkan dengan `rank_kos` dan fungsi internal model. Ulangi dengan: `powershell -ExecutionPolicy Bypass -File dss-model-kos-jatinangor\audit\out_v3\skrip\jalankan_paritas.ps1`. `ikutkanCampur` mengikuti bawaan web (`false`).

| # | Tipe | Budget | Kriteria (urut prioritas) | Kandidat | Tanpa data | Skor ≤1e-9 | Urutan sama | Spearman sama |
|---|---|---|---|---|---|---|---|---|
| P01 | putri | Rp 1,2 jt | harga, jarak_unpad, km_dalam, wifi, cctv | 74 | 0 | ya | ya | ya |
| P02 | putra | Rp 1,5 jt | jarak_itb, harga, ac | 41 | 0 | ya | ya | ya |
| P03 | campur | Rp 1 jt | harga, ac, km_dalam, cctv (rakitan awal) | 103 | 0 | ya | **TIDAK (4 posisi)** | ya |
| P04 | putri | Rp 2 jt | jarak_unpad, jarak_itb, luas, harga | 124 | 0 | ya | ya | ya |
| P05 | campur | Rp 1,5 jt | luas, jarak_kampus, harga, km_dalam, wifi | 137 | 4 | ya | ya | ya |
| P06 | putra | Rp 800 rb | harga, wifi, parkir_motor | 15 | 0 | ya | ya | ya |
| P07 | putri | Rp 900 rb | km_dalam, air_panas, shower, kloset_duduk, harga, jarak_unpad | 44 | 0 | ya | ya | ya |
| P08 | campur | Rp 3,5 jt | jarak_itb, ruang_tamu, ruang_jemur, penjaga | 158 | 0 | ya | ya | ya |
| P09 | putra | Rp 2,5 jt | ac, tv, jendela, jarak_kampus, harga, listrik | 64 | 0 | ya | ya | ya |
| P10 | putri | Rp 1,5 jt | listrik, bayar_bulanan, harga | 98 | 0 | ya | ya | ya |
| P11 | campur | Rp 700 rb | parkir_mobil, parkir_motor, cctv, penjaga | 44 | 0 | ya | ya | ya |
| P12 | putra | Rp 1,2 jt | jarak_unpad, luas, harga, kloset_duduk, ruang_jemur | 35 | 0 | ya | ya | ya |
| P13 | putri | Rp 1 jt | wifi, cctv, harga | 61 | 0 | ya | ya | ya |
| P14 | campur | Rp 1,2 jt | jarak_unpad, jarak_itb, jarak_kampus | 121 | 0 | ya | ya | ya |
| P15 | putri | Rp 2,6 jt | harga, jarak_itb, luas, ac, km_dalam, wifi | 132 | 0 | ya | ya | ya |
| P16 | campur | Rp 2 jt | luas, ac, harga | 148 | 4 | ya | ya | ya |
| P17 | putra | Rp 600 rb | harga, jarak_unpad, wifi | 5 | 0 | ya | ya | ya |
| P18 | putri | Rp 3 jt | air_panas, jendela, tv, jarak_unpad | 132 | 0 | ya | ya | ya |

"Skor ≤1e-9" mencakup himpunan kandidat, `jumlah_tanpa_data`, `tanpa_data_per_kriteria`, bobot (selisih 0), SAW, TOPSIS, dan skor per kriteria. Selisih maksimum 2,2·10⁻¹⁶. Ke-18 permintaan lolos validasi API.

**Selisih 1 — P03, urutan (penyebab: pemutus seri id).** Empat kos seri penuh: SAW 0,4142857172244898, TOPSIS 0,23954355418900863, harga Rp 833.333,33 (nilai sama persis di kedua sisi).

| Posisi | Web (id teks) | Python (id angka) |
|---|---|---|
| 91 | 15839048 | **649566** |
| 92 | 17136764 | 15839048 |
| 93 | 59761333 | 17136764 |
| 94 | 649566 | 59761333 |

Sumber web: `src/lib/dss/ranking.ts:23-25` (`bandingId` membandingkan string; temuan N06 di `AUDIT_V2.md`). Bila urutan web disimulasikan dengan id angka, **ke-18 rakitan identik**. Model asli `.bak` juga berbeda di P03 saja, jadi ini **bukan** akibat M1–M7, dan `model_dss.py` **tidak dikembalikan**.

**Selisih 2 — tampilan 4 desimal (tidak memengaruhi peringkat).** P10, id 18641054: SAW mentah 0,46845 (biner 0,46844999999999997…). Web menampilkan **0,4685** (`Math.round` setengah ke atas, sama dengan golden Decimal), Python **0,4684** (`round`). Skor mentah kedua sisi identik.

**Tes baru (mengunci perilaku yang terbukti sama):** `tests/paritas-python.test.ts` dengan fixture `tests/fixtures/paritas-python.json` (76 KB; 226 baris subset kolom; 7 rakitan: P02, P05, P06, P07, P12, P14, P17, mencakup jarak Unpad, jarak ITB, C2, C4, dan data kosong). Tes ini memeriksa urutan id, rank, SAW/TOPSIS ≤1e-9, bobot, tanpa-data, dan Spearman. P03 sengaja tidak dimasukkan. Fixture dibuat oleh `audit/out_v3/skrip/buat_fixture_paritas.py`. Tes tetap lulus bila web nanti beralih ke id angka.

## 5. Build dan tes akhir

| Perintah | Hasil |
|---|---|
| `npm run build` | **Lulus** (exit 0). Run pertama setelah perubahan sempat gagal karena `tsconfig` (`**/*.ts`) ikut memeriksa harness `audit/out_v3/skrip/web.paritas.test.ts` yang memakai global `test`/`expect`; diperbaiki dengan `import { expect, test } from "vitest"` |
| `npx tsc --noEmit` | Lulus |
| `npm test` | **Lulus**: 13 file, **232 tes** (224 lama + 8 baru) |
| `npx eslint` pada 2 file `.ts` baru | Bersih (satu `as any` di harness sudah dihapus) |

## 6. File diubah / dibuat

**Diubah**
- `dss-model-kos-jatinangor/model_dss.py` (M1–M7 + jalur CSV)
- `dss-model-kos-jatinangor/audit/out_v2/skrip/golden_dinamis_v2.py`, `uji_model_v2.py`, `sensitivitas_v2.py`
- Keluaran yang dibuat ulang di `audit/out_v2/`: `golden_dinamis.json`, `golden_vs_model_v2.txt`, `uji_model_v2.txt`, `kesiapan_kriteria_v2.txt`, `korelasi_v2.txt`, `sensitivitas_v2.txt`, `sensitivitas_v2.json`

**Dibuat**
- `docs/METODE_DAN_DATA.md`
- `LAPORAN_MALAM.md` (file ini)
- `tests/paritas-python.test.ts`, `tests/fixtures/paritas-python.json`
- `dss-model-kos-jatinangor/audit/out_v3/`: `.gitignore`, `skrip/{jalankan_paritas.ps1, paritas_siapkan_dan_banding.py, web.paritas.test.ts, vitest.paritas.mjs, buat_fixture_paritas.py}`, `paritas/{hasil_paritas.md, hasil_paritas.json, skenario.json}`
- Sisa yang tidak dihapus (aturan "jangan hapus file"), aman dihapus manual:
  - `dss-model-kos-jatinangor/model_dss.py.bak` (cadangan, jangan di-commit)
  - `dss-model-kos-jatinangor/__pycache__/` (dibuat satu perintah `python -c` sebelum `PYTHONDONTWRITEBYTECODE` dipasang; belum di-ignore)
  - `audit/out_v3/paritas/{rows,py_out,web_out}.json` (±1 MB) dan `audit/out_v3/skrip/node_modules/.vite/` (cache vitest run pertama): sudah di-ignore oleh `audit/out_v3/.gitignore`; run berikutnya memakai cache di folder temp
- `src/` **tidak diubah**. `.next/` ditulis ulang oleh build.

## 7. Masalah terbuka

1. **Pemutus seri id berbeda (web teks vs Python angka)** — `src/lib/dss/ranking.ts:23-25`. Ini memengaruhi rakitan awal (campur ≤ Rp 1 jt) di posisi 91–94. Butuh keputusan tim dan perubahan di `src/` (tidak saya lakukan).
2. **Bentuk `spearman` berbeda:** Python mengembalikan `{"rho": x}`, web mengembalikan `x`. Ini disengaja (lihat M7); ubah bila Python mau dijadikan kontrak.
3. **Pembulatan tampilan Python** (`round`) bisa berbeda 0,0001 dari web/golden di nilai tepat setengah.
4. **Skrip audit v1** (`golden_test.py`, `audit_data.py`, `bandingkan.py`, `sensitivitas.py`) masih rusak sejak sebelum malam ini; `run_all.ps1` belum menjalankan skrip v2.
5. **Piece jarak bisa dihitung ganda:** web menerima `jarak_unpad` + `jarak_itb` + `jarak_kampus` sekaligus (P14 valid), padahal C2 = min(keduanya). Model juga masih menerima `C4` + `luas_kamar_m2` (data sama). Ini soal desain.
6. **Data vs dokumentasi:**
   - README menyebut 65 kos `k_mandi_dalam=0` & `shower=1`; data berisi 63.
   - Alamat "untuk terverifikasi dan geokode (183)": hasilnya 177 geokode + 6 dari 8 terverifikasi.
   - Komentar katalog menyebut `pembayaran_per_tahun` "hampir semua kos"; data menunjukkan 70,9 %.
7. **Label usang di keluaran audit:**
   - `sensitivitas_v2.txt` masih menyebut "SET4 (default app: harga, jarak_kampus, luas, cctv)", padahal default sekarang harga, AC, km dalam, CCTV.
   - Teks `uji_model_v2.txt` masih menyebut "kos_scored.csv".
   - Kedua label ini sengaja tidak diubah agar perubahan tetap minimal.

## 8. Langkah pertama untuk pagi hari

1. **Putuskan pemutus seri id.** Saran: angka, sama dengan Python dan golden. Ubah `bandingId` di `src/lib/dss/ranking.ts` agar membandingkan id sebagai angka; id adalah int8 berisi digit saja, jadi bandingkan panjang dulu lalu string, atau pakai `BigInt`, agar aman di atas 2⁵³. Setelah itu jalankan `jalankan_paritas.ps1` (harapan: urutan sama 18/18), tambahkan P03 ke fixture paritas, lalu `npm test`.
2. Tinjau `git diff dss-model-kos-jatinangor/model_dss.py`, lalu commit sendiri bersama tes dan dokumen baru. Hapus `model_dss.py.bak` dan `dss-model-kos-jatinangor/__pycache__/` sebelum commit.
3. Baca `docs/METODE_DAN_DATA.md` sebelum dipakai di laporan. Contoh perhitungannya (3 kos putra ≤ Rp 500.000) sudah diverifikasi dengan model Python, mesin web, dan mesin eksak.

## 9. Perbaikan pemutus seri id

Dikerjakan setelah laporan di atas, atas permintaan langsung.

- **`src/lib/dss/ranking.ts`**: hanya `bandingId` yang diubah, ditambah dua fungsi bantu kecil (`idSebagaiAngka`, `bandingTeks`). Urutan pemutus seri lain tidak berubah: SAW turun, TOPSIS turun, harga naik, lalu id naik.
  - Bila kedua id bilangan bulat valid (`/^-?\d+$/` dan `Number.isSafeInteger(Number(id))`), id dibandingkan sebagai angka. Bila nilainya sama (mis. `"007"` vs `"7"`), dibandingkan sebagai teks agar tetap deterministik.
  - Bila keduanya bukan angka, dibandingkan sebagai teks per code unit, seperti sebelumnya.
  - **Keputusan konservatif:** pada pasangan campuran (satu angka, satu bukan), id angka didahulukan. Kalau pasangan ini juga jatuh ke perbandingan teks, urutannya tidak transitif, sehingga hasil sort bisa bergantung pada urutan masuk. Contoh siklus: `"9" < "10"` (angka), `"10" < "1a"` (teks), `"1a" < "9"` (teks).
  - Id angka di atas 2⁵³ diperlakukan sebagai bukan angka, sesuai syarat `isSafeInteger`. Id di data sekarang paling banyak 8 digit, jadi aturan ini tidak terpakai.
- **`tests/pemutus-seri-id.test.ts`** (baru, 5 tes):
  - `"649566"` diurutkan sebelum `"10553463"`, baik untuk SAW maupun TOPSIS dan dari kedua urutan masuk.
  - Empat kos seri penuh dari P03 terurut sama seperti model Python.
  - Harga tetap didahulukan dibanding id.
  - Id non-angka tidak error dan urutannya stabil.
  - `"007"`/`"7"` tetap deterministik.
- **Paritas** (`audit/out_v3/skrip/jalankan_paritas.ps1`): 18 skenario, skor ≤ 1e-9 di 18/18, **urutan sama 18/18** (sebelumnya 17/18; P03 kini 0 posisi beda), Spearman sama 18/18, validasi ok 18/18. Beda tampilan 4 desimal di P10 (0,46845) tetap ada karena itu soal pembulatan tampilan, bukan urutan.
- **Build dan tes:** `npm run build` exit 0. `npm test`: 237/237 lulus di 14 file. ESLint bersih untuk kedua file.
- **Belum dikerjakan** (di luar permintaan): P03 belum ditambahkan ke `tests/fixtures/paritas-python.json`. Sekarang P03 sudah identik, jadi bisa ditambahkan dengan memasukkannya ke `KASUS` di `buat_fixture_paritas.py` lalu menjalankan skrip itu ulang. `bandingkanId` di `src/lib/cari-kos.ts` (pencarian nama, bukan ranking) juga tidak disentuh.
