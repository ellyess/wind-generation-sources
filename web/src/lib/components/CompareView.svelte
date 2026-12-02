<script lang="ts">
  import { store, type Indexed } from "../store.svelte";
  import { STAMP, TEXT, areaText, dateText, plural, zoneText } from "../text";
  import Icon from "./Icon.svelte";
  import LevelDot from "./LevelDot.svelte";
  import Verdict from "./Verdict.svelte";

  let list = $derived(store.picked.map((id) => store.byId.get(id)).filter((s): s is Indexed => !!s));
  let missing = $derived(store.picked.filter((id) => !store.byId.has(id)));
  let only = $state(false);

  const span = (c: { start: number; end?: number }) => (c.end === c.start ? String(c.start) : `${c.start} to ${c.end ?? "now"}`);
  const zone = (s: Indexed) => {
    const c = s.conventions;
    if (!c) return "Not recorded";
    if (c.timezone === "unknown") return c.observed ? `Not stated; the data follow ${zoneText(c.observed.timezone)}` : "Not stated";
    return zoneText(c.timezone);
  };
  const stamp = (s: Indexed) => {
    const t = s.conventions?.timestamp;
    if (!t) return "Not recorded";
    const v = STAMP[t] ?? t;
    return t === "unknown" ? "Not stated" : v.charAt(0).toUpperCase() + v.slice(1);
  };
  const checked = (s: Indexed) => (s.reviewed === false ? "Not yet"
    : (s.traps ?? []).some((t) => t.reviewed === false) || s.conventions?.reviewed === false ? "Yes, with later additions not yet checked" : "Yes");

  // Each row is a label and the plain-text value per source; the text decides which rows differ.
  type Row = { label: string; text: (s: Indexed) => string; kind?: "level" | "reuse" | "traps" };
  const ROWS: Row[] = [
    { label: "Publisher", text: (s) => s.publisher },
    { label: "Countries", text: (s) => areaText(s.countries, store.placeName) },
    { label: "Finest level", text: (s) => TEXT.level[s.level], kind: "level" },
    { label: "Time step", text: (s) => TEXT.step[s.resolution] },
    { label: "Data covers", text: (s) => span(s.coverage) },
    { label: "Measure", text: (s) => TEXT.measure[s.measure] },
    { label: "Technology", text: (s) => TEXT.technology[s.technology] },
    { label: "Access", text: (s) => `${TEXT.method[s.access.method]}, ${s.access.key_required ? "access key needed" : "no key needed"}` },
    { label: "Formats", text: (s) => s.access.formats?.join(", ").toUpperCase() || "Not recorded" },
    { label: "Re-hosting", text: (s) => TEXT.reuse[s.licence.redistribution], kind: "reuse" },
    { label: "Terms", text: (s) => `${s.licence.name}${s.licence.verified ? "" : " (not yet read)"}` },
    { label: "Capacity figures", text: (s) => TEXT.presence[s.capacity] },
    { label: "Coordinates", text: (s) => TEXT.presence[s.coordinates] },
    { label: "Curtailment", text: (s) => TEXT.curtailment[s.curtailment ?? "unknown"] },
    { label: "Time zone", text: zone },
    { label: "Time stamp", text: stamp },
    { label: "Known traps", text: (s) => String((s.traps ?? []).length), kind: "traps" },
    { label: "Status", text: (s) => TEXT.status[s.status] },
    { label: "Checked by hand", text: checked },
    { label: "Entry last checked", text: (s) => dateText(s.last_checked) },
  ];
  let rows = $derived(ROWS.map((r) => ({ ...r, same: new Set(list.map(r.text)).size <= 1 })));
  let shownRows = $derived(only ? rows.filter((r) => !r.same) : rows);
  let sameCount = $derived(rows.filter((r) => r.same).length);

  function drop(id: string) {
    store.picked = store.picked.filter((x) => x !== id);
    history.replaceState(null, "", store.url());
  }
</script>

<div class="compare">
  <div class="inner">
    <a class="back" {...store.link({ view: "sources", source: "", country: "" })}><Icon name="chev" size={14} />All sources</a>
    <header>
      <h1>Compare sources</h1>
      {#if list.length >= 2}
        <p class="lead">{list.length} sources side by side. {sameCount ? `${plural(sameCount, "row")} ${sameCount === 1 ? "is" : "are"} the same for all of them.` : "No row is the same for all of them."}</p>
      {/if}
    </header>

    {#if missing.length}
      <p class="note">{missing.length === 1 ? "One entry in this link no longer exists" : `${missing.length} entries in this link no longer exist`}: <code>{missing.join(", ")}</code>. It may have been renamed or removed.</p>
    {/if}

    {#if list.length < 2}
      <p class="empty">Pick two to five sources to compare. In the <a {...store.link({ view: "sources", source: "", country: "" })}>Sources table</a>, tick the box beside each name, or open a country and choose "Compare side by side".</p>
    {:else}
      <label class="only"><input type="checkbox" bind:checked={only} disabled={!sameCount} /> Only rows that differ</label>
      <div class="wrap" role="region" aria-label="Comparison table" tabindex="0">
        <table style:--n={list.length}>
          <caption class="visually-hidden">{list.length} wind generation sources compared, one column per source.</caption>
          <thead>
            <tr>
              <td class="corner"></td>
              {#each list as s (s.id)}
                <th scope="col">
                  <a class="nm" {...store.link({ view: "sources", source: s.id, country: "" })}>{s.name}</a>
                  {#if list.length > 2}<button type="button" class="rm" onclick={() => drop(s.id)} aria-label="Remove {s.name} from the comparison"><Icon name="close" size={12} />Remove</button>{/if}
                </th>
              {/each}
            </tr>
          </thead>
          <tbody>
            {#each shownRows as r (r.label)}
              <tr class:same={r.same}>
                <th scope="row">{r.label}</th>
                {#each list as s (s.id)}
                  <td>
                    {#if r.kind === "level"}<span class="lv"><LevelDot tier={s._tier} size={10} />{r.text(s)}</span>
                    {:else if r.kind === "reuse"}<Verdict value={s.licence.redistribution} />
                    {:else if r.kind === "traps" && (s.traps ?? []).length}<a {...store.link({ view: "sources", source: s.id, country: "" })}>{r.text(s)}</a>
                    {:else}{r.text(s)}{/if}
                  </td>
                {/each}
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="sub">Rows that are the same for every source are greyed. Open a source for its traps, evidence and how to credit it.</p>
    {/if}
  </div>
</div>

<style>
  .compare { overflow-y: auto; height: 100%; padding: 24px 28px 56px; }
  .inner { max-width: 1480px; margin: 0 auto; display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; }
  .back { justify-self: start; display: inline-flex; align-items: center; gap: 4px; font-size: 0.875rem; font-weight: 500; color: var(--accent-ink); text-decoration: none; }
  .back :global(.ic) { transform: rotate(180deg); }
  .back:hover { text-decoration: underline; }
  header { display: grid; gap: 4px; }
  h1 { font-size: 1.5rem; letter-spacing: -0.02em; }
  .lead { font-size: 0.9375rem; color: var(--ink-2); }
  .note { padding: 8px 12px; border-radius: var(--radius); background: var(--surface-3); font-size: 0.875rem; color: var(--ink-2); overflow-wrap: anywhere; }
  .note code { font-family: var(--mono); font-size: 0.8125rem; }
  .empty { font-size: 0.9375rem; color: var(--ink-2); max-width: 62ch; }
  .only { justify-self: start; display: inline-flex; align-items: center; gap: 8px; min-height: 28px; font-size: 0.875rem; color: var(--ink-2); }
  .only input { width: 16px; height: 16px; accent-color: var(--accent); }
  .wrap { overflow-x: auto; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); }
  .wrap:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
  table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.875rem; table-layout: fixed;
    min-width: calc(9rem + var(--n) * 12rem); }
  th, td { padding: 9px 12px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); overflow-wrap: anywhere; }
  tbody tr:last-child > * { border-bottom: 0; }
  thead th, thead td { border-bottom-color: var(--line-strong); }
  thead th { font-weight: 400; }
  /* The row labels stay in view while the columns scroll sideways on a phone. */
  tbody th, .corner { position: sticky; left: 0; z-index: 1; width: 9rem; background: var(--surface); border-right: 1px solid var(--line); }
  tbody th { font-size: 0.8125rem; font-weight: 500; color: var(--ink-3); }
  .nm { display: block; font-weight: 600; line-height: 1.35; color: var(--ink); text-decoration: none; }
  .nm:hover { color: var(--accent-ink); }
  .rm { display: inline-flex; align-items: center; gap: 4px; margin-top: 6px; min-height: 24px; padding: 0 6px 0 4px; border: 0; border-radius: var(--radius-sm);
    background: none; font-size: 0.8125rem; color: var(--ink-3); }
  .rm:hover { background: var(--surface-3); color: var(--ink); }
  .lv { display: inline-flex; align-items: center; gap: 6px; }
  tr.same td { color: var(--ink-3); }
  td a { color: var(--accent-ink); font-weight: 600; }
  .sub { font-size: 0.8125rem; color: var(--ink-3); }
  @media (max-width: 819px) {
    .compare { padding: 16px; }
    tbody th, .corner { width: 7rem; }
    table { min-width: calc(7rem + var(--n) * 10.5rem); }
  }
</style>
