<script lang="ts">
  import { hasLive } from "../live";
  import { REPO, store, type Indexed } from "../store.svelte";
  import { BAND_TEXT, STAMP, STALE_AFTER, TEXT, VALUE, areaText, catalogueCite, coverageText, creditIsRule, creditText, dateText, daysSince, plural, twh, zoneText } from "../text";
  import CopyButton from "./CopyButton.svelte";
  import Ext from "./Ext.svelte";
  import FarmTable from "./FarmTable.svelte";
  import Icon from "./Icon.svelte";
  import LevelDot from "./LevelDot.svelte";
  import LiveChart from "./LiveChart.svelte";
  import Snippet from "./Snippet.svelte";
  import Verdict from "./Verdict.svelte";

  let { s, heading = "h1" }: { s: Indexed; heading?: "h1" | "h2" } = $props();
  let traps = $derived(s.traps ?? []);
  let links = $derived(store.checks.links?.entries[s.id]);
  let agr = $derived(store.checks.agreement);
  let comps = $derived.by(() => {
    if (!agr) return [];
    const out: { iso: string; twh: number; ratio?: number; band?: string; ref: string; refTwh: number }[] = [];
    for (const [iso, c] of Object.entries(agr.countries)) {
      const ref = c.values.find((v) => v.source === c.reference.source);
      for (const v of c.values) if (v.source === s.id && v.source !== c.reference.source && ref)
        out.push({ iso, twh: v.twh, ratio: v.ratio, band: v.band, ref: c.reference.name, refTwh: ref.twh });
    }
    return out;
  });
  let asRef = $derived(agr ? Object.values(agr.countries).filter((c) => c.reference.source === s.id).length : 0);
  let step = $derived(agr?.steps.find((x) => x.source === s.id));
  let farmRows = $derived.by(() => {
    const out: number[] = [];
    (store.farms?.farms ?? []).forEach((f, i) => { if (f.entry === s.id) out.push(i); });
    return out;
  });
  let entryLink = $derived(`${location.origin}${location.pathname}?source=${encodeURIComponent(s.id)}`);
  const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
  const yesNo = (v?: boolean) => (v == null ? "" : v ? "Yes" : "No");
  let allOpen = $state(false);
  // A checked entry can still carry traps or time-stamp notes an automated pass added later.
  let unrevTraps = $derived(traps.filter((t) => t.reviewed === false).length);
  let unrevConv = $derived(s.conventions?.reviewed === false);
  let exceptText = $derived(s.reviewed === false ? "" : [unrevTraps ? plural(unrevTraps, "trap") : "",
    unrevConv ? "the time-stamp notes" : ""].filter(Boolean).join(" and "));
  // Section headings sit one level below the page title, whichever level that is.
  let sec = $derived<"h2" | "h3">(heading === "h1" ? "h2" : "h3");
  // "Can I publish a copy?" answered in words first; the terms and the credit line follow.
  // The verdict is about re-hosting only, so the heading says so; using the data is a separate question.
  const REUSE_ANSWER: Record<string, string> = {
    allowed: "Yes. You may publish a copy of the data.",
    "allowed-with-attribution": "Yes, if you credit the publisher.",
    "non-commercial-only": "Only for non-commercial use.",
    "link-only": "No copies. Link to the publisher instead.",
    "permission-required": "Only with the publisher's permission.",
    prohibited: "No. The terms do not allow copies.",
  };
  let reuseAnswer = $derived(REUSE_ANSWER[s.licence.redistribution]
    ?? (s.licence.verified ? "Unclear. The terms were read but do not settle it." : "Unclear. The terms have not been read yet."));
  // A country name alone can overstate the reach (Elexon covers Great Britain, not the UK), so
  // when the entry records a narrower area it leads, across the full width of the grid.
  let narrowed = $derived(!!s.area && s.countries.length <= 3);
  // In-page index: the source page runs long, so each section is one tap away.
  let toc = $derived([
    ["sd-licence", "Re-hosting"],
    ["sd-traps", "Known traps"],
    ...(hasLive(s.id) ? [["sd-live", "Live chart"]] : []),
    ...(s.conventions ? [["sd-reading", "Time stamps"]] : []),
    ...(s.snippet ? [["sd-python", "Python"]] : []),
    ["sd-access", "Access"], ["sd-data", "Fields"], ["sd-checks", "Checks"], ["sd-cite", "Cite"],
  ] as [string, string][]);
  let root: HTMLElement;
  function jump(id: string) {
    const el = root?.querySelector<HTMLElement>(`#${id}`);
    if (!el) return;
    el.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    // Move focus too, so the next Tab continues inside the section.
    el.tabIndex = -1;
    el.focus({ preventScroll: true });
  }
  /** Split prose into text and bare URLs, so pasted evidence links become real links. */
  function linkify(text: string): { text: string; url?: string }[] {
    const out: { text: string; url?: string }[] = [];
    let last = 0;
    for (const m of text.matchAll(/https?:\/\/[^\s"<>]+/g)) {
      let url = m[0].replace(/[.,;:)\]]+$/, "");
      if (m.index > last) out.push({ text: text.slice(last, m.index) });
      out.push({ text: url, url });
      last = m.index + url.length;
    }
    if (last < text.length) out.push({ text: text.slice(last) });
    return out;
  }
  // Cite the publisher's data, with the day you read it; the catalogue entry is how you found it.
  const today = new Date().toISOString().slice(0, 10);
  let citeData = $derived(`${s.publisher}. ${s.name} [Data set]. ${s.access.url} (accessed ${today}).`);
  let citeEntry = $derived(catalogueCite((store.cat?.generated ?? today).slice(0, 4), `Entry ${s.id}. ${entryLink}`));
  const tex = (t: string) => t.replace(/([&%$#_])/g, "\\$1");
  let bib = $derived([`@misc{${s.id.replace(/[^A-Za-z0-9]+/g, "_")},`, `  author       = {{${tex(s.publisher)}}},`, `  title        = {${tex(s.name)}},`,
    `  howpublished = {\\url{${s.access.url}}},`, `  note         = {Data set. Accessed ${today}},`, "}"].join("\n"));
  // A pre-filled issue, so a reader can report a fault without knowing the repository's layout.
  let report = $derived(`${REPO}/issues/new?${new URLSearchParams({
    title: `Problem with ${s.id}`,
    body: `Entry: ${s.id}\nPage: ${entryLink}\n\nWhat is wrong? (for example a broken link, a changed licence, a wrong time step or a missing trap)\n\n\nEvidence (a link to the publisher's page that shows it):\n`,
  })}`);
  let notCross = $derived(s.access.key_required ? "this source needs an access key" : s.access.method === "api" ? "no reader has been written for its API yet" : "it cannot be read by machine yet");
</script>

<article class="detail" bind:this={root}>
  <header>
    <svelte:element this={heading} class="title">{s.name}</svelte:element>
    <p class="pub">{s.publisher}{s.publisher_role ? `, ${TEXT.role[s.publisher_role]?.toLowerCase() ?? s.publisher_role}` : ""}</p>
    <p class="id"><code>{s.id}</code>
      {#if s.status !== "active"}<span class="tag">{TEXT.status[s.status]}</span>{/if}
      {#if s.reviewed !== false}<span class="tag rev"><Icon name="check" size={12} />Checked by hand</span>{/if}</p>
  </header>

  {#if exceptText}
    <p class="note"><strong>Checked by hand, except {exceptText}.</strong> An automated research pass added those later; confirm them at the publisher before relying on them.</p>
  {/if}
  {#if s.reviewed === false}
    <p class="note"><strong>Not yet checked by hand.</strong> Compiled automatically from the publisher's pages. Confirm the details there before relying on them.</p>
  {/if}

  <div class="use">
    <div class="actions">
      <a class="primary" href={s.access.url} target="_blank" rel="noopener">Open at the publisher<Icon name="out" size={14} /></a>
      <CopyButton text={s.access.url} what="access URL" label="Copy data URL" />
      <CopyButton text={entryLink} what="link to this entry" label="Copy entry link" />
    </div>
  </div>

  <dl class="facts" aria-label="At a glance">
    {#if narrowed}<div class="span"><dt>Area</dt><dd>{s.area}<span class="in">{s.countries.length === 1 ? "Country" : "Countries"}: {areaText(s.countries, store.placeName)}</span></dd></div>{/if}
    <div><dt>Finest level</dt><dd class="lvl"><LevelDot tier={s._tier} size={10} />{TEXT.level[s.level]}</dd></div>
    <div><dt>Time step</dt><dd>{TEXT.step[s.resolution]}</dd></div>
    <div><dt>Data covers</dt><dd class="num">{coverageText(s.coverage)}</dd></div>
    {#if !narrowed}<div><dt>Countries</dt><dd>{areaText(s.countries, store.placeName)}</dd></div>{/if}
    <div><dt>Measure</dt><dd>{TEXT.measure[s.measure]}</dd></div>
    <div><dt>Access</dt><dd>{TEXT.method[s.access.method]}{s.access.key_required ? ", access key needed" : ", no key needed"}</dd></div>
    <div><dt>Known traps</dt><dd>{#if traps.length}<button type="button" class="lnk" onclick={() => jump("sd-traps")}>{traps.length}</button>{#if unrevTraps && s.reviewed !== false}<span class="sub">, {unrevTraps} not yet checked by hand</span>{/if}{:else}None recorded{/if}</dd></div>
    <div class:span={narrowed}><dt>Entry last checked</dt><dd class="num">{dateText(s.last_checked)}</dd></div>
  </dl>

  <section id="sd-licence" class="reuse">
    <svelte:element this={sec}>Can I publish a copy?</svelte:element>
    <p class="answer"><Verdict value={s.licence.redistribution} /><span>{reuseAnswer}</span></p>
    <p class="terms">Terms: {#if s.licence.url}<Ext href={s.licence.url} label={s.licence.name} />{:else}{s.licence.name}{/if}{#if s.licence.spdx}<span class="sub">{" · "}{s.licence.spdx}</span>{/if}<span class="sub">{" · "}{s.licence.verified ? `read on the publisher's page${s.licence.read ? ` on ${dateText(s.licence.read)}` : ""}` : "not yet read"}</span></p>
    {#if s.licence.attribution && creditIsRule(s.licence.attribution)}<p class="credit"><span class="sub">How to credit:</span> {creditText(s.licence.attribution)}</p>
    {:else if s.licence.attribution}<p class="credit"><span class="sub">Credit:</span> <q>{creditText(s.licence.attribution)}</q><CopyButton text={creditText(s.licence.attribution)} what="credit line" /></p>{/if}
    {#if s.licence.note}<details class="lnote"><summary>What the terms say</summary><p>{s.licence.note}</p></details>{/if}
    <p class="disclaim">This is about re-hosting: publishing a copy of the data. Using the data in your own analysis is a separate question that the same terms settle. A reading of the publisher's terms, not legal advice.</p>
  </section>

  <nav class="toc" aria-label="On this page">
    {#each toc as [id, label] (id)}<button type="button" onclick={() => jump(id)}>{label}</button>{/each}
  </nav>

  <section id="sd-traps">
    <div class="sec-head">
      <svelte:element this={sec}>Known traps <span class="count num">{traps.length}</span></svelte:element>
      {#if traps.length > 1}<button type="button" class="lnk-btn" onclick={() => (allOpen = !allOpen)}>{allOpen ? "Collapse all" : "Expand all"}</button>{/if}
    </div>
    {#if traps.length}
      <ol class="traps">
        {#each traps as t, i (i)}
          <li>
            <details open={allOpen}>
              <summary><span class="tn num" aria-hidden="true">{i + 1}</span><span class="ts">{t.summary}{#if t.reviewed === false && s.reviewed !== false}{" "}<span class="tag pend">Not yet checked by hand</span>{/if}</span><Icon name="chev" size={14} /></summary>
              <div class="tb">
                {#if t.detail}<p class="td">{#each linkify(t.detail) as part, j (j)}{#if part.url}<Ext href={part.url} />{:else}{part.text}{/if}{/each}</p>{/if}
                <p class="te">Evidence: <Ext href={t.evidence} />{#if t.found}<span class="sub">{" · "}found {dateText(t.found)}</span>{/if}</p>
              </div>
            </details>
          </li>
        {/each}
      </ol>
    {:else}
      <p class="muted">No traps recorded yet. That does not mean there are none.</p>
    {/if}
  </section>

  {#if hasLive(s.id)}
    <section id="sd-live"><LiveChart id={s.id} /></section>
  {/if}

  {#if s.conventions}
    {@const c = s.conventions}
    <section id="sd-reading">
      <svelte:element this={sec}>Time stamps and units</svelte:element>
      {#if c.reviewed === false && s.reviewed !== false}<p class="sub">Not yet checked by hand.</p>{/if}
      <dl class="kv">
        <div><dt>Time zone</dt><dd class:unk={c.timezone === "unknown" && !c.observed}>
          {#if c.timezone === "unknown" && c.observed}Not stated by the publisher. The data follow {zoneText(c.observed.timezone)}{" "}(<Ext href={c.observed.evidence} label="evidence" />).
          {:else}{zoneText(c.timezone)}{/if}</dd></div>
        <div><dt>Time stamp</dt><dd class:unk={c.timestamp === "unknown"}>{cap(STAMP[c.timestamp] ?? c.timestamp)}</dd></div>
        <div><dt>Values</dt><dd class:unk={c.value === "unknown" && c.unit === "unknown"}>{c.unit === "unknown" && c.value === "unknown" ? "Unit and type of value (mean, total or instantaneous) not stated" : `${c.unit === "unknown" ? "Unit not stated" : c.unit}, ${VALUE[c.value] ?? c.value}`}</dd></div>
        <div><dt>Stated in</dt><dd><Ext href={c.evidence} /></dd></div>
      </dl>
      {#if c.note}<p class="conv-note">{#each linkify(c.note) as part, j (j)}{#if part.url}<Ext href={part.url} />{:else}{part.text}{/if}{/each}</p>{/if}
    </section>
  {/if}

  {#if s.snippet}<div id="sd-python" class="anchor"><Snippet id={s.id} level={sec} /></div>{/if}

  <section id="sd-access">
    <svelte:element this={sec}>Access</svelte:element>
    <dl class="kv">
      <div><dt>Where</dt><dd><Ext href={s.access.url} /></dd></div>
      {#if s.access.docs}<div><dt>Documentation</dt><dd><Ext href={s.access.docs} /></dd></div>{/if}
      {#if s.access.registration != null}<div><dt>Registration</dt><dd>{yesNo(s.access.registration)}</dd></div>{/if}
      {#if s.access.formats?.length}<div><dt>Formats</dt><dd>{s.access.formats.join(", ").toUpperCase()}</dd></div>{/if}
      {#if s.access.languages?.length}<div><dt>Languages</dt><dd>{s.access.languages.join(", ")}</dd></div>{/if}
      {#if s.tools?.length}<div><dt>Readers</dt><dd>{#each s.tools as t, i (t.url)}{i ? ", " : ""}<Ext href={t.url} label={t.name} />{t.language ? ` (${t.language})` : ""}{/each}</dd></div>{/if}
    </dl>
  </section>

  <section id="sd-data">
    <svelte:element this={sec}>Fields and coverage</svelte:element>
    <dl class="kv">
      <div><dt>Measure</dt><dd>{TEXT.measure[s.measure]}</dd></div>
      <div><dt>Level</dt><dd>{TEXT.levelLong[s.level]}</dd></div>
      <div><dt>Technology</dt><dd>{TEXT.technology[s.technology]}</dd></div>
      {#if s.coverage.update}<div><dt>Updates</dt><dd>{s.coverage.update}</dd></div>{/if}
      {#if s.area}<div><dt>Area</dt><dd>{s.area}</dd></div>{/if}
      {#if s.countries.length > 3}<div><dt>Countries</dt><dd class="codes">{s.countries.join(" ")}</dd></div>{/if}
      <div><dt>Capacity</dt><dd>{TEXT.presence[s.capacity]}</dd></div>
      <div><dt>Coordinates</dt><dd>{TEXT.presence[s.coordinates]}</dd></div>
      <div><dt>Curtailment</dt><dd>{TEXT.curtailment[s.curtailment ?? "unknown"]}</dd></div>
    </dl>
  </section>

  <!-- Rows fly the map to a farm, so the table shows only beside the map. -->
  {#if store.view === "map" && farmRows.length}<FarmTable rows={farmRows} level={sec} />{/if}

  <section id="sd-checks">
    <svelte:element this={sec}>Checks</svelte:element>
    <dl class="kv">
      <div><dt>Checked by hand</dt><dd>{s.reviewed === false ? "Not yet" : exceptText ? `Yes, except ${exceptText}` : "Yes"}</dd></div>
      <div><dt>Links</dt><dd>
        {#if links}
          {links.ok} load, {links.broken.length} broken{links.unchecked.length ? `, ${links.unchecked.length} not tested` : ""}<span class="sub">, tested {dateText(store.checks.links?.checked)}</span>{#if daysSince(store.checks.links?.checked) > STALE_AFTER}<span class="old">, {plural(daysSince(store.checks.links?.checked), "day")} ago, so these may have changed</span>{/if}
          {#each links.broken as b (b.url)}<span class="bad">Broken: <Ext href={b.url} /> ({b.role})</span>{/each}
          {#each links.recheck as b (b.url)}<span class="bad">Now loads, so the trap may be fixed: <Ext href={b.url} /></span>{/each}
          {#if links.unchecked.length}<span class="sub block">Not tested: the site refused automated requests or timed out</span>{/if}
        {:else}Not checked yet{/if}
      </dd></div>
      {#if agr}
        <div><dt>Annual total, {agr.year}</dt><dd>
          {#if comps.length === 1}
            {@const r = comps[0]}
            {twh(r.twh)} TWh, against {r.ref}'s {twh(r.refTwh)} TWh{#if r.ratio != null}: ratio <span class="num">{r.ratio.toFixed(2)}</span>, {BAND_TEXT[r.band ?? "small"].toLowerCase()}{/if}.
          {:else if comps.length > 1}
            Compared for {comps.length} countries: {comps.filter((r) => r.band === "agrees").length} within 15% of the reference.
            {@const off = comps.filter((r) => r.band === "outside" || r.band === "noted")}
            {#if off.length}<span class="block">Further out: {#each off as r, i (r.iso)}{i ? ", " : ""}<a class="lnk" {...store.link({ country: r.iso, source: "" })}>{store.placeName(r.iso)}</a> <span class="num">{r.ratio?.toFixed(2)}</span>{/each}</span>{/if}
          {:else if asRef}
            Used as the reference total for {plural(asRef, "country", "countries")} on the Checks page.
          {:else if agr.failures.some((f) => f.source === s.id)}
            The reader failed on the last run.
          {:else}
            <span class="sub">Not compared, because {notCross}.</span>
          {/if}
        </dd></div>
      {/if}
      {#if step}<div><dt>Time step found</dt><dd>{#if step.agrees}{step.observed_minutes} minutes in the {agr?.year} data, as stated{:else}<span class="bad">The entry states {step.stated_minutes} minutes; the data show {step.observed_minutes}</span>{/if}</dd></div>{/if}
    </dl>
  </section>

  {#if s.notes}
    <section><svelte:element this={sec}>Notes</svelte:element><p class="prose">{#each linkify(s.notes) as part, j (j)}{#if part.url}<Ext href={part.url} />{:else}{part.text}{/if}{/each}</p></section>
  {/if}

  <section id="sd-cite">
    <svelte:element this={sec}>Cite this source</svelte:element>
    <p class="cite-q">The data, with the day you read them:</p>
    <div class="cite"><p>{citeData}</p><CopyButton text={citeData} what="citation of the data" /></div>
    <p class="cite-q">Optionally, the catalogue entry that led you there:</p>
    <div class="cite"><p>{citeEntry}</p><CopyButton text={citeEntry} what="citation of this entry" /></div>
    <details class="lnote"><summary>BibTeX for the data</summary><pre class="bib">{bib}</pre><CopyButton text={bib} what="BibTeX" /></details>
    {#if s.licence.attribution}<p class="cite-q">A citation is not the credit the licence asks for; that is under "Can I publish a copy?".</p>{/if}
  </section>

  <footer>
    <p class="sub">Entry last checked {dateText(s.last_checked)}{s.checked_by ? ` · ${s.checked_by}` : ""}</p>
    <p class="fix"><a href={report} target="_blank" rel="noopener">Report a problem with this source</a>
      <span class="sub">or</span> <a href="{REPO}/edit/main/sources/{s.id}.yaml" target="_blank" rel="noopener">edit the entry on GitHub</a></p>
  </footer>
</article>

<style>
  .detail :global([tabindex="-1"]:focus) { outline: none; }
  .detail { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; overflow-wrap: anywhere; }
  header { display: grid; gap: 4px; }
  .title { font-size: 1.25rem; line-height: 1.3; letter-spacing: -0.011em; }
  .pub { color: var(--ink-2); }
  .id { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .id code { font-size: 0.8125rem; color: var(--ink-3); }
  .lvl { display: flex; align-items: center; gap: 6px; }
  .facts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; margin: 0;
    background: var(--line); border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; }
  .facts div { background: var(--surface); padding: 8px 10px; display: grid; gap: 1px; }
  .facts dt { font-size: 0.75rem; color: var(--ink-3); }
  .facts dd { margin: 0; font-size: 0.875rem; font-weight: 500; }
  .facts .span { grid-column: 1 / -1; }
  .facts .in { display: block; margin-top: 2px; font-size: 0.8125rem; font-weight: 400; color: var(--ink-3); }
  .actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .primary { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: var(--radius-sm);
    background: var(--accent); color: var(--on-accent); font-weight: 600; font-size: 0.875rem; text-decoration: none; }
  .primary:hover { background: var(--accent-ink); }
  .note { margin-top: -8px; padding: 8px 12px; border-radius: var(--radius); background: var(--surface-3);
    font-size: 0.8125rem; color: var(--ink-2); }
  .note strong { color: var(--ink); font-weight: 600; }
  .use { display: grid; gap: 8px; }
  @media (max-width: 420px) {
    .actions { display: grid; grid-template-columns: 1fr 1fr; }
    .primary { grid-column: 1 / -1; justify-content: center; height: 36px; }
    .actions :global(.copy) { height: 32px; justify-content: center; }
  }
  .terms { font-size: 0.875rem; color: var(--ink-2); }
  .credit { font-size: 0.875rem; color: var(--ink-2); }
  .credit q { color: var(--ink); margin-right: 6px; }
  .credit :global(.copy) { vertical-align: middle; }
  .toc { position: sticky; top: var(--toc-top, 0); z-index: 2; display: flex; flex-wrap: wrap; gap: 2px;
    margin: -6px -8px -10px; padding: 8px; background: var(--detail-bg, var(--surface-2)); border-bottom: 1px solid var(--line); }
  .toc button { flex: none; height: 28px; padding: 0 8px; border: 0; border-radius: var(--radius-sm); background: none; font-size: 0.8125rem; font-weight: 500; color: var(--ink-2); }
  .toc button:hover { background: var(--surface-3); color: var(--ink); }
  section, .anchor { scroll-margin-top: 56px; }
  .sec-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .lnk-btn { border: 0; background: none; padding: 2px 6px; border-radius: var(--radius-sm); color: var(--accent-ink); font-size: 0.8125rem; font-weight: 500; }
  .lnk-btn:hover { background: var(--accent-wash); }
  section { display: grid; gap: 8px; }
  section > :is(h2, h3), .sec-head > :is(h2, h3) { font-size: 0.9375rem; display: flex; align-items: center; gap: 8px; }
  .reuse { padding: 12px 14px; gap: 6px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); }
  .answer { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; font-size: 0.9375rem; color: var(--ink); }
  .answer :global(.verdict) { font-weight: 600; }
  .disclaim { font-size: 0.8125rem; color: var(--ink-3); }
  .lnote { font-size: 0.875rem; color: var(--ink-2); }
  .lnote summary { display: inline-flex; padding: 0; font-weight: 500; color: var(--accent-ink); }
  .lnote summary:hover { background: none; text-decoration: underline; }
  .lnote p { margin-top: 4px; max-width: 68ch; }
  .facts .lnk { font-weight: 600; }
  .count { display: inline-grid; place-items: center; min-width: 20px; height: 20px; padding: 0 6px; border-radius: 10px;
    background: var(--surface-3); font-size: 0.8125rem; }
  .traps { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
  .traps li { border-radius: var(--radius); background: var(--surface); border: 1px solid var(--line-strong); }
  summary { display: grid; grid-template-columns: 18px minmax(0, 1fr) 14px; gap: 10px; align-items: start; padding: 10px 12px;
    list-style: none; cursor: pointer; border-radius: var(--radius); }
  summary::-webkit-details-marker { display: none; }
  summary:hover { background: var(--surface-2); }
  summary :global(.ic) { margin-top: 2px; color: var(--ink-3); transition: transform 160ms cubic-bezier(0.2, 0.7, 0.2, 1); }
  details[open] summary :global(.ic) { transform: rotate(90deg); }
  .tn { width: 18px; height: 18px; margin-top: 1px; display: grid; place-items: center; border-radius: 50%;
    background: var(--ink); color: var(--surface); font-size: 0.75rem; font-weight: 700; }
  .ts { font-weight: 600; font-size: 0.875rem; line-height: 1.4; }
  .tb { padding: 0 12px 11px 40px; }
  .td { font-size: 0.875rem; color: var(--ink-2); max-width: 68ch; }
  .te { margin-top: 6px; font-size: 0.8125rem; color: var(--ink-2); }
  .kv { margin: 0; display: grid; border-top: 1px solid var(--line); }
  .kv div { display: grid; grid-template-columns: 9.5rem minmax(0, 1fr); gap: 12px; padding: 7px 0; border-bottom: 1px solid var(--line); }
  .kv dt { font-size: 0.8125rem; color: var(--ink-3); }
  .kv dd { margin: 0; font-size: 0.875rem; overflow-wrap: anywhere; }
  q { font-style: italic; }
  .codes { font-family: var(--mono); font-size: 0.8125rem; line-height: 1.6; }
  .sub { color: var(--ink-3); }
  .block { display: block; margin-top: 2px; }
  .bad { display: block; color: var(--bad); }
  .muted { color: var(--ink-3); font-size: 0.875rem; }
  .prose { font-size: 0.875rem; color: var(--ink-2); max-width: 68ch; }
  .lnk { border: 0; background: none; padding: 0; color: var(--accent-ink); text-decoration: underline; text-underline-offset: 0.18em; }
  .tag { display: inline-flex; align-items: center; padding: 0 6px; height: 18px; border-radius: 9px; background: var(--surface-3); font-size: 0.75rem; font-weight: 500; }
  .tag.rev { gap: 3px; background: none; border: 1px solid var(--line-strong); color: var(--ink-2); }
  .tag.pend { height: 17px; margin-left: 2px; vertical-align: 1px; font-weight: 500; color: var(--ink-2); white-space: nowrap; }
  footer { display: grid; gap: 4px; padding-top: 4px; font-size: 0.8125rem; }
  .fix { display: flex; flex-wrap: wrap; gap: 4px 6px; font-size: 0.875rem; }
  .cite-q { font-size: 0.8125rem; color: var(--ink-3); }
  .cite { display: flex; gap: 10px; align-items: flex-start; padding: 10px 12px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); font-size: 0.875rem; }
  .cite p { flex: 1; min-width: 0; }
  #sd-cite { grid-template-columns: minmax(0, 1fr); }
  .bib { max-width: 100%; margin: 6px 0; padding: 10px 12px; overflow-x: auto; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
    font-family: var(--mono); font-size: 0.8125rem; line-height: 1.5; color: var(--ink); white-space: pre; }
  @media (max-width: 420px) { .kv div { grid-template-columns: 1fr; gap: 2px; } }
  /* On a phone the index wraps rather than hiding sections off to the side. */
  .unk { color: var(--ink-3); font-style: italic; }
  .conv-note { font-size: 0.8125rem; color: var(--ink-2); margin: 6px 0 0; }
</style>
