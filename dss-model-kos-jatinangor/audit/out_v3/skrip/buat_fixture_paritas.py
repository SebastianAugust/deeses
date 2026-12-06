"""
Membuat tests/fixtures/paritas-python.json: hasil model_dss.py (Python) atas
data_bersih/kos_bersih.csv untuk beberapa rakitan yang SUDAH TERBUKTI identik
dengan mesin web (lihat audit/out_v3/hasil_paritas.md). Tes:
tests/paritas-python.test.ts.

Rakitan dengan seri penuh yang urutannya bergantung pada cara membandingkan id
(string di web, angka di Python) SENGAJA tidak dimasukkan (contoh P03).

Jalankan dari folder dss-model-kos-jatinangor:
  audit\\.venv\\Scripts\\python audit\\out_v3\\skrip\\buat_fixture_paritas.py
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import json, math
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                      # dss-model-kos-jatinangor
PROYEK = ROOT.parent                        # repo web
sys.path.insert(0, str(ROOT))
import model_dss as m  # noqa: E402

DF = pd.read_csv(ROOT / "data_bersih" / "kos_bersih.csv")

# kode piece web -> kolom (sumber.kolom di src/config/kriteria.ts)
KOLOM = {
    "harga": "harga", "jarak_unpad": "jarak_unpad_km", "jarak_itb": "jarak_itb_km", "jarak_kampus": "C2",
    "luas": "C4", "km_dalam": "k_mandi_dalam", "ac": "ac", "air_panas": "air_panas", "shower": "shower",
    "kloset_duduk": "kloset_duduk", "wifi": "wifi", "parkir_motor": "parkir_motor_sepeda", "ruang_jemur": "ruang_jemur",
}

KASUS = [
    ("P02", "putra <= 1,5 jt: jarak ITB (piece baru) di prioritas 1", "putra", 1_500_000, ["jarak_itb", "harga", "ac"]),
    ("P05", "campur <= 1,5 jt: luas (C4) + jarak terdekat (C2); 4 kos tanpa luas dikecualikan", "campur", 1_500_000,
     ["luas", "jarak_kampus", "harga", "km_dalam", "wifi"]),
    ("P06", "putra <= 800 rb: kriteria biner dengan banyak seri", "putra", 800_000, ["harga", "wifi", "parkir_motor"]),
    ("P07", "putri <= 900 rb: 6 piece, jarak Unpad di prioritas terakhir", "putri", 900_000,
     ["km_dalam", "air_panas", "shower", "kloset_duduk", "harga", "jarak_unpad"]),
    ("P12", "putra <= 1,2 jt: jarak Unpad + luas", "putra", 1_200_000,
     ["jarak_unpad", "luas", "harga", "kloset_duduk", "ruang_jemur"]),
    ("P14", "campur <= 1,2 jt: jarak Unpad, jarak ITB, dan jarak terdekat sekaligus", "campur", 1_200_000,
     ["jarak_unpad", "jarak_itb", "jarak_kampus"]),
    ("P17", "putra <= 600 rb: kandidat sedikit (5)", "putra", 600_000, ["harga", "jarak_unpad", "wifi"]),
]


def nilai_json(v):
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    return v


kolom_dipakai = sorted({KOLOM[k] for _, _, _, _, ks in KASUS for k in ks} - {"harga"})
masuk = np.zeros(len(DF), dtype=bool)
for _, _, tipe, budget, _ in KASUS:
    masuk |= ((DF["tipe_penghuni"] == tipe) & (DF["harga"] <= budget)).to_numpy()
sub = DF.loc[masuk, ["id", "tipe_penghuni", "harga", *kolom_dipakai]]
baris = [{k: nilai_json(v) for k, v in r.items()} for r in sub.to_dict("records")]

kasus_out = {}
for sid, ket, tipe, budget, kodes in KASUS:
    kol = [KOLOM[k] for k in kodes]
    out = m.rank_kos(DF, budget, tipe, kol, allow_campur=False)
    bobot = m.hitung_bobot_ranksum(kol)
    kand = m.filter_kos(DF, budget, tipe, allow_campur=False).dropna(subset=kol).reset_index(drop=True)
    norm = m.normalisasi_minmax(kand, kol)
    saw = m.hitung_saw(norm, bobot, kol)
    top = m.hitung_topsis_minmax(norm, bobot, kol)
    per_id = {str(int(i)): (float(saw[j]), float(top[j])) for j, i in enumerate(kand["id"])}
    urutan = [h["id"] for h in out["hasil"]]
    s9, t9 = np.round(saw, 9), np.round(top, 9)
    rho = None
    if len(kand) >= 3 and np.std(s9) > 0 and np.std(t9) > 0:
        r, _ = spearmanr(s9, t9)
        rho = None if np.isnan(r) else float(r)
    kasus_out[sid] = {
        "keterangan": ket,
        "masukan": {"budget": budget, "tipe": tipe, "kriteria": kodes},
        "expected": {
            "urutan_id": urutan,
            "skor_saw": [per_id[i][0] for i in urutan],
            "skor_topsis": [per_id[i][1] for i in urutan],
            "bobot": {k: out["bobot"][KOLOM[k]] for k in kodes},
            "jumlah_tanpa_data": out["jumlah_tanpa_data"],
            "tanpa_data_per_kriteria": {k: out["tanpa_data_per_kriteria"][KOLOM[k]] for k in kodes},
            "spearman": rho,
        },
    }

fixture = {
    "sumber": "dss-model-kos-jatinangor/audit/out_v3/skrip/buat_fixture_paritas.py: model_dss.py (setelah M1-M7) atas data_bersih/kos_bersih.csv",
    "toleransi": 1e-9,
    "catatan": "Hanya rakitan yang terbukti identik web vs Python. Skor = mentah (tanpa pembulatan). baris = subset kolom kos_bersih.csv yang lolos F1/F2 salah satu kasus.",
    "baris": baris,
    "kasus": kasus_out,
}
tujuan = PROYEK / "tests" / "fixtures" / "paritas-python.json"
tujuan.write_text(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print("tulis", tujuan, "|", len(baris), "baris,", len(kasus_out), "kasus,", tujuan.stat().st_size, "byte")
