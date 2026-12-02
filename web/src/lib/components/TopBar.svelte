<script lang="ts">
  import { REPO, store, type View } from "../store.svelte";
  import Icon from "./Icon.svelte";

  const TABS: [View, string][] = [["map", "Map"], ["sources", "Sources"], ["checks", "Checks"], ["about", "About"]];
</script>

<header class="bar">
  <a class="brand" {...store.link({ view: "map", country: "", source: "" })}>
    <img src="./favicon.svg" alt="" width="24" height="24" /><span>Wind Generation Sources</span>
  </a>
  <nav aria-label="Views">
    {#each TABS as [v, label] (v)}
      {@const on = store.view === v || (v === "sources" && store.view === "compare")}
      <a class:on aria-current={on ? "page" : undefined}
        {...store.link({ view: v, source: v === "map" || v === "sources" ? store.source : "" })}>{label}</a>
    {/each}
  </nav>
  <div class="act">
    <a href="./data/catalogue.csv" download class="btn" aria-label="Download the catalogue as CSV"><Icon name="download" /><span>CSV</span></a>
    <a href="./data/catalogue.json" class="btn" aria-label="The catalogue as JSON"><Icon name="code" /><span>JSON</span></a>
    <a href={REPO} class="btn gh" target="_blank" rel="noopener"><span>GitHub</span></a>
  </div>
</header>

<style>
  .bar { height: var(--top); display: flex; align-items: center; gap: 20px; padding: 0 16px; background: var(--surface); border-bottom: 1px solid var(--line); position: relative; z-index: 10; }
  .brand { color: inherit; text-decoration: none; display: inline-flex; align-items: center; gap: 10px; border: 0; background: none; padding: 0; font-weight: 650; font-size: 15px; letter-spacing: -0.01em; white-space: nowrap; }
  .brand img { border-radius: 6px; }
  nav { display: flex; gap: 2px; height: 100%; }
  nav a { position: relative; display: inline-flex; align-items: center; height: 100%; padding: 0 12px; font-size: 14px; font-weight: 500; color: var(--ink-2); text-decoration: none; }
  nav a:hover { color: var(--ink); }
  nav a.on { color: var(--ink); }
  nav a.on::after { content: ""; position: absolute; left: 10px; right: 10px; bottom: -1px; height: 2px; background: var(--accent); border-radius: 2px 2px 0 0; }
  .act { margin-left: auto; display: flex; gap: 4px; align-items: center; }
  .btn { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 10px; border: 0; border-radius: var(--radius-sm); background: none; color: var(--ink-2); font-size: 13px; font-weight: 500; text-decoration: none; }
  .btn:hover { background: var(--surface-3); color: var(--ink); }
  @media (max-width: 900px) { .act .btn:not(.gh) span { display: none; } }
  /* Phones: name and downloads on the first row, the four views on the second. */
  @media (max-width: 640px) {
    .bar { display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-rows: 48px 40px;
      grid-template-areas: "brand act" "nav nav"; gap: 0 8px; padding: 0 6px 0 12px; }
    .brand { grid-area: brand; min-width: 0; font-size: 14.5px; }
    .brand span { overflow: hidden; text-overflow: ellipsis; }
    .act { grid-area: act; margin: 0; }
    .act a.btn { display: inline-flex; width: 40px; height: 40px; padding: 0; justify-content: center; }
    .act a.gh { width: auto; padding: 0 8px; }
    nav { grid-area: nav; margin: 0 -6px 0 -12px; padding: 0 4px; border-top: 1px solid var(--line); }
    nav a { flex: 1; justify-content: center; padding: 0 6px; font-size: 13.5px; }
  }
  /* Below 400px the name needs the room; the About page links to the repository. */
  @media (max-width: 400px) { .act a.gh { display: none; } }
</style>
