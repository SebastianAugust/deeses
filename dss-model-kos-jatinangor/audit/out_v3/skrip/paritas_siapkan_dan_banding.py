"""
Harness paritas model_dss.py (Python) vs mesin web (src/lib/peringkat.ts).
Mode:
  python siapkan_dan_banding.py siapkan   -> rows.json, skenario.json, py_out.json
  python siapkan_dan_banding.py banding   -> baca web_out.json, tulis hasil_paritas.json + .md
Argumen ke-2: folder model (dss-model-kos-jatinangor). Argumen ke-3 (opsional): folder kerja/keluaran, default audit/out_v3/paritas.
Sisi web: lihat jalankan_paritas.ps1 (vitest dengan config di folder ini; src/ tidak diubah).
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import json, math
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import spearmanr

MODE = sys.argv[1]
ROOT = Path(sys.argv[2]).resolve()
HERE = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else Path(__file__).resolve().parents[1] / "paritas"
HERE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import model_dss as m  # noqa: E402

DF = pd.read_csv(ROOT / "data_bersih" / "kos_bersih.csv")

# kode piece web -> kolom (sumber.kolom di src/config/kriteria.ts)
KOLOM = {
    "harga": "harga", "listrik": "termasuk_listrik", "bayar_bulanan": "pembayaran_per_bulan",
    "jarak_unpad": "jarak_unpad_km", "jarak_itb": "jarak_itb_km", "jarak_kampus": "C2", "luas": "C4",
    "km_dalam": "k_mandi_dalam", "ac": "ac", "air_panas": "air_panas", "jendela": "jendela",
    "shower": "shower", "kloset_duduk": "kloset_duduk", "tv": "tv", "cctv": "cctv", "penjaga": "penjaga",
    "parkir_motor": "parkir_motor_sepeda", "parkir_mobil": "parkir_mobil", "wifi": "wifi",
    "ruang_tamu": "ruang_tamu", "ruang_jemur": "ruang_jemur",
}

SKENARIO = [
    ("P01", "putri", 1_200_000, ["harga", "jarak_unpad", "km_dalam", "wifi", "cctv"]),
    ("P02", "putra", 1_500_000, ["jarak_itb", "harga", "ac"]),
    ("P03", "campur", 1_000_000, ["harga", "ac", "km_dalam", "cctv"]),
    ("P04", "putri", 2_000_000, ["jarak_unpad", "jarak_itb", "luas", "harga"]),
    ("P05", "campur", 1_500_000, ["luas", "jarak_kampus", "harga", "km_dalam", "wifi"]),
    ("P06", "putra", 800_000, ["harga", "wifi", "parkir_motor"]),
    ("P07", "putri", 900_000, ["km_dalam", "air_panas", "shower", "kloset_duduk", "harga", "jarak_unpad"]),
    ("P08", "campur", 3_500_000, ["jarak_itb", "ruang_tamu", "ruang_jemur", "penjaga"]),
    ("P09", "putra", 2_500_000, ["ac", "tv", "jendela", "jarak_kampus", "harga", "listrik"]),
    ("P10", "putri", 1_500_000, ["listrik", "bayar_bulanan", "harga"]),
    ("P11", "campur", 700_000, ["parkir_mobil", "parkir_motor", "cctv", "penjaga"]),
    ("P12", "putra", 1_200_000, ["jarak_unpad", "luas", "harga", "kloset_duduk", "ruang_jemur"]),
    ("P13", "putri", 1_000_000, ["wifi", "cctv", "harga"]),
    ("P14", "campur", 1_200_000, ["jarak_unpad", "jarak_itb", "jarak_kampus"]),
    ("P15", "putri", 2_600_000, ["harga", "jarak_itb", "luas", "ac", "km_dalam", "wifi"]),
    ("P16", "campur", 2_000_000, ["luas", "ac", "harga"]),
    ("P17", "putra", 600_000, ["harga", "jarak_unpad", "wifi"]),
    ("P18", "putri", 3_000_000, ["air_panas", "jendela", "tv", "jarak_unpad"]),
]


def baris_json():
    out = []
    for r in DF.to_dict("records"):
        d = {}
        for k, v in r.items():
            if isinstance(v, float) and math.isnan(v):
                d[k] = None
            elif isinstance(v, (np.integer,)):
                d[k] = int(v)
            elif isinstance(v, (np.floating,)):
                d[k] = float(v)
            else:
                d[k] = v
        out.append(d)
    return out


def jalankan_py(tipe, budget, kodes):
    kol = [KOLOM[k] for k in kodes]
    out = m.rank_kos(DF, budget, tipe, kol, allow_campur=False)
    # skor mentah lewat fungsi model yang sama (isi rank_kos), untuk banding 1e-9
    bobot = m.hitung_bobot_ranksum(kol)
    kand = m.filter_kos(DF, budget, tipe, allow_campur=False).dropna(subset=kol).reset_index(drop=True)
    raw = {}
    rho_raw = None
    if len(kand):
        norm = m.normalisasi_minmax(kand, kol)
        s = m.hitung_saw(norm, bobot, kol)
        t = m.hitung_topsis_minmax(norm, bobot, kol)
        for i, idv in enumerate(kand["id"]):
            raw[str(int(idv))] = {
                "saw": float(s[i]), "topsis": float(t[i]), "harga": float(kand.loc[i, "harga"]),
                "skor_kriteria": {k: float(norm.loc[i, KOLOM[k]]) for k in kodes},
            }
        s9, t9 = np.round(s, 9), np.round(t, 9)
        if len(kand) >= 3 and np.std(s9) > 0 and np.std(t9) > 0:
            r, _ = spearmanr(s9, t9)
            rho_raw = None if np.isnan(r) else float(r)
    return {
        "urutan_id": [r["id"] for r in out["hasil"]],
        "rank": {r["id"]: r["rank"] for r in out["hasil"]},
        "skor_4dp": {r["id"]: [r["skor_saw"], r["skor_topsis"]] for r in out["hasil"]},
        "raw": raw,
        "bobot": {k: out["bobot"][KOLOM[k]] for k in kodes},
        "jumlah_tanpa_data": out["jumlah_tanpa_data"],
        "tanpa_data_per_kriteria": {k: out["tanpa_data_per_kriteria"][KOLOM[k]] for k in kodes},
        "spearman": out["spearman"],
        "spearman_raw": rho_raw,
        "total_kandidat": out["total_kandidat"],
    }


def r9(x):
    return round(x * 1e9) / 1e9  # hanya untuk deteksi seri di laporan


if MODE == "siapkan":
    (HERE / "rows.json").write_text(json.dumps(baris_json()), encoding="utf-8")
    (HERE / "skenario.json").write_text(json.dumps([
        {"id": sid, "tipe": t, "budget": b, "kriteria": k} for sid, t, b, k in SKENARIO]), encoding="utf-8")
    py = {sid: jalankan_py(t, b, k) for sid, t, b, k in SKENARIO}
    (HERE / "py_out.json").write_text(json.dumps(py), encoding="utf-8")
    print("siap:", len(SKENARIO), "skenario,", len(DF), "baris")
    sys.exit(0)

# ------------------------------------------------------------------ banding
py = json.loads((HERE / "py_out.json").read_text(encoding="utf-8"))
web = json.loads((HERE / "web_out.json").read_text(encoding="utf-8"))
TOL = 1e-9
baris_tabel, detail = [], {}
for sid, tipe, budget, kodes in SKENARIO:
    p, w = py[sid], web[sid]
    cat = []
    ok_valid = w["validasi_ok"]
    if not ok_valid:
        cat.append("validasi API menolak: " + str(w.get("validasi_error")))
    w_ids = [h["id"] for h in w["raw"]]
    p_ids = p["urutan_id"]
    sama_jumlah = len(w_ids) == len(p_ids) == p["total_kandidat"]
    sama_himpunan = set(w_ids) == set(p_ids)
    tanpa_ok = (w["jumlah_tanpa_data"] == p["jumlah_tanpa_data"]
                and all(w["tanpa_data_per_kriteria"][k] == p["tanpa_data_per_kriteria"][k] for k in kodes))
    bobot_w = {d["kode"]: d["bobot"] for d in w["kriteria_dipakai"]}
    maks_bobot = max(abs(bobot_w[k] - p["bobot"][k]) for k in kodes)
    maks_saw = maks_top = maks_krit = 0.0
    for h in w["raw"]:
        q = p["raw"].get(h["id"])
        if q is None:
            cat.append(f"id {h['id']} tidak ada di Python")
            continue
        maks_saw = max(maks_saw, abs(h["saw"] - q["saw"]))
        maks_top = max(maks_top, abs(h["topsis"] - q["topsis"]))
        maks_krit = max(maks_krit, *[abs(h["skor_kriteria"][k] - q["skor_kriteria"][k]) for k in kodes])
    skor_ok = max(maks_saw, maks_top, maks_krit) <= TOL
    urutan_sama = w_ids == p_ids
    # beda urutan: apakah seluruhnya karena seri penuh (SAW9, TOPSIS9, harga sama) yang diputus id?
    beda_pos = [i for i, (a, b) in enumerate(zip(w_ids, p_ids)) if a != b]
    contoh = []
    hanya_id = True
    for i in beda_pos:
        a, b = p["raw"][w_ids[i]], p["raw"][p_ids[i]]
        seri = (r9(a["saw"]) == r9(b["saw"]) and r9(a["topsis"]) == r9(b["topsis"]) and a["harga"] == b["harga"])
        hanya_id &= seri
        if len(contoh) < 3:
            contoh.append({"posisi": i + 1, "web_id": w_ids[i], "python_id": p_ids[i],
                           "web_skor": [w["raw"][i]["saw"], w["raw"][i]["topsis"], w["raw"][i]["harga"]],
                           "python_skor_utk_id_python": [b["saw"], b["topsis"], b["harga"]],
                           "seri_penuh": seri})
    # urutan web bila id dibanding sebagai ANGKA (simulasi; src tidak diubah)
    w_numerik = sorted(w["raw"], key=lambda h: (-r9(h["saw"]), -r9(h["topsis"]), h["harga"], int(h["id"])))
    sama_bila_numerik = [h["id"] for h in w_numerik] == p_ids
    sp_p, sp_w = p["spearman_raw"], w["spearman_raw"]
    sp_ok = (sp_p is None and sp_w is None) or (sp_p is not None and sp_w is not None and abs(sp_p - sp_w) <= TOL)
    sp4_ok = ((p["spearman"] is None and w["resp_spearman"] is None)
              or (p["spearman"] is not None and w["resp_spearman"] is not None and abs(p["spearman"]["rho"] - w["resp_spearman"]) < 1e-12))
    beda4 = 0
    for h in w["resp_4dp"]:
        s4 = p["skor_4dp"].get(h["id"])
        if s4 and (abs(s4[0] - h["skor_saw"]) > 1e-12 or abs(s4[1] - h["skor_topsis"]) > 1e-12):
            beda4 += 1
    rank_beda = sum(1 for h in w["raw"] if p["rank"].get(h["id"]) != h["rank"])
    baris_tabel.append({
        "id": sid, "tipe": tipe, "budget": budget, "kriteria": kodes, "kandidat": len(w_ids),
        "tanpa_data": w["jumlah_tanpa_data"], "validasi_ok": ok_valid, "himpunan_sama": sama_himpunan and sama_jumlah,
        "tanpa_data_sama": tanpa_ok, "maks_selisih_bobot": maks_bobot, "maks_selisih_saw": maks_saw,
        "maks_selisih_topsis": maks_top, "maks_selisih_skor_kriteria": maks_krit, "skor_ok_1e9": skor_ok,
        "urutan_sama": urutan_sama, "posisi_beda": len(beda_pos), "rank_beda": rank_beda,
        "beda_hanya_karena_pemutus_id": (not urutan_sama) and hanya_id,
        "urutan_sama_bila_web_pakai_id_numerik": sama_bila_numerik,
        "spearman_py": sp_p, "spearman_web": sp_w, "spearman_ok_1e9": sp_ok, "spearman_4dp_ok": sp4_ok,
        "skor_4dp_beda": beda4, "contoh_beda": contoh, "catatan": cat,
    })

(HERE / "hasil_paritas.json").write_text(json.dumps(baris_tabel, indent=1), encoding="utf-8")
L = ["| # | tipe | budget | kriteria | kandidat | tanpa data | skor ≤1e-9 | maks Δ SAW | maks Δ TOPSIS | urutan sama | posisi beda | sama bila id numerik | Spearman sama |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in baris_tabel:
    L.append(f"| {r['id']} | {r['tipe']} | {r['budget']:,} | {', '.join(r['kriteria'])} | {r['kandidat']} | {r['tanpa_data']} | "
             f"{'ya' if r['skor_ok_1e9'] and r['himpunan_sama'] and r['tanpa_data_sama'] else 'TIDAK'} | {r['maks_selisih_saw']:.1e} | {r['maks_selisih_topsis']:.1e} | "
             f"{'ya' if r['urutan_sama'] else 'TIDAK'} | {r['posisi_beda']} | {'ya' if r['urutan_sama_bila_web_pakai_id_numerik'] else 'TIDAK'} | "
             f"{'ya' if r['spearman_ok_1e9'] and r['spearman_4dp_ok'] else 'TIDAK'} |")
(HERE / "hasil_paritas.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
print("\nringkas: skenario", len(baris_tabel),
      "| skor ok", sum(r["skor_ok_1e9"] for r in baris_tabel),
      "| urutan sama", sum(r["urutan_sama"] for r in baris_tabel),
      "| beda hanya pemutus id", sum(r["beda_hanya_karena_pemutus_id"] for r in baris_tabel),
      "| sama bila id numerik", sum(r["urutan_sama_bila_web_pakai_id_numerik"] for r in baris_tabel),
      "| spearman ok", sum(r["spearman_ok_1e9"] and r["spearman_4dp_ok"] for r in baris_tabel),
      "| bobot maks", max(r["maks_selisih_bobot"] for r in baris_tabel),
      "| 4dp beda", sum(r["skor_4dp_beda"] for r in baris_tabel),
      "| validasi ok", sum(r["validasi_ok"] for r in baris_tabel))
for r in baris_tabel:
    if r["contoh_beda"] or r["catatan"]:
        print(r["id"], json.dumps(r["contoh_beda"][:2]), r["catatan"])
