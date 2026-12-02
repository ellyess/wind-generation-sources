<script lang="ts">
  import { tick } from "svelte";
  import { CONTINENTS, LEVELS, store } from "../store.svelte";
  import { TEXT, TIER, TIER_TEXT } from "../text";
  import { downloadCSV, downloadJSON } from "../export";
  import Icon from "./Icon.svelte";
  // Each search re-filters the map and lists, so wait for a pause in typing.
  let typing: ReturnType<typeof setTimeout> | undefined;
  const typed = (v: string) => { clearTimeout(typing); typing = setTimeout(() => store.set("q", v), v ? 150 : 0); };

  let { wide = false }: { wide?: boolean } = $props();
  // A single level gets its own option only when its map group holds more than one level;
  // "Turbine" and "National total" would repeat the group.
  let levels = $derived(LEVELS.filter((l) => store.sources.some((s) => s.level === l)
    && LEVELS.filter((m) => TIER[m] === TIER[l]).length > 1));
  let n = $derived(store.country ? store.shown.length : store.filtered.length);
  let total = $derived(store.country ? store.sources.filter((s) => s.countries.includes(store.country)).length : store.sources.length);

  // The full downloads on About hold every source; these hold only the ones the filters kept.
  let failed = $state(false);
  const ids = () => new Set((store.country ? store.shown : store.filtered).map((s) => s.id));
  async function getCSV() {
    failed = false;
    try { await downloadCSV(ids()); } catch { failed = true; }
  }
  const getJSON = () => { if (store.cat) downloadJSON(store.cat, ids()); };

  // The three questions a modeller asks first stay in view; the rest fold behind "More filters".
  const STEP_TEXT: Record<string, string> = {
    "15min": "15 minutes or finer", hourly: "Hourly or finer", daily: "Daily or finer", monthly: "Monthly or finer",
  };
  const REUSE_OPTS = ["non-commercial-only", "link-only", "permission-required", "prohibited", "unclear"];
  const CAP_TEXT: Record<string, string> = { included: "In the same dataset", any: "In this or a separate dataset" };
  const REVIEW_TEXT: Record<string, string> = { reviewed: "Yes", unreviewed: "Not yet" };
  const MORE = ["region", "cap", "status", "review"] as const;
  type Key = "q" | "level" | "step" | "reuse" | (typeof MORE)[number];

  let moreSet = $derived(MORE.filter((k) => store[k] !== "").length);
  let moreOpen = $state(false);
  // A link that arrives with a folded filter set opens the fold, so the set filter is visible.
  $effect(() => { if (moreSet) moreOpen = true; });
  // On phones every menu folds behind one button, so the list starts near the top of the screen.
  let open = $state(false);
  let picked = $derived(store.activeFilters - (store.q ? 1 : 0));

  function valueText(k: Key, v: string): string {
    switch (k) {
      case "level": return v.startsWith("tier:") ? TIER_TEXT[Number(v.slice(5))] : `${TEXT.level[v] ?? v} only`;
      case "step": return STEP_TEXT[v] ?? v;
      case "reuse": return v === "open" ? "Allowed" : TEXT.reuse[v] ?? v;
      case "cap": return CAP_TEXT[v] ?? v;
      case "status": return TEXT.status[v] ?? v;
      case "review": return REVIEW_TEXT[v] ?? v;
      default: return v;
    }
  }
  const LABEL: Record<Key, string> = {
    q: "Search", level: "Level", step: "Time step", reuse: "Re-hosting", region: "Continent",
    cap: "Capacity figures", status: "Status", review: "Checked by hand",
  };
  const ORDER: Key[] = ["q", "level", "step", "reuse", "region", "cap", "status", "review"];
  let chips = $derived(ORDER.filter((k) => store[k] !== "").map((k) => ({
    k, text: k === "q" ? `“${store.q}”` : valueText(k, store[k]),
  })));
  let chipList = $state<HTMLUListElement>();
  // The removed chip takes keyboard focus with it; hand focus to the next chip, or to the search box.
  async function drop(k: Key, i: number) {
    store.set(k, "");
    const search = document.querySelector<HTMLInputElement>('input[type="search"]');
    if (k === "q" && search) search.value = "";
    await tick();
    const left = chipList?.querySelectorAll<HTMLButtonElement>("button");
    (left?.length ? left[Math.min(i, left.length - 1)] : search)?.focus();
  }
</script>

<div class="filters" class:wide role="search" aria-label="Filter sources">
  <label class="search">
    <Icon name="search" />
    <span class="visually-hidden">Search</span>
    <input type="search" placeholder="Search countries, publishers, traps" autocomplete="off" spellcheck="false"
      value={store.q} oninput={(e) => typed(e.currentTarget.value)} />
  </label>
  <button type="button" class="ftoggle" aria-expanded={open} aria-controls="filter-menus" onclick={() => (open = !open)}>
    <Icon name="chev" size={14} />Filters{picked ? ` · ${picked}` : ""}
  </button>
  <div class="menus" id="filter-menus" class:open>
    <div class="sel">
      <label><span>Level</span>
        <select value={store.level} onchange={(e) => store.set("level", e.currentTarget.value)}>
          <option value="">Any level</option>
          <optgroup label="As on the map">{#each [1, 2, 3, 4] as t (t)}<option value="tier:{t}">{TIER_TEXT[t]}</option>{/each}</optgroup>
          {#if levels.length}<optgroup label="One level only">{#each levels as l (l)}<option value={l}>{TEXT.level[l]} only</option>{/each}</optgroup>{/if}
        </select></label>
      <label><span>Time step</span>
        <select value={store.step} onchange={(e) => store.set("step", e.currentTarget.value)}>
          <option value="">Any step</option>
          {#each Object.entries(STEP_TEXT) as [k, v] (k)}<option value={k}>{v}</option>{/each}
        </select></label>
      <label><span>Re-hosting</span>
        <select value={store.reuse} onchange={(e) => store.set("reuse", e.currentTarget.value)}>
          <option value="">Any</option>
          <option value="open">Allowed, with or without credit</option>
          {#each REUSE_OPTS as k (k)}<option value={k}>{TEXT.reuse[k]}</option>{/each}
        </select></label>
      <button type="button" class="more-btn" aria-expanded={moreOpen} aria-controls="more-filters" onclick={() => (moreOpen = !moreOpen)}>
        <Icon name="chev" size={14} />More filters{moreSet ? ` · ${moreSet}` : ""}
      </button>
    </div>
    <div class="sel more" id="more-filters" hidden={!moreOpen}>
      <label><span>Continent</span>
        <select value={store.region} onchange={(e) => store.set("region", e.currentTarget.value)}>
          <option value="">All continents</option>
          {#each CONTINENTS as c (c)}<option value={c}>{c}</option>{/each}
        </select></label>
      <label><span>Capacity figures</span>
        <select value={store.cap} onchange={(e) => store.set("cap", e.currentTarget.value)}>
          <option value="">Not needed</option>
          {#each Object.entries(CAP_TEXT) as [k, v] (k)}<option value={k}>{v}</option>{/each}
        </select></label>
      <label><span>Status</span>
        <select value={store.status} onchange={(e) => store.set("status", e.currentTarget.value)}>
          <option value="">Any status</option>
          {#each Object.entries(TEXT.status) as [k, v] (k)}<option value={k}>{v}</option>{/each}
        </select></label>
      <label><span>Checked by hand</span>
        <select value={store.review} onchange={(e) => store.set("review", e.currentTarget.value)}>
          <option value="">Either</option>
          {#each Object.entries(REVIEW_TEXT) as [k, v] (k)}<option value={k}>{v}</option>{/each}
        </select></label>
    </div>
  </div>
  {#if chips.length}
    <ul class="chips" aria-label="Applied filters" bind:this={chipList}>
      {#each chips as c, i (c.k)}
        <li><button type="button" onclick={() => drop(c.k, i)} aria-label="Remove {LABEL[c.k]}: {c.text}">
          <span class="ck">{LABEL[c.k]}:</span> {c.text}<Icon name="close" size={12} />
        </button></li>
      {/each}
    </ul>
  {/if}
  <p class="count" aria-live="polite">
    <span class="num"><b>{n}</b> {n === total ? `source${n === 1 ? "" : "s"}` : `of ${total} sources`}</span>
    {#if chips.length > 1}<button type="button" class="clear" onclick={() => store.clearFilters()}>Clear all</button>{/if}
  </p>
  {#if n !== total && n > 0}
    <p class="dl">Download these {n}:
      <button type="button" onclick={getCSV}>CSV</button><span aria-hidden="true">·</span><button type="button" onclick={getJSON}>JSON</button>
      {#if failed}<span class="err" role="alert">The CSV could not be fetched. Try again, or use the full download on About.</span>{/if}
    </p>
  {/if}
</div>

<style>
  .filters { display: grid; gap: 10px; }
  .search { position: relative; display: block; }
  .search :global(.ic) { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); color: var(--ink-3); pointer-events: none; }
  input {
    width: 100%; height: 38px; padding: 0 12px 0 34px; border: 1px solid var(--control); border-radius: var(--radius);
    background: var(--surface); font-size: 0.9375rem;
  }
  input::placeholder { color: var(--ink-3); }
  input:focus { outline: 2px solid var(--focus); outline-offset: -1px; border-color: transparent; }
  .menus { display: grid; gap: 8px; }
  .sel { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; align-items: end; }
  .sel.more { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .sel.more[hidden] { display: none; }
  .wide .sel:not(.more) { grid-template-columns: repeat(3, minmax(0, 12rem)) auto; }
  .wide .sel.more { grid-template-columns: repeat(4, minmax(0, 12rem)); }
  .more-btn { grid-column: 1 / -1; justify-self: start; display: inline-flex; align-items: center; gap: 4px; height: 28px;
    padding: 0 8px 0 4px; border: 0; border-radius: var(--radius-sm); background: none; font-size: 0.8125rem; font-weight: 500; color: var(--accent-ink); }
  .wide .more-btn { grid-column: auto; height: 32px; }
  .more-btn:hover { background: var(--accent-wash); }
  .more-btn :global(.ic) { transition: transform 120ms ease; }
  .more-btn[aria-expanded="true"] :global(.ic) { transform: rotate(90deg); }
  label { display: grid; gap: 2px; min-width: 0; }
  label > span { font-size: 0.75rem; font-weight: 500; color: var(--ink-3); }
  select {
    width: 100%; height: 32px; padding: 0 26px 0 8px; border: 1px solid var(--control); border-radius: var(--radius-sm);
    background: var(--surface) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='m4.5 6.5 3.5 3.5 3.5-3.5' fill='none' stroke='%23a6a8a7' stroke-width='1.5' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat right 6px center / 14px;
    appearance: none; font-size: 0.875rem; text-overflow: ellipsis;
  }
  select:hover { border-color: var(--ink-3); }
  .chips { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
  .chips button { display: inline-flex; align-items: center; gap: 5px; min-height: 26px; padding: 2px 6px 2px 9px; max-width: 100%;
    border: 1px solid var(--control); border-radius: 13px; background: var(--surface); font-size: 0.8125rem; color: var(--ink);
    text-align: left; overflow-wrap: anywhere; }
  .chips button:hover { border-color: var(--ink-3); background: var(--surface-3); }
  .chips .ck { color: var(--ink-3); }
  .chips :global(.ic) { color: var(--ink-3); }
  .count { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 0.875rem; color: var(--ink-2); min-height: 26px; }
  .count b { color: var(--ink); font-weight: 600; }
  .clear { border: 0; background: none; padding: 2px 6px; color: var(--accent-ink); font-weight: 500; font-size: 0.875rem; border-radius: var(--radius-sm); }
  .clear:hover { background: var(--accent-wash); }
  .dl { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 4px; margin-top: -6px; font-size: 0.8125rem; color: var(--ink-3); }
  .dl button { min-height: 24px; padding: 0 4px; border: 0; border-radius: var(--radius-sm); background: none;
    font-size: 0.8125rem; font-weight: 500; color: var(--accent-ink); text-decoration: underline; text-underline-offset: 2px; }
  .dl button:hover { background: var(--accent-wash); }
  .dl .err { flex-basis: 100%; color: var(--ink-2); }
  @media (max-width: 420px) {
    .sel:not(.more), .wide .sel:not(.more) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .wide .sel.more { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .ftoggle { display: none; }
  @media (max-width: 819px) {
    .ftoggle { display: inline-flex; align-items: center; gap: 4px; justify-self: start; height: 32px; padding: 0 10px 0 6px;
      border: 1px solid var(--control); border-radius: var(--radius-sm); background: var(--surface); font-size: 0.875rem; font-weight: 500; color: var(--ink-2); }
    .ftoggle :global(.ic) { transition: transform 120ms ease; }
    .ftoggle[aria-expanded="true"] :global(.ic) { transform: rotate(90deg); }
    .menus:not(.open) { display: none; }
  }
</style>
