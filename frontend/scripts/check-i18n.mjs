// Fails if en.json and ar.json do not have exactly the same keys.
import { readFileSync } from "node:fs";
const load = (l) => JSON.parse(readFileSync(new URL(`../src/locales/${l}.json`, import.meta.url)));
const keys = (o, p = "") =>
  Object.entries(o).flatMap(([k, v]) => (typeof v === "object" ? keys(v, p + k + ".") : [p + k]));
const en = new Set(keys(load("en"))), ar = new Set(keys(load("ar")));
const missingAr = [...en].filter((k) => !ar.has(k));
const missingEn = [...ar].filter((k) => !en.has(k));
if (missingAr.length || missingEn.length) {
  console.error("Missing in ar:", missingAr, "\nMissing in en:", missingEn);
  process.exit(1);
}
console.log(`i18n OK: ${en.size} keys in both languages`);
