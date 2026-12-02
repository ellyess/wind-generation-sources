/**
 * Download the sources a visitor has narrowed to, in the same shape as the full downloads:
 * the CSV keeps catalogue.csv's columns (its rows are filtered, not rebuilt), and the JSON keeps
 * catalogue.json's fields with `sources` and `count` cut to the filtered set.
 */
import type { Catalogue } from "./types";

/** Split CSV text into records, honouring quoted fields with commas, quotes and line breaks. */
function records(text: string): string[] {
  const out: string[] = [];
  let start = 0, quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') quoted = !quoted;
    else if (ch === "\n" && !quoted) {
      out.push(text.slice(start, i).replace(/\r$/, ""));
      start = i + 1;
    }
  }
  if (start < text.length) out.push(text.slice(start).replace(/\r$/, ""));
  return out.filter((r) => r.length);
}

/** The first field of a CSV record: the entry id, which never needs quoting. */
const firstField = (rec: string) => (rec.startsWith('"') ? rec.slice(1, rec.indexOf('"', 1)) : rec.split(",", 1)[0]);

function save(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadCSV(ids: Set<string>): Promise<void> {
  const res = await fetch("./data/catalogue.csv", { cache: "no-cache" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const [head, ...rows] = records(await res.text());
  const kept = rows.filter((r) => ids.has(firstField(r)));
  save(new Blob([[head, ...kept].join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }),
    `wind-generation-sources-${kept.length}.csv`);
}

export function downloadJSON(cat: Catalogue, ids: Set<string>): void {
  const sources = cat.sources.filter((s) => ids.has(s.id));
  const countries = [...new Set(sources.flatMap((s) => s.countries))].sort();
  const out = { ...cat, count: sources.length, countries, sources };
  save(new Blob([JSON.stringify(out, null, 2)], { type: "application/json" }),
    `wind-generation-sources-${sources.length}.json`);
}
