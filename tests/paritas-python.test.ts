/**
 * Paritas mesin web (mapper → urutkanKos) dengan model Python teman
 * (dss-model-kos-jatinangor/model_dss.py) atas data_bersih/kos_bersih.csv.
 *
 * Fixture dibuat oleh skrip audit (sudah tidak ada di repo; nama kolom jarak dan luas di fixture
 * kemudian diganti ke jarak_kampus_km/luas_kamar_m2 tanpa mengubah nilai)
 * dan HANYA berisi rakitan yang sudah terbukti identik (urutan sama persis, skor ≤ 1e-9).
 * Rakitan dengan seri penuh yang urutannya bergantung pada cara membandingkan id
 * (web: string, Python: angka) sengaja tidak dimasukkan — lihat LAPORAN_MALAM.md.
 */
import { describe, expect, it } from "vitest";
import type { KodeKriteria } from "@/config/kriteria";
import { urutkanKos } from "@/lib/peringkat";
import { petakanBaris, type BarisKos } from "@/lib/repo/mapper";
import type { TipePenghuni } from "@/lib/types";
import fixtureMentah from "./fixtures/paritas-python.json";

type KasusParitas = {
  keterangan: string;
  masukan: { budget: number; tipe: TipePenghuni; kriteria: KodeKriteria[] };
  expected: {
    urutan_id: string[];
    skor_saw: number[];
    skor_topsis: number[];
    bobot: Record<string, number>;
    jumlah_tanpa_data: number;
    tanpa_data_per_kriteria: Record<string, number>;
  };
};

type FixtureParitas = { toleransi: number; baris: BarisKos[]; kasus: Record<string, KasusParitas> };

const fixture = fixtureMentah as unknown as FixtureParitas;
const TOL = fixture.toleransi;
const SEMUA = fixture.baris.map(petakanBaris);

describe("paritas mesin web vs model_dss.py (data_bersih/kos_bersih.csv)", () => {
  for (const [id, k] of Object.entries(fixture.kasus)) {
    it(`${id}: ${k.keterangan}`, () => {
      const h = urutkanKos(SEMUA, k.masukan);
      const e = k.expected;

      expect(h.daftar.map((t) => t.kos.id)).toEqual(e.urutan_id);
      h.daftar.forEach((t, i) => {
        expect(t.hasil.rank).toBe(i + 1);
        expect(Math.abs(t.hasil.skor_saw - e.skor_saw[i])).toBeLessThanOrEqual(TOL);
        expect(Math.abs(t.hasil.skor_topsis - e.skor_topsis[i])).toBeLessThanOrEqual(TOL);
      });

      expect(h.kriteria_dipakai.map((d) => d.kode)).toEqual(k.masukan.kriteria);
      for (const { kode, bobot } of h.kriteria_dipakai) {
        expect(Math.abs(bobot - e.bobot[kode])).toBeLessThanOrEqual(TOL);
      }
      expect(h.jumlah_tanpa_data).toBe(e.jumlah_tanpa_data);
      expect(h.tanpa_data_per_kriteria).toEqual(e.tanpa_data_per_kriteria);
    });
  }

  it("fixture mencakup piece jarak Unpad, jarak ITB, jarak terdekat (jarak_kampus_km), dan luas (luas_kamar_m2)", () => {
    const dipakai = new Set(Object.values(fixture.kasus).flatMap((k) => k.masukan.kriteria));
    for (const kode of ["jarak_unpad", "jarak_itb", "jarak_kampus", "luas"] as const) {
      expect(dipakai.has(kode)).toBe(true);
    }
  });
});
