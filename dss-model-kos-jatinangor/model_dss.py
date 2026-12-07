# ===========================================================================
# model_dss.py -- model referensi DSS CariKos (Python)
# Alur: filter (F1 budget, F2 tipe) -> buang data kosong -> bobot rank-sum
#       -> normalisasi min-max -> SAW (utama) + TOPSIS (pembanding)
#       -> urutkan dengan pemutus seri -> keluarkan hasil sebagai dict.
# Catatan: ini model referensi. Aplikasi web memakai versi TypeScript
# (src/lib/dss) dan hasilnya dicocokkan dengan file ini (tes paritas).
# ===========================================================================

from pathlib import Path   # untuk menyusun path file CSV secara aman lintas OS
import numpy as np         # operasi array/matriks (min, max, dot, sqrt, dsb.)
import pandas as pd        # tabel data kos (DataFrame)

# pemetaan cost benefit
# Kamus: nama kolom -> jenisnya.
#   "cost"    = makin KECIL makin baik (harga, jarak)
#   "benefit" = makin BESAR makin baik (luas, fasilitas)
# Hanya kolom di kamus ini yang boleh dipilih sebagai kriteria.
KATALOG_KRITERIA: dict[str, str] = {
    "harga": "cost",                    # harga sewa per bulan (Rp)
    "jarak_unpad_km": "cost",           # jarak rute ke Unpad (km)
    "jarak_itb_km": "cost",             # jarak rute ke ITB Jatinangor (km)
    "jarak_kampus_km": "cost",          # jarak ke kampus terdekat (min dari dua di atas)
    "luas_kamar_m2": "benefit",         # luas kamar (m2)
    "termasuk_listrik": "benefit",      # 1 bila listrik sudah termasuk harga
    "jendela": "benefit",               # 1 bila kamar punya jendela
    "k_mandi_dalam": "benefit",         # 1 bila kamar mandi di dalam kamar
    "kloset_duduk": "benefit",          # 1 bila kloset duduk
    "kloset_jongkok": "benefit",        # 1 bila kloset jongkok
    "shower": "benefit",                # 1 bila ada shower
    "air_panas": "benefit",             # 1 bila ada air panas
    "cctv": "benefit",                  # 1 bila ada CCTV
    "wifi": "benefit",                  # 1 bila ada Wi-Fi
    "penjaga": "benefit",               # 1 bila ada penjaga kos
    "ac": "benefit",                    # 1 bila ada AC
    "parkir_mobil": "benefit",          # 1 bila ada parkir mobil
    "parkir_motor_sepeda": "benefit",   # 1 bila ada parkir motor/sepeda
    "tv": "benefit",                    # 1 bila ada TV
    "ruang_tamu": "benefit",            # 1 bila ada ruang tamu
    "ruang_jemur": "benefit",           # 1 bila ada ruang jemur
    "pembayaran_per_bulan": "benefit",  # 1 bila bisa bayar bulanan
    "pembayaran_per_tahun": "benefit",  # 1 bila bisa bayar tahunan
}

# Daftar kolom fasilitas yang BOLEH dipakai sebagai syarat wajib (filter F3).
# Berguna untuk validasi: nama di luar daftar ini ditolak.
WHITELIST_FASILITAS: set[str] = {
    "termasuk_listrik", "jendela", "k_mandi_dalam", "kloset_duduk",
    "kloset_jongkok", "shower", "air_panas", "cctv", "wifi", "penjaga",
    "ac", "parkir_mobil", "parkir_motor_sepeda", "tv", "ruang_tamu",
    "ruang_jemur", "pembayaran_per_bulan", "pembayaran_per_tahun"
}

def filter_kos(
    df: pd.DataFrame,                          # seluruh data kos
    budget: float,                             # budget maksimum pengguna (Rp/bulan)
    tipe: str,                                 # "putra" / "putri" / "campur"
    fasilitas_wajib: list[str] | None = None,  # (opsional) fasilitas yang harus ada
    allow_campur: bool = False,                # True = kos campur ikut untuk putra/putri
) -> pd.DataFrame:
    # Tahap 1 DSS: menyaring kos yang memenuhi syarat mutlak pengguna.

    # Validasi masukan: budget harus ada dan positif.
    if budget is None or budget <= 0:
        raise ValueError("Budget harus lebih dari 0.")
    # Validasi masukan: tipe wajib berupa teks yang tidak kosong.
    if not tipe or not isinstance(tipe, str) or tipe.strip() == "":
        raise ValueError("Tipe penghuni wajib diisi (putra / putri / campur).")

    # Samakan penulisan tipe: buang spasi, huruf kecil, ganti sinonim.
    tipe_norm = (
        tipe.strip().lower()
        .replace("laki-laki", "putra")
        .replace("perempuan", "putri")
    )
    # Setelah dinormalisasi, tipe harus salah satu dari tiga nilai sah.
    if tipe_norm not in {"putra", "putri", "campur"}:
        raise ValueError(f"Tipe penghuni tidak valid: '{tipe}'.")

    # Filter F1: Budget
    # Simpan hanya kos berharga <= budget; .copy() agar df asli tidak ikut berubah.
    filtered = df[df["harga"] <= budget].copy()

    # Filter F2: Tipe penghuni
    # Rapikan kolom tipe (teks, tanpa spasi, huruf kecil) sebelum dibandingkan.
    kolom_tipe = filtered["tipe_penghuni"].astype(str).str.strip().str.lower()
    if allow_campur and tipe_norm in {"putra", "putri"}:
        # Mode "ikutkan campur": putra/putri juga menerima kos campur.
        filtered = filtered[kolom_tipe.isin([tipe_norm, "campur"])]
    else:
        # Mode biasa: tipe harus sama persis dengan pilihan pengguna.
        filtered = filtered[kolom_tipe == tipe_norm]

    # Filter F3: Fasilitas wajib (ini bisa dipake bisa engga, tp di ui blm ada fitur ini)
    # Hanya berjalan bila daftar fasilitas wajib diberikan (aplikasi web tidak memakainya).
    if fasilitas_wajib:
        for fitur in fasilitas_wajib:
            # Ubah nama jadi format nama kolom: huruf kecil, spasi -> garis bawah.
            fitur_col = fitur.strip().lower().replace(" ", "_")
            # Tolak nama yang tidak ada di whitelist.
            if fitur_col not in WHITELIST_FASILITAS:
                raise ValueError(f"Nama fasilitas tidak dikenal: '{fitur}'.")
            # Simpan hanya kos yang fasilitas itu bernilai 1 (tersedia).
            filtered = filtered[filtered[fitur_col] == 1]

    # Reset nomor baris jadi 0..n-1 supaya indeks rapi untuk tahap berikutnya.
    return filtered.reset_index(drop=True)

def hitung_bobot_ranksum(urutan_kriteria: list[str]) -> dict[str, float]:
    """Menghitung bobot otomatis sesuai jumlah kriteria (n) yang dipilih user."""
    # Harus ada minimal satu kriteria.
    if not urutan_kriteria:
        raise ValueError("Minimal 1 kriteria harus dipilih.")
    # Set membuang duplikat; bila panjangnya beda berarti ada kriteria ganda.
    if len(set(urutan_kriteria)) != len(urutan_kriteria):
        raise ValueError("Kriteria tidak boleh ada yang ganda/duplikat.")
    # Setiap kriteria harus terdaftar di katalog.
    for k in urutan_kriteria:
        if k not in KATALOG_KRITERIA:
            raise ValueError(f"Kriteria '{k}' tidak ada di katalog.")

    # n = jumlah kriteria terpasang.
    n = len(urutan_kriteria)
    # Rumus rank-sum: w_r = 2(n - r + 1) / (n(n + 1)), r = posisi (1 = terpenting).
    # idx mulai dari 0, jadi r = idx + 1. Jumlah semua bobot selalu 1.
    # Contoh n = 4: 0,4 ; 0,3 ; 0,2 ; 0,1.
    return {
        crit: (2 * (n - (idx + 1) + 1)) / (n * (n + 1))
        for idx, crit in enumerate(urutan_kriteria)
    }

def normalisasi_minmax(df: pd.DataFrame, urutan_kriteria: list[str]) -> pd.DataFrame:
    """Mengubah nilai setiap kriteria menjadi skala 0 sampai 1 (1 = paling bagus)."""
    # Tabel hasil: baris sama dengan df, kolom diisi satu per satu di bawah.
    norm_df = pd.DataFrame(index=df.index)
    for col in urutan_kriteria:
        # Ambil kolom sebagai angka desimal.
        vals = df[col].astype(float)
        # Nilai terkecil dan terbesar di antara kandidat yang lolos filter.
        min_val, max_val = vals.min(), vals.max()
        # Selisih max-min; dipakai sebagai pembagi.
        denom = max_val - min_val
        if denom == 0:
            # Semua kandidat bernilai sama: kriteria tidak membedakan -> skor 1 semua
            # (sekaligus menghindari pembagian dengan nol).
            norm_df[col] = 1.0
        elif KATALOG_KRITERIA[col] == "cost":
            # Cost: nilai terkecil dapat 1, terbesar dapat 0.
            norm_df[col] = (max_val - vals) / denom
        else:
            # Benefit: nilai terbesar dapat 1, terkecil dapat 0.
            norm_df[col] = (vals - min_val) / denom
    return norm_df

def hitung_saw(norm_df: pd.DataFrame, bobot: dict[str, float], urutan_kriteria: list[str]) -> np.ndarray:
    # Vektor bobot, urutannya sama dengan urutan kolom kriteria.
    w_vec = np.array([bobot[c] for c in urutan_kriteria], dtype=float)
    # SAW: V_i = jumlah (w_j * r_ij). Perkalian matriks nilai x vektor bobot
    # menghasilkan satu skor per kos.
    return np.dot(norm_df[urutan_kriteria].values, w_vec)

def hitung_topsis_minmax(norm_df: pd.DataFrame, bobot: dict[str, float], urutan_kriteria: list[str]) -> np.ndarray:
    # Tanpa kandidat: tidak ada skor.
    if len(norm_df) == 0:
        return np.array([])
    # Satu kandidat: tidak ada pembanding, skor 1 (sama dengan mesin web).
    if len(norm_df) == 1:
        return np.array([1.0])

    # Vektor bobot sesuai urutan kriteria.
    w_vec = np.array([bobot[c] for c in urutan_kriteria], dtype=float)
    # Matriks berbobot v_ij = w_j * r_ij (r_ij sudah hasil min-max, bukan normalisasi vektor;
    # karena itu disebut "TOPSIS varian min-max").
    V = norm_df[urutan_kriteria].values * w_vec

    # Solusi ideal positif (nilai terbaik tiap kriteria) dan negatif (terburuk).
    ideal_pos = V.max(axis=0)
    ideal_neg = V.min(axis=0)

    # Jarak Euclides tiap kos ke solusi ideal positif (D+) dan negatif (D-).
    d_pos = np.sqrt(((V - ideal_pos) ** 2).sum(axis=1))
    d_neg = np.sqrt(((V - ideal_neg) ** 2).sum(axis=1))
    # Penyebut koefisien kedekatan: D+ + D-.
    denom = d_pos + d_neg
    # C_i = D- / (D+ + D-). Bila penyebut 0 (semua kos identik), isi 1.
    return np.divide(d_neg, denom, out=np.ones_like(d_neg), where=denom != 0)

def rank_kos(
    df_kos: pd.DataFrame,                      # seluruh data kos
    budget: float,                             # budget maksimum (Rp/bulan)
    tipe: str,                                 # tipe penghuni
    urutan_kriteria: list[str],                # kriteria terpasang, urut prioritas
    fasilitas_wajib: list[str] | None = None,  # (opsional) filter F3
    allow_campur: bool = False,                # ikutkan kos campur atau tidak
) -> dict:
    # Fungsi utama: menjalankan seluruh alur DSS dan mengembalikan dict hasil.

    # Kolom minimal yang harus ada: identitas kos + kolom tiap kriteria.
    perlu = ["id", "nama", "harga", "tipe_penghuni", *urutan_kriteria]
    # Cari kolom yang diperlukan tetapi tidak ada di data.
    hilang = [c for c in perlu if c not in df_kos.columns]
    if hilang:
        raise ValueError(f"Kolom tidak ada di data: {hilang}")

    # Bobot rank-sum dari urutan kriteria (sekaligus memvalidasi kriteria).
    bobot = hitung_bobot_ranksum(urutan_kriteria)
    # Tahap 1: saring kos berdasarkan budget, tipe (dan fasilitas wajib bila ada).
    kandidat = filter_kos(
        df_kos,
        budget=budget,
        tipe=tipe,
        fasilitas_wajib=fasilitas_wajib,
        allow_campur=allow_campur,
    )

    # Buang kandidat yang datanya kosong di kriteria yang dipilih user
    # Jumlah kandidat sebelum data kosong dibuang.
    jumlah_awal = len(kandidat)
    # Hitung berapa kos yang kosong pada tiap kriteria (untuk dilaporkan ke pengguna).
    tanpa_data_per_kriteria = {c: int(kandidat[c].isna().sum()) for c in urutan_kriteria}
    # Buang kos yang kosong di salah satu kriteria terpasang (tanpa imputasi).
    kandidat = kandidat.dropna(subset=urutan_kriteria).reset_index(drop=True)
    # Total kos yang terbuang karena data kosong.
    jumlah_tanpa_data = jumlah_awal - len(kandidat)

    # Bila tidak ada kandidat tersisa, kembalikan hasil kosong beserta info datanya.
    if kandidat.empty:
        return {
            "total_kandidat": 0,
            "jumlah_tanpa_data": jumlah_tanpa_data,
            "tanpa_data_per_kriteria": tanpa_data_per_kriteria,
            "bobot": bobot,
            "hasil": [],
        }

    # Normalisasi min-max atas kandidat yang tersisa (skala 0-1, 1 = terbaik).
    norm_df = normalisasi_minmax(kandidat, urutan_kriteria)
    # Skor SAW (utama) dan TOPSIS (pembanding) mentah.
    saw_raw = hitung_saw(norm_df, bobot, urutan_kriteria)
    topsis_raw = hitung_topsis_minmax(norm_df, bobot, urutan_kriteria)
    # Bulatkan ke 9 desimal agar selisih galat floating point tidak mengacaukan urutan.
    saw = np.round(saw_raw, 9); topsis = np.round(topsis_raw, 9)

    # Urutkan ranking unik dari skor (dibulatkan 9 desimal untuk meredam galat floating point)
    # Salin tabel kandidat, lalu tambah kolom bantu untuk pengurutan.
    hasil_df = kandidat.copy()
    hasil_df["_saw"] = saw
    hasil_df["_topsis"] = topsis
    # id diubah jadi angka agar pemutus seri membandingkan secara numerik (bukan teks).
    hasil_df["_id_num"] = pd.to_numeric(hasil_df["id"])
    # Pemutus seri bertingkat: SAW turun -> TOPSIS turun -> harga naik -> id naik.
    hasil_df = hasil_df.sort_values(
        by=["_saw", "_topsis", "harga", "_id_num"],
        ascending=[False, False, True, True],
    )
    # Beri peringkat 1..n sesuai urutan hasil sort (selalu unik).
    hasil_df["rank"] = np.arange(1, len(hasil_df) + 1)

    # Susun keluaran per kos dalam bentuk list of dict (siap diubah ke JSON).
    output_list = []
    for idx, row in hasil_df.iterrows():
        output_list.append({
            "rank": int(row["rank"]),                        # peringkat SAW (1 = terbaik)
            "id": str(row["id"]),                            # id kos sebagai teks
            "nama": row["nama"],                             # nama kos
            "tipe_penghuni": row["tipe_penghuni"],           # putra / putri / campur
            "harga": float(row["harga"]),                    # harga per bulan (Rp)
            "skor_saw": round(float(row["_saw"]), 4),        # skor SAW, 4 desimal untuk tampilan
            "skor_topsis": round(float(row["_topsis"]), 4),  # skor TOPSIS pembanding
            # Skor ternormalisasi (0-1) tiap kriteria; idx adalah label baris norm_df.
            "skor_kriteria": {c: round(float(norm_df.loc[idx, c]), 4) for c in urutan_kriteria},
        })

    # Kembalikan ringkasan + daftar hasil berperingkat.
    return {
        "total_kandidat": len(output_list),                  # jumlah kos yang diperingkat
        "jumlah_tanpa_data": jumlah_tanpa_data,              # kos dibuang karena data kosong
        "tanpa_data_per_kriteria": tanpa_data_per_kriteria,  # rincian kosong per kriteria
        "bobot": bobot,                                      # bobot rank-sum tiap kriteria
        "hasil": output_list,                                # daftar kos berperingkat
    }

# Contoh pengujian langsung
# Blok ini hanya jalan bila file dijalankan langsung (python model_dss.py),
# bukan saat di-import dari modul lain.
if __name__ == "__main__":
    # Path ke CSV data bersih, relatif terhadap lokasi file ini.
    csv_path = Path(__file__).resolve().parent / "data_bersih" / "kos_bersih.csv"
    # Baca data kos ke DataFrame.
    df = pd.read_csv(csv_path)

    # Contoh: putri, budget Rp1.200.000, lima kriteria urut prioritas.
    hasil_uji = rank_kos(
        df,
        budget=1200000,
        tipe="putri",
        urutan_kriteria=["harga", "jarak_unpad_km", "k_mandi_dalam", "wifi", "cctv"],
        allow_campur=False,
    )
    # Tampilkan jumlah kandidat dan 5 peringkat teratas.
    print(f"Total kandidat: {hasil_uji['total_kandidat']}")
    for item in hasil_uji["hasil"][:5]:
        print(f"#{item['rank']} | {item['nama']} | Rp {item['harga']:,.0f} | SAW: {item['skor_saw']} | TOPSIS: {item['skor_topsis']}")
