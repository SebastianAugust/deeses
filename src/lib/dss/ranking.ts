/** Jumlah desimal untuk MEMBANDINGKAN skor (meredam galat floating point, mis. 0,49999999999999994 = 0,5). */
export const DESIMAL_BANDING = 9;

/** Jumlah desimal untuk TAMPILAN saja. */
export const DESIMAL_TAMPILAN = 4;

function bulatkan(x: number, desimal: number): number {
  const f = 10 ** desimal;
  return Math.round(x * f) / f;
}

/** Skor yang dipakai untuk membandingkan / mendeteksi seri. */
export function untukBanding(x: number): number {
  return bulatkan(x, DESIMAL_BANDING);
}

/** Pembulatan 4 desimal — hanya untuk ditampilkan, jangan dipakai untuk ranking. */
export function bulatkanTampilan(x: number): number {
  return bulatkan(x, DESIMAL_TAMPILAN);
}

/** Id → bilangan bulat aman bila id berupa angka bulat murni (mis. "649566"); selain itu null. */
function idSebagaiAngka(id: string): number | null {
  if (!/^-?\d+$/.test(id)) return null;
  const n = Number(id);
  return Number.isSafeInteger(n) ? n : null;
}

/** Bandingkan teks per code unit (sama seperti perbandingan str di Python), bukan locale. */
function bandingTeks(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/**
 * Pemutus seri terakhir "id naik", sama seperti model Python (id dibandingkan sebagai ANGKA):
 * - keduanya bilangan bulat aman → numerik ("649566" < "10553463"); bila nilainya sama
 *   (mis. "007" vs "7") → teks, agar tetap deterministik;
 * - keduanya bukan angka → teks;
 * - campuran → id angka lebih dulu. Ini menjaga urutan total (transitif): fallback teks murni
 *   untuk pasangan campuran bisa membentuk siklus, mis. "9" < "10" (angka), "10" < "1a" (teks),
 *   "1a" < "9" (teks).
 */
function bandingId(a: string, b: string): number {
  const x = idSebagaiAngka(a);
  const y = idSebagaiAngka(b);
  if (x !== null && y !== null) return x - y || bandingTeks(a, b);
  if (x !== null) return -1;
  if (y !== null) return 1;
  return bandingTeks(a, b);
}

export type DataUrut = { id: string; harga: number; saw: number; topsis: number };

/**
 * Indeks terurut untuk peringkat SAW:
 * SAW turun → TOPSIS turun → harga naik → id naik (skor dibandingkan setelah dibulatkan 9 desimal).
 */
export function urutkanSaw(data: readonly DataUrut[]): number[] {
  return data
    .map((_, i) => i)
    .sort((i, j) => {
      const a = data[i];
      const b = data[j];
      return (
        untukBanding(b.saw) - untukBanding(a.saw) ||
        untukBanding(b.topsis) - untukBanding(a.topsis) ||
        a.harga - b.harga ||
        bandingId(a.id, b.id)
      );
    });
}

/**
 * Indeks terurut untuk peringkat TOPSIS:
 * TOPSIS turun → SAW turun → harga naik → id naik.
 */
export function urutkanTopsis(data: readonly DataUrut[]): number[] {
  return data
    .map((_, i) => i)
    .sort((i, j) => {
      const a = data[i];
      const b = data[j];
      return (
        untukBanding(b.topsis) - untukBanding(a.topsis) ||
        untukBanding(b.saw) - untukBanding(a.saw) ||
        a.harga - b.harga ||
        bandingId(a.id, b.id)
      );
    });
}

/** Indeks terurut → rank unik 1..n per indeks asal. */
export function rankDariUrutan(urutan: readonly number[]): number[] {
  const rank = new Array<number>(urutan.length);
  urutan.forEach((idx, pos) => {
    rank[idx] = pos + 1;
  });
  return rank;
}
