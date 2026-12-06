/**
 * Pemutus seri terakhir "id naik" (src/lib/dss/ranking.ts, bandingId):
 * id angka dibandingkan sebagai ANGKA, sama seperti model Python (spesifikasi DSS).
 * Sebelumnya dibandingkan sebagai teks, sehingga "10553463" < "649566" (lihat LAPORAN_MALAM.md, P03).
 */
import { describe, expect, it } from "vitest";
import { hitungPeringkat, type Alternatif, type DefKriteria } from "@/lib/dss";

type K = "harga" | "ac";
const KRITERIA: DefKriteria<K>[] = [
  { kode: "harga", jenis: "cost" },
  { kode: "ac", jenis: "benefit" },
];

/** Kos dengan nilai identik → SAW, TOPSIS, dan harga seri penuh; hanya id yang membedakan. */
const seri = (id: string): Alternatif<K> => ({ id, harga: 900_000, nilai: { harga: 900_000, ac: 1 } });

function urutanSaw(ids: string[]): string[] {
  return hitungPeringkat(ids.map(seri), KRITERIA).hasil.map((h) => h.id);
}

function urutanTopsis(ids: string[]): string[] {
  const { hasil } = hitungPeringkat(ids.map(seri), KRITERIA);
  return [...hasil].sort((a, b) => a.rank_topsis - b.rank_topsis).map((h) => h.id);
}

describe("pemutus seri id (id naik, numerik)", () => {
  it('seri penuh: "649566" sebelum "10553463" (angka, bukan teks)', () => {
    expect(urutanSaw(["10553463", "649566"])).toEqual(["649566", "10553463"]);
    expect(urutanSaw(["649566", "10553463"])).toEqual(["649566", "10553463"]);
    expect(urutanTopsis(["10553463", "649566"])).toEqual(["649566", "10553463"]);
  });

  it("kasus P03 (empat kos seri penuh) terurut seperti model Python", () => {
    const ids = ["15839048", "17136764", "59761333", "649566"];
    expect(urutanSaw(ids)).toEqual(["649566", "15839048", "17136764", "59761333"]);
  });

  it("pemutus seri lain tetap didahulukan: harga lebih murah menang walau id-nya lebih besar", () => {
    const kos: Alternatif<K>[] = [
      { id: "649566", harga: 900_000, nilai: { harga: 900_000, ac: 1 } },
      { id: "10553463", harga: 800_000, nilai: { harga: 900_000, ac: 1 } },
    ];
    expect(hitungPeringkat(kos, KRITERIA).hasil.map((h) => h.id)).toEqual(["10553463", "649566"]);
  });

  it("id non-angka tidak error dan urutannya stabil (teks; id angka lebih dulu)", () => {
    const ids = ["kos-b", "10", "9", "1a", "kos-a", "649566"];
    const harap = ["9", "10", "649566", "1a", "kos-a", "kos-b"];
    expect(() => urutanSaw(ids)).not.toThrow();
    expect(urutanSaw(ids)).toEqual(harap);
    expect(urutanSaw([...ids].reverse())).toEqual(harap);
    expect(urutanTopsis(ids)).toEqual(harap);
  });

  it("id angka bernilai sama (\"007\" vs \"7\") tetap deterministik", () => {
    expect(urutanSaw(["7", "007"])).toEqual(["007", "7"]);
    expect(urutanSaw(["007", "7"])).toEqual(["007", "7"]);
  });
});
