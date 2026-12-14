<script lang="ts">
  import { CONTINENTS, store } from "../store.svelte";
  import { tick } from "svelte";
  import { CHANGES } from "../changes";
  import { STALE_AFTER, dateText, daysSince, fold, plural } from "../text";
  import Icon from "./Icon.svelte";
  import Filters from "./Filters.svelte";
  import LevelDot from "./LevelDot.svelte";
  import SourceCard from "./SourceCard.svelte";

  let traps = $derived(store.sources.reduce((n, s) => n + (s.traps ?? []).length, 0));
  let groups = $derived.by(() => {
    const g = new Map<string, { code: string; n: number; tier: number }[]>();
    const counts = new Map<string, number>();
    for (const s of store.filtered) for (const c of s.countries) counts.set(c, (counts.get(c) ?? 0) + 1);
    for (const code of store.catalogued) {
      const cont = store.continentOf(code);
      if (store.region && cont !== store.region) continue;
      if (!g.has(cont)) g.set(cont, []);
      g.get(cont)!.push({ code, n: counts.get(code) ?? 0, tier: store.tiers.get(code) ?? 0 });
    }
    for (const list of g.values()) list.sort((a, b) => store.placeName(a.code).localeCompare(store.placeName(b.code)));
    return [...CONTINENTS, "Elsewhere"].filter((c) => g.has(c)).map((c) => ({ name: c, list: g.get(c)! }));
  });
  let searching = $derived(store.q.trim().length > 0);
  // Honest aggregate trust figures, computed from the entries rather than claimed.
  let read = $derived(store.sources.filter((s) => s.licence.verified).length);
  let reviewed = $derived(store.sources.filter((s) => s.reviewed !== false).length);
  let fine = $derived(new Set(store.sources.filter((s) => s._tier <= 2).flatMap((s) => s.countries)).size);
  // A query that names a country offers that country first.
  let places = $derived.by(() => {
    const q = fold(store.q.trim());
    if (q.length < 2) return [];
    return [...store.catalogued].filter((c) => fold(store.placeName(c)).includes(q))
      .sort((a, b) => Number(!fold(store.placeName(a)).startsWith(q)) - Number(!fold(store.placeName(b)).startsWith(q))
        || store.placeName(a).localeCompare(store.placeName(b))).slice(0, 4);
  });
  // Dates behind the figures: the newest entry check and the last machine test of every link.
  let newest = $derived(store.sources.reduce((d, s) => (s.last_checked > d ? s.last_checked : d), ""));
  let latest = CHANGES[0];
  async function toNews(e: MouseEvent) {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
    e.preventDefault();
    store.go({ view: "about", country: "", source: "" });
    await tick();
    const h = document.getElementById("whats-new");
    h?.scrollIntoView({ block: "start" });
    h?.focus({ preventScroll: true });
  }
  // Results lead with the finest data.
  let results = $derived(store.filtered.slice().sort((a, b) => a._tier - b._tier || a.id.localeCompare(b.id)));
</script>

<div class="overview">
  <header>
    <h1>Where to find observed wind generation data</h1>
    <p class="lead">Sources of <strong>metered or reported</strong> wind power output, from single turbines to national totals. Each entry says whether you may publish a copy (re-host it) and lists its known traps: the pitfalls that skew results, with evidence.</p>
    <p class="stats">
      <span><b class="num">{store.sources.length}</b> sources</span>
      <span><b class="num">{store.catalogued.size}</b> countries and territories</span>
      <span><b class="num">{fine}</b> with per-farm or per-turbine data</span>
      <span><b class="num">{traps}</b> known traps</span>
      <span><b class="num">{read}</b> of {store.sources.length} licences read at source</span>
      <span><b class="num">{reviewed}</b> checked by hand</span>
      <a class="lnk" {...store.link({ view: "checks", country: "", source: "" })}>How entries are checked</a>
    </p>
    <p class="dates">
      {#if newest}<span>Newest entry check <time datetime={newest}>{dateText(newest)}</time></span>{/if}
      {#if store.checks.links?.checked}<span>Links tested <time datetime={store.checks.links.checked}>{dateText(store.checks.links.checked)}</time>{#if daysSince(store.checks.links.checked) > STALE_AFTER}<span class="old">, {plural(daysSince(store.checks.links.checked), "day")} old</span>{/if}</span>{/if}
      {#if latest}<span>Last change <time datetime={latest.date}>{dateText(latest.date)}</time>: <a class="lnk" href={store.urlFor({ view: "about", country: "", source: "" })} onclick={toNews}>What's new</a></span>{/if}
    </p>
  </header>

  <Filters />

  <!-- A continent alone keeps the country list; any other filter or a search lists the matching sources. -->
  {#if searching || store.activeFilters - (store.region ? 1 : 0) > 0}
    {#if places.length}
      <ul class="places" aria-label="Countries matching the search">
        {#each places as c (c)}
          <li><a {...store.link({ country: c, source: "" })}>
            <LevelDot tier={store.tiers.get(c) ?? 0} size={10} /><span>Go to <strong>{store.placeName(c)}</strong></span><Icon name="chev" size={14} />
          </a></li>
        {/each}
      </ul>
    {/if}
    <div class="cards">
      {#if !results.length && !places.length}<p class="empty">No source matches{searching ? ` "${store.q.trim()}"` : " these filters"}. <button type="button" class="lnk" onclick={() => store.clearFilters()}>{searching ? "Clear search and filters" : "Clear filters"}</button></p>{/if}
      {#each results.slice(0, 60) as s (s.id)}<SourceCard {s} />{/each}
      {#if store.filtered.length > 60}<a class="more" {...store.link({ view: "sources" })}>Show all {store.filtered.length} in the table</a>{/if}
    </div>
  {:else}
    {#each groups as g (g.name)}
      <section>
        <h2>{g.name} <span class="num">{g.list.length}</span></h2>
        <ul class="clist">
          {#each g.list as c (c.code)}
            <li>
              <a class:zero={!c.n} {...store.link({ country: c.code, source: "" })}>
                <LevelDot tier={c.tier} size={10} /><span class="nm" title={store.placeName(c.code)}>{store.placeName(c.code)}</span><span class="n num">{c.n}</span>
              </a>
            </li>
          {/each}
        </ul>
      </section>
    {/each}
    {#if !groups.length}<p class="empty">No country has a source under these filters.</p>{/if}
  {/if}
</div>

<style>
  .overview { display: grid; grid-template-columns: minmax(0, 1fr); gap: 18px; }
  header { display: grid; gap: 8px; }
  h1 { font-size: 1.5rem; letter-spacing: -0.02em; line-height: 1.2; }
  .lead { font-size: 0.9375rem; color: var(--ink-2); line-height: 1.55; }
  .lead strong { color: var(--ink); font-weight: 600; }
  .stats { display: flex; flex-wrap: wrap; gap: 2px 0; margin-top: 2px; padding-top: 8px; border-top: 1px solid var(--line);
    font-size: 0.8125rem; color: var(--ink-2); }
  .stats > *:not(:last-child)::after { content: "·"; margin: 0 7px; color: var(--ink-3); }
  .stats b { color: var(--ink); font-weight: 600; }
  .dates { display: flex; flex-wrap: wrap; gap: 2px 0; margin-top: -4px; font-size: 0.8125rem; color: var(--ink-3); }
  .dates > *:not(:last-child)::after { content: "·"; margin: 0 7px; }
  .lnk { border: 0; background: none; padding: 0; color: var(--accent-ink); font-weight: 500; text-decoration: underline; text-underline-offset: 0.18em; text-decoration-thickness: 1px; }
  .lnk:hover { text-decoration-thickness: 2px; }
  .places { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
  .places a { text-decoration: none; }
  .places a { display: grid; grid-template-columns: 10px minmax(0, 1fr) 14px; align-items: center; gap: 8px; width: 100%; height: 36px;
    padding: 0 10px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); text-align: left; font-size: 0.875rem; color: var(--ink-2); }
  .places a:hover { border-color: var(--line-strong); color: var(--ink); }
  .places strong { color: var(--ink); font-weight: 600; }
  .places :global(.ic) { color: var(--ink-3); }
  section { display: grid; gap: 6px; }
  h2 { font-size: 0.875rem; font-weight: 600; color: var(--ink-2); display: flex; gap: 6px; align-items: baseline; }
  h2 .num { font-weight: 400; color: var(--ink-3); }
  .clist { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 12px; }
  .clist a { display: grid; grid-template-columns: 10px 1fr auto; align-items: center; gap: 8px; width: 100%;
    padding: 5px 6px; text-align: left; border-radius: var(--radius-sm); font-size: 0.875rem; color: var(--ink); text-decoration: none; }
  .clist a:hover { background: var(--surface-3); }
  .clist a.zero { color: var(--ink-3); }
  .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  @media (max-width: 400px) { .clist { grid-template-columns: minmax(0, 1fr); } }
  .n { font-size: 0.8125rem; color: var(--ink-3); }
  .cards { display: grid; gap: 8px; }
  .more { display: inline-grid; place-items: center; text-decoration: none; color: inherit; height: 36px; border: 1px solid var(--line-strong); border-radius: var(--radius); background: var(--surface); font-weight: 500; }
  .empty { font-size: 0.8125rem; color: var(--ink-3); }
</style>
