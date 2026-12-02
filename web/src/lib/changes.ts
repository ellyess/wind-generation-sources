/**
 * What's new, newest first. Add a line when a change alters what a reader can rely on:
 * new sources or traps, licence readings, corrections, or a new kind of check.
 * `sources` lists entry ids the change is about, linked from the About page.
 */
export interface Change { date: string; text: string; sources?: string[] }

export const CHANGES: Change[] = [
  { date: "2026-12-02", text: "Source pages answer \"Can I publish a copy?\" first and say which parts are not yet checked by hand. Licence read dates are recorded where known. Sources can be compared side by side." },
  { date: "2026-11-10", text: "24 traps added from PyVWF's handling of the sources it reads, each citing the line that shows it. They are marked not yet checked by hand." },
  { date: "2026-11-08", text: "Every entry re-read against its publisher; about 45 corrected and 25 sources added. PJM re-hosting set to not allowed, per its Data Miner 2 guide." },
  { date: "2026-11-07", text: "Time stamps and units recorded for every entry, with evidence. Python snippets for the keyless sources, run weekly. Annual totals cross-checked against national figures." },
  { date: "2026-11-06", text: "First release: 53 sources across six continents, each with access, licence and known traps." },
];
