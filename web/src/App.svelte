<script lang="ts">
  import { onMount } from "svelte";
  import { load, needFarms, store } from "./lib/store.svelte";
  import About from "./lib/components/About.svelte";
  import ChecksView from "./lib/components/ChecksView.svelte";
  import CompareView from "./lib/components/CompareView.svelte";
  import Panel from "./lib/components/Panel.svelte";
  import SourcesView from "./lib/components/SourcesView.svelte";
  import TopBar from "./lib/components/TopBar.svelte";

  // The map library is the heaviest part, so it loads only when the map is shown, after the
  // panel can be used.
  let mapLoad: Promise<typeof import("./lib/components/MapView.svelte")> | undefined;
  let mapView = $derived(store.view === "map" ? (mapLoad ??= import("./lib/components/MapView.svelte")) : undefined);

  onMount(() => {
    store.readURL();
    load();
    const pop = () => store.readURL();
    addEventListener("popstate", pop);
    return () => removeEventListener("popstate", pop);
  });

  // The farm points load only once the map (or a country or source on it) is shown.
  $effect(() => { if (store.cat && store.view === "map") needFarms(); });

  // Filters and search update the address in place, so a filtered view can be shared.
  $effect(() => {
    void [store.level, store.step, store.reuse, store.cap, store.status, store.review, store.region, store.q];
    if (store.cat) history.replaceState(null, "", store.url());
  });

  $effect(() => {
    const s = store.source ? store.byId.get(store.source) : undefined;
    if (!store.cat) return;
    const c = store.country ? store.placeName(store.country) : "";
    const view = { map: "", sources: "Sources", checks: "Checks", about: "About", compare: "Compare sources" }[store.view];
    document.title = [s?.name, c, s || c ? "" : view, "Wind Generation Sources"].filter(Boolean).join(" · ");
  });
</script>

<a class="skip" href="#main">Skip to content</a>
<TopBar />
<main id="main" tabindex="-1" class="stage" data-view={store.view}>
  {#if store.error}
    <p class="fatal">The catalogue could not be loaded ({store.error}). Reload the page, or download <a href="./data/catalogue.csv">catalogue.csv</a> directly.</p>
  {:else if !store.cat}
    <p class="loading">Loading the catalogue.</p>
  {:else if store.view === "map"}
    <div class="mapview" data-depth={store.source || store.country ? "detail" : "top"}><Panel />
      {#await mapView!}<div class="map-wrap"></div>{:then m}<m.default />{:catch}<p class="loading">The map could not load. The country list and the Sources table still work.</p>{/await}
    </div>
  {:else if store.view === "sources"}
    <SourcesView />
  {:else if store.view === "checks"}
    <ChecksView />
  {:else if store.view === "compare"}
    <CompareView />
  {:else}
    <About />
  {/if}
</main>

<style>
  .stage { height: calc(100dvh - var(--top)); min-height: 0; }
  .mapview { display: grid; grid-template-columns: var(--panel-w) minmax(0, 1fr); height: 100%; min-height: 0; }
  .fatal, .loading { padding: 24px; color: var(--ink-2); }
  @media (max-width: 1100px) { .mapview { grid-template-columns: 380px minmax(0, 1fr); } }
  @media (max-width: 819px) {
    .stage[data-view="map"] { height: auto; }
    .mapview { display: flex; flex-direction: column-reverse; height: auto; }
    .mapview :global(.map-wrap) { height: 40vh; min-height: 280px; }
    /* On a country or source page the reading comes first; the map shrinks to a strip for context. */
    .mapview[data-depth="detail"] :global(.map-wrap) { height: 26vh; min-height: 190px; }
    .mapview :global(.panel) { overflow: visible; }
  }
</style>
