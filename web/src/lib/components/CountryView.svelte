<script lang="ts">
  import { hasLive } from "../live";
  import { LEVELS, MAX_COMPARE, store } from "../store.svelte";
  import { STALE_AFTER, STEPS, TIER, TIER_TEXT, coverageText, dateText, daysSince, plural, shortName } from "../text";
  import AgreementStrip from "./AgreementStrip.svelte";
  import AnnualChart from "./AnnualChart.svelte";
  import CoverageChart from "./CoverageChart.svelte";
  import FarmTable from "./FarmTable.svelte";
  import LevelDot from "./LevelDot.svelte";
  import LiveChart from "./LiveChart.svelte";
  import SourceCard from "./SourceCard.svelte";
  import { TEXT } from "../text";

  let { code }: { code: string } = $props();
  // Finest level first; within a level, sources still running and open for use come before
  // finished, restricted or closed ones, so the first card is the best starting point.
  const NOW = new Date().getFullYear();
  type O = { level: string; resolution: string; status: string; coverage: { start: number; end?: number };
    licence: { redistribution: string }; access: { key_required: boolean }; publisher_role?: string };
  const running = (x: O) => (x.coverage.end == null || x.coverage.end >= NOW - 1 ? 0 : 1);
  const REUSE_COST: Record<string, number> = {
    unclear: 1, "link-only": 1, "permission-required": 1, "non-commercial-only": 1, prohibited: 2,
  };
  // A fixed release is still there to download; only a stopped or closed source costs a point.
  const usable = (x: O) => (x.status === "active" || x.status === "fixed-release" ? 0 : 1) + (REUSE_COST[x.licence.redistribution] ?? 0)
    + (x.access.key_required ? 1 : 0);
  // A research dataset or one operator's own farms covers a site, not the country's fleet.
  const narrow = (x: O) => (x.publisher_role === "research" || x.publisher_role === "owner-operator" ? 1 : 0);
  const order = (a: O, b: O) =>
    (TIER[a.level] ?? 4) - (TIER[b.level] ?? 4) || running(a) - running(b) || usable(a) - usable(b)
    || LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level) || STEPS.indexOf(a.resolution) - STEPS.indexOf(b.resolution)
    || a.coverage.start - b.coverage.start;
  let all = $derived(store.sources.filter((s) => s.countries.includes(code)).sort(order));
  let shown = $derived(store.shown.slice().sort(order));
  let own = $derived(all.filter((s) => s.countries.length === 1));
  let finest = $derived(Math.min(...all.map((s) => s._tier)));
  let earliest = $derived(Math.min(...all.map((s) => s.coverage.start)));
  let open = $derived(all.filter((s) => ["allowed", "allowed-with-attribution"].includes(s.licence.redistribution)).length);
  let live = $derived(own.find((s) => hasLive(s.id)));
  let eurostat = $derived(store.byId.get("eu-eurostat-nrg-bal-peh")?.countries.includes(code) ?? false);
  let continent = $derived(store.continentOf(code));
  // The cross-check strip draws only when the country has a reference total above zero.
  let agreed = $derived.by(() => {
    const c = store.checks.agreement?.countries[code];
    return !!c && c.values.some((v) => v.source === c.reference.source && v.twh > 0);
  });
  let checked = $derived(all.map((s) => s.last_checked).sort().at(-1));
  // Located farms in this country from the sources passing the filters.
  let farmRows = $derived.by(() => {
    const ok = new Set(shown.map((s) => s.id));
    const out: number[] = [];
    (store.farms?.farms ?? []).forEach((f, i) => { if (ok.has(f.entry) && store.farmCountry(f) === code) out.push(i); });
    return out;
  });
  let farmSources = $derived(new Set(farmRows.map((i) => store.farms!.farms[i].entry)).size);
  // The best starting point: a fleet-wide source before a single site, then the order above.
  // On a tie, a source for this country alone beats a world or regional one.
  const wide = (x: { countries: string[] }) => (x.countries.length === 1 ? 0 : 1);
  let best = $derived(all.slice().sort((a, b) => narrow(a) - narrow(b) || order(a, b) || wide(a) - wide(b))[0]);
  // The finest data may come from one research farm; say so rather than imply a national series.
  let finestIsSite = $derived(all.length > 0 && narrow(all[0]) === 1);

  // Ended sources close the range; any still running leaves it open.
  let latest = $derived(all.some((s) => s.coverage.end == null) ? undefined : Math.max(...all.map((s) => s.coverage.end ?? 0)));
  const FEW = 5;
  let showAll = $state(false);
  $effect(() => { void code; showAll = false; });
  // The recommended source leads the list, so the summary and the first card agree.
  let ordered = $derived(best && shown.some((s) => s.id === best.id)
    ? [shown.find((s) => s.id === best.id)!, ...shown.filter((s) => s.id !== best.id)] : shown);
  let listed = $derived(showAll ? ordered : ordered.slice(0, FEW));
</script>

<div class="country">
  <nav class="crumbs" aria-label="Breadcrumb">
    <a {...store.link({ country: "", source: "" })}>World</a>
    <span aria-hidden="true">/</span>
    <button type="button" onclick={() => { store.set("region", continent); store.go({ country: "", source: "" }); }}>{continent}</button>
  </nav>
  <h1>{store.placeName(code)}</h1>
  <p class="sum">
    Finest data: <LevelDot tier={finest} size={10} /> <strong>{TIER_TEXT[finest].toLowerCase()}</strong>, {TEXT.step[all[0].resolution].toLowerCase()}{#if finestIsSite}{", from a single site "}({coverageText(all[0].coverage)}){/if}.
    {#if best}Best starting point: <strong><a {...store.link({ source: best.id })} title={best.name}>{shortName(best.publisher)}</a></strong>{best !== all[0] ? ` (${TEXT.level[best.level].toLowerCase()}, ${TEXT.step[best.resolution].toLowerCase()})` : ""}:
      <span class="sub">re-hosting {TEXT.reuse[best.licence.redistribution]?.toLowerCase()}{best.access.key_required ? ", access key needed" : ""}.</span>{/if}
  </p>
  <p class="upd num">
    <span>{plural(all.length, "source")}{own.length ? `: ${own.length} for ${store.placeName(code)} alone${all.length > own.length ? `, ${all.length - own.length} multi-country` : ""}` : all.length === 1 ? ", from a multi-country dataset" : ", all multi-country datasets"}</span>
    <span>Data from {latest ? `${earliest} to ${latest}` : `${earliest} to now`}</span>
    <span>{open ? `${open} of ${all.length} may be re-hosted` : "none confirmed for re-hosting"}</span>
    {#if checked}<span>Entries checked <time datetime={checked}>{dateText(checked)}</time></span>{/if}
    {#if store.checks.links?.checked}<span>Links tested <time datetime={store.checks.links.checked}>{dateText(store.checks.links.checked)}</time>{#if daysSince(store.checks.links.checked) > STALE_AFTER}<span class="old">, {plural(daysSince(store.checks.links.checked), "day")} old</span>{/if}</span>{/if}
  </p>

  <div class="sh">
    <h2>Sources {#if shown.length !== all.length}<span class="sub">{shown.length} of {all.length}, filtered</span>{/if}</h2>
    {#if ordered.length > 1}<button type="button" class="cmp" onclick={() => store.compare(ordered.slice(0, MAX_COMPARE).map((s) => s.id))}>{ordered.length > MAX_COMPARE ? `Compare the first ${MAX_COMPARE}` : "Compare side by side"}</button>{/if}
  </div>
  <div class="cards">
    {#each listed as s (s.id)}<SourceCard {s} pick={s.id === best?.id && all.length > 1} />{/each}
    {#if shown.length > FEW}<button type="button" class="more" onclick={() => (showAll = !showAll)} aria-expanded={showAll}>{showAll ? "Show fewer" : `Show all ${shown.length} sources`}</button>{/if}
    {#if !shown.length}<p class="empty">No source for {store.placeName(code)} matches these filters. <button type="button" onclick={() => store.clearFilters()}>{store.q ? "Clear search and filters" : "Clear filters"}</button></p>{/if}
  </div>

  <h2>Output and coverage</h2>
  {#if live}
    <div class="block"><LiveChart id={live.id} compact /></div>
  {/if}
  {#if eurostat}
    <div class="block"><AnnualChart {code} /></div>
  {/if}
  <div class="block"><CoverageChart list={all} /></div>
  {#if agreed}<div class="block"><AgreementStrip {code} /></div>{/if}

  <FarmTable rows={farmRows} showSource={farmSources > 1} level="h2" />
</div>

<style>
  .country { display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; }
  .crumbs { display: flex; gap: 6px; align-items: center; font-size: 0.8125rem; color: var(--ink-3); }
  .crumbs a { text-decoration: none; }
  .crumbs button { border: 0; background: none; padding: 0; color: var(--accent-ink); }
  .crumbs a:hover, .crumbs button:hover { text-decoration: underline; }
  h1 { font-size: 1.75rem; letter-spacing: -0.02em; }
  .sum { font-size: 0.9375rem; color: var(--ink-2); line-height: 1.55; }
  .sum strong { color: var(--ink); font-weight: 600; }
  .sum .sub { font-size: 0.875rem; }
  .upd { margin-top: -8px; display: flex; flex-wrap: wrap; font-size: 0.8125rem; color: var(--ink-3); }
  .upd > :not(:last-child)::after { content: "·"; margin: 0 7px; }
  /* On a phone each fact takes its own line; separators would dangle at line ends. */
  @media (max-width: 480px) { .upd { flex-direction: column; } .upd > :not(:last-child)::after { content: none; } }
  .block { padding: 14px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); }
  h2 { font-size: 1rem; margin-top: 10px; display: flex; gap: 8px; align-items: baseline; }
  .more { height: 34px; border: 1px solid var(--line-strong); border-radius: var(--radius); background: var(--surface); font-weight: 500; font-size: 0.875rem; color: var(--ink-2); }
  .more:hover { color: var(--ink); border-color: var(--ink-3); }
  .sub { font-size: 0.8125rem; font-weight: 400; color: var(--ink-3); }
  .cards { display: grid; gap: 8px; }
  .sh { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 4px 12px; margin-top: 10px; }
  .sh h2 { margin-top: 0; }
  .cmp { min-height: 28px; padding: 0 8px; border: 0; border-radius: var(--radius-sm); background: none; color: var(--accent-ink); font-size: 0.875rem; font-weight: 500; }
  .cmp:hover { background: var(--accent-wash); }
  .empty { font-size: 0.875rem; color: var(--ink-2); }
  .empty button { border: 0; background: none; color: var(--accent-ink); text-decoration: underline; padding: 0; }
</style>
