// Config vitest khusus paritas (di luar tests/ agar tidak ikut `npm test`).
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const sini = fileURLToPath(new URL(".", import.meta.url));
const src = fileURLToPath(new URL("../../../../src", import.meta.url));

export default {
  cacheDir: join(tmpdir(), "carikos-vitest-paritas"),
  resolve: { alias: { "@": src } },
  test: { environment: "node", globals: true, include: ["web.paritas.test.ts"], root: sini },
};
