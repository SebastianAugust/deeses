import { readFileSync, writeFileSync } from "node:fs";
import { expect, test } from "vitest";
import { petakanBaris } from "@/lib/repo/mapper";
import { keRankResponse, urutkanKos } from "@/lib/peringkat";
import type { RankRequest } from "@/lib/types";
import { validasiRankRequest } from "@/lib/validasi";

const DIR = process.env.PARITAS_DIR as string;

test("paritas web", () => {
  const rows = JSON.parse(readFileSync(DIR + "/rows.json", "utf8"));
  const sk = JSON.parse(readFileSync(DIR + "/skenario.json", "utf8"));
  const semua = rows.map(petakanBaris);
  const out: Record<string, unknown> = {};
  for (const s of sk) {
    const v = validasiRankRequest({ budget: s.budget, tipe: s.tipe, kriteria: s.kriteria });
    const req: RankRequest = v.ok ? v.data : { budget: s.budget, tipe: s.tipe, kriteria: s.kriteria };
    const h = urutkanKos(semua, req);
    const resp = keRankResponse(h);
    out[s.id] = {
      validasi_ok: !!v.ok, validasi_error: v.ok ? null : v.error,
      raw: h.daftar.map((t) => ({ id: t.kos.id, rank: t.hasil.rank, rank_topsis: t.hasil.rank_topsis, saw: t.hasil.skor_saw,
        topsis: t.hasil.skor_topsis, skor_kriteria: t.hasil.skor_kriteria, harga: t.kos.harga })),
      spearman_raw: h.spearman, kriteria_dipakai: h.kriteria_dipakai,
      jumlah_tanpa_data: h.jumlah_tanpa_data, tanpa_data_per_kriteria: h.tanpa_data_per_kriteria,
      resp_spearman: resp.spearman,
      resp_4dp: resp.hasil.map((r) => ({ id: r.id, skor_saw: r.skor_saw, skor_topsis: r.skor_topsis })),
    };
  }
  writeFileSync(DIR + "/web_out.json", JSON.stringify(out));
  expect(Object.keys(out).length).toBe(sk.length);
});
